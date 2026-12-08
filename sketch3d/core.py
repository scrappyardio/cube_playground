"""Ядро: подгонка коробки (и куба) сразу по всем линиям рисунка при одной камере; ошибки — расхождения.

Модель: коробка с размерами d (их среднее геометрическое = 1, масштаб уходит в расстояние), поворот R и
положение t в координатах камеры; камера — фокусное расстояние f и центр взгляда p. Проекция на картинку
сравнивается с рисунком в обе стороны:
- каждое видимое ребро модели должно лечь на тушь (расстояние до туши вдоль ребра);
- каждая нарисованная линия должна лечь на ребро модели (видимое или невидимое).
Вклад каждой точки ограничен (soft-L1 и обрезка), поэтому одна неверная линия не тянет модель на себя.
Начало — по трём направлениям рёбер (точки схода → камера и поворот), затем несколько начал.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "proto"))
from sketchcheck.boxes import fit_three  # noqa: E402
from sketchcheck.lines import detect_lines  # noqa: E402

# коробка: вершины — знаки по осям, рёбра — пары вершин, отличающихся одним знаком
BOX_V = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) / 2
BOX_E = [(i, j) for i in range(8) for j in range(i + 1, 8) if np.sum(BOX_V[i] != BOX_V[j]) == 1]
BOX_F = [(ax, s) for ax in range(3) for s in (-1, 1)]  # грань: ось и сторона


def face_verts(ax, s):
    return [i for i in range(8) if np.sign(BOX_V[i][ax]) == s]


@dataclass
class Drawing:
    path: str
    lines: list
    ink: np.ndarray  # маска туши 0/1
    dt: np.ndarray  # расстояние до туши, px
    size: float  # диагональ рамки рисунка, px
    center: np.ndarray
    shape: tuple


def load(path: str) -> Drawing:
    det = detect_lines(path)
    ink = det["mask"]
    pts = np.array([p for l in det["lines"] for p in (l["a"], l["b"])]) if det["lines"] else np.zeros((2, 2))
    size = float(np.hypot(*np.ptp(pts, 0))) or 1.0
    lines = [l for l in det["lines"] if l["len"] >= max(12.0, 0.03 * size)]
    dt = cv2.distanceTransform((1 - ink).astype(np.uint8), cv2.DIST_L2, 3)
    return Drawing(path, lines, ink, dt, size, (pts.max(0) + pts.min(0)) / 2, ink.shape)


ANG_BAD = 3.2  # линия повёрнута относительно ребра модели больше чем на столько — неверна (у длинных линий)
CUBE_COST = 20.0  # во сколько раз хуже объясняет рисунок модель «куб», чем «брусок», — тогда это не куб

# ---------- модель ----------
NP = 12  # параметры: log d (2), поворот (3), t (3), log f (1), p (2), (резерв 1 — не используется)


def unpack(x, cube):
    a, b = (0.0, 0.0) if cube else (x[0], x[1])
    d = np.exp([a, b, -(a + b)])
    R = Rotation.from_rotvec(x[2:5]).as_matrix()
    t = x[5:8]
    f = np.exp(x[8])
    p = x[9:11]
    return d, R, t, f, p


def project_box(x, cube):
    d, R, t, f, p = unpack(x, cube)
    X = (BOX_V * d) @ R.T + t  # вершины в координатах камеры
    z = np.maximum(X[:, 2], 1e-6)
    P = p + f * X[:, :2] / z[:, None]
    # видимость граней: нормаль наружу смотрит на камеру
    vis_f = []
    for ax, s in BOX_F:
        n = R[:, ax] * s
        c = t + R[:, ax] * s * d[ax] / 2
        vis_f.append(n @ (-c) > 0)
    vis_e = []
    for i, j in BOX_E:
        fs = [k for k, (ax, s) in enumerate(BOX_F) if i in face_verts(ax, s) and j in face_verts(ax, s)]
        vis_e.append(any(vis_f[k] for k in fs))
    return P, np.array(vis_e), X


def seg_dist(Q, A, B):
    """Расстояния точек Q (N×2) до отрезков A→B (M×2): N×M."""
    v = B - A
    w = Q[:, None, :] - A[None, :, :]
    t = np.clip((w * v[None]).sum(2) / np.maximum((v * v).sum(1), 1e-9)[None], 0, 1)
    proj = A[None] + t[..., None] * v[None]
    return np.linalg.norm(Q[:, None, :] - proj, axis=2)


def sample_dt(dt, Q):
    H, W = dt.shape
    x = np.clip(Q[:, 0], 0, W - 1.001)
    y = np.clip(Q[:, 1], 0, H - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    return (dt[y0, x0] * (1 - fx) * (1 - fy) + dt[y0, x0 + 1] * fx * (1 - fy) + dt[y0 + 1, x0] * (1 - fx) * fy + dt[y0 + 1, x0 + 1] * fx * fy)


class Fit:
    def __init__(self, D: Drawing, cube: bool):
        self.D, self.cube = D, cube
        self.s = 0.01 * D.size  # единица невязки — 1% размера рисунка
        self.cap = 8.0  # обрезка: дальше 8% — «не моя линия», вклад постоянен
        L = D.lines
        tt = np.linspace(0.08, 0.92, 9)
        self.drawn = np.array([[l["a"][0] + (l["b"][0] - l["a"][0]) * u, l["a"][1] + (l["b"][1] - l["a"][1]) * u] for l in L for u in tt]) if L else np.zeros((0, 2))
        self.w_drawn = np.repeat([np.sqrt(l["len"] / D.size) for l in L], len(tt)) if L else np.zeros(0)
        self.p0 = D.center.copy()

    def residuals(self, x):
        P, vis, X = project_box(x, self.cube)
        if (X[:, 2] <= 0).any():
            return np.full(self.n_res, 50.0)
        A = np.array([P[i] for i, j in BOX_E])
        B = np.array([P[j] for i, j in BOX_E])
        # 1) видимые рёбра модели — на тушь
        tt = np.linspace(0.1, 0.9, 9)
        r1 = []
        for k, (a, b) in enumerate(zip(A, B)):
            q = a + (b - a) * tt[:, None]
            v = np.minimum(sample_dt(self.D.dt, q) / self.s, self.cap) if vis[k] else np.zeros(len(tt))
            r1.append(v)
        r1 = np.concatenate(r1)
        # 2) нарисованные линии — на рёбра модели (любые: невидимое ребро тоже может быть нарисовано)
        r2 = np.minimum(seg_dist(self.drawn, A, B).min(1) / self.s, self.cap) * self.w_drawn if len(self.drawn) else np.zeros(0)
        # 3) слабые предпочтения: центр взгляда недалеко от середины рисунка, разумный угол обзора
        f = np.exp(x[8])
        pr = [0.3 * (x[9] - self.p0[0]) / self.D.size, 0.3 * (x[10] - self.p0[1]) / self.D.size, 0.5 * np.log(f / (1.5 * self.D.size))]
        return np.concatenate([r1, r2, pr])

    def run(self, x0, stages=((5, 6, 7, 0, 1), None), nfev=300):
        self.n_res = len(self.residuals(x0))
        x = x0.copy()
        for free in stages:
            idx = np.arange(11) if free is None else np.array(free)
            if self.cube:
                idx = idx[(idx != 0) & (idx != 1)]

            def fun(z):
                y = x.copy()
                y[idx] = z
                return self.residuals(y)

            r = least_squares(fun, x[idx], loss="soft_l1", f_scale=1.0, diff_step=1e-3, max_nfev=nfev)
            x[idx] = r.x
        res = self.residuals(x)
        cost = float(np.sum(np.where(np.abs(res) <= 1, res**2, 2 * np.abs(res) - 1)))
        return x, cost


def init_from_vps(D: Drawing, f_mul=1.0):
    """Начало: три направления рёбер → центр взгляда, фокус, поворот; коробка в середине рисунка."""
    ids = list(range(len(D.lines)))
    ft = fit_three(D.lines, ids)
    if not ft:
        return []
    groups, V = ft
    p = D.center.copy()
    fin = [np.array(v["pt"]) for v in V if v["pt"] is not None]
    f = 1.5 * D.size
    if len(fin) == 3:
        a, b, c = fin
        M = np.array([c - b, c - a])
        if abs(np.linalg.det(M)) > 1e-9:
            o = np.linalg.solve(M, np.array([(c - b) @ a, (c - a) @ b]))
            f2 = -(a - o) @ (b - o)
            if f2 > 0 and np.linalg.norm(o - D.center) < 1.5 * D.size:
                p, f = o, np.sqrt(f2)
    elif len(fin) == 2:
        a, b = fin
        u = (b - a) / np.linalg.norm(b - a)
        q = a + u * ((p - a) @ u)
        f2 = (q - a) @ (b - q)
        if f2 > 0:
            f = np.sqrt(f2)
    f *= f_mul
    dirs = []
    for v in V:
        dvec = np.r_[np.array(v["pt"]) - p, f] if v["pt"] is not None else np.r_[np.array(v["dir"]), 0.0]
        dirs.append(dvec / np.linalg.norm(dvec))
    U, _, Vt = np.linalg.svd(np.array(dirs).T)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        R[:, 2] *= -1
    Z = f * 1.5 / D.size
    t = Z * np.r_[(D.center - p) / f, 1.0]
    x = np.zeros(11)
    x[2:5] = Rotation.from_matrix(R).as_rotvec()
    x[5:8] = t
    x[8] = np.log(f)
    x[9:11] = p
    return [x]


def starts(D: Drawing):
    """Начала подгонки: по точкам схода при трёх фокусах и с поворотом на ±15° вокруг каждой оси
    (неверный угол или ребро портят оценку точек схода, и подгонка из одного начала застревает)."""
    out = []
    for fm in (1.0, 0.6, 1.7):
        for x0 in init_from_vps(D, fm):
            out.append(x0)
            if fm != 1.0:
                continue
            R0 = Rotation.from_rotvec(x0[2:5])
            for ax in range(3):
                for sg in (-1, 1):
                    x1 = x0.copy()
                    x1[2:5] = (Rotation.from_rotvec(np.eye(3)[ax] * sg * np.radians(15)) * R0).as_rotvec()
                    out.append(x1)
    return out


def fit_box(D: Drawing, cube: bool):
    """Все начала — коротко, два лучших — до конца."""
    quick = []
    for x0 in starts(D):
        F = Fit(D, cube)
        x, cost = F.run(x0, stages=((5, 6, 7, 0, 1), None), nfev=40)
        quick.append((cost, x))
    quick.sort(key=lambda q: q[0])
    best = None
    for _, x0 in quick[:2]:
        F = Fit(D, cube)
        x, cost = F.run(x0, stages=(None,))
        if best is None or cost < best[1]:
            best = (x, cost, F)
    return best


def analyze(path: str, cube_intent: bool | None = None) -> dict:
    """Подгонка коробки и куба; ошибки — линии, не легшие на рёбра лучшей модели."""
    D = load(path)
    out = {"lines": len(D.lines), "size": D.size}
    fb = fit_box(D, cube=False)
    fc = fit_box(D, cube=True)
    if fb is None:
        out["error"] = "no-fit"
        return out
    x, cost, F = fb
    d, R, t, f, p = unpack(x, False)
    P, vis, X = project_box(x, False)
    A = np.array([P[i] for i, j in BOX_E])
    B = np.array([P[j] for i, j in BOX_E])
    tol = max(5.0, 0.025 * D.size)
    bad = []
    for k, l in enumerate(D.lines):
        q = np.array([[l["a"][0] + (l["b"][0] - l["a"][0]) * u, l["a"][1] + (l["b"][1] - l["a"][1]) * u] for u in np.linspace(0, 1, 11)])
        dist = seg_dist(q, A, B)
        e = int(np.argmin(dist.mean(0)))
        r = float(dist[:, e].max())
        v, w = B[e] - A[e], l["b"] - l["a"]
        ang = float(np.degrees(np.arccos(min(1.0, abs(v @ w) / (np.linalg.norm(v) * np.linalg.norm(w) + 1e-9)))))
        # неверная линия: сильно в стороне от своего ребра, или повёрнута (у длинной линии) и заметно смещена.
        # Пороги — по стенду: у верных линий угол к ребру модели почти всегда до 2,6°, у повёрнутых — от 3,7°
        if r > 1.3 * tol or (ang > ANG_BAD and l["len"] >= 0.12 * D.size and r > 0.5 * tol):
            bad.append({"line": k, "off": r, "angle": ang, "edge": e, "a": l["a"].tolist(), "b": l["b"].tolist()})
    # видимые рёбра модели без туши — ребро не нарисовано
    missing = []
    for k, (a, b) in enumerate(zip(A, B)):
        if not vis[k]:
            continue
        q = a + (b - a) * np.linspace(0.15, 0.85, 15)[:, None]
        cov = float((sample_dt(D.dt, q) <= tol).mean())
        if cov < 0.5:
            missing.append({"edge": k, "cover": cov})
    ratio = float(d.max() / d.min())
    # куб или брусок: насколько хуже объясняет рисунок модель с равными рёбрами
    worse = (fc[1] - cost) / max(cost, 1e-6) if fc else 0.0
    out.update(
        not_cube=bool(worse > CUBE_COST and ratio > 1.2),
        cube_worse=float(worse),
        cost=cost,
        cost_cube=fc[1] if fc else None,
        dims=d.tolist(),
        ratio=ratio,
        f=float(f),
        p=p.tolist(),
        R=R.tolist(),
        P=P.tolist(),
        visible=vis.tolist(),
        bad=bad,
        missing=missing,
        tol=tol,
    )
    return out


def render(path: str, r: dict, out: str):
    """Картинка разбора: рисунок бледно, модель (как надо) — зелёным пунктиром, неверные линии — красным."""
    img = cv2.imread(path)
    vis = (img * 0.45 + 140).astype(np.uint8)
    if "P" in r:
        P = np.array(r["P"])
        for k, (i, j) in enumerate(BOX_E):
            a, b = P[i], P[j]
            L = np.linalg.norm(b - a)
            step = 10 if r["visible"][k] else 5
            for t0 in np.arange(0, L, 2 * step):
                p0 = a + (b - a) * t0 / L
                p1 = a + (b - a) * min(L, t0 + step) / L
                cv2.line(vis, tuple(np.round(p0).astype(int)), tuple(np.round(p1).astype(int)), (60, 170, 60), 2 if r["visible"][k] else 1, cv2.LINE_AA)
        for b in r["bad"]:
            cv2.line(vis, tuple(np.round(b["a"]).astype(int)), tuple(np.round(b["b"]).astype(int)), (40, 40, 220), 3, cv2.LINE_AA)
        txt = f"{'NOT A CUBE ' if r.get('not_cube') else ''}edges {':'.join(f'{x / min(r['dims']):.2f}' for x in sorted(r['dims']))}  bad lines {len(r['bad'])}"
        cv2.putText(vis, txt, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 180), 2, cv2.LINE_AA)
    cv2.imwrite(out, vis)


if __name__ == "__main__":
    a = sys.argv[1:]
    res = analyze(a[0])
    print({k: v for k, v in res.items() if k in ("lines", "ratio", "not_cube", "cube_worse", "f")}, "неверных линий:", len(res.get("bad", [])))
    if len(a) > 1:
        render(a[0], res, a[1])

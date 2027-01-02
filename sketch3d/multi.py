"""Несколько коробок в одном предмете — одна камера на всех (длинная коробка с кубом, стол из ящика и ножек…).

Модель: общий поворот предмета и камера (фокус, точка взгляда) — у всех коробок; у каждой коробки свои размеры
и место. Общий поворот значит общие точки схода: рёбра вглубь у длинной коробки и у куба должны сходиться в
одну точку — это и проверяется. Масштаб каждой коробки скрыт в её глубине (коробка вдвое больше и вдвое
дальше рисуется так же), поэтому размеры каждой — с единичным объёмом, как у одной коробки в core.

Коробки добавляются по одной: лучшая одна коробка → линии, которые она не объяснила → вторая коробка с той же
камерой по этим линиям → совместная подгонка. Вторая принимается, если невязка падает заметно (как у срезов)
и её видимые рёбра нарисованы.

    python -m sketch3d.multi рисунок.png [разбор.png]
"""
from __future__ import annotations

import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d import core  # noqa: E402
from sketch3d.core import EDGE_T, MAX_EDGES, Fit, Spec, sample_dt, seg_dist  # noqa: E402

_SIGNS = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)
_EDGES = [(i, j) for i in range(8) for j in range(i + 1, 8) if np.sum(_SIGNS[i] != _SIGNS[j]) == 1]


def box3d(xs):
    """Коробка (без срезов) по параметрам одной коробки core: рёбра на картинке и в координатах камеры, видимость
    рёбер (по своим граням), вершины на картинке, поворот, положение и размеры."""
    d, R, t, f, p = core.unpack(xs, Spec(False))
    V = _SIGNS * d / 2
    Xc = V @ R.T + t
    if (Xc[:, 2] <= 1e-6).any():
        return None
    P2 = p + f * Xc[:, :2] / Xc[:, 2:3]
    # грань (ось a, знак s) видна, если глаз (начало координат камеры) с её внешней стороны
    fv = {}
    for a in range(3):
        for sgn in (-1, 1):
            n = np.zeros(3)
            n[a] = sgn
            c = n * d / 2
            fv[(a, sgn)] = float((R @ n) @ (-(R @ c + t))) > 0
    vis = []
    for i, j in _EDGES:
        ax = int(np.argmax(_SIGNS[i] != _SIGNS[j]))
        others = [b for b in range(3) if b != ax]
        vis.append(any(fv[(b, int(_SIGNS[i][b]))] for b in others))
    I = np.array([e[0] for e in _EDGES])
    J = np.array([e[1] for e in _EDGES])
    return {"A": P2[I], "B": P2[J], "vis": np.array(vis), "A3": Xc[I], "B3": Xc[J], "P": P2, "R": R, "t": t, "d": d}


def occluded(Q3, boxes, skip):
    """Какие точки Q3 (координаты камеры) закрыты другими коробками: луч от глаза к точке проходит через коробку."""
    occ = np.zeros(len(Q3), bool)
    for j, bx in enumerate(boxes):
        if j == skip or bx is None:
            continue
        R, t, h = bx["R"], bx["t"], bx["d"] / 2
        o = -(R.T @ t)  # глаз в координатах коробки
        dv = Q3 @ R  # направление луча (точка при s = 1) в координатах коробки
        with np.errstate(divide="ignore", invalid="ignore"):
            t1 = (-h[None] - o[None]) / dv
            t2 = (h[None] - o[None]) / dv
        lo = np.where(np.isnan(t1), -np.inf, np.minimum(t1, t2))
        hi = np.where(np.isnan(t1), np.inf, np.maximum(t1, t2))
        # луч параллелен граням и снаружи плиты — не пересекает
        out_slab = (np.abs(dv) < 1e-12) & ((o[None] < -h[None]) | (o[None] > h[None]))
        tmin, tmax = lo.max(1), hi.min(1)
        hit = (tmax > tmin) & (tmin > 1e-6) & (tmin < 1 - 2e-3) & ~out_slab.any(1)
        occ |= hit
    return occ


G = 6  # общие параметры: поворот (3), log f, точка взгляда (2)
B = 5  # на коробку: log a, log b, положение (3)
MAX_BOXES = 3
GAIN, ABS = 0.7, 10.0  # коробка принимается, если невязка не больше 0,7 прежней и меньше хотя бы на 10
SUPPORT = 0.6  # и её видимые рёбра нарисованы хотя бы на столько


def single(x, k, own=None, K=None):
    """Параметры k-й коробки в виде одной коробки core: [log a, log b, поворот, положение, log f, точка взгляда].
    own — номер коробки со своим поворотом (её поворот — три последних параметра x; K — число коробок)."""
    g = x[:G]
    b = x[G + B * k : G + B * (k + 1)]
    rot = x[G + B * K : G + B * K + 3] if own is not None and k == own else g[0:3]
    return np.r_[b[0:2], rot, b[2:5], g[3], g[4:6]]


def pack(xs):
    """Из параметров одиночных коробок (общие части — у первой)."""
    x0 = xs[0]
    return np.r_[x0[2:5], x0[8], x0[9:11], np.concatenate([np.r_[x[0:2], x[5:8]] for x in xs])]


class MultiFit:
    def __init__(self, D, K, cap=8.0, own=None):
        self.D, self.K, self.own = D, K, own
        self.F = [Fit(D, Spec(False)) for _ in range(K)]  # проекция каждой коробки (с её строением)
        self.s = 0.01 * D.size
        self.cap = cap  # дальше cap% рисунка — «не моя линия»: малый cap — коробка цепляется за свою часть рисунка
        f0 = self.F[0]
        self.drawn, self.w_drawn, self.p0 = f0.drawn, f0.w_drawn, f0.p0

    def boxes(self, x):
        return [box3d(single(x, k, self.own, self.K)) for k in range(self.K)]

    def project(self, x):
        """Для каждой коробки: (A, B, видимость, вершины, видимость вершин) — как core.project; видимость учитывает,
        что ребро закрыто другой коробкой (больше половины точек — за ней)."""
        bxs = self.boxes(x)
        out = []
        for k, bx in enumerate(bxs):
            if bx is None:
                out.append(None)
                continue
            vis = bx["vis"].copy()
            if self.K > 1:
                Q = bx["A3"][:, None, :] + (bx["B3"] - bx["A3"])[:, None, :] * EDGE_T[None, :, None]
                occ = occluded(Q.reshape(-1, 3), bxs, k).reshape(len(vis), -1)
                vis &= occ.mean(1) < 0.5
            out.append((bx["A"], bx["B"], vis, bx["P"], np.ones(len(bx["P"]), bool)))
        return out

    def residuals(self, x):
        bxs = self.boxes(x)
        n1 = MAX_EDGES * len(EDGE_T)
        r1 = np.zeros(n1 * self.K)
        AA, BB = [], []
        for k, bx in enumerate(bxs):
            if bx is None:
                r1[k * n1 : (k + 1) * n1] = 50.0
                continue
            A, Bv, vis = bx["A"], bx["B"], bx["vis"]
            ne = min(len(A), MAX_EDGES)
            Q = A[:ne, None, :] + (Bv[:ne] - A[:ne])[:, None, :] * EDGE_T[None, :, None]
            w = np.repeat(vis[:ne, None], len(EDGE_T), 1).astype(float)
            if self.K > 1:
                Q3 = bx["A3"][:ne, None, :] + (bx["B3"] - bx["A3"])[:ne, None, :] * EDGE_T[None, :, None]
                w *= ~occluded(Q3.reshape(-1, 3), bxs, k).reshape(ne, -1)
            v = np.minimum(sample_dt(self.D.dt, Q.reshape(-1, 2)) / self.s, self.cap).reshape(ne, -1) * w
            r1[k * n1 : k * n1 + ne * len(EDGE_T)] = v.ravel()
            AA.append(A)
            BB.append(Bv)
        if AA and len(self.drawn):
            r2 = np.minimum(seg_dist(self.drawn, np.vstack(AA), np.vstack(BB)).min(1) / self.s, self.cap) * self.w_drawn
        else:
            r2 = np.full(len(self.drawn), self.cap)
        f = np.exp(x[3])
        pri = [0.3 * (x[4] - self.p0[0]) / self.D.size, 0.3 * (x[5] - self.p0[1]) / self.D.size, 0.5 * np.log(f / (1.5 * self.D.size))]
        return np.concatenate([r1, r2, pri])

    def cost(self, x):
        r = self.residuals(x)
        return float(np.sum(np.where(np.abs(r) <= 1, r**2, 2 * np.abs(r) - 1)))

    def bounds(self):
        n = G + B * self.K + (3 if self.own is not None else 0)
        lo = np.full(n, -np.inf)
        hi = np.full(n, np.inf)
        lo[3], hi[3] = np.log(50.0), np.log(1e6)
        for k in range(self.K):
            lo[G + B * k : G + B * k + 2], hi[G + B * k : G + B * k + 2] = -1.5, 1.5
        return lo, hi

    def run(self, x0, free=None, nfev=200):
        x = x0.copy()
        idx = np.arange(len(x)) if free is None else np.asarray(free)
        lo, hi = self.bounds()

        def fun(z):
            y = x.copy()
            y[idx] = z
            return self.residuals(y)

        z0 = np.clip(x[idx], lo[idx] + 1e-6, hi[idx] - 1e-6)
        r = least_squares(fun, z0, bounds=(lo[idx], hi[idx]), loss="soft_l1", f_scale=1.0, diff_step=1e-3, max_nfev=nfev)
        x[idx] = r.x
        return x, self.cost(x)


class DropMulti(MultiFit):
    """MultiFit без части рисунка: линии drop не тянут модель, рёбра (коробка, ребро) из drop_edges не ищут тушь."""

    def __init__(self, D, K, drop=(), drop_edges=(), **kw):
        super().__init__(D, K, **kw)
        self.w_drawn = self.w_drawn.copy()
        for k in drop:
            self.w_drawn[k * 9 : (k + 1) * 9] = 0.0
        self.drop_edges = [(b, e) for b, e in drop_edges if e < MAX_EDGES]

    def residuals(self, x):
        r = super().residuals(x)
        n1, ne = MAX_EDGES * len(EDGE_T), len(EDGE_T)
        for b, e in self.drop_edges:
            r[b * n1 + e * ne : b * n1 + (e + 1) * ne] = 0.0
        return r


def loo_search(D, K, x, strict=None, gain=None):
    """Как core.loo_search, но для нескольких коробок: по очереди убрать ребро или угол одной коробки и подогнать
    все коробки заново; ошибка — если остальное сходится намного лучше, а штрихи убранной части теперь мимо."""
    gain = core.LOO_GAIN if gain is None else gain
    M = MultiFit(D, K)
    prs = M.project(x)
    if any(pr is None for pr in prs):
        return None
    AA = np.vstack([pr[0] for pr in prs])
    BB = np.vstack([pr[1] for pr in prs])
    owner = [(b, e) for b, pr in enumerate(prs) for e in range(len(pr[0]))]
    u = (BB - AA) / (np.linalg.norm(BB - AA, axis=1, keepdims=True) + 1e-9)
    A2, B2 = AA - u * core.OVERSHOOT * D.size, BB + u * core.OVERSHOOT * D.size
    by = {}
    for k, l in enumerate(D.lines):
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
        by.setdefault(owner[int(np.argmin(seg_dist(q, A2, B2).mean(0)))], []).append(k)
    tot = sum(l["len"] for l in D.lines) or 1.0
    hyps = []
    for b, pr in enumerate(prs):
        A, Bv, vis, P = pr[0], pr[1], pr[2], pr[3]
        vid = lambda p: int(np.argmin(np.linalg.norm(P - p, axis=1)))  # noqa: E731
        ends = [(vid(A[e]), vid(Bv[e])) for e in range(len(A))]
        hyps += [[(b, e)] for e in range(len(A)) if vis[e] and (b, e) in by]
        for v in range(len(P)):
            es = [(b, e) for e in range(len(A)) if v in ends[e] and vis[e] and (b, e) in by]
            if len(es) >= 2:
                hyps.append(es)
    best = None
    for es in hyps:
        drop = [k for be in es for k in by[be]]
        if sum(D.lines[k]["len"] for k in drop) > 0.35 * tot or len(D.lines) - len(drop) < 6:
            continue
        F = DropMulti(D, K, drop, es)
        c0 = F.cost(x)
        xe, ce = F.run(x, nfev=40)
        if not ce < gain * c0:
            continue
        pe = F.project(xe)
        if any(p is None for p in pe):
            continue
        bad = core.bad_lines(D, np.vstack([p[0] for p in pe]), np.vstack([p[1] for p in pe]), strict)
        if not any(bb["line"] in set(drop) for bb in bad):
            continue
        if best is None or ce / c0 < best[0]:
            best = (ce / c0, xe, F)
    return None if best is None else (best[1], best[2])


def unexplained(D, prs, tol_frac=0.025):
    """Линии, которые не лежат ни на одном ребре найденных коробок (с выносом за угол)."""
    if all(pr is None for pr in prs):
        return list(range(len(D.lines)))  # все коробки за камерой — ничего не объяснено
    AA = np.vstack([pr[0] for pr in prs if pr is not None])
    BB = np.vstack([pr[1] for pr in prs if pr is not None])
    u = (BB - AA) / (np.linalg.norm(BB - AA, axis=1, keepdims=True) + 1e-9)
    AA, BB = AA - u * core.OVERSHOOT * D.size, BB + u * core.OVERSHOOT * D.size
    tol = max(5.0, tol_frac * D.size)
    out = []
    for k, l in enumerate(D.lines):
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 9)[:, None]
        if seg_dist(q, AA, BB).min(1).max() > tol:
            out.append(k)
    return out


def box_support(D, pr):
    """Доля длины видимых рёбер коробки, под которой есть тушь."""
    A, Bv, vis, _, _ = pr
    tol = max(3.0, 0.012 * D.size)
    tot = cov = 0.0
    for a, b, v in zip(A, Bv, vis):
        if not v:
            continue
        L = float(np.linalg.norm(b - a))
        q = a + (b - a) * np.linspace(0.1, 0.9, 12)[:, None]
        tot += L
        cov += L * float((sample_dt(D.dt, q) <= tol).mean())
    return cov / max(tot, 1e-9)


def seed_next(D, x, K, rest):
    """Начала для новой коробки: та же камера и поворот; положение — так, чтобы коробка легла на необъяснённые
    линии (их середина, глубина как у первой коробки); размеры — несколько вытянутостей вдоль каждой оси."""
    P = np.array([p for k in rest for p in (D.lines[k]["a"], D.lines[k]["b"])])
    c = (P.max(0) + P.min(0)) / 2
    span = float(np.hypot(*np.ptp(P, 0)))
    x1 = single(x, 0)
    f, p = np.exp(x1[8]), x1[9:11]
    t1 = x1[5:8]
    seeds = []
    for zmul in (1.0, 0.8, 1.25):
        Z = t1[2] * zmul
        # коробка единичного объёма видна размером ~ f·√3 / Z; подогнать глубину под размер линий
        Zs = f * 1.4 / max(span, 1.0)
        for Zc in (Z, Zs):
            t = np.r_[(c - p) / f * Zc, Zc]
            for ab in ((0, 0), (1, -0.5), (-0.5, 1), (-0.5, -0.5), (1, 0), (0, 1)):
                seeds.append(np.r_[x, ab, t])
    return seeds


def seed_rest(D, x, rest):
    """Начало новой коробки по необъяснённым линиям: одна коробка core, подогнанная только по ним (своя камера), —
    в общую камеру: оси — по самому близкому направлению общего поворота, размеры — по ним же, место — там же на
    картинке и того же видимого размера. Начала seed_next (та же камера, несколько вытянутостей наугад) у коробки,
    повёрнутой к зрителю иначе, чем первая (стенка и коробка вплотную), застревают в чужой позе."""
    from dataclasses import replace

    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.transform import Rotation

    if len(rest) < 5:
        return []
    Dj = replace(D, lines=[D.lines[k] for k in rest])
    ini = core.starts(Dj)
    fs = core.fit_spec(Dj, Spec(False), ini, keep=1) if ini else None
    if fs is None:
        return []
    dr, Rr, tr, fr, pr = core.unpack(fs[0], Spec(False))
    Rs = Rotation.from_rotvec(x[0:3]).as_matrix()
    f, p = float(np.exp(x[3])), x[4:6]
    _, perm = linear_sum_assignment(-np.abs(Rs.T @ Rr))  # общая ось i ↔ ось perm[i] коробки по остатку
    d = dr[perm]
    d = d / np.prod(d) ** (1 / 3)
    c = fr * tr[:2] / tr[2] + pr  # середина коробки на картинке
    Z = tr[2] * f / fr  # тот же видимый размер при общем фокусе
    t = np.r_[(c - p) / f * Z, Z]
    return [np.r_[x, np.log(d[0]), np.log(d[1]), t]]


def grow(D, x, verbose=False):
    """От K=1 (x — общие параметры и первая коробка) — добавлять коробки, пока каждая заметно помогает."""
    K = 1
    M = MultiFit(D, 1)
    x, cost = M.run(x, nfev=80)
    while K < MAX_BOXES:
        prs = M.project(x)
        rest = unexplained(D, prs)
        rl = sum(D.lines[k]["len"] for k in rest)
        tl = sum(l["len"] for l in D.lines) or 1.0
        if verbose:
            print(f"коробок {K}: невязка {cost:.1f}, необъяснённых линий {len(rest)} ({100 * rl / tl:.0f}% длины)")
        if len(rest) < 3 or rl < 0.15 * tl:
            break
        M2 = MultiFit(D, K + 1)
        free_new = np.arange(G + B * K, G + B * (K + 1))
        cand = []
        for s0 in seed_next(D, x, K, rest) + (seed_rest(D, x, rest) if SEED_REST else []):
            xs, c = M2.run(s0, free=free_new, nfev=30)
            cand.append((c, xs))
        cand.sort(key=lambda q: q[0])
        best = None
        for c, xs in cand[:4]:
            xf, cf = M2.run(xs, nfev=150)
            if best is None or cf < best[1]:
                best = (xf, cf)
        xf, cf = best
        sup = box_support(D, M2.project(xf)[K])
        if verbose:
            print(f"  + коробка {K + 1}: невязка {cf:.1f} (была {cost:.1f}), рёбра нарисованы на {100 * sup:.0f}%")
        if not (cf < GAIN * cost and cost - cf > ABS and sup >= SUPPORT):
            break
        K, M, x, cost = K + 1, M2, xf, cf
    return K, x, cost, M


SEED_REST = os.environ.get("SK_SEED_REST", "1") == "1"  # начало новой коробки — по одной коробке на остатке
SPLIT_K = 2  # частей рисунка (3 — то же качество, но дольше)


def split_poses(D):
    """Начала первой коробки по частям рисунка: линии делятся по месту (k-средних по серединам, SPLIT_K частей), по
    каждой части — своя одиночная коробка. Иначе первая коробка, подогнанная по всему рисунку, может зацепиться
    за куски обеих коробок сразу и застрять."""
    from dataclasses import replace

    M = np.array([(l["a"] + l["b"]) / 2 for l in D.lines])
    w = np.array([l["len"] for l in D.lines])
    out = []
    rng = np.random.default_rng(0)
    k = SPLIT_K
    if len(M) < 4 * k:
        return out
    C = M[rng.choice(len(M), k, replace=False, p=w / w.sum())]
    for _ in range(20):
        lab = np.argmin(((M[:, None] - C[None]) ** 2).sum(2), 1)
        C = np.array([np.average(M[lab == j], axis=0, weights=w[lab == j]) if (lab == j).any() else C[j] for j in range(k)])
    for j in range(k):
        sub = [l for l, q in zip(D.lines, lab) if q == j]
        if len(sub) < 5:
            continue
        Dj = replace(D, lines=sub)
        ini = core.starts(Dj)
        if not ini:
            continue
        fs = core.fit_spec(Dj, Spec(False), ini, keep=1)
        if fs is not None:
            out.append(fs[0])
    return out


def fit_multi(D, poses, verbose=False, n_first=4, extra=()):
    """Первая коробка — «цепкая» (малый cap: ложится точно на согласованную часть рисунка, а не растягивается
    на весь), из нескольких поз; от каждой — наращивание коробок; лучший итог по невязке. extra — начала,
    которые наращиваются всегда (по частям рисунка)."""
    firsts = []
    for x1 in poses:
        M = MultiFit(D, 1, cap=2.5)
        x, c = M.run(pack([x1]), nfev=80)
        firsts.append((c, x))
    firsts.sort(key=lambda q: q[0])
    firsts = firsts[:n_first]
    for x1 in extra:
        M = MultiFit(D, 1, cap=2.5)
        x, c = M.run(pack([x1]), nfev=80)
        firsts.append((c, x))
    best = None
    for c, x in firsts:
        res = grow(D, x, verbose)
        if verbose:
            print(f"→ коробок {res[0]}, невязка {res[2]:.1f}")
        if best is None or res[2] < best[2]:
            best = res
    return best


def own_camera(D, x, K, cost, nfev=120):
    """Своя камера: для каждой коробки — подгонка, где у неё свой поворот (остальное — общее). Насколько это
    лучше общей камеры (во сколько раз и на сколько меньше невязка) и на сколько градусов её поворот отличается."""
    from scipy.spatial.transform import Rotation

    out = []
    for k in range(K):
        M = MultiFit(D, K, own=k)
        x0 = np.r_[x, x[0:3]]
        xo, co = M.run(x0, nfev=nfev)
        Ra = Rotation.from_rotvec(xo[0:3])
        Rb = Rotation.from_rotvec(xo[G + B * K : G + B * K + 3])
        ang = float(np.degrees((Ra.inv() * Rb).magnitude()))
        out.append({"box": k, "cost_own": co, "ratio": co / max(cost, 1e-9), "gain": cost - co, "angle": ang})
    return out


def analyze_multi(path, strict=None, verbose=False):
    """Разбор: одна коробка как в core (без срезов), затем — сколько коробок нужно."""
    D = core.load(path)
    inits = core.starts(D)
    base = core.fit_spec(D, Spec(False), inits)
    if base is None:
        return {"error": "no-fit"}
    poses = [base[0]] + [q[1] for q in base[3]] + core.framed_poses(D, False)
    K, x, cost, M = fit_multi(D, poses, verbose)
    prs = M.project(x)
    A = np.vstack([pr[0] for pr in prs])
    Bv = np.vstack([pr[1] for pr in prs])
    vis = np.concatenate([pr[2] for pr in prs])
    box_of = np.concatenate([[k] * len(pr[0]) for k, pr in enumerate(prs)])
    bad = core.bad_lines(D, A, Bv, strict)
    boxes = []
    for k in range(K):
        d, R, t, f, p = core.unpack(single(x, k), Spec(False))
        boxes.append({"dims": d.tolist(), "ratio": float(d.max() / d.min())})
    return {
        "boxes": boxes,
        "n_boxes": K,
        "cost": cost,
        "A": A.tolist(),
        "B": Bv.tolist(),
        "visible": vis.tolist(),
        "box_of": box_of.tolist(),
        "bad": bad,
        "drawn": [[l["a"].tolist(), l["b"].tolist()] for l in D.lines],
        "size": D.size,
        "image": [int(D.shape[1]), int(D.shape[0])],
    }


def render(path, r, out):
    import cv2

    img = cv2.imread(path)
    vis_ = (img * 0.45 + 140).astype(np.uint8)
    cols = [(60, 170, 60), (200, 120, 30), (160, 60, 200)]
    for a, b, v, k in zip(np.array(r["A"]), np.array(r["B"]), r["visible"], r["box_of"]):
        L = np.linalg.norm(b - a)
        step = 10 if v else 5
        for t0 in np.arange(0, L, 2 * step):
            p0 = a + (b - a) * t0 / L
            p1 = a + (b - a) * min(L, t0 + step) / L
            cv2.line(vis_, tuple(np.round(p0).astype(int)), tuple(np.round(p1).astype(int)), cols[k % 3], 2 if v else 1, cv2.LINE_AA)
    for b in r["bad"]:
        cv2.line(vis_, tuple(np.round(b["a"]).astype(int)), tuple(np.round(b["b"]).astype(int)), (40, 40, 220), 3, cv2.LINE_AA)
    txt = f"boxes {r['n_boxes']}: " + "  ".join(":".join(f"{v / min(bx['dims']):.2f}" for v in sorted(bx["dims"])) for bx in r["boxes"]) + f"  bad {len(r['bad'])}"
    cv2.putText(vis_, txt, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 180), 2, cv2.LINE_AA)
    cv2.imwrite(out, vis_)


if __name__ == "__main__":
    a = sys.argv[1:]
    r = analyze_multi(a[0], verbose=True)
    print({k: r[k] for k in ("n_boxes", "boxes", "cost") if k in r}, "неверных линий:", len(r.get("bad", [])))
    if len(a) > 1:
        render(a[0], r, a[1])

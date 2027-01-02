"""Ядро: подгонка многогранника (коробка, куб, срезанный угол, срезанное ребро, клин) сразу по всем линиям
рисунка при одной камере; ошибки — расхождения с лучшей моделью.

Модель — коробка с размерами d (среднее геометрическое = 1, масштаб уходит в расстояние), от которой
плоскостями отсечены угол или ребро (клин — ребро, срезанное по диагонали грани). Поворот R и положение t —
в координатах камеры; камера — фокусное расстояние f и центр взгляда p. Проекция сравнивается с рисунком
в обе стороны:
- видимые рёбра модели должны лечь на тушь (расстояние до туши в точках вдоль рёбер);
- каждая нарисованная линия должна лечь на ребро модели (видимое или невидимое).
Вклад каждой точки ограничен (soft-L1 и обрезка), поэтому неверная линия не тянет модель на себя.

Порядок: коробка из нескольких начал (по направлениям рёбер); если коробка объясняет рисунок не целиком,
предлагаются срезы у тех углов и рёбер, где есть улики (необъяснённые линии, рёбра коробки без туши);
срез принимается, только если объясняет рисунок заметно лучше. Затем сравнение «куб или брусок».
"""
from __future__ import annotations

import itertools
import os
import sys
from dataclasses import dataclass, replace

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d.lines import detect_lines, sin_to, vp_fit  # noqa: E402

OVERSHOOT = float(os.environ.get("SK_OVERSHOOT", "0.06"))  # допустимый вынос линии за угол, доля размера рисунка
CUBE_COST = 20.0  # во сколько раз хуже объясняет рисунок модель «куб», чем «брусок», — тогда это не куб
NC_RATIO, NC_GAIN, NC_GAIN_STRONG = 1.25, 10.0, 60.0  # «не куб» у наброска: вытянут на 25% и брусок лучше на 10, или на 12% и лучше на 60
NC_NEEDS_BAD = os.environ.get("SK_NC_BAD", "1") == "1"  # «не куб» — только если куб, как надо, не объясняет 2 линии (или одну явно)
NC_BAD_MAX = 1.6  # …у бруска, вытянутого меньше чем в столько раз (у ложных «не куб» — до 1,52)
CUBE_SHOW_BOX = os.environ.get("SK_CUBE_SHOW_BOX", "1") == "1"  # «как надо» при «не куб» — брусок с исправленным направлением
CUT_GAIN = 0.7  # срез принимается, если невязка с ним не больше этой доли невязки без него
CUT_ABS = 10.0  # и меньше хотя бы на столько (в единицах невязки): у настоящих срезов выигрыш 50–200, у неточного угла — единицы
CUT_SUPPORT = 0.6  # и если видимые рёбра среза нарисованы хотя бы на столько (доля длины)
EDGE_T = np.linspace(0.1, 0.9, 9)  # точки на каждом видимом ребре модели (без концов: у угла тушь бывает с зазором)
MAX_EDGES = 24  # рёбер у формы не больше (у коробки 12, у среза угла 15, у двух срезов до 21) — постоянная длина невязки


# ---------- рисунок ----------
@dataclass
class Drawing:
    path: str
    lines: list
    ink: np.ndarray  # маска туши 0/1
    dt: np.ndarray  # расстояние до туши, px
    size: float  # диагональ рамки рисунка, px
    center: np.ndarray
    shape: tuple
    raw: list = None  # все найденные линии, и короткие (для деления листа на предметы)


DASH_MAX = float(os.environ.get("SK_DASH_MAX", "0.06"))
FRONTAL_STARTS = os.environ.get("SK_FRONTAL", "1") == "1"  # начала для фронтального вида (frontal_frames)


def join_dashes(lines: list, size: float) -> list:
    """Пунктир — россыпь коротких кусков на одной прямой: каждый короче порога и отбрасывался, и невидимое ребро
    терялось. Куски короче DASH_MAX рисунка, лежащие на одной прямой (поворот до 4°, в сторону до 0,8%) с промежутками
    до 5% рисунка, сшиваются в одну линию, если их хотя бы три; сами куски отдельными линиями больше не считаются
    (порог 12% пробовали — не лучше, HISTORY.md этап 28)."""
    short = [l for l in lines if l["len"] < DASH_MAX * size]
    used = set()
    out = []
    order = sorted(range(len(short)), key=lambda i: -short[i]["len"])
    for i in order:
        if i in used:
            continue
        chain = [i]
        u = short[i]["d"] / (np.linalg.norm(short[i]["d"]) + 1e-12)
        c0 = (short[i]["a"] + short[i]["b"]) / 2
        grew = True
        while grew:
            grew = False
            # прямая цепочки — по всем её концам
            Q = np.array([p for k in chain for p in (short[k]["a"], short[k]["b"])])
            c0 = Q.mean(0)
            if len(chain) > 1:
                _, _, vt = np.linalg.svd(Q - c0)
                u = vt[0]
            n = np.array([-u[1], u[0]])
            t = (Q - c0) @ u
            lo, hi = t.min(), t.max()
            for j in order:
                if j in used or j in chain:
                    continue
                l = short[j]
                d = l["d"] / (np.linalg.norm(l["d"]) + 1e-12)
                if abs(d @ u) < np.cos(np.radians(4)):
                    continue
                if max(abs((l["a"] - c0) @ n), abs((l["b"] - c0) @ n)) > 0.008 * size:
                    continue
                ta, tb = sorted(((l["a"] - c0) @ u, (l["b"] - c0) @ u))
                if ta > hi + 0.05 * size or tb < lo - 0.05 * size:
                    continue
                chain.append(j)
                grew = True
        if len(chain) < 3:
            continue
        Q = np.array([p for k in chain for p in (short[k]["a"], short[k]["b"])])
        c0 = Q.mean(0)
        _, _, vt = np.linalg.svd(Q - c0)
        u = vt[0]
        t = (Q - c0) @ u
        a, b = c0 + u * t.min(), c0 + u * t.max()
        used.update(chain)
        for k in chain:
            short[k]["in_dash"] = True  # кусок вошёл в пунктир: отдельной линией его больше нет
        out.append({"a": a, "b": b, "len": float(np.linalg.norm(b - a)), "d": b - a, "rms": 0.0, "n": len(chain), "support": float(sum(short[k]["len"] for k in chain)), "dashed": True})
    return out


def load(path: str, edits: dict | None = None) -> Drawing:
    """Рисунок: линии и тушь. edits — правки пользователя на странице результата: {"drop": [[a, b], …]} — убрать
    распознанные линии (по концам), {"add": [[a, b], …]} — добавить свои (в координатах разбора, как «image»)."""
    det = detect_lines(path)
    ink = det["mask"]
    det["lines"] = drop_frame(det["lines"], ink)
    pts = np.array([p for l in det["lines"] for p in (l["a"], l["b"])]) if det["lines"] else np.zeros((2, 2))
    size = float(np.hypot(*np.ptp(pts, 0))) or 1.0
    det["lines"] = det["lines"] + join_dashes(det["lines"], size)
    if edits:
        det["lines"] = apply_edits(det["lines"], ink, edits, size, det.get("width") or 3.0)
    lines = [l for l in det["lines"] if l["len"] >= max(12.0, 0.03 * size) and not l.get("in_dash")]
    dt = cv2.distanceTransform((1 - ink).astype(np.uint8), cv2.DIST_L2, 3)
    mark_dashed(lines, dt)
    return Drawing(path, lines, ink, dt, size, (pts.max(0) + pts.min(0)) / 2, ink.shape, det["lines"])


def apply_edits(lines: list, ink, edits: dict, size: float, width: float) -> list:
    """Правки пользователя. Убрать: распознанная линия, оба конца которой у концов указанного отрезка (ближе 2%
    размера рисунка, в любом порядке), — убирается вместе с тушью под ней. Добавить: отрезок становится линией как есть
    (без распознавания) и вписывается в тушь — рёбра модели видят его под собой."""
    tol = max(6.0, 0.02 * size)
    out = list(lines)
    for a, b in edits.get("drop") or []:
        a, b = np.asarray(a, float), np.asarray(b, float)
        keep = []
        for l in out:
            d1 = max(np.linalg.norm(l["a"] - a), np.linalg.norm(l["b"] - b))
            d2 = max(np.linalg.norm(l["a"] - b), np.linalg.norm(l["b"] - a))
            if min(d1, d2) <= tol:
                cv2.line(ink, tuple(np.round(l["a"]).astype(int)), tuple(np.round(l["b"]).astype(int)), 0, max(3, int(round(2.5 * width))))
                continue
            keep.append(l)
        out = keep
    for a, b in edits.get("add") or []:
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        if L < 3:
            continue
        cv2.line(ink, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), 1, max(2, int(round(width))))
        out.append({"a": a, "b": b, "len": L, "d": b - a, "rms": 0.0, "n": 1, "support": L, "user": True})
    return out


def drop_frame(lines: list, ink) -> list:
    """Рамка скриншота: линия вдоль самого края картинки (оба конца у одного края, не дальше 1,5% размера, и длиной
    хотя бы в треть этой стороны) — не штрих рисунка. Такие линии убираются, а тушь полосы у этого края стирается
    (иначе по ней подгоняются рёбра)."""
    H, W = ink.shape
    m = max(3.0, 0.015 * max(H, W))
    keep = []
    for l in lines:
        a, b = l["a"], l["b"]
        side = None
        if a[0] < m and b[0] < m and abs(a[1] - b[1]) > H / 3:
            side = "l"
        elif a[0] > W - 1 - m and b[0] > W - 1 - m and abs(a[1] - b[1]) > H / 3:
            side = "r"
        elif a[1] < m and b[1] < m and abs(a[0] - b[0]) > W / 3:
            side = "t"
        elif a[1] > H - 1 - m and b[1] > H - 1 - m and abs(a[0] - b[0]) > W / 3:
            side = "b"
        if side is None:
            keep.append(l)
            continue
        k = int(np.ceil(m))
        if side == "l":
            ink[:, :k] = 0
        elif side == "r":
            ink[:, W - k:] = 0
        elif side == "t":
            ink[:k, :] = 0
        else:
            ink[H - k:, :] = 0
    return keep


def mark_dashed(lines: list, dt):
    """Пунктир, который распознавание уже склеило в одну длинную линию: тушь вдоль неё с регулярными пропусками —
    покрыто 60–92% длины, пропуск через каждые 12–40 px. Помечается dashed (это не «рваный» штрих грубого наброска:
    его разрывы редкие и неровные; «Авто»-строгость пунктир не считает, HISTORY.md этап 28)."""
    for l in lines:
        if l.get("dashed") or l["len"] < 24:
            continue
        t = np.linspace(0.03, 0.97, max(20, int(l["len"] / 1.5)))
        q = l["a"] + (l["b"] - l["a"]) * t[:, None]
        on = sample_dt(dt, q) <= 1.2
        gaps = int(np.sum(on[:-1] & ~on[1:]))
        if gaps >= 2 and 0.6 <= on.mean() <= 0.92 and 12 <= l["len"] / gaps <= 40:
            l["dashed"] = True


OBJ_SEP = "::obj"  # путь предмета на листе: «файл::objK»


def _bbox_gap(a, b):
    """Зазор между рамками (отрицательный — перекрываются) и доля площади меньшей рамки внутри пересечения."""
    lo, hi = np.maximum(a[0], b[0]), np.minimum(a[1], b[1])
    gap = float(np.max(lo - hi))
    inter = float(np.prod(np.clip(hi - lo, 0, None)))
    area = lambda r: float(np.prod(np.maximum(r[1] - r[0], 1.0)))  # noqa: E731
    return gap, inter / min(area(a), area(b))


def split(D: Drawing) -> list:
    """Предметы на листе. Связные куски туши (у наброска линия рвётся, пунктир — россыпь кусков); кусок,
    чья рамка заметно перекрывается с рамкой другого или почти касается её, — тот же предмет. Предметы
    мельче 15% самого крупного или с меньше чем 5 линиями — помарки. Один предмет — [D]."""
    raw = D.raw if D.raw is not None else D.lines
    r = max(1, int(round(0.002 * D.size)))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    big = cv2.dilate(D.ink.astype(np.uint8), k)
    n, lab = cv2.connectedComponents(big, connectivity=8)
    H, W = lab.shape
    own = []
    for l in raw:
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 9)[:, None]
        xi = np.clip(np.round(q[:, 0]).astype(int), 0, W - 1)
        yi = np.clip(np.round(q[:, 1]).astype(int), 0, H - 1)
        v = lab[yi, xi]
        v = v[v > 0]
        own.append(int(np.bincount(v).argmax()) if len(v) else 0)
    groups = {}
    for i, c in enumerate(own):
        groups.setdefault(c, []).append(i)
    boxes = []
    for c, ids in groups.items():
        p = np.array([q for i in ids for q in (raw[i]["a"], raw[i]["b"])])
        boxes.append([(p.min(0), p.max(0)), ids, [c]])
    merged = True
    while merged:
        merged = False
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                ra, rb = boxes[a][0], boxes[b][0]
                da, db = np.hypot(*(ra[1] - ra[0])), np.hypot(*(rb[1] - rb[0]))
                gap, cover = _bbox_gap(ra, rb)
                # заметное перекрытие — один предмет; вплотную — только мелкий кусок к крупному
                # (два соседних куба на листе часто касаются рамками)
                if cover >= 0.3 or (gap <= 0.02 * max(da, db) and min(da, db) < 0.5 * max(da, db)):
                    boxes[a] = [(np.minimum(ra[0], rb[0]), np.maximum(ra[1], rb[1])), boxes[a][1] + boxes[b][1], boxes[a][2] + boxes[b][2]]
                    del boxes[b]
                    merged = True
                    break
            if merged:
                break
    diag = [float(np.hypot(*(b[0][1] - b[0][0]))) for b in boxes]
    keep = [b for b, d in zip(boxes, diag) if d >= 0.15 * max(diag) and len(b[1]) >= 5]
    if len(keep) <= 1 or len(D.lines) < 8:
        return [D]
    if len(keep) <= 1:
        return [D]
    # порядок чтения: по строкам (рамки, что перекрываются по высоте, — одна строка), в строке слева направо
    keep.sort(key=lambda b: float(b[0][0][1]))
    rows = []
    for b in keep:
        if rows and b[0][0][1] < np.mean([(c[0][0][1] + c[0][1][1]) / 2 for c in rows[-1]]):
            rows[-1].append(b)
        else:
            rows.append([b])
    keep = [b for row in rows for b in sorted(row, key=lambda c: float(c[0][0][0]))]
    out = []
    for k_, (rb, ids, comps) in enumerate(keep):
        ink = D.ink * np.isin(lab, comps)
        lines = [raw[i] for i in sorted(ids)]
        pts = np.array([p for l in lines for p in (l["a"], l["b"])])
        size = float(np.hypot(*np.ptp(pts, 0))) or 1.0
        lines = [l for l in lines if l["len"] >= max(12.0, 0.03 * size)]
        dt = cv2.distanceTransform((1 - ink).astype(np.uint8), cv2.DIST_L2, 3)
        out.append(Drawing(f"{D.path}{OBJ_SEP}{k_}", lines, ink, dt, size, (pts.max(0) + pts.min(0)) / 2, ink.shape, [raw[i] for i in ids]))
    return out


def load_key(key: str) -> Drawing:
    """Рисунок по ключу: файл или предмет на листе («файл::objK»)."""
    if OBJ_SEP in key:
        base, k = key.rsplit(OBJ_SEP, 1)
        return split(load(base))[int(k)]
    return load(key)


# ---------- форма ----------
@dataclass
class Spec:
    """Форма: куб или нет и список срезов: ("corner", знаки×3) или ("edge", ось, знаки×2)."""

    cube: bool
    cuts: tuple = ()

    @property
    def n(self):
        return 11 + sum(cut_params(c) for c in self.cuts)

    def kind(self, x) -> str:
        """Название формы — по её строению, а не по описанию: клин — это и коробка с диагональным срезом, и
        коробка с двумя срезами вдоль одного ребра в другой тройке осей; форма одна и та же."""
        if not self.cuts:
            return "cube" if self.cube else "box"
        faces = polyhedron(x, self)
        # полоска грани в доли процента (срез почти по диагонали) — не грань: это клин
        def area(poly):
            c = poly.mean(0)
            return 0.5 * float(np.linalg.norm(sum(np.cross(poly[i] - c, poly[(i + 1) % len(poly)] - c) for i in range(len(poly)))))

        ar = [area(poly) for n, poly in faces]
        faces = [f for f, a in zip(faces, ar) if a >= 0.03 * max(ar)]
        if len(faces) == 5:
            return "wedge"
        cut = [len(poly) for n, poly in faces if np.abs(n).max() < 1 - 1e-9]
        if len(cut) >= 2:
            return "cut_two"
        if len(cut) == 1:
            return "cut_corner" if cut[0] == 3 else "cut_edge"
        return "box"


def cut_params(c) -> int:
    """Параметров у среза: угол — 3 доли, ребро — 2, клин — 0 (срез точно по диагонали грани)."""
    return 3 if c[0] == "corner" else 2 if c[0] == "edge" else 0


def frac(z):
    return 0.02 + 0.98 / (1 + np.exp(-np.asarray(z)))


def box_faces(d):
    """Грани коробки: (нормаль наружу, вершины по кругу)."""
    faces = []
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        for s in (-1, 1):
            n = np.zeros(3)
            n[ax] = s
            q = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3)
                p[ax] = s * d[ax] / 2
                p[o[0]] = u * d[o[0]] / 2
                p[o[1]] = v * d[o[1]] / 2
                q.append(p)
            faces.append((n, np.array(q)))
    return faces


def clip(faces, a, b):
    """Отсечь многогранник плоскостью a·x + b ≤ 0 (внутри): грани обрезаются, добавляется грань среза."""
    out, cut = [], []
    for n, poly in faces:
        sd = poly @ a + b
        q = []
        for k in range(len(poly)):
            p0, p1, s0, s1 = poly[k], poly[(k + 1) % len(poly)], sd[k], sd[(k + 1) % len(poly)]
            if s0 <= 0:
                q.append(p0)
            if (s0 < 0) != (s1 < 0) and abs(s0 - s1) > 1e-12:
                x = p0 + (p1 - p0) * (s0 / (s0 - s1))
                q.append(x)
                cut.append(x)
        if len(q) >= 3:
            out.append((n, np.array(q)))
    if len(cut) >= 3:
        C = np.array(cut)
        u = []
        for p in C:
            if not any(np.linalg.norm(p - w) < 1e-9 for w in u):
                u.append(p)
        if len(u) >= 3:
            C = np.array(u)
            nn = a / np.linalg.norm(a)
            c0 = C.mean(0)
            e1 = C[0] - c0
            e1 /= np.linalg.norm(e1) or 1
            e2 = np.cross(nn, e1)
            ang = np.arctan2((C - c0) @ e2, (C - c0) @ e1)
            out.append((nn, C[np.argsort(ang)]))
    return out


def cut_plane(c, d, u):
    """Плоскость среза в координатах предмета: угол (знаки s, доли u по трём рёбрам) или ребро (ось, знаки, доли по двум)."""
    if c[0] == "corner":
        s = np.array(c[1], float)
        e = u * d
        return s / e, -((d / 2) @ (1 / e) - 1)
    ax, s = c[1], c[2]
    if c[0] == "wedge":
        u = np.ones(2)
    o = [k for k in range(3) if k != ax]
    nvec = np.zeros(3)
    rhs = -1.0
    for k, a in enumerate(o):
        e = u[k] * d[a]
        nvec[a] = s[k] / e
        rhs += (d[a] / 2) / e
    return nvec, -rhs


def unpack(x, spec: Spec):
    a, b = (0.0, 0.0) if spec.cube else (x[0], x[1])
    d = np.exp([a, b, -(a + b)])
    R = Rotation.from_rotvec(x[2:5]).as_matrix()
    return d, R, x[5:8], np.exp(x[8]), x[9:11]


def polyhedron(x, spec: Spec):
    """Грани многогранника в координатах предмета."""
    d = unpack(x, spec)[0]
    faces = box_faces(d)
    k = 11
    for c in spec.cuts:
        m = cut_params(c)
        a, b = cut_plane(c, d, frac(x[k:k + m]))
        faces = clip(faces, a, b)
        k += m
    return faces


def edges3d(x, spec: Spec) -> list:
    """Рёбра предмета в его собственных координатах (для 3D-вида на странице)."""
    E: dict = {}
    for _, poly in polyhedron(x, spec):
        for k in range(len(poly)):
            p0, p1 = poly[k], poly[(k + 1) % len(poly)]
            if np.linalg.norm(p1 - p0) < 1e-9:
                continue
            ka, kb = tuple(np.round(p0, 7)), tuple(np.round(p1, 7))
            E.setdefault((ka, kb) if ka <= kb else (kb, ka), [p0.tolist(), p1.tolist()])
    return list(E.values())


def project(x, spec: Spec):
    """Рёбра на картинке: A, B (концы), видимость; вершины на картинке (уникальные) и их видимость."""
    d, R, t, f, p = unpack(x, spec)
    faces = polyhedron(x, spec)
    vis_f = []
    for n, poly in faces:
        nc = R @ n
        cc = R @ poly.mean(0) + t
        vis_f.append(nc @ (-cc) > 0)
    E: dict = {}
    for fi, (n, poly) in enumerate(faces):
        for k in range(len(poly)):
            p0, p1 = poly[k], poly[(k + 1) % len(poly)]
            if np.linalg.norm(p1 - p0) < 1e-9:
                continue
            # округлённые координаты — только чтобы узнать одно ребро в двух гранях; сами концы — точные
            # (иначе округление съедает маленькие шаги подгонки, и она не видит, как невязка зависит от размеров)
            ka, kb = tuple(np.round(p0, 7)), tuple(np.round(p1, 7))
            key = (ka, kb) if ka <= kb else (kb, ka)
            if key not in E:
                E[key] = [(p0, p1) if ka <= kb else (p1, p0), []]
            E[key][1].append(fi)
    if len(E) < 6:
        return None  # от формы почти ничего не осталось (второй срез отрезал всё)
    A3, B3, vis = [], [], []
    for (p0, p1), fs in E.values():
        A3.append(p0)
        B3.append(p1)
        vis.append(any(vis_f[i] for i in fs))
    A3, B3 = np.array(A3), np.array(B3)
    to_cam = lambda X: X @ R.T + t  # noqa: E731
    Ac, Bc = to_cam(A3), to_cam(B3)
    if (Ac[:, 2] <= 1e-6).any() or (Bc[:, 2] <= 1e-6).any():
        return None
    A = p + f * Ac[:, :2] / Ac[:, 2:3]
    B = p + f * Bc[:, :2] / Bc[:, 2:3]
    # вершины: уникальные концы рёбер
    keys = {}
    for P2, P3 in ((A, A3), (B, B3)):
        for q2, q3, v in zip(P2, P3, vis):
            kk = tuple(np.round(q3, 7))
            if kk not in keys:
                keys[kk] = [q2, False]
            keys[kk][1] = keys[kk][1] or bool(v)
    P = np.array([v[0] for v in keys.values()])
    Pv = np.array([v[1] for v in keys.values()])
    return A, B, np.array(vis), P, Pv


class Topo:
    """Строение формы при данных параметрах, чтобы не отсекать многогранник заново на каждом шаге подгонки:
    вершина — пересечение трёх плоскостей (граней), ребро — пара вершин и две его грани. Пока строение не
    меняется (срез остаётся срезом того же угла или ребра), вершины при новых параметрах — решения систем 3×3
    сразу для всех вершин. Плоскости: 6 граней коробки (ось, сторона), затем срезы."""

    def __init__(self, x, spec: Spec):
        self.spec = spec
        Nn, off = self.planes(x)
        faces = polyhedron(x, spec)
        V, vkey = [], {}
        fverts, fplane = [], []
        for n, poly in faces:
            # плоскость грани
            pi = int(np.argmin([abs(n @ (Nn[k] / np.linalg.norm(Nn[k])) - 1) + abs(Nn[k] @ poly[0] + off[k]) for k in range(len(Nn))]))
            ids = []
            for q in poly:
                kk = tuple(np.round(q, 7))
                if kk not in vkey:
                    vkey[kk] = len(V)
                    V.append(q)
                ids.append(vkey[kk])
            # повторы подряд (вырожденная грань) — убрать
            ids = [v for i, v in enumerate(ids) if v != ids[i - 1]] if len(ids) > 1 else ids
            if len(ids) < 3:
                continue  # вырожденная грань (срез ровно через ребро)
            fverts.append(ids)
            fplane.append(pi)
        V = np.array(V)
        # три независимые плоскости на вершину
        vpl = []
        for v in V:
            on = [k for k in range(len(Nn)) if abs(Nn[k] @ v + off[k]) < 1e-6 * max(1.0, np.linalg.norm(Nn[k]))]
            trip = None
            for a, b, c in itertools.combinations(on, 3):
                M = np.array([Nn[a], Nn[b], Nn[c]])
                if abs(np.linalg.det(M / np.linalg.norm(M, axis=1)[:, None])) > 1e-6:
                    trip = (a, b, c)
                    break
            vpl.append(trip)
        self.ok = all(t is not None for t in vpl) and len(fverts) >= 4
        self.vpl = np.array([t if t else (0, 1, 2) for t in vpl])
        E = {}
        for fi, ids in enumerate(fverts):
            for i in range(len(ids)):
                a, b = ids[i], ids[(i + 1) % len(ids)]
                if a == b:
                    continue
                key = (min(a, b), max(a, b))
                E.setdefault(key, []).append(fi)
        self.edges = np.array(list(E.keys())) if E else np.zeros((0, 2), int)
        self.efaces = [fs for fs in E.values()]
        self.fverts, self.fplane = fverts, fplane
        self.nv = len(V)
        # для векторного расчёта: середины граней — матрица усреднения, у ребра — две его грани
        self.Fm = np.zeros((len(fverts), len(V)))
        for fi, ids in enumerate(fverts):
            self.Fm[fi, ids] = 1.0 / len(ids)
        self.ef = np.array([(fs + fs)[:2] for fs in self.efaces]) if self.efaces else np.zeros((0, 2), int)
        self.fplane_a = np.array(fplane, int)

    def planes(self, x):
        d = unpack(x, self.spec)[0]
        Nn, off = [], []
        for ax in range(3):
            for sgn in (-1, 1):
                n = np.zeros(3)
                n[ax] = sgn
                Nn.append(n)
                off.append(-d[ax] / 2)
        k = 11
        for c in self.spec.cuts:
            m = cut_params(c)
            a, b = cut_plane(c, d, frac(x[k:k + m]))
            Nn.append(a)
            off.append(b)
            k += m
        return np.array(Nn), np.array(off)

    def vertices(self, x):
        Nn, off = self.planes(x)
        M = Nn[self.vpl]  # V×3×3
        rhs = -off[self.vpl]  # V×3
        return np.linalg.solve(M, rhs[..., None])[..., 0]

    def project(self, x):
        """То же, что project(), но быстро: A, B, видимость рёбер, вершины на картинке и их видимость."""
        d, R, t, f, p = unpack(x, self.spec)
        try:
            V = self.vertices(x)
        except np.linalg.LinAlgError:
            return None
        Nn, _ = self.planes(x)
        Vc = V @ R.T + t
        if (Vc[:, 2] <= 1e-6).any():
            return None
        P = p + f * Vc[:, :2] / Vc[:, 2:3]
        n = Nn[self.fplane_a]
        nc = (n / np.linalg.norm(n, axis=1)[:, None]) @ R.T
        vis_f = (nc * -(self.Fm @ Vc)).sum(1) > 0
        vis = vis_f[self.ef].any(1)
        A, B = P[self.edges[:, 0]], P[self.edges[:, 1]]
        Pv = np.zeros(self.nv, bool)
        Pv[self.edges[vis].ravel()] = True
        return A, B, vis, P, Pv

    def matches(self, x, tol=1e-6) -> bool:
        """Строение то же, что при точном отсечении (иначе — построить заново)."""
        try:
            V = self.vertices(x)
        except np.linalg.LinAlgError:
            return False
        faces = polyhedron(x, self.spec)
        W = np.unique(np.round(np.vstack([poly for n, poly in faces]), 6), axis=0)
        if len(W) != self.nv:
            return False
        return bool(np.abs(np.sort(np.round(V, 6), axis=0) - np.sort(W, axis=0)).max() < 1e-4)


# ---------- невязки ----------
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
    return dt[y0, x0] * (1 - fx) * (1 - fy) + dt[y0, x0 + 1] * fx * (1 - fy) + dt[y0 + 1, x0] * (1 - fx) * fy + dt[y0 + 1, x0 + 1] * fx * fy


def bounds(spec: Spec):
    """Пределы параметров: размеры не больше чем в ~4,5 раза друг от друга, доли среза — от почти нуля до целого."""
    n = spec.n
    lo = np.full(n, -np.inf)
    hi = np.full(n, np.inf)
    lo[0:2], hi[0:2] = -1.5, 1.5
    lo[8], hi[8] = np.log(50.0), np.log(1e6)
    # срез — заметная грань: не меньше 12% ребра (иначе крошечный срез «объясняет» чуть неверно нарисованный угол)
    lo[11:], hi[11:] = np.log((0.12 - 0.02) / (1.0 - 0.12)), 5.0
    return lo, hi


class Fit:
    def __init__(self, D: Drawing, spec: Spec, w_model: float = 1.0):
        self.D, self.spec, self.w_model = D, spec, w_model
        self.s = 0.01 * D.size  # единица невязки — 1% размера рисунка
        self.cap = 8.0  # дальше 8% — «не моя линия», вклад постоянен
        L = D.lines
        tt = np.linspace(0.08, 0.92, 9)
        self.drawn = np.array([l["a"] + (l["b"] - l["a"]) * u for l in L for u in tt]) if L else np.zeros((0, 2))
        self.w_drawn = np.repeat([np.sqrt(l["len"] / D.size) for l in L], len(tt)) if L else np.zeros(0)
        self.p0 = D.center.copy()
        self.n_res = MAX_EDGES * len(EDGE_T) + len(self.drawn) + 3

    def residuals(self, x):
        if getattr(self, "topo", None) is None:
            self.topo = Topo(x, self.spec)
        pr = self.topo.project(x) if self.topo is not None and self.topo.ok else project(x, self.spec)
        if pr is None:
            return np.full(self.n_res, 50.0)
        A, B, vis, _, _ = pr
        # поровну точек на каждое видимое ребро (как часть ребра, а не доля общей длины: иначе при изменении
        # размеров точки скачком перебегают между рёбрами, и подгонка не понимает, куда двигаться)
        r1 = np.zeros(MAX_EDGES * len(EDGE_T))
        ne = min(len(A), MAX_EDGES)
        Q = A[:ne, None, :] + (B[:ne] - A[:ne])[:, None, :] * EDGE_T[None, :, None]
        v = np.minimum(sample_dt(self.D.dt, Q.reshape(-1, 2)) / self.s, self.cap).reshape(ne, -1) * vis[:ne, None]
        r1[: ne * len(EDGE_T)] = self.w_model * v.ravel()
        r2 = np.minimum(seg_dist(self.drawn, A, B).min(1) / self.s, self.cap) * self.w_drawn if len(self.drawn) else np.zeros(0)
        f = np.exp(x[8])
        pri = [0.3 * (x[9] - self.p0[0]) / self.D.size, 0.3 * (x[10] - self.p0[1]) / self.D.size, 0.5 * np.log(f / (1.5 * self.D.size))]
        return np.concatenate([r1, r2, pri])

    def cost(self, x):
        r = self.residuals(x)
        return float(np.sum(np.where(np.abs(r) <= 1, r**2, 2 * np.abs(r) - 1)))

    def run(self, x0, stages=((5, 6, 7, 0, 1), None), nfev=300):
        x = x0.copy()
        self.topo = Topo(x, self.spec)
        for free in stages:
            idx = np.arange(self.spec.n) if free is None else np.array(free)
            if self.spec.cube:
                idx = idx[(idx != 0) & (idx != 1)]

            def fun(z):
                y = x.copy()
                y[idx] = z
                return self.residuals(y)

            lo, hi = bounds(self.spec)
            z0 = np.clip(x[idx], lo[idx] + 1e-6, hi[idx] - 1e-6)
            r = least_squares(fun, z0, bounds=(lo[idx], hi[idx]), loss=getattr(self, "loss", "soft_l1"), f_scale=getattr(self, "f_scale", 1.0), diff_step=1e-3, max_nfev=nfev)
            x[idx] = r.x
        if self.topo is not None and not self.topo.matches(x):
            # строение сменилось по ходу подгонки (срезы пересеклись по-другому) — досчитать точно
            self.topo = Topo(x, self.spec)
        return x, self.cost(x)


# ---------- начала ----------
def fit_k(lines, k, seed=1):
    """k направлений рёбер (k-средних по удвоенному углу, затем уточнение точек схода)."""
    if len(lines) < k + 2:
        return None
    S = np.array([[*l["a"], *l["b"]] for l in lines], float)
    c = S.reshape(-1, 2).mean(0)
    sc = np.ptp(S.reshape(-1, 2), 0).max() / 2 or 1
    N = (S - np.r_[c, c]) / sc
    w = np.array([l["len"] for l in lines])
    th = np.arctan2(N[:, 3] - N[:, 1], N[:, 2] - N[:, 0])
    X = np.c_[np.cos(2 * th), np.sin(2 * th)]
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(10):
        cen = [X[rng.choice(len(X), p=w / w.sum())]]
        for _k in range(k - 1):
            d2 = np.min([((X - q) ** 2).sum(1) for q in cen], axis=0) * w
            cen.append(X[rng.choice(len(X), p=d2 / d2.sum())] if d2.sum() > 0 else X[0])
        lab = np.argmin([((X - q) ** 2).sum(1) for q in cen], axis=0)
        for _it in range(15):
            if min((lab == j).sum() for j in range(k)) < 2:
                break
            V = [vp_fit(N[lab == j], w[lab == j]) for j in range(k)]
            new = np.argmin(np.array([sin_to(N, v) for v in V]), axis=0)
            if (new == lab).all():
                break
            lab = new
        if min((lab == j).sum() for j in range(k)) < 2:
            continue
        V = [vp_fit(N[lab == j], w[lab == j]) for j in range(k)]
        E = np.array([sin_to(N, v) for v in V])
        cost = float((w * E.min(0) ** 2).sum())
        if best is None or cost < best[0]:
            best = (cost, V, [w[lab == j].sum() for j in range(k)])
    if best is None:
        return None
    out = []
    for v in best[1]:
        if abs(v[2]) * 1e4 < np.hypot(v[0], v[1]):
            out.append({"pt": None, "dir": (v[:2] / np.hypot(v[0], v[1])).tolist()})
        else:
            out.append({"pt": (v[:2] / v[2] * sc + c).tolist(), "dir": None})
    return out, best[2]


def init_from_three(D: Drawing, V, f_mul=1.0):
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
        dv = np.r_[np.array(v["pt"]) - p, f] if v["pt"] is not None else np.r_[np.array(v["dir"]), 0.0]
        dirs.append(dv / np.linalg.norm(dv))
    U, _, Vt = np.linalg.svd(np.array(dirs).T)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        R[:, 2] *= -1
    Z = f * 1.5 / D.size
    x = np.zeros(11)
    x[2:5] = Rotation.from_matrix(R).as_rotvec()
    x[5:8] = Z * np.r_[(D.center - p) / f, 1.0]
    x[8] = np.log(f)
    x[9:11] = p
    return x


def frames(D: Drawing, n_hyp: int = 4000, top: int = 6, seed: int = 1):
    key = (n_hyp, top, seed)
    cache = D.__dict__.setdefault("_frames", {})
    if key not in cache:
        cache[key] = _frames(D, n_hyp, top, seed)
    return cache[key]


def _frames(D: Drawing, n_hyp: int = 4000, top: int = 6, seed: int = 1):
    """Тройки перпендикулярных направлений рёбер (поворот и фокус камеры), которым подчиняется больше всего
    длины нарисованных линий. Устойчиво к лишним линиям (рёбрам среза): они не тянут ответ, а просто не
    попадают в подсчёт. Пара линий → точка схода; две точки при центре взгляда p → фокус и третья точка."""
    L = D.lines
    if len(L) < 4:
        return []
    a = np.array([l["a"] for l in L], float)
    b = np.array([l["b"] for l in L], float)
    ln = np.array([l["len"] for l in L])
    hl = np.cross(np.c_[a, np.ones(len(L))], np.c_[b, np.ones(len(L))])  # однородные прямые
    mid = (a + b) / 2
    dirs = (b - a) / ln[:, None]
    # допуск по углу: конец линии может уйти на ~2 px от прямой на точку схода, но не меньше 1°
    tol = np.maximum(np.sin(np.radians(1.0)), 2.0 / (ln / 2))
    rng = np.random.default_rng(seed)
    w = ln / ln.sum()
    centers = [D.center, np.array([D.shape[1] / 2, D.shape[0] / 2])]

    def inl(v):
        """Доля длины линий, идущих в точку v (однородную)."""
        u = v[:2][None] - mid * v[2]
        u = u * np.sign(v[2] if abs(v[2]) > 1e-12 else 1.0)
        nu = np.linalg.norm(u, axis=1)
        sn = np.abs(dirs[:, 0] * u[:, 1] - dirs[:, 1] * u[:, 0]) / np.maximum(nu, 1e-12)
        return sn <= tol

    hyps = []
    for _ in range(n_hyp):
        i, j, k, m = rng.choice(len(L), 4, replace=False, p=w)
        v1, v2 = np.cross(hl[i], hl[j]), np.cross(hl[k], hl[m])
        for p in centers:
            # направления в камере: точка (x, y, 1) → (x − p, f) или направление (dx, dy, 0)
            def ray(v, f):
                r = np.r_[v[:2] - p * v[2], f * v[2]]
                return r / (np.linalg.norm(r) or 1)

            # f² = −(v1 − p)·(v2 − p) для конечных точек; если одна бесконечна — f не определить, берём 1,5 размера
            if abs(v1[2]) > 1e-9 and abs(v2[2]) > 1e-9:
                q1, q2 = v1[:2] / v1[2] - p, v2[:2] / v2[2] - p
                f2 = -(q1 @ q2)
                if f2 <= 0:
                    continue
                f = np.sqrt(f2)
            else:
                f = 1.5 * D.size
            d1, d2 = ray(v1, f), ray(v2, f)
            if abs(d1 @ d2) > 0.1:
                continue
            d2 = d2 - d1 * (d1 @ d2)
            d2 /= np.linalg.norm(d2)
            d3 = np.cross(d1, d2)
            V = [np.r_[f * d[:2] + p * d[2], d[2]] for d in (d1, d2, d3)]
            m1, m2, m3 = inl(V[0]), inl(V[1]), inl(V[2])
            score = float(ln[m1 | m2 | m3].sum() / ln.sum())
            # у видимого предмета нарисованы все три направления: тройка, где одному направлению не подчиняется
            # ни одной линии, — не поза предмета (у клина так побеждает пара «ось + наклонная грань»);
            # за два ребра у направления — небольшой бонус
            cnt = (m1.sum(), m2.sum(), m3.sum())
            bonus = (1.0 if min(cnt) >= 1 else 0.0) + 0.15 * sum(c >= 2 for c in cnt)
            hyps.append((score + bonus, np.array([d1, d2, d3]).T, f, p.copy()))
    # направление, у которого нарисована одна линия (у клина так бывает с двумя направлениями из трёх):
    # точку схода через одну линию не построить, но при заданных p и f точка перпендикулярного направления
    # лежит на известной прямой — её пересечение с этой линией и даёт вторую точку
    fs = [k * D.size for k in (0.8, 1.2, 1.8, 2.7, 4.0)]
    for _ in range(n_hyp // 2):
        i, j, k = rng.choice(len(L), 3, replace=False, p=w)
        v1 = np.cross(hl[i], hl[j])
        for p in centers:
            for f in fs:
                if abs(v1[2]) > 1e-9:
                    nvec = v1[:2] / v1[2] - p
                    ortho = np.r_[nvec, -(nvec @ p) + f * f]
                else:
                    ortho = np.r_[v1[:2], -(v1[:2] @ p)]
                v2 = np.cross(hl[k], ortho)

                def ray(v):
                    r = np.r_[v[:2] - p * v[2], f * v[2]]
                    return r / (np.linalg.norm(r) or 1)

                d1, d2 = ray(v1), ray(v2)
                if abs(d1 @ d2) > 0.05:
                    continue
                d2 = d2 - d1 * (d1 @ d2)
                d2 /= np.linalg.norm(d2)
                d3 = np.cross(d1, d2)
                V = [np.r_[f * d[:2] + p * d[2], d[2]] for d in (d1, d2, d3)]
                m1, m2, m3 = inl(V[0]), inl(V[1]), inl(V[2])
                score = float(ln[m1 | m2 | m3].sum() / ln.sum())
                cnt = (m1.sum(), m2.sum(), m3.sum())
                bonus = (1.0 if min(cnt) >= 1 else 0.0) + 0.15 * sum(c >= 2 for c in cnt)
                hyps.append((score + bonus, np.array([d1, d2, d3]).T, f, p.copy()))
    hyps.sort(key=lambda h: -h[0])
    out = []
    for h in hyps:
        # разные позы (с точностью до симметрий коробки — перестановки и знаки осей)
        if any(np.abs(np.abs(h[1].T @ o[1]).max(1) - 1).max() < 0.01 and abs(np.log(h[2] / o[2])) < 0.15 for o in out):
            continue
        out.append(h)
        if len(out) >= top:
            break
    return out


def frame_start(D: Drawing, R, f, p):
    if np.linalg.det(R) < 0:
        R = R.copy()
        R[:, 2] *= -1
    x = np.zeros(11)
    x[2:5] = Rotation.from_matrix(R).as_rotvec()
    Z = f * 1.5 / D.size
    x[5:8] = Z * np.r_[(D.center - p) / f, 1.0]
    x[8] = np.log(f)
    x[9:11] = p
    return x


def frontal_frames(D: Drawing) -> list:
    """Начала для фронтального вида (грань к зрителю, одноточечная перспектива): горизонтальные и вертикальные рёбра
    параллельны (их точки схода в бесконечности), остальные сходятся в одну точку — она же центр взгляда. Тройки
    направлений по точкам схода такой вид находят плохо (две точки — в бесконечности), и подгонка застревает в
    «тонкой коробке» по внешнему прямоугольнику. Поворот — по средним горизонтали и вертикали, ось вглубь — на точку
    схода остальных линий; центр взгляда — в ней и на полпути к ней от середины рисунка, три объектива."""
    L = [l for l in D.lines if l["len"] >= 0.04 * D.size]
    if len(L) < 6:
        return []
    ang = np.array([np.degrees(np.arctan2(l["d"][1], l["d"][0])) % 180 for l in L])
    w = np.array([l["len"] for l in L])
    hz = (ang < 12) | (ang > 168)
    vt = np.abs(ang - 90) < 12
    rest = ~(hz | vt)
    if hz.sum() < 2 or vt.sum() < 2 or rest.sum() < 2:
        return []
    segs = np.array([np.r_[l["a"], l["b"]] for l, m in zip(L, rest) if m], float)
    v = vp_fit(segs, w[rest])
    if abs(v[2]) < 1e-9:
        return []
    vp = v[:2] / v[2]
    if np.linalg.norm(vp - D.center) > 3 * D.size:
        return []
    # горизонталь — средний (по длине) наклон почти горизонтальных линий
    h = np.radians(np.average(np.where(ang[hz] > 90, ang[hz] - 180, ang[hz]), weights=w[hz]))
    out = []
    for pp in (vp, (vp + D.center) / 2):
        for fm in (1.2, 2.0, 3.5):
            f = fm * D.size
            z = np.r_[(vp - pp) / f, 1.0]
            z /= np.linalg.norm(z)
            hx = np.r_[np.cos(h), np.sin(h), 0.0]
            x = hx - (hx @ z) * z
            x /= np.linalg.norm(x)
            y = np.cross(z, x)
            out.append((np.column_stack([x, y, z]), f, pp.copy()))
    return out


def starts(D: Drawing):
    """Начала: тройки направлений, которым подчиняется больше всего линий (устойчиво к линиям среза), затем
    три направления по всем линиям при трёх фокусах и с поворотами на ±15°, и все тройки из четырёх."""
    out = [frame_start(D, R, f, p) for _, R, f, p in frames(D)]
    if FRONTAL_STARTS:
        out += [frame_start(D, R, f, p) for R, f, p in frontal_frames(D)]
    triples = []
    f3 = fit_k(D.lines, 3)
    if f3:
        triples.append(f3[0])
    f4 = fit_k(D.lines, 4)
    if f4:
        for comb in itertools.combinations(range(4), 3):
            triples.append([f4[0][j] for j in comb])
    for ti, V in enumerate(triples):
        for fm in (1.0, 0.6, 1.7) if ti == 0 else (1.0,):
            x0 = init_from_three(D, V, fm)
            out.append(x0)
            if ti == 0 and fm == 1.0:
                R0 = Rotation.from_rotvec(x0[2:5])
                for ax in range(3):
                    for sg in (-1, 1):
                        x1 = x0.copy()
                        x1[2:5] = (Rotation.from_rotvec(np.eye(3)[ax] * sg * np.radians(15)) * R0).as_rotvec()
                        out.append(x1)
    return out


def fit_spec(D: Drawing, spec: Spec, inits, keep=2, nfev_quick=40):
    """Все начала — коротко, лучшие keep — до конца."""
    quick = []
    for x0 in inits:
        F = Fit(D, spec)
        x, cost = F.run(x0, stages=((5, 6, 7, 0, 1), None), nfev=nfev_quick)
        quick.append((cost, x))
    quick.sort(key=lambda q: q[0])
    best = None
    fulls = []
    for _, x0 in quick[:keep]:
        F = Fit(D, spec)
        x, cost = F.run(x0, stages=(None,))
        fulls.append((cost, x))
        if best is None or cost < best[1]:
            best = (x, cost, spec)
    # другие позы коробки — начала для срезов (у срезанной формы лучшая коробка часто повёрнута не так)
    best = best + (sorted(fulls, key=lambda q: q[0]) + quick[keep:],) if best else None
    return best


# ---------- срезы ----------
CORNERS = [tuple(s) for s in itertools.product((-1, 1), repeat=3)]
EDGES = [(ax, s) for ax in range(3) for s in itertools.product((-1, 1), repeat=2)]


def cut_support(D: Drawing, x, spec: Spec) -> float:
    """Доля длины видимых рёбер в плоскостях срезов, лежащих на туши: срез принимается, только если его рёбра
    нарисованы (сдвинутый угол не даёт третьей линии среза — срез его не объяснит). Видимые рёбра среза —
    и края самой грани среза, и края соседних граней, если грань среза смотрит от зрителя."""
    d = unpack(x, spec)[0]
    planes = []
    k = 11
    for c in spec.cuts:
        m = cut_params(c)
        planes.append(cut_plane(c, d, frac(x[k:k + m])))
        k += m
    pr = project(x, spec)
    if pr is None or not planes:
        return 0.0
    A, B, vis, _, _ = pr
    # концы рёбер в координатах предмета — по проекции не восстановить, поэтому пересчитываем рёбра заново
    faces = polyhedron(x, spec)
    seen = {}
    for n, poly in faces:
        for i in range(len(poly)):
            p0, p1 = poly[i], poly[(i + 1) % len(poly)]
            on = any(abs(a @ p0 + b) < 1e-7 and abs(a @ p1 + b) < 1e-7 for a, b in planes)
            ka, kb = tuple(np.round(p0, 7)), tuple(np.round(p1, 7))
            seen[(ka, kb) if ka <= kb else (kb, ka)] = seen.get((ka, kb) if ka <= kb else (kb, ka), False) or on
    flags = list(seen.values())
    tol = max(5.0, 0.025 * D.size)
    other = [k2 for k2 in range(len(A)) if k2 < len(flags) and not flags[k2]]
    tot = cov = 0.0
    for k2 in range(len(A)):
        if k2 >= len(flags) or not flags[k2] or not vis[k2]:
            continue
        q = A[k2] + (B[k2] - A[k2]) * np.linspace(0.1, 0.9, 17)[:, None]
        # только части ребра среза в стороне от рёбер коробки: там тушь может дать лишь сам срез
        # (у сдвинутого угла линии лежат рядом с рёбрами коробки — срез их не объясняет)
        if other:
            far = seg_dist(q, A[other], B[other]).min(1) > 1.5 * tol
            q = q[far]
        if not len(q):
            continue
        L = float(np.linalg.norm(B[k2] - A[k2])) * len(q) / 17
        tot += L
        cov += L * float((sample_dt(D.dt, q) <= tol).mean())
    return cov / tot if tot else 0.0


ALL_CUTS = [("corner", s) for s in CORNERS] + [("edge", ax, s) for ax, s in EDGES] + [("wedge", ax, s) for ax, s in EDGES]


def cut_inits(kind: str, m: int):
    """Начальные глубины среза (в логитах долей ребра: −0,6 ≈ 0,37, 0,4 ≈ 0,6, 3 ≈ почти целиком). Кроме
    равных — и неравные: у среза ребра один край бывает мелким, а другой — почти во всю грань."""
    if kind == "edge":
        base = [(-0.6, -0.6), (3.0, 3.0)]
        return base + [(-0.6, 3.0), (3.0, -0.6), (0.4, 0.4)]
    base = [(-0.6,) * 3, (0.4,) * 3]
    return base + [(2.0, -0.6, -0.6), (-0.6, 2.0, -0.6), (-0.6, -0.6, 2.0)]


def cut_candidates(D: Drawing, x0, spec0: Spec, cube: bool, nfev=10):
    """Каждое место ещё одного среза от позы x0: подгонка только самого среза (2–3 параметра, дёшево)."""
    out = []
    k0 = spec0.n
    for c in ALL_CUTS:
        if c in spec0.cuts:
            continue
        spec = Spec(cube, spec0.cuts + (c,))
        m = cut_params(c)
        if m == 0:
            # клин: срез точно по диагонали — подгонять нечего, только оценить
            F = Fit(D, spec)
            out.append((F.cost(x0[:k0]), x0[:k0].copy(), spec))
            continue
        for u0 in cut_inits(c[0], m):
            F = Fit(D, spec)
            x, cst = F.run(np.r_[x0[:k0], u0], stages=(list(range(k0, k0 + m)),), nfev=nfev)
            out.append((cst, x, spec))
    return out


PARALLEL = os.environ.get("SK_PARALLEL") == "1"
# отбор гипотез среза: первого и второго (сколько подгонять с фиксированным поворотом, сколько — целиком)
REFINE1 = dict(top=8, wide=12, wedges=5, per_pose=10)
REFINE2 = dict(top=6, wide=16)
_DCACHE: dict = {}


def _cands_job(args):
    path, xp, spec0, cube = args
    if path not in _DCACHE:
        _DCACHE.clear()
        _DCACHE[path] = load_key(path)
    return cut_candidates(_DCACHE[path], xp, spec0, cube)


def _fit_job(args):
    path, x, spec, free, nfev = args
    if path not in _DCACHE:
        _DCACHE.clear()
        _DCACHE[path] = load_key(path)
    return Fit(_DCACHE[path], spec).run(x, stages=(free,), nfev=nfev)


_POOL = None


def fit_many(D: Drawing, jobs):
    """Независимые подгонки (рисунок, x, форма, свободные параметры, шагов): по ядрам процессора, если можно."""
    global _POOL
    if PARALLEL and len(jobs) > 4:
        from concurrent.futures import ProcessPoolExecutor

        if _POOL is None:
            _POOL = ProcessPoolExecutor(max_workers=os.cpu_count() or 2)
        return list(_POOL.map(_fit_job, jobs, chunksize=max(1, len(jobs) // (4 * (os.cpu_count() or 2)))))
    return [Fit(D, spec).run(x, stages=(free,), nfev=nfev) for _, x, spec, free, nfev in jobs]


def refine(D: Drawing, cands, top=4, wide=12, wedges=3, nfev_mid=80, per_pose=0):
    """Отбор в три ступени. 1) wide лучших по подгонке одного среза (и лучший клин от каждой позы — у клина
    своя квота: его гипотеза оценена от позы коробки без подгонки размеров) — подгонка размеров, положения,
    камеры и среза при фиксированном повороте; 2) top лучших — всё вместе (nfev_mid шагов); 3) лучший — до конца."""
    if cands and isinstance(cands[0], list):
        # гипотезы по позам: невязка «до подгонки размеров» у разных поз несравнима (у точной позы коробка ещё
        # не подогнана под срез и проигрывает), поэтому от каждой позы — свои лучшие, плюс лучшие в целом
        groups = cands
        cands = [q for g in groups for q in g]
        srt = sorted(cands, key=lambda q: q[0])
        pick = srt[:wide]
        for g in groups:
            # от позы — per_pose разных мест среза (у каждого — лучшее из начал): копии одного места пользы не дают
            seen = set()
            for q in sorted(g, key=lambda q: q[0]):
                if len(seen) >= per_pose:
                    break
                if q[2].cuts in seen:
                    continue
                seen.add(q[2].cuts)
                if not any(q is c for c in pick):
                    pick.append(q)
    else:
        srt = sorted(cands, key=lambda q: q[0])
        pick = srt[:wide]
    seen_pose = set()
    for q in srt:
        if q[2].cuts and q[2].cuts[-1][0] == "wedge":
            key = tuple(np.round(q[1][2:5], 3))
            if key in seen_pose or any(q is c for c in pick):
                continue
            seen_pose.add(key)
            pick.append(q)
            if len(seen_pose) >= wedges:
                break
    jobs = [(D.path, x, spec, [0, 1, 5, 6, 7, 8, 9, 10] + list(range(11, spec.n)), 20) for cst, x, spec in pick]
    fixed_rot = [(c, x, j[2]) for (x, c), j in zip(fit_many(D, jobs), jobs)]
    fixed_rot.sort(key=lambda q: q[0])
    # разнообразие: копии одной гипотезы (та же поза пришла из разных начал) не занимают все места —
    # не больше двух одинаковых срезов
    chosen, count = [], {}
    for q in fixed_rot:
        k = q[2].cuts
        if count.get(k, 0) >= 2 or any(k == c[2].cuts and abs(q[0] - c[0]) < 0.01 * c[0] + 0.05 for c in chosen):
            continue
        count[k] = count.get(k, 0) + 1
        chosen.append(q)
        if len(chosen) >= top:
            break
    jobs = [(D.path, x, spec, None, nfev_mid) for cst, x, spec in chosen]
    mid = [(c, x, j[2]) for (x, c), j in zip(fit_many(D, jobs), jobs)]
    cst, x, spec = min(mid, key=lambda q: q[0])
    F = Fit(D, spec)
    x, cst = F.run(x, stages=(None,))
    return x, cst, spec




def wedge_direct(D: Drawing, cube: bool, n_frames: int = 6):
    """Клин — прямо от троек направлений, а не от позы коробки: у клина коробка «сплющивается» до одной грани, и
    от неё клин уже не найти. От каждой тройки (поворот и камера) — все 12 положений клина; подгоняются размеры,
    положение и камера при этом повороте."""
    jobs = []
    for _, R, f, p in frames(D, top=10)[:n_frames]:
        x0 = frame_start(D, R, f, p)
        for c in ALL_CUTS:
            if c[0] == "wedge":
                jobs.append((D.path, x0, Spec(cube, (c,)), [5, 6, 7, 0, 1, 8, 9, 10], 25))
    if not jobs:
        return []
    return [(c, x, j[2]) for (x, c), j in zip(fit_many(D, jobs), jobs)]


def try_cuts(D: Drawing, base, cube: bool, framed=(), max_cuts: int = 2, n_poses: int = 10, force: bool = False):
    """Срезы. Поза коробки, искажённая срезом, — главная беда, поэтому место среза ищется от нескольких поз
    коробки сразу, а выбирается по невязке «коробка + срез», а не голой коробки. Срез принимается, только если
    объясняет рисунок намного лучше и его рёбра нарисованы; затем так же — второй срез."""
    x0, cost0, spec0, others = base
    poses = [x0] + list(framed)[:n_poses]
    groups = []
    if PARALLEL and len(poses) > 1:
        # позы независимы — по ядрам процессора (в приложении один рисунок за раз)
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=min(len(poses), os.cpu_count() or 2)) as ex:
            for part in ex.map(_cands_job, [(D.path, xp, spec0, cube) for xp in poses]):
                groups.append(part)
    else:
        for xp in poses:
            groups.append(cut_candidates(D, xp, spec0, cube))
    groups.append(wedge_direct(D, cube))
    x, cst, spec = refine(D, groups, **REFINE1)
    # второй проход: поза коробки от найденной формы со срезом точнее, чем у голой коробки, — места среза
    # перебираются ещё раз от неё (срез, подогнанный к неверной позе, бывает не того размера и не там)
    x2, c2, s2 = refine(D, cut_candidates(D, x[:spec0.n], spec0, cube), **REFINE1)
    if c2 < cst:
        x, cst, spec = x2, c2, s2

    def gains(new, old):
        # и во сколько раз, и на сколько: мелкое улучшение уже хорошо объяснённого рисунка — не повод для среза
        return new < CUT_GAIN * old and old - new > CUT_ABS

    one = (x, cst, spec)
    one_ok = force or (gains(cst, cost0) and cut_support(D, x, spec) >= CUT_SUPPORT)
    if max_cuts < 2:
        return one if one_ok else None
    # второй срез ищется всегда: у формы с двумя срезами первый в одиночку часто не даёт нужного выигрыша
    # (второй остаётся необъяснённым); пара принимается, если вместе — намного лучше коробки (и одного среза)
    x2, c2, s2 = refine(D, cut_candidates(D, x, spec, cube), **REFINE2)
    two_ok = gains(c2, cst if one_ok else cost0) and cut_support(D, x2, s2) >= CUT_SUPPORT
    if two_ok:
        return (x2, c2, s2)
    return one if one_ok else None


def framed_poses(D: Drawing, cube: bool):
    """Позы по тройкам направлений: поворот как у тройки (он устойчив к линиям среза), подгоняются только
    положение, размеры и камера — голая коробка не успевает повернуться, подстраиваясь под срез."""
    out = []
    for _, R, f, p in frames(D, top=10):
        x0 = frame_start(D, R, f, p)
        F = Fit(D, Spec(cube))
        x, c = F.run(x0, stages=((5, 6, 7, 0, 1, 8, 9, 10),), nfev=40)
        out.append((c, x))
    out.sort(key=lambda q: q[0])
    return [q[1] for q in out]


def best_model(D: Drawing, cube: bool, inits, allow_cuts: bool = True, force_cut: bool = False):
    """force_cut — пользователь сказал «со срезом»: лучшая форма со срезом, даже если коробка объясняет рисунок
    не хуже (тогда линии среза, не легшие на неё, — ошибки)."""
    base = fit_spec(D, Spec(cube), inits)
    if base is None:
        return None
    if not allow_cuts:
        return base[:3]
    # рисунок коробкой объяснён — срезы не нужны (дёшево и без лишних гипотез)
    if not force_cut and base[1] <= 0.02 * len(D.lines) * 9 + 2:
        return base[:3]
    cut = try_cuts(D, base, cube, framed=framed_poses(D, cube), force=force_cut)
    if cut is not None:
        BEST_BASE[D.path] = base[:3]  # для проверки двусмысленности «срез или угол не на месте»
        return cut
    return base[:3]


BEST_BASE: dict = {}


def _angle(v, w) -> float:
    return float(np.degrees(np.arccos(min(1.0, abs(v @ w) / (np.linalg.norm(v) * np.linalg.norm(w) + 1e-9)))))


# Пороги «неверной линии» (подобраны по подогнанным моделям: синтетика аккуратная и грубая, половина рисунков —
# подбор, половина — проверка; sketch3d/tune.py). Допуск — доля размера рисунка; «в стороне» — больше a допусков;
# «повёрнута» — угол больше th и конец ушёл больше b допусков (у линий от 12% рисунка).
STRICTNESS = {
    # набросок: двойные штрихи, вынос за угол, нажим — линии гуляют, ошибка должна выбиваться из этого
    "sketch": dict(T=0.025, a=1.3, th=3.2, b=0.75),
    # аккуратный рисунок: строже
    "clean": dict(T=0.02, a=1.3, th=3.2, b=0.5),
    # грубый набросок: дрожь одиночного штриха — до 4°; тревог вдвое меньше ценой части находок (HISTORY.md, этап 24)
    "rough": dict(T=0.03, a=1.3, th=4.0, b=0.75),
}
STRICT = os.environ.get("SK_STRICT", "sketch")


def blend(table: dict, strict):
    """Значение для строгости: ступень («clean» / «sketch» / «rough») — как есть; плавная «s:x» (0 — аккуратный,
    1 — набросок, 2 — грубый) — между соседними ступенями по прямой. Числа и кортежи чисел."""
    if isinstance(strict, str) and strict.startswith("s:"):
        x = min(max(float(strict[2:]), 0.0), 2.0)
        lo, hi = ("clean", "sketch") if x <= 1 else ("sketch", "rough")
        t = x if x <= 1 else x - 1
        a, b = table[lo], table[hi]
        if isinstance(a, tuple):
            return tuple(u + (v - u) * t for u, v in zip(a, b))
        return a + (b - a) * t
    return table.get(strict, table["sketch"])


def strict_params(strict) -> dict:
    """Допуски «неверной линии» для строгости (STRICTNESS; плавная — между ступенями)."""
    if isinstance(strict, str) and strict.startswith("s:"):
        return {k: blend({n: STRICTNESS[n][k] for n in STRICTNESS}, strict) for k in STRICTNESS["sketch"]}
    return STRICTNESS.get(strict, STRICTNESS["sketch"])  # «auto» разрешается в analyze_drawing (style.py)
CLIP_RAYS = os.environ.get("SK_CLIP_RAYS", "1") == "1"  # хвост линии за углом ребра (слившийся луч) — не в отступе
EXTRA = float(os.environ.get("SK_EXTRA", "2"))  # линия дальше стольких допусков от всех рёбер — «лишняя»


def _wmed(v, w) -> float:
    o = np.argsort(v)
    v, w = np.asarray(v, float)[o], np.asarray(w, float)[o]
    c = np.cumsum(w)
    return float(v[np.searchsorted(c, c[-1] / 2)])


def bad_lines(D: Drawing, A, B, strict: str | None = None, skip=frozenset()):
    """Неверные линии. Ребро судится по согласию своих штрихов (медиана, взвешенная по длине): у наброска на
    ребро приходится несколько штрихов, случайный разброс у них разный, а ошибка сдвигает их одинаково. Вынос за
    угол — приём рисования, а не ошибка: рёбра модели удлиняются на OVERSHOOT размера рисунка. Короткий хвостик
    у самого угла и склейка двух рёбер на одной прямой — не ошибки."""
    P = strict_params(strict or STRICT)
    size = D.size
    tol0 = max(5.0, 0.025 * size)
    tol = max(5.0, P["T"] * size)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    corners = np.vstack([A, B])
    A, B = A - u_ * OVERSHOOT * size, B + u_ * OVERSHOOT * size
    by: dict = {}
    for k, l in enumerate(D.lines):
        if k in skip:
            continue  # вспомогательные построения — не штрихи рёбер
        q = np.array([l["a"] + (l["b"] - l["a"]) * u for u in np.linspace(0, 1, 11)])
        dist = seg_dist(q, A, B)
        e = int(np.argmin(dist.mean(0)))
        r = float(dist[:, e].max())
        if CLIP_RAYS:
            # ребро и луч от его угла к точке схода часто сливаются в одну линию: хвост за углом — построение,
            # судится только часть линии на ребре (если она покрывает хотя бы половину ребра)
            d_ = B[e] - A[e]
            L2 = float(d_ @ d_) + 1e-9
            tq = (q - A[e]) @ d_ / L2
            q2 = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 41)[:, None]
            t2 = (q2 - A[e]) @ d_ / L2
            inside = (t2 >= 0) & (t2 <= 1)
            if (tq < 0).any() or (tq > 1).any():
                if inside.any() and float(np.ptp(t2[inside])) >= 0.5 and (dist[:, e][(tq < 0) | (tq > 1)].max() > 2 * tol0):
                    r = float(seg_dist(q2[inside], A[e][None], B[e][None]).max())
        w = l["b"] - l["a"]
        ang = _angle(B[e] - A[e], w)
        par = [j for j in range(len(A)) if _angle(B[j] - A[j], w) <= 1.5]
        if len(par) >= 2:
            dp = dist[:, par]
            if dp.min(1).max() <= tol0 and len(set(dp.argmin(1).tolist())) >= 2:
                continue
        if l["len"] < 0.08 * size and np.min(np.linalg.norm(corners - (l["a"] + l["b"]) / 2, axis=1)) < 0.06 * size:
            continue
        by.setdefault(e, []).append((k, l, r, ang))
    bad = []
    for e, fs in by.items():
        w = [f[1]["len"] for f in fs]
        r, ang, ln = _wmed([f[2] for f in fs], w), _wmed([f[3] for f in fs], w), max(w)
        if not (r > P["a"] * tol or (ang > P["th"] and ln >= 0.12 * size and r > P["b"] * tol)):
            continue
        for k, l, rk, ak in fs:
            ea = float(seg_dist(np.atleast_2d(l["a"]), A[e][None], B[e][None])[0, 0])
            eb = float(seg_dist(np.atleast_2d(l["b"]), A[e][None], B[e][None])[0, 0])
            bad.append({"line": k, "off": rk, "angle": ak, "edge": e, "a": l["a"].tolist(), "b": l["b"].tolist(), "off_a": ea, "off_b": eb, "tol": tol})
    return bad


def extra_lines(D: Drawing, A, B, bad: list) -> list:
    """Лишние линии: дальше EXTRA допусков от всех рёбер модели (с выносом за угол) и не отмеченные ошибкой —
    закорючки, посторонние штрихи, линии, которые модель не объясняет. Их длинные верные соседи по ребру
    «перевешивают» в общем суждении, поэтому о них — отдельная заметка, а не молчание."""
    tol = max(5.0, 0.025 * D.size)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A, B = A - u_ * OVERSHOOT * D.size, B + u_ * OVERSHOOT * D.size
    done = {b["line"] for b in bad}
    out = []
    for k, l in enumerate(D.lines):
        if k in done:
            continue
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
        r = float(seg_dist(q, A, B).min(1).mean())
        if r > EXTRA * tol:
            out.append({"line": k, "off": r, "a": l["a"].tolist(), "b": l["b"].tolist()})
    return out


# ---------- разбор ----------
INTENTS = ("auto", "cube", "box", "cut", "boxes", "vps")  # что нарисовано: не знаю / куб / коробка / со срезом / несколько коробок / только точки схода


def analyze(path: str, cuts: bool = True, cube_intent: bool = False, strict: str | None = None, intent: str = "auto", anchors=None, edits=None) -> dict:
    """Разбор листа. Один предмет — его разбор; несколько (у каждого своя камера: на учебном листе кубы
    рисуют с разных точек) — {"objects": [разбор каждого], ...}. edits — правки линий пользователя (load)."""
    D = load(path, edits)
    objs = split(D)
    if len(objs) == 1:
        r = analyze_drawing(D, cuts, cube_intent, strict, intent, anchors=[a[1] for a in (anchors or []) if a[0] == 0])
        if PARTS and intent in ("auto", "boxes") and not anchors and r.get("kind") == "boxes" and len(r.get("bad", [])) >= PARTS_MIN_BAD:
            # несколько коробок с общей камерой не сошлись — может, это предметы вплотную, у каждого свой поворот
            rp = analyze_parts(D, cuts, strict)
            if rp is not None:
                # сравнение — по баллу (как его видит пользователь): он учитывает, насколько промахнулась каждая линия,
                # а не только сколько их (у несошедшихся коробок «повёрнуто на 85°» — одна линия, как и «на 4°»)
                from sketch3d.explain import explain_sheet
                from sketch3d.score import score_sheet

                r["unchecked"] = unchecked_ink(D, [r])
                sb = (score_sheet(r, explain_sheet(r), False) or {}).get("score", 0)
                sp = (score_sheet(rp, explain_sheet(rp), False) or {}).get("score", 0)
                # по частям — только если они заметно повёрнуты друг к другу: почти ровные должна объяснить общая камера
                # (synth_multi/0026: сдвинутый угол при общей камере, части «повёрнуты» на 8,5° — ошибка пропадала)
                if sp > sb and rp["parts_angle"] >= PARTS_MIN_ANGLE:
                    rp["parts_vs_boxes"] = {"boxes_bad": len(r["bad"]), "boxes_score": sb, "parts_score": sp}
                    return rp
        r["unchecked"] = unchecked_ink(D, [r])
        return r
    res = []
    for oi, O in enumerate(objs):
        r = analyze_drawing(O, cuts, cube_intent, strict, intent, anchors=[a[1] for a in (anchors or []) if a[0] == oi])
        pts = np.array([p for l in O.lines for p in (l["a"], l["b"])])
        r["bbox"] = [pts.min(0).tolist(), pts.max(0).tolist()]
        res.append(r)
    return {"objects": res, "lines": len(D.lines), "size": D.size, "image": [int(D.shape[1]), int(D.shape[0])], "unchecked": unchecked_ink(D, res)}


PARTS = os.environ.get("SK_PARTS", "1") == "1"  # «несколько коробок» не сошлись — разбор по частям, у каждой своя камера
PARTS_MIN_BAD = 3  # …если у них столько неверных линий и больше
PARTS_MIN_ANGLE = float(os.environ.get("SK_PARTS_MIN_ANGLE", "10"))  # …и части повёрнуты друг к другу хотя бы на столько
PARTS_U = 0.4  # часть годится, если её форма не объясняет не больше такой доли линий (выбор — по баллу)
PARTS_ANGLE = float(os.environ.get("SK_PARTS_ANGLE", "5"))  # части повёрнуты друг к другу больше — замечание


def _explained(D: Drawing, r: dict) -> set:
    """Линии D, лежащие на рёбрах разбора r (с выносом за угол)."""
    A, B = np.array(r["A"], float), np.array(r["B"], float)
    u = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u * OVERSHOOT * D.size, B + u * OVERSHOOT * D.size
    tol = max(5.0, 0.025 * D.size)
    out = set()
    for k, l in enumerate(D.lines):
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 9)[:, None]
        if seg_dist(q, A2, B2).min(1).max() <= tol:
            out.add(k)
    return out


def analyze_parts(D: Drawing, cuts: bool, strict) -> dict | None:
    """Предметы вплотную (стенка и коробка рядом), у каждого свой поворот: линии делятся на две группы по месту
    (2-средних по серединам, с весом по длине); общее ребро — линия, которая обоими концами упирается в линии другой
    группы, — в обеих. Каждая часть разбирается отдельно, как предметы на листе. None, если части не разбираются."""
    Ms = np.array([(l["a"] + l["b"]) / 2 for l in D.lines])
    w = np.array([l["len"] for l in D.lines])
    if len(Ms) < 10:
        return None
    # начала — две самые далёкие друг от друга середины; 20 шагов k-средних
    i0 = int(np.argmax(np.linalg.norm(Ms - Ms.mean(0), axis=1)))
    i1 = int(np.argmax(np.linalg.norm(Ms - Ms[i0], axis=1)))
    C_ = Ms[[i0, i1]].astype(float)
    for _ in range(20):
        lab = np.argmin(((Ms[:, None] - C_[None]) ** 2).sum(2), 1)
        if (lab == 0).sum() < 4 or (lab == 1).sum() < 4:
            return None
        C_ = np.array([np.average(Ms[lab == j], axis=0, weights=w[lab == j]) for j in range(2)])
    tol = max(5.0, 0.025 * D.size)
    groups = []
    for j in range(2):
        mine = [k for k in range(len(D.lines)) if lab[k] == j]
        ends = np.array([p for k in mine for p in (D.lines[k]["a"], D.lines[k]["b"])])
        # общее ребро (из другой группы) упирается в линии этой группы обоими концами (сверху и снизу)
        shared = [k for k in range(len(D.lines)) if lab[k] != j and max(np.linalg.norm(ends - D.lines[k]["a"], axis=1).min(), np.linalg.norm(ends - D.lines[k]["b"], axis=1).min()) <= 2 * tol]
        groups.append(sorted(set(mine) | set(shared)))
    res = []
    for keep in groups:
        Dk = _subset(D, keep)
        r = analyze_drawing(Dk, cuts, False, strict, "auto", _auto=False)
        if "A" not in r or unexplained_share(r) > PARTS_U:
            return None
        pts = np.array([p for l in Dk.lines for p in (l["a"], l["b"])])
        r["bbox"] = [pts.min(0).tolist(), pts.max(0).tolist()]
        r["part_lines"] = keep
        res.append(r)
    res.sort(key=lambda r: r["bbox"][0][0])
    out = {"objects": res, "parts": True, "lines": len(D.lines), "size": D.size, "image": [int(D.shape[1]), int(D.shape[0])], "unchecked": unchecked_ink(D, res)}
    # предметы одной сцены обычно стоят ровно друг к другу: тогда у них общие точки схода. Насколько повёрнуты
    # (оси коробки можно переназвать — наименьший угол по 24 поворотам куба); заметно — замечание, как «своя камера»
    ang = rel_angle(np.array(res[0]["R"]), np.array(res[1]["R"]))
    out["parts_angle"] = ang
    # для стендов (bench/synth_multi): неверные линии и «своя камера» — как у нескольких коробок
    out["bad"] = [b for o in res for b in o.get("bad", [])]
    out["own_camera"] = [{"box": 1, "angle": ang, "flag": bool(ang > PARTS_ANGLE), "cost_own": 0.0}]
    return out


def rel_angle(R0, R1) -> float:
    """Угол между поворотами двух коробок с точностью до переназывания осей (24 поворота куба), градусы."""
    from itertools import permutations, product

    best = 180.0
    for perm in permutations(range(3)):
        for sg in product((-1, 1), repeat=3):
            S = np.zeros((3, 3))
            for i, (j, g) in enumerate(zip(perm, sg)):
                S[j, i] = g
            if np.linalg.det(S) < 0:
                continue
            M = R0.T @ R1 @ S
            best = min(best, float(np.degrees(np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1)))))
    return best


def unchecked_ink(D: Drawing, objs: list) -> list:
    """Тушь, которую проверка не учла: не легла ни на одну проверенную линию и ни на одно ребро модели (с выносом
    за угол). Это штрихи, не распознанные как прямые (кривые, слишком короткие), и отброшенные куски («помарки»).
    Возвращает рамки заметных мест (от 4% размера рисунка)."""
    H, W = D.shape
    cover = np.zeros((H, W), np.uint8)
    tol = max(4.0, 0.015 * D.size)
    for o in objs:
        segs = [(a, b) for a, b in o.get("drawn", []) + o.get("guide_segs", [])]
        if "A" in o:
            A, B = np.array(o["A"], float), np.array(o["B"], float)
            u = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
            A, B = A - u * OVERSHOOT * D.size, B + u * OVERSHOOT * D.size
            segs += list(zip(A.tolist(), B.tolist()))
        for a, b in segs:
            cv2.line(cover, tuple(int(round(v)) for v in a), tuple(int(round(v)) for v in b), 1, 1)
    dist = cv2.distanceTransform((1 - cover).astype(np.uint8), cv2.DIST_L2, 3)
    left = ((D.ink > 0) & (dist > tol)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(left, np.ones((5, 5), np.uint8)), connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if np.hypot(w, h) >= max(15.0, 0.04 * D.size) and int(left[lab == i].sum()) >= 20:
            out.append({"bbox": [[float(x), float(y)], [float(x + w), float(y + h)]], "px": int(left[lab == i].sum())})
    out.sort(key=lambda q: -q["px"])
    return out[:12]


def objects_of(r: dict) -> list:
    """Разборы предметов: у листа с одним предметом — он сам."""
    return r["objects"] if "objects" in r else [r]


def analyze_boxes(D: Drawing, inits, strict, out: dict, anchors=None) -> dict:
    """Несколько коробок с одной камерой (multi.py): общий поворот и объектив, у каждой коробки свои размеры."""
    from sketch3d.multi import fit_multi, single

    base = fit_spec(D, Spec(False), inits)
    if base is None:
        out["error"] = "no-fit"
        return out
    poses = [base[0]] + [q[1] for q in base[3]] + framed_poses(D, False)
    from sketch3d.multi import split_poses

    K, x, cost, M = fit_multi(D, poses, extra=split_poses(D))
    prs = M.project(x)
    if any(pr is None for pr in prs):
        out["error"] = "no-fit"  # коробка ушла за камеру — разбора нет, а не падение
        return out
    own = []
    if K >= 2:
        # своя камера: какая-то коробка нарисована со своими точками схода (повёрнута относительно остальных)
        from sketch3d.multi import own_camera

        own = own_camera(D, x, K, cost)
        for o in own:
            # заметно лучше по сумме или в разы лучше при маленькой невязке (аккуратный рисунок, мало линий)
            o["flag"] = bool(o["angle"] > OWN_ANGLE and ((o["ratio"] < OWN_RATIO and o["gain"] > OWN_GAIN) or (o["ratio"] < OWN_RATIO2 and o["gain"] > OWN_GAIN2)))
    anchor_info = None
    if anchors:
        # опорные рёбра: направления — общие точки схода, положение — ребро какой-то из коробок
        from sketch3d.anchor import check_multi

        free_bad = [b["line"] for b in bad_lines(D, np.vstack([pr[0] for pr in prs]), np.vstack([pr[1] for pr in prs]), strict)]
        x, anchor_info, M = check_multi(D, K, x, anchors, strict=strict or STRICT, free_bad=free_bad)
        prs = M.project(x)
    if REFIT and not anchor_info:
        # «как надо» — без неверных линий (как у одной коробки)
        A0 = np.vstack([pr[0] for pr in prs])
        B0 = np.vstack([pr[1] for pr in prs])
        bad0 = bad_lines(D, A0, B0, strict)
        drop = {b["line"] for b in bad0}
        tot = sum(l["len"] for l in D.lines) or 1.0
        if bad0 and sum(D.lines[k]["len"] for k in drop) <= 0.4 * tot:
            from sketch3d.multi import MultiFit

            M2 = MultiFit(replace(D, lines=[l for k, l in enumerate(D.lines) if k not in drop]), K)
            x, _ = M2.run(x, nfev=100)
            prs = M2.project(x)
    if LOO and not anchor_info:
        # ничего не выбилось — не поглотили ли коробки ошибку (как у одной коробки)?
        if not bad_lines(D, np.vstack([pr[0] for pr in prs]), np.vstack([pr[1] for pr in prs]), strict):
            from sketch3d.multi import loo_search as multi_loo

            lo = multi_loo(D, K, x, strict)
            if lo is not None:
                x, Ml = lo
                prs = Ml.project(x)
    A = np.vstack([pr[0] for pr in prs])
    B = np.vstack([pr[1] for pr in prs])
    vis = np.concatenate([pr[2] for pr in prs])
    P = np.vstack([pr[3] for pr in prs])
    box_of = np.concatenate([[k] * len(pr[0]) for k, pr in enumerate(prs)])
    boxes = []
    for k in range(K):
        d, R, t, f, p = unpack(single(x, k), Spec(False))
        boxes.append({"dims": d.tolist(), "ratio": float(d.max() / d.min())})
    d, R, t, f, p = unpack(single(x, 0), Spec(False))
    tol = max(5.0, 0.025 * D.size)
    missing = []
    for k in range(len(A)):
        if not vis[k]:
            continue
        q = A[k] + (B[k] - A[k]) * np.linspace(0.15, 0.85, 15)[:, None]
        cov = float((sample_dt(D.dt, q) <= tol).mean())
        if cov < 0.5:
            missing.append({"edge": k, "cover": cov, "a": A[k].tolist(), "b": B[k].tolist()})
    out.update(
        kind="boxes" if K > 1 else "box",
        boxes=boxes,
        own_camera=own,
        box_of=box_of.tolist(),
        cost=cost,
        dims=boxes[0]["dims"],
        ratio=boxes[0]["ratio"],
        f=float(f),
        p=p.tolist(),
        R=R.tolist(),
        P=P.tolist(),
        A=A.tolist(),
        B=B.tolist(),
        visible=vis.tolist(),
        bad=(bad_b := [b for b in bad_lines(D, A, B, strict) if not anchor_info or b["line"] not in set(anchor_info["used"])]),
        extra=[e for e in extra_lines(D, A, B, bad_b) if not anchor_info or e["line"] not in set(anchor_info["used"])],
        anchor=anchor_info,
        missing=missing,
        tol=tol,
        drawn=[[l["a"].tolist(), l["b"].tolist()] for l in D.lines],
        alt=None,
        image=[int(D.shape[1]), int(D.shape[0])],
    )
    return out


REFIT = os.environ.get("SK_REFIT", "1") == "1"
# «своя камера» у коробки: подгонка с её собственным поворотом лучше общей во столько раз, на столько единиц
# невязки и поворот отличается больше чем на столько градусов (подобрано по synth_multi)
OWN_RATIO = float(os.environ.get("SK_OWN_RATIO", "0.8"))
OWN_GAIN = float(os.environ.get("SK_OWN_GAIN", "10"))
OWN_ANGLE = float(os.environ.get("SK_OWN_ANGLE", "3"))
OWN_RATIO2, OWN_GAIN2 = 0.5, 3.0  # или: в 2 раза лучше и хотя бы на 3


def refit_without(D: Drawing, x, spec: Spec, bad: list, max_share: float = 0.4):
    """Подгонка той же формы без неверных линий (если их не больше max_share длины линий рисунка)."""
    drop = {b["line"] for b in bad}
    tot = sum(l["len"] for l in D.lines) or 1.0
    if sum(D.lines[k]["len"] for k in drop) > max_share * tot or len(D.lines) - len(drop) < 6:
        return None
    D2 = replace(D, lines=[l for k, l in enumerate(D.lines) if k not in drop])
    x2, _ = Fit(D2, spec).run(x, stages=(None,), nfev=150)
    return x2


GUIDES = os.environ.get("SK_GUIDES", "1") == "1"
GUIDE_ANG = float(os.environ.get("SK_GUIDE_ANG", "3.0"))  # линия идёт в точку схода не хуже стольких градусов
GUIDE_FAR = float(os.environ.get("SK_GUIDE_FAR", "0.12"))  # и уходит от предмета хотя бы на такую долю рисунка
GUIDE_ANG2 = float(os.environ.get("SK_GUIDE_ANG2", "10"))  # небрежный луч у наброска: в точку схода не хуже стольких градусов,
GUIDE_FAR2 = float(os.environ.get("SK_GUIDE_FAR2", "0.15"))  # …если уходит от предмета дальше (сдвинутый угол — до ~0,11)
GUIDE_CORNER = os.environ.get("SK_GUIDE_CORNER", "1") == "1"  # дальний конец — угол с линией другого направления: не луч
GUIDE_OUT = float(os.environ.get("SK_GUIDE_OUT", "2.0"))  # кандидат до подгонки: конец дальше стольких «радиусов»
STYLE_NO_FAR = os.environ.get("SK_STYLE_NO_FAR", "1") == "1"  # «Авто»-строгость — без дальних линий (far_lines)


def vanishing(R, f, p):
    """Точки схода трёх осей предмета в однородных координатах (верно и для бесконечно далёких)."""
    return [np.r_[f * R[0, a] + p[0] * R[2, a], f * R[1, a] + p[1] * R[2, a], R[2, a]] for a in range(3)]


def guide_lines(D: Drawing, A, B, R, f, p, only=None, strict=None, others=None) -> set:
    """Вспомогательные построения: линия идёт в точку схода модели и заметно выходит за рёбра (луч от угла к
    точке схода, линия горизонта). Это не ребро, и как ребро она не проверяется. Повёрнутое ребро и рёбра у
    сдвинутого угла в точку схода не идут, поэтому ошибку это правило не прячет. only — проверить только эти линии
    (из списка lines рисунка D или отдельного списка). strict — строгость: у набросков луч прощается небрежнее.
    Линия, дальний от модели конец которой сходится углом с линией другого направления (others — все линии рисунка),
    — часть другого предмета (стенка рядом с коробкой), а не луч: луч кончается в пустоте или в точке схода."""
    if not GUIDES:
        return set()
    H = vanishing(R, f, p)
    tol = max(5.0, 0.025 * D.size)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u_ * OVERSHOOT * D.size, B + u_ * OVERSHOOT * D.size
    items = enumerate(D.lines) if only is None else only
    # у аккуратного рисунка точки схода модели точны — как раньше; у наброска — до GUIDE_ANG2 (плавно по строгости)
    ang2 = blend({"clean": GUIDE_ANG, "sketch": GUIDE_ANG2, "rough": GUIDE_ANG2}, strict or STRICT)
    out = set()
    pool = D.lines if others is None else others
    fam = lambda l_: int(np.argmin([_angle(h[:2] - (l_["a"] + l_["b"]) / 2 * h[2], l_["b"] - l_["a"]) for h in H]))  # noqa: E731

    def corner_far(l):
        # дальний от модели конец — у конца линии другого направления (угол предмета, а не луч в пустоту)
        ends = [l["a"], l["b"]]
        dfar = [float(seg_dist(np.atleast_2d(e), A2, B2).min()) for e in ends]
        e = ends[int(np.argmax(dfar))]
        if max(dfar) < 3 * tol:
            return False
        fk = fam(l)
        for o in pool:
            if o is l or o["len"] < 0.08 * D.size or _angle(o["b"] - o["a"], l["b"] - l["a"]) < 20:
                continue
            if min(np.linalg.norm(o["a"] - e), np.linalg.norm(o["b"] - e)) <= 1.5 * tol and fam(o) != fk:
                return True
        return False

    for k, l in items:
        if l["len"] < 0.08 * D.size:
            continue
        m = (l["a"] + l["b"]) / 2
        ang = min(_angle(h[:2] - m * h[2], l["b"] - l["a"]) for h in H)
        if ang > max(GUIDE_ANG, ang2):
            continue
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 21)[:, None]
        dq = seg_dist(q, A2, B2).min(1)
        far = float((dq > tol).mean())
        # и уходит далеко от предмета: повёрнутое ребро, под которое подстроилась модель, тоже может идти почти в
        # точку схода, но отходит от модели лишь на несколько процентов рисунка
        if GUIDE_CORNER and far >= 0.15 and corner_far(l):
            continue
        if far >= 0.15 and far * l["len"] >= 0.05 * D.size and dq.max() >= GUIDE_FAR * D.size and ang <= GUIDE_ANG:
            out.add(k)
        # небрежный луч: точка схода модели у наброска неточна, и луч в неё смотрит с ошибкой в несколько градусов;
        # зато он уходит от предмета дальше, чем рёбра даже у сдвинутого угла
        elif ang <= ang2 and far >= 0.5 and dq.max() >= GUIDE_FAR2 * D.size:
            out.add(k)
        elif ang2 > GUIDE_ANG and far >= 0.5 and _extends_edge(l, A, B, ang2, D.size):
            out.add(k)
    return out


def _extends_edge(l, A, B, ang, size) -> bool:
    """Линия начинается у угла модели и продолжает одно из его рёбер наружу, за угол (луч к точке схода от угла),
    отходя от угла хотя бы на 10% рисунка. Ребро у сдвинутого угла идёт вдоль коробки, а не прочь от неё."""
    ends = np.vstack([A, B])
    for s_, e_ in ((l["a"], l["b"]), (l["b"], l["a"])):
        dv = np.linalg.norm(ends - s_, axis=1)
        i = int(np.argmin(dv))
        V = ends[i]
        if dv[i] > 0.05 * size or np.linalg.norm(e_ - V) < 0.1 * size:
            continue
        u = e_ - V
        for a_, b_ in zip(A, B):
            if np.linalg.norm(a_ - V) < 1.0:
                w = a_ - b_
            elif np.linalg.norm(b_ - V) < 1.0:
                w = b_ - a_
            else:
                continue
            if float(u @ w) > 0 and _angle(u, w) <= ang:
                return True
    return False


def far_lines(D: Drawing) -> list:
    """Кандидаты в построения до всякой подгонки: линия, один конец которой далеко от скопления линий (дальше
    GUIDE_OUT медианных расстояний середин линий от их медианного центра). Луч к точке схода уходит из рисунка
    наружу; у рёбер так почти не бывает (замер на synth_guides: 77% лучей и 0,7% рёбер)."""
    if len(D.lines) < 8:
        return []
    M = np.array([(l["a"] + l["b"]) / 2 for l in D.lines])
    c = np.median(M, 0)
    r0 = float(np.median(np.linalg.norm(M - c, axis=1))) or 1.0
    return [k for k, l in enumerate(D.lines) if max(np.linalg.norm(l["a"] - c), np.linalg.norm(l["b"] - c)) > GUIDE_OUT * r0 and l["len"] > 0.3 * r0]


def _subset(D: Drawing, keep) -> Drawing:
    lines = [D.lines[k] for k in keep]
    pts = np.array([p for l in lines for p in (l["a"], l["b"])])
    return replace(D, lines=lines, size=float(np.hypot(*np.ptp(pts, 0))) or 1.0, center=(pts.max(0) + pts.min(0)) / 2)


def _seg(l):
    return [l["a"].tolist(), l["b"].tolist()]


class DropFit(Fit):
    """Подгонка без части рисунка: линии drop не тянут модель, рёбра модели drop_edges не ищут под собой тушь."""

    def __init__(self, D, spec, drop=(), drop_edges=()):
        super().__init__(D, spec)
        n = 9
        self.w_drawn = self.w_drawn.copy()
        for k in drop:
            self.w_drawn[k * n : (k + 1) * n] = 0.0
        self.drop_edges = [e for e in drop_edges if e < MAX_EDGES]

    def residuals(self, x):
        r = super().residuals(x)
        for e in self.drop_edges:
            r[e * len(EDGE_T) : (e + 1) * len(EDGE_T)] = 0.0
        return r


LOO = os.environ.get("SK_LOO", "1") == "1"
FEATS = os.environ.get("SK_FEATS", "0") == "1"  # признаки рёбер и углов для судьи (judge.py)
JUDGE = os.environ.get("SK_JUDGE", "1") == "1"  # судья добавляет находки, когда геометрия молчит (если модель есть)
LOO_GAIN = float(os.environ.get("SK_LOO_GAIN", "0.5"))  # без «виноватой» части невязка остального падает хотя бы вдвое
LOO_GAIN2 = float(os.environ.get("SK_LOO_GAIN2", "0.5"))  # …или хотя бы до LOO_GAIN2, если её штрихи мимо модели явно
LOO_STRONG = float(os.environ.get("SK_LOO_STRONG", "99"))  # «явно»: отклонение не меньше стольких допусков
LOO_SCAN = 0.8  # гипотезы до такой невязки запоминаются (LAST_LOO) — для подбора порогов
LAST_LOO: dict = {}


def loo_search(D: Drawing, x, spec: Spec, strict=None, skip=frozenset()):
    """Ошибка, которую модель «поглотила» (подстроила камеру так, что ни одна линия не вышла за допуск): по очереди
    убрать из подгонки одно ребро (его штрихи и само ребро) или один угол (три его ребра) и подогнать заново. Если
    без этой части остальной рисунок сходится намного лучше и её штрихи теперь явно мимо модели — это ошибка.
    Возвращает (x, неверные линии) лучшей такой гипотезы или None."""
    pr = project(x, spec)
    if pr is None:
        return None
    A, B, vis, P, _ = pr
    # штрихи по рёбрам (как в bad_lines)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u_ * OVERSHOOT * D.size, B + u_ * OVERSHOOT * D.size
    by: dict = {}
    for k, l in enumerate(D.lines):
        if k in skip:
            continue
        q = np.array([l["a"] + (l["b"] - l["a"]) * u for u in np.linspace(0, 1, 11)])
        by.setdefault(int(np.argmin(seg_dist(q, A2, B2).mean(0))), []).append(k)
    tot = sum(l["len"] for l in D.lines) or 1.0
    # гипотезы: ребро; угол (рёбра, сходящиеся в вершине)
    vid = lambda p: int(np.argmin(np.linalg.norm(P - p, axis=1)))  # noqa: E731
    ends = [(vid(A[e]), vid(B[e])) for e in range(len(A))]
    hyps = [[e] for e in range(len(A)) if vis[e] and e in by]
    for v in range(len(P)):
        es = [e for e in range(len(A)) if v in ends[e] and vis[e] and e in by]
        if len(es) >= 2:
            hyps.append(es)
    cands = []
    for es in hyps:
        drop = [k for e in es for k in by[e]]
        if sum(D.lines[k]["len"] for k in drop) > 0.35 * tot or len(D.lines) - len(drop) < 6:
            continue
        F = DropFit(D, spec, list(drop) + list(skip), es)  # построения — не в невязке: их постоянный вклад скрыл бы выигрыш
        c0 = F.cost(x)
        xe, ce = F.run(x, stages=(None,), nfev=60)
        if not (ce < LOO_SCAN * c0):
            continue
        pe = project(xe, spec)
        if pe is None:
            continue
        bad = bad_lines(D, pe[0], pe[1], strict, skip=skip)
        hit = [b for b in bad if b["line"] in set(drop)]
        if not hit:
            continue
        # насколько явно штрихи убранной части мимо модели: наибольшее отклонение в допусках
        strength = max(b["off"] / b["tol"] for b in hit)
        cands.append({"ratio": ce / c0, "strength": float(strength), "edges": list(es), "x": xe, "bad": bad})
    LAST_LOO[D.path] = [{"ratio": c["ratio"], "strength": c["strength"], "edges": c["edges"], "bad": [{"a": b["a"], "b": b["b"]} for b in c["bad"]]} for c in cands]
    ok = [c for c in cands if c["ratio"] < LOO_GAIN or (c["ratio"] < LOO_GAIN2 and c["strength"] >= LOO_STRONG)]
    if not ok:
        return None
    best = min(ok, key=lambda c: c["ratio"])
    return best["x"], best["bad"]


def cube_from_box(x, spec: Spec, spec_c: Spec):
    """«Как надо» для «не куб»: тот же брусок x при той же камере, но выбивающееся направление (дальше всех от двух
    других) — длиной как две другие (их среднее), от той же ближней грани. Это нарисованный предмет с исправленной
    длиной рёбер одного направления — то, что видно на рисунке как «укороти / удлини до сюда»; отдельно подогнанный куб
    может лечь совсем в другой поворот. Параметры для spec_c или None."""
    d, R, t, f, p = unpack(x, spec)
    med = float(np.median(d))
    a = int(np.argmax(np.abs(np.log(d / med))))
    side = float(np.sqrt(np.prod([d[i] for i in range(3) if i != a])))
    u = R[:, a] if (t + d[a] / 2 * R[:, a])[2] >= (t - d[a] / 2 * R[:, a])[2] else -R[:, a]  # от камеры вглубь
    c = t - d[a] / 2 * u + side / 2 * u  # ближняя грань на месте, середина куба — на полстороны за ней
    y = x.copy()
    y[0] = y[1] = 0.0
    y[5:8] = c / side  # всё — в стороне куба: картинка та же
    return y if project(y, spec_c) is not None else None


def report(D: Drawing, out: dict, x, spec: Spec, spec_c: Spec, cost, cost_c, xc, bad, guides, strict, intent, cube_intent, anchor_info=None) -> dict:
    """Итог разбора одной формы: модель x, неверные линии, построения → словарь для объяснений и приложения."""
    A, B, vis, P, Pv = project(x, spec)
    tol = max(5.0, 0.025 * D.size)
    d, R, t, f, p = unpack(x, spec)
    # двусмысленность: срез принят, но и простая коробка объясняет рисунок, отметив лишь 2–4 линии —
    # это либо срез, либо неверно нарисованный угол; по одной картинке замысел не узнать
    alt = None
    if intent == "auto" and spec.cuts and D.path in BEST_BASE:
        xb, cb, sb = BEST_BASE[D.path]
        prb = project(xb, sb)
        if prb is not None:
            bb = bad_lines(D, prb[0], prb[1], strict)
            if 2 <= len(bb) <= 4:
                alt = {"kind": "box", "bad": bb, "A": prb[0].tolist(), "B": prb[1].tolist(), "visible": prb[2].tolist()}
    missing = []
    for k in range(len(A)):
        if not vis[k]:
            continue
        q = A[k] + (B[k] - A[k]) * np.linspace(0.15, 0.85, 15)[:, None]
        cov = float((sample_dt(D.dt, q) <= tol).mean())
        if cov < 0.5:
            missing.append({"edge": k, "cover": cov, "a": A[k].tolist(), "b": B[k].tolist()})
    if guides:
        # куб или брусок — без построений: их постоянный вклад в невязку искажает сравнение
        cost = DropFit(D, spec, sorted(guides)).cost(x)
        # куб — от найденного fit_cube (он перебрал объективы и начала) и от бруска; лучший
        Fg = DropFit(D, spec_c, sorted(guides))
        xc, cost_c = min((Fg.run(x0, stages=(None,)) for x0 in (xc, x) if project(x0, spec_c) is not None), key=lambda q: q[1])
    ratio = float(d.max() / d.min())
    worse = (cost_c - cost) / max(cost, 1e-6)
    gain = cost_c - cost  # насколько брусок лучше куба, в единицах невязки
    # не куб: у чистого рисунка — куб объясняет его во много раз хуже; у живого наброска невязка и так велика,
    # поэтому — заметное вытягивание, которое брусок объясняет заметно лучше (пороги — по наброскам автора)
    not_cube = (worse > CUBE_COST and ratio > 1.2) or (ratio >= NC_RATIO and gain >= NC_GAIN) or (ratio >= 1.12 and gain >= NC_GAIN_STRONG)
    prc = project(xc, spec_c)
    bad_c = bad_lines(D, prc[0], prc[1], strict, skip=guides) if prc is not None else None
    weak = bad_c is not None and len(bad_c) < 2 and all(b["off"] < 2 * b["tol"] for b in bad_c)
    if NC_NEEDS_BAD and not_cube and weak and ratio < NC_BAD_MAX:
        # куб, как надо, ложится на все линии, кроме разве что одной чуть за допуском, — «не куб» не доказано (у наброска брусок
        # всегда объясняет разброс штрихов чуть лучше); остаётся мягкое «чуть вытянут». Только у небольшого вытягивания:
        # сильно вытянутый брусок (фронтальный вид, вырожденная подгонка) — «не куб», как раньше
        not_cube = False
    slight = not not_cube and ratio >= 1.15 and (gain >= 5 or worse >= 2)
    cube = None
    if cube_intent and prc is not None:
        # куб, как надо: та же камера и та же форма, но рёбра равны; неверные линии — относительно него
        Ac, Bc, visc, Pc, _ = prc
        cube = {"A": Ac.tolist(), "B": Bc.tolist(), "visible": visc.tolist(), "P": Pc.tolist(), "bad": bad_c}
        if not_cube and CUBE_SHOW_BOX and not spec.cuts:
            # показать — нарисованный брусок с исправленным направлением (тот же взгляд), а не отдельно подогнанный куб
            yb = cube_from_box(x, spec, spec_c)
            pb = project(yb, spec_c) if yb is not None else None
            if pb is not None:
                cube = {"A": pb[0].tolist(), "B": pb[1].tolist(), "visible": pb[2].tolist(), "P": pb[3].tolist(),
                        "bad": bad_lines(D, pb[0], pb[1], strict, skip=guides), "from_box": True}
    out.update(
        kind=spec.kind(x),
        cuts=[list(c[:1]) + [list(v) if isinstance(v, tuple) else v for v in c[1:]] for c in spec.cuts],
        not_cube=bool(not_cube),
        cube_slight=bool(slight),
        cube_worse=float(worse),
        cube_gain=float(gain),
        cube_model=cube,
        edges3d=edges3d(x, spec),
        t=list(map(float, unpack(x, spec)[2])),
        cost=cost,
        cost_cube=cost_c,
        dims=d.tolist(),
        ratio=ratio,
        f=float(f),
        p=p.tolist(),
        R=R.tolist(),
        P=P.tolist(),
        P_visible=Pv.tolist(),
        A=A.tolist(),
        B=B.tolist(),
        visible=vis.tolist(),
        bad=bad,
        anchor=anchor_info,
        extra=[e for e in extra_lines(D, np.asarray(A, float), np.asarray(B, float), bad) if (not anchor_info or e["line"] not in set(anchor_info["used"])) and e["line"] not in guides],
        guides=sorted(guides),
        guide_segs=[_seg(D.lines[k]) for k in sorted(guides)],
        missing=missing,
        tol=tol,
        drawn=[[l["a"].tolist(), l["b"].tolist()] for l in D.lines],
        alt=alt,
        image=[int(D.shape[1]), int(D.shape[0])],
    )
    return out


def _without_guides(D, cand, cuts, cube_intent, strict, intent, anchors):
    def run(drop):
        keep = [k for k in range(len(D.lines)) if k not in set(drop)]
        if len(keep) < 6:
            return None
        D2 = _subset(D, keep)
        r = analyze_drawing(D2, cuts, cube_intent, strict, intent, anchors, _stage=1)
        return (r, D2) if "A" in r else None

    res = run(cand)
    if res is None:
        return None
    r, D2 = res
    A, B = np.array(r["A"], float), np.array(r["B"], float)
    ver = guide_lines(D2, A, B, np.array(r["R"]), r["f"], np.array(r["p"]), only=[(k, D.lines[k]) for k in cand], strict=strict, others=D.lines)
    if not ver:
        return None
    if len(ver) < len(cand):
        res = run(sorted(ver))
        if res is None:
            return None
        r, D2 = res
    r["guide_segs"] = r.get("guide_segs", []) + [_seg(D.lines[k]) for k in sorted(ver)]
    r["size_with_guides"] = D.size
    return r


# ---------- только точки схода ----------
VP_TOL = {"sketch": 3.0, "clean": 2.0, "rough": 4.0}  # линия мимо своей точки схода больше стольких градусов — ошибка
VP_AXIS = 15.0  # линия дальше стольких градусов от всех трёх направлений — не по осям (диагональ, кривая)
SCENE = os.environ.get("SK_SCENE", "1") == "1"  # «точки схода» — сцена: общий горизонт, несколько положений предметов (scene.py)


def vp_lines(D: Drawing):
    """Три точки схода по всем линиям рисунка (однородные координаты) или None: лучшие тройки направлений, затем
    подгонка направлений всех линий с мягкой невязкой. Без углов и рёбер — годится для сеток, нескольких коробок,
    построений (на построениях дизайнеров OpenSketch: HISTORY.md, этап 19)."""
    from scipy.spatial.transform import Rotation

    from sketch3d import anchor

    fr = frames(D, top=6)
    if not fr:
        return None
    idx = [k for k, l in enumerate(D.lines) if l["len"] >= 0.05 * D.size]
    if len(idx) < 4:
        return None
    starts_ = [np.r_[Rotation.from_matrix(R).as_rotvec(), np.log(f), p] for _, R, f, p in fr]
    g, _ = anchor.fit_directions(D, idx, starts_)
    R = Rotation.from_rotvec(g[0:3]).as_matrix()
    f, p = np.exp(g[3]), g[4:6]
    return [np.r_[f * R[0, a] + p[0] * R[2, a], f * R[1, a] + p[1] * R[2, a], R[2, a]] for a in range(3)]


def _to_vp(h, m, d) -> float:
    v = h[:2] - m * h[2]
    return float(np.degrees(np.arccos(min(1.0, abs(v @ d) / (np.linalg.norm(v) * np.linalg.norm(d) + 1e-12)))))


def analyze_vps(D: Drawing, strict, out: dict) -> dict:
    """Режим «только точки схода»: каждая линия должна идти в свою точку схода (ближайшую). Сцена (scene.py): один
    горизонт и вертикаль, у каждого положения предметов (повёрнуты вокруг вертикали) своя пара точек на горизонте."""
    vp_axis, vp_group, groups = [0, 1, 2], [0, 0, 0], [0.0]
    if SCENE:
        from sketch3d.scene import fit_scene

        sc = fit_scene(D)
        if sc is None:
            out["error"] = "no-fit"
            return out
        H = sc["vps"]
        vp_axis = [a for a, _ in sc["meta"]]
        vp_group = [max(k, 0) for _, k in sc["meta"]]
        groups = sc["groups"]
    else:
        H = vp_lines(D)
    if H is None:
        out["error"] = "no-fit"
        return out
    tol = blend(VP_TOL, strict or STRICT)
    bad, off = [], []
    for k, l in enumerate(D.lines):
        if l["len"] < 0.04 * D.size:
            continue
        m, d = (l["a"] + l["b"]) / 2, l["b"] - l["a"]
        devs = [_to_vp(h, m, d) for h in H]
        ax = int(np.argmin(devs))
        dev = devs[ax]
        if dev > VP_AXIS:
            off.append(k)
            continue
        # и конец линии заметно уходит (короткая линия с тем же углом — в пределах дрожания руки)
        if dev > tol and l["len"] * np.sin(np.radians(dev)) >= 0.003 * D.size:
            v = H[ax][:2] - m * H[ax][2]
            v = v / (np.linalg.norm(v) + 1e-9)
            if v @ d < 0:
                v = -v
            fix = [(m - v * l["len"] / 2).tolist(), (m + v * l["len"] / 2).tolist()]
            bad.append({"line": k, "angle": dev, "axis": ax, "a": l["a"].tolist(), "b": l["b"].tolist(), "fix": fix, "off": float(l["len"] * np.sin(np.radians(dev))), "tol": tol})
    bad.sort(key=lambda b: -b["angle"])
    for b in bad:
        b["axis"] = vp_axis[b["axis"]]  # цвет направления (0–2), а не номер точки схода
    out.update(kind="vps", vps=[h.tolist() for h in H], vp_axis=vp_axis, vp_group=vp_group, groups=groups, bad=bad, offaxis=off, tol_deg=tol,
               drawn=[[l["a"].tolist(), l["b"].tolist()] for l in D.lines], image=[int(D.shape[1]), int(D.shape[0])])
    return out


def unexplained_share(r: dict) -> float:
    """Доля длины линий разбора, которые не лежат ни на одном ребре модели (с выносом за угол); построения не в счёт."""
    if "A" not in r:
        return 1.0
    A, B = np.array(r["A"], float), np.array(r["B"], float)
    size = r["size"]
    u = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u * OVERSHOOT * size, B + u * OVERSHOOT * size
    tol = max(5.0, 0.025 * size)
    skip = set(r.get("guides", []))
    tot = un = 0.0
    for k, (a, b) in enumerate(r.get("drawn", [])):
        if k in skip:
            continue
        a, b = np.array(a), np.array(b)
        L = float(np.linalg.norm(b - a))
        q = a + (b - a) * np.linspace(0, 1, 9)[:, None]
        tot += L
        if seg_dist(q, A2, B2).min(1).max() > tol:
            un += L
    return un / max(tot, 1e-9)


AUTO_TYPE = os.environ.get("SK_AUTO_TYPE", "1") == "1"  # «не знаю»: одна форма → несколько коробок → только точки схода
AUTO_SCENE = os.environ.get("SK_AUTO_SCENE", "1") == "1"  # «не знаю»: одна форма → иначе проверка по точкам схода (сцена)
AUTO_BOX = os.environ.get("SK_AUTO_BOX", "1") == "1"  # «не знаю»: коробка с ошибками, а не срез, если коробка почти объясняет
AUTO_BOX_MAX = int(os.environ.get("SK_AUTO_BOX_MAX", "4"))  # …отметив не больше стольких линий
AUTO_U1 = float(os.environ.get("SK_AUTO_U1", "0.25"))  # одна форма не объясняет больше такой доли линий — пробовать несколько
AUTO_U2 = float(os.environ.get("SK_AUTO_U2", "0.2"))  # и несколько коробок не объясняют — сцена: только точки схода


CUBE_K = [float(v) for v in os.environ.get("SK_CUBE_K", "0.5,0.7,1.4").split(",") if v]


def fit_cube(D: Drawing, x, spec_c: Spec):
    """Куб с той же камерой, что модель x. Ещё — от камер с другим объективом: фокус и расстояние до предмета
    умножены на одно число, ближняя грань на картинке та же, а перспектива сильнее или слабее. У фронтального
    вида (грань к зрителю) глубину по рисунку не измерить: брусок при одном объективе — это куб при другом, и
    подгонка от одного начала застревает в бруске (ложное «не куб»; замер: фронтальные кубы)."""
    Fc = Fit(D, spec_c)
    best = Fc.run(x.copy(), stages=(None,))
    for k in CUBE_K:
        x0 = x.copy()
        x0[8] += np.log(k)
        x0[5:8] = x0[5:8] * k
        if project(x0, spec_c) is None:
            continue
        xc, c = Fc.run(x0, stages=(None,))
        if c < best[1] and project(xc, spec_c) is not None:
            best = (xc, c)
    return best


def analyze_drawing(D: Drawing, cuts: bool = True, cube_intent: bool = False, strict: str | None = None, intent: str = "auto", anchors=None, _stage=0, _auto=True) -> dict:
    """Лучшая модель (коробка или со срезом), куб или брусок; ошибки — линии, не легшие на её рёбра.
    Что нарисовано (intent): «куб» — срезы не рассматриваются (иначе неверный угол куба можно «объяснить»
    срезом) и проверяется, что рёбра равны; «коробка» — срезы не рассматриваются; «со срезом» — форма со срезом
    обязательно; «не знаю» — выбирается само. cube_intent — то же, что intent «куб»."""
    if cube_intent:
        intent = "cube"
    cube_intent = intent == "cube"
    if intent == "auto" and AUTO_TYPE and _auto and not anchors and _stage == 0:
        # что нарисовано — по тому, сколько линий объясняет модель (HISTORY.md, этап 26)
        r1 = analyze_drawing(D, cuts, cube_intent, strict, "auto", anchors, _stage, _auto=False)
        u1 = unexplained_share(r1)
        if u1 <= AUTO_U1 and "A" in r1:
            r1["auto_type"] = {"chosen": "single", "u1": u1}
            return r1
        if AUTO_SCENE:
            # одна форма не объясняет рисунок (построения, несколько предметов, сцена) — универсальная проверка по
            # точкам схода (scene.py), без угадывания формы; «несколько коробок» — по кнопке
            rv = analyze_drawing(D, cuts, cube_intent, strict, "vps", anchors, _stage, _auto=False)
            rv["auto_type"] = {"chosen": "vps", "u1": u1}
            return rv
        rb = analyze_drawing(D, cuts, cube_intent, strict, "boxes", anchors, _stage, _auto=False)
        u2 = unexplained_share(rb)
        if u2 <= AUTO_U2 and "A" in rb:
            rb["auto_type"] = {"chosen": "boxes", "u1": u1, "u2": u2}
            return rb
        rv = analyze_drawing(D, cuts, cube_intent, strict, "vps", anchors, _stage, _auto=False)
        rv["auto_type"] = {"chosen": "vps", "u1": u1, "u2": u2}
        return rv
    out = {"lines": len(D.lines), "size": D.size, "intent": intent}
    if (strict or STRICT) == "auto":
        # строгость — по штрихам самого рисунка (style.py): аккуратный, набросок, грубый набросок
        from sketch3d import style

        # стиль — без линий, уходящих далеко от рисунка (лучи к точкам схода): луч, продолжающий ребро, рядом со штрихом
        # ребра похож на двойной штрих, и аккуратный рисунок с построениями выходил «наброском» (медиана 0,7 против 0)
        far = set(far_lines(D)) if STYLE_NO_FAR else set()
        strict, p_sk = style.level(replace(D, lines=[l for k, l in enumerate(D.lines) if k not in far]) if far else D)
        out["strict_auto"] = {"level": style.level_name(strict), "p_sketch": p_sk, "value": strict}
    if intent == "vps":
        return analyze_vps(D, strict, out)
    inits = starts(D)
    if not inits:
        out["error"] = "no-fit"
        return out
    if intent == "boxes":
        return analyze_boxes(D, inits, strict, out, anchors=anchors)
    if GUIDES and _stage == 0:
        # построения, которые сбили бы саму подгонку (модель принимает длинный луч за ребро): кандидаты — до
        # подгонки, по расположению; подгонка без них; кандидат признаётся построением, только если идёт в точку
        # схода этой модели и уходит от неё далеко, — остальные возвращаются в рисунок
        cand = far_lines(D)
        if cand:
            r2 = _without_guides(D, cand, cuts, cube_intent, strict, intent, anchors)
            if r2 is not None:
                return r2
    BEST_BASE.pop(D.path, None)
    mb = best_model(D, False, inits, allow_cuts=cuts and intent not in ("cube", "box"), force_cut=intent == "cut")
    if mb is None:
        out["error"] = "no-fit"
        return out
    x, cost, spec = mb
    if intent == "auto" and AUTO_BOX and spec.cuts and not anchors and D.path in BEST_BASE:
        # «не знаю»: срез объясняет рисунок лучше, но и простая коробка объясняет его, отметив лишь несколько линий.
        # Чаще это неточный угол куба или коробки, чем задуманный срез: ответ — коробка с ошибками, срез — подсказкой
        # (иначе срез «съедает» ошибку угла; замер: фронтальные кубы и пример на странице)
        xb, _, sb = BEST_BASE[D.path]
        prb = project(xb, sb)
        if prb is not None and len(bad_lines(D, prb[0], prb[1], strict)) <= AUTO_BOX_MAX:
            rb = analyze_drawing(D, cuts, False, strict, "box", anchors, _stage, _auto=False)
            prc = project(x, spec)
            if "A" in rb and prc is not None:
                rb["alt_cut"] = {"kind": spec.kind(x), "A": prc[0].tolist(), "B": prc[1].tolist(), "visible": prc[2].tolist()}
                rb["intent"] = "auto"
                if "strict_auto" in out:
                    rb["strict_auto"] = out["strict_auto"]
                return rb
    # куб: та же форма (с тем же срезом), но равные рёбра; начало — от найденной модели
    spec_c = Spec(True, spec.cuts)
    xc, cost_c = fit_cube(D, x, spec_c)
    anchor_info = None
    if anchors:
        # опорные рёбра: сначала — согласованы ли они сами; затем весь рисунок — относительно них
        from sketch3d.anchor import check as anchor_check

        xa, anchor_info = anchor_check(D, spec, anchors, inits, x_guess=x, strict=strict or STRICT)
        if xa is not None and project(xa, spec) is not None:
            x = xa
    pr0 = project(x, spec)
    if pr0 is None:
        # модель ушла за камеру (бывает на части рисунка без построений) — разбора нет, а не падение
        out["error"] = "no-fit"
        return out
    A, B, vis, P, Pv = pr0

    def judge(A, B, x):
        """Неверные линии модели x без вспомогательных построений; и сами построения."""
        _, R_, _, f_, p_ = unpack(x, spec)
        g = guide_lines(D, A, B, R_, f_, p_, strict=strict)
        return bad_lines(D, A, B, strict, skip=g), g

    bad, guides = judge(A, B, x)
    if guides and not anchor_info:
        # построения не должны тянуть модель: подогнать её заново без них
        xg, _ = DropFit(D, spec, sorted(guides)).run(x, stages=(None,), nfev=150)
        prg = project(xg, spec)
        if prg is not None:
            x = xg
            A, B, vis, P, Pv = prg
            bad, guides = judge(A, B, x)
    if guides and _stage < 2:
        # размер рисунка (от него — все допуски) считался вместе с построениями: длинные лучи к точкам схода
        # раздувают его вдвое, и ошибки тонут в допуске — разобрать заново с размером предмета
        # размер — по самой модели (вершины на картинке): не все лучи опознаны, и по линиям он всё ещё раздут
        pts = np.vstack([P, np.array([p_ for k, l in enumerate(D.lines) if k not in guides for p_ in (l["a"], l["b"])])])
        if len(pts) >= 8:
            size2 = max(float(np.hypot(*np.ptp(P, 0))) * 1.05, 0.3 * D.size)
            if size2 < 0.85 * D.size:
                r2 = analyze_drawing(replace(D, size=size2, center=(pts.max(0) + pts.min(0)) / 2), cuts, cube_intent, strict, intent, anchors, _stage=2)
                r2["size_with_guides"] = D.size
                r2["guide_segs"] = r2.get("guide_segs", []) + [_seg(D.lines[k]) for k in guides]
                return r2
    if anchor_info:
        used = set(anchor_info["used"])
        bad = [b for b in bad if b["line"] not in used]  # опорные — верны по определению
    if REFIT and bad and not anchor_info:
        # «как надо»: та же форма, подогнанная заново без неверных линий — их вклад в подгонку ограничен, но всё
        # же тянет коробку к себе; без них она ложится только на верные линии
        x2 = refit_without(D, x, spec, bad + [{"line": k} for k in guides])
        if x2 is not None:
            pr2 = project(x2, spec)
            if pr2 is not None:
                x = x2
                A, B, vis, P, Pv = pr2
                bad, guides = judge(A, B, x)
    jclf = None
    if JUDGE and not anchor_info and not spec.cuts and intent in ("box", "cube"):
        from sketch3d import judge as _judge

        jclf = _judge.load_model()
    if (FEATS or jclf is not None) and not anchor_info and not spec.cuts:
        # признаки для судьи (judge.py): по модели до перебора «без ребра»
        from sketch3d import judge as _judge

        out["cands"] = _judge.features(D, x, spec, strict, skip=frozenset(guides), geo_bad=bad)
        xj = x.copy()
    if LOO and not bad and not anchor_info and not spec.cuts:
        # ничего не выбилось — не поглотила ли модель ошибку?
        lo = loo_search(D, x, spec, strict, skip=frozenset(guides))
        out["loo"] = LAST_LOO.pop(D.path, [])
        if lo is not None:
            x = lo[0]
            A, B, vis, P, Pv = project(x, spec)
            bad, guides = judge(A, B, x)
    if jclf is not None and not bad and out.get("cands"):
        # геометрия ничего не нашла — судья (обучен на синтетике, HISTORY.md, этап 22) уверен, что ошибка есть и где
        pj, cj = _judge.decide(jclf, out)
        out["judge_p"] = pj
        if pj > _judge.THRESH and cj is not None:
            bad = _judge.as_bad(D, xj, spec, cj["lines"], pj)
            x = xj
            A, B, vis, P, Pv = project(x, spec)
    return report(D, out, x, spec, spec_c, cost, cost_c, xc, bad, guides, strict, intent, cube_intent, anchor_info)


def render(path: str, r: dict, out: str):
    """Картинка разбора: рисунок бледно, модель (как надо) — зелёным пунктиром, неверные линии — красным."""
    img = cv2.imread(path)
    if r.get("image") and (img.shape[1], img.shape[0]) != tuple(r["image"]):
        img = cv2.resize(img, tuple(int(v) for v in r["image"]), interpolation=cv2.INTER_CUBIC)  # маленькая — увеличена при разборе
    vis = (img * 0.45 + 140).astype(np.uint8)
    for k, o in enumerate(objects_of(r)):
        if "A" not in o:
            continue
        for a, b, v in zip(np.array(o["A"]), np.array(o["B"]), o["visible"]):
            L = np.linalg.norm(b - a)
            step = 10 if v else 5
            for t0 in np.arange(0, L, 2 * step):
                p0 = a + (b - a) * t0 / L
                p1 = a + (b - a) * min(L, t0 + step) / L
                cv2.line(vis, tuple(np.round(p0).astype(int)), tuple(np.round(p1).astype(int)), (60, 170, 60), 2 if v else 1, cv2.LINE_AA)
        for b in o["bad"]:
            cv2.line(vis, tuple(np.round(b["a"]).astype(int)), tuple(np.round(b["b"]).astype(int)), (40, 40, 220), 3, cv2.LINE_AA)
        dims = sorted(o["dims"])
        ratio = ":".join(f"{x / dims[0]:.2f}" for x in dims)
        txt = f"{o.get('kind', '')}  {'NOT A CUBE ' if o.get('not_cube') else ''}{ratio}  bad {len(o['bad'])}"
        org = (12, 28 + 26 * k) if "bbox" not in o else (int(o["bbox"][0][0]), max(16, int(o["bbox"][0][1]) - 8))
        cv2.putText(vis, txt, org, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (40, 40, 180), 1, cv2.LINE_AA)
    cv2.imwrite(out, vis)


def summary(r: dict) -> str:
    parts = []
    for o in objects_of(r):
        if "A" not in o:
            parts.append("не распознан")
            continue
        d = sorted(o["dims"])
        parts.append(f"{o['kind']}{' НЕ КУБ' if o.get('not_cube') else ''} {':'.join(f'{x / d[0]:.2f}' for x in d)} неверных {len(o['bad'])} недостаёт {len(o['missing'])}")
    return " | ".join(parts)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    res = analyze(a[0], cube_intent="--cube" in sys.argv)
    print(summary(res))
    if len(a) > 1:
        render(a[0], res, a[1])

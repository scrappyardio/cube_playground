"""Разбор через каркас рисунка (как в работах по восстановлению предметов из набросков: сначала строение —
какие линии сходятся в каких углах, — потом подгонка и разметка всех линий сразу).

1. Сведение штрихов: почти параллельные штрихи на одной прямой, лежащие рядом, — одна задуманная линия.
2. Углы: пересечения линий у их концов (с допуском), собранные в узлы.
3. Каркас: линии режутся в узлах на куски между углами; всё, что держится одним концом (лучи к точкам схода,
   хвосты, посторонние штрихи), обрезается — остаётся замкнутый каркас, это и есть предмет.
4. Направления: куски каркаса делятся на три семейства (три точки схода); каждый угол получает «адрес» вершины
   коробки — переход по ребру семейства a меняет a-ю координату.
5. Подгонка коробки по углам (вершина с адресом обязана быть в своём узле) и по кускам рёбер.
6. Ошибки: каждый угол по очереди — подогнать без него и сравнить, где он должен быть и где нарисован; рёбра —
   обычным правилом неверной линии, но относительно этой модели; лучи к точкам схода — построения.

Возвращает результат в том же виде, что core.analyze_drawing (core.report), или None — тогда разбирает старый путь.
"""
from __future__ import annotations

import os
from dataclasses import replace

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from sketch3d import core
from sketch3d.core import STRICT, STRICTNESS, DropFit, Spec, _angle, unpack

V2 = os.environ.get("SK_V2", "0") == "1"  # только каркас: на набросках хуже старого (README, этап 17)
HYBRID = os.environ.get("SK_HYBRID", "0") == "1"  # каркас — начало и проверка углов для старого разбора (выкл.: этап 17)
REFINE = os.environ.get("SK_REFINE", "1") == "1"  # уточнять коробку по линиям каркаса
CORNER_K = float(os.environ.get("SK_CORNER_K", "2.5"))
CORNER_REL = float(os.environ.get("SK_CORNER_REL", "4.0"))  # и во столько раз дальше, чем разброс остальных углов  # допуск угла — во столько раз от «в стороне» правила линий

# вершины коробки: адрес c (три бита, бит a — знак по оси a) ↔ номер вершины в порядке знаков (x старший)
SIGNS = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)


def vidx(c: int) -> int:
    return ((c >> 0) & 1) * 4 + ((c >> 1) & 1) * 2 + ((c >> 2) & 1)


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)

    def groups(self):
        g = {}
        for i in range(len(self.p)):
            g.setdefault(self.find(i), []).append(i)
        return list(g.values())


# ---------- 1. сведение штрихов ----------
def consolidate(D, ang=3.5, dtol=0.012, gap=0.03):
    """Группы штрихов одной задуманной линии → линии {a, b, len, u, members}."""
    L = D.lines
    n = len(L)
    uf = UF(n)
    tol = max(3.0, dtol * D.size)
    U = [(l["b"] - l["a"]) / (l["len"] + 1e-9) for l in L]
    for i in range(n):
        for j in range(i + 1, n):
            if _angle(U[i], U[j]) > ang:
                continue
            a, u = L[i]["a"], U[i]
            nrm = np.array([-u[1], u[0]])
            # обе концевые точки j — у прямой i (и наоборот, для коротких)
            if max(abs((L[j]["a"] - a) @ nrm), abs((L[j]["b"] - a) @ nrm)) > tol:
                continue
            t = sorted([(L[j]["a"] - a) @ u, (L[j]["b"] - a) @ u])
            if t[0] > L[i]["len"] + gap * D.size or t[1] < -gap * D.size:
                continue
            uf.union(i, j)
    out = []
    for g in uf.groups():
        w = np.array([L[k]["len"] for k in g])
        pts = np.array([p for k in g for p in (L[k]["a"], L[k]["b"])])
        wp = np.repeat(w, 2)
        c = (pts * wp[:, None]).sum(0) / wp.sum()
        M = ((pts - c) * wp[:, None]).T @ (pts - c)
        u = np.linalg.eigh(M)[1][:, -1]
        t = (pts - c) @ u
        a, b = c + u * t.min(), c + u * t.max()
        out.append({"a": a, "b": b, "len": float(np.linalg.norm(b - a)), "u": u, "members": g, "w": float(w.sum()), "dashed_m": [bool(L[k].get("dashed", False)) for k in g]})
    return out


# ---------- 2–3. углы и каркас ----------
def junctions(C, size, jtol=0.035, min_ang=12.0):
    """Узлы: пересечения пар линий, лежащие не дальше jtol·размер за концом каждой; близкие — один узел.
    Возвращает (узлы [точка], для каждой линии — [(t, узел)])."""
    tol = jtol * size
    raw = []
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            if _angle(C[i]["u"], C[j]["u"]) < min_ang:
                continue
            a1, u1, a2, u2 = C[i]["a"], C[i]["u"], C[j]["a"], C[j]["u"]
            M = np.array([u1, -u2]).T
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            t1, t2 = np.linalg.solve(M, a2 - a1)
            o1 = max(0.0, -t1, t1 - C[i]["len"])
            o2 = max(0.0, -t2, t2 - C[j]["len"])
            if o1 <= tol and o2 <= tol:
                # настоящий угол — там, где хотя бы одна из линий кончается; если обе проходят насквозь, это
                # случайное пересечение (невидимое ребро за видимым, построение поперёк ребра)
                end1 = min(abs(t1), abs(t1 - C[i]["len"])) <= tol
                end2 = min(abs(t2), abs(t2 - C[j]["len"])) <= tol
                if end1 or end2:
                    raw.append((i, j, a1 + u1 * t1, t1, t2))
    if not raw:
        return [], [[] for _ in C]
    uf = UF(len(raw))
    for p in range(len(raw)):
        for q in range(p + 1, len(raw)):
            if np.linalg.norm(raw[p][2] - raw[q][2]) <= 0.8 * tol:
                uf.union(p, q)
    nodes = []
    on = [[] for _ in C]
    for g in uf.groups():
        X = np.mean([raw[k][2] for k in g], axis=0)
        nid = len(nodes)
        nodes.append(X)
        seen = set()
        for k in g:
            i, j, _, t1, t2 = raw[k]
            for li, t in ((i, t1), (j, t2)):
                if li not in seen:
                    seen.add(li)
                    on[li].append((float(np.clip(t, 0, C[li]["len"])), nid))
    for li in range(len(C)):
        on[li].sort()
    return nodes, on


def pieces_of(C, on, size, tail=0.08):
    """Куски линий: между соседними узлами (ребро каркаса) и хвосты за крайними узлами длиннее tail·размер."""
    out = []
    for li, ns in enumerate(C):
        # линия режется только крайними узлами: настоящий угол коробки не бывает посередине нарисованной линии —
        # узел посередине — случайное пересечение (невидимое ребро за видимым, построение поперёк)
        lst = on[li][:1] + on[li][-1:] if len(on[li]) > 1 else on[li]
        a, u = C[li]["a"], C[li]["u"]
        for (t0, n0), (t1, n1) in zip(lst, lst[1:]):
            if n0 != n1 and t1 - t0 > 0.02 * size:
                out.append({"line": li, "u": n0, "v": n1, "a": a + u * t0, "b": a + u * t1})
        ts = [t for t, _ in lst]
        if not lst:
            out.append({"line": li, "u": None, "v": None, "a": C[li]["a"], "b": C[li]["b"]})
            continue
        if ts[0] > tail * size:
            out.append({"line": li, "u": lst[0][1], "v": None, "a": a + u * ts[0], "b": a})
        if C[li]["len"] - ts[-1] > tail * size:
            out.append({"line": li, "u": lst[-1][1], "v": None, "a": a + u * ts[-1], "b": C[li]["b"]})
    return out


def two_core(pieces, n_nodes):
    """Каркас: убирать узлы, у которых меньше двух соседей, пока такие есть. Возвращает (узлы, куски каркаса)."""
    alive = set(range(n_nodes))
    E = [p for p in pieces if p["u"] is not None and p["v"] is not None]
    while True:
        nb = {k: set() for k in alive}
        for p in E:
            if p["u"] in alive and p["v"] in alive:
                nb[p["u"]].add(p["v"])
                nb[p["v"]].add(p["u"])
        drop = {k for k, s in nb.items() if len(s) < 2}
        if not drop:
            break
        alive -= drop
    core_p = [p for p in E if p["u"] in alive and p["v"] in alive]
    # самая большая связная часть
    uf = UF(n_nodes)
    for p in core_p:
        uf.union(p["u"], p["v"])
    comp = {}
    for k in alive:
        comp.setdefault(uf.find(k), set()).add(k)
    if not comp:
        return set(), []
    big = max(comp.values(), key=lambda s: sum(1 for p in core_p if p["u"] in s))
    return big, [p for p in core_p if p["u"] in big]


# ---------- 4. направления и адреса вершин ----------
def families(core_p):
    """Три семейства направлений кусков каркаса (точки схода) → (VP, метка каждого куска)."""
    pl = [{"a": p["a"], "b": p["b"], "len": float(np.linalg.norm(p["b"] - p["a"]))} for p in core_p]
    best = None
    for seed in (1, 2, 3):
        r = core.fit_k(pl, 3, seed=seed)
        if r is None:
            continue
        V = r[0]
        lab, cost = [], 0.0
        for q in pl:
            m = (q["a"] + q["b"]) / 2
            d = q["b"] - q["a"]
            angs = [_angle(np.array(v["pt"]) - m, d) if v["pt"] is not None else _angle(np.array(v["dir"]), d) for v in V]
            lab.append(int(np.argmin(angs)))
            cost += q["len"] * min(angs)
        if best is None or cost < best[0]:
            best = (cost, V, lab)
    return (None, None) if best is None else (best[1], best[2])


def addresses(nodes_alive, core_p, lab, C=None):
    """Адрес каждого узла: ребро семейства a меняет бит a. Адреса раздаются по остову из самых длинных и надёжных
    кусков (пунктир — невидимые рёбра — весит меньше: он чаще случайно проходит через чужой угол); куски,
    противоречащие адресам, — случайные пересечения или ошибки (возвращаются отдельно, в подгонку не идут)."""
    def weight(k):
        p = core_p[k]
        w = float(np.linalg.norm(p["b"] - p["a"]))
        if C is not None and all(m_dashed(C, p["line"])):
            w *= 0.3
        return w

    order = sorted(range(len(core_p)), key=weight, reverse=True)
    uf = UF(max([p["u"] for p in core_p] + [p["v"] for p in core_p]) + 1)
    tree = []
    for k in order:
        p = core_p[k]
        if uf.find(p["u"]) != uf.find(p["v"]):
            uf.union(p["u"], p["v"])
            tree.append(k)
    adj = {}
    for k in tree:
        p = core_p[k]
        adj.setdefault(p["u"], []).append((p["v"], lab[k]))
        adj.setdefault(p["v"], []).append((p["u"], lab[k]))
    start = max(nodes_alive, key=lambda n: len(adj.get(n, [])))
    code = {start: 0}
    queue = [start]
    while queue:
        n = queue.pop(0)
        for m, a in adj.get(n, []):
            if m not in code:
                code[m] = code[n] ^ (1 << a)
                queue.append(m)
    bad = [k for k, p in enumerate(core_p) if code.get(p["u"], -1) ^ code.get(p["v"], -2) != (1 << lab[k])]
    # два узла с одним адресом — один из них лишний (случайное пересечение): оставить узел с большим числом
    # согласных кусков
    return code, bad


def m_dashed(C, li):
    return [bool(C[li].get("dashed_m", [False])[i]) for i in range(len(C[li]["members"]))] if "dashed_m" in C[li] else [False]


# ---------- 5. подгонка по углам ----------
def vertices(x, cube):
    d, R, t, f, p = unpack(x, Spec(cube))
    Xc = (SIGNS * d / 2) @ R.T + t
    if (Xc[:, 2] <= 1e-6).any():
        return None
    return p + f * Xc[:, :2] / Xc[:, 2:3]


class NodeFit:
    """Коробка, у которой вершина с адресом c — в узле c, а рёбра — по кускам каркаса."""

    def __init__(self, nodes, code, core_p, size, center, cube, flip=0, drop_nodes=(), drop_pieces=()):
        self.cube, self.flip, self.size, self.center = cube, flip, size, center
        self.s = 0.01 * size
        self.obs = [(vidx(code[n] ^ flip), nodes[n]) for n in code if n not in drop_nodes]
        self.edges = []
        for k, p in enumerate(core_p):
            if k in drop_pieces or p["u"] in drop_nodes or p["v"] in drop_nodes:
                continue
            cu, cv = code.get(p["u"]), code.get(p["v"])
            if cu is None or cv is None or bin(cu ^ cv).count("1") != 1:
                continue
            q = p["a"] + (p["b"] - p["a"]) * np.linspace(0.15, 0.85, 5)[:, None]
            w = np.sqrt(np.linalg.norm(p["b"] - p["a"]) / size)
            self.edges.append((vidx(cu ^ flip), vidx(cv ^ flip), q, w))

    def residuals(self, x):
        P = vertices(x, self.cube)
        n = 2 * len(self.obs) + 5 * len(self.edges) + 3
        if P is None:
            return np.full(n, 50.0)
        r = []
        for i, o in self.obs:
            r.extend((P[i] - o) / self.s)
        for i, j, q, w in self.edges:
            a, b = P[i], P[j]
            u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
            v = q - a
            r.extend(np.abs(v[:, 0] * u[1] - v[:, 1] * u[0]) / self.s * w)
        f = np.exp(x[8])
        r += [0.3 * (x[9] - self.center[0]) / self.size, 0.3 * (x[10] - self.center[1]) / self.size, 0.5 * np.log(f / (1.5 * self.size))]
        return np.array(r)

    def cost(self, x):
        r = self.residuals(x)
        return float(np.sum(np.where(np.abs(r) <= 1, r**2, 2 * np.abs(r) - 1)))

    def run(self, x0, nfev=200):
        lo, hi = core.bounds(Spec(self.cube))
        idx = np.arange(11)
        if self.cube:
            idx = idx[2:]
        x = x0.copy()

        def fun(z):
            y = x.copy()
            y[idx] = z
            return self.residuals(y)

        z0 = np.clip(x[idx], lo[idx] + 1e-6, hi[idx] - 1e-6)
        r = least_squares(fun, z0, bounds=(lo[idx], hi[idx]), loss="soft_l1", f_scale=1.0, diff_step=1e-3, max_nfev=nfev)
        x[idx] = r.x
        return x, self.cost(x)


def inits(Dc, V):
    """Начала по трём точкам схода: три фокуса × четыре поворота (знаки осей)."""
    out = []
    for fm in (0.7, 1.0, 1.4):
        x = core.init_from_three(Dc, V, f_mul=fm)
        R = Rotation.from_rotvec(x[2:5]).as_matrix()
        for sg in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
            y = x.copy()
            y[2:5] = Rotation.from_matrix(R @ np.diag(sg)).as_rotvec()
            out.append(y)
    return out


# ---------- 6. разбор ----------
def skeleton(D, strict=None):
    """Каркас рисунка и коробка, подогнанная по его углам; None — если каркас не сложился в коробку."""
    if len(D.lines) < 4:
        return None
    # каркас — по сплошным линиям: невидимая вершина за видимым ребром даёт ложный угол; пунктир проверяется потом,
    # по готовой модели
    solid = [k for k, l in enumerate(D.lines) if not l.get("dashed", False)]
    Ds = replace(D, lines=[D.lines[k] for k in solid]) if len(solid) >= 6 else D
    C = consolidate(Ds)
    for c in C:
        c["members"] = [solid[m] for m in c["members"]] if Ds is not D else c["members"]
    nodes, on = junctions(C, D.size)
    if len(nodes) < 4:
        return None
    pieces = pieces_of(C, on, D.size)
    alive, core_p = two_core(pieces, len(nodes))
    if len(alive) < 4 or len(core_p) < 4:
        return None
    V, lab = families(core_p)
    if V is None:
        return None
    code, conflict = addresses(alive, core_p, lab, C)
    if len(code) < 4:
        return None
    NP = np.array([nodes[n] for n in code])
    # размер — по концам линий каркаса, как в старом разборе (с выносами за углы), но не больше 1,15 размера по
    # углам (луч, склеенный с ребром, не раздувает) и не меньше размера по углам
    nd = float(np.hypot(*np.ptp(NP, 0)))
    ends = np.array([q for pc in core_p for m in C[pc["line"]]["members"] for q in (D.lines[m]["a"], D.lines[m]["b"])])
    size = float(np.clip(np.hypot(*np.ptp(ends, 0)), nd, 1.15 * nd))
    center = (NP.max(0) + NP.min(0)) / 2
    Dc = replace(D, size=size, center=center)
    # подгонка: все начала, обе «руки» (зеркальные адреса)
    best = None
    seg_lines = [{"a": p["a"], "b": p["b"], "len": float(np.linalg.norm(p["b"] - p["a"]))} for p in core_p]
    starts_ = inits(Dc, V) + [core.frame_start(Dc, R_, f_, p_) for _, R_, f_, p_ in core.frames(replace(Dc, lines=seg_lines), top=4)]
    for flip in (0, 1):
        for x0 in starts_:
            F = NodeFit(nodes, code, core_p, size, center, False, flip=flip, drop_pieces=set(conflict))
            x, c = F.run(x0, nfev=120)
            if best is None or c < best[1]:
                best = (x, c, flip)
    x, c, flip = best
    F = NodeFit(nodes, code, core_p, size, center, False, flip=flip, drop_pieces=set(conflict))
    x, c = F.run(x, nfev=300)
    P = vertices(x, False)
    if P is None:
        return None
    Pst = STRICTNESS.get(strict or STRICT, STRICTNESS["sketch"])
    ctol = Pst["T"] * Pst["a"] * size
    res = sorted(float(np.linalg.norm(P[vidx(code[n] ^ flip)] - nodes[n])) for n in code)
    if res[len(res) // 2] > 0.5 * ctol * CORNER_K or len(conflict) > 2:
        return None  # каркас не сложился в коробку (половина углов мимо или много противоречий)
    return {"C": C, "nodes": nodes, "code": code, "core_p": core_p, "conflict": conflict, "size": size, "center": center,
            "x": x, "flip": flip, "ctol": ctol, "res": res}


def corner_test(sk):
    """Каждый угол — без него (и его рёбер). Подозреваемый — угол, без которого остальные сходятся лучше всего.
    Возвращает (насколько он дальше, чем должен быть; номер; модель без него; разброс остальных углов) или None."""
    nodes, code, core_p, flip = sk["nodes"], sk["code"], sk["core_p"], sk["flip"]
    worst = None
    for n in code:
        Fn = NodeFit(nodes, code, core_p, sk["size"], sk["center"], False, flip=flip, drop_nodes={n}, drop_pieces=set(sk["conflict"]))
        if len(Fn.obs) < 4:
            continue
        xn, cn = Fn.run(sk["x"], nfev=80)
        Pn = vertices(xn, False)
        if Pn is None:
            continue
        e = float(np.linalg.norm(Pn[vidx(code[n] ^ flip)] - nodes[n]))
        if worst is None or cn < worst[3]:
            others = [float(np.linalg.norm(Pn[vidx(code[m] ^ flip)] - nodes[m])) for m in code if m != n]
            worst = (e, n, xn, cn, float(np.median(others)))
    return None if worst is None else (worst[0], worst[1], worst[2], worst[4])


def corner_lines(sk, n, D, guides=()):
    """Штрихи кусков каркаса, сходящихся в угле n."""
    return sorted({m for pc in sk["core_p"] if n in (pc["u"], pc["v"]) for m in sk["C"][pc["line"]]["members"] if m not in guides})


def analyze(D, intent="box", strict=None):
    """Разбор коробки или куба только через каркас (SK_V2=1); None — если каркас не собрался (тогда старый путь)."""
    if not V2 or intent not in ("box", "cube"):
        return None
    sk = skeleton(D, strict)
    if sk is None:
        return None
    size, center, ctol = sk["size"], sk["center"], sk["ctol"] * CORNER_K
    x = sk["x"]
    ct = corner_test(sk)
    corner = None
    if ct is not None and ct[0] > ctol:
        corner = ct[1]
        x = ct[2]
    if REFINE:
        # уточнить коробку по линиям, как в старом разборе: из подгонки — только построения (по модели каркаса) и
        # линии отмеченного угла
        Dr = replace(D, size=size, center=center)
        A0, B0 = core.project(x, Spec(False))[:2]
        _, R0, _, f0, p0 = unpack(x, Spec(False))
        drop = set(core.guide_lines(Dr, A0, B0, R0, f0, p0))
        if corner is not None:
            drop |= set(corner_lines(sk, corner, D))
        xr, _ = DropFit(Dr, Spec(False), sorted(drop)).run(x, stages=(None,), nfev=150)
        if core.project(xr, Spec(False)) is not None:
            x = xr
    spec, spec_c = Spec(False), Spec(True)
    Dj = replace(D, size=size)
    A, B, vis, Pm, Pv = core.project(x, spec)
    d_, R, t_, f, p = unpack(x, spec)
    guides = core.guide_lines(Dj, A, B, R, f, p)
    bad = core.bad_lines(Dj, A, B, strict, skip=guides)
    if corner is not None:
        have = {b["line"] for b in bad}
        for m in corner_lines(sk, corner, D, guides):
            if m not in have:
                l = D.lines[m]
                bad.append({"line": m, "off": float(ct[0]), "angle": 0.0, "edge": -1, "a": l["a"].tolist(), "b": l["b"].tolist(), "off_a": 0.0, "off_b": 0.0, "tol": float(ctol)})
    Dk = Dj if guides else D
    cost = DropFit(Dk, spec, sorted(guides)).cost(x)
    xc, cost_c = DropFit(Dk, spec_c, sorted(guides)).run(x, stages=(None,))
    out = {"lines": len(D.lines), "size": size, "intent": intent, "v2": True, "graph": graph_info(sk, ct)}
    return core.report(Dj, out, x, spec, spec_c, cost, cost_c, xc, bad, guides, strict, intent, intent == "cube")


def graph_info(sk, ct):
    size = sk["size"]
    return {"nodes": [sk["nodes"][n].tolist() for n in sk["code"]], "conflicts": len(sk["conflict"]), "ctol": sk["ctol"] / size,
            "corner_e": None if ct is None else ct[0] / size, "corner_spread": None if ct is None else ct[3] / size,
            "corner_pos": None if ct is None else sk["nodes"][ct[1]].tolist(), "median_res": sk["res"][len(sk["res"]) // 2] / size}

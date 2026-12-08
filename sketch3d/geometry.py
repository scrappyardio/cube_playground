"""Выпуклые многогранники из полупространств: коробка, срезанный угол, срезанное ребро, клин.

Предмет — пересечение полупространств A·x + b ≤ 0. Коробка — шесть плоскостей; срез угла или ребра —
ещё одна плоскость. Вершины, грани и рёбра считаются из пересечения, поэтому любой набор срезов
даёт правильный многогранник без отдельного кода на каждую форму.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import HalfspaceIntersection

AXES = np.eye(3)


@dataclass
class Poly:
    """Многогранник: вершины (N×3), грани (списки вершин по кругу, с нормалью наружу), рёбра (i, j, грань1, грань2)."""

    V: np.ndarray
    faces: list[list[int]]
    normals: np.ndarray
    planes: np.ndarray  # строки [A | b]: A·x + b ≤ 0 внутри
    edges: list[tuple[int, int, int, int]]
    kind: str = "box"
    dims: tuple = (1.0, 1.0, 1.0)
    cuts: list[dict] = field(default_factory=list)

    def edge_dir(self, k: int) -> np.ndarray:
        i, j = self.edges[k][:2]
        d = self.V[j] - self.V[i]
        return d / np.linalg.norm(d)

    def family(self, k: int, R: np.ndarray | None = None) -> int:
        """Направление ребра: 0, 1, 2 — оси коробки, −1 — ребро среза (другое направление)."""
        d = self.edge_dir(k)
        a = np.abs(d)
        m = int(np.argmax(a))
        return m if a[m] > 1 - 1e-6 else -1


def box_planes(d) -> np.ndarray:
    dx, dy, dz = np.asarray(d, float) / 2
    return np.array([[1, 0, 0, -dx], [-1, 0, 0, -dx], [0, 1, 0, -dy], [0, -1, 0, -dy], [0, 0, 1, -dz], [0, 0, -1, -dz]], float)


def cut_corner(d, signs, e) -> np.ndarray:
    """Плоскость, срезающая угол (signs — какой угол, ±1 по осям) на длины e вдоль трёх рёбер от угла."""
    d = np.asarray(d, float) / 2
    s = np.asarray(signs, float)
    e = np.asarray(e, float)
    n = s / e
    return np.r_[n, -(d @ (1 / e) - 1)]


def cut_edge(d, axis, signs, e) -> np.ndarray:
    """Плоскость, срезающая ребро вдоль оси axis (фаска): e — длины среза по двум другим осям."""
    d = np.asarray(d, float) / 2
    o = [a for a in range(3) if a != axis]
    n = np.zeros(3)
    rhs = -1.0
    for k, a in enumerate(o):
        n[a] = signs[k] / e[k]
        rhs += d[a] / e[k]
    return np.r_[n, -rhs]


def interior_point(planes: np.ndarray) -> np.ndarray:
    """Центр самого большого шара внутри предмета (точка заведомо внутри, даже если срез идёт через центр)."""
    from scipy.optimize import linprog

    A, b = planes[:, :3], planes[:, 3]
    nrm = np.linalg.norm(A, axis=1)
    # max r: A·x + r·|A| ≤ −b
    res = linprog(np.r_[0, 0, 0, -1], A_ub=np.c_[A, nrm], b_ub=-b, bounds=[(None, None)] * 3 + [(0, None)])
    return res.x[:3]


def build(planes: np.ndarray, kind="box", dims=(1, 1, 1), cuts=None) -> Poly:
    hs = HalfspaceIntersection(planes, interior_point(planes))
    P = hs.intersections
    # одинаковые вершины (несколько плоскостей через одну точку) — одна
    V: list[np.ndarray] = []
    for p in P:
        if not any(np.linalg.norm(p - q) < 1e-7 for q in V):
            V.append(p)
    V = np.array(V)
    faces, normals, used = [], [], []
    for k, pl in enumerate(planes):
        on = [i for i, v in enumerate(V) if abs(pl[:3] @ v + pl[3]) < 1e-7]
        if len(on) < 3:
            continue
        n = pl[:3] / np.linalg.norm(pl[:3])
        c = V[on].mean(0)
        u = V[on[0]] - c
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        ang = [np.arctan2((V[i] - c) @ w, (V[i] - c) @ u) for i in on]
        faces.append([on[j] for j in np.argsort(ang)])
        normals.append(n)
        used.append(pl)
    edges = []
    for a in range(len(faces)):
        for b in range(a + 1, len(faces)):
            common = sorted(set(faces[a]) & set(faces[b]))
            if len(common) == 2:
                edges.append((common[0], common[1], a, b))
    return Poly(V=V, faces=faces, normals=np.array(normals), planes=np.array(used), edges=edges, kind=kind, dims=tuple(dims), cuts=cuts or [])


def random_shape(rng: np.random.Generator, kind: str | None = None) -> Poly:
    """Случайная форма: куб, коробка, куб/коробка со срезанным углом, со срезанным ребром, клин."""
    kind = kind or rng.choice(["cube", "box", "cut_corner", "cut_edge", "wedge", "cut_two"])
    # куб или коробка: «cube» и «box» — явно, срезанные формы — то и другое поровну
    cube = kind == "cube" or (kind != "box" and rng.random() < 0.5)
    d = np.ones(3) if cube else np.exp(rng.uniform(-0.45, 0.45, 3))
    d = d / np.cbrt(np.prod(d))
    planes = box_planes(d)
    cuts = []

    def sgn():
        return rng.choice([-1, 1], 3)

    if kind in ("cut_corner", "cut_two"):
        s = sgn()
        e = d * rng.uniform(0.25, 0.6, 3)
        planes = np.vstack([planes, cut_corner(d, s, e)])
        cuts.append({"type": "corner", "signs": s.tolist(), "e": e.tolist()})
    if kind in ("cut_edge", "cut_two"):
        ax = int(rng.integers(3))
        o = [a for a in range(3) if a != ax]
        s = rng.choice([-1, 1], 2)
        e = d[o] * rng.uniform(0.25, 0.6, 2)
        planes = np.vstack([planes, cut_edge(d, ax, s, e)])
        cuts.append({"type": "edge", "axis": ax, "signs": s.tolist(), "e": e.tolist()})
    if kind == "wedge":
        ax = int(rng.integers(3))
        o = [a for a in range(3) if a != ax]
        s = rng.choice([-1, 1], 2)
        # срез ровно по диагонали грани: остаётся треугольная призма
        e = d[o].copy()
        planes = np.vstack([planes, cut_edge(d, ax, s, e)])
        cuts.append({"type": "wedge", "axis": ax, "signs": s.tolist(), "e": e.tolist()})
    poly = build(planes, kind=kind, dims=tuple(d), cuts=cuts)
    poly.cube = bool(cube)  # задумано как куб: рёбра основы равны
    return poly

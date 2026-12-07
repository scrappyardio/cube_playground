"""Точки схода: J-linkage (Toldo, Fusiello, 2008) вместо жадного перебора.

Каждая линия получает «набор предпочтений» — гипотезы точек схода (по парам линий), с которыми она
согласна. Группы линий с похожими наборами объединяются, пока у них остаются общие гипотезы. Число
групп не задаётся заранее и не зависит от порядка перебора.
"""
from __future__ import annotations

import numpy as np


def homog_line(a, b, c0, sc):
    p = np.array([(a[0] - c0[0]) / sc, (a[1] - c0[1]) / sc, 1.0])
    q = np.array([(b[0] - c0[0]) / sc, (b[1] - c0[1]) / sc, 1.0])
    h = np.cross(p, q)
    return h / (np.hypot(h[0], h[1]) or 1), (p[:2] + q[:2]) / 2


class LineSet:
    """Линии в нормированных координатах (центр рисунка, половина диагонали) и их допуски."""

    def __init__(self, lines: list[dict], diag: float, center):
        self.lines = lines
        self.diag = diag
        self.c0 = np.asarray(center, float)
        self.sc = diag / 2
        self.e_in = max(2.5, 0.003 * diag)
        H, M, HL, ST, LEN = [], [], [], [], []
        for l in lines:
            h, m = homog_line(l["a"], l["b"], self.c0, self.sc)
            H.append(h), M.append(m), HL.append(l["len"] / self.sc / 2), LEN.append(l["len"])
            # допуск: конец может уйти на e_in от прямой на точку схода, плюс 0,7° на неточность руки
            ST.append(min(np.sin(np.radians(9)), self.e_in / max(l["len"] / 2, 1) + np.sin(np.radians(0.7))))
        self.H = np.array(H).reshape(-1, 3)
        self.M = np.array(M).reshape(-1, 2)
        self.HL = np.array(HL)
        self.ST = np.array(ST)
        self.LEN = np.array(LEN)

    def sin_to(self, v, idx=None):
        """Синус угла между линией и направлением от её середины на точку схода v (однородную).
        Точка на самой линии или у её конца — угол рисунка, а не точка схода: тогда 1."""
        H = self.H if idx is None else self.H[idx]
        M = self.M if idx is None else self.M[idx]
        HL = self.HL if idx is None else self.HL[idx]
        q = np.hypot(v[0] - v[2] * M[:, 0], v[1] - v[2] * M[:, 1])
        s = np.abs(H @ v) / np.maximum(q, 1e-12)
        s = np.where(q < 1.5 * abs(v[2]) * HL, 1.0, s)
        return np.minimum(s, 1.0)

    def refine(self, ids):
        """Точка схода группы: наименьший собственный вектор Σ w h hᵀ (бесконечно далёкая — тоже)."""
        A = (self.H[ids] * self.LEN[ids, None]).T @ self.H[ids]
        w, V = np.linalg.eigh(A)
        return V[:, 0]

    def to_px(self, v):
        x, y, w = v
        X, Y = x * self.sc + self.c0[0] * w, y * self.sc + self.c0[1] * w
        if abs(w) > 1e-12 and np.hypot(X / w - self.c0[0], Y / w - self.c0[1]) < 60 * self.diag:
            return {"pt": [X / w, Y / w], "dir": None}
        d = np.array([x, y]) / (np.hypot(x, y) or 1)
        return {"pt": None, "dir": d.tolist()}


def collinear(ls: LineSet, i, j):
    di, dj = ls.lines[i]["d"], ls.lines[j]["d"]
    if abs(di @ dj) < np.cos(np.radians(3)):
        return False
    return abs(ls.H[i] @ np.append(ls.M[j], 1)) * ls.sc < 3 * ls.e_in and abs(ls.H[j] @ np.append(ls.M[i], 1)) * ls.sc < 3 * ls.e_in


def distinct(ls: LineSet, ids):
    reps = []
    for i in ids:
        if not any(collinear(ls, i, j) for j in reps):
            reps.append(i)
    return len(reps)


def jlinkage(ls: LineSet, use: np.ndarray, n_hyp: int = 1200, seed: int = 1) -> list[np.ndarray]:
    """Группы линий с общей точкой схода (индексы в ls)."""
    idx = np.where(use)[0]
    if len(idx) < 3:
        return []
    rng = np.random.default_rng(seed)
    w = ls.LEN[idx] / ls.LEN[idx].sum()
    hyps = []
    # гипотезы: пары линий; с весом по длине и обязательно все пары длинных линий
    top = idx[np.argsort(-ls.LEN[idx])[:40]]
    for x in range(len(top)):
        for y in range(x + 1, len(top)):
            hyps.append((top[x], top[y]))
    while len(hyps) < n_hyp:
        i, j = rng.choice(idx, 2, replace=False, p=w)
        hyps.append((i, j))
    V = []
    for i, j in hyps:
        if collinear(ls, i, j):
            continue
        v = np.cross(ls.H[i], ls.H[j])
        n = np.linalg.norm(v)
        if n < 1e-12:
            continue
        V.append(v / n)
    V = np.array(V)
    # набор предпочтений: линия × гипотеза
    P = np.zeros((len(idx), len(V)), bool)
    for k, v in enumerate(V):
        P[:, k] = ls.sin_to(v, idx) <= ls.ST[idx]
    clusters = [[i] for i in range(len(idx))]
    sets = [P[i].copy() for i in range(len(idx))]
    # агломерация по расстоянию Жаккара (1 — нет общих гипотез: не объединять)
    while True:
        S = np.array(sets, dtype=np.float32)
        inter = S @ S.T
        cnt = S.sum(1)
        union = cnt[:, None] + cnt[None, :] - inter
        with np.errstate(invalid="ignore", divide="ignore"):
            J = 1 - np.where(union > 0, inter / union, 0)
        np.fill_diagonal(J, 2)
        k = np.unravel_index(np.argmin(J), J.shape)
        if J[k] >= 1:
            break
        a, b = sorted(k)
        clusters[a] += clusters[b]
        sets[a] = sets[a] & sets[b]
        del clusters[b], sets[b]
    return [idx[np.array(c)] for c in clusters if len(c) >= 2]

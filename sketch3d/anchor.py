"""Опорные рёбра: линии рисунка, в которых пользователь уверен. Сначала проверяются они сами — могут ли они вместе
быть рёбрами одного предмета при одной правдоподобной камере; если нет — варианты, как лучше исправить («если верны
остальные опорные рёбра — это ребро должно идти так»). Затем весь рисунок проверяется относительно опоры: модель
обязана проходить через опорные рёбра, ошибки — расхождения остальных линий с ней.
"""
from __future__ import annotations

import numpy as np

from sketch3d import core
from sketch3d.core import OVERSHOOT, Fit, Spec, seg_dist, unpack

W_ANCHOR = 10.0  # во сколько раз опорная линия сильнее обычной
TT = np.linspace(0.08, 0.92, 9)
import os

# опорное ребро совпадает с ребром модели: поворот и отклонение от прямой ребра (доля рисунка) — у наброска штрихи
# гуляют, допуск мягче; у аккуратного рисунка — строже (замер: anchor_test на синтетике)
TOL = {"sketch": (3.0, 0.015), "clean": (2.0, 0.01)}
OK_ANGLE, OK_OFF = TOL["sketch"]
F_RANGE = (0.4, 10.0)  # правдоподобная камера: фокус от 0,4 до 10 размеров рисунка (угол обзора ~100°…6°)


class AnchorFit(Fit):
    """Подгонка, в которой опорные линии обязаны лечь на рёбра модели (без предела «не моя линия»). others=False —
    только опорные линии (проверка самих рёбер), иначе — весь рисунок с усиленной опорой."""

    def __init__(self, D, spec, anchors, others=True):
        super().__init__(D, spec, w_model=1.0 if others else 0.0)
        self.anchors = list(anchors)
        L = D.lines
        self.anc = np.array([L[k]["a"] + (L[k]["b"] - L[k]["a"]) * u for k in self.anchors for u in TT])
        n = len(TT)
        if others:
            for k in self.anchors:  # опорные — отдельно, в обычной части их нет
                self.w_drawn[k * n : (k + 1) * n] = 0.0
        else:
            self.w_drawn[:] = 0.0

    def residuals(self, x):
        base = super().residuals(x)
        pr = self.topo.project(x) if getattr(self, "topo", None) is not None and self.topo.ok else core.project(x, self.spec)
        if pr is None:
            return np.r_[base, np.full(len(self.anc), 50.0)]
        A, B = _extend(pr[0], pr[1], self.D.size)
        # опорная линия задаёт направление и положение ребра, а не его длину: ребро — то, к которому линия ближе
        # всего, расстояние — до прямой этого ребра
        n = len(TT)
        r = np.empty(len(self.anc))
        for i in range(len(self.anchors)):
            q = self.anc[i * n : (i + 1) * n]
            e = int(np.argmin(seg_dist(q, A, B).mean(0)))
            r[i * n : (i + 1) * n] = _line_dist(q, A[e], B[e])
        return np.r_[base, r / self.s * W_ANCHOR]


def _line_dist(Q, a, b):
    u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    v = Q - a
    return np.abs(v[:, 0] * u[1] - v[:, 1] * u[0])


def _extend(A, B, size):
    u = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    return A - u * OVERSHOOT * size, B + u * OVERSHOOT * size


def deviations(D, x, spec, anchors):
    """Для каждой опорной линии: ребро модели, на которое она ложится, поворот к нему и наибольшее отклонение."""
    pr = core.project(x, spec)
    if pr is None:
        return None
    A, B = _extend(pr[0], pr[1], D.size)
    out = []
    for k in anchors:
        l = D.lines[k]
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
        dist = seg_dist(q, A, B)
        e = int(np.argmin(dist.mean(0)))
        ang = core._angle(B[e] - A[e], l["b"] - l["a"])
        out.append({"line": k, "edge": e, "angle": ang, "off": float(_line_dist(q, A[e], B[e]).max()) / D.size, "A": pr[0][e], "B": pr[1][e]})
    return out


def plausible(D, x):
    f = float(np.exp(x[8]))
    return F_RANGE[0] * D.size <= f <= F_RANGE[1] * D.size


def fit_anchors(D, spec, anchors, starts, nfev_quick=60):
    """Лучшая модель только по опорным линиям: (x, отклонения) или None."""
    quick = []
    for x0 in starts:
        F = AnchorFit(D, spec, anchors, others=False)
        x, c = F.run(x0, stages=(None,), nfev=nfev_quick)
        quick.append((c + (0.0 if plausible(D, x) else 1e6), x))
    quick.sort(key=lambda q: q[0])
    best = None
    for _, x0 in quick[:3]:
        F = AnchorFit(D, spec, anchors, others=False)
        x, c = F.run(x0, stages=(None,), nfev=200)
        c += 0.0 if plausible(D, x) else 1e6
        if best is None or c < best[0]:
            best = (c, x)
    if best is None:
        return None
    x = best[1]
    return x, deviations(D, x, spec, anchors)


def consistent(D, x, devs, tol=None):
    ang, off = tol or (OK_ANGLE, OK_OFF)
    return devs is not None and plausible(D, x) and all(d["angle"] <= ang and d["off"] <= off for d in devs)


def fix_segment(l, a, b):
    """Как провести опорную линию по ребру модели: её концы — на прямую ребра."""
    u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    pa = a + u * ((l["a"] - a) @ u)
    pb = a + u * ((l["b"] - a) @ u)
    return [pa.tolist(), pb.tolist()]


def check(D, spec, anchors, starts, x_guess=None, strict="sketch"):
    """Проверка опоры и подгонка всего рисунка по ней.
    Возвращает (x для разбора рисунка или None, сведения об опоре для объяснений)."""
    anchors = [k for k in dict.fromkeys(anchors) if 0 <= k < len(D.lines)]
    info = {"lines": anchors, "valid": False, "variants": [], "used": anchors}
    tol = TOL.get(strict, TOL["sketch"])
    if not anchors:
        return None, info
    st = list(starts) + ([x_guess] if x_guess is not None else [])
    res = fit_anchors(D, spec, anchors, st)
    if res is None:
        return None, info
    xa, devs = res
    info["valid"] = consistent(D, xa, devs, tol)
    info["dev"] = [{"line": d["line"], "angle": d["angle"], "off": d["off"]} for d in devs] if devs else []
    info["f_ok"] = plausible(D, xa)
    base_x = xa
    if not info["valid"] and len(anchors) >= 2:
        # варианты «это ребро неверно»: весь рисунок с закреплёнными остальными опорными рёбрами (камеру держит весь
        # рисунок, а не две-три линии); вероятнее тот вариант, с которым рисунок сходится лучше
        for k in anchors:
            rest = [j for j in anchors if j != k]
            best = None
            for x0 in [xa] + ([x_guess] if x_guess is not None else []):
                Fw = AnchorFit(D, spec, rest, others=True)
                xw, cw = Fw.run(x0, stages=(None,), nfev=120)
                if best is None or cw < best[1]:
                    best = (xw, cw)
            xw, cw = best
            dr = deviations(D, xw, spec, rest)
            if not consistent(D, xw, dr, tol):
                continue
            dk = deviations(D, xw, spec, [k])[0]
            if dk["angle"] <= tol[0] and dk["off"] <= tol[1]:
                continue  # при этом варианте и само ребро ложится — не исправление
            info["variants"].append(
                {"line": k, "angle": dk["angle"], "off": dk["off"], "fix": fix_segment(D.lines[k], dk["A"], dk["B"]), "x": xw, "cost": float(cw)}
            )
        info["variants"].sort(key=lambda v: v["cost"])
        if info["variants"]:
            # рисунок проверяется по самому вероятному варианту
            v0 = info["variants"][0]
            info["used"] = [j for j in anchors if j != v0["line"]]
            base_x = v0["x"]
    for v in info["variants"]:
        v.pop("x", None)
    # весь рисунок — с закреплённой опорой; два начала: модель по опоре (у неё размеры почти произвольны) и обычная
    # модель всего рисунка (при верной опоре она уже почти проходит через неё) — берётся лучшая
    best = None
    for x0 in [base_x] + ([x_guess] if x_guess is not None else []):
        F = AnchorFit(D, spec, info["used"], others=True)
        x, c = F.run(x0, stages=(None,), nfev=200)
        if best is None or c < best[1]:
            best = (x, c)
    return best[0], info

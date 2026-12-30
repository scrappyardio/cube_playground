"""Опорные рёбра: линии рисунка, в которых пользователь уверен. Сначала проверяются они сами — могут ли они вместе
быть рёбрами одного предмета при одной правдоподобной камере; если нет — варианты, как лучше исправить («если верны
остальные опорные рёбра — это ребро должно идти так»). Затем весь рисунок проверяется относительно опоры: модель
обязана проходить через опорные рёбра, ошибки — расхождения остальных линий с ней.
"""
from __future__ import annotations

import os

import numpy as np

from sketch3d import core
from sketch3d.core import OVERSHOOT, Fit, Spec, seg_dist, unpack

W_ANCHOR = float(os.environ.get("SK_WANCHOR", "10"))  # во сколько раз опорная линия сильнее обычной
# у нескольких коробок поворот общий: при весе 10 дрожь опорного штриха перекашивает соседнюю коробку (ложные тревоги
# на ней), при 3 — нет (замер: synth_multi)
W_ANCHOR_MULTI = float(os.environ.get("SK_WMULTI", "3"))
TT = np.linspace(0.08, 0.92, 9)

# опорное ребро совпадает с ребром модели: поворот и отклонение от прямой ребра (доля рисунка) — у наброска штрихи
# гуляют, допуск мягче; у аккуратного рисунка — строже (замер: anchor_test на синтетике)
TOL = {"sketch": (3.0, 0.015), "clean": (2.0, 0.01), "rough": (4.0, 0.02)}
OK_ANGLE, OK_OFF = TOL["sketch"]
# подозрение подтверждается, если без опорного ребра невязка всего рисунка падает хотя бы до 30%: у неверного ребра
# она падает до 11–22%, а у верного, когда модель перетягивает ошибка в другом месте рисунка, — лишь до 40–90%
DOUBT_GAIN = float(os.environ.get("SK_DOUBT", "0.3"))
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
        info["variants"] = _variants(D, spec, anchors, anchors, [xa, x_guess], tol)
    elif info["valid"] and x_guess is not None:
        # вторая проверка: опора сходится сама, но не спорит ли с ней весь остальной рисунок? Обычная модель (без
        # опоры) держится на всех линиях; опорная линия, которую она отмечает неверной, под подозрением. Подозрение
        # подтверждается, если без этой линии рисунок с опорой сходится заметно лучше, чем с ней
        pr = core.project(x_guess, spec)
        if pr is not None:
            doubt = [b["line"] for b in core.bad_lines(D, pr[0], pr[1], strict) if b["line"] in anchors]
            if doubt:
                c_all = _fit_whole(D, spec, anchors, [xa, x_guess])[1]
                vs = [v for v in _variants(D, spec, anchors, doubt, [xa, x_guess], tol) if v["cost"] < c_all * DOUBT_GAIN]
                if vs:
                    info["valid"] = False
                    info["doubt"] = True
                    info["variants"] = vs
    if info["variants"]:
        # рисунок проверяется по самому вероятному варианту
        v0 = info["variants"][0]
        info["used"] = [j for j in anchors if j != v0["line"]]
        base_x = v0["x"]
    for v in info["variants"]:
        v.pop("x", None)
    # весь рисунок — с закреплённой опорой; два начала: модель по опоре (у неё размеры почти произвольны) и обычная
    # модель всего рисунка (при верной опоре она уже почти проходит через неё) — берётся лучшая
    return _fit_whole(D, spec, info["used"], [base_x, x_guess], nfev=200)[0], info


def _fit_whole(D, spec, anchors, starts, nfev=120):
    """Весь рисунок с закреплёнными опорными рёбрами, лучшее из нескольких начал: (x, невязка)."""
    best = None
    for x0 in starts:
        if x0 is None:
            continue
        F = AnchorFit(D, spec, anchors, others=True)
        x, c = F.run(x0, stages=(None,), nfev=nfev)
        if best is None or c < best[1]:
            best = (x, c)
    return best


def _variants(D, spec, anchors, suspects, starts, tol):
    """Варианты «это ребро неверно»: весь рисунок с закреплёнными остальными опорными рёбрами (камеру держит весь
    рисунок, а не две-три линии); вероятнее тот вариант, с которым рисунок сходится лучше."""
    out = []
    for k in suspects:
        rest = [j for j in anchors if j != k]
        xw, cw = _fit_whole(D, spec, rest, starts)
        dr = deviations(D, xw, spec, rest)
        if not consistent(D, xw, dr, tol):
            continue
        dk = deviations(D, xw, spec, [k])[0]
        if dk["angle"] <= tol[0] and dk["off"] <= tol[1]:
            continue  # при этом варианте и само ребро ложится — не исправление
        out.append({"line": k, "angle": dk["angle"], "off": dk["off"], "fix": fix_segment(D.lines[k], dk["A"], dk["B"]), "x": xw, "cost": float(cw)})
    out.sort(key=lambda v: v["cost"])
    return out


# ---------------------------------------------------------------------------------------------------------------
# Несколько коробок (multi.py): у коробок общий поворот и камера, но место и размеры у каждой свои. Поэтому сами
# опорные рёбра проверяются только по направлениям — сходятся ли они в три общие точки схода при правдоподобной
# камере; положение ребра проверяет уже подгонка всего рисунка (ребро какой-то из коробок обязано пройти по линии).


def _vp_angles(D, g, anchors):
    """Поворот каждой опорной линии от направления на ближайшую из трёх точек схода (градусы) и номер оси.
    g — общие параметры multi: поворот (3), log f, точка взгляда (2)."""
    from scipy.spatial.transform import Rotation

    R = Rotation.from_rotvec(g[0:3]).as_matrix()
    f, p = np.exp(g[3]), g[4:6]
    out = []
    for k in anchors:
        l = D.lines[k]
        m = (l["a"] + l["b"]) / 2
        u = l["b"] - l["a"]
        best = (180.0, 0)
        for a in range(3):
            d = R[:, a]
            h = np.r_[f * d[0] + p[0] * d[2], f * d[1] + p[1] * d[2], d[2]]
            v = h[:2] - m * h[2]  # к точке схода (верно и для бесконечно далёкой)
            best = min(best, (core._angle(v, u), a))
        out.append({"line": k, "angle": float(best[0]), "axis": best[1], "m": m})
    return out


def _dir_residuals(D, g, anchors, p0):
    r = []
    for d in _vp_angles(D, g, anchors):
        L = D.lines[d["line"]]["len"]
        r.append(np.sin(np.radians(d["angle"])) * L / (0.01 * D.size))
    f = np.exp(g[3])
    pri = [0.3 * (g[4] - p0[0]) / D.size, 0.3 * (g[5] - p0[1]) / D.size, 0.5 * np.log(f / (1.5 * D.size))]
    return np.r_[r, pri]


def fit_directions(D, anchors, starts):
    """Лучшие общие поворот и камера только по направлениям опорных линий: (g, отклонения)."""
    from scipy.optimize import least_squares

    p0 = D.center.copy()
    lo = np.r_[-np.inf, -np.inf, -np.inf, np.log(50.0), -np.inf, -np.inf]
    hi = np.r_[np.inf, np.inf, np.inf, np.log(1e6), np.inf, np.inf]
    best = None
    for g0 in starts:
        r = least_squares(lambda g: _dir_residuals(D, g, anchors, p0), np.clip(g0, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), loss="soft_l1", max_nfev=200)
        c = float(np.sum(r.fun[:-3] ** 2)) + (0.0 if F_RANGE[0] * D.size <= np.exp(r.x[3]) <= F_RANGE[1] * D.size else 1e6)
        if best is None or c < best[0]:
            best = (c, r.x)
    g = best[1]
    return g, _vp_angles(D, g, anchors)


def _dir_ok(D, g, devs, tol):
    return F_RANGE[0] * D.size <= np.exp(g[3]) <= F_RANGE[1] * D.size and all(d["angle"] <= tol[0] for d in devs)


def _dir_fix(D, g, k):
    """Как провести линию к точке схода: поворот вокруг её середины, та же длина."""
    d = _vp_angles(D, g, [k])[0]
    from scipy.spatial.transform import Rotation

    R = Rotation.from_rotvec(g[0:3]).as_matrix()
    f, p = np.exp(g[3]), g[4:6]
    a = R[:, d["axis"]]
    h = np.r_[f * a[0] + p[0] * a[2], f * a[1] + p[1] * a[2], a[2]]
    v = h[:2] - d["m"] * h[2]
    v = v / (np.linalg.norm(v) + 1e-9)
    l = D.lines[k]
    if v @ (l["b"] - l["a"]) < 0:
        v = -v
    half = l["len"] / 2
    return d, [(d["m"] - v * half).tolist(), (d["m"] + v * half).tolist()]


class AnchorMulti:
    """MultiFit, в которой опорные линии обязаны лечь на прямую ближайшего ребра какой-то из коробок."""

    def __new__(cls, D, K, anchors, drop=(), **kw):
        from sketch3d.multi import MultiFit

        class _AM(MultiFit):
            def __init__(self):
                super().__init__(D, K, **kw)
                self.anchors = list(anchors)
                n = len(TT)
                self.w_drawn = self.w_drawn.copy()
                for k in list(self.anchors) + list(drop):  # опорные — отдельно; drop — линии, отмеченные неверными
                    self.w_drawn[k * n : (k + 1) * n] = 0.0
                L = D.lines
                self.anc = np.array([L[k]["a"] + (L[k]["b"] - L[k]["a"]) * u for k in self.anchors for u in TT]).reshape(-1, 2)

            def residuals(self, x):
                base = super().residuals(x)
                bxs = self.boxes(x)
                ok = [b for b in bxs if b is not None]
                if not ok or not len(self.anc):
                    return np.r_[base, np.full(len(self.anc), 50.0 if not ok else 0.0)]
                A, B = _extend(np.vstack([b["A"] for b in ok]), np.vstack([b["B"] for b in ok]), D.size)
                n = len(TT)
                r = np.empty(len(self.anc))
                for i in range(len(self.anchors)):
                    q = self.anc[i * n : (i + 1) * n]
                    e = int(np.argmin(seg_dist(q, A, B).mean(0)))
                    r[i * n : (i + 1) * n] = _line_dist(q, A[e], B[e])
                return np.r_[base, r / self.s * W_ANCHOR_MULTI]

        return _AM()


def check_multi(D, K, x, anchors, strict="sketch", free_bad=None):
    """Опора для нескольких коробок: проверка направлений, варианты, подгонка всего рисунка по опоре.
    x — найденная без опоры модель (K коробок); free_bad — линии, которые она отмечает неверными.
    Возвращает (x по опоре, сведения как у check, подгонка MultiFit с опорой)."""
    anchors = [k for k in dict.fromkeys(anchors) if 0 <= k < len(D.lines)]
    info = {"lines": anchors, "valid": False, "variants": [], "used": anchors, "by_direction": True}
    tol = TOL.get(strict, TOL["sketch"])
    g0 = np.asarray(x[:6], float)

    def whole(used, nfev=100):
        M = AnchorMulti(D, K, used)
        xw, cw = M.run(x, nfev=nfev)
        return xw, cw, M

    def variants(suspects, g_start):
        out = []
        for k in suspects:
            rest = [j for j in anchors if j != k]
            if len(rest) >= 2:
                gr, dr = fit_directions(D, rest, [g_start, g0])
                if not _dir_ok(D, gr, dr, tol):
                    continue
            else:
                gr = g0
            dk, fix = _dir_fix(D, gr, k)
            if dk["angle"] <= tol[0]:
                continue
            xw, cw, _ = whole(rest, nfev=60)
            out.append({"line": k, "angle": dk["angle"], "off": 0.0, "fix": fix, "cost": float(cw), "x": xw})
        out.sort(key=lambda v: v["cost"])
        return out

    if len(anchors) >= 3:
        g, devs = fit_directions(D, anchors, [g0])
        info["valid"] = _dir_ok(D, g, devs, tol)
        info["f_ok"] = bool(F_RANGE[0] * D.size <= np.exp(g[3]) <= F_RANGE[1] * D.size)
        info["dev"] = [{"line": d["line"], "angle": d["angle"], "off": 0.0} for d in devs]
        if not info["valid"]:
            info["variants"] = variants(anchors, g)
    else:
        info["valid"] = True  # две линии направлений всегда сходятся где-то — проверять по ним нечего
        g = g0
    if info["valid"] and free_bad:
        doubt = [k for k in anchors if k in set(free_bad)]
        if doubt:
            c_all = whole(anchors, nfev=60)[1]
            vs = [v for v in variants(doubt, g) if v["cost"] < c_all * DOUBT_GAIN]
            if vs:
                info.update(valid=False, doubt=True, variants=vs)
    if info["variants"]:
        info["used"] = [j for j in anchors if j != info["variants"][0]["line"]]
    for v in info["variants"]:
        v.pop("x", None)
    xw, cw, M = whole(info["used"], nfev=200)
    # «как надо», как без опоры: подгонка заново без линий, отмеченных неверными (опора по-прежнему закреплена)
    prs = M.project(xw)
    if all(pr is not None for pr in prs):
        used = set(info["used"])
        bad = [b["line"] for b in core.bad_lines(D, np.vstack([pr[0] for pr in prs]), np.vstack([pr[1] for pr in prs]), strict) if b["line"] not in used]
        tot = sum(l["len"] for l in D.lines) or 1.0
        if bad and sum(D.lines[k]["len"] for k in bad) <= 0.4 * tot:
            M = AnchorMulti(D, K, info["used"], drop=bad)
            xw, _ = M.run(xw, nfev=100)
    return xw, info, M

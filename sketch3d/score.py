"""Балл рисунка 0–100, как на странице в браузере: из чего он складывается, итог словами и что получилось.

Части балла (у каждой 100 — идеально, 0 — совсем мимо; пороги как на странице):
- «Сходимость рёбер» — насколько каждое ребро рисунка идёт в свою точку схода (средний поворот, градусы);
- «Углы на своих местах» — насколько концы рёбер сходятся в углы восстановленного предмета;
- «Пропорции куба» — только когда нарисован куб: насколько восстановленный предмет похож на куб;
- «Близость к правильному кубу / коробке» — насколько вся тушь лежит на рёбрах восстановленного предмета.
Итог — среднее с весами, подтянутое к худшей части; ошибки и непроверенные места ограничивают его сверху.
"""
from __future__ import annotations

import numpy as np

# цвета направлений — как на странице: оранжевые, синие, розовые рёбра
AXIS_NAMES = ("Оранжевые", "Синие", "Розовые")
AXIS_COLORS = ("#d9772b", "#3b6fd6", "#c0479a")


def _lin(v: float, good: float, bad: float) -> float:
    """100 при v ≤ good, 0 при v ≥ bad, между — по прямой."""
    return float(np.clip(100 * (bad - v) / (bad - good), 0, 100))


def vanishing_points(o: dict):
    """Три точки схода предмета (однородные координаты) — из режима «точки схода» или из камеры модели."""
    if o.get("vps") is not None:
        return np.array(o["vps"], float)
    if "R" in o and "f" in o and "p" in o:
        R, f, p = np.array(o["R"], float), float(o["f"]), np.array(o["p"], float)
        return np.array([[f * R[0, k] + p[0] * R[2, k], f * R[1, k] + p[1] * R[2, k], R[2, k]] for k in range(3)])
    return None


def _angle_to_vp(a, b, v) -> float:
    """Поворот отрезка ab от направления на точку схода v (из его середины), градусы."""
    m = (a + b) / 2
    u = v[:2] - m * v[2]
    d = b - a
    nu, nd = np.linalg.norm(u), np.linalg.norm(d)
    if nu < 1e-9 or nd < 1e-9:
        return 90.0
    s = abs(d[0] * u[1] - d[1] * u[0]) / (nu * nd)
    return float(np.degrees(np.arcsin(min(1.0, s))))


def line_axes(o: dict) -> list:
    """Для каждой нарисованной линии: (направление 0–2 или -1, поворот от его точки схода в градусах).
    Построения, лишние и слишком далёкие от всех трёх направлений линии — -1."""
    drawn = o.get("drawn") or []
    V = vanishing_points(o)
    skip = {g for g in (o.get("guides") or []) if isinstance(g, int)} | {e for e in (o.get("extra") or []) if isinstance(e, int)}
    out = []
    for k, (a, b) in enumerate(drawn):
        a, b = np.array(a, float), np.array(b, float)
        if V is None or k in skip:
            out.append((-1, 0.0))
            continue
        devs = [_angle_to_vp(a, b, v) for v in V]
        j = int(np.argmin(devs))
        ax = o["vp_axis"][j] if o.get("vp_axis") and j < len(o["vp_axis"]) else j  # сцена: точка схода → цвет направления
        out.append((ax if devs[j] < 15 else -1, devs[j]))
    return out


def _corner_gap(o: dict) -> float | None:
    """Средний зазор между видимыми углами предмета и ближайшими концами нарисованных линий (доля размера)."""
    if "P" not in o or not o.get("drawn"):
        return None
    P = np.array(o["P"], float)
    vis = o.get("P_visible") or [True] * len(P)
    ends = np.array([p for s in o["drawn"] for p in s], float)
    size = float(o["size"])
    gaps = []
    for v, ok in zip(P, vis):
        if not ok:
            continue
        d = float(np.min(np.linalg.norm(ends - v, axis=1)))
        if d < 0.12 * size:  # угол не нарисован вовсе — это не неточность, а пропуск (о нём скажут замечания)
            gaps.append(d / size)
    return float(np.mean(gaps)) if gaps else None


def _ink_gap(o: dict) -> float | None:
    """Насколько нарисованные линии далеки от рёбер предмета: у каждой — её самое дальнее место (доля размера),
    в среднем по длине линий."""
    if "A" not in o or not o.get("drawn"):
        return None
    A, B = np.array(o["A"], float), np.array(o["B"], float)
    size = float(o["size"])
    skip = {g for g in (o.get("guides") or []) if isinstance(g, int)}
    tot = w = 0.0
    for k, (a, b) in enumerate(o["drawn"]):
        if k in skip:
            continue
        a, b = np.array(a, float), np.array(b, float)
        q = a + (b - a) * np.linspace(0.1, 0.9, 7)[:, None]
        ab = B - A
        t = np.clip(np.einsum("qej,ej->qe", q[:, None, :] - A[None], ab) / np.maximum((ab**2).sum(1), 1e-9), 0, 1)
        d = np.linalg.norm(q[:, None, :] - (A[None] + t[..., None] * ab[None]), axis=2).min(1)
        L = float(np.linalg.norm(b - a))
        tot += min(float(d.max()) / size, 0.2) * L  # самое дальнее место линии: неверное ребро не тонет в среднем
        w += L
    return tot / w if w else None


def score_object(o: dict, cube: bool, issues: list) -> dict | None:
    """Балл одного предмета. issues — его замечания (из explain): ошибки и заметки ограничивают балл."""
    if "A" not in o and o.get("kind") != "vps":
        return None
    parts, good = [], []
    size = float(o.get("size") or 1)
    axes = line_axes(o)
    drawn = o.get("drawn") or []
    lens = [float(np.linalg.norm(np.subtract(b, a))) for a, b in drawn]
    # сходимость: средний (по длине) поворот рёбер от своих точек схода; короткие штрихи не считаются
    devs = [(d, L, j) for (j, d), L in zip(axes, lens) if j >= 0 and L >= 0.04 * size]
    bad_axes = {axes[b["line"]][0] for b in o.get("bad", []) if 0 <= b.get("line", -1) < len(axes)}
    corner_err = any(i.get("kind") == "corner" for i in issues)
    if devs:
        rms = float(np.sqrt(sum(d * d * L for d, L, _ in devs) / sum(L for _, L, _ in devs)))
        parts.append({"key": "conv", "name": "Сходимость рёбер", "val": _lin(rms, 0.8, 6), "w": 0.3})
        for j in range(3):
            dj = [(d, L) for d, L, k in devs if k == j]
            if len(dj) >= 2:
                sj = float(np.sqrt(sum(d * d * L for d, L in dj) / sum(L for _, L in dj)))
                ok = sj < 2.5 and j not in bad_axes
                good.append({"ok": ok, "axis": j, "text": f"{AXIS_NAMES[j]} рёбра {'сходятся в одну точку' if ok else 'сходятся неточно'} "
                             f"(разброс {sj:.1f}°)".replace(".", ",")})
    cg = _corner_gap(o)
    if cg is not None:
        parts.append({"key": "corners", "name": "Углы на своих местах", "val": _lin(cg, 0.01, 0.06), "w": 0.2})
        if cg < 0.02 and not corner_err:
            good.append({"ok": True, "text": f"Углы на своих местах (в среднем {100 * cg:.1f}% размера рисунка от точного)".replace(".", ",")})
    if cube and "dims" in o:
        ratio = float(o.get("ratio") or 1)
        if not o.get("not_cube"):
            val = 100 - min(10.0, (ratio - 1) * 40)
            good.append({"ok": True, "text": "Пропорции куба верные: такой вид даёт настоящий куб"})
        else:
            val = min(80.0, _lin(ratio - 1, 0.1, 0.6))
        parts.append({"key": "props", "name": "Пропорции куба", "val": val, "w": 0.2})
    ig = _ink_gap(o)
    if ig is not None:
        parts.append({"key": "answer", "name": "Близость к правильному кубу" if cube else "Близость к правильной коробке",
                      "val": _lin(ig, 0.01, 0.05), "w": 0.3})
    if not parts:
        return None
    avg = sum(p["val"] * p["w"] for p in parts) / sum(p["w"] for p in parts)
    total = 0.75 * avg + 0.25 * min(p["val"] for p in parts)
    n_err = sum(1 for i in issues if i.get("sev", 0) >= 2 and i.get("kind") != "fix_all")
    n_note = sum(1 for i in issues if i.get("sev", 0) == 1)
    if n_err:
        total = min(total, max(40.0, 74 - 8 * (n_err - 1)))
    elif n_note:
        total = min(total, 89.0)
    for p in parts:
        p["val"] = int(round(p["val"]))
    return {"score": int(round(np.clip(total, 0, 100))), "parts": parts, "good": good, "errors": n_err, "notes": n_note}


def grade(s: int) -> str:
    return "Отлично" if s >= 90 else "Хорошо" if s >= 75 else "Неплохо" if s >= 60 else "Есть над чем поработать"


def summary(res: dict, cube: bool) -> str:
    """Одна строка: что главное."""
    s, n_err = res["score"], res["errors"]
    if n_err:
        return f"{'Одна ошибка' if n_err == 1 else f'Ошибок: {n_err}'} — исправь {'её' if n_err == 1 else 'их'}, и балл заметно вырастет."
    if s >= 90:
        return "Перспектива верная: рёбра сходятся, углы на местах." + (" Это куб." if cube else "")
    weak = min(res["parts"], key=lambda p: p["val"])
    return f"Ошибок нет; слабее всего — «{weak['name'].lower()}»."


def score_sheet(r: dict, issues: list, cube: bool) -> dict | None:
    """Балл всего рисунка: у каждого предмета свой, итог — среднее."""
    objs = r["objects"] if "objects" in r else [r]
    res = []
    for k, o in enumerate(objs):
        mine = [i for i in issues if i.get("obj", 0) == k]
        s = score_object(o, cube, mine)
        if s is not None:
            res.append(s)
    if not res:
        return None
    if len(res) == 1:
        out = res[0]
    else:
        names = {p["name"] for s in res for p in s["parts"]}
        parts = []
        for n in [p["name"] for p in res[0]["parts"]] + sorted(names - {p["name"] for p in res[0]["parts"]}):
            vals = [p["val"] for s in res for p in s["parts"] if p["name"] == n]
            parts.append({"name": n, "val": int(round(np.mean(vals)))})
        out = {"score": int(round(np.mean([s["score"] for s in res]))), "parts": parts, "good": [g for s in res for g in s["good"]],
               "errors": sum(s["errors"] for s in res), "notes": sum(s["notes"] for s in res)}
    if r.get("unchecked"):
        out["score"] = min(out["score"], 80)
    out["grade"] = grade(out["score"])
    out["summary"] = summary(out, cube)
    out["axis_colors"] = list(AXIS_COLORS)
    return out


def overlay(o: dict) -> dict:
    """Для слоёв страницы: точки схода (или None — направление без схода, рёбра параллельны), направление каждого
    ребра предмета и горизонт — прямая через точки схода двух «лежачих» направлений (вертикаль — то направление,
    чьи рёбра на рисунке ближе всего к вертикали)."""
    V = vanishing_points(o)
    if V is not None and o.get("kind") == "vps" and o.get("vp_group"):
        return _overlay_scene(o, V)
    if V is None or "A" not in o:
        return {}
    A, B = np.array(o["A"], float), np.array(o["B"], float)
    size = float(o.get("size") or 1)
    c = np.array(o.get("p") or (A.mean(0) if len(A) else [0, 0]), float)
    pts, dirs = [], []
    for v in V:
        far = abs(v[2]) < 1e-9 or np.linalg.norm(v[:2] / v[2] - c) > 60 * size
        pts.append(None if far else [float(v[0] / v[2]), float(v[1] / v[2])])
        dirs.append(v[:2] / (np.linalg.norm(v[:2]) or 1) if far else None)
    edge_axis = []
    for a, b in zip(A, B):
        devs = [_angle_to_vp(a, b, v) for v in V]
        edge_axis.append(int(np.argmin(devs)))
    # вертикальное направление: средний наклон его рёбер ближе всего к вертикали
    tilt = []
    for j in range(3):
        es = [(b - a) for a, b, k in zip(A, B, edge_axis) if k == j]
        tilt.append(np.mean([abs(e[0]) / (np.linalg.norm(e) or 1) for e in es]) if es else 9)
    up = int(np.argmin(tilt))
    h = [j for j in range(3) if j != up]
    horizon = None
    p0, p1 = pts[h[0]], pts[h[1]]
    if p0 and p1:
        horizon = [p0, p1]
    elif p0 or p1:
        q = np.array(p0 or p1)
        d = dirs[h[1]] if p0 else dirs[h[0]]
        horizon = [list(q - d * 3 * size), list(q + d * 3 * size)]
    if horizon:
        # продлить горизонт за края рисунка
        q0, q1 = np.array(horizon[0]), np.array(horizon[1])
        d = (q1 - q0) / (np.linalg.norm(q1 - q0) or 1)
        horizon = [list(map(float, q0 - d * 20 * size)), list(map(float, q1 + d * 20 * size))]
    return {"vps": pts, "edge_axis": edge_axis, "horizon": horizon, "up": up}


def _overlay_scene(o: dict, V) -> dict:
    """Слои для проверки по точкам схода (scene.py): первая точка — вертикаль, остальные — горизонтали на общем
    горизонте; горизонт — прямая через две из них (или через одну и направление к бесконечной)."""
    size = float(o.get("size") or 1)
    drawn = np.array(o.get("drawn") or [[[0, 0], [0, 0]]], float)
    c = drawn.reshape(-1, 2).mean(0)
    pts, dirs = [], []
    for v in V:
        far = abs(v[2]) < 1e-9 or np.linalg.norm(v[:2] / v[2] - c) > 60 * size
        pts.append(None if far else [float(v[0] / v[2]), float(v[1] / v[2])])
        dirs.append(v[:2] / (np.linalg.norm(v[:2]) or 1) if far else None)
    hz = list(range(1, len(V)))
    fin = [j for j in hz if pts[j] is not None]
    horizon = None
    if len(fin) >= 2:
        q0, q1 = np.array(pts[fin[0]]), np.array(pts[fin[1]])
    elif fin:
        q0 = np.array(pts[fin[0]])
        d = next((dirs[j] for j in hz if dirs[j] is not None), None)
        q1 = q0 + (d if d is not None else np.array([1.0, 0.0])) * size
    else:
        q0 = q1 = None
    if q0 is not None and np.linalg.norm(q1 - q0) > 1e-6:
        d = (q1 - q0) / np.linalg.norm(q1 - q0)
        horizon = [list(map(float, q0 - d * 20 * size)), list(map(float, q1 + d * 20 * size))]
    return {"vps": pts, "edge_axis": [], "horizon": horizon, "up": 0}

"""Коробки целиком: камера по трём точкам схода и пропорции рёбер в пространстве.

Три семейства рёбер коробки взаимно перпендикулярны. Тогда:
- три конечные точки схода образуют остроугольный треугольник; точка пересечения его высот — центр
  взгляда, отсюда фокусное расстояние. Тупой треугольник — такой коробки не увидеть ни с какой точки;
- при двух конечных точках и третьей на бесконечности предмет должен лежать между ними.
По камере каждое ребро переводится в пространство: глубина угла переносится по рёбрам от ближнего угла,
и получаются длины рёбер с точностью до общего масштаба. У куба три длины равны.
"""
from __future__ import annotations

import numpy as np


FAR = 20  # точка дальше FAR размеров предмета может считаться «на бесконечности» (треугольник почти вырожден)
CUBE = 1.35  # куб: отношение длин рёбер в пространстве, больше которого — «не куб»
OBTUSE = 98  # тупой угол треугольника точек схода, больше которого — ошибка (до него — неточность руки)


def _far(v, ctr, size):
    return not v["pt"] or np.hypot(*(np.array(v["pt"]) - ctr)) > FAR * size


def camera(V: list[dict], ctr: np.ndarray, size: float, page_ctr=None, page=None):
    """Камера по точкам схода. Сначала все конечные точки как есть; если камеры нет, а какая-то точка
    очень далеко, — она считается направлением на бесконечности (почти параллельные линии)."""
    for v in V:
        v["_far"] = not v["pt"]
    K, cam = _camera(V, ctr, page_ctr, page)
    if K is None and any(v["pt"] and _far(v, ctr, size) for v in V):
        for v in V:
            v["_far"] = _far(v, ctr, size)
        K2, cam2 = _camera(V, ctr, page_ctr, page)
        if K2 is not None or cam is None:
            return K2, cam2
    return K, cam


def _camera(V: list[dict], ctr: np.ndarray, page_ctr=None, page=None):
    fin = [np.array(v["pt"]) for v in V if not v["_far"]]
    if len(fin) == 3:
        a, b, c = fin
        M = np.array([c - b, c - a])
        if abs(np.linalg.det(M)) < 1e-9:
            return None, None
        p = np.linalg.solve(M, np.array([(c - b) @ a, (c - a) @ b]))
        dots = [-(a - p) @ (b - p), -(a - p) @ (c - p), -(b - p) @ (c - p)]
        if min(dots) <= 0:
            angs = []
            for x, y, z in ((a, b, c), (b, a, c), (c, a, b)):
                u, v = y - x, z - x
                angs.append(float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))))
            # угол треугольника тупой: камеры нет; чуть больше прямого — неточность, проверку пропускаем
            return None, ({"why": "obtuse", "angle": max(angs)} if max(angs) > OBTUSE else None)
        f2 = dots[0]
    elif len(fin) == 2:
        # центр взгляда — где-то на отрезке между точками; берём ближайшую к середине картинки точку
        # отрезка (не вплотную к концам). Камеры нет, только если вся картинка вне отрезка.
        a, b = fin
        L = float(np.linalg.norm(b - a))
        d = (b - a) / L
        q = np.asarray(page_ctr if page_ctr is not None else ctr)
        t = (q - a) @ d
        if page and not (min(((np.array(c) - a) @ d) for c in page) < L and max(((np.array(c) - a) @ d) for c in page) > 0):
            return None, {"why": "outside"}
        t = float(np.clip(t, 0.1 * L, 0.9 * L))
        p = a + d * t
        f2 = t * (L - t)
    else:
        return None, None
    f = float(np.sqrt(f2))
    return np.array([[f, 0, p[0]], [0, f, p[1]], [0, 0, 1.0]]), {"f": f, "p": p.tolist()}


def edge_lengths(lines, ids, fam_of, V, K, size):
    """Длины рёбер в пространстве по семействам (масштаб: глубина корневого угла = 1)."""
    Ki = np.linalg.inv(K)
    W = []
    for v in V:
        if v["pt"] and not v.get("_far"):
            vh = np.array([*v["pt"], 1.0])
        elif v["pt"]:
            d = np.array(v["pt"]) - np.array(v["_ctr"])
            vh = np.array([*(d / np.linalg.norm(d)), 0.0])
        else:
            vh = np.array([*v["dir"], 0.0])
        d = Ki @ vh
        W.append(K @ (d / np.linalg.norm(d)))
    # углы: кучки концов рёбер, где сходятся рёбра хотя бы двух семейств
    tol = 0.08 * size
    cl: list[list] = []
    for i in ids:
        for p in (lines[i]["a"], lines[i]["b"]):
            p = np.array(p)
            for c in cl:
                if np.hypot(*(c[0] / c[1] - p)) < tol:
                    c[0] += p
                    c[1] += 1
                    c[2].add(fam_of[i])
                    break
            else:
                cl.append([p.copy(), 1, {fam_of[i]}])
    C = [c[0] / c[1] for c in cl]
    corner = [len(c[2]) >= 2 for c in cl]

    def near(p):
        dd = [np.hypot(*(c - np.array(p))) for c in C]
        j = int(np.argmin(dd))
        return j if dd[j] < tol and corner[j] else -1

    edges = []
    for i in ids:
        # обрывок штриха (кусок пунктира, повтор у угла) — не ребро от угла до угла
        if lines[i]["len"] < 2.5 * tol:
            continue
        a, b = near(lines[i]["a"]), near(lines[i]["b"])
        if a >= 0 and b >= 0 and a != b:
            edges.append((a, b, fam_of[i]))
    if not edges:
        return None
    deg: dict[int, set] = {}
    for a, b, f in edges:
        deg.setdefault(a, set()).add(f)
        deg.setdefault(b, set()).add(f)
    root = max(deg, key=lambda c: (len(deg[c]), sum(1 for e in edges if c in e[:2])))
    depth = {root: 1.0}
    out: list[list[float]] = [[], [], []]
    queue, seen = [root], set()
    while queue:
        c0 = queue.pop(0)
        for n_e, (a, b, f) in enumerate(edges):
            if c0 not in (a, b) or n_e in seen:
                continue
            seen.add(n_e)
            o = b if a == c0 else a
            w, z0, ci = W[f], depth[c0], C[o]
            q = w[:2] - ci * w[2]
            t = float(((ci - C[c0]) * z0) @ q / (q @ q))
            out[f].append(abs(t))
            if o not in depth:
                depth[o] = z0 + t * w[2]
                queue.append(o)
    return {"len": out, "corners": [C[j].tolist() for j in range(len(C)) if corner[j]]}


def check_boxes(res: dict, opt: dict) -> list[dict]:
    """Проверка предметов, похожих на коробку: три семейства рёбер и почти все линии в них."""
    lines, vps = res["lines"], res["vps"]
    objs: dict[int, dict[int, list[int]]] = {}
    for i, l in enumerate(lines):
        if l["state"] != "short":
            objs.setdefault(l["comp"], {}).setdefault(l["vp"], []).append(i)
    allp = np.array([p for l in lines for p in (l["a"], l["b"])])
    page_ctr = (allp.max(0) + allp.min(0)) / 2 if len(allp) else None
    page = [allp.min(0), allp.max(0), [allp.min(0)[0], allp.max(0)[1]], [allp.max(0)[0], allp.min(0)[1]]] if len(allp) else None
    boxes = []
    for c, fam in objs.items():
        all_ids = [i for ids in fam.values() for i in ids]
        fam = {k: v for k, v in fam.items() if k >= 0 and len(v) >= 2}
        if len(fam) < 3:
            continue
        fams = sorted(fam, key=lambda k: -sum(lines[i]["len"] for i in fam[k]))[:3]
        ids = [i for k in fams for i in fam[k]]
        tot = sum(lines[i]["len"] for i in all_ids)
        # одна коробка: в трёх семействах почти вся длина линий предмета, у каждого семейства ≥ 3 линий,
        # а линий немного (12 рёбер, повторы штриха и пунктир) — сложный предмет так не проверить
        if sum(lines[i]["len"] for i in ids) < 0.85 * tot or min(len(fam[k]) for k in fams) < 3 or len(all_ids) > 24:
            continue
        pts = np.array([p for i in ids for p in (lines[i]["a"], lines[i]["b"])])
        size = float(np.hypot(*(pts.max(0) - pts.min(0))))
        ctr = (pts.max(0) + pts.min(0)) / 2
        V = [{**vps[k], "_ctr": ctr.tolist()} for k in fams]
        K, cam = camera(V, ctr, size, page_ctr, page)
        box = {"comp": int(c), "vps": fams, "bbox": [pts.min(0).tolist(), pts.max(0).tolist()], "cam": cam}
        boxes.append(box)
        # точка схода по трём коротким рёбрам неточна: ошибки — только когда нарисованы все рёбра (≥ 4)
        full = min(len(fam[k]) for k in fams) >= 4
        box["full"] = full
        if K is None:
            if not full:
                continue
            if cam and cam["why"] == "obtuse":
                box["state"] = "err"
                res["issues"].append({"sev": 2, "kind": "camera", "title": f"Точки схода коробки не дают прямых углов (угол треугольника {cam['angle']:.0f}°)", "vps": fams})
            elif cam:
                box["state"] = "err"
                res["issues"].append({"sev": 2, "kind": "camera", "title": "Коробка не между точками схода", "vps": fams})
            continue
        fam_of = {i: j for j, k in enumerate(fams) for i in fam[k]}
        el = edge_lengths(lines, ids, fam_of, V, K, size)
        if not el or min(len(x) for x in el["len"]) == 0:
            continue
        med = [float(np.median(x)) for x in el["len"]]
        ratio = [m / min(med) for m in med]
        # разброс внутри семейства: параллельные рёбра коробки равны
        spread = max(float(np.max(x) / np.min(x)) if min(x) > 0 else 9 for x in el["len"] if len(x) >= 2) if any(len(x) >= 2 for x in el["len"]) else 1.0
        box.update(lengths=el["len"], ratio=ratio, spread=spread, corners=el["corners"], state="ok")
        txt = " : ".join(f"{x:.1f}".replace(".", ",") for x in sorted(ratio))
        if opt.get("cubes") and full and max(ratio) > CUBE:
            box["state"] = "err"
            res["issues"].append({"sev": 2, "kind": "cube", "title": f"Не куб: рёбра в пространстве {txt}", "vps": fams})
        elif opt.get("cubes") and max(ratio) > CUBE:
            # рёбра нашлись не все: мерка неточна — заметка, не ошибка
            box["state"] = "warn"
            res["issues"].append({"sev": 1, "kind": "cube", "title": f"Похоже, не куб: рёбра в пространстве {txt} (нашлись не все рёбра)", "vps": fams})
        else:
            res["issues"].append({"sev": 0, "kind": "prop", "title": f"Пропорции коробки {txt}", "vps": fams})
        # заметка, не ошибка: ребро, частично закрытое другим предметом, тоже выходит короче
        if spread > 1.6:
            res["issues"].append({"sev": 1, "kind": "uneven", "title": f"Параллельные рёбра коробки разной длины (до {spread:.1f} раза)".replace(".", ","), "vps": fams})
    return boxes

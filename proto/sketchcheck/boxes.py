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
        for v in V:
            v["_far"] = not v["pt"]
    # треугольник чуть тупой (неточность руки): самая дальняя точка — почти на бесконечности
    if K is None and cam is None and all(v["pt"] for v in V):
        k = int(np.argmax([np.hypot(*(np.array(v["pt"]) - ctr)) for v in V]))
        for j, v in enumerate(V):
            v["_far"] = j == k
        K2, cam2 = _camera(V, ctr, page_ctr, page)
        if K2 is not None:
            return K2, cam2
        for v in V:
            v["_far"] = not v["pt"]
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


def _vp_fit(segs: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Точка схода группы отрезков (однородная, в нормированных координатах): min Σ w (l·v)²."""
    a, b = segs[:, :2], segs[:, 2:]
    l = np.cross(np.c_[a, np.ones(len(a))], np.c_[b, np.ones(len(b))])
    l /= np.linalg.norm(l[:, :2], axis=1)[:, None]
    _, _, vt = np.linalg.svd(l * np.sqrt(w)[:, None])
    return vt[-1]


def _sin_to(segs: np.ndarray, v: np.ndarray) -> np.ndarray:
    a, b = segs[:, :2], segs[:, 2:]
    d = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    m = (a + b) / 2
    u = (v[:2][None, :] - m * v[2]) * np.sign(v[2] or 1)
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-12)[:, None]
    return np.abs(d[:, 0] * u[:, 1] - d[:, 1] * u[:, 0])


def fit_three(lines: list[dict], ids: list[int], seed: int = 1):
    """Ровно три точки схода на предмет (коробка): кучки по направлению линий → уточнение точек
    и переразбивка линий по ближайшей точке. Возвращает (группы id, точки схода в px) или None."""
    if len(ids) < 6:
        return None
    S = np.array([[*lines[i]["a"], *lines[i]["b"]] for i in ids], float)
    c = S.reshape(-1, 2).mean(0)
    sc = np.ptp(S.reshape(-1, 2), 0).max() / 2 or 1
    N = (S - np.r_[c, c]) / sc
    w = np.array([lines[i]["len"] for i in ids])
    th = np.arctan2(N[:, 3] - N[:, 1], N[:, 2] - N[:, 0])
    X = np.c_[np.cos(2 * th), np.sin(2 * th)]
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(12):
        # начало: три направления, далёкие друг от друга (k-means++ по удвоенному углу)
        cen = [X[rng.choice(len(X), p=w / w.sum())]]
        for _k in range(2):
            d2 = np.min([((X - q) ** 2).sum(1) for q in cen], axis=0) * w
            cen.append(X[rng.choice(len(X), p=d2 / d2.sum())] if d2.sum() > 0 else X[0])
        lab = np.argmin([((X - q) ** 2).sum(1) for q in cen], axis=0)
        for _it in range(15):
            if min((lab == k).sum() for k in range(3)) < 2:
                break
            V = [_vp_fit(N[lab == k], w[lab == k]) for k in range(3)]
            E = np.array([_sin_to(N, v) for v in V])
            new = np.argmin(E, axis=0)
            if (new == lab).all():
                break
            lab = new
        if min((lab == k).sum() for k in range(3)) < 2:
            continue
        V = [_vp_fit(N[lab == k], w[lab == k]) for k in range(3)]
        E = np.array([_sin_to(N, v) for v in V])
        cost = float((w * E.min(0) ** 2).sum())
        if best is None or cost < best[0]:
            best = (cost, lab.copy(), V, E.min(0))
    if best is None:
        return None
    _, lab, V, err = best
    groups = [[ids[j] for j in range(len(ids)) if lab[j] == k and err[j] < np.sin(np.radians(10))] for k in range(3)]
    out = []
    for v in V:
        if abs(v[2]) * 1e4 < np.hypot(v[0], v[1]):
            d = v[:2] / np.hypot(v[0], v[1])
            out.append({"pt": None, "dir": d.tolist()})
        else:
            out.append({"pt": (v[:2] / v[2] * sc + c).tolist(), "dir": None})
    return groups, out


def vp_of(lines: list[dict], ids: list[int]) -> dict:
    """Точка схода по линиям ids (в px): конечная точка или направление."""
    S = np.array([[*lines[i]["a"], *lines[i]["b"]] for i in ids], float)
    c = S.reshape(-1, 2).mean(0)
    sc = np.abs(S.reshape(-1, 2) - c).max() or 1
    v = _vp_fit((S - np.r_[c, c]) / sc, np.array([lines[i]["len"] for i in ids]))
    if abs(v[2]) * 1e4 < np.hypot(v[0], v[1]):
        return {"pt": None, "dir": (v[:2] / np.hypot(v[0], v[1])).tolist()}
    return {"pt": (v[:2] / v[2] * sc + c).tolist(), "dir": None}


def join_edges(lines: list[dict], group: list[int], size: float) -> list[dict]:
    """Штрихи одного направления на одной прямой — одно ребро (набросок ведёт ребро несколькими
    короткими штрихами с промежутками): поперёк ближе 3% предмета, промежуток до 25%."""
    segs = sorted(({"a": np.array(lines[i]["a"], float), "b": np.array(lines[i]["b"], float)} for i in group), key=lambda q: -np.hypot(*(q["b"] - q["a"])))
    out: list[dict] = []
    for q in segs:
        for e in out:
            d = e["b"] - e["a"]
            L = np.linalg.norm(d)
            u = d / L
            n = np.array([-u[1], u[0]])
            if max(abs((q["a"] - e["a"]) @ n), abs((q["b"] - e["a"]) @ n)) > 0.03 * size:
                continue
            t = sorted([(q["a"] - e["a"]) @ u, (q["b"] - e["a"]) @ u])
            if t[0] - L > 0.25 * size or -t[1] > 0.25 * size:
                continue
            lo, hi = min(0.0, t[0]), max(L, t[1])
            e["a"], e["b"] = e["a"] + u * lo, e["a"] + u * hi
            break
        else:
            out.append(dict(q))
    return [{"a": e["a"].tolist(), "b": e["b"].tolist(), "len": float(np.hypot(*(e["b"] - e["a"])))} for e in out]


def _objects(lines: list[dict], ids: list[int]) -> list[list[int]]:
    """Предметы для режима кубов: части рисунка, чьи рамки перекрываются или почти касаются, — один
    предмет (у наброска линия рвётся, и одна коробка распадается на куски)."""
    comps: dict[int, list[int]] = {}
    for i in ids:
        comps.setdefault(lines[i]["comp"], []).append(i)
    boxes = []
    for c, m in comps.items():
        p = np.array([q for i in m for q in (lines[i]["a"], lines[i]["b"])])
        boxes.append([p.min(0), p.max(0), m])
    merged = True
    while merged:
        merged = False
        for x in range(len(boxes)):
            for y in range(x + 1, len(boxes)):
                a0, a1, _ = boxes[x]
                b0, b1, _ = boxes[y]
                # зазор между рамками меньше 8% большей из них
                g = 0.08 * max(np.hypot(*(a1 - a0)), np.hypot(*(b1 - b0)))
                if (np.maximum(a0, b0) - np.minimum(a1, b1) <= g).all():
                    boxes[x] = [np.minimum(a0, b0), np.maximum(a1, b1), boxes[x][2] + boxes[y][2]]
                    del boxes[y]
                    merged = True
                    break
            if merged:
                break
    return [b[2] for b in boxes]


def _one_box(res, opt, lines, cand, page_ctr, page):
    """Оценка одного кандидата в коробки: (коробка, замечания) или None."""
    c, all_ids, groups, V0, fams, area = cand
    issues: list[dict] = []
    fams = fams or []
    ids = [i for g in groups for i in g]
    tot = sum(lines[i]["len"] for i in all_ids)
    # одна коробка: в трёх семействах почти вся длина линий предмета, у каждого семейства ≥ 3 линий
    if not ids or sum(lines[i]["len"] for i in ids) < 0.85 * tot or min(len(g) for g in groups) < 3:
        return None
    pts = np.array([p for i in ids for p in (lines[i]["a"], lines[i]["b"])])
    size = float(np.hypot(*(pts.max(0) - pts.min(0))))
    ctr = (pts.max(0) + pts.min(0)) / 2
    V = [{**v, "_ctr": ctr.tolist()} for v in V0]
    K, cam = camera(V, ctr, size, page_ctr, page)
    box = {"comp": int(c), "vps": fams, "fit3": area is not None, "pts": [v["pt"] for v in V0], "bbox": [pts.min(0).tolist(), pts.max(0).tolist()], "cam": cam}
    # точка схода по трём коротким рёбрам неточна: ошибки — только когда нарисованы все рёбра (≥ 4)
    full = min(len(g) for g in groups) >= 4
    box["full"] = full
    if K is None:
        if not full:
            return box, issues
        if cam and cam["why"] == "obtuse":
            box["state"] = "err"
            issues.append({"sev": 2, "kind": "camera", "title": f"Точки схода коробки не дают прямых углов (угол треугольника {cam['angle']:.0f}°)", "vps": fams})
        elif cam:
            box["state"] = "err"
            issues.append({"sev": 2, "kind": "camera", "title": "Коробка не между точками схода", "vps": fams})
        return box, issues
    fam_of = {i: j for j, g in enumerate(groups) for i in g}
    el = edge_lengths(lines, ids, fam_of, V, K, size)
    if not el or min(len(x) for x in el["len"]) == 0:
        return box, issues
    med = [float(np.median(x)) for x in el["len"]]
    ratio = [m / min(med) for m in med]
    # разброс внутри семейства: параллельные рёбра коробки равны
    spread = max(float(np.max(x) / np.min(x)) if min(x) > 0 else 9 for x in el["len"] if len(x) >= 2) if any(len(x) >= 2 for x in el["len"]) else 1.0
    box.update(lengths=el["len"], ratio=ratio, spread=spread, corners=el["corners"], state="ok")
    txt = " : ".join(f"{x:.1f}".replace(".", ",") for x in sorted(ratio))
    if opt.get("cubes") and full and max(ratio) > CUBE:
        box["state"] = "err"
        issues.append({"sev": 2, "kind": "cube", "title": f"Не куб: рёбра в пространстве {txt}", "vps": fams})
    elif opt.get("cubes") and max(ratio) > CUBE:
        # рёбра нашлись не все: мерка неточна — заметка, не ошибка
        box["state"] = "warn"
        issues.append({"sev": 1, "kind": "cube", "title": f"Похоже, не куб: рёбра в пространстве {txt} (нашлись не все рёбра)", "vps": fams})
    else:
        issues.append({"sev": 0, "kind": "prop", "title": f"Пропорции коробки {txt}", "vps": fams})
    # заметка, не ошибка: ребро, частично закрытое другим предметом, тоже выходит короче
    if spread > 1.6:
        issues.append({"sev": 1, "kind": "uneven", "title": f"Параллельные рёбра коробки разной длины (до {spread:.1f} раза)".replace(".", ","), "vps": fams})
    return box, issues


def check_boxes(res: dict, opt: dict) -> list[dict]:
    """Проверка предметов, похожих на коробку: три семейства рёбер и почти все линии в них.

    Обычно семейства — точки схода общего разбора внутри предмета. В режиме кубов (opt["cubes"])
    на каждый предмет подбираются ровно три точки схода (fit_three): общий разбор дробит многократный
    штрих маленького наброска на лишние направления."""
    lines, vps = res["lines"], res["vps"]
    allp = np.array([p for l in lines for p in (l["a"], l["b"])])
    page_ctr = (allp.max(0) + allp.min(0)) / 2 if len(allp) else None
    page = [allp.min(0), allp.max(0), [allp.min(0)[0], allp.max(0)[1]], [allp.max(0)[0], allp.min(0)[1]]] if len(allp) else None
    cands = []  # (имя предмета, все id, [id по семействам ×3], [точки схода ×3], номера ТС общего разбора)
    objs: dict[int, dict[int, list[int]]] = {}
    for i, l in enumerate(lines):
        if l["state"] != "short":
            objs.setdefault(l["comp"], {}).setdefault(l["vp"], []).append(i)
    for c, fam in objs.items():
        all_ids = [i for ids in fam.values() for i in ids]
        fam = {k: v for k, v in fam.items() if k >= 0 and len(v) >= 2}
        if len(fam) < 3:
            continue
        fams = sorted(fam, key=lambda k: -sum(lines[i]["len"] for i in fam[k]))[:3]
        # линий немного (12 рёбер, повторы штриха и пунктир) — сложный предмет так не проверить
        if len(all_ids) > 24:
            continue
        # точки схода — заново по рёбрам самой коробки: общая точка рисунка тянется линиями других предметов
        cands.append((c, all_ids, [fam[k] for k in fams], [vp_of(lines, fam[k]) for k in fams], fams))
    if opt.get("cubes"):
        used = [i for i, l in enumerate(lines) if l["state"] != "short"]
        for m in _objects(lines, used):
            p = np.array([q for i in m for q in (lines[i]["a"], lines[i]["b"])])
            size = float(np.hypot(*np.ptp(p, 0)))
            # обрывки и повторы у углов — не рёбра; короткие штрихи ребра сшиваются после подбора точек
            big = [i for i in m if lines[i]["len"] >= 0.06 * size]
            fit = fit_three(lines, big)
            if fit and len(big) <= 60:
                groups, V = fit
                L2, g2 = [], []
                for g in groups:
                    j = join_edges(lines, g, size)
                    g2.append(list(range(len(L2), len(L2) + len(j))))
                    L2 += j
                # прочие линии предмета (не попавшие в три направления) — для доли длины
                rest = [{"a": lines[i]["a"], "b": lines[i]["b"], "len": lines[i]["len"]} for i in big if not any(i in g for g in groups)]
                L2 += rest
                cands.append((lines[m[0]]["comp"], list(range(len(L2))), g2, V, None, set(m), L2))
    cands = [x if len(x) == 7 else (*x, None, lines) for x in cands]
    done = [(_one_box(res, opt, cand[6], cand[:6], page_ctr, page), cand) for cand in cands]
    done = [(r, cand) for r, cand in done if r is not None]
    # выбор на предмет: обычный путь, если он нашёл коробку полностью; иначе подбор трёх точек
    reg = [(r, cand) for r, cand in done if cand[5] is None]
    fit = [(r, cand) for r, cand in done if cand[5] is not None]
    chosen = []
    for r, cand in fit:
        over = [x for x in reg if set(x[1][1]) & cand[5]]  # id обычного пути — номера линий разбора
        if not over or (r[0].get("full") and not any(x[0][0].get("full") for x in over)):
            chosen.append(r)
            reg = [x for x in reg if x not in over]
    chosen = [x[0] for x in reg] + chosen
    boxes = []
    for box, issues in chosen:
        boxes.append(box)
        res["issues"].extend(issues)
    return boxes

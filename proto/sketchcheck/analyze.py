"""Разбор рисунка целиком: линии (LSD) → точки схода (J-linkage) → горизонт → ошибки.

Правила те же, что во вкладке «Рисунок целиком» (src/worker.js, analyzeWhole), чтобы сравнение было
честным: меняются распознавание линий и поиск точек схода.
"""
from __future__ import annotations

import time

import numpy as np

from .boxes import check_boxes
from .ellipses import ell_dist, find_ellipses
from .lines import detect_lines
from .vps import LineSet, distinct, jlinkage


def _seg_dist(p, a, b):
    v = b - a
    t = np.clip(((p - a) @ v) / (v @ v or 1), 0, 1)
    return float(np.hypot(*(p - a - t * v)))


def analyze(path: str, opt: dict | None = None) -> dict:
    opt = opt or {}
    t0 = time.time()
    det = detect_lines(path, opt.get("detector", "lsd"))
    lines = [l for l in det["lines"] if l["len"] >= 6]
    res = {"lines": [], "vps": [], "issues": [], "ellipses": [], "horizon": None}
    if len(lines) < 3:
        res["ms"] = (time.time() - t0) * 1000
        return res
    pts = np.array([p for l in lines for p in (l["a"], l["b"])])
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    diag = float(np.hypot(x1 - x0, y1 - y0)) or 1
    # эллипсы (замкнутые петли); линии, лежащие на них, — их куски, а не рёбра
    ells = find_ellipses(det["mask"], det["width"], diag)

    def on_ell(l):
        for e in ells:
            if l["len"] >= 1.6 * e["a"]:
                continue
            P = np.array([l["a"] + (l["b"] - l["a"]) * t for t in np.linspace(0, 1, 9)])
            if (ell_dist(e, P) <= max(2.5, 0.08 * (e["a"] + e["b"]))).sum() >= 6:
                return True
        return False

    lines = [l for l in lines if not on_ell(l)]
    if len(lines) < 3:
        res["ms"] = (time.time() - t0) * 1000
        return res
    c0 = ((x0 + x1) / 2, (y0 + y1) / 2)
    min_len = max(10.0, 0.02 * diag)
    ls = LineSet(lines, diag, c0)
    n = len(lines)
    use = ls.LEN >= min_len

    # предметы: линии, которые касаются друг друга концами или упираются в середину
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    tol_c = max(6.0, 0.015 * diag)
    A = np.array([l["a"] for l in lines])
    B = np.array([l["b"] for l in lines])
    used = np.where(use)[0]
    for x in used:
        for y in used:
            if x < y and min(_seg_dist(A[x], A[y], B[y]), _seg_dist(B[x], A[y], B[y]), _seg_dist(A[y], A[x], B[x]), _seg_dist(B[y], A[x], B[x])) < tol_c:
                parent[find(x)] = find(y)
    comp = np.array([find(i) for i in range(n)])
    comp_size = {}
    for c in set(comp[used]):
        p = np.vstack([np.vstack([A[i], B[i]]) for i in used if comp[i] == c])
        comp_size[c] = float(np.hypot(*(p.max(0) - p.min(0))))

    def weak(ids):
        # меньше 10 линий, и ни одной длиннее 10% своего предмета — случайное схождение мелочи
        return len(ids) < 10 and max(ls.LEN[i] / comp_size.get(comp[i], diag) for i in ids) < 0.1

    # точки схода: J-linkage внутри каждого предмета (иначе склеиваются линии разных коробок),
    # затем одинаковые точки разных предметов объединяются
    vps = []
    for c in sorted(set(comp[used])):
        m = use & (comp == c)
        if m.sum() < 3:
            continue
        for g in jlinkage(ls, m, seed=opt.get("seed", 1)):
            if len(g) < 3 or distinct(ls, g) < 3 or weak(g):
                continue
            own = np.where(m)[0]
            v = ls.refine(g)
            ins = own[ls.sin_to(v, own) <= ls.ST[own]]
            if len(ins) >= 3:
                v = ls.refine(ins)
            vps.append({"v": v, "ids": list(g)})

    def is_vert(ids):
        w = ls.LEN[ids]
        dy = np.abs(np.array([lines[i]["d"][1] for i in ids]))
        return (w * dy).sum() / w.sum() > np.cos(np.radians(20))

    merged = True
    while merged:
        merged = False
        best = None
        for x in range(len(vps)):
            for y in range(x + 1, len(vps)):
                ids = vps[x]["ids"] + vps[y]["ids"]
                v = ls.refine(ids)
                r = ls.sin_to(v, np.array(ids)) / ls.ST[ids]
                ok = r.max() <= 1.2 if is_vert(vps[x]["ids"]) and is_vert(vps[y]["ids"]) else (r.max() <= 1 and (r * r).mean() <= 0.3)
                if ok and (best is None or r.max() < best[0]):
                    best = (r.max(), x, y, v, ids)
        if best:
            _, x, y, v, ids = best
            vps[x] = {"v": v, "ids": ids}
            del vps[y]
            merged = True
    # линии без своей точки — только весомые группы
    have = {i for P in vps for i in P["ids"]}
    rest = np.array([i in used and i not in have and ls.LEN[i] >= 1.5 * min_len for i in range(n)])
    if rest.sum() >= 3:
        for g in jlinkage(ls, rest, seed=opt.get("seed", 1)):
            if len(g) >= 3 and distinct(ls, g) >= 3 and not weak(g) and ls.LEN[g].sum() >= 0.2 * diag:
                vps.append({"v": ls.refine(g), "ids": list(g)})

    def pick(i, vlist):
        own = (-1, np.inf, 1.0)
        anyv = (-1, np.inf, 1.0)
        for k, P in enumerate(vlist):
            s = float(ls.sin_to(P["v"], np.array([i]))[0])
            r = s / ls.ST[i]
            mine = sum(1 for j in P["ids"] if j != i and comp[j] == comp[i]) >= 2
            if mine and r < own[1]:
                own = (k, r, s)
            if r < anyv[1]:
                anyv = (k, r, s)
        return own if own[0] >= 0 and (own[1] <= 1 or own[2] <= np.sin(np.radians(10)) or anyv[1] > 1) else anyv

    for _ in range(3):
        if not vps:
            break
        grp = [[] for _ in vps]
        for i in used:
            k, r, _s = pick(i, vps)
            if k >= 0 and r <= 1:
                grp[k].append(i)
        vps = [{"v": ls.refine(g) if len(g) >= 3 else P["v"], "ids": g} for P, g in zip(vps, grp)]
        vps = [P for P in vps if len(P["ids"]) >= 3 and distinct(ls, P["ids"]) >= 3 and not weak(P["ids"])]

    out_vps = []
    for k, P in enumerate(vps):
        px = ls.to_px(P["v"])
        out_vps.append({"k": k, **px, "n": len(P["ids"]), "ids": [int(i) for i in P["ids"]], "len": float(ls.LEN[P["ids"]].sum()), "kind": "other"})
    line_out = []
    for i in range(n):
        if not use[i]:
            k, r, s = pick(i, vps) if vps else (-1, np.inf, 1.0)
            line_out.append({"a": lines[i]["a"].tolist(), "b": lines[i]["b"].tolist(), "len": lines[i]["len"], "state": "short", "comp": int(comp[i]), "vp": k if r <= 1 else -1, "ang": float(np.degrees(np.arcsin(s))), "r": float(r)})
            continue
        k, r, s = pick(i, vps) if vps else (-1, np.inf, 1.0)
        line_out.append({"a": lines[i]["a"].tolist(), "b": lines[i]["b"].tolist(), "len": lines[i]["len"], "state": "ok" if k >= 0 and r <= 1 else "free", "comp": int(comp[i]), "vp": k, "ang": float(np.degrees(np.arcsin(s))), "r": float(r)})

    # вертикали: группа, чьи линии почти вертикальны
    vert = None
    for P, Q in zip(out_vps, vps):
        if is_vert(Q["ids"]) and (vert is None or P["len"] > vert["len"]):
            vert = P
    if vert:
        vert["kind"] = "vert"
    for P, Q in zip(out_vps, vps):
        if P is not vert and is_vert(Q["ids"]):
            P["kind"] = "vert2"
    if vert:
        d = np.array(vert["pt"]) - c0 if vert["pt"] else np.array(vert["dir"])
        n_down = d / np.linalg.norm(d)
    else:
        n_down = np.array([0.0, 1.0])
    if n_down[1] < 0:
        n_down = -n_down
    u = np.array([-n_down[1], n_down[0]])
    fams = [k for k, P in enumerate(out_vps) if P is not vert and P["kind"] != "vert2"]

    def on_horizon(ids, h):
        ids = np.array(ids)
        W2 = ls.LEN[ids].sum()

        def ev(v):
            r = ls.sin_to(v, ids) / ls.ST[ids]
            return (float((ls.LEN[ids] * r * r).sum() / W2), float(r.max()), v)

        best = ev(np.array([u[0], u[1], 0.0]))
        ths = np.linspace(-np.pi / 2 * 0.999, np.pi / 2 * 0.999, 181)
        for th in ths:
            v = np.array([n_down[0] * h + u[0] * np.tan(th), n_down[1] * h + u[1] * np.tan(th), 1.0])
            e = ev(v)
            if e[0] < best[0]:
                best = e
        return best

    fits = lambda e: e[1] <= 1.5 and e[0] <= 0.35
    if fams:
        hs = list(np.arange(-6, 6.01, 0.1))
        for k in fams:
            P = out_vps[k]
            if P["pt"]:
                hs.append(((np.array(P["pt"]) - c0) @ n_down) / ls.sc)
        best = None
        for h in hs:
            es = [on_horizon(vps[k]["ids"], h) for k in fams]
            good = sum(out_vps[k]["len"] for k, e in zip(fams, es) if fits(e))
            cost = sum(min(e[0], 9) * out_vps[k]["len"] for k, e in zip(fams, es))
            if best is None or good > best[1] + 1e-6 or (abs(good - best[1]) < 1e-6 and cost < best[2]):
                best = (h, good, cost, es)
        h0 = best[0] * ls.sc
        res["horizon"] = {"p": (np.array(c0) + n_down * h0).tolist(), "dir": u.tolist(), "h": float(h0)}
        for k, e in zip(fams, best[3]):
            P = out_vps[k]
            P["kind"] = "hor" if P["pt"] else ("front" if abs(np.array(P["dir"]) @ n_down) < np.sin(np.radians(4)) else "incl")
            if fits(e):
                continue
            off = ((np.array(P["pt"]) - c0) @ n_down - h0) if P["pt"] else 0
            # наклонное направление: точка внутри рамки своего предмета или почти над / под рисунком
            cs = {comp[i] for i in vps[k]["ids"]}
            pp = np.vstack([np.vstack([A[i], B[i]]) for i in used if comp[i] in cs])
            fb0, fb1 = pp.min(0), pp.max(0)
            mg = 0.05 * float(np.hypot(*(fb1 - fb0)))
            inside = P["pt"] and fb0[0] - mg < P["pt"][0] < fb1[0] + mg and fb0[1] - mg < P["pt"][1] < fb1[1] + mg
            in_bb = P["pt"] and x0 < P["pt"][0] < x1 and y0 < P["pt"][1] < y1
            steep = P["pt"] and not in_bb and abs(off) > np.hypot(*(np.array(P["pt"]) - c0)) * np.sin(np.pi / 4)
            if inside or steep:
                P["kind"] = "incl"
                res["issues"].append({"sev": 1, "kind": "incl", "title": f"Наклонное направление (ТС {k + 1})", "vps": [k]})
                continue
            P["kind"] = "off"
            res["issues"].append({"sev": 2 if e[1] > 2.2 else 1, "kind": "offhor", "title": f"Точка схода {k + 1} {'выше' if off < 0 else 'ниже'} горизонта", "vps": [k]})

    # линии мимо точки схода своего предмета
    for i, l in enumerate(line_out):
        if l["state"] != "free" or l["vp"] < 0 or l["ang"] > 10:
            continue
        P = vps[l["vp"]]
        mine = [j for j in P["ids"] if j != i and comp[j] == comp[i]]
        # другое объяснение: при слабых доводах линия и соседняя сходятся на горизонте
        if res["horizon"] and not is_vert([i]) and len(mine) <= 2:
            hn = res["horizon"]["h"] / ls.sc
            if any(abs(lines[j]["d"] @ lines[i]["d"]) > np.cos(np.radians(30)) and on_horizon([i, j], hn)[1] <= 1 for j in mine):
                continue
        l["state"] = "err" if l["r"] > 1.6 else "warn"
    # эллипсы: короткая ось — вдоль оси цилиндра, в точку схода его сторон (или ближайшую, до 20°)
    def acute(p, q):
        return float(np.degrees(np.arccos(min(1.0, abs(p @ q)))))

    for e in ells:
        m_ax = np.array([-np.sin(e["ang"]), np.cos(e["ang"])])
        ratio = e["b"] / e["a"]
        dir_to = lambda P: (lambda d: d / np.linalg.norm(d))(np.array(P["pt"]) - e["c"]) if P["pt"] else np.array(P["dir"])
        vote = {}
        for i, l in enumerate(line_out):
            if l["vp"] < 0 or l["state"] not in ("ok", "err", "warn"):
                continue
            d = np.array(l["b"]) - np.array(l["a"])
            d /= np.linalg.norm(d)
            if acute(d, m_ax) > 25 or min(ell_dist(e, np.array([l["a"], l["b"]]))) > max(4, 0.3 * e["b"]):
                continue
            vote[l["vp"]] = vote.get(l["vp"], 0) + l["len"]
        k = max(vote, key=vote.get) if vote else -1
        by = "sides" if k >= 0 else ""
        if k < 0:
            cand = [(acute(m_ax, dir_to(P)), j) for j, P in enumerate(out_vps)]
            cand = [c for c in cand if c[0] < 20]
            if cand:
                k, by = min(cand)[1], "near"
        out = {"c": e["c"], "a": e["a"], "b": e["b"], "ang": e["ang"], "vp": k, "by": by, "state": "free"}
        if k >= 0:
            dev = acute(m_ax, dir_to(out_vps[k]))
            tol = 12 + 5 * ratio * ratio
            out.update(dev=dev, tol=tol, state="round" if ratio > 0.75 else "ok" if dev <= tol else "err")
            if out["state"] == "err":
                res["issues"].append({"sev": 2 if dev > tol + 8 else 1, "kind": "ellipse", "title": f"Эллипс повёрнут на {dev:.0f}°"})
        res["ellipses"].append(out)
    errs = [i for i, l in enumerate(line_out) if l["state"] == "err"]
    if errs:
        res["issues"].insert(0, {"sev": 2, "kind": "miss", "title": f"Линий мимо точки схода: {len(errs)}", "lines": errs})
    res["lines"] = line_out
    res["vps"] = out_vps
    res["boxes"] = check_boxes(res, opt)
    res["ms"] = (time.time() - t0) * 1000
    return res

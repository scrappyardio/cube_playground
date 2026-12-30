"""Проверка листов с несколькими предметами: синтетические рисунки собираются по четыре на лист (2×2,
у каждого своя камера), лист разбирается целиком, и каждый предмет судится так же, как одиночный рисунок.

    python -m sketch3d.bench.sheet_eval <папка синтетики> [--sheets 10] [--out папка]

Что видно: сколько предметов найдено на листе (должно быть 4) и сколько из них разобраны верно —
это сравнивается с разбором тех же рисунков по одному (eval_last.json, если есть).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d.core import analyze, objects_of  # noqa: E402
from sketch3d.bench.evaluate import judge  # noqa: E402

GAP = 40  # поля между рисунками на листе, px


def make_sheet(d: str, items: list, out: str):
    imgs = [cv2.imread(os.path.join(d, t["file"])) for t in items]
    h = max(i.shape[0] for i in imgs)
    w = max(i.shape[1] for i in imgs)
    sheet = np.full((2 * h + 3 * GAP, 2 * w + 3 * GAP, 3), 255, np.uint8)
    offs = []
    for k, im in enumerate(imgs):
        y, x = GAP + (k // 2) * (h + GAP), GAP + (k % 2) * (w + GAP)
        sheet[y : y + im.shape[0], x : x + im.shape[1]] = im
        offs.append((x, y, im.shape[1], im.shape[0]))
    cv2.imwrite(out, sheet)
    return offs


def shifted(tr: dict, dx: float, dy: float) -> dict:
    tr = dict(tr)
    tr["P"] = (np.array(tr["P"]) + [dx, dy]).tolist()
    return tr


def one(args):
    d, items, path = args
    offs = make_sheet(d, items, path)
    r = analyze(path, cube_intent=False)
    objs = objects_of(r)
    res = []
    for t, (x, y, w, h) in zip(items, offs):
        tr = json.load(open(os.path.join(d, t["truth"])))
        # предмет листа, чья рамка — в этой клетке
        mine = [o for o in objs if "bbox" in o and x <= (o["bbox"][0][0] + o["bbox"][1][0]) / 2 <= x + w and y <= (o["bbox"][0][1] + o["bbox"][1][1]) / 2 <= y + h]
        if len(objs) == 1 and "bbox" not in objs[0]:
            mine = []
        o = judge(t, shifted(tr, x, y), mine[0] if len(mine) == 1 else {})
        o["found"] = len(mine)
        res.append(o)
    return {"sheet": path, "objects": len(objs), "items": res}


def main(argv):
    d = argv[0]
    n = int(argv[argv.index("--sheets") + 1]) if "--sheets" in argv else 10
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "sheets")
    os.makedirs(out, exist_ok=True)
    # кубы — в режиме «Кубы» у одиночных, а лист разбирается свободно: берём коробки и срезы
    idx = [t for t in json.load(open(os.path.join(d, "index.json"))) if t["kind"] != "cube"]
    rng = np.random.default_rng(5)
    pick = rng.permutation(len(idx))[: 4 * n]
    jobs = [(d, [idx[i] for i in pick[4 * s : 4 * s + 4]], os.path.join(out, f"sheet_{s:02d}.png")) for s in range(n)]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        sheets = list(ex.map(one, jobs))
    single = {}
    lp = os.path.join(d, "eval_last.json")
    if os.path.exists(lp):
        single = {o["file"]: o for o in json.load(open(lp))}
    tot = ok = ok1 = n1 = split_ok = 0
    for s in sheets:
        split_ok += s["objects"] == 4
        for o in s["items"]:
            tot += 1
            ok += bool(o.get("ok"))
            if o["file"] in single:
                n1 += 1
                ok1 += bool(single[o["file"]].get("ok"))
        print(os.path.basename(s["sheet"]), "предметов", s["objects"], " ".join(f"{o['kind']}/{o['error']}:{'+' if o.get('ok') else '-'}" for o in s["items"]))
    print(f"листов поделено верно: {split_ok}/{len(sheets)}; предметов разобрано верно: {ok}/{tot}" + (f" (по одному: {ok1}/{n1})" if n1 else ""))


if __name__ == "__main__":
    main(sys.argv[1:])

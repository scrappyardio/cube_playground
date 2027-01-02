"""Листы с парами кубов (drawings/Artboard N.png: кубы на сером фоне, под каждым — зелёная ✓ или красная ✗) →
отдельные картинки кубов на белом, без отметок, и index.json с отметкой каждого (для bench/pairs_eval.py).

    python -m sketch3d.bench.cut_sheet drawings sketch3d/data/user_pairs [склейка, px; 25]
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
src, dst = sys.argv[1], sys.argv[2]
DIL = int(sys.argv[3]) if len(sys.argv) > 3 else 25  # штрихи ближе стольких px — один куб
os.makedirs(dst, exist_ok=True)
index = []
sheets = sorted(f for f in os.listdir(src) if f.lower().endswith((".png", ".jpg", ".jpeg")))
for n, fn in enumerate(sheets, 1):
    img = cv2.imread(os.path.join(src, fn))
    b, g, r = [img[:, :, i].astype(int) for i in range(3)]
    red = (r > 180) & (g < 90) & (b < 90)
    green = (g > 100) & (r < 60) & (b < 100) & (g - r > 60)
    near = cv2.dilate((green | red).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)  # края отметок
    ink = (np.maximum(np.maximum(r, g), b) < 150) & ~near
    # кубы: тушь, слитая крупным размытием
    blob = cv2.dilate(ink.astype(np.uint8), np.ones((DIL, DIL), np.uint8))
    k, lab, st, _ = cv2.connectedComponentsWithStats(blob)
    comps = [i for i in range(1, k) if st[i][4] > 20000]
    marks = []
    for m, name in ((red, "bad"), (green, "ok")):
        km, lm, sm, cm = cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)))
        marks += [(cm[i], name) for i in range(1, km) if sm[i][4] > 800]
    # отметка ↔ куб один к одному: отметка под кубом, ближе всего к его низу
    C = np.full((len(comps), len(marks)), 1e9)
    for a, i in enumerate(comps):
        x, y, w, h, _ = st[i]
        for b_, (mc, _) in enumerate(marks):
            if mc[1] > y + 0.6 * h:
                C[a, b_] = np.hypot(mc[0] - (x + w / 2), mc[1] - (y + h))
    ri, ci = linear_sum_assignment(C)
    lab_of = {comps[a]: marks[b_][1] for a, b_ in zip(ri, ci) if C[a, b_] < 1e8}
    comps.sort(key=lambda i: (int((st[i][1] + st[i][3] / 2) // 640), st[i][0]))
    for j, i in enumerate(comps):
        x, y, w, h, _ = st[i]
        pad = 30
        x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(img.shape[1], x + w + pad), min(img.shape[0], y + h + pad)
        crop = np.full((y1 - y0, x1 - x0), 255, np.uint8)
        L_ = lab[y0:y1, x0:x1]
        sub = ink[y0:y1, x0:x1] & ~np.isin(L_, [c for c in comps if c != i])  # без туши соседних кубов
        g0 = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        crop[sub] = g0[sub]
        lab_ = lab_of.get(i, "?")
        f = f"sheet{n}_{j + 1:02d}_{lab_}.png"
        cv2.imwrite(os.path.join(dst, f), crop)
        index.append({"file": f, "sheet": n, "source": fn, "pos": j + 1, "label": lab_, "bbox": [int(x), int(y), int(w), int(h)]})
json.dump(index, open(os.path.join(dst, "index.json"), "w"), ensure_ascii=False, indent=1)
for t in index: print(t["file"], t["bbox"])
print(len(index), "кубов;", sum(t["label"] == "ok" for t in index), "верных,", sum(t["label"] == "bad" for t in index), "с ошибкой")

"""Рисунки с вспомогательными построениями (тот же ответ): линия горизонта и лучи от рёбер к точкам схода, как
рисуют, когда учатся перспективе. Построения светлее и тоньше рёбер; рёбра и ошибки — как в исходных рисунках.

    python -m sketch3d.bench.guides sketch3d/data/synth_test sketch3d/data/synth_guides [--seed 11]
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2
import numpy as np


def _clip_line(p, d, W, H):
    """Отрезок прямой p + t·d внутри картинки (или None)."""
    ts = []
    for t in ((0 - p[0]) / d[0] if d[0] else None, (W - 1 - p[0]) / d[0] if d[0] else None, (0 - p[1]) / d[1] if d[1] else None, (H - 1 - p[1]) / d[1] if d[1] else None):
        if t is None:
            continue
        q = p + t * d
        if -1 <= q[0] <= W and -1 <= q[1] <= H:
            ts.append(t)
    if len(ts) < 2:
        return None
    return p + min(ts) * d, p + max(ts) * d


def guides(img, tr, rng):
    H, W = img.shape
    P = np.array(tr["P"], float)
    diag = float(np.hypot(*np.ptp(P, 0)))
    vps = [None if v is None else np.array(v, float) for v in tr["vps"]]
    tone = int(rng.uniform(120, 175))
    # горизонт: прямая через две точки схода, ближе всего к горизонтали
    pairs = [(i, j) for i in range(3) for j in range(i + 1, 3) if vps[i] is not None and vps[j] is not None]
    if pairs and rng.random() < 0.8:
        i, j = min(pairs, key=lambda q: abs(np.arctan2(*(vps[q[1]] - vps[q[0]])[::-1])) % np.pi if True else 0)
        d = vps[j] - vps[i]
        if abs(d[1]) < abs(d[0]):
            seg = _clip_line(vps[i], d / np.linalg.norm(d), W, H)
            if seg is not None:
                cv2.line(img, tuple(np.round(seg[0]).astype(int)), tuple(np.round(seg[1]).astype(int)), tone, 1, cv2.LINE_AA)
    # лучи: от конца видимого ребра дальше к его точке схода
    vis = [e for e in tr["edges"] if e["visible"]]
    for e in [vis[k] for k in rng.choice(len(vis), min(len(vis), int(rng.integers(2, 6))), replace=False)]:
        f = e.get("family")
        a, b = P[e["i"]], P[e["j"]]
        v = vps[f] if f is not None and f < 3 else None
        if v is not None:
            # от ближнего к точке схода конца — к точке схода
            s = a if np.linalg.norm(a - v) < np.linalg.norm(b - v) else b
            d = v - s
        else:
            s, d = b, b - a
        L = np.linalg.norm(d)
        if L < 1:
            continue
        ext = min(L, rng.uniform(0.3, 0.8) * diag)
        q = s + d / L * ext
        cv2.line(img, tuple(np.round(s).astype(int)), tuple(np.round(q).astype(int)), tone, 1, cv2.LINE_AA)
    return img


def main(argv):
    src, dst = argv[0], argv[1]
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 11
    os.makedirs(dst, exist_ok=True)
    idx = json.load(open(os.path.join(src, "index.json")))
    rng = np.random.default_rng(seed)
    for t in idx:
        tr = json.load(open(os.path.join(src, t["truth"])))
        img = cv2.imread(os.path.join(src, t["file"]), cv2.IMREAD_GRAYSCALE)
        cv2.imwrite(os.path.join(dst, t["file"]), guides(img, tr, rng))
        shutil.copy(os.path.join(src, t["truth"]), os.path.join(dst, t["truth"]))
    shutil.copy(os.path.join(src, "index.json"), os.path.join(dst, "index.json"))
    print(len(idx), "рисунков →", dst)


if __name__ == "__main__":
    main(sys.argv[1:])

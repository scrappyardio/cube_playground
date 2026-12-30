"""Замер распознавания линий на синтетике с известным ответом (рисунки без внесённой ошибки).

    python -m sketch3d.detect_eval sketch3d/data/synth_test        # как есть
    SK_CLEAN=1 python -m sketch3d.detect_eval sketch3d/data/synth_test   # с очисткой сетью

- найдено рёбер: нарисованное ребро (видимое; невидимое — если нарисовано) считается найденным, если найденные
  линии покрывают хотя бы 70% его длины, лежат не дальше 1,5% размера рисунка и повёрнуты не больше чем на 4°;
- лишнее: доля длины найденных линий, которая не лежит ни на одном нарисованном ребре;
- склейки: найденные линии, которые лежат на двух разных рёбрах сразу (видимое и невидимое на одной прямой и т. п.).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d.core import load, seg_dist  # noqa: E402


def one(args):
    d, t = args
    tr = json.load(open(os.path.join(d, t["truth"])))
    P = np.array(tr["P"])
    edges = [e for e in tr["edges"] if e["visible"] or tr["hidden_style"] != "omit"]
    A = np.array([P[e["i"]] for e in edges])
    B = np.array([P[e["j"]] for e in edges])
    size = float(np.hypot(*np.ptp(P, 0)))
    tol = 0.015 * size
    D = load(os.path.join(d, t["file"]))
    lines = D.lines
    found = 0
    for k in range(len(A)):
        v = B[k] - A[k]
        L = np.linalg.norm(v)
        q = A[k] + v * np.linspace(0.05, 0.95, 30)[:, None]
        cov = np.zeros(len(q), bool)
        for l in lines:
            w = l["b"] - l["a"]
            ang = np.degrees(np.arccos(min(1.0, abs(v @ w) / (L * np.linalg.norm(w) + 1e-9))))
            if ang > 4:
                continue
            dd = seg_dist(q, l["a"][None], l["b"][None])[:, 0]
            cov |= dd <= tol
        found += cov.mean() >= 0.7
    extra = tot = 0.0
    glued = 0
    for l in lines:
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 21)[:, None]
        dist = seg_dist(q, A, B)
        near = dist.min(1) <= tol
        extra += l["len"] * (1 - near.mean())
        tot += l["len"]
        own = set(dist.argmin(1)[near].tolist())
        # на двух рёбрах сразу — только если оба ребра покрыты хотя бы четвертью линии
        if len(own) >= 2 and sum((dist.argmin(1)[near] == e).mean() >= 0.25 for e in own) >= 2:
            glued += 1
    return {"file": t["file"], "edges": len(A), "found": int(found), "extra": extra / max(tot, 1), "glued": glued, "lines": len(lines)}


def main(argv):
    d = argv[0]
    idx = [t for t in json.load(open(os.path.join(d, "index.json"))) if t["file"].endswith("_none.png")]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(one, [(d, t) for t in idx]))
    E = sum(r["edges"] for r in res)
    F = sum(r["found"] for r in res)
    print(f"рисунков {len(res)}: найдено рёбер {F}/{E} ({100 * F / E:.1f}%), лишнего {100 * np.mean([r['extra'] for r in res]):.1f}% длины, склеек {sum(r['glued'] for r in res)}")
    bad = sorted(res, key=lambda r: r["found"] / r["edges"])[:5]
    print("хуже всего:", ", ".join(f"{r['file']} {r['found']}/{r['edges']}" for r in bad))


if __name__ == "__main__":
    main(sys.argv[1:])

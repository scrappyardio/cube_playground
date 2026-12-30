"""Распознавание линий на настоящих набросках дизайнеров — OpenSketch (Gryaditskaya и др., SIGGRAPH Asia 2019,
CC0; https://repo-sam.inria.fr/d3/OpenSketch/Data/sketches/sketches_svgs.zip). У каждого наброска есть векторные
штрихи пера: они рисуются в PNG (как экспорт из Photoshop), а их прямые участки — точный ответ, где на картинке
линии.

    python sketch3d/opensketch_eval.py <папка svg> <папка для png> [--kind concept|presentation] [--n 60]
    SK_CLEAN=1 SK_CLEAN_SCALE=2 python sketch3d/opensketch_eval.py ...   # с очисткой сетью

Что считается (на каждый набросок, потом в среднем):
- найдено: прямой участок штриха (от 4% рисунка) покрыт найденными линиями хотя бы на 70% длины — не дальше 1%
  рисунка и с поворотом до 4°;
- мимо штрихов: доля длины найденных линий, которая не лежит ни на одном штрихе (выдуманные линии);
- склейки: найденная линия, лежащая на прямых участках разных направлений (угол между ними больше 10°).
"""
from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d.core import load, seg_dist  # noqa: E402

SCALE = 2.0  # svg 691 px → png 1382 px
NUM = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


def strokes(svg: str):
    root = ET.parse(svg).getroot()
    vb = [float(v) for v in NUM.findall(root.get("viewBox", "0,0,691,691"))]
    out = []
    for el in root.iter():
        if not el.tag.endswith("path"):
            continue
        d = el.get("d", "")
        v = [float(x) for x in NUM.findall(d)]
        if len(v) < 4:
            continue
        p = np.array(v[: len(v) // 2 * 2], float).reshape(-1, 2)
        keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]
        p = p[keep]
        if len(p) >= 2:
            out.append(p)
    return (vb[2], vb[3]), out


def rdp(p, eps):
    if len(p) < 3:
        return [0, len(p) - 1]
    a, b = p[0], p[-1]
    ab = b - a
    L = np.linalg.norm(ab)
    if L < 1e-9:
        d = np.linalg.norm(p - a, axis=1)
    else:
        d = np.abs(ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / L
    i = int(np.argmax(d))
    if d[i] <= eps:
        return [0, len(p) - 1]
    left = rdp(p[: i + 1], eps)
    right = rdp(p[i:], eps)
    return left[:-1] + [i + k for k in right]


def straight_parts(st, size):
    """Прямые участки штрихов: упрощение ломаной (допуск 0,5% рисунка), участки от 4% рисунка, почти без прогиба."""
    out = []
    for p in st:
        idx = rdp(p, 0.005 * size)
        for i, j in zip(idx[:-1], idx[1:]):
            a, b = p[i], p[j]
            L = float(np.linalg.norm(b - a))
            if L < 0.04 * size:
                continue
            # и правда прямой: прогиб не больше 0,9% длины (дуга до ~4°), иначе это кусок кривой
            seg = p[i : j + 1]
            dev = np.abs((b - a)[0] * (seg[:, 1] - a[1]) - (b - a)[1] * (seg[:, 0] - a[0])) / L
            if dev.max() <= 0.009 * L:
                out.append((a, b))
    return out


def render(wh, st, path):
    W, H = int(wh[0] * SCALE), int(wh[1] * SCALE)
    img = np.full((H, W), 255, np.uint8)
    for p in st:
        q = np.round(p * SCALE * 4).astype(np.int32)
        cv2.polylines(img, [q], False, 40, 2, cv2.LINE_AA, shift=2)
    cv2.imwrite(path, img)


def one(args):
    svg, png = args
    wh, st = strokes(svg)
    if not st:
        return None
    if not os.path.exists(png):
        render(wh, st, png)
    allp = np.vstack(st) * SCALE
    size = float(np.hypot(*np.ptp(allp, 0)))
    parts = [(a * SCALE, b * SCALE) for a, b in straight_parts(st, size / SCALE)]
    if not parts:
        return None
    D = load(png)
    lines = D.lines
    tol = 0.01 * size
    PA = np.array([a for a, b in parts])
    PB = np.array([b for a, b in parts])
    found = 0
    for a, b in parts:
        v = b - a
        L = np.linalg.norm(v)
        q = a + v * np.linspace(0.05, 0.95, 20)[:, None]
        cov = np.zeros(len(q), bool)
        for l in lines:
            w = l["b"] - l["a"]
            if np.degrees(np.arccos(min(1.0, abs(v @ w) / (L * np.linalg.norm(w) + 1e-9)))) > 4:
                continue
            cov |= seg_dist(q, l["a"][None], l["b"][None])[:, 0] <= tol
        found += cov.mean() >= 0.7
    # все штрихи как отрезки ломаных — «лежит ли найденная линия хоть на каком-то штрихе»
    SA = np.vstack([p[:-1] for p in st]) * SCALE
    SB = np.vstack([p[1:] for p in st]) * SCALE
    off = tot = 0.0
    glued = 0
    for l in lines:
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 21)[:, None]
        d = seg_dist(q, SA, SB).min(1)
        off += l["len"] * float((d > tol).mean())
        tot += l["len"]
        dp = seg_dist(q, PA, PB)
        near = dp.min(1) <= tol
        if near.sum() >= 4:
            ids = dp.argmin(1)[near]
            dirs = [(PB[k] - PA[k]) / np.linalg.norm(PB[k] - PA[k]) for k in set(ids.tolist()) if (ids == k).mean() >= 0.25]
            if any(abs(x @ y) < np.cos(np.radians(10)) for i, x in enumerate(dirs) for y in dirs[i + 1 :]):
                glued += 1
    return {"file": os.path.basename(svg), "parts": len(parts), "found": int(found), "off": off / max(tot, 1), "glued": glued, "lines": len(lines)}


def main(argv):
    src, dst = argv[0], argv[1]
    kind = argv[argv.index("--kind") + 1] if "--kind" in argv else "concept"
    n = int(argv[argv.index("--n") + 1]) if "--n" in argv else 10**9
    os.makedirs(dst, exist_ok=True)
    files = sorted(f for f in os.listdir(src) if f.endswith(f"_{kind}.svg"))[:n]
    jobs = [(os.path.join(src, f), os.path.join(dst, f[:-4] + ".png")) for f in files]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = [r for r in ex.map(one, jobs) if r]
    P = sum(r["parts"] for r in res)
    F = sum(r["found"] for r in res)
    print(
        f"{kind}: набросков {len(res)}; прямых участков найдено {F}/{P} ({100 * F / P:.1f}%), "
        f"мимо штрихов {100 * np.mean([r['off'] for r in res]):.1f}% длины, склеек {sum(r['glued'] for r in res)} "
        f"на {sum(r['lines'] for r in res)} линий"
    )


if __name__ == "__main__":
    main(sys.argv[1:])

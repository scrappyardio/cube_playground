"""Грубая версия синтетических рисунков (тот же ответ, другая рука): каждое ребро — 1–3 наложенных штриха со
сдвигом и поворотом, вынос за угол или недотяг, разрывы, нажим (толщина и тон вдоль штриха), бледные невидимые
рёбра, неровная бумага. Для замера распознавания на набросках, похожих на настоящие.

    python -m sketch3d.bench.rough sketch3d/data/synth_test sketch3d/data/synth_rough [--seed 7]
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2
import numpy as np


def stroke(img, a, b, rng, width, tone):
    """Один штрих от a к b: изгиб, нажим (тоньше и светлее на концах), иногда разрыв."""
    L = float(np.linalg.norm(b - a))
    if L < 2:
        return
    n = max(8, int(L / 4))
    t = np.linspace(0, 1, n)
    u = (b - a) / L
    nrm = np.array([-u[1], u[0]])
    bend = rng.normal(0, 0.006) * L * np.sin(np.pi * t) + rng.normal(0, 0.4, n).cumsum() * 0.15
    pts = a + np.outer(t, b - a) + np.outer(bend, nrm)
    press = np.clip(np.sin(np.pi * np.clip(t * rng.uniform(1.0, 1.4), 0, 1)) ** 0.5, 0.25, 1.0)
    gap = None
    if rng.random() < 0.25:
        g0 = rng.uniform(0.2, 0.75)
        gap = (g0, g0 + rng.uniform(0.02, 0.07))
    for k in range(n - 1):
        if gap and gap[0] <= t[k] <= gap[1]:
            continue
        w = max(1, int(round(width * (0.5 + 0.5 * press[k]))))
        c = int(255 - (255 - tone) * (0.55 + 0.45 * press[k]))
        cv2.line(img, tuple(np.round(pts[k] * 4).astype(int)), tuple(np.round(pts[k + 1] * 4).astype(int)), c, w, cv2.LINE_AA, shift=2)


def rough(tr, size, rng):
    H, W = size
    img = np.full((H, W), 255, np.uint8)
    P = np.array(tr["P"], float)
    diag = float(np.hypot(*np.ptp(P, 0)))
    hidden = tr["hidden_style"]
    width = rng.uniform(1.0, 2.5)
    err = tr.get("error", {})
    for n, e in enumerate(tr["edges"]):
        vis = e["visible"]
        if not vis and hidden == "omit":
            continue
        a, b = P[e["i"]], P[e["j"]]
        if err.get("type") == "edge" and err.get("edge") == n:
            # ошибка «ребро мимо»: в P её нет (там верные вершины) — ребро от опорного конца к повёрнутой точке,
            # как в synth.py
            piv = err["pivot"]
            oth = e["j"] if piv == e["i"] else e["i"]
            ang = np.radians(err["angle"])
            d = P[oth] - P[piv]
            bent = P[piv] + np.array([np.cos(ang) * d[0] - np.sin(ang) * d[1], np.sin(ang) * d[0] + np.cos(ang) * d[1]])
            a, b = (P[piv], bent) if piv == e["i"] else (bent, P[piv])
        u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        nrm = np.array([-u[1], u[0]])
        tone = 30 if vis else (120 if hidden == "solid" else 60)
        for s in range(rng.integers(1, 4) if vis else 1):
            # вынос за угол / недотяг, сдвиг и лёгкий поворот каждого штриха
            ea, eb = rng.normal(0.02, 0.02, 2) * diag
            off = rng.normal(0, 0.007) * diag
            rot = rng.normal(0, 0.005) * diag
            a2 = a - u * ea + nrm * (off - rot)
            b2 = b + u * eb + nrm * (off + rot)
            if not vis and hidden == "dashed":
                seg = 0.03 * diag
                Lh = np.linalg.norm(b2 - a2)
                t0 = 0.0
                while t0 < Lh:
                    stroke(img, a2 + u * t0, a2 + u * min(Lh, t0 + seg), rng, width * 0.8, tone)
                    t0 += 2 * seg
            else:
                stroke(img, a2, b2, rng, width if vis else width * 0.7, tone)
    # бумага: лёгкая неровность и шум
    paper = cv2.GaussianBlur(rng.normal(0, 6, (H, W)).astype(np.float32), (0, 0), 25) + rng.normal(0, 2.5, (H, W))
    return np.clip(img.astype(np.float32) - np.abs(paper), 0, 255).astype(np.uint8)


def main(argv):
    src, dst = argv[0], argv[1]
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
    os.makedirs(dst, exist_ok=True)
    idx = json.load(open(os.path.join(src, "index.json")))
    rng = np.random.default_rng(seed)
    for t in idx:
        tr = json.load(open(os.path.join(src, t["truth"])))
        h, w = cv2.imread(os.path.join(src, t["file"]), cv2.IMREAD_GRAYSCALE).shape
        cv2.imwrite(os.path.join(dst, t["file"]), rough(tr, (h, w), rng))
        shutil.copy(os.path.join(src, t["truth"]), os.path.join(dst, t["truth"]))
    shutil.copy(os.path.join(src, "index.json"), os.path.join(dst, "index.json"))
    print(len(idx), "рисунков →", dst)


if __name__ == "__main__":
    main(sys.argv[1:])

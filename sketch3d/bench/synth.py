"""Рисунки многогранников «от руки» с известными ошибками и полной разметкой.

    python -m sketch3d.bench.synth <папка> [n] [--seed S] [--kinds cube,box] [--frontal]

Для каждого рисунка — PNG и JSON: форма (вершины, грани, рёбра, срезы), камера, где на картинке
нарисованы вершины, какие рёбра видны и какие ошибки внесены (вершины, рёбра, величина).

Ошибки вносятся в картинку, как их делает рука, а не в предмет:
- corner — угол не на месте: вершина сдвинута, все её рёбра идут к сдвинутой точке;
- edge — одно ребро мимо точки схода: повёрнуто вокруг одного конца, второй конец уходит от угла;
- cut — срез неплоский: одна вершина среза сдвинута (только у форм со срезом);
- proportion — «куб» на самом деле брусок: одно измерение длиннее в 1,35–1,6 раза (только у кубов).
Без ошибки — около трети рисунков.
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

from sketch3d.camera import Camera, face_visible, look_at, random_rotation, yaw
from sketch3d.geometry import Poly, build, random_shape

W, H = 1000, 760
KINDS = ["cube", "box", "cut_corner", "cut_edge", "wedge", "cut_two"]
ERRORS = ["none", "corner", "edge", "cut", "proportion"]


def place(rng: np.random.Generator, poly: Poly, standing: bool, frontal: bool = False):
    """Поворот предмета, камера и проверка, что предмет целиком в кадре и не слишком мал.
    frontal — грань к зрителю (одноточечная перспектива, как в учебных упражнениях): камера смотрит почти вдоль
    ребра предмета, предмет сбоку от направления взгляда; боковые грани могут быть видны почти ребром."""
    for _ in range(400):
        if frontal:
            Rw = yaw(rng.integers(4) * np.pi / 2 + np.radians(rng.normal(0, 4)))
            X = poly.V @ Rw.T
            size = np.linalg.norm(np.ptp(X, 0))
            fov = np.radians(rng.uniform(30, 65))
            f = (W / 2) / np.tan(fov / 2)
            dist = rng.uniform(0.9, 1.8) * size  # ближе: дальняя грань заметно меньше ближней, как в упражнениях
            # взгляд почти вдоль оси z предмета, сам предмет — в стороне от него (точка схода не в центре предмета)
            tgt = np.r_[rng.uniform(-0.8, 0.8, 2) * size, 0.0]
            d = np.array([np.radians(rng.normal(0, 3)), np.radians(rng.normal(0, 3)), 1.0])
            eye = tgt + dist * d / np.linalg.norm(d)
            R = look_at(eye, tgt, roll=np.radians(rng.normal(0, 1.5)))
        else:
            Rw = yaw(rng.uniform(0, 2 * np.pi)) if standing else random_rotation(rng)
            X = poly.V @ Rw.T
            size = np.linalg.norm(np.ptp(X, 0))
            fov = np.radians(rng.uniform(30, 65))
            f = (W / 2) / np.tan(fov / 2)
            dist = rng.uniform(2.2, 4.5) * size
            el = np.radians(rng.uniform(-50, 55))
            az = rng.uniform(0, 2 * np.pi)
            eye = dist * np.array([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)])
            # предмет не обязательно в центре кадра
            tgt = rng.normal(0, 0.15 * size, 3)
            R = look_at(eye, tgt, roll=np.radians(rng.normal(0, 3)))
        cam = Camera(R, eye, f, np.array([W / 2, H / 2]), (W, H))
        if (cam.to_cam(X)[:, 2] <= 0.2 * size).any():
            continue
        p = cam.project(X)
        span = np.ptp(p, 0)
        if not (p.min() > 60 and p[:, 0].max() < W - 60 and p[:, 1].max() < H - 60 and span.min() > 220 and span.max() < 0.8 * H):
            continue
        # без вырожденных ракурсов: грань почти ребром (тонкая полоска) или ребро короче 25 px
        centers = np.array([X[f].mean(0) for f in poly.faces])
        to_eye = cam.t - centers
        cosv = ((poly.normals @ Rw.T) * to_eye).sum(1) / np.linalg.norm(to_eye, axis=1)
        if not frontal and (np.abs(cosv) < 0.12).any():
            continue
        if min(np.linalg.norm(p[i] - p[j]) for i, j, *_ in poly.edges) < (15 if frontal else 25):
            continue
        return Rw, cam
    return None


def visibility(poly: Poly, Rw: np.ndarray, cam: Camera):
    X = poly.V @ Rw.T
    centers = np.array([X[f].mean(0) for f in poly.faces])
    vis = face_visible(cam, centers, poly.normals @ Rw.T)
    ev = [bool(vis[a] or vis[b]) for (_, _, a, b) in poly.edges]
    return vis, ev


def draw(img, P, edges, ev, rng, hidden="dashed", style=None, bend=None):
    """Рёбра «от руки»: дрожание, вынос за угол, лёгкий изгиб; невидимые — пунктиром, тонко или не рисуются.
    bend — {(i, j): точка}: ребро (i, j) идёт не к P[j], а к этой точке (ошибка «ребро мимо»)."""
    st = {"jitter": 1.0, "over": (-2.0, 7.0), "bow": 1.0, "w": 2, **(style or {})}
    for k, (i, j, *_r) in enumerate(edges):
        vis = ev[k]
        if not vis and hidden == "omit":
            continue
        a, b = P[i].copy(), P[j].copy()
        if bend and (i, j) in bend:
            b = bend[(i, j)]
        d = b - a
        L = np.linalg.norm(d)
        if L < 3:
            continue
        u, n = d / L, np.array([-d[1], d[0]]) / L
        a2 = a - u * rng.uniform(*st["over"]) + n * rng.normal(0, st["jitter"])
        b2 = b + u * rng.uniform(*st["over"]) + n * rng.normal(0, st["jitter"])
        bow = rng.normal(0, st["bow"])
        pts = np.array([a2 + (b2 - a2) * t + n * bow * np.sin(np.pi * t) for t in np.linspace(0, 1, 16)])
        col, w = (25, st["w"]) if vis else ((70, 1) if hidden != "dashed" else (40, st["w"]))
        if not vis and hidden == "dashed":
            # пунктир: штрихи около 12 px через 8 px
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            tot, s0 = seg[-1], 0.0
            while s0 < tot:
                s1 = min(tot, s0 + 12)
                q = np.array([np.interp(t, seg, pts[:, 0]) for t in (s0, s1)]), np.array([np.interp(t, seg, pts[:, 1]) for t in (s0, s1)])
                cv2.line(img, (int(q[0][0]), int(q[1][0])), (int(q[0][1]), int(q[1][1])), col, w, cv2.LINE_AA)
                s0 = s1 + 8
        else:
            cv2.polylines(img, [np.round(pts).astype(np.int32)], False, col, w, cv2.LINE_AA)


def make(rng: np.random.Generator, kind: str | None = None, error: str | None = None, frontal: bool = False) -> dict | None:
    poly = random_shape(rng, kind)
    error = error or rng.choice(ERRORS, p=[0.34, 0.2, 0.2, 0.13, 0.13])
    if error == "cut" and not poly.cuts:
        error = "corner"
    if error == "proportion" and not getattr(poly, "cube", False):
        error = "corner"
    truth_poly = poly
    if error == "proportion":
        # рисуется брусок, хотя задуман куб: одно измерение длиннее
        ax = int(rng.integers(3))
        s = np.ones(3)
        s[ax] = rng.uniform(1.35, 1.6)
        planes = poly.planes.copy()
        planes[:, :3] = planes[:, :3] / s  # плоскости растянутого предмета: A·(x/s) + b ≤ 0
        drawn = build(planes, kind=poly.kind, dims=tuple(np.array(poly.dims) * s), cuts=poly.cuts)
    else:
        drawn = poly
    placed = place(rng, drawn, standing=rng.random() < 0.5, frontal=frontal)
    if placed is None:
        return None
    Rw, cam = placed
    X = drawn.V @ Rw.T
    P = cam.project(X)
    vis, ev = visibility(drawn, Rw, cam)
    span = float(np.linalg.norm(np.ptp(P, 0)))
    err = {"type": str(error)}
    bend = None
    nb = {i: [e for e in drawn.edges if i in e[:2]] for i in range(len(P))}
    if error == "corner":
        v = int(rng.integers(len(P)))
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.06, 0.12) * span
        P = P.copy()
        P[v] = P[v] + r * np.array([np.cos(ang), np.sin(ang)])
        err.update(vertex=v, shift=float(r), rel=float(r / span), edges=[k for k, e in enumerate(drawn.edges) if v in e[:2]])
    elif error == "edge":
        k = int(rng.choice([k for k in range(len(drawn.edges)) if ev[k]]))
        i, j = drawn.edges[k][:2]
        piv, oth = (i, j) if rng.random() < 0.5 else (j, i)
        ang = np.radians(rng.uniform(4, 9)) * rng.choice([-1, 1])
        d = P[oth] - P[piv]
        c, s_ = np.cos(ang), np.sin(ang)
        bend = (k, piv, oth, P[piv] + np.array([c * d[0] - s_ * d[1], s_ * d[0] + c * d[1]]))
        err.update(edge=k, pivot=int(piv), angle=float(np.degrees(ang)))
    elif error == "cut":
        cutv = sorted({v for f, n in zip(drawn.faces, drawn.normals) if not np.isclose(np.abs(n).max(), 1) for v in f})
        v = int(rng.choice(cutv))
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.05, 0.1) * span
        P = P.copy()
        P[v] = P[v] + r * np.array([np.cos(ang), np.sin(ang)])
        err.update(vertex=v, shift=float(r), rel=float(r / span), edges=[k for k, e in enumerate(drawn.edges) if v in e[:2]])
    elif error == "proportion":
        err.update(axis=int(np.argmax(np.array(drawn.dims) / np.array(poly.dims))), ratio=float(max(np.array(drawn.dims) / np.array(poly.dims))))
    # рисунок
    img = np.full((H, W), 236, np.uint8)
    # фронтальный куб обычно рисуют «прозрачным»: дальняя грань видна целиком
    hidden = rng.choice(["dashed", "solid", "omit"], p=[0.5, 0.5, 0.0] if frontal else [0.4, 0.35, 0.25])
    edges = list(drawn.edges)
    if bend:
        # ребро мимо: все остальные рёбра как есть, это — от опорного конца к повёрнутой точке
        k, piv, oth, b2 = bend
        draw(img, P, [e for n, e in enumerate(edges) if n != k], [x for n, x in enumerate(ev) if n != k], rng, hidden)
        draw(img, P, [(piv, oth)], [ev[k]], rng, hidden, bend={(piv, oth): b2})
    else:
        draw(img, P, edges, ev, rng, hidden)
    fam = [drawn.family(k) for k in range(len(drawn.edges))]
    vps = []
    for a in range(3):
        v = cam.vp(Rw[:, a])
        vps.append(None if v is None else [float(v[0]), float(v[1])])
    return {
        "img": img,
        "truth": {
            "kind": drawn.kind,
            "cube": bool(getattr(poly, "cube", False)),
            "dims": [float(x) for x in poly.dims],
            "cuts": poly.cuts,
            "camera": cam.to_json(),
            "R_object": Rw.tolist(),
            "V3": X.tolist(),
            "P": P.tolist(),
            "faces": drawn.faces,
            "face_visible": [bool(x) for x in vis],
            "edges": [{"i": int(e[0]), "j": int(e[1]), "faces": [int(e[2]), int(e[3])], "visible": ev[k], "family": fam[k]} for k, e in enumerate(drawn.edges)],
            "vps": vps,
            "hidden_style": str(hidden),
            "error": err,
        },
    }


def main(argv):
    out = argv[0]
    n = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 60
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(seed)
    frontal = "--frontal" in argv
    kinds = argv[argv.index("--kinds") + 1].split(",") if "--kinds" in argv else KINDS
    idx = []
    k = 0
    while len(idx) < n:
        r = make(rng, kind=kinds[k % len(kinds)], frontal=frontal)
        k += 1
        if r is None:
            continue
        name = f"{len(idx):04d}_{r['truth']['kind']}_{r['truth']['error']['type']}"
        cv2.imwrite(os.path.join(out, name + ".png"), r["img"])
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump(r["truth"], f)
        idx.append({"file": name + ".png", "truth": name + ".json", "kind": r["truth"]["kind"], "error": r["truth"]["error"]["type"]})
    with open(os.path.join(out, "index.json"), "w") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    print(f"{len(idx)} рисунков → {out}")


if __name__ == "__main__":
    main(sys.argv[1:])

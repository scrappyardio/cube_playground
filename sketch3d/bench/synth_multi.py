"""Рисунки из двух коробок с одной камерой (длинная коробка и куб перед ней, коробка на коробке, рядом) — с
известными ошибками. Для проверки разбора нескольких коробок (multi.py).

    python -m sketch3d.bench.synth_multi <папка> [n] [--seed S]
    python -m sketch3d.bench.synth_multi --eval <папка> [--n N]     # разбор и оценка

Ошибки (как у одиночных фигур, но в одной из коробок):
- corner — угол коробки не на месте; edge — ребро мимо точки схода;
- camera — вторая коробка нарисована со своими точками схода: повёрнута на 6–12° вокруг вертикали
  относительно первой, хотя должна стоять ровно (как куб, у которого рёбра вглубь идут не туда, куда у соседа).
Без ошибки — около 40%. Перекрытие одной коробки другой не учитывается (рисунок «насквозь»).
"""
from __future__ import annotations

import json
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d.camera import Camera, look_at, random_rotation, yaw  # noqa: E402
from sketch3d.geometry import box_planes, build  # noqa: E402
from sketch3d.bench.synth import H, W, draw, visibility  # noqa: E402

ERRORS = ["none", "corner", "edge", "camera"]
OCCLUDE = os.environ.get("SK_SYNTH_OCC", "1") == "1"  # рёбра, закрытые другой коробкой, — как невидимые


def box_at(d, c, Ry=None):
    p = build(box_planes(d), kind="box", dims=tuple(float(x) for x in d))
    if Ry is not None:
        p.V = p.V @ Ry.T
        p.normals = p.normals @ Ry.T
    p.V = p.V + c
    return p


def scene(rng):
    """Две коробки, оси общие: где вторая относительно первой."""
    dA = np.array([rng.uniform(2.0, 3.5), rng.uniform(0.6, 1.2), rng.uniform(0.4, 0.9)])
    dA = dA[rng.permutation(3)] if rng.random() < 0.3 else dA
    s = rng.uniform(0.7, 1.2)
    dB = np.array([s, s, s]) * (rng.uniform(0.85, 1.15, 3) if rng.random() < 0.5 else 1.0)
    kind = rng.choice(["front", "side", "top"])
    if kind == "front":  # куб перед длинной коробкой у одного её конца, низ вровень
        c = np.array([dA[0] / 2 - dB[0] / 2 - rng.uniform(0, 0.3), (dB[1] - dA[1]) / 2, dA[2] / 2 + dB[2] / 2])
    elif kind == "side":
        c = np.array([dA[0] / 2 + dB[0] / 2, (dB[1] - dA[1]) / 2, rng.uniform(-0.3, 0.3) * dA[2]])
    else:
        c = np.array([rng.uniform(-0.3, 0.3) * dA[0], dA[1] / 2 + dB[1] / 2, 0.0])
    return dA, dB, c, kind


def place(rng, Vall, polys):
    for _ in range(400):
        Rw = yaw(rng.uniform(0, 2 * np.pi)) if rng.random() < 0.7 else random_rotation(rng)
        X = Vall @ Rw.T
        size = np.linalg.norm(np.ptp(X, 0))
        fov = np.radians(rng.uniform(30, 60))
        f = (W / 2) / np.tan(fov / 2)
        dist = rng.uniform(2.0, 3.8) * size
        el = np.radians(rng.uniform(-40, 50))
        az = rng.uniform(0, 2 * np.pi)
        eye = dist * np.array([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)])
        R = look_at(eye, rng.normal(0, 0.1 * size, 3), roll=np.radians(rng.normal(0, 3)))
        cam = Camera(R, eye, f, np.array([W / 2, H / 2]), (W, H))
        if (cam.to_cam(X)[:, 2] <= 0.2 * size).any():
            continue
        p = cam.project(X)
        span = np.ptp(p, 0)
        if not (p.min() > 50 and p[:, 0].max() < W - 50 and p[:, 1].max() < H - 50 and span.min() > 260 and span.max() < 0.92 * W):
            continue
        ok = True
        for poly in polys:
            Xp = poly.V @ Rw.T
            P = cam.project(Xp)
            if min(np.linalg.norm(P[i] - P[j]) for i, j, *_ in poly.edges) < 25:
                ok = False
                break
            centers = np.array([Xp[fc].mean(0) for fc in poly.faces])
            to_eye = cam.t - centers
            cosv = ((poly.normals @ Rw.T) * to_eye).sum(1) / np.linalg.norm(to_eye, axis=1)
            if (np.abs(cosv) < 0.12).any():
                ok = False
                break
        if ok:
            return Rw, cam
    return None


def make(rng, error=None):
    dA, dB, c, kind = scene(rng)
    error = error or rng.choice(ERRORS, p=[0.4, 0.2, 0.2, 0.2])
    A = box_at(dA, np.zeros(3))
    B0 = box_at(dB, c)
    Ry = yaw(np.radians(rng.uniform(6, 12) * rng.choice([-1, 1]))) if error == "camera" else None
    # нарисованная вторая коробка: при ошибке «камера» — повёрнута вокруг своей вертикали
    Bd = box_at(dB, c, Ry) if Ry is not None else B0
    if Ry is not None:
        Bd.V = (B0.V - c) @ Ry.T + c
    Vall = np.vstack([A.V, B0.V])
    pl = place(rng, Vall, [A, B0])
    if pl is None:
        return None
    Rw, cam = pl
    boxes = []
    for poly in (A, Bd):
        X = poly.V @ Rw.T
        P = cam.project(X)
        _, ev = visibility(poly, Rw, cam)
        boxes.append({"poly": poly, "P": P, "ev": ev})
    if OCCLUDE:
        # ребро, больше чем наполовину закрытое другой коробкой, рисуется как невидимое (пунктиром, тонко или никак)
        from sketch3d.multi import occluded

        rot = [Rw, Rw @ (Ry if Ry is not None else np.eye(3))]
        geo = [
            {"R": cam.R @ rot[0], "t": cam.to_cam((np.zeros(3) @ Rw.T)[None])[0], "d": np.asarray(dA, float)},
            {"R": cam.R @ rot[1], "t": cam.to_cam((c @ Rw.T)[None])[0], "d": np.asarray(dB, float)},
        ]
        for n, bx in enumerate(boxes):
            Xc = cam.to_cam(bx["poly"].V @ Rw.T)
            for m, (i, j, *_r) in enumerate(bx["poly"].edges):
                if not bx["ev"][m]:
                    continue
                Q = Xc[i] + (Xc[j] - Xc[i]) * np.linspace(0.1, 0.9, 9)[:, None]
                if occluded(Q, geo, n).mean() >= 0.5:
                    bx["ev"][m] = False
    span = float(np.linalg.norm(np.ptp(np.vstack([b["P"] for b in boxes]), 0)))
    err = {"type": str(error)}
    bend = None
    k = int(rng.integers(2))
    if error == "camera":
        err.update(box=1, yaw=float(np.degrees(np.arccos(np.clip((np.trace(Ry) - 1) / 2, -1, 1)))))
    elif error == "corner":
        bx = boxes[k]
        v = int(rng.integers(len(bx["P"])))
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.05, 0.1) * span
        bx["P"] = bx["P"].copy()
        bx["P"][v] = bx["P"][v] + r * np.array([np.cos(ang), np.sin(ang)])
        err.update(box=k, vertex=v, shift=float(r), rel=float(r / span))
    elif error == "edge":
        bx = boxes[k]
        e = int(rng.choice([n for n in range(len(bx["poly"].edges)) if bx["ev"][n]]))
        i, j = bx["poly"].edges[e][:2]
        piv, oth = (i, j) if rng.random() < 0.5 else (j, i)
        ang = np.radians(rng.uniform(4, 9)) * rng.choice([-1, 1])
        d = bx["P"][oth] - bx["P"][piv]
        cs, sn = np.cos(ang), np.sin(ang)
        bend = (k, e, piv, oth, bx["P"][piv] + np.array([cs * d[0] - sn * d[1], sn * d[0] + cs * d[1]]))
        err.update(box=k, edge=e, pivot=int(piv), angle=float(np.degrees(ang)))
    img = np.full((H, W), 236, np.uint8)
    hidden = rng.choice(["dashed", "solid", "omit"], p=[0.4, 0.35, 0.25])
    for n, bx in enumerate(boxes):
        edges = list(bx["poly"].edges)
        if bend and bend[0] == n:
            _, e, piv, oth, b2 = bend
            draw(img, bx["P"], [x for m, x in enumerate(edges) if m != e], [x for m, x in enumerate(bx["ev"]) if m != e], rng, hidden)
            draw(img, bx["P"], [(piv, oth)], [bx["ev"][e]], rng, hidden, bend={(piv, oth): b2})
        else:
            draw(img, bx["P"], edges, bx["ev"], rng, hidden)
    truth = {
        "scene": str(kind),
        "camera": cam.to_json(),
        "R_object": Rw.tolist(),
        "boxes": [
            {"dims": [float(x) for x in bx["poly"].dims], "P": bx["P"].tolist(), "edges": [{"i": int(e[0]), "j": int(e[1]), "visible": bx["ev"][m]} for m, e in enumerate(bx["poly"].edges)]}
            for bx in boxes
        ],
        "hidden_style": str(hidden),
        "error": err,
    }
    return {"img": img, "truth": truth}


def generate(out, n, seed):
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(seed)
    idx = []
    while len(idx) < n:
        r = make(rng)
        if r is None:
            continue
        name = f"{len(idx):04d}_{r['truth']['scene']}_{r['truth']['error']['type']}"
        cv2.imwrite(os.path.join(out, name + ".png"), r["img"])
        json.dump(r["truth"], open(os.path.join(out, name + ".json"), "w"))
        idx.append({"file": name + ".png", "truth": name + ".json", "error": r["truth"]["error"]["type"]})
    json.dump(idx, open(os.path.join(out, "index.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(idx)} рисунков → {out}")


def judge(tr, r):
    err = tr["error"]
    allP = np.vstack([np.array(b["P"]) for b in tr["boxes"]])
    size = float(np.hypot(*np.ptp(allP, 0)))
    bad = r.get("bad", [])
    o = {"error": err["type"], "boxes_found": r.get("n_boxes", 0), "bad": len(bad)}
    if err["type"] == "none":
        o["ok"] = not bad and not any(x.get("flag") for x in r.get("own_camera", []))
    elif err["type"] == "corner":
        v = np.array(tr["boxes"][err["box"]]["P"][err["vertex"]])
        o["ok"] = any(min(np.hypot(*(np.array(b["a"]) - v)), np.hypot(*(np.array(b["b"]) - v))) < 0.08 * size for b in bad)
    elif err["type"] == "edge":
        bx = tr["boxes"][err["box"]]
        e = bx["edges"][err["edge"]]
        mid = (np.array(bx["P"][e["i"]]) + np.array(bx["P"][e["j"]])) / 2
        o["ok"] = any(np.hypot(*((np.array(x["a"]) + np.array(x["b"])) / 2 - mid)) < 0.25 * size for x in bad)
    elif any(o.get("flag") for o in r.get("own_camera", [])):  # camera: найдена «своя камера»
        o["ok"] = True
    else:  # camera: отмечены рёбра второй коробки (хотя бы два)
        bx = tr["boxes"][1]
        PA = np.array([bx["P"][e["i"]] for e in bx["edges"]])
        PB = np.array([bx["P"][e["j"]] for e in bx["edges"]])
        from sketch3d.core import seg_dist

        hits = sum(seg_dist(((np.array(x["a"]) + np.array(x["b"])) / 2)[None], PA, PB).min() < 0.03 * size for x in bad)
        o["ok"] = hits >= 2
    return o


def _one(args):
    d, t, mode = args
    tr = json.load(open(os.path.join(d, t["truth"])))
    t0 = time.time()
    try:
        if mode in ("multi", "auto"):
            from sketch3d.core import analyze

            r = analyze(os.path.join(d, t["file"]), intent="boxes" if mode == "multi" else "auto")
            r["n_boxes"] = len(r.get("boxes", [])) or (1 if "A" in r else 0)
        else:
            from sketch3d.core import analyze

            r = analyze(os.path.join(d, t["file"]), intent="box")
    except Exception as e:  # noqa: BLE001
        r = {"error": str(e)}
    o = judge(tr, r)
    o["ok"] = bool(o.get("ok"))
    o.update(file=t["file"], sec=time.time() - t0)
    # разбор — на диск: оценку можно пересчитать без новой подгонки
    sv = os.path.join(d, f"models_{mode}")
    os.makedirs(sv, exist_ok=True)
    json.dump(r, open(os.path.join(sv, t["file"] + ".json"), "w"), default=lambda v: v.item() if hasattr(v, "item") else str(v))
    return o


def evaluate(d, n, mode):
    from concurrent.futures import ProcessPoolExecutor

    idx = json.load(open(os.path.join(d, "index.json")))[:n]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(_one, [(d, t, mode) for t in idx]))
    json.dump(res, open(os.path.join(d, f"eval_{mode}.json"), "w"), ensure_ascii=False, indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))
    for e in ERRORS:
        g = [o for o in res if o["error"] == e]
        if g:
            print(f"{e:8s} {len(g):3d}  верно {sum(o['ok'] for o in g)}")
    nn = [o for o in res if o["error"] == "none"]
    er = [o for o in res if o["error"] != "none"]
    print(
        f"{mode}: ложные тревоги {sum(not o['ok'] for o in nn)}/{len(nn)}, найдено ошибок {sum(o['ok'] for o in er)}/{len(er)}, "
        f"найдено две коробки {sum(o['boxes_found'] == 2 for o in res)}/{len(res)}, {np.mean([o['sec'] for o in res]):.0f} с на рисунок"
    )


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--eval":
        evaluate(a[1], int(a[a.index("--n") + 1]) if "--n" in a else 10**9, a[a.index("--mode") + 1] if "--mode" in a else "multi")
    else:
        generate(a[0], int(a[1]) if len(a) > 1 and a[1].isdigit() else 40, int(a[a.index("--seed") + 1]) if "--seed" in a else 1)

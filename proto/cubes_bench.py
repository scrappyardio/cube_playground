"""Точность мерки «куб или нет»: настоящие кубы и бруски в случайных поворотах, нарисованные «от руки».

    python proto/cubes_bench.py [n]                  # n кубов и n брусков 1:1:1,5 → итог по отношению рёбер
    python proto/cubes_bench.py [n] --export <папка>  # те же картинки и index.json (для bench/cubes_js.mjs)

Рисуются все 12 рёбер (как в построении с невидимыми линиями), линия слегка дрожит и выходит за угол.
"""
import os
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from sketchcheck.analyze import analyze  # noqa: E402


def rot(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    a, b, c, d = q
    return np.array([[a * a + b * b - c * c - d * d, 2 * (b * c - a * d), 2 * (b * d + a * c)], [2 * (b * c + a * d), a * a - b * b + c * c - d * d, 2 * (c * d - a * b)], [2 * (b * d - a * c), 2 * (c * d + a * b), a * a - b * b - c * c + d * d]])


def scene(rng, dims, W=700, H=560):
    """Коробка dims в случайном повороте; камера смотрит на неё, угол обзора 35–70°."""
    while True:
        R = rot(rng)
        fov = np.radians(rng.uniform(35, 70))
        f = W / 2 / np.tan(fov / 2)
        dist = rng.uniform(2.6, 5.0) * max(dims)
        # центр коробки — не обязательно в центре кадра
        C = np.array([rng.uniform(-0.25, 0.25) * dist * W / f, rng.uniform(-0.2, 0.2) * dist * H / f, dist])
        V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * np.array(dims) / 2
        X = V @ R.T + C
        p = np.c_[f * X[:, 0] / X[:, 2] + W / 2, f * X[:, 1] / X[:, 2] + H / 2]
        size = np.ptp(p, 0)
        if p.min() > 30 and p[:, 0].max() < W - 30 and p[:, 1].max() < H - 30 and min(size) > 180:
            break
    E = [(i, j) for i in range(8) for j in range(i + 1, 8) if bin(i ^ j).count("1") == 1]
    return p, E


def draw(p, E, rng, W=700, H=560):
    img = np.full((H, W), 168, np.uint8)
    for i, j in E:
        a, b = p[i], p[j]
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        # выход за угол и неточность конца, лёгкий изгиб
        a2 = a - d * rng.uniform(-2, 8) + n * rng.normal(0, 1.2)
        b2 = b + d * rng.uniform(-2, 8) + n * rng.normal(0, 1.2)
        bow = rng.normal(0, 1.0)
        pts = [a2 + (b2 - a2) * t + n * bow * np.sin(np.pi * t) for t in np.linspace(0, 1, 12)]
        cv2.polylines(img, [np.round(np.array(pts)).astype(np.int32)], False, 25, 2, cv2.LINE_AA)
    return img


def measure(img):
    with tempfile.NamedTemporaryFile(suffix=".png") as t:
        cv2.imwrite(t.name, img)
        r = analyze(t.name, {"cubes": True})
    b = [x for x in r["boxes"] if x.get("ratio")]
    return (max(b[0]["ratio"]), b[0]["full"]) if b else (None, None)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 40
    rng = np.random.default_rng(7)
    if "--export" in sys.argv:
        out = sys.argv[sys.argv.index("--export") + 1]
        os.makedirs(out, exist_ok=True)
        idx = []
        for name, dims in (("cube", (1, 1, 1)), ("bar", (1, 1, 1.5))):
            for k in range(n):
                p, E = scene(rng, dims)
                f = f"{name}_{k}.png"
                cv2.imwrite(os.path.join(out, f), draw(p, E, rng))
                idx.append({"file": f, "cube": name == "cube"})
        import json

        json.dump(idx, open(os.path.join(out, "index.json"), "w"))
        sys.exit()
    for name, dims in (("куб 1:1:1", (1, 1, 1)), ("брусок 1:1:1,5", (1, 1, 1.5))):
        vals, miss = [], 0
        for _ in range(n):
            p, E = scene(rng, dims)
            v, full = measure(draw(p, E, rng))
            if v is None or not full:
                miss += 1
            else:
                vals.append(v)
        v = np.array(vals)
        print(f"{name}: измерено {len(v)} из {n}; отношение max/min: медиана {np.median(v):.2f}, 90% ≤ {np.percentile(v, 90):.2f}, 10% ≥ {np.percentile(v, 10):.2f}; > 1,35: {(v > 1.35).sum()}")

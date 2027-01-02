"""Сцены из двух коробок, повёрнутых друг к другу на 20–60° вокруг вертикали, — без ошибок. Проверка по точкам схода
(«Авто» для построений и сцен) не должна их ругать: у каждой коробки своя пара точек схода на общем горизонте.

    python -m sketch3d.bench.rotscene <папка> [n]          # нарисовать n сцен (по умолчанию 20)
    python -m sketch3d.bench.rotscene --eval <папка>       # разобрать: сколько линий отмечено зря

Рисунки — как synth_multi (ошибка «своя камера», но с большим поворотом: это уже не ошибка, а сцена).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def generate(out, n, seed=11):
    import sketch3d.bench.synth_multi as SM

    os.makedirs(out, exist_ok=True)
    rng, rs = np.random.default_rng(seed), np.random.default_rng(seed + 1)
    orig = SM.yaw
    SM.yaw = lambda a: orig(np.sign(a) * np.radians(rs.uniform(20, 60)))
    files = []
    try:
        while len(files) < n:
            r = SM.make(rng, error="camera")
            if r is None:
                continue
            f = f"{len(files):04d}_rot{round(r['truth']['error']['yaw'])}.png"
            cv2.imwrite(os.path.join(out, f), r["img"])
            files.append(f)
    finally:
        SM.yaw = orig
    json.dump(files, open(os.path.join(out, "files.json"), "w"))
    print(f"{len(files)} сцен → {out}")


def _one(a):
    from sketch3d.core import analyze, objects_of

    d, f = a
    o = objects_of(analyze(os.path.join(d, f), strict="auto", intent="vps"))[0]
    return {"file": f, "bad": len(o.get("bad", [])), "off": len(o.get("offaxis", [])), "groups": o.get("groups", [0.0]), "lines": len(o.get("drawn", []))}


def evaluate(d):
    files = json.load(open(os.path.join(d, "files.json")))
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = list(ex.map(_one, [(d, f) for f in files]))
    for o in res:
        print(o["file"], "отмечено", o["bad"], "не в точки схода", o["off"], "положения", [round(g) for g in o["groups"]])
    print(f"ИТОГО: рисунков с тревогой {sum(o['bad'] > 0 for o in res)} из {len(res)}; отмечено зря {sum(o['bad'] for o in res)} линий, "
          f"не в точки схода {sum(o['off'] for o in res)}, всего линий {sum(o['lines'] for o in res)}; "
          f"найдено второе положение {sum(len(o['groups']) > 1 for o in res)} из {len(res)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--eval":
        evaluate(a[1])
    else:
        generate(a[0], int(a[1]) if len(a) > 1 else 20)

"""Насколько «как надо» совпадает с правильной коробкой: синтетика знает коробку до внесения ошибки (oracle).
Меряется среднее расстояние углов найденной модели до правильных (в % размера рисунка) — на рисунках с ошибкой
угла или ребра; плюс обычная оценка (ложные тревоги, найдено).

    python -m sketch3d.fix_eval <папка синтетики> [--kinds box,cube] [--out файл.json]
    SK_REFIT=0 python -m sketch3d.fix_eval ...      # без переподгонки (для сравнения)
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d.core import analyze, project  # noqa: E402
from sketch3d.evaluate import judge  # noqa: E402
from sketch3d.oracle import truth_params  # noqa: E402


def one(args):
    d, t = args
    tr = json.load(open(os.path.join(d, t["truth"])))
    intent = "cube" if tr["kind"] == "cube" else "box" if tr["kind"] == "box" else "cut"
    r = analyze(os.path.join(d, t["file"]), intent=intent)
    o = judge(t, tr, r)
    o["ok"] = bool(o["ok"])
    if "P" in r and tr["error"]["type"] in ("corner", "edge", "none"):
        xt, st = truth_params(tr)
        Pt = project(xt, st)[3]
        Q = np.array(r["P"])
        if len(Q) == len(Pt):
            C = np.linalg.norm(Q[:, None] - Pt[None], axis=2)
            i, j = linear_sum_assignment(C)
            o["fix_err"] = float(C[i, j].mean() / r["size"] * 100)
    return o


def main(argv):
    d = argv[0]
    kinds = argv[argv.index("--kinds") + 1].split(",") if "--kinds" in argv else ["box", "cube"]
    idx = [t for t in json.load(open(os.path.join(d, "index.json"))) if t["kind"] in kinds]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(one, [(d, t) for t in idx]))
    if "--out" in argv:
        json.dump(res, open(argv[argv.index("--out") + 1], "w"), ensure_ascii=False, indent=1)
    nn = [o for o in res if o["error"] == "none"]
    er = [o for o in res if o["error"] != "none"]
    fe = [o["fix_err"] for o in res if o["error"] in ("corner", "edge") and "fix_err" in o]
    f0 = [o["fix_err"] for o in nn if "fix_err" in o]
    print(
        f"ложные тревоги {sum(not o['ok'] for o in nn)}/{len(nn)}, найдено {sum(o['ok'] for o in er)}/{len(er)}; "
        f"«как надо» — углы от правильных: при ошибке {np.mean(fe):.2f}% (медиана {np.median(fe):.2f}%), без ошибки {np.mean(f0):.2f}%"
    )


if __name__ == "__main__":
    main(sys.argv[1:])

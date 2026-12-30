"""Оценка ядра на синтетике с известными ошибками.

    python -m sketch3d.bench.evaluate <папка синтетики> [--kinds cube,box] [--n 60]

Что считается:
- без ошибки: ложная тревога, если ядро отметило хоть одну линию (или, у задуманного куба, «не куб»);
- corner / cut: найдено, если отмечена линия, конец которой рядом со сдвинутой вершиной (8% размера);
- edge: найдено, если отмечена линия рядом с неверным ребром;
- proportion: найдено, если модель «куб» объясняет рисунок намного хуже модели «брусок» («не куб»);
- точность: среднее расстояние подогнанных углов до настоящих (у рисунков без ошибки), px.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d.core import analyze  # noqa: E402

CUBE_RATIO = 1.3


def judge(t: dict, tr: dict, r: dict) -> dict:
    err = tr["error"]
    P = np.array(tr["P"])
    size = float(np.hypot(*np.ptp(P, 0)))
    flagged = bool(r.get("bad")) or (tr["cube"] and r.get("not_cube", False))
    cat = lambda k: "box" if k in ("cube", "box") else k  # noqa: E731
    out = {"file": t["file"], "kind": tr["kind"], "error": err["type"], "flagged": flagged, "bad": len(r.get("bad", [])), "ratio": r.get("ratio"), "kind_found": cat(r.get("kind", "?")), "kind_ok": cat(r.get("kind", "?")) == cat(tr["kind"])}
    if "P" in r and err["type"] == "none" and len(r["P"]) == len(P):
        Q = np.array(r["P"])
        C = np.linalg.norm(Q[:, None] - P[None], axis=2)
        i, j = linear_sum_assignment(C)
        out["corner_px"] = float(C[i, j].mean())
    if err["type"] == "none":
        out["ok"] = not flagged
    elif err["type"] in ("corner", "cut"):
        v = P[err["vertex"]]
        out["ok"] = any(min(np.hypot(*(np.array(b["a"]) - v)), np.hypot(*(np.array(b["b"]) - v))) < 0.08 * size for b in r.get("bad", []))
    elif err["type"] == "edge":
        e = tr["edges"][err["edge"]]
        a, b = P[e["i"]], P[e["j"]]
        mid = (a + b) / 2
        out["ok"] = any(np.hypot(*((np.array(x["a"]) + np.array(x["b"])) / 2 - mid)) < 0.25 * size for x in r.get("bad", []))
    elif err["type"] == "proportion":
        out["ok"] = bool(r.get("not_cube", False))
    return out


def one(args):
    d, t = args
    tr = json.load(open(os.path.join(d, t["truth"])))
    t0 = time.time()
    try:
        # режим «Кубы» — у задуманных кубов (как сделал бы пользователь), остальные — свободно
        # SK_INTENT=1 — пользователь сказал, что нарисовано (кнопка «что нарисовано»): куб, коробка или со срезом
        intent = ("cube" if tr["kind"] == "cube" else "box" if tr["kind"] == "box" else "cut") if os.environ.get("SK_INTENT") == "1" else "auto"
        intent = os.environ.get("SK_FORCE_INTENT") or intent  # например vps — только точки схода
        r = analyze(os.path.join(d, t["file"]), cuts=os.environ.get("SK_CUTS", "1") == "1", cube_intent=tr["kind"] == "cube", intent=intent)
    except Exception as e:  # noqa: BLE001
        r = {"error": str(e)}
    o = judge(t, tr, r)
    o["sec"] = time.time() - t0
    # подогнанные модели — для подбора порогов без новой подгонки (sketch3d/tune.py)
    save = os.environ.get("SK_SAVE")
    if save:
        os.makedirs(save, exist_ok=True)
        keep = {k: r[k] for k in ("A", "B", "visible", "drawn", "size", "P", "kind", "not_cube", "dims", "bad", "loo", "cands") if k in r}
        json.dump(keep, open(os.path.join(save, t["file"] + ".json"), "w"))
    return o


def main(argv):
    d = argv[0]
    kinds = argv[argv.index("--kinds") + 1].split(",") if "--kinds" in argv else None
    n = int(argv[argv.index("--n") + 1]) if "--n" in argv else 10**9
    idx = [t for t in json.load(open(os.path.join(d, "index.json"))) if not kinds or t["kind"] in kinds][:n]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(one, [(d, t) for t in idx]))
    by = {}
    for o in res:
        by.setdefault(o["error"], []).append(o)
    print(f"{'ошибка':<12}{'n':>4}{'верно':>8}")
    for k, v in by.items():
        print(f"{k:<12}{len(v):>4}{sum(o['ok'] for o in v):>8}")
    none = by.get("none", [])
    cp = [o["corner_px"] for o in none if "corner_px" in o]
    fa = sum(not o["ok"] for o in none)
    found = sum(o["ok"] for k, v in by.items() if k != "none" for o in v)
    nbad = sum(len(v) for k, v in by.items() if k != "none")
    print(f"ИТОГО: ложные тревоги {fa}/{len(none)}, найдено ошибок {found}/{nbad}; углы без ошибки — в среднем {np.mean(cp) if cp else float('nan'):.1f} px; {np.mean([o['sec'] for o in res]):.1f} с на рисунок")
    kinds_seen = sorted({o["kind"] for o in res})
    print("форма (верно распознана / всего):", ", ".join(f"{k} {sum(o['kind_ok'] for o in res if o['kind'] == k)}/{sum(o['kind'] == k for o in res)}" for k in kinds_seen))
    conf = {}
    for o in res:
        if not o["kind_ok"]:
            conf[(o["kind"], o["kind_found"])] = conf.get((o["kind"], o["kind_found"]), 0) + 1
    if conf:
        print("путаница (правда → найдено):", ", ".join(f"{a}→{b} {n}" for (a, b), n in sorted(conf.items(), key=lambda q: -q[1])))
    with open(os.path.join(d, "eval_last.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])

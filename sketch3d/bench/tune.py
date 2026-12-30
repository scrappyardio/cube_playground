"""Подбор порогов «неверной линии» по сохранённым подогнанным моделям (evaluate с SK_SAVE=папка):
без новой подгонки, за секунды. Подбор — на одной половине рисунков, проверка — на другой.

    python -m sketch3d.bench.tune data1 models1 [data2 models2 ...]
"""
from __future__ import annotations

import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d.core import _angle, seg_dist  # noqa: E402
from sketch3d.bench.evaluate import judge  # noqa: E402


def features(r: dict, overshoot: float):
    """Для каждой линии: (номер, ребро, отклонение r, угол, длина, хвостик у угла, покрыта склейкой)."""
    A, B = np.array(r["A"], float), np.array(r["B"], float)
    size = r["size"]
    u = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    corners = np.vstack([A, B])
    A2, B2 = A - u * overshoot * size, B + u * overshoot * size
    tol0 = max(5.0, 0.025 * size)
    out = []
    for k, (a, b) in enumerate(r["drawn"]):
        a, b = np.array(a), np.array(b)
        ln = float(np.linalg.norm(b - a))
        q = a + (b - a) * np.linspace(0, 1, 11)[:, None]
        dist = seg_dist(q, A2, B2)
        e = int(np.argmin(dist.mean(0)))
        rr = float(dist[:, e].max())
        w = b - a
        ang = _angle(B2[e] - A2[e], w)
        par = [j for j in range(len(A2)) if _angle(B2[j] - A2[j], w) <= 1.5]
        glued = False
        if len(par) >= 2:
            dp = dist[:, par]
            glued = dp.min(1).max() <= tol0 and len(set(dp.argmin(1).tolist())) >= 2
        stub = ln < 0.08 * size and np.min(np.linalg.norm(corners - (a + b) / 2, axis=1)) < 0.06 * size
        out.append((k, e, rr, ang, ln, stub, glued, a, b))
    return out


def _wmed(v, w):
    o = np.argsort(v)
    v, w = np.asarray(v)[o], np.asarray(w)[o]
    c = np.cumsum(w)
    return float(v[np.searchsorted(c, c[-1] / 2)])


def bad_of(feat, size, p):
    """p = (T, a, k, th, bmin, cons): допуск T·размер (или k медиан отклонений), «в стороне» — больше a допусков,
    «повёрнута» — угол больше th и конец ушёл больше bmin допусков; cons — судить ребро по согласию его штрихов
    (взвешенная по длине медиана), а не каждый штрих отдельно."""
    T, a, k, th, bmin, cons = p
    cand = [f for f in feat if not f[6] and not f[5]]
    noise = float(np.median([f[2] for f in cand])) if cand and k else 0.0
    tol = max(5.0, T * size, k * noise)
    rec = lambda f: {"line": f[0], "off": f[2], "angle": f[3], "edge": f[1], "a": f[7].tolist(), "b": f[8].tolist()}  # noqa: E731
    test = lambda r, ang, ln: r > a * tol or (ang > th and ln >= 0.12 * size and r > bmin * tol)  # noqa: E731
    if not cons:
        return [rec(f) for f in cand if test(f[2], f[3], f[4])]
    by = {}
    for f in cand:
        by.setdefault(f[1], []).append(f)
    out = []
    for e, fs in by.items():
        w = [f[4] for f in fs]
        if test(_wmed([f[2] for f in fs], w), _wmed([f[3] for f in fs], w), max(w)):
            out += [rec(f) for f in fs]
    return out


def load_set(d, m, overshoot):
    idx = json.load(open(os.path.join(d, "index.json")))
    items = []
    for t in idx:
        f = os.path.join(m, t["file"] + ".json")
        if not os.path.exists(f):
            continue
        r = json.load(open(f))
        tr = json.load(open(os.path.join(d, t["truth"])))
        items.append((t, tr, r, features(r, overshoot) if "A" in r else []))
    return items


def score(items, p):
    fa = nfa = det = ndet = 0
    for t, tr, r, feat in items:
        rr = dict(r)
        rr["bad"] = bad_of(feat, r["size"], p) if "A" in r else []
        o = judge(t, tr, rr)
        if o["error"] == "none":
            nfa += 1
            fa += not o["ok"]
        else:
            ndet += 1
            det += o["ok"]
    return fa, nfa, det, ndet


def main(argv):
    pairs = [(argv[i], argv[i + 1]) for i in range(0, len(argv), 2)]
    grid = list(itertools.product([0.015, 0.02, 0.025, 0.03], [0.8, 1.0, 1.3], [0, 4], [3.2, 4.0, 6.0], [0.5, 0.75], [False, True]))
    res = {}
    for ov in (0.0, 0.06, 0.1):
        sets = [load_set(d, m, ov) for d, m in pairs]
        halves = [(s[: len(s) // 2], s[len(s) // 2 :]) for s in sets]
        for p in grid:
            tune = [score(h[0], p) for h in halves]
            val = [score(h[1], p) for h in halves]
            res[(ov,) + p] = (tune, val)

    def cost(sc):
        # ложная тревога вдвое дороже пропуска: на верный рисунок пользователь тратит силы впустую
        return sum(2 * f / max(n, 1) - d / max(nd, 1) for f, n, d, nd in sc)

    best = sorted(res.items(), key=lambda kv: cost(kv[1][0]))[:10]
    for p, (tune, val) in best:
        print("порог", p, "подбор", [f"ЛТ {f}/{n} найдено {d}/{nd}" for f, n, d, nd in tune], "проверка", [f"ЛТ {f}/{n} найдено {d}/{nd}" for f, n, d, nd in val])
    # граница по всем рисункам: при каждом уровне ложных тревог — сколько найдено
    tot = []
    for p, (tune, val) in res.items():
        f = sum(x[0] for x in tune + val)
        n = sum(x[1] for x in tune + val)
        d = sum(x[2] for x in tune + val)
        nd = sum(x[3] for x in tune + val)
        tot.append((f / n, d / nd, p, tune, val))
    front = []
    for q in sorted(tot, key=lambda q: (q[0], -q[1])):
        if not front or q[1] > front[-1][1]:
            front.append(q)
    print("граница (все рисунки):")
    for q in front:
        print(f"  ЛТ {100 * q[0]:.0f}%  найдено {100 * q[1]:.0f}%  порог {q[2]}  по наборам: подбор {[x[:4] for x in q[3]]} проверка {[x[:4] for x in q[4]]}")


if __name__ == "__main__":
    main(sys.argv[1:])

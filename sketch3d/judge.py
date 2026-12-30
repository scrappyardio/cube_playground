"""Судья на признаках геометрии: по подогнанной коробке — для каждого ребра и каждого угла модели числа (насколько
его штрихи мимо, что даёт подгонка без него, сходятся ли линии в угле, как дрожит весь рисунок); обучаемая модель
решает, есть ли ошибка и где. Учится на синтетике с другими зёрнами, проверяется на стендовых наборах.

    python -m sketch3d.judge gen <папка> --n 600 --seed 11          # обучающие рисунки (коробки и кубы)
    python -m sketch3d.judge train <папка с разборами ...> <модель.pkl>
    python -m sketch3d.judge eval <модель.pkl> <набор> [...]
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d import core  # noqa: E402
from sketch3d.core import OVERSHOOT, DropFit, _angle, _wmed, bad_lines, project, seg_dist  # noqa: E402

EDGE_F = ["r", "ang", "rmax", "angmax", "slen", "cover", "nstr", "elen", "vis", "loo_ratio", "loo_str", "loo_ang"]
VERT_F = ["deg", "closure", "vgap", "loo_ratio", "loo_str", "loo_ang"]
GLOB_F = ["noise_r", "noise_ang", "nlines", "geo_flag", "geo_nbad"]


def _line_fit(D, ks):
    """Прямая по штрихам (взвешенная по длине): точка и направление."""
    pts = np.array([p for k in ks for p in (D.lines[k]["a"], D.lines[k]["b"])])
    w = np.repeat([D.lines[k]["len"] for k in ks], 2)
    c = (pts * w[:, None]).sum(0) / w.sum()
    M = ((pts - c) * w[:, None]).T @ (pts - c)
    return c, np.linalg.eigh(M)[1][:, -1]


def _isect(c1, u1, c2, u2):
    M = np.array([u1, -u2]).T
    if abs(np.linalg.det(M)) < 1e-6:
        return None
    t = np.linalg.solve(M, c2 - c1)
    return c1 + u1 * t[0]


def features(D, x, spec, strict=None, skip=frozenset(), geo_bad=()):
    """Кандидаты (рёбра и углы модели) с признаками. Каждый: {type, feat, lines, where}."""
    pr = project(x, spec)
    if pr is None:
        return []
    A, B, vis, P, _ = pr
    size = D.size
    tol = max(5.0, 0.025 * size)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u_ * OVERSHOOT * size, B + u_ * OVERSHOOT * size
    by: dict = {}
    st: dict = {}
    for k, l in enumerate(D.lines):
        if k in skip:
            continue
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
        dist = seg_dist(q, A2, B2)
        e = int(np.argmin(dist.mean(0)))
        by.setdefault(e, []).append(k)
        st[k] = (float(dist[:, e].max()) / tol, _angle(B2[e] - A2[e], l["b"] - l["a"]))
    vid = lambda p: int(np.argmin(np.linalg.norm(P - p, axis=1)))  # noqa: E731
    ends = [(vid(A[e]), vid(B[e])) for e in range(len(A))]
    tot = sum(l["len"] for l in D.lines) or 1.0

    def loo(drop, es):
        """Подгонка без этих линий (и рёбер): во сколько раз меньше невязка остального, насколько линии теперь мимо."""
        if not drop or sum(D.lines[k]["len"] for k in drop) > 0.4 * tot or len(D.lines) - len(drop) < 5:
            return 1.0, 0.0, 0.0
        F = DropFit(D, spec, sorted(set(drop) | set(skip)), es)
        c0 = F.cost(x)
        xe, ce = F.run(x, stages=(None,), nfev=60)
        pe = project(xe, spec)
        if pe is None:
            return 1.0, 0.0, 0.0
        Ae, Be = pe[0], pe[1]
        ue = (Be - Ae) / (np.linalg.norm(Be - Ae, axis=1, keepdims=True) + 1e-9)
        Ae2, Be2 = Ae - ue * OVERSHOOT * size, Be + ue * OVERSHOOT * size
        rs, angs = [], []
        for k in drop:
            l = D.lines[k]
            q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
            dist = seg_dist(q, Ae2, Be2)
            e = int(np.argmin(dist.mean(0)))
            rs.append(float(dist[:, e].max()) / tol)
            angs.append(_angle(Be2[e] - Ae2[e], l["b"] - l["a"]))
        w = [D.lines[k]["len"] for k in drop]
        return ce / max(c0, 1e-9), _wmed(rs, w), _wmed(angs, w)

    out = []
    allr, alla = [], []
    for e in range(len(A)):
        ks = by.get(e, [])
        if not ks:
            continue
        w = [D.lines[k]["len"] for k in ks]
        rs, angs = [st[k][0] for k in ks], [st[k][1] for k in ks]
        allr.append(_wmed(rs, w))
        alla.append(_wmed(angs, w))
        lr, ls, la = loo(ks, [e])
        el = float(np.linalg.norm(B[e] - A[e]))
        f = {"r": _wmed(rs, w), "ang": _wmed(angs, w), "rmax": max(rs), "angmax": max(angs), "slen": max(w) / size, "cover": sum(w) / max(el, 1e-9),
             "nstr": len(ks), "elen": el / size, "vis": float(vis[e]), "loo_ratio": lr, "loo_str": ls, "loo_ang": la}
        out.append({"type": "edge", "feat": f, "lines": ks, "where": [((A[e] + B[e]) / 2).tolist(), A[e].tolist(), B[e].tolist()]})
    for v in range(len(P)):
        es = [e for e in range(len(A)) if v in ends[e] and e in by]
        if len(es) < 2:
            continue
        ks = [k for e in es for k in by[e]]
        fits = [_line_fit(D, by[e]) for e in es]
        X = [p for i in range(len(fits)) for j in range(i + 1, len(fits)) if (p := _isect(*fits[i], *fits[j])) is not None]
        if len(X) >= 2:
            X = np.array(X)
            closure = float(np.max(np.linalg.norm(X[:, None] - X[None], axis=2))) / size
        elif X:
            closure = float(np.linalg.norm(X[0] - P[v])) / size
        else:
            closure = 0.0
        endp = np.array([p for k in ks for p in (D.lines[k]["a"], D.lines[k]["b"])])
        vgap = float(np.min(np.linalg.norm(endp - P[v], axis=1))) / size
        lr, ls, la = loo(ks, es)
        f = {"deg": len(es), "closure": closure, "vgap": vgap, "loo_ratio": lr, "loo_str": ls, "loo_ang": la}
        out.append({"type": "vertex", "feat": f, "lines": ks, "where": [P[v].tolist()]})
    g = {"noise_r": float(np.median(allr)) if allr else 0.0, "noise_ang": float(np.median(alla)) if alla else 0.0, "nlines": len(D.lines),
         "geo_flag": float(bool(geo_bad)), "geo_nbad": len(geo_bad)}
    for c in out:
        c["glob"] = g
    return out


def vec(c):
    f, g = c["feat"], c["glob"]
    if c["type"] == "edge":
        a = [f[k] for k in EDGE_F] + [0.0] * len(VERT_F) + [0.0]
    else:
        a = [0.0] * len(EDGE_F) + [f[k] for k in VERT_F] + [1.0]
    return np.array(a + [g[k] for k in GLOB_F], float)


def label(c, tr):
    """Кандидат — место ошибки: угол у сдвинутой вершины; ребро — повёрнутое."""
    e = tr["error"]
    Pt = np.array(tr["P"], float)
    size = float(np.hypot(*np.ptp(Pt, 0)))
    if e["type"] == "corner" and c["type"] == "vertex":
        return int(np.linalg.norm(np.array(c["where"][0]) - Pt[e["vertex"]]) < 0.08 * size)
    if e["type"] == "edge" and c["type"] == "edge":
        ed = tr["edges"][e["edge"]]
        mid = (Pt[ed["i"]] + Pt[ed["j"]]) / 2
        return int(np.linalg.norm(np.array(c["where"][0]) - mid) < 0.1 * size)
    return 0


# ---------- данные ----------
def gen(out, n, seed):
    """Коробки и кубы без ошибки / с углом / с ребром — поровну; аккуратные (synth.make)."""
    import cv2

    from sketch3d import synth

    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(seed)
    idx = []
    k = 0
    while len(idx) < n:
        kind = ("cube", "box")[k % 2]
        err = ("none", "corner", "edge")[(k // 2) % 3]
        k += 1
        r = synth.make(rng, kind, err)
        if r is None:
            continue
        name = f"{len(idx):04d}_{kind}_{err}"
        cv2.imwrite(f"{out}/{name}.png", r["img"])
        json.dump(r["truth"], open(f"{out}/{name}.json", "w"))
        idx.append({"file": name + ".png", "truth": name + ".json", "kind": kind, "error": err})
    json.dump(idx, open(f"{out}/index.json", "w"), indent=1)
    print(len(idx), "→", out)


def collect(sets, models_suffix):
    """Признаки и метки из сохранённых разборов (evaluate с SK_FEATS=1, SK_SAVE)."""
    Xs, ys, groups = [], [], []
    for d, m in sets:
        idx = json.load(open(f"{d}/index.json"))
        for t in idx:
            f = f"{m}/{t['file']}.json"
            if not os.path.exists(f):
                continue
            r = json.load(open(f))
            tr = json.load(open(f"{d}/{t['truth']}"))
            for c in r.get("cands", []):
                Xs.append(vec(c))
                ys.append(label(c, tr))
                groups.append(f"{d}/{t['file']}")
    return np.array(Xs), np.array(ys), np.array(groups)


def train(pairs, out):
    import pickle

    from sklearn.ensemble import HistGradientBoostingClassifier

    X, y, g = collect(pairs, None)
    clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0, random_state=0)
    clf.fit(X, y)
    pickle.dump(clf, open(out, "wb"))
    print(f"кандидатов {len(X)}, из них мест ошибки {int(y.sum())}; рисунков {len(set(g))} → {out}")


MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "judge.pkl")
THRESH = float(os.environ.get("SK_JUDGE_P", "0.6"))
_CLF = None


def load_model():
    """Обученный судья или None (нет файла или библиотеки — судья просто не включается)."""
    global _CLF
    if _CLF is None:
        try:
            import pickle

            _CLF = pickle.load(open(MODEL, "rb"))
        except Exception:  # noqa: BLE001
            _CLF = False
    return _CLF or None


def as_bad(D, x, spec, lines, p):
    """Линии кандидата — в виде неверных линий (ребро модели, отклонение, поворот), как у bad_lines."""
    A, B = project(x, spec)[:2]
    tol = max(5.0, 0.025 * D.size)
    u_ = (B - A) / (np.linalg.norm(B - A, axis=1, keepdims=True) + 1e-9)
    A2, B2 = A - u_ * OVERSHOOT * D.size, B + u_ * OVERSHOOT * D.size
    out = []
    for k in lines:
        l = D.lines[k]
        q = l["a"] + (l["b"] - l["a"]) * np.linspace(0, 1, 11)[:, None]
        dist = seg_dist(q, A2, B2)
        e = int(np.argmin(dist.mean(0)))
        out.append({"line": k, "off": float(dist[:, e].max()), "angle": _angle(B2[e] - A2[e], l["b"] - l["a"]), "edge": e, "a": l["a"].tolist(), "b": l["b"].tolist(),
                    "off_a": 0.0, "off_b": 0.0, "tol": tol, "judge": p})
    return out


def decide(clf, r, tr=None):
    """Решение судьи по рисунку: (уверенность, лучший кандидат)."""
    cs = r.get("cands", [])
    if not cs:
        return 0.0, None
    p = clf.predict_proba(np.array([vec(c) for c in cs]))[:, 1]
    k = int(np.argmax(p))
    return float(p[k]), cs[k]


def evaluate(model, sets):
    import pickle

    from sketch3d.evaluate import judge

    clf = pickle.load(open(model, "rb"))
    for d, m in sets:
        idx = [t for t in json.load(open(f"{d}/index.json")) if t["kind"] in ("box", "cube")]
        rows = []
        for t in idx:
            f = f"{m}/{t['file']}.json"
            if not os.path.exists(f):
                continue
            r = json.load(open(f))
            tr = json.load(open(f"{d}/{t['truth']}"))
            p, c = decide(clf, r)
            geo = judge(t, tr, r)
            jb = judge(t, tr, dict(r, bad=[{"line": k, "a": r["drawn"][k][0], "b": r["drawn"][k][1]} for k in c["lines"]] if c else [], not_cube=False))
            rows.append((tr["error"]["type"], p, jb["ok"] if tr["error"]["type"] != "none" else None, geo["ok"]))
        none = [x for x in rows if x[0] == "none"]
        errs = [x for x in rows if x[0] in ("corner", "edge")]
        print(f"== {d}: геометрия — ложные тревоги {sum(not x[3] for x in none)}/{len(none)}, найдено {sum(bool(x[3]) for x in errs)}/{len(errs)}")
        for thr in (0.3, 0.5, 0.7, 0.85):
            fa = sum(x[1] > thr for x in none)
            fd = sum(1 for x in errs if x[1] > thr and x[2])
            print(f"   судья, порог {thr}: ложные тревоги {fa}/{len(none)}, найдено в нужном месте {fd}/{len(errs)}")


def main(argv):
    if argv[0] == "gen":
        gen(argv[1], int(argv[argv.index("--n") + 1]), int(argv[argv.index("--seed") + 1]))
    elif argv[0] == "train":
        pairs = [(argv[i], argv[i + 1]) for i in range(1, len(argv) - 1, 2)]
        train(pairs, argv[-1])
    elif argv[0] == "eval":
        pairs = [(argv[i], argv[i + 1]) for i in range(2, len(argv), 2)]
        evaluate(argv[1], pairs)


if __name__ == "__main__":
    main(sys.argv[1:])

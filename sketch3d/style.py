"""Каким нарисован рисунок — аккуратно, наброском или грубо: признаки штрихов до разбора (сколько рёбер
нарисовано несколькими штрихами, насколько штрихи кривые и рваные). По ним выбирается строгость проверки
(«Авто»).

    python -m sketch3d.style <рисунок.png> ...
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def features(D) -> dict:
    from sketch3d.graph import consolidate

    L = [l for l in D.lines if l["len"] >= 0.04 * D.size]
    if len(L) < 4:
        return {"multi": 0.0, "rms": 0.0, "frag": 0.0, "n": len(L)}
    w = np.array([l["len"] for l in L])
    # кривизна: отклонение туши от прямой отрезка, в долях длины
    rms = float(np.average([l["rms"] / max(l["len"], 1.0) for l in L], weights=w))
    # несколько штрихов на одну линию: доля длины в группах из двух и более штрихов
    C = consolidate(type("Dx", (), {"lines": L, "size": D.size})())
    multi = sum(sum(L[m]["len"] for m in c["members"]) for c in C if len(c["members"]) >= 2) / float(w.sum())
    # рваность: сколько кусков туши приходится на линию (сшитые штрихи-разрывы)
    frag = float(np.average([l.get("n", 1) for l in L], weights=w))
    return {"multi": float(multi), "rms": rms * 100, "frag": frag, "n": len(L)}


# вероятность «нарисовано наброском» — логистическая по доле двойных штрихов и рваности (обучена на 1200 свежих
# синтетических рисунках, на отложенной половине стиль угадан в 88%; README, этап 25). Тон туши не берётся: он
# зависит от кисти и нажима, а не от аккуратности.
COEF = (4.82, 1.96, -8.08)
CLEAN_BELOW = float(os.environ.get("SK_STYLE_CLEAN", "0.3"))
ROUGH_ABOVE = float(os.environ.get("SK_STYLE_ROUGH", "0.9"))


def sketchiness(f: dict) -> float:
    z = COEF[0] * f["multi"] + COEF[1] * f["frag"] + COEF[2]
    return float(1 / (1 + np.exp(-z)))


def level(D) -> tuple:
    """Строгость для рисунка и вероятность «набросок»."""
    p = sketchiness(features(D))
    return ("clean" if p < CLEAN_BELOW else "rough" if p > ROUGH_ABOVE else "sketch"), p


if __name__ == "__main__":
    from sketch3d import core

    for p in sys.argv[1:]:
        D = core.load(p)
        f = features(D)
        print(p, {k: round(v, 3) for k, v in f.items()}, "→", level(D))

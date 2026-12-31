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


def stroke_groups(L: list, size: float, ang=3.5, dtol=0.012, gap=0.03) -> list:
    """Штрихи одной задуманной линии: почти параллельны, лежат на одной прямой и перекрываются (или почти
    смыкаются). Возвращает группы номеров штрихов."""
    from sketch3d.core import _angle

    n = len(L)
    parent = list(range(n))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    tol = max(3.0, dtol * size)
    U = [(l["b"] - l["a"]) / (l["len"] + 1e-9) for l in L]
    for i in range(n):
        a, u = L[i]["a"], U[i]
        nrm = np.array([-u[1], u[0]])
        for j in range(i + 1, n):
            if _angle(u, U[j]) > ang:
                continue
            if max(abs((L[j]["a"] - a) @ nrm), abs((L[j]["b"] - a) @ nrm)) > tol:
                continue
            t = sorted([(L[j]["a"] - a) @ u, (L[j]["b"] - a) @ u])
            if t[0] > L[i]["len"] + gap * size or t[1] < -gap * size:
                continue
            parent[root(i)] = root(j)
    groups: dict = {}
    for i in range(n):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def features(D) -> dict:
    # без пунктира (сшитые куски невидимых рёбер): это не «двойные» и не «рваные» штрихи (HISTORY.md, этап 28)
    L = [l for l in D.lines if l["len"] >= 0.04 * D.size and not l.get("dashed")]
    if len(L) < 4:
        return {"multi": 0.0, "rms": 0.0, "frag": 0.0, "n": len(L)}
    w = np.array([l["len"] for l in L])
    # кривизна: отклонение туши от прямой отрезка, в долях длины
    rms = float(np.average([l["rms"] / max(l["len"], 1.0) for l in L], weights=w))
    # несколько штрихов на одну линию: доля длины в группах из двух и более штрихов
    multi = sum(sum(L[m]["len"] for m in g) for g in stroke_groups(L, D.size) if len(g) >= 2) / float(w.sum())
    # рваность: сколько кусков туши приходится на линию (сшитые штрихи-разрывы)
    frag = float(np.average([l.get("n", 1) for l in L], weights=w))
    return {"multi": float(multi), "rms": rms * 100, "frag": frag, "n": len(L)}


# вероятность «нарисовано наброском» — логистическая по доле двойных штрихов и рваности (обучена на 1200 свежих
# синтетических рисунках, на отложенной половине стиль угадан в 96%; HISTORY.md, этапы 25 и 28). Тон туши не берётся: он
# зависит от кисти и нажима, а не от аккуратности.
COEF = (13.11, 3.69, -13.16)
CLEAN_BELOW = float(os.environ.get("SK_STYLE_CLEAN", "0.3"))
ROUGH_ABOVE = float(os.environ.get("SK_STYLE_ROUGH", "0.998"))


def sketchiness(f: dict) -> float:
    z = COEF[0] * f["multi"] + COEF[1] * f["frag"] + COEF[2]
    return float(1 / (1 + np.exp(-z)))


def level(D) -> tuple:
    """Строгость для рисунка и вероятность «набросок». Плавная (SMOOTH): «s:0,73» — между ступенями «аккуратный» (0),
    «набросок» (1) и «грубый» (2), чтобы рисунок у границы ступеней не перескакивал от «нашла ошибку» к «не нашла»."""
    p = sketchiness(features(D))
    if SMOOTH:
        return f"s:{smooth_level(p):.3f}", p
    return ("clean" if p < CLEAN_BELOW else "rough" if p > ROUGH_ABOVE else "sketch"), p


SMOOTH = os.environ.get("SK_SMOOTH", "1") == "1"
SMOOTH_W = float(os.environ.get("SK_SMOOTH_W", "3.0"))  # ширина перехода между ступенями, в логитах вероятности


def smooth_level(p: float) -> float:
    """0 — аккуратный, 1 — набросок, 2 — грубый; переходы шириной SMOOTH_W (в логитах) с серединой на границах ступеней
    CLEAN_BELOW и ROUGH_ABOVE: в середине перехода допуски — средние между ступенями."""
    p = min(max(p, 1e-9), 1 - 1e-9)
    z = np.log(p / (1 - p))
    zc, zr = np.log(CLEAN_BELOW / (1 - CLEAN_BELOW)), np.log(ROUGH_ABOVE / (1 - ROUGH_ABOVE))
    ramp = lambda z0: float(np.clip((z - z0) / SMOOTH_W + 0.5, 0, 1))  # noqa: E731
    return ramp(zc) + ramp(zr)


def level_name(strict) -> str:
    """Ближайшая ступень — для текстов («аккуратный рисунок», «набросок», «грубый набросок»)."""
    if isinstance(strict, str) and strict.startswith("s:"):
        return ("clean", "sketch", "rough")[int(round(float(strict[2:])))]
    return strict


if __name__ == "__main__":
    from sketch3d import core

    for p in sys.argv[1:]:
        D = core.load(p)
        f = features(D)
        print(p, {k: round(v, 3) for k, v in f.items()}, "→", level(D))

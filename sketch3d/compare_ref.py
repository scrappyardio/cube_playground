"""Рисунок против 3D-референса из Cinema 4D: насколько нарисованный предмет расходится с настоящим.

    python -m sketch3d.compare_ref рисунок.png вид.json [out.png]

Рисунок разбирается ядром (восстановленная коробка), настоящий предмет проецируется камерой из выгрузки.
Рисунок может быть другого размера и сдвинут — их совмещает подобие (масштаб, поворот, сдвиг) по видимым
углам. Остаётся то, чем форма рисунка отличается от референса: расхождение каждого видимого угла (px и доля
размера). Невидимые углы не сравниваются — их обычно не рисуют.
"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

from .c4d_ref import truth_of
from .core import analyze


def similarity(A, B):
    """Подобие A → B (масштаб, поворот без отражения, сдвиг) по соответствующим точкам."""
    ca, cb = A.mean(0), B.mean(0)
    a, b = A - ca, B - cb
    U, S, Vt = np.linalg.svd(b.T @ a)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        return None
    s = S.sum() / (a**2).sum()
    return s, R, cb - s * (R @ ca)


def compare(drawing: str, view_path, out: str | None = None, r: dict | None = None) -> dict:
    """view_path — путь к выгрузке или уже прочитанная выгрузка (dict); r — готовый разбор рисунка ядром."""
    r = r or analyze(drawing)
    Pd = np.array(r["P"])
    vis_d = np.array(r["P_visible"], bool)
    view = view_path if isinstance(view_path, dict) else json.load(open(view_path))
    T = truth_of(view)["objects"][0]
    Pt = np.array(T["P"])
    vis_t = np.zeros(len(Pt), bool)
    for e in T["edges"]:
        if e["visible"]:
            vis_t[e["i"]] = vis_t[e["j"]] = True
    It, Id = np.where(vis_t)[0], np.where(vis_d)[0]
    A = (Pt[It] - Pt[It].mean(0)) / np.linalg.norm(Pt[It] - Pt[It].mean(0))
    B = (Pd[Id] - Pd[Id].mean(0)) / np.linalg.norm(Pd[Id] - Pd[Id].mean(0))
    best = None
    for ang in np.radians(np.arange(-45, 46, 3)):
        Rr = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        C = np.linalg.norm((A @ Rr.T)[:, None] - B[None], axis=2)
        i, j = linear_sum_assignment(C)
        m = similarity(Pt[It[i]], Pd[Id[j]])
        if m is None:
            continue
        s, R, t = m
        Q = (s * (R @ Pt[It[i]].T)).T + t
        e = np.linalg.norm(Q - Pd[Id[j]], axis=1)
        if best is None or e.mean() < best[0]:
            best = (e.mean(), It[i], Id[j], s, R, t, e)
    _, it, id_, s, R, t, e = best
    size = float(np.hypot(*np.ptp(Pd[Id], 0)))
    Qall = (s * (R @ Pt.T)).T + t
    res = {
        "ref_edges": [[Qall[ed["i"]].tolist(), Qall[ed["j"]].tolist()] for ed in T["edges"] if ed["visible"]],
        "arrows": [[Pd[b].tolist(), Qall[a].tolist()] for a, b in zip(it, id_)],
        "corners": [{"ref": int(a), "drawing": int(b), "px": float(x), "rel": float(x / size)} for a, b, x in zip(it, id_, e)],
        "mean_rel": float(e.mean() / size),
        "max_rel": float(e.max() / size),
        "scale": float(s),
        "rotation_deg": float(np.degrees(np.arctan2(R[1, 0], R[0, 0]))),
        "core": {"ratio": r["ratio"], "not_cube": r["not_cube"], "cube_worse": r["cube_worse"], "bad_lines": len(r["bad"])},
    }
    if out:
        Q = (s * (R @ Pt.T)).T + t
        img = cv2.imread(drawing)
        vis = (img * 0.5 + 120).astype(np.uint8)
        for ed in T["edges"]:
            if ed["visible"]:
                cv2.line(vis, tuple(np.round(Q[ed["i"]]).astype(int)), tuple(np.round(Q[ed["j"]]).astype(int)), (200, 120, 30), 2, cv2.LINE_AA)
        for a, b in zip(it, id_):
            cv2.arrowedLine(vis, tuple(np.round(Pd[b]).astype(int)), tuple(np.round(Q[a]).astype(int)), (40, 40, 220), 2, cv2.LINE_AA, tipLength=0.3)
        cv2.imwrite(out, vis)
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    res = compare(a[0], a[1], a[2] if len(a) > 2 else None)
    for c in res["corners"]:
        print(f"угол: расхождение {c['px']:5.1f} px ({100 * c['rel']:.1f}% размера)")
    print(f"в среднем {100 * res['mean_rel']:.1f}%, наибольшее {100 * res['max_rel']:.1f}%; ядро без референса: {res['core']}")

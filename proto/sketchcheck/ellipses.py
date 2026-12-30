"""Эллипсы: замкнутая петля туши оставляет внутри «дырку»; её контур подгоняется эллипсом.

Эллипс принимается, если контур дырки почти совпадает с подогнанным эллипсом (по площади и по
расстоянию точек). Ось эллипса — по толщине линии: контур дырки — внутренний край штриха.
"""
from __future__ import annotations

import cv2
import numpy as np


def ell_dist(e, p):
    """Расстояние точек p (N×2) до эллипса e (по лучу из центра)."""
    c, a, b, ang = np.array(e["c"]), e["a"], e["b"], e["ang"]
    d = p - c
    ca, sa = np.cos(ang), np.sin(ang)
    u = d[:, 0] * ca + d[:, 1] * sa
    v = -d[:, 0] * sa + d[:, 1] * ca
    k = np.hypot(u / a, v / b)
    k = np.where(k < 1e-9, 1e-9, k)
    return np.abs(1 - 1 / k) * np.hypot(u, v)


def quad_error(c) -> float:
    """Средняя ошибка лучшего четырёхугольника (ломаная Дугласа—Пекера с 4 вершинами)."""
    per = cv2.arcLength(c, True)
    lo, hi, quad = 0.0, 0.5 * per, None
    for _ in range(30):
        eps = (lo + hi) / 2
        ap = cv2.approxPolyDP(c, eps, True)
        if len(ap) > 4:
            lo = eps
        else:
            hi, quad = eps, ap
    if quad is None or len(quad) < 3:
        return np.inf
    q = quad.reshape(-1, 2).astype(float)
    pts = c.reshape(-1, 2).astype(float)
    d = np.full(len(pts), np.inf)
    for k in range(len(q)):
        a, b = q[k], q[(k + 1) % len(q)]
        v = b - a
        t = np.clip(((pts - a) @ v) / (v @ v or 1), 0, 1)
        d = np.minimum(d, np.hypot(*(pts - a - t[:, None] * v).T))
    return float(d.mean())


def find_ellipses(mask: np.ndarray, width: float, diag: float) -> list[dict]:
    m = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None:
        return out
    for i, c in enumerate(cnts):
        if hier[0][i][3] < 0 or len(c) < 12:  # только дырки (у них есть родитель)
            continue
        area = cv2.contourArea(c)
        if area < 40 or area > 0.15 * diag * diag:
            continue
        (cx, cy), (w1, w2), angd = cv2.fitEllipse(c)
        a, b = max(w1, w2) / 2, min(w1, w2) / 2
        # дырка уже толщины линии — её форму задаёт толщина штриха, а не нарисованная фигура
        if b < max(2.5, width) or b / a < 0.12:
            continue
        # OpenCV: угол — у оси длины w1
        ang = np.radians(angd) + (0 if w1 >= w2 else np.pi / 2)
        e = {"c": [cx, cy], "a": a, "b": b, "ang": ang}
        pts = c.reshape(-1, 2).astype(float)
        dev = ell_dist(e, pts)
        ratio = area / (np.pi * a * b)
        if not (0.88 < ratio < 1.1) or np.mean(dev) > max(1.2, 0.06 * b) or np.percentile(dev, 90) > max(2.5, 0.15 * b):
            continue
        # многоугольник (грань коробки) — не эллипс: четырёхугольник ложится на контур лучше эллипса
        if quad_error(c) <= np.mean(dev):
            continue
        # дырка — внутренний край штриха: ось эллипса на полтолщины дальше
        e["a"] += width / 2 + 0.5
        e["b"] += width / 2 + 0.5
        out.append(e)
    return out

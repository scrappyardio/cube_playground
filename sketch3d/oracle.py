"""Точный ответ по разметке синтетики — параметры модели ядра (для проверки: оценка или поиск виноваты)."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation

from .core import Spec


def truth_params(tr: dict):
    """Параметры ядра и форма (Spec) по разметке синтетического рисунка (без внесённой ошибки)."""
    cam = tr["camera"]
    Rc = np.array(cam["R"])
    eye = np.array(cam["t"])
    Rw = np.array(tr["R_object"])
    d = np.array(tr["dims"])
    k = np.cbrt(np.prod(d))
    dn = d / k
    x = np.zeros(11)
    x[0], x[1] = np.log(dn[0]), np.log(dn[1])
    x[2:5] = Rotation.from_matrix(Rc @ Rw).as_rotvec()
    x[5:8] = (-Rc @ eye) / k
    x[8] = np.log(cam["f"])
    x[9:11] = cam["c"]
    cuts, extra = [], []
    for c in tr["cuts"]:
        if c["type"] == "corner":
            cuts.append(("corner", tuple(int(v) for v in c["signs"])))
            u = np.array(c["e"]) / d
            extra += list(np.log((u - 0.02) / 0.98 / (1 - (u - 0.02) / 0.98)))
        else:
            ax = c["axis"]
            o = [a for a in range(3) if a != ax]
            cuts.append(("edge", ax, tuple(int(v) for v in c["signs"])))
            u = np.clip(np.array(c["e"]) / d[o], 0.03, 0.999)
            extra += list(np.log((u - 0.02) / 0.98 / (1 - (u - 0.02) / 0.98)))
    return np.r_[x, extra], Spec(False, tuple(cuts))

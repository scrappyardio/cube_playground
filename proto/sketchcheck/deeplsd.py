"""Нейросетевой детектор линий DeepLSD (Pautrat и др., CVPR 2023) вместо LSD.

Сеть предсказывает поле расстояний до ближайшей линии и её направление; по ним LSD находит отрезки.
На набросках это даёт одну осевую линию на штрих вместо двух краёв и меньше обрывков от шероховатого
карандаша. Код и веса ставит proto/get_deeplsd.sh в proto/.deeplsd (в git не попадают).
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("DEEPLSD_DIR", os.path.join(HERE, ".deeplsd"))
_nets: dict = {}


def _net(weights: str, nfa: bool, filt: bool):
    key = (weights, nfa, filt)
    if key not in _nets:
        import torch

        sys.path.insert(0, os.path.join(DIR, "repo"))
        from deeplsd.models.deeplsd_inference import DeepLSD

        torch.set_num_threads(int(os.environ.get("DEEPLSD_THREADS", "1")))
        conf = {"detect_lines": True, "line_detection_params": {"merge": False, "filtering": filt, "grad_thresh": 3, "grad_nfa": nfa}}
        ck = torch.load(os.path.join(DIR, "weights", f"deeplsd_{weights}.tar"), map_location="cpu", weights_only=False)
        net = DeepLSD(conf)
        net.load_state_dict(ck["model"])
        _nets[key] = net.eval()
    return _nets[key]


def deeplsd_segments(gray: np.ndarray, weights: str = "md", nfa: bool = False, filt: bool = True, scale: float = 1.0) -> np.ndarray:
    """Отрезки N×4 (x1, y1, x2, y2), как у lsd_segments.

    filt — отбор линий по предсказанным полям (у сети по умолчанию включён; на набросках он выбрасывает
    рёбра, сходящиеся под острым углом); scale — масштаб картинки перед сетью.
    """
    import cv2
    import torch

    im = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC) if scale != 1 else gray
    with torch.no_grad():
        out = _net(weights, nfa, filt)({"image": torch.tensor(im, dtype=torch.float)[None, None] / 255.0})
    L = np.asarray(out["lines"][0], dtype=np.float64) / scale
    return L.reshape(-1, 4) if len(L) else np.zeros((0, 4))

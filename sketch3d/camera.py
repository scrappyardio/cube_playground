"""Камера-обскура: поворот, положение, фокусное расстояние в пикселях; проекция и видимость граней."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Camera:
    R: np.ndarray  # мир → камера (строки — оси камеры x вправо, y вниз, z вперёд)
    t: np.ndarray  # положение камеры в мире
    f: float  # фокусное расстояние в пикселях
    c: np.ndarray  # центр взгляда на картинке
    size: tuple  # (ширина, высота) картинки

    def to_cam(self, X: np.ndarray) -> np.ndarray:
        return (np.atleast_2d(X) - self.t) @ self.R.T

    def project(self, X: np.ndarray) -> np.ndarray:
        Y = self.to_cam(X)
        return self.c + self.f * Y[:, :2] / Y[:, 2:3]

    def vp(self, d: np.ndarray):
        """Точка схода направления d (в мире): точка на картинке или None (направление параллельно картинке)."""
        w = self.R @ d
        if abs(w[2]) < 1e-9 * np.linalg.norm(w):
            return None
        return self.c + self.f * w[:2] / w[2]

    def to_json(self) -> dict:
        return {"R": self.R.tolist(), "t": self.t.tolist(), "f": float(self.f), "c": self.c.tolist(), "size": list(self.size)}

    @staticmethod
    def from_json(d: dict) -> "Camera":
        return Camera(np.array(d["R"]), np.array(d["t"]), float(d["f"]), np.array(d["c"]), tuple(d["size"]))


def look_at(eye: np.ndarray, target: np.ndarray, up=(0.0, 1.0, 0.0), roll: float = 0.0) -> np.ndarray:
    """Поворот камеры: смотрит из eye на target, «верх» мира — up (по умолчанию ось y)."""
    z = target - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, up)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(z, (1.0, 0.0, 0.0))
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.array([x, y, z])
    if roll:
        c, s = np.cos(roll), np.sin(roll)
        R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ R
    return R


def random_rotation(rng: np.random.Generator) -> np.ndarray:
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    a, b, c, d = q
    return np.array(
        [
            [a * a + b * b - c * c - d * d, 2 * (b * c - a * d), 2 * (b * d + a * c)],
            [2 * (b * c + a * d), a * a - b * b + c * c - d * d, 2 * (c * d - a * b)],
            [2 * (b * d - a * c), 2 * (c * d + a * b), a * a - b * b - c * c + d * d],
        ]
    )


def yaw(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def face_visible(cam: Camera, centers: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """Грань видна, если её наружная нормаль смотрит на камеру."""
    return ((cam.t - centers) * normals).sum(1) > 0

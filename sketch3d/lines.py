"""Линии рисунка: LSD по картинке + склейка в осевые линии.

LSD находит края штриха (по два отрезка на линию толщиной в несколько пикселей), а в наброске — ещё и
повторные проходы карандаша и разрывы. Склеиваем почти параллельные близкие отрезки, лежащие на одной
прямой, в одну линию: так получается одна линия на одно нарисованное ребро.
"""
from __future__ import annotations

import os

import cv2
import numpy as np


UPSCALE_MIN = int(os.environ.get("SK_UPSCALE_MIN", "900"))  # картинка мельче (по большей стороне)…
UPSCALE_W = float(os.environ.get("SK_UPSCALE_W", "2.5"))  # …с линией тоньше стольких px — увеличивается


def load_gray(path: str) -> np.ndarray:
    """Картинка в оттенках серого. Маленькая с тонкой линией (скриншот, рисунок в низком разрешении: линия в 1–2 px,
    и распознавание рвёт и теряет штрихи) увеличивается в целое число раз, чтобы линия стала около 4 px. Толстую
    линию не трогаем: у кубов, вырезанных с листа (350–550 px, линия 4–8 px), увеличение сдвигало оценку. Координаты
    разбора — в увеличенной картинке; её размер — в ответе (image), и страница растягивает разметку по нему."""
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(path)
    if max(img.shape) < UPSCALE_MIN:
        w = stroke_width(ink_mask(normalize(img)))
        if 0 < w < UPSCALE_W:
            k = min(4, int(np.ceil(3.8 / w)))
            img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    return img


def normalize(img: np.ndarray) -> np.ndarray:
    """Ровный фон и тёмные линии на светлом (тёмная тема переворачивается)."""
    g = img.astype(np.float32)
    if np.median(g) < 110:
        g = 255 - g
    k = max(9, int(round(min(g.shape) / 60)) | 1)
    bg = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bg = cv2.GaussianBlur(bg, (0, 0), k / 3)
    return np.clip(g / np.maximum(bg, 1) * 255, 0, 255).astype(np.uint8)


def ink_mask(norm: np.ndarray) -> np.ndarray:
    """Маска туши: порог по Оцу на «темноте» относительно фона, с нижней границей против шума."""
    d = 255 - norm
    t, _ = cv2.threshold(d, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    t = max(t, 25)
    return (d > t).astype(np.uint8)


def stroke_width(mask: np.ndarray) -> float:
    """Толщина линии: удвоенное расстояние от осевой (скелета) до края, медиана."""
    if mask.sum() == 0:
        return 2.0
    from skimage.morphology import skeletonize

    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
    sk = skeletonize(mask > 0)
    vals = dist[sk]
    return float(max(1.0, 2 * np.median(vals))) if len(vals) else 2.0


def lsd_segments(norm: np.ndarray) -> np.ndarray:
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    seg = lsd.detect(norm)[0]
    return seg.reshape(-1, 4).astype(np.float64) if seg is not None else np.zeros((0, 4))


def merge_segments(seg: np.ndarray, width: float, ang_tol: float = 3.0, gap: float | None = None) -> list[dict]:
    """Склейка отрезков одной прямой: угол < ang_tol, поперёк ближе ~толщины, вдоль — с разрывом не больше gap."""
    if len(seg) == 0:
        return []
    perp_tol = max(3.5, 1.2 * width + 2.0)
    gap = gap if gap is not None else max(6.0, 3 * width)
    a, b = seg[:, :2], seg[:, 2:]
    d = b - a
    L = np.hypot(d[:, 0], d[:, 1])
    keep = L >= 3
    a, b, d, L = a[keep], b[keep], d[keep], L[keep]
    u = d / L[:, None]
    n = len(L)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    order = np.argsort(-L)
    mid = (a + b) / 2
    cos_tol = np.cos(np.radians(ang_tol))
    for ii in range(n):
        i = order[ii]
        # кандидаты рядом (по середине) — грубый отбор
        dm = np.hypot(*(mid - mid[i]).T)
        cand = np.where(dm < (L + L[i]) / 2 + gap)[0]
        for j in cand:
            if j == i or find(i) == find(j):
                continue
            if abs(u[i] @ u[j]) < cos_tol:
                continue
            # поперёк: концы j до прямой i и наоборот
            ni = np.array([-u[i][1], u[i][0]])
            nj = np.array([-u[j][1], u[j][0]])
            if max(abs((a[j] - a[i]) @ ni), abs((b[j] - a[i]) @ ni), abs((a[i] - a[j]) @ nj), abs((b[i] - a[j]) @ nj)) > perp_tol:
                continue
            # вдоль: перекрытие или разрыв не больше gap
            ti = sorted([0.0, L[i]])
            tj = sorted([(a[j] - a[i]) @ u[i], (b[j] - a[i]) @ u[i]])
            g = max(ti[0], tj[0]) - min(ti[1], tj[1])
            # пунктир: короткие штрихи на одной прямой склеиваются через пропуск длиной со штрих
            if g > gap and not (g <= 1.3 * min(L[i], L[j]) and abs(u[i] @ u[j]) > np.cos(np.radians(2))):
                continue
            parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for ids in groups.values():
        pts = np.vstack([a[ids], b[ids]])
        w = np.concatenate([L[ids], L[ids]])
        c = (pts * w[:, None]).sum(0) / w.sum()
        # направление — по взвешенным направлениям отрезков (ориентация без знака)
        dd = u[ids] * np.sign(u[ids] @ u[ids[0]])[:, None]
        dirv = (dd * L[ids][:, None]).sum(0)
        dirv /= np.linalg.norm(dirv)
        t = (pts - c) @ dirv
        p0, p1 = c + dirv * t.min(), c + dirv * t.max()
        nrm = np.array([-dirv[1], dirv[0]])
        rms = float(np.sqrt(np.average(((pts - c) @ nrm) ** 2, weights=w)))
        out.append({"a": p0, "b": p1, "len": float(t.max() - t.min()), "d": dirv, "rms": rms, "n": len(ids), "support": float(L[ids].sum())})
    out.sort(key=lambda l: -l["len"])
    return out


def detect_lines(path: str) -> dict:
    """Линии рисунка: тушь, отрезки LSD (OpenCV), сведённые в линии."""
    img = load_gray(path)
    norm = normalize(img)
    mask = ink_mask(norm)
    width = stroke_width(mask)
    seg = lsd_segments(norm)
    lines = merge_segments(seg, width)
    return {"img": img, "norm": norm, "mask": mask, "width": width, "segments": seg, "lines": lines}


def vp_fit(segs: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Точка схода группы отрезков (однородная, в нормированных координатах): min Σ w (l·v)²."""
    a, b = segs[:, :2], segs[:, 2:]
    l = np.cross(np.c_[a, np.ones(len(a))], np.c_[b, np.ones(len(b))])
    l /= np.linalg.norm(l[:, :2], axis=1)[:, None]
    _, _, vt = np.linalg.svd(l * np.sqrt(w)[:, None])
    return vt[-1]


def sin_to(segs: np.ndarray, v: np.ndarray) -> np.ndarray:
    a, b = segs[:, :2], segs[:, 2:]
    d = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    m = (a + b) / 2
    u = (v[:2][None, :] - m * v[2]) * np.sign(v[2] or 1)
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-12)[:, None]
    return np.abs(d[:, 0] * u[:, 1] - d[:, 1] * u[:, 0])

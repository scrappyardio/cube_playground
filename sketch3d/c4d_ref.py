"""Чтение выгрузки из Cinema 4D (sketch3d/c4d/export_view.py): камера, предмет, разметка как у синтетики.

    python -m sketch3d.c4d_ref <вид.json> [рендер.png] [out.png]   # наложить рёбра предмета на рендер

Камера Cinema 4D: ось Y вверх, смотрит вдоль своей оси Z; на картинке x вправо, y вниз:
    x = cx + f·(v1·d)/(v3·d),   y = cy − f·(v2·d)/(v3·d),   d = точка − положение камеры,
f — по горизонтальному углу обзора: f = (W/2)/tan(fov_h/2).
"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np

from .camera import Camera


def camera_of(view: dict, size: tuple | None = None) -> Camera:
    """Камера в представлении sketch3d. size — размер картинки, на которую проецируем (рендер может быть
    сохранён в другом размере с тем же соотношением сторон)."""
    W0, H0 = view["render"]["width"], view["render"]["height"]
    W, H = size or (W0, H0)
    c = view["camera"]
    m = c["mg"]
    v1, v2, v3 = (np.array(m[k], float) for k in ("v1", "v2", "v3"))
    v1, v2, v3 = v1 / np.linalg.norm(v1), v2 / np.linalg.norm(v2), v3 / np.linalg.norm(v3)
    R = np.array([v1, -v2, v3])  # строки: вправо, вниз, вперёд
    if c.get("fov_h"):
        f = (W / 2) / np.tan(c["fov_h"] / 2)
    else:
        f = c["focal_mm"] / c["aperture_mm"] * W
    # сдвиг плёнки — доля ширины кадра (обычно 0)
    cx = W / 2 + (c.get("film_offset_x") or 0.0) * W
    cy = H / 2 + (c.get("film_offset_y") or 0.0) * W
    return Camera(R, np.array(m["off"], float), float(f), np.array([cx, cy]), (W, H))


def mesh_edges(points: np.ndarray, polys: list[list[int]], tol_deg: float = 1.0):
    """Рёбра сетки без диагоналей: ребро между двумя полигонами одной плоскости — не ребро предмета."""
    def normal(p):
        q = points[p]
        n = np.zeros(3)
        for k in range(len(q)):  # формула Ньюэлла
            a, b = q[k], q[(k + 1) % len(q)]
            n += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
        return n / (np.linalg.norm(n) or 1)

    N = [normal(p) for p in polys]
    own: dict[tuple, list[int]] = {}
    for k, p in enumerate(polys):
        for a, b in zip(p, p[1:] + p[:1]):
            own.setdefault((min(a, b), max(a, b)), []).append(k)
    edges = []
    for e, fs in own.items():
        if len(fs) == 2 and abs(N[fs[0]] @ N[fs[1]]) > np.cos(np.radians(tol_deg)):
            continue
        edges.append((e[0], e[1], fs))
    return edges, N


def truth_of(view: dict, size: tuple | None = None) -> dict:
    """Разметка, как у синтетики: вершины на картинке, рёбра с видимостью, точки схода направлений рёбер."""
    cam = camera_of(view, size)
    out = {"camera": cam.to_json(), "objects": []}
    for ob in view["objects"]:
        V = np.array(ob["points"], float)
        polys = ob["polygons"]
        edges, N = mesh_edges(V, polys)
        # наружу — от середины предмета (для выпуклых предметов этого достаточно)
        c0 = V.mean(0)
        vis = []
        for p, n in zip(polys, N):
            cp = V[p].mean(0)
            n = n if (cp - c0) @ n >= 0 else -n
            vis.append(bool((cam.t - cp) @ n > 0))
        P = cam.project(V)
        dirs = []
        E = []
        for i, j, fs in edges:
            d = V[j] - V[i]
            d /= np.linalg.norm(d)
            fam = next((k for k, q in enumerate(dirs) if abs(q @ d) > np.cos(np.radians(2))), None)
            if fam is None:
                dirs.append(d)
                fam = len(dirs) - 1
            E.append({"i": int(i), "j": int(j), "visible": any(vis[f] for f in fs), "family": fam})
        vps = []
        for d in dirs:
            v = cam.vp(d)
            vps.append(None if v is None else [float(v[0]), float(v[1])])
        out["objects"].append({"name": ob.get("name", ""), "V3": V.tolist(), "P": P.tolist(), "edges": E, "vps": vps})
    return out


def align_to_render(P: np.ndarray, img: np.ndarray):
    """Совмещение проекции с картинкой рендера, если её сохранили не в размере кадра (скриншот окна, обрезка):
    масштаб и сдвиг по углам силуэта предмета на тёмном фоне. Возвращает (s, tx, ty, наибольшее расхождение, px)."""
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bg = np.median(np.r_[g[0], g[-1], g[:, 0], g[:, -1]])
    m = (np.abs(g.astype(int) - bg) > 20).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(P.astype(np.float32)).reshape(-1, 2).astype(float)
    best = None
    for eps in (0.005, 0.01, 0.02, 0.03):
        ap = cv2.approxPolyDP(c, eps * cv2.arcLength(c, True), True).reshape(-1, 2).astype(float)
        if len(ap) != len(hull):
            continue
        n = len(hull)
        A = np.c_[np.r_[hull[:, 0], hull[:, 1]], np.r_[np.ones(n), np.zeros(n)], np.r_[np.zeros(n), np.ones(n)]]
        for sh in range(n):
            for rev in (False, True):
                Q = np.roll(ap[::-1] if rev else ap, sh, axis=0)
                b = np.r_[Q[:, 0], Q[:, 1]]
                x, *_ = np.linalg.lstsq(A, b, rcond=None)
                r = (A @ x - b).reshape(2, -1).T
                e = float(np.hypot(r[:, 0], r[:, 1]).max())
                if x[0] > 0 and (best is None or e < best[3]):
                    best = (float(x[0]), float(x[1]), float(x[2]), e)
        if best:
            break
    return best


def overlay(view_path: str, img_path: str | None, out: str):
    view = json.load(open(view_path))
    if img_path:
        img = cv2.imread(img_path)
        size = (img.shape[1], img.shape[0])
    else:
        size = (view["render"]["width"], view["render"]["height"])
        img = np.full((size[1], size[0], 3), 240, np.uint8)
    tr = truth_of(view, size)
    # картинка не в размере кадра (скриншот окна): совмещаем по силуэту
    if img_path and (size[0] * view["render"]["height"] != size[1] * view["render"]["width"]):
        tr = truth_of(view)
        al = align_to_render(np.vstack([np.array(o["P"]) for o in tr["objects"]]), img)
        if al:
            s_, tx, ty, err = al
            tr["align"] = {"scale": s_, "tx": tx, "ty": ty, "max_err_px": err}
            for o in tr["objects"]:
                o["P"] = (np.array(o["P"]) * s_ + [tx, ty]).tolist()
            print(f"совмещено по силуэту: масштаб {s_:.4f}, расхождение углов до {err:.1f} px")
    for ob in tr["objects"]:
        P = np.array(ob["P"])
        for e in ob["edges"]:
            a, b = tuple(np.round(P[e["i"]]).astype(int)), tuple(np.round(P[e["j"]]).astype(int))
            if e["visible"]:
                cv2.line(img, a, b, (40, 200, 40), 2, cv2.LINE_AA)
            else:
                d = np.array(b) - np.array(a)
                L = np.linalg.norm(d)
                for t in np.arange(0, L, 14):
                    p0 = np.array(a) + d * t / L
                    p1 = np.array(a) + d * min(L, t + 8) / L
                    cv2.line(img, tuple(p0.astype(int)), tuple(p1.astype(int)), (40, 160, 230), 1, cv2.LINE_AA)
    cv2.imwrite(out, img)
    return tr


if __name__ == "__main__":
    a = sys.argv[1:]
    overlay(a[0], a[1] if len(a) > 1 and a[1].endswith(".png") else None, a[-1] if a[-1].endswith(".png") and len(a) > 2 else "c4d_overlay.png")

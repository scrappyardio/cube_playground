"""Проверка на настоящих набросках: коробки-построения дизайнеров из OpenSketch (Gryaditskaya и др., 2019, CC0).

Дизайнеры начинают набросок с коробки-построения и лучей к точкам схода; в OpenSketch штрихи размечены по типам
(7 — построения, 8 — линии к точкам схода), а камера каждого наброска восстановлена по 3D-модели. Берутся только
эти штрихи (рисунок коробки от руки, как у учащегося), рисуются в PNG и разбираются как «коробка».

Ответ — настоящая камера: для каждой найденной линии — на сколько градусов она отходит от направления на настоящую
точку схода ближайшей оси («настоящее отклонение»). Считается:
- точки схода: насколько направление на точку схода модели отличается от настоящего (по линиям рисунка);
- отмеченные неверными линии — их настоящее отклонение (верно ли отмечены);
- неотмеченные линии с большим настоящим отклонением (пропуски).
Линии, которые ни к одной оси не ближе 15° (диагонали, разметка), не считаются.

    python -I sketch3d/opensketch_box.py <папка OpenSketch> <папка для png и итогов> [--n 40] [--kind concept]
"""
from __future__ import annotations

import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

XY = re.compile(r"'x': ([-+0-9.eE]+), 'y': ([-+0-9.eE]+)")
LABELS = (7, 8)  # построения, линии к точкам схода
AXIS_MAX = 15.0  # линия не ближе стольких градусов ни к одной оси — не ребро коробки


def strokes(js):
    out = []
    for s in js["strokes"]:
        if str(s.get("is_removed")) == "True":
            continue
        # точки бывают списком словарей, строкой или списком строк (иногда с nan) — взять x и y из текста
        xy = XY.findall(str(s["points"]))
        out.append(np.array([[float(a), float(b)] for a, b in xy], float).reshape(-1, 2))
    return out


def straight(s, W):
    """Штрих — прямой: длиннее 5% холста и отходит от своей хорды не больше чем на 1,5% её длины."""
    a, b = s[0], s[-1]
    L = float(np.linalg.norm(b - a))
    if L < 0.05 * W:
        return False
    u = (b - a) / L
    dev = np.abs((s - a) @ np.array([-u[1], u[0]]))
    return float(dev.max()) <= 0.015 * L


def gt_vps(cam, W):
    """Настоящие точки схода трёх осей предмета в однородных координатах картинки (x вправо, y вниз)."""
    M = np.array(cam["mvMatrix"])
    f, u, v = cam["f"], cam["u"], cam["v"]
    out = []
    for a in range(3):
        d = np.eye(3)[a] @ M[:3, :3]  # направление оси в координатах камеры (OpenGL: взгляд по −z, y вверх)
        # x = f·dx/(−dz) + u, y = f·dy/(−dz) + v; пиксели: px = (x+1)/2·W, py = (1−y)/2·W
        h = np.array([(f * d[0] + u * (-d[2]) + (-d[2])) * W / 2, ((-(f * d[1] + v * (-d[2]))) + (-d[2])) * W / 2, -d[2]])
        out.append(h)
    return out


def ang_to(h, m, d):
    v = h[:2] - m * h[2]
    c = abs(v @ d) / (np.linalg.norm(v) * np.linalg.norm(d) + 1e-12)
    return float(np.degrees(np.arccos(min(1.0, c))))


def own_vps(drawn, G, size):
    """Для каждой оси — точка схода, в которую лучше всего сходятся линии этой оси (по настоящей камере);
    взвешенный МНК по однородным прямым с устойчивым перевзвешиванием (Коши)."""
    lines = {0: [], 1: [], 2: []}
    for a, b in drawn:
        a, b = np.array(a), np.array(b)
        d = b - a
        if np.linalg.norm(d) < 0.05 * size:
            continue
        m = (a + b) / 2
        g = [ang_to(h, m, d) for h in G]
        ax = int(np.argmin(g))
        if g[ax] <= AXIS_MAX:
            lines[ax].append((a, b))
    out = []
    for ax in range(3):
        L = lines[ax]
        if len(L) < 3:
            out.append(None)
            continue
        c = np.mean([(a + b) / 2 for a, b in L], axis=0)
        sc = size
        H = []
        for a, b in L:
            h = np.cross(np.r_[(a - c) / sc, 1], np.r_[(b - c) / sc, 1])
            H.append(h / np.linalg.norm(h[:2]))
        H = np.array(H)
        w = np.array([np.linalg.norm(b - a) for a, b in L])
        v = None
        for _ in range(5):
            M = (H * w[:, None]).T @ H
            v = np.linalg.eigh(M)[1][:, 0]
            res = np.abs(H @ v) / (np.linalg.norm(v[:2]) * 0 + 1)
            sres = np.median(res) + 1e-9
            w = np.array([np.linalg.norm(b - a) for a, b in L]) / (1 + (res / (2 * sres)) ** 2)
        # обратно в пиксели: v = (x', y', w) в координатах (p − c)/sc
        out.append(np.r_[v[0] * sc + c[0] * v[2], v[1] * sc + c[1] * v[2], v[2]])
    return out


def vp_only(D):
    """Три точки схода по всем линиям (однородные координаты) или None."""
    from sketch3d import anchor, core
    from scipy.spatial.transform import Rotation

    fr = core.frames(D, top=6)
    if not fr:
        return None
    idx = [k for k, l in enumerate(D.lines) if l["len"] >= 0.05 * D.size]
    starts = [np.r_[Rotation.from_matrix(R).as_rotvec(), np.log(f), p] for _, R, f, p in fr]
    g, _ = anchor.fit_directions(D, idx, starts)
    R = Rotation.from_rotvec(g[0:3]).as_matrix()
    f, p = np.exp(g[3]), g[4:6]
    return [np.r_[f * R[0, a] + p[0] * R[2, a], f * R[1, a] + p[1] * R[2, a], R[2, a]] for a in range(3)]


def model_vps(r):

    R, f, p = np.array(r["R"]), r["f"], np.array(r["p"])
    return [np.r_[f * R[0, a] + p[0] * R[2, a], f * R[1, a] + p[1] * R[2, a], R[2, a]] for a in range(3)]


def one(args):
    root, out, who, obj, kind = args
    from sketch3d import core

    js = json.load(open(f"{root}/sketches_json_first_viewpoint/sketches_json_first_viewpoint/{who}/{obj}/view1_{kind}.json"))
    lab = json.load(open(f"{root}/sketches_labeling_first_viewpoint/sketches_labeling_first_viewpoint/{who}/{obj}/strokes_lines_types_view1_{kind}.json"))["strokes_line_types"]
    camf = f"{root}/camera_parameters/camera_parameters/{who}_{obj}_view1_camparam.json"
    if not os.path.exists(camf):
        return None
    cam = json.load(open(camf))["restricted"]
    W = int(js["canvas"]["width"])
    S = strokes(js)
    if len(S) != len(lab):
        return {"name": f"{who}_{obj}", "skip": f"штрихов {len(S)}, меток {len(lab)}"}
    # только прямые штрихи: в построениях много эллипсов и дуг (основания цилиндров), они не рёбра коробки
    sel = [s for s, l in zip(S, lab) if l in LABELS and len(s) >= 2 and straight(s, W)]
    if len(sel) < 6:
        return {"name": f"{who}_{obj}", "skip": f"построений {len(sel)}"}
    img = np.full((W, W), 255, np.uint8)
    for s in sel:
        cv2.polylines(img, [np.round(s).astype(np.int32)], False, 30, 2, cv2.LINE_AA)
    png = f"{out}/{who}_{obj}_{kind}.png"
    cv2.imwrite(png, img)
    r = core.analyze(png, intent="box")
    if "objects" in r:  # несколько предметов на листе — берётся самый большой
        r = max(r["objects"], key=lambda o: len(o.get("drawn", [])))
    if "R" not in r:
        return {"name": f"{who}_{obj}", "skip": "нет разбора"}
    G = gt_vps(cam, W)
    Mv = model_vps(r)
    # уровень ниже коробки: три точки схода по всем линиям рисунка (лучшие тройки направлений, затем подгонка
    # направлений с мягкой невязкой) — без углов и рёбер
    Dl = core.load(png)
    Vd = vp_only(Dl)
    rv = core.analyze(png, intent="vps")
    if "objects" in rv:
        rv = max(rv["objects"], key=lambda o: len(o.get("drawn", [])))
    vbad = {b["line"] for b in rv.get("bad", [])}
    # «свои» точки схода дизайнера: для каждой оси — точка, в которую лучше всего сходятся его линии этой оси
    # (ось линии — по настоящей камере); отклонение от неё — несогласованность рисунка, а не разница с камерой
    Own = own_vps(r["drawn"], G, r["size"])
    bad = {b["line"] for b in r.get("bad", [])}
    guides = set(r.get("guides", []))
    rows = []
    for k, (a, b) in enumerate(r["drawn"]):
        a, b = np.array(a), np.array(b)
        m, d = (a + b) / 2, b - a
        if np.linalg.norm(d) < 0.05 * r["size"]:
            continue
        g = [ang_to(h, m, d) for h in G]
        ax = int(np.argmin(g))
        if g[ax] > AXIS_MAX:
            continue
        mm = [ang_to(h, m, d) for h in Mv]
        # направление на точку схода модели для той же оси (ось модели — ближайшая к линии) против настоящего
        mv = Mv[int(np.argmin(mm))]
        vdir = mv[:2] - m * mv[2]
        gdir = G[ax][:2] - m * G[ax][2]
        vp_err = float(np.degrees(np.arccos(min(1.0, abs(vdir @ gdir) / (np.linalg.norm(vdir) * np.linalg.norm(gdir) + 1e-12)))))
        vd = [ang_to(h, m, d) for h in Vd] if Vd else [0.0]
        hv = Vd[int(np.argmin(vd))] if Vd else None
        vp_err2 = float(np.degrees(np.arccos(min(1.0, abs((hv[:2] - m * hv[2]) @ gdir) / (np.linalg.norm(hv[:2] - m * hv[2]) * np.linalg.norm(gdir) + 1e-12))))) if Vd else 99.0
        own = ang_to(Own[ax], m, d) if Own[ax] is not None else g[ax]
        rows.append({"line": k, "own_dev": own, "gt_dev": g[ax], "vp_err": vp_err, "bad": k in bad, "guide": k in guides, "len": float(np.linalg.norm(d) / r["size"]),
                     "vp_dev": min(vd), "vp_err2": vp_err2, "vps_bad": k in vbad})
    return {"name": f"{who}_{obj}", "rows": rows, "n_bad": len(bad), "kind": r.get("kind")}


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def main(argv):
    root, out = argv[0], argv[1]
    n = int(argv[argv.index("--n") + 1]) if "--n" in argv else 10**9
    kind = argv[argv.index("--kind") + 1] if "--kind" in argv else "concept"
    os.makedirs(out, exist_ok=True)
    base = f"{root}/sketches_labeling_first_viewpoint/sketches_labeling_first_viewpoint"
    jobs = sorted((root, out, w, o, kind) for w in os.listdir(base) for o in os.listdir(f"{base}/{w}"))[:n]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = [r for r in ex.map(one, jobs) if r]
    json.dump(res, open(f"{out}/result_{kind}.json", "w"), indent=1)
    ok = [r for r in res if "rows" in r]
    print(f"наброски: {len(res)}, разобрано {len(ok)}; пропущены: {[(r['name'], r['skip']) for r in res if 'skip' in r][:8]}")
    rows = [x for r in ok for x in r["rows"]]
    vp = np.array([x["vp_err"] for x in rows])
    gd = np.array([x["gt_dev"] for x in rows])
    print(f"линий (у осей): {len(rows)}; настоящее отклонение линий: медиана {np.median(gd):.1f}°, 90% — до {np.percentile(gd, 90):.1f}°")
    print(f"точки схода модели против настоящих (по линиям): медиана {np.median(vp):.1f}°, 75% — до {np.percentile(vp, 75):.1f}°")
    per = [np.median([x["vp_err"] for x in r["rows"]]) for r in ok if r["rows"]]
    print(f"наброски, где модель угадала перспективу (медиана по линиям до 2°): {sum(p <= 2 for p in per)} из {len(per)}")
    B = [x for x in rows if x["bad"]]
    U = [x for x in rows if not x["bad"] and not x["guide"]]
    for th in (2.0, 3.0, 5.0):
        print(f"  порог {th}°: отмечено линий {len(B)}, из них правда отходят больше порога {sum(x['gt_dev'] > th for x in B)}; "
              f"не отмечено и отходят больше порога {sum(x['gt_dev'] > th for x in U)} из {len(U)}")
    print(f"наброски с тревогой: {sum(1 for r in ok if r['n_bad'])} из {len(ok)}")
    v2 = np.array([x["vp_err2"] for x in rows])
    per2 = [np.median([x["vp_err2"] for x in r["rows"]]) for r in ok if r["rows"]]
    print(f"только точки схода (без коробки): против настоящих медиана {np.median(v2):.1f}°, 75% — до {np.percentile(v2, 75):.1f}°; "
          f"угадана перспектива (до 2°) на {sum(p <= 2 for p in per2)} из {len(per2)}")
    for th in (2.0, 3.0, 5.0):
        fl = [x for x in rows if x["vp_dev"] > th]
        nf = [x for x in rows if x["vp_dev"] <= th]
        print(f"  линия мимо своей точки схода больше {th}°: отмечено {len(fl)}, из них правда мимо настоящей больше {th}° — "
              f"{sum(x['gt_dev'] > th for x in fl)}; не отмечено, но правда мимо — {sum(x['gt_dev'] > th for x in nf)} из {len(nf)}")
    print(f"связь отклонений (Спирмен): {spearman([x['vp_dev'] for x in rows], [x['gt_dev'] for x in rows]):.2f}")
    od = np.array([x["own_dev"] for x in rows])
    print(f"несогласованность линий с «своими» точками схода дизайнера: медиана {np.median(od):.1f}°, 90% — до {np.percentile(od, 90):.1f}°")
    for th in (2.0, 3.0, 5.0):
        for name, key in (("коробка", "bad"), ("только точки схода", None)):
            fl = [x for x in rows if (x["bad"] if key else x["vp_dev"] > th)]
            nf = [x for x in rows if not (x["bad"] if key else x["vp_dev"] > th)]
            tp = sum(x["own_dev"] > th for x in fl)
            fn = sum(x["own_dev"] > th for x in nf)
            print(f"  {name}, порог {th}°: отмечено {len(fl)}, из них правда несогласованы {tp} ({100 * tp / max(len(fl), 1):.0f}%); "
                  f"найдено {tp} из {tp + fn} несогласованных ({100 * tp / max(tp + fn, 1):.0f}%)")
    print(f"связь с несогласованностью (Спирмен): только точки схода {spearman([x['vp_dev'] for x in rows], od):.2f}")
    fl = [x for x in rows if x["vps_bad"]]
    nf = [x for x in rows if not x["vps_bad"]]
    for th in (2.0, 3.0, 5.0):
        tp = sum(x["own_dev"] > th for x in fl)
        fn = sum(x["own_dev"] > th for x in nf)
        print(f"  режим «только точки схода» (как в приложении), несогласованность больше {th}°: отмечено {len(fl)}, верно {tp} "
              f"({100 * tp / max(len(fl), 1):.0f}%); найдено {tp} из {tp + fn} ({100 * tp / max(tp + fn, 1):.0f}%)")
    print(f"  наброски с тревогой (режим): {sum(1 for r in ok if any(x['vps_bad'] for x in r['rows']))} из {len(ok)}")


if __name__ == "__main__":
    main(sys.argv[1:])

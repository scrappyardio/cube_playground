"""Универсальная проверка перспективы по точкам схода — без угадывания формы предмета.

Сцена: одна камера (поворот, фокус, центр взгляда), значит один горизонт и одна точка схода вертикалей. Предметы могут
стоять повёрнутыми вокруг вертикали (коробка под углом к стене) — у каждого положения своя пара точек схода, обе на
общем горизонте. Каждая прямая рисунка должна идти в одну из этих точек схода; мимо больше допуска — ошибка. Лучи к
точкам схода, горизонт и прочие построения — такие же прямые, отдельно их узнавать не нужно.

Порядок: лучшая тройка перпендикулярных направлений (core.frames, anchor.fit_directions) → вертикаль — то направление,
что ближе всего к вертикали на картинке → пока остаются линии, не идущие ни в одну точку схода, — новое положение:
поворот вокруг вертикали, при котором его пара точек схода забирает больше всего длины этих линий → совместное
уточнение всех параметров по направлениям линий.

    python -m sketch3d.scene рисунок.png
"""
from __future__ import annotations

import os
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MAX_GROUPS = int(os.environ.get("SK_SCENE_GROUPS", "3"))  # положений предметов (поворотов вокруг вертикали)
GROUP_DEG = 3.0  # линия забрана новым положением, если идёт в его точку схода не хуже стольких градусов
GROUP_MIN = 0.06  # новое положение должно забрать хотя бы такую долю длины линий
GROUP_TRY = 3  # поворотов-кандидатов, уточняемых целиком
GROUP_CORNERS = 2  # …и у него хотя бы столько углов (линии двух его направлений сходятся концами)
GROUP_CORNER_TOL = 0.03  # концы ближе такой доли размера рисунка
GROUP_PER = 2  # …и в каждую из двух его точек схода идут хотя бы столько линий
GROUP_SEP = 8.0
GROUP_GAIN = float(os.environ.get("SK_SCENE_GAIN", "0.25"))  # новое положение снижает невязку хотя бы на такую долю
CAP_DEG = 10.0  # в невязке отклонение линии ограничено (линия не по осям не тянет выбор)  # и быть повёрнутым от уже найденных хотя бы на столько градусов
MIN_LEN = 0.05  # линии короче (доля размера) в подгонке не участвуют
SEP_DEG = float(os.environ.get("SK_SCENE_SEP", "30"))  # линии трёх направлений в среднем расходятся хотя бы на столько…
SEP_COST = 1.2  # …если такая тройка объясняет линии не хуже стольких раз от лучшей


def _vp(d, f, p):
    """Точка схода направления d (координаты камеры), однородная."""
    return np.r_[f * d[0] + p[0] * d[2], f * d[1] + p[1] * d[2], d[2]]


def _dev(h, m, u) -> float:
    """Угол между линией (середина m, направление u) и направлением из её середины на точку схода h, градусы."""
    v = h[:2] - m * h[2]
    return float(np.degrees(np.arccos(min(1.0, abs(v @ u) / (np.linalg.norm(v) * np.linalg.norm(u) + 1e-12)))))


def _rot_about(axis: int, ang: float) -> np.ndarray:
    v = np.zeros(3)
    v[axis] = ang
    return Rotation.from_rotvec(v).as_matrix()


class Scene:
    """Параметры: поворот камеры (3), log f, центр взгляда (2), повороты положений 2… вокруг вертикали (радианы)."""

    def __init__(self, g, up: int):
        self.g = np.asarray(g, float)
        self.up = up
        self.hz = [a for a in range(3) if a != up]

    def unpack(self, x):
        R = Rotation.from_rotvec(x[0:3]).as_matrix()
        return R, float(np.exp(x[3])), x[4:6], np.r_[0.0, x[6:]]

    def vps(self, x):
        """Точки схода: вертикаль, затем по паре на каждое положение. И для каждой — (ось-цвет 0–2, положение)."""
        R, f, p, psi = self.unpack(x)
        H, meta = [_vp(R[:, self.up], f, p)], [(self.up, -1)]
        for k, s in enumerate(psi):
            Rk = R @ _rot_about(self.up, s)
            for a in self.hz:
                H.append(_vp(Rk[:, a], f, p))
                meta.append((a, k))
        return H, meta


def _residuals(S: Scene, x, lines, size, p0):
    H, _ = S.vps(x)
    r = []
    for l in lines:
        m, u = (l["a"] + l["b"]) / 2, l["b"] - l["a"]
        dv = min(_dev(h, m, u) for h in H)
        r.append(np.sin(np.radians(dv)) * l["len"] / (0.01 * size))
    f = np.exp(x[3])
    pri = [0.3 * (x[4] - p0[0]) / size, 0.3 * (x[5] - p0[1]) / size, 0.5 * np.log(f / (1.5 * size))]
    return np.r_[r, pri]


def _refine(S: Scene, x, lines, size, p0, nfev=150):
    lo = np.r_[-np.inf, -np.inf, -np.inf, np.log(50.0), -np.inf, -np.inf, [-np.pi / 2] * (len(x) - 6)]
    hi = np.r_[np.inf, np.inf, np.inf, np.log(1e6), np.inf, np.inf, [np.pi / 2] * (len(x) - 6)]
    res = least_squares(lambda z: _residuals(S, z, lines, size, p0), np.clip(x, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), loss="soft_l1", max_nfev=nfev)
    return res.x


def _separated(g, lines) -> float:
    """Наименьший угол между средними направлениями линий трёх осей на картинке (линия — к ближайшей точке схода),
    градусы; 90, если у оси меньше двух линий."""
    R, f, p = Rotation.from_rotvec(g[0:3]).as_matrix(), float(np.exp(g[3])), g[4:6]
    H = [_vp(R[:, a], f, p) for a in range(3)]
    acc = [np.zeros((2, 2)) for _ in range(3)]
    n = [0, 0, 0]
    for l in lines:
        m, u = (l["a"] + l["b"]) / 2, l["b"] - l["a"]
        j = int(np.argmin([_dev(h, m, u) for h in H]))
        e = u / (np.linalg.norm(u) + 1e-12)
        acc[j] += l["len"] * np.outer(e, e)  # направление без знака: главный вектор суммы e·eᵀ
        n[j] += 1
    dirs = [np.linalg.eigh(acc[j])[1][:, -1] if n[j] >= 2 else None for j in range(3)]
    angs = [float(np.degrees(np.arccos(min(1.0, abs(dirs[i] @ dirs[j]))))) for i in range(3) for j in range(i + 1, 3) if dirs[i] is not None and dirs[j] is not None]
    return min(angs) if angs else 90.0


def _corners(A, B, tol) -> int:
    """Сколько пар «линия из A — линия из B» сходятся концами (ближе tol): углы предмета."""
    n = 0
    for a in A:
        for b in B:
            if min(np.linalg.norm(p - q) for p in (a["a"], a["b"]) for q in (b["a"], b["b"])) <= tol:
                n += 1
    return n


def fit_scene(D) -> dict | None:
    """Камера и положения предметов по направлениям линий рисунка D. None, если направлений не найти."""
    from sketch3d import anchor, core

    lines = [l for l in D.lines if l["len"] >= MIN_LEN * D.size]
    if len(lines) < 4:
        return None
    fr = core.frames(D, top=6)
    if not fr:
        return None
    idx = [k for k, l in enumerate(D.lines) if l["len"] >= MIN_LEN * D.size]
    starts = [np.r_[Rotation.from_matrix(R).as_rotvec(), np.log(f), p] for _, R, f, p in fr]
    # каждое начало — отдельно. Тройка, где линии двух направлений в среднем почти параллельны (ближе SEP_DEG), —
    # подозрительная: подгонка делит вертикали на «два направления», а редкие рёбра вглубь объявляет ошибками. Такая
    # уступает разнесённой, если та объясняет линии почти так же (не хуже SEP_COST раз); иначе — как есть (у куба почти
    # в лоб сбоку от точки схода рёбра вглубь и правда почти горизонтальны)
    fits = []
    for st in starts:
        g, _ = anchor.fit_directions(D, idx, [st])
        fits.append((float(np.sum(anchor._dir_residuals(D, g, idx, D.center)[:-3] ** 2)), _separated(g, lines), g))
    c0, s0, g = min(fits, key=lambda q: q[0])
    if s0 < SEP_DEG:
        alt = [q for q in fits if q[1] >= SEP_DEG and q[0] <= SEP_COST * c0]
        if alt:
            g = min(alt, key=lambda q: q[0])[2]
    R, f, p = Rotation.from_rotvec(g[0:3]).as_matrix(), float(np.exp(g[3])), g[4:6]
    # вертикаль: направление, чьи линии у середины рисунка ближе всего к вертикали на картинке
    c = D.center
    tilt = []
    for a in range(3):
        h = _vp(R[:, a], f, p)
        v = h[:2] - c * h[2]
        tilt.append(abs(v[0]) / (np.linalg.norm(v) + 1e-12))
    up = int(np.argmin(tilt))
    S = Scene(g, up)
    x = np.array(g, float)
    tot = sum(l["len"] for l in lines)
    W = np.array([l["len"] for l in lines])
    mids = [((l["a"] + l["b"]) / 2, l["b"] - l["a"]) for l in lines]

    def devs(H):
        return np.array([[_dev(h, m, u) for h in H] for m, u in mids])

    def cost(dv):
        return float(np.sum(W * np.minimum(dv.min(1), CAP_DEG) ** 2))

    for _ in range(MAX_GROUPS - 1):
        H, _m = S.vps(x)
        d0 = devs(H)
        c0 = cost(d0)
        Rc, fc, pc, psi = S.unpack(x)
        cands = []
        for deg in np.arange(-44.0, 45.0, 1.0):
            s_ = np.radians(deg)
            if any(abs(((np.degrees(s_ - q) + 45) % 90) - 45) < GROUP_SEP for q in psi):
                continue  # поворот на 90° — то же положение с переназванными осями
            Rk = Rc @ _rot_about(up, s_)
            dn = devs([_vp(Rk[:, a_], fc, pc) for a_ in S.hz])
            # каждая линия — к ближайшей точке схода из старых и новых; новое положение забирает линии, которые ему ближе
            cands.append((cost(np.c_[d0, dn]), s_))
        cands.sort()
        top = []
        for c, s_ in cands:  # несколько лучших непохожих поворотов: объектив по первому предмету неточен, лучший на сетке —
            if c <= (1 - GROUP_GAIN) * c0 and all(abs(((np.degrees(s_ - t) + 45) % 90) - 45) >= GROUP_SEP for _, t in top):
                top.append((c, s_))  # не всегда верный (бывает не тот знак поворота)
            if len(top) >= GROUP_TRY:
                break
        best = None
        for _, s_ in top:
            # уточнить всё вместе с новым положением — и только потом проверить опору: повёрнутый предмет нарисован линиями
            # обоих своих горизонтальных направлений, в каждую из двух его точек схода — хотя бы GROUP_PER линии, и
            # забирает он хотя бы GROUP_MIN длины (иначе положение набирается из неверных линий и прячет их ошибки)
            xn = _refine(S, np.r_[x, s_], lines, D.size, D.center)
            Hn, meta = S.vps(xn)
            dn = devs(Hn)
            own = [j for j, (_, k) in enumerate(meta) if k == len(xn) - 6]
            mine = np.isin(dn.argmin(1), own) & (dn.min(1) <= GROUP_DEG)
            per = [int(np.sum(dn[:, j] <= GROUP_DEG)) for j in own]
            cn = cost(dn)
            # и это предмет, а не россыпь неточных линий: линии двух его направлений сходятся в углы (концы рядом)
            fam = [[lines[i] for i in np.where(mine & (dn.argmin(1) == j))[0]] for j in own]
            corners = _corners(fam[0], fam[1], GROUP_CORNER_TOL * D.size)
            if (min(per) >= GROUP_PER and float(W[mine].sum()) >= GROUP_MIN * W.sum() and cn <= (1 - GROUP_GAIN) * c0
                    and corners >= GROUP_CORNERS):
                if best is None or cn < best[0]:
                    best = (cn, xn)
        if best is None:
            break
        x = best[1]
    if len(x) > 6:
        x = _refine(S, x, lines, D.size, D.center)
    H, meta = S.vps(x)
    return {"x": x, "vps": H, "meta": meta, "up": up, "groups": [0.0] + [float(np.degrees(v)) for v in x[6:]]}


if __name__ == "__main__":
    from sketch3d import core

    D = core.load(sys.argv[1])
    sc = fit_scene(D)
    print("положений:", len(sc["groups"]), "повороты:", [round(v, 1) for v in sc["groups"]])

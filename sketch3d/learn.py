"""Своя нейросеть: где на рисунке коробки ошибка перспективы. Учится на синтетике (рисунков с известным ответом
можно сделать сколько угодно) и подсказывает подозрительные места; решает и объясняет по-прежнему геометрия.

Данные: коробки и кубы (synth.make) без ошибки, со сдвинутым углом или повёрнутым ребром; аккуратные, грубые
(rough.py) и с построениями (guides.py); кадр по туши, 160×160. Ответ — карта «неверная тушь»: повёрнутое ребро
или рёбра, сходящиеся в сдвинутом угле.

    python -m sketch3d.learn gen <папка> --n 24000 [--seed 1]
    python -m sketch3d.learn train <папка> <модель.pt> [--epochs 12]
    python -m sketch3d.learn eval <папка> <модель.pt>
"""
from __future__ import annotations

import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

S = 160  # сторона кадра


def crop_box(img, margin=0.08):
    """Квадратный кадр по туши (с полями)."""
    ys, xs = np.where(img < 0.8 * np.median(img))
    if len(xs) < 20:
        return None
    # по основной массе туши: редкие дальние точки (лучи к точкам схода) не раздувают кадр
    x0, x1 = np.percentile(xs, [2, 98])
    y0, y1 = np.percentile(ys, [2, 98])
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    half = max(x1 - x0, y1 - y0) / 2 * (1 + margin) + 4
    return c, half


def to_frame(img, box, interp=cv2.INTER_AREA, thicken=True):
    c, half = box
    if thicken:  # бумага — белая (у аккуратных рисунков фон серый)
        img = np.clip(img.astype(np.float32) * 255.0 / max(float(np.median(img)), 1.0), 0, 255).astype(np.uint8)
    M = np.array([[S / (2 * half), 0, S / 2 - c[0] * S / (2 * half)], [0, S / (2 * half), S / 2 - c[1] * S / (2 * half)]])
    if thicken:  # линии тоньше пикселя после уменьшения — сначала утолщить тушь
        k = max(1, int(round(half / S)))
        img = cv2.erode(img, np.ones((k, k), np.uint8))
    return cv2.warpAffine(img, M, (S, S), flags=interp, borderValue=255)


def wrong_mask(tr, shape):
    """Карта «неверная тушь» в размере исходного рисунка."""
    m = np.zeros(shape, np.uint8)
    P = np.array(tr["P"], float)
    e = tr["error"]
    w = 9
    if e["type"] == "corner":
        v = e["vertex"]
        for ed in tr["edges"]:
            if v in (ed["i"], ed["j"]) and (ed["visible"] or tr["hidden_style"] != "omit"):
                o = ed["j"] if ed["i"] == v else ed["i"]
                # ближняя к сдвинутому углу половина ребра — там расхождение больше
                a, b = P[v], P[v] + (P[o] - P[v]) * 0.6
                cv2.line(m, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), 255, w, cv2.LINE_AA)
    elif e["type"] == "edge":
        ed = tr["edges"][e["edge"]]
        piv = e["pivot"]
        oth = ed["j"] if piv == ed["i"] else ed["i"]
        ang = np.radians(e["angle"])
        d = P[oth] - P[piv]
        bent = P[piv] + np.array([np.cos(ang) * d[0] - np.sin(ang) * d[1], np.sin(ang) * d[0] + np.cos(ang) * d[1]])
        cv2.line(m, tuple(np.round(P[piv]).astype(int)), tuple(np.round(bent).astype(int)), 255, w, cv2.LINE_AA)
    return m


def sample(seed):
    from sketch3d import guides as G
    from sketch3d import rough as Rg
    from sketch3d import synth

    rng = np.random.default_rng(seed)
    for _ in range(20):
        kind = "cube" if rng.random() < 0.5 else "box"
        err = rng.choice(["none", "corner", "edge"], p=[0.34, 0.33, 0.33])
        s = synth.make(rng, kind, str(err))
        if s is not None:
            break
    else:
        return None
    tr = s["truth"]
    img = s["img"]
    style = rng.choice(["clean", "rough"], p=[0.45, 0.55])
    if style == "rough":
        img = Rg.rough(tr, img.shape, rng)
    if rng.random() < 0.25:
        img = G.guides(img.copy(), tr, rng)
    box = crop_box(img)
    if box is None:
        return None
    x = to_frame(img, box)
    y = to_frame(255 - wrong_mask(tr, img.shape), box, cv2.INTER_LINEAR, thicken=False)
    y = 255 - y
    return x, y, tr["error"]["type"]


def gen(out, n, seed=1):
    from concurrent.futures import ProcessPoolExecutor

    os.makedirs(out, exist_ok=True)
    X, Y, T = [], [], []
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for r in ex.map(sample, range(seed * 10**6, seed * 10**6 + n), chunksize=64):
            if r is None:
                continue
            X.append(r[0])
            Y.append(r[1])
            T.append(r[2])
    np.savez_compressed(f"{out}/data_{seed}.npz", x=np.array(X, np.uint8), y=np.array(Y, np.uint8), t=np.array(T))
    print(len(X), "примеров →", out, {k: T.count(k) for k in set(T)})


# ---------- сеть ----------
def net():
    import torch
    import torch.nn as nn

    def block(i, o):
        return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(inplace=True), nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(inplace=True))

    class UNet(nn.Module):
        def __init__(self, c=(12, 24, 48, 64, 96)):
            super().__init__()
            # пять уровней: нижний (10×10) видит весь кадр — согласованность перспективы — свойство всего рисунка;
            # на входе ещё координаты пикселя (геометрическая задача)
            self.d = nn.ModuleList([block(3, c[0])] + [block(c[k], c[k + 1]) for k in range(len(c) - 1)])
            self.u = nn.ModuleList([nn.ConvTranspose2d(c[k + 1], c[k], 2, stride=2) for k in range(len(c) - 1)])
            self.ub = nn.ModuleList([block(2 * c[k], c[k]) for k in range(len(c) - 1)])
            self.out = nn.Conv2d(c[0], 1, 1)
            self.pool = nn.MaxPool2d(2)

        def forward(self, x):
            n, _, h, w = x.shape
            yy = torch.linspace(-1, 1, h).view(1, 1, h, 1).expand(n, 1, h, w)
            xx = torch.linspace(-1, 1, w).view(1, 1, 1, w).expand(n, 1, h, w)
            x = torch.cat([x, xx, yy], 1)
            sk = []
            for k, b in enumerate(self.d):
                x = b(x if k == 0 else self.pool(x))
                sk.append(x)
            for k in reversed(range(len(self.u))):
                x = self.ub[k](torch.cat([self.u[k](x), sk[k]], 1))
            return self.out(x)

    return UNet()


def load_data(folder):
    xs, ys, ts = [], [], []
    for f in sorted(os.listdir(folder)):
        if f.startswith("data_") and f.endswith(".npz"):
            d = np.load(f"{folder}/{f}")
            xs.append(d["x"])
            ys.append(d["y"])
            ts.append(d["t"])
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ts)


def prep(x):
    import torch

    return torch.from_numpy((255 - x.astype(np.float32)) / 255.0)[:, None]  # тушь — 1, бумага — 0


def train(folder, model_path, epochs=12, bs=32, val=1500):
    import torch
    import torch.nn.functional as F

    torch.set_num_threads(os.cpu_count())
    X, Y, T = load_data(folder)
    n = len(X)
    Xv, Yv, Tv = X[-val:], Y[-val:], T[-val:]
    X, Y, T = X[:-val], Y[:-val], T[:-val]
    m = net()
    opt = torch.optim.AdamW(m.parameters(), lr=2e-3, weight_decay=1e-4)
    steps = epochs * (len(X) // bs)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3, total_steps=steps)
    pw = torch.tensor(8.0)
    t0 = time.time()
    step = 0
    for ep in range(epochs):
        m.train()
        perm = np.random.default_rng(ep).permutation(len(X))
        tot = 0.0
        for b in range(len(X) // bs):
            idx = perm[b * bs : (b + 1) * bs]
            xb, yb = prep(X[idx]), torch.from_numpy(Y[idx].astype(np.float32) / 255.0)[:, None]
            if np.random.rand() < 0.5:  # зеркало — та же перспектива
                xb, yb = xb.flip(3), yb.flip(3)
            lo = m(xb)
            loss = F.binary_cross_entropy_with_logits(lo, yb, pos_weight=pw)
            # и «есть ли ошибка» по рисунку целиком: самое уверенное место карты
            has = (yb.flatten(1).max(1)[0] > 0.5).float()
            loss = loss + 0.3 * F.binary_cross_entropy_with_logits(torch.logsumexp(lo.flatten(1), 1) - np.log(S * S) + 6.0, has)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            step += 1
            tot += float(loss.detach())
        acc = evaluate(m, Xv, Yv, Tv, quiet=True)
        print(f"эпоха {ep + 1}/{epochs}: потеря {tot / (len(X) // bs):.4f}; проверка: {acc}; {time.time() - t0:.0f} с", flush=True)
        torch.save(m.state_dict(), model_path)
    print("обучено на", len(X), "примерах из", n)


def predict(m, x):
    import torch

    m.eval()
    with torch.no_grad():
        out = []
        for i in range(0, len(x), 64):
            out.append(torch.sigmoid(m(prep(x[i : i + 64]))).numpy()[:, 0])
    return np.concatenate(out)


def score(hm):
    """Уверенность «есть ошибка»: среднее 20 самых уверенных точек карты."""
    f = np.sort(hm.reshape(len(hm), -1), 1)[:, -20:]
    return f.mean(1)


def evaluate(m, Xv, Yv, Tv, quiet=False):
    hm = predict(m, Xv)
    sc = score(hm)
    err = Tv != "none"
    # порог — при 5% ложных тревог на рисунках без ошибки
    thr = float(np.quantile(sc[~err], 0.95))
    det = sc > thr
    # место: максимум карты попадает в неверную тушь (с допуском 4 px)
    hit = []
    for k in np.where(err)[0]:
        yx = np.unravel_index(np.argmax(hm[k]), hm[k].shape)
        win = Yv[k][max(0, yx[0] - 4) : yx[0] + 5, max(0, yx[1] - 4) : yx[1] + 5]
        hit.append(win.max() > 127)
    hit = np.array(hit)
    res = (f"ошибки найдены {int((det & err).sum())}/{int(err.sum())} при ложных тревогах 5%; "
           f"и в нужном месте {int((det[err] & hit).sum())}; по типам: "
           + ", ".join(f"{t} {int((det & (Tv == t)).sum())}/{int((Tv == t).sum())}" for t in ("corner", "edge")))
    if not quiet:
        print(res)
    return res


def main(argv):
    cmd = argv[0]
    if cmd == "gen":
        gen(argv[1], int(argv[argv.index("--n") + 1]) if "--n" in argv else 24000, int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1)
    elif cmd == "train":
        train(argv[1], argv[2], epochs=int(argv[argv.index("--epochs") + 1]) if "--epochs" in argv else 12)
    elif cmd == "eval":
        import torch

        m = net()
        m.load_state_dict(torch.load(argv[2]))
        X, Y, T = load_data(argv[1])
        evaluate(m, X, Y, T)


if __name__ == "__main__":
    main(sys.argv[1:])

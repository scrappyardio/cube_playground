"""Очистка наброска нейросетью перед распознаванием линий (Simo-Serra et al., «Learning to Simplify», SIGGRAPH 2016,
и «Mastering Sketching», TOG 2018): двойные и рваные штрихи → одна чистая линия.

Модели — готовые, от авторов (https://github.com/bobbens/sketch_simplification, только некоммерческое
использование). Файл модели (~350 МБ, формат Torch7) скачивается один раз:

    python -m sketch3d.cleanup --download          # в sketch3d/models/
    python -m sketch3d.cleanup рисунок.png out.png  # очистить картинку

При первом запуске модель переводится в формат PyTorch (sketch3d/models/*.pt) — дальше грузится быстро.
"""
from __future__ import annotations

import hashlib
import os
import sys
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
URLS = {
    "gan": ("https://esslab.jp/~ess/data/sketch_gan.t7", "3a5b4088f2490ca4b8140a374e80c878"),
    "mse": ("https://esslab.jp/~ess/data/sketch_mse.t7", "12317df9a0a2a7220629f5f361b45b82"),
}
_NET = {}


def download(name: str = "gan") -> str:
    url, md5 = URLS[name]
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f"sketch_{name}.t7")
    if not os.path.exists(path):
        urllib.request.urlretrieve(url, path)
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != md5:
        raise RuntimeError(f"{path}: файл повреждён (md5 не сходится) — удали его и скачай заново")
    return path


def _from_t7(path: str):
    """Torch7 nn.Sequential → torch.nn.Sequential с теми же весами."""
    import torch
    import torchfile

    o = torchfile.load(path)
    layers = []
    for m in o[b"model"]._obj[b"modules"]:
        t = m.torch_typename().decode()
        a = m._obj
        if t == "nn.SpatialConvolution":
            c = torch.nn.Conv2d(a[b"nInputPlane"], a[b"nOutputPlane"], (a[b"kH"], a[b"kW"]), (a[b"dH"], a[b"dW"]), (a[b"padH"], a[b"padW"]))
            c.weight.data = torch.from_numpy(np.asarray(a[b"weight"], np.float32).reshape(c.weight.shape))
            c.bias.data = torch.from_numpy(np.asarray(a[b"bias"], np.float32))
            layers.append(c)
        elif t == "nn.SpatialFullConvolution":
            c = torch.nn.ConvTranspose2d(a[b"nInputPlane"], a[b"nOutputPlane"], (a[b"kH"], a[b"kW"]), (a[b"dH"], a[b"dW"]), (a[b"padH"], a[b"padW"]), output_padding=(a.get(b"adjH", 0), a.get(b"adjW", 0)))
            c.weight.data = torch.from_numpy(np.asarray(a[b"weight"], np.float32).reshape(c.weight.shape))
            c.bias.data = torch.from_numpy(np.asarray(a[b"bias"], np.float32))
            layers.append(c)
        elif t == "nn.ReLU":
            layers.append(torch.nn.ReLU(inplace=True))
        elif t == "nn.Sigmoid":
            layers.append(torch.nn.Sigmoid())
        else:
            raise ValueError(f"неизвестный слой {t}")
    return torch.nn.Sequential(*layers), float(o[b"mean"]), float(o[b"std"])


def net(name: str = "gan"):
    import torch

    if name in _NET:
        return _NET[name]
    pt = os.path.join(MODELS, f"sketch_{name}.pt")
    if os.path.exists(pt):
        d = torch.load(pt, weights_only=False)
        model, mean, std = d["model"], d["mean"], d["std"]
    else:
        model, mean, std = _from_t7(download(name))
        torch.save({"model": model, "mean": mean, "std": std}, pt)
    model.eval()
    _NET[name] = (model, mean, std)
    return _NET[name]


def available(name: str = "gan") -> bool:
    return os.path.exists(os.path.join(MODELS, f"sketch_{name}.pt")) or os.path.exists(os.path.join(MODELS, f"sketch_{name}.t7"))


def paper_white(gray: np.ndarray) -> np.ndarray:
    """Бумага — белая, тушь — тёмная: сеть учили на белых сканах, серый или неровный фон она «дорисовывает».
    Фон — яркость, которую не меняет закрытие (тушь тоньше окна); делим на него."""
    import cv2

    k = max(15, (min(gray.shape) // 20) | 1)
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bg = cv2.GaussianBlur(bg, (0, 0), k / 3).astype(np.float32)
    out = np.clip(gray.astype(np.float32) / np.maximum(bg, 1) * 255.0, 0, 255)
    # растянуть: самая тёмная тушь — чёрная
    lo = np.percentile(out, 0.5)
    out = np.clip((out - lo) / max(255.0 - lo, 1) * 255.0, 0, 255)
    return out.astype(np.uint8)


def clean(gray: np.ndarray, name: str = "gan", scale: float = 1.0) -> np.ndarray:
    """Серая картинка (0 — тушь, 255 — бумага) → очищенная того же размера. scale — во сколько раз уменьшить
    перед сетью (её учили на сканах, где линия в несколько пикселей толщиной)."""
    import cv2
    import torch

    model, mean, std = net(name)
    gray = paper_white(gray)
    h0, w0 = gray.shape
    img = gray if scale == 1.0 else cv2.resize(gray, (max(8, round(w0 / scale)), max(8, round(h0 / scale))), interpolation=cv2.INTER_AREA)
    h, w = img.shape
    x = torch.from_numpy(img.astype(np.float32) / 255.0)[None, None]
    x = (x - mean) / std
    ph, pw = (-h) % 8, (-w) % 8
    if ph or pw:
        x = torch.nn.functional.pad(x, (0, pw, 0, ph), mode="replicate")
    with torch.no_grad():
        y = model(x)[0, 0, :h, :w].numpy()
    out = np.clip(y * 255.0, 0, 255).astype(np.uint8)
    if scale != 1.0:
        out = cv2.resize(out, (w0, h0), interpolation=cv2.INTER_CUBIC)
    return out


if __name__ == "__main__":
    import cv2

    a = sys.argv[1:]
    if a and a[0] == "--download":
        for n in a[1:] or ["gan"]:
            print(download(n))
        sys.exit(0)
    g = cv2.imread(a[0], cv2.IMREAD_GRAYSCALE)
    sc = float(a[a.index("--scale") + 1]) if "--scale" in a else 1.0
    cv2.imwrite(a[1], clean(g, scale=sc))

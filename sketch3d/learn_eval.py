"""Нейросеть (learn.py) на стендовых наборах коробок и кубов — тех же, что для геометрии: сама и вместе с ней.

    python -m sketch3d.learn_eval <модель.pt> <порог> <набор> [<набор> ...]   # набор — synth_test, synth_rough, …

Порог — уверенность «есть ошибка» (learn.score), подобранный на отложенной синтетике.
Сравнение с геометрией берёт её итоги из eval_last.json набора (evaluate с SK_INTENT=1 --kinds box,cube).
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch3d import learn  # noqa: E402


def frame_of(path):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    box = learn.crop_box(img)
    return img, box, learn.to_frame(img, box)


def main(argv):
    import torch

    m = learn.net()
    m.load_state_dict(torch.load(argv[0]))
    thr = float(argv[1])
    for st in argv[2:]:
        d = f"sketch3d/data/{st}"
        idx = [t for t in json.load(open(f"{d}/index.json")) if t["kind"] in ("box", "cube")]
        geo = {}
        if os.path.exists(f"{d}/eval_last.json"):
            geo = {o["file"]: o for o in json.load(open(f"{d}/eval_last.json"))}
        X, info = [], []
        for t in idx:
            img, box, x = frame_of(f"{d}/{t['file']}")
            tr = json.load(open(f"{d}/{t['truth']}"))
            y = learn.to_frame(255 - learn.wrong_mask(tr, img.shape), box, cv2.INTER_LINEAR, thicken=False)
            X.append(x)
            info.append((t, tr, 255 - y))
        hm = learn.predict(m, np.array(X))
        sc = learn.score(hm)
        rows = []
        for k, (t, tr, y) in enumerate(info):
            e = tr["error"]["type"]
            yx = np.unravel_index(np.argmax(hm[k]), hm[k].shape)
            win = y[max(0, yx[0] - 4) : yx[0] + 5, max(0, yx[1] - 4) : yx[1] + 5]
            net_ok = sc[k] > thr and (e == "none" or win.max() > 127)
            g = geo.get(t["file"], {})
            rows.append({"file": t["file"], "error": e, "net": bool(sc[k] > thr), "net_ok": bool(net_ok) if e != "none" else not sc[k] > thr,
                         "geo_ok": g.get("ok"), "geo_flag": g.get("flagged"), "score": float(sc[k])})
        none = [r for r in rows if r["error"] == "none"]
        errs = [r for r in rows if r["error"] in ("corner", "edge")]
        print(f"== {st}: сеть — ложные тревоги {sum(r['net'] for r in none)}/{len(none)}, найдено в нужном месте "
              f"{sum(r['net_ok'] for r in errs)}/{len(errs)} (угол {sum(r['net_ok'] for r in errs if r['error'] == 'corner')}, ребро "
              f"{sum(r['net_ok'] for r in errs if r['error'] == 'edge')})")
        if geo:
            print(f"   геометрия — ложные тревоги {sum(not r['geo_ok'] for r in none)}/{len(none)}, найдено {sum(bool(r['geo_ok']) for r in errs)}/{len(errs)}; "
                  f"сеть находит из пропущенных геометрией: {sum(r['net_ok'] for r in errs if not r['geo_ok'])}; "
                  f"сеть тревожит, где геометрия молчит (без ошибки): {sum(r['net'] for r in none if r['geo_ok'])}")
        json.dump(rows, open(f"{d}/eval_net.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])

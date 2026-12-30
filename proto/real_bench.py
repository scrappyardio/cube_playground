"""Настоящие рисунки с оценками автора (bench/real/index.json): совпадает ли вывод проверки.

    python proto/real_bench.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sketchcheck.analyze import analyze  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench", "real")
BOX = ("cube", "camera")

if __name__ == "__main__":
    idx = json.load(open(os.path.join(ROOT, "index.json")))
    hit = total = 0
    for t in idx:
        r = analyze(os.path.join(ROOT, t["file"]), {"cubes": t.get("cubes", False)})
        errs = [i["title"] for i in r["issues"] if i["sev"] == 2 and i["kind"] in BOX]
        boxes = ", ".join(f"{b.get('state', '—')} {':'.join(f'{x:.1f}' for x in sorted(b.get('ratio', [])))}".strip() for b in r["boxes"]) or "коробок нет"
        mark = ""
        if t["bad"] is not None:
            total += 1
            ok = bool(errs) == t["bad"]
            hit += ok
            mark = "верно" if ok else "НЕВЕРНО"
        want = {True: "ошибка", False: "верно", None: "?"}[t["bad"]]
        print(f"{t['file']:<24} автор: {want:<7} проверка: {'; '.join(errs) or 'ошибок нет':<55} [{boxes}] {mark}")
    print(f"совпало с оценкой автора: {hit} из {total}")

"""Отчёт сравнения JS и Python: python proto/report.py → proto/out/report.html

Нужны разборы стенда: node bench/judge_png.mjs proto/data/scenes proto/out/js --js
и python proto/run.py proto/data/scenes proto/out/py.
"""
import base64
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(__file__))
from viz import render  # noqa: E402

OUT = os.path.join(ROOT, "proto", "out")
SCENES = os.path.join(ROOT, "proto", "data", "scenes")
CASES = [
    ("Набросок пистолета (пользователь)", os.path.join(ROOT, "tests", "fixtures", "user-gun.png")),
    ("Коробка со своим горизонтом: Python находит, JS нет", os.path.join(SCENES, "bad_horizon_visible_3_digital.png")),
    ("Повёрнутое основание цилиндра: Python находит, JS нет", os.path.join(SCENES, "bad_ellipse_5_digital.png")),
    ("Одна линия мимо, карандаш: JS находит, Python нет", os.path.join(SCENES, "bad_line_4_pencil.png")),
]


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def judge(dirname):
    out = subprocess.run(["node", "bench/judge_png.mjs", SCENES, os.path.join(OUT, dirname)], cwd=ROOT, capture_output=True, text=True).stdout
    rows = [l for l in out.splitlines()[1:] if l and not l.startswith("ИТОГО")]
    total = [l for l in out.splitlines() if l.startswith("ИТОГО")]
    return rows, total[0] if total else ""


def main():
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    js_rows, js_total = judge("js")
    py_rows, py_total = judge("py")
    table = "".join(
        f"<tr><td>{a[:40].strip()}</td><td>{a[40:].split()[-1]}/{a[40:].split()[0]}</td><td>{b[40:].split()[-1]}/{b[40:].split()[0]}</td></tr>" for a, b in zip(js_rows, py_rows)
    )
    figs = ""
    for title, path in CASES:
        name = os.path.splitext(os.path.basename(path))[0]
        py_png = os.path.join(OUT, "img", name + "_py.png")
        js_png = os.path.join(OUT, "img", name + "_js.png")
        r = render(path, py_png)
        subprocess.run(["node", "bench/wholeimg.mjs", path, js_png], cwd=ROOT, capture_output=True)
        issues = "<br>".join(f"{'ошибка' if i['sev'] == 2 else 'заметка'}: {i['title']}" for i in r["issues"]) or "замечаний нет"
        figs += f"""<section><h2>{title}</h2><div class="pair">
<figure><img src="data:image/png;base64,{b64(js_png)}"><figcaption>JS (вкладка сейчас)</figcaption></figure>
<figure><img src="data:image/png;base64,{b64(py_png)}"><figcaption>Python-прототип: точек схода {len(r['vps'])}, линий {len(r['lines'])}<br>{issues}</figcaption></figure>
</div></section>"""
    html = f"""<!doctype html><meta charset="utf-8"><title>Прототип на Python: сравнение</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;color:#1d2026;background:#f4f5f7}} h1{{font-size:20px}} h2{{font-size:16px;margin:24px 0 8px}}
table{{border-collapse:collapse;background:#fff}} td,th{{border:1px solid #d3d8de;padding:4px 10px}} th{{background:#eef0f3}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}} figure{{margin:0;background:#fff;border:1px solid #d3d8de;padding:6px}} img{{width:100%}} figcaption{{font-size:12.5px;color:#5b636e;margin-top:4px}}</style>
<h1>Прототип на Python против нынешнего разбора (JS)</h1>
<p>Один и тот же набор: 156 картинок (13 сценариев × 6 сцен × 2 стиля: цифровая линия и карандаш), у каждой известно, есть ли ошибка и какая.</p>
<p><b>JS:</b> {js_total}<br><b>Python:</b> {py_total}</p>
<table><tr><th>сценарий (стиль)</th><th>JS верно</th><th>Python верно</th></tr>{table}</table>
{figs}"""
    with open(os.path.join(OUT, "report.html"), "w") as f:
        f.write(html)
    print(os.path.join(OUT, "report.html"))


if __name__ == "__main__":
    main()

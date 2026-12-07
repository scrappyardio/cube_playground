"""Отчёт сравнения JS и Python: python proto/report.py → proto/out/report.html

Нужны разборы стенда: node bench/judge_png.mjs proto/data/scenes proto/out/js --js,
python proto/run.py proto/data/scenes proto/out/py
и python proto/run.py proto/data/scenes proto/out/deeplsd_md deeplsd:md.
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
# столбцы: подпись, папка разборов, детектор прототипа (None — JS)
VARIANTS = [("JS (вкладка сейчас)", "js", None), ("Python + LSD", "py", "lsd"), ("Python + DeepLSD", "deeplsd_md", "deeplsd:md")]
CASES = [
    ("Набросок пистолета (пользователь)", os.path.join(ROOT, "tests", "fixtures", "user-gun.png")),
    ("Коробка со своим горизонтом", os.path.join(SCENES, "bad_horizon_visible_3_digital.png")),
    ("Повёрнутое основание цилиндра", os.path.join(SCENES, "bad_ellipse_5_digital.png")),
    ("Одна линия мимо, карандаш", os.path.join(SCENES, "bad_line_4_pencil.png")),
]


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def judge(dirname):
    out = subprocess.run(["node", "bench/judge_png.mjs", SCENES, os.path.join(OUT, dirname)], cwd=ROOT, capture_output=True, text=True).stdout
    rows = [l for l in out.splitlines()[1:] if l and not l.startswith("ИТОГО")]
    total = [l for l in out.splitlines() if l.startswith("ИТОГО")]
    return rows, total[0] if total else ""


def cell(row):
    p = row[40:].split()
    return f"{p[-1]}/{p[0]}"


def main():
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    res = [judge(d) for _, d, _ in VARIANTS]
    head = "".join(f"<th>{t}</th>" for t, _, _ in VARIANTS)
    table = "".join(f"<tr><td>{rows[0][:40].strip()}</td>" + "".join(f"<td>{cell(r)}</td>" for r in rows) + "</tr>" for rows in zip(*[r[0] for r in res]))
    totals = "<br>".join(f"<b>{t}:</b> {r[1]}" for (t, _, _), r in zip(VARIANTS, res))
    figs = ""
    for title, path in CASES:
        name = os.path.splitext(os.path.basename(path))[0]
        cols = ""
        for t, d, det in VARIANTS:
            png = os.path.join(OUT, "img", f"{name}_{d}.png")
            if det is None:
                subprocess.run(["node", "bench/wholeimg.mjs", path, png], cwd=ROOT, capture_output=True)
                cap = t
            else:
                r = render(path, png, opt={"detector": det})
                issues = "<br>".join(f"{'ошибка' if i['sev'] == 2 else 'заметка'}: {i['title']}" for i in r["issues"]) or "замечаний нет"
                cap = f"{t}: точек схода {len(r['vps'])}, линий {len(r['lines'])}<br>{issues}"
            cols += f'<figure><img src="data:image/png;base64,{b64(png)}"><figcaption>{cap}</figcaption></figure>'
        figs += f"<section><h2>{title}</h2><div class=\"pair\">{cols}</div></section>"
    html = f"""<!doctype html><meta charset="utf-8"><title>Прототип: LSD и DeepLSD</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;color:#1d2026;background:#f4f5f7}} h1{{font-size:20px}} h2{{font-size:16px;margin:24px 0 8px}}
table{{border-collapse:collapse;background:#fff}} td,th{{border:1px solid #d3d8de;padding:4px 10px}} th{{background:#eef0f3}}
.pair{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}} figure{{margin:0;background:#fff;border:1px solid #d3d8de;padding:6px}} img{{width:100%}} figcaption{{font-size:12.5px;color:#5b636e;margin-top:4px}}</style>
<h1>Распознавание линий: LSD и DeepLSD против нынешнего разбора (JS)</h1>
<p>Один и тот же набор: 156 картинок (13 сценариев × 6 сцен × 2 стиля: цифровая линия и карандаш), у каждой известно, есть ли ошибка и какая.</p>
<p>{totals}</p>
<p><b>Вывод по DeepLSD.</b> Углы линий у него такие же точные, как у LSD (расхождение ~0,1°), и на карандаше он даёт одну
осевую линию на штрих. Но его встроенный отбор линий выбрасывает рёбра, которые сходятся под острым углом
(дальние рёбра верхних граней), а по ним строится горизонт коробки; без отбора появляются лишние линии и ложные ошибки
почти на каждой верной сцене. Подбор на 52 картинках (ложные тревоги / пропущенные ошибки): LSD 0/28 и 10/24;
DeepLSD с отбором 1/28 и 13/24; без отбора 21/28 и 11/24; в половинном масштабе 3/28 и 13/24. При этом он в 3–8 раз
медленнее на процессоре. Детектор по умолчанию остаётся LSD.</p>
<table><tr><th>сценарий (стиль)</th>{head}</tr>{table}</table>
{figs}"""
    with open(os.path.join(OUT, "report.html"), "w") as f:
        f.write(html)
    print(os.path.join(OUT, "report.html"))


if __name__ == "__main__":
    main()

"""Проверка на парах рисунков пользователя: верный куб и тот же куб с ошибкой.

    python -m sketch3d.bench.pairs_eval <папка> [--strict auto]

В папке — картинки кубов и index.json: [{"file": ..., "label": "ok" | "bad"}, ...] (листы нарезает
bench/cut_sheet.py). Каждый куб разбирается как в приложении: «что нарисовано» — «Куб», строгость «Авто»,
замечания и балл. Ошибка найдена, если есть хоть одно замечание-ошибка; у верного куба это ложная тревога.
Ещё — у скольких пар балл верного куба выше балла куба с ошибкой. В папку <папка>/out — картинки разборов.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d.core import analyze, render  # noqa: E402
from sketch3d.explain import explain_sheet  # noqa: E402
from sketch3d.score import score_sheet  # noqa: E402


def one(a):
    d, t, strict = a
    p = os.path.join(d, t["file"])
    r = analyze(p, cube_intent=True, strict=strict, intent="cube")
    iss = explain_sheet(r, cube_intent=True)
    sc = score_sheet(r, iss, True)
    os.makedirs(os.path.join(d, "out"), exist_ok=True)
    render(p, r, os.path.join(d, "out", t["file"]))
    errs = [i["title"] for i in iss if i.get("sev", 0) >= 2]
    return {**t, "errors": errs, "score": (sc or {}).get("score"), "strict": (r.get("strict_auto") or {}).get("value")}


def main(argv):
    d = argv[0]
    strict = argv[argv.index("--strict") + 1] if "--strict" in argv else "auto"
    idx = json.load(open(os.path.join(d, "index.json")))
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(one, [(d, t, strict) for t in idx]))
    for o in res:
        mark = "✓" if o["label"] == "ok" else "✗"
        verdict = "ошибки: " + "; ".join(o["errors"]) if o["errors"] else "ошибок нет"
        print(f"{o['file']:<22} {mark}  балл {o['score']!s:>4}  {verdict}")
    ok = [o for o in res if o["label"] == "ok"]
    bad = [o for o in res if o["label"] == "bad"]
    fa = sum(bool(o["errors"]) for o in ok)
    found = sum(bool(o["errors"]) for o in bad)
    # пары — соседние по порядку на листе: верный, затем с ошибкой
    pairs = [(a, b) for a, b in zip(res, res[1:]) if a["label"] == "ok" and b["label"] == "bad" and a.get("sheet") == b.get("sheet")]
    higher = sum((a["score"] or 0) > (b["score"] or 0) for a, b in pairs)
    print(f"ИТОГО: ложные тревоги {fa} из {len(ok)}, найдено ошибок {found} из {len(bad)}; в {higher} из {len(pairs)} пар балл верного куба выше")
    json.dump(res, open(os.path.join(d, "pairs_last.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])

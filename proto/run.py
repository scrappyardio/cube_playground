"""Разбирает картинки прототипом и пишет JSON для bench/judge_png.mjs.

    python proto/run.py <папка сцен> <папка разборов> [детектор]   # все картинки из index.json
    python proto/run.py <картинка.png> [детектор]                    # одна картинка: краткий итог

Детектор: lsd (по умолчанию) или deeplsd:<md|wireframe>[:nfa][:nofilt][:x<масштаб>], например deeplsd:md:nofilt.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from sketchcheck.analyze import analyze  # noqa: E402


def one(args):
    src, dst, det = args
    r = analyze(src, {"detector": det})
    with open(dst, "w") as f:
        json.dump({"lines": [{"a": l["a"], "b": l["b"], "state": l["state"]} for l in r["lines"]], "issues": [{"kind": i["kind"], "sev": i["sev"]} for i in r["issues"]], "ellipses": [{"c": [float(x) for x in e["c"]], "state": e["state"]} for e in r["ellipses"]], "ms": r["ms"]}, f)
    return dst


if __name__ == "__main__":
    if sys.argv[1].endswith(".png"):
        r = analyze(sys.argv[1], {"detector": sys.argv[2] if len(sys.argv) > 2 else "lsd"})
        print(f"линий {len(r['lines'])}, точек схода {len(r['vps'])}, {r['ms']:.0f} мс")
        for P in r["vps"]:
            print(f"  ТС{P['k'] + 1} {P['kind']} линий {P['n']} {[round(x) for x in P['pt']] if P['pt'] else 'беск.'}")
        for i in r["issues"]:
            print(f"  {i['sev']}: {i['title']}")
        sys.exit()
    scenes, out = sys.argv[1], sys.argv[2]
    det = sys.argv[3] if len(sys.argv) > 3 else "lsd"
    os.makedirs(out, exist_ok=True)
    index = json.load(open(os.path.join(scenes, "index.json")))
    jobs = [(os.path.join(scenes, t["file"]), os.path.join(out, t["file"].replace(".png", ".json")), det) for t in index]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        for _ in ex.map(one, jobs):
            pass
    print(f"разобрано {len(jobs)} → {out}")

"""Картинка разбора прототипа: python proto/viz.py рисунок.png out.png"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from sketchcheck.analyze import analyze  # noqa: E402
from sketchcheck.lines import load_gray  # noqa: E402

PAL = [(214, 104, 44), (140, 58, 191), (168, 143, 14), (214, 92, 124), (18, 111, 168), (26, 127, 91), (143, 70, 217), (181, 147, 21), (43, 90, 138), (170, 102, 68)]


def render(path, out, r=None, k=2, opt=None):
    r = r or analyze(path, opt)
    img = load_gray(path)
    pad = 0
    vis = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    vis = cv2.resize((vis * 0.35 + 165).astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    P = lambda p: (int(round(p[0] * k)), int(round(p[1] * k)))
    if r["horizon"]:
        p, d = np.array(r["horizon"]["p"]), np.array(r["horizon"]["dir"])
        cv2.line(vis, P(p - d * 5000), P(p + d * 5000), (20, 130, 190), 1, cv2.LINE_AA)
    for l in r["lines"]:
        col = (40, 40, 220) if l["state"] == "err" else (30, 140, 240) if l["state"] == "warn" else PAL[l["vp"] % len(PAL)] if l["vp"] >= 0 and l["state"] in ("ok", "short") else (150, 150, 150)
        cv2.line(vis, P(l["a"]), P(l["b"]), col, 1 if l["state"] == "short" else 2, cv2.LINE_AA)
    for V in r["vps"]:
        if V["pt"] and -200 < V["pt"][0] * k < vis.shape[1] + 200 and -200 < V["pt"][1] * k < vis.shape[0] + 200:
            cv2.circle(vis, P(V["pt"]), 6, PAL[V["k"] % len(PAL)], 2)
            cv2.putText(vis, f"{V['k'] + 1} {V['kind']}", (P(V["pt"])[0] + 8, P(V["pt"])[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, PAL[V["k"] % len(PAL)], 1)
    for bx in r.get("boxes", []):
        if bx.get("state") not in ("ok", "err", "warn"):
            continue
        col = {"err": (40, 40, 220), "warn": (30, 140, 240), "ok": (60, 150, 60)}[bx["state"]]
        p0, p1 = P(np.array(bx["bbox"][0]) - 6), P(np.array(bx["bbox"][1]) + 6)
        cv2.rectangle(vis, p0, p1, col, 1, cv2.LINE_AA)
        if bx.get("ratio"):
            txt = ":".join(f"{x:.1f}" for x in sorted(bx["ratio"]))
            cv2.putText(vis, txt, (p0[0], p0[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 1, cv2.LINE_AA)
    y = 20
    for V in r["vps"]:
        txt = f"TS{V['k'] + 1} {V['kind']} n{V['n']} " + (f"({V['pt'][0]:.0f},{V['pt'][1]:.0f})" if V["pt"] else "inf")
        cv2.putText(vis, txt, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, PAL[V["k"] % len(PAL)], 1)
        y += 18
    cv2.imwrite(out, vis)
    return r


if __name__ == "__main__":
    r = render(sys.argv[1], sys.argv[2])
    for i in r["issues"]:
        print(i["sev"], i["title"])

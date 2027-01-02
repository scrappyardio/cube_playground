"""Проверка на настоящих рисунках: журнал приложения («Скачать журнал») → разбор каждой записи нынешней версией.

    python -m sketch3d.bench.journal_eval <журнал.json> [папка для картинок]

Для каждой записи: картинка (штрихи с листа рисуются так же, как на странице; вставленная картинка — как есть),
разбор с тем же «что нарисовано» и той же строгостью, балл и замечания — рядом с отметкой пользователя
(«Программа права» / «Ошибается»), его комментарием и баллом, который был при сохранении. В папку — картинки и
разборы (зелёный — восстановленный предмет, красный — неверные линии).

Итог: сколько записей пользователь отметил «права» / «ошибается» и как нынешняя версия на них отвечает —
есть ли ошибки там, где он писал о них, и нет ли там, где всё верно.
"""
from __future__ import annotations

import base64
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sketch3d import app  # noqa: E402
from sketch3d.core import render  # noqa: E402

PAD = (1200, 900)


def _smooth(pts: np.ndarray) -> np.ndarray:
    """Как на странице: точки через 3 px, каждая — среднее соседних в пределах ±3 (прямые из двух точек — как есть)."""
    if len(pts) < 3:
        return pts
    q = [pts[0]]
    for p in pts[1:]:
        d = float(np.linalg.norm(p - q[-1]))
        a = q[-1]
        for t in np.arange(3, d, 3):
            q.append(a + (p - a) * t / d)
        q.append(p)
    q = np.array(q)
    out = q.copy()
    for i in range(1, len(q) - 1):
        out[i] = q[max(0, i - 3): i + 4].mean(0)
    return out


def strokes_png(strokes: list) -> bytes:
    """Штрихи листа → PNG, как exportPad на странице: белый лист 1200×900, линия 3 px, пунктир 14 / 11."""
    img = np.full((PAD[1], PAD[0]), 255, np.uint8)
    for st in strokes:
        pts = _smooth(np.array(st["pts"], float))
        if not st.get("dash"):
            cv2.polylines(img, [np.round(pts).astype(np.int32)], False, 17, 3, cv2.LINE_AA)
            continue
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        s0 = 0.0
        while s0 < seg[-1]:
            s1 = min(seg[-1], s0 + 14)
            a = np.array([np.interp(s0, seg, pts[:, 0]), np.interp(s0, seg, pts[:, 1])])
            b = np.array([np.interp(s1, seg, pts[:, 0]), np.interp(s1, seg, pts[:, 1])])
            cv2.line(img, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), 17, 3, cv2.LINE_AA)
            s0 = s1 + 11
    return cv2.imencode(".png", img)[1].tobytes()


def entry_png(e: dict) -> bytes | None:
    if e.get("strokes"):
        return strokes_png(e["strokes"])
    if e.get("drawing"):
        return base64.b64decode(e["drawing"].split(",", 1)[-1])
    return None


def main(argv):
    items = json.load(open(argv[0], encoding="utf-8"))
    if isinstance(items, dict):
        items = items.get("entries", [])
    out = argv[1] if len(argv) > 1 else os.path.splitext(argv[0])[0] + "_разбор"
    os.makedirs(out, exist_ok=True)
    rows = []
    for k, e in enumerate(sorted(items, key=lambda e: e.get("t", 0))):
        png = entry_png(e)
        if png is None:
            continue
        name = f"{k + 1:02d}"
        path = os.path.join(out, name + ".png")
        open(path, "wb").write(png)
        res = app.run({"drawing": "data:image/png;base64," + base64.b64encode(png).decode(), "intent": e.get("intent", "auto"),
                       "strict": e.get("strict", "auto"), "source": "pad" if e.get("strokes") else "paste", "edits": e.get("edits")})
        render(path, res["result"], os.path.join(out, name + "_разбор.png"))
        sc = res.get("score") or {}
        errs = [i["title"] for i in res["issues"] if i["sev"] >= 2 and i["kind"] != "fix_all"]
        notes = [i["title"] for i in res["issues"] if i["sev"] == 1]
        rows.append({"n": name, "verdict": e.get("verdict"), "comment": e.get("comment", ""), "was": e.get("score"), "now": sc.get("score"),
                     "errors": errs, "notes": notes, "intent": e.get("intent"), "sample": (e.get("sample") or {}).get("seed")})
        v = {"right": "права", "wrong": "ошибается", None: "—"}[e.get("verdict")]
        print(f"{name}  [{e.get('intent', '?')}]  отметка: {v:9}  балл {e.get('score')} → {sc.get('score')}  ошибок {len(errs)}"
              f"{'  образец № ' + str(rows[-1]['sample']) if rows[-1]['sample'] else ''}")
        if e.get("comment"):
            print(f"      комментарий: {e['comment']}")
        for t in errs[:4]:
            print(f"      ошибка: {t}")
        for t in notes[:2]:
            print(f"      заметка: {t}")
    json.dump(rows, open(os.path.join(out, "итог.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    right = [r for r in rows if r["verdict"] == "right"]
    wrong = [r for r in rows if r["verdict"] == "wrong"]
    print(f"\nЗаписей: {len(rows)}; отмечено «права» {len(right)}, «ошибается» {len(wrong)}, без отметки {len(rows) - len(right) - len(wrong)}.")
    print(f"Картинки и разборы: {out}")


if __name__ == "__main__":
    main(sys.argv[1:])

"""Локальное приложение: страница в браузере, разбор — ядро на этом компьютере.

    sketch3d/.venv/bin/python -m sketch3d.app            # откроет http://127.0.0.1:8765

Страница: вставить рисунок и референс (⌘V, файл или перетаскивание), приложить выгрузку из Cinema 4D
(…_view.json) для сравнения с настоящим предметом, переключатель «Кубы». Разбор: восстановленный предмет,
неверные линии, как исправить, список замечаний. Сервер слушает только этот компьютер (127.0.0.1).
"""
from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SK_PARALLEL", "1")  # один рисунок за раз — перебор срезов по ядрам процессора
from sketch3d.compare_ref import compare  # noqa: E402
from sketch3d.core import INTENTS, analyze  # noqa: E402
from sketch3d.explain import SLIGHT, explain_sheet  # noqa: E402
from sketch3d.score import line_axes, overlay, score_sheet  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
LOCK = threading.Lock()  # разбор тяжёлый: по одному
# запуск ярлыком (без Терминала): страница каждые 20 с даёт знать, что открыта; если её давно нет — выключиться
IDLE_QUIT = float(os.environ.get("SK_IDLE_QUIT", "0"))  # секунд без страницы; 0 — не выключаться
LAST_SEEN = [time.time()]
# журнал рисунков — файлом на этом компьютере (не в браузере: переживёт смену браузера и адреса страницы)
JOURNAL = os.environ.get("SK_JOURNAL") or os.path.join(
    os.path.expanduser("~/Library/Application Support/Проверка перспективы") if sys.platform == "darwin"
    else os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "perspective-check"),
    "journal.json",
)
JLOCK = threading.Lock()


def journal_load() -> list:
    try:
        with open(JOURNAL, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def journal_save(items: list):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    tmp = JOURNAL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(tmp, JOURNAL)


def journal_op(path: str, payload) -> list:
    """/journal/add {entry} — добавить (тот же рисунок второй раз не добавляется), /journal/update {id, verdict,
    comment} — отметка «права / ошибается» и комментарий, /journal/delete {id},
    /journal/import {entries} — добавить недостающие. Возвращает весь журнал."""
    with JLOCK:
        items = journal_load()
        ids = {e.get("id") for e in items}
        if path == "/journal/add" and payload.get("entry", {}).get("id") not in ids:
            items.append(payload["entry"])
        elif path == "/journal/update":
            # отметка пользователя: права ли программа, и комментарий (что задумано, где ошибка)
            for e in items:
                if e.get("id") == payload.get("id"):
                    for k in ("verdict", "comment"):
                        if k in payload:
                            e[k] = payload[k]
        elif path == "/journal/delete":
            items = [e for e in items if e.get("id") != payload.get("id")]
        elif path == "/journal/import":
            items += [e for e in payload.get("entries", []) if isinstance(e, dict) and e.get("id") and e["id"] not in ids]
            items.sort(key=lambda e: e.get("t", 0))
        journal_save(items)
        return items


def run(payload: dict) -> dict:
    data = payload["drawing"].split(",", 1)[-1]
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(base64.b64decode(data))
        path = f.name
    try:
        t0 = time.time()
        intent = payload.get("intent") if payload.get("intent") in INTENTS else ("cube" if payload.get("cube") else "auto")
        cube = intent == "cube"
        strict = payload.get("strict") if payload.get("strict") in ("auto", "clean", "sketch", "rough") else "auto"
        # нарисовано на странице: каждое ребро — один штрих, а «Авто» по штрихам считает пунктир рваной линией и
        # принимает такой рисунок за грубый — берём «Набросок»
        pad = payload.get("source") == "pad" and strict == "auto"
        if pad:
            strict = "sketch"
        anchors = [[int(a[0]), int(a[1])] for a in (payload.get("anchors") or []) if isinstance(a, (list, tuple)) and len(a) == 2][:12]
        # правки линий на странице результата: убрать распознанные, добавить свои (координаты разбора)
        ed = payload.get("edits") or {}
        seg_ok = lambda q: isinstance(q, (list, tuple)) and len(q) == 2 and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in q)  # noqa: E731
        edits = {k: [[[float(v) for v in p] for p in q] for q in (ed.get(k) or []) if seg_ok(q)][:200] for k in ("add", "drop")}
        r = analyze(path, strict=strict, intent=intent, anchors=anchors or None, edits=edits if edits["add"] or edits["drop"] else None)
        r["edits"] = edits
        res = {"result": r, "issues": explain_sheet(r, cube_intent=cube), "sec": None}
        # балл: задуман куб — или «не знаю», а получилась коробка с почти равными рёбрами
        objs = r["objects"] if "objects" in r else [r]
        as_cube = cube or (intent == "auto" and len(objs) == 1 and objs[0].get("kind") == "box" and not objs[0].get("not_cube") and (objs[0].get("ratio") or 9) < SLIGHT)
        res["score"] = score_sheet(r, res["issues"], as_cube)
        res["axes"] = [[j for j, _ in line_axes(o)] for o in objs]
        res["overlay"] = [overlay(o) for o in objs]
        if pad:
            res["issues"].append({"sev": 0, "kind": "strict_auto", "title": "Строгость: набросок (рисунок на странице)", "text": "Для рисунка, нарисованного здесь, «Авто» проверяет как набросок: вынос за угол и лёгкая дрожь штриха — не ошибка. Строже — кнопка «Аккуратный».", "marks": {}})
        if payload.get("view") and "A" in r:
            try:
                res["compare"] = compare(path, payload["view"], r=r)
            except Exception as e:  # noqa: BLE001
                res["compare_error"] = str(e)
        res["sec"] = round(time.time() - t0, 1)
        return res
    finally:
        os.unlink(path)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        LAST_SEEN[0] = time.time()
        if self.path == "/ping":
            return self._send(200, b"sketch3d", "text/plain")
        if self.path == "/journal":
            with JLOCK:
                return self._send(200, json.dumps(journal_load(), ensure_ascii=False).encode(), "application/json")
        name = "index.html" if self.path in ("/", "/index.html") else None
        if not name:
            return self._send(404, b"not found", "text/plain")
        with open(os.path.join(STATIC, name), "rb") as f:
            self._send(200, f.read(), "text/html; charset=utf-8")

    def do_POST(self):
        LAST_SEEN[0] = time.time()
        if self.path == "/quit":
            self._send(200, b"bye", "text/plain")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path.startswith("/journal/"):
            n = int(self.headers.get("Content-Length", 0))
            try:
                items = journal_op(self.path, json.loads(self.rfile.read(n) or b"{}"))
                return self._send(200, json.dumps(items, ensure_ascii=False).encode(), "application/json")
            except Exception as e:  # noqa: BLE001
                return self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False).encode(), "application/json")
        if self.path != "/analyze":
            return self._send(404, b"not found", "text/plain")
        n = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(n))
            with LOCK:
                res = run(payload)
            LAST_SEEN[0] = time.time()
            self._send(200, json.dumps(res, ensure_ascii=False).encode(), "application/json")
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False).encode(), "application/json")


def main():
    port = int(os.environ.get("PORT", "8765"))
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    url = f"http://127.0.0.1:{port}"
    print(f"Проверка перспективы: {url}  (остановить — Ctrl+C)")
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    if IDLE_QUIT > 0:
        def watch():
            while True:
                time.sleep(15)
                if not LOCK.locked() and time.time() - LAST_SEEN[0] > IDLE_QUIT:
                    print("Страницы давно нет — выключаюсь.")
                    srv.shutdown()
                    return

        threading.Thread(target=watch, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()


if __name__ == "__main__":
    main()

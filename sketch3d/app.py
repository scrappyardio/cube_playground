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
from sketch3d.explain import explain_sheet  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
LOCK = threading.Lock()  # разбор тяжёлый: по одному
# запуск ярлыком (без Терминала): страница каждые 20 с даёт знать, что открыта; если её давно нет — выключиться
IDLE_QUIT = float(os.environ.get("SK_IDLE_QUIT", "0"))  # секунд без страницы; 0 — не выключаться
LAST_SEEN = [time.time()]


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
        r = analyze(path, strict=strict, intent=intent, anchors=anchors or None)
        res = {"result": r, "issues": explain_sheet(r, cube_intent=cube), "sec": None}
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

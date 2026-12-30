#!/usr/bin/env bash
# Запуск приложения: в первый раз ставит Python-библиотеки (sketch3d/.venv), затем открывает страницу в браузере.
# Остановить — закрыть окно Терминала или Ctrl+C.
set -e
cd "$(dirname "$0")"
PY=.venv/bin/python
if [ ! -x "$PY" ] || ! "$PY" -c "import cv2, scipy, sklearn" 2>/dev/null; then
  echo "Ставлю библиотеки (минута-две, только в первый раз)…"
  python3 -m venv .venv
  "$PY" -m pip install -q --upgrade pip
  "$PY" -m pip install -q -r requirements.txt
  # библиотеки старой версии лежали в proto/.venv — больше не нужны
  rm -rf ../proto/.venv
  rmdir ../proto 2>/dev/null || true
fi
cd ..
exec sketch3d/.venv/bin/python -W ignore -m sketch3d.app

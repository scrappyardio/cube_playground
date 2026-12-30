#!/usr/bin/env bash
# Ставит Python-библиотеки приложения в sketch3d/.venv (один раз; повторный запуск ничего не делает).
#   sketch3d/install.sh            поставить, если ещё не стоят
#   sketch3d/install.sh --check    только проверить (код 0 — стоят)
cd "$(dirname "$0")"
PY=.venv/bin/python
ready() { [ -x "$PY" ] && "$PY" -c "import cv2, scipy, sklearn" 2>/dev/null; }
[ "$1" = "--check" ] && { ready; exit; }
ready && exit 0
set -e
# ярлык запускается без настроек Терминала: Python из Homebrew и с python.org — тоже
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"
SYS=$(command -v python3) || { echo "Не нашёл python3. Поставь Python 3 с python.org и запусти снова."; exit 1; }
echo "Ставлю библиотеки (минута-две, только в первый раз)…"
rm -rf .venv
"$SYS" -m venv .venv
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -r requirements.txt
ready
# библиотеки старой версии лежали в proto/.venv — больше не нужны
rm -rf ../proto/.venv
rmdir ../proto 2>/dev/null || true
echo "Библиотеки поставлены."

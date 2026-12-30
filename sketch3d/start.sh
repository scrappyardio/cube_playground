#!/usr/bin/env bash
# Запуск локального приложения: при первом запуске ставит Python-библиотеки (proto/.venv), затем открывает
# страницу в браузере. Остановить — закрыть окно Терминала или Ctrl+C.
set -e
cd "$(dirname "$0")/.."
if [ ! -x proto/.venv/bin/python ]; then
  echo "Первый запуск: ставлю библиотеки (минута-две)…"
  python3 -m venv proto/.venv
  proto/.venv/bin/pip install -q --upgrade pip
  proto/.venv/bin/pip install -q -r proto/requirements.txt
fi
# библиотеки, добавленные позже первого запуска (судья — scikit-learn)
if ! proto/.venv/bin/python -c "import sklearn" 2>/dev/null; then
  echo "Ставлю недостающие библиотеки…"
  proto/.venv/bin/pip install -q -r proto/requirements.txt
fi
exec proto/.venv/bin/python -W ignore -m sketch3d.app

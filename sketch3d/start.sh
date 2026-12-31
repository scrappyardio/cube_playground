#!/usr/bin/env bash
# Запуск из Терминала (для разработки; обычно — ярлык «Проверка перспективы» в корне проекта).
# Остановить — Ctrl+C.
set -e
bash "$(dirname "$0")/install.sh"
cd "$(dirname "$0")/.."
exec sketch3d/.venv/bin/python -W ignore -m sketch3d.app

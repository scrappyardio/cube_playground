#!/usr/bin/env bash
# Ставит Python-библиотеки приложения в sketch3d/.venv (один раз; повторный запуск ничего не делает).
#   sketch3d/install.sh            поставить, если ещё не стоят
#   sketch3d/install.sh --check    только проверить (код 0 — стоят)
# Нужен Python 3.9+. «Судья» (judge.py) обучен в scikit-learn 1.10, а она требует Python 3.12+: на старом Python
# приложение ставится и работает без судьи.
cd "$(dirname "$0")"
PY=.venv/bin/python
ready() { [ -x "$PY" ] && "$PY" -c "import cv2, scipy, skimage" 2>/dev/null; }
[ "$1" = "--check" ] && { ready; exit; }
ready && exit 0

# Python: сначала тот, что нашёл бы Терминал (pyenv, conda, Homebrew из настроек оболочки), потом обычные места
# установки; лучше 3.12+, иначе любой 3.9+
find_python() {
  local c best="" list=()
  c="$("${SHELL:-/bin/zsh}" -lic 'command -v python3' </dev/null 2>/dev/null | tail -n 1)"
  [ -n "$c" ] && list+=("$c")
  list+=(/opt/homebrew/bin/python3.1[2-9] /opt/homebrew/bin/python3 /usr/local/bin/python3.1[2-9] /usr/local/bin/python3
         /Library/Frameworks/Python.framework/Versions/3.1[2-9]/bin/python3 "$HOME/.pyenv/shims/python3"
         "$HOME/miniforge3/bin/python3" "$HOME/miniconda3/bin/python3" "$HOME/anaconda3/bin/python3"
         "$(command -v python3 2>/dev/null)" /usr/bin/python3)
  for c in "${list[@]}"; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    if "$c" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then echo "$c"; return 0; fi
    [ -z "$best" ] && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null && best="$c"
  done
  [ -n "$best" ] && echo "$best"
}
SYS="$(find_python)"
[ -n "$SYS" ] || { echo "Не нашёл Python 3.9 или новее. Поставь Python с python.org и запусти снова."; exit 1; }
set -e
echo "Ставлю библиотеки (минута-две, только в первый раз). Python: $SYS ($("$SYS" -V 2>&1))"
rm -rf .venv
"$SYS" -m venv .venv
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -r requirements.txt
if "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then
  "$PY" -m pip install -q -r requirements-judge.txt || echo "Судья не поставился — проверка работает без него."
else
  echo "Python ниже 3.12 — судья не ставится, проверка работает без него."
fi
ready
# библиотеки старой версии лежали в proto/.venv — больше не нужны
rm -rf ../proto/.venv
rmdir ../proto 2>/dev/null || true
echo "Библиотеки поставлены."

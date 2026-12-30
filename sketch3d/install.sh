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
# установки. Лучше всего 3.12–3.14 (для всех библиотек есть готовые сборки), потом новее, потом 3.9–3.11 (без судьи).
candidates() {
  local c
  c="$("${SHELL:-/bin/zsh}" -lic 'command -v python3' </dev/null 2>/dev/null | tail -n 1)"
  for c in "$c" /opt/homebrew/bin/python3.1[0-9] /opt/homebrew/bin/python3 /usr/local/bin/python3.1[0-9] /usr/local/bin/python3 \
           /Library/Frameworks/Python.framework/Versions/3.1[0-9]/bin/python3 "$HOME/.pyenv/shims/python3" \
           "$HOME/miniforge3/bin/python3" "$HOME/miniconda3/bin/python3" "$HOME/anaconda3/bin/python3" \
           "$(command -v python3 2>/dev/null)" /usr/bin/python3; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    v="$("$c" -c 'import sys; print("%d%02d" % sys.version_info[:2])' 2>/dev/null)" || continue
    [ "$v" -ge 309 ] 2>/dev/null || continue
    if [ "$v" -ge 312 ] && [ "$v" -le 314 ]; then r=1; elif [ "$v" -gt 314 ]; then r=2; else r=3; fi
    echo "$r $v $c"
  done | sort -s -k1,1n | awk '!seen[$3]++ {print $3}'
}
PYS="$(candidates)"
[ -n "$PYS" ] || { echo "Не нашёл Python 3.9 или новее. Поставь Python с python.org и запусти снова."; exit 1; }
echo "Ставлю библиотеки (минута-две, только в первый раз)…"
# только готовые сборки (--only-binary): pip сам берёт последнюю версию, которая есть для этой macOS и этого Python,
# а не пытается собрать библиотеку из исходников (без инструментов разработчика это не получается)
ok=""
while IFS= read -r SYS; do
  echo "Python: $SYS ($("$SYS" -V 2>&1))"
  rm -rf .venv
  "$SYS" -m venv .venv || { echo "  не создалось окружение"; continue; }
  "$PY" -m pip install -q --upgrade pip || true
  if "$PY" -m pip install -q --only-binary=:all: -r requirements.txt && ready; then ok=1; break; fi
  echo "  на этом Python библиотеки не встали — пробую следующий"
done <<< "$PYS"
[ -n "$ok" ] || { rm -rf .venv; echo "Не удалось поставить библиотеки ни на одном Python."; exit 1; }
if "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then
  "$PY" -m pip install -q --only-binary=:all: -r requirements-judge.txt || echo "Судья не поставился — проверка работает без него."
else
  echo "Python ниже 3.12 — судья не ставится, проверка работает без него."
fi
# библиотеки старой версии лежали в proto/.venv — больше не нужны
rm -rf ../proto/.venv
rmdir ../proto 2>/dev/null || true
echo "Библиотеки поставлены."

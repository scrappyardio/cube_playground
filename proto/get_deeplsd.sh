#!/usr/bin/env bash
# Ставит DeepLSD для прототипа: код, веса и зависимости (PyTorch для процессора, pytlsd).
# Запуск из корня репозитория после установки proto/requirements.txt в proto/.venv.
set -euo pipefail
D=proto/.deeplsd
mkdir -p "$D/weights"
[ -d "$D/repo" ] || git clone --depth 1 https://github.com/cvg/DeepLSD.git "$D/repo"
for w in md wireframe; do
  [ -s "$D/weights/deeplsd_$w.tar" ] || curl -L -o "$D/weights/deeplsd_$w.tar" "https://cvg-data.inf.ethz.ch/DeepLSD/deeplsd_$w.tar"
done
proto/.venv/bin/pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
proto/.venv/bin/pip install kornia omegaconf shapely pytlsd

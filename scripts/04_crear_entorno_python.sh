#!/usr/bin/env bash
# Crea un entorno virtual con pyzed + ultralytics + opencv.
# Uso: bash scripts/04_crear_entorno_python.sh [ruta_venv]   (por defecto ~/zed_venv)

set -euo pipefail

VENV="${1:-$HOME/zed_venv}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"

if [ ! -f /usr/local/zed/get_python_api.py ]; then
  echo "No se encontró /usr/local/zed/get_python_api.py → instala primero el ZED SDK (capítulo 3)."
  exit 1
fi

echo "[1/5] Creando entorno virtual en ${VENV}"
python3 -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --upgrade pip wheel setuptools

echo "[2/5] Dependencias base de pyzed"
pip install numpy cython requests

echo "[3/5] Instalando pyzed (coincide con tu ZED SDK)"
pushd "$(mktemp -d)" >/dev/null
python /usr/local/zed/get_python_api.py
popd >/dev/null

echo "[4/5] Instalando Ultralytics, PyTorch y OpenCV"
pip install -r "$REPO/python/requirements.txt"

echo "[5/5] Verificación"
python "$REPO/python/00_verificar_entorno.py" || true

echo
echo "Listo. En cada terminal nueva activa el entorno con:"
echo "  source ${VENV}/bin/activate"

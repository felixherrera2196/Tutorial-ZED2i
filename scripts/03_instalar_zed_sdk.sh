#!/usr/bin/env bash
# Instala el ZED SDK a partir del archivo .zstd.run descargado de stereolabs.com
# Uso: bash scripts/03_instalar_zed_sdk.sh ~/Descargas/ZED_SDK_Ubuntu22_cuda12.8_tensorrt10.9_v5.x.x.zstd.run [silent]
#   - Sin "silent": instalador interactivo (recomendado la primera vez).
#   - Con "silent": instala todo por defecto EXCEPTO la API de Python (la ponemos en el venv).

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Uso: $0 <ruta/al/ZED_SDK_*.zstd.run> [silent]"
  exit 1
fi

RUN="$1"
MODO="${2:-}"

if [ ! -f "$RUN" ]; then echo "No existe: $RUN"; exit 1; fi
if [ "$(id -u)" -eq 0 ]; then
  echo "No ejecutes este script con sudo: el instalador del SDK debe correr como usuario normal."
  exit 1
fi

NOMBRE=$(basename "$RUN")
CUDA_REQ=$(echo "$NOMBRE" | grep -o 'cuda[0-9]*\.[0-9]*' | sed 's/cuda//' || true)
echo "Instalador: $NOMBRE"
echo "CUDA requerido por este instalador: ${CUDA_REQ:-desconocido}"
if command -v nvcc >/dev/null 2>&1; then
  CUDA_ACT=$(nvcc --version | grep -o 'release [0-9.]*' | awk '{print $2}')
  echo "CUDA instalado (nvcc): $CUDA_ACT"
  if [ -n "$CUDA_REQ" ] && [ "$CUDA_REQ" != "$CUDA_ACT" ]; then
    echo "AVISO: no coinciden. El instalador puede ofrecer instalar CUDA ${CUDA_REQ}."
  fi
fi

echo "[1/3] Dependencias..."
sudo apt update
sudo apt -y install zstd python3-pip python3-venv

echo "[2/3] Ejecutando instalador..."
chmod +x "$RUN"
if [ "$MODO" = "silent" ]; then
  "$RUN" -- silent skip_python
else
  echo "Sugerencias: acepta dependencias, AI module, samples y tools."
  echo "             Responde 'n' a la Python API (la instalamos en el venv con scripts/04)."
  "$RUN"
fi

echo "[3/3] Listo."
echo "Reinicia la computadora (reglas udev de cámara y sensores):  sudo reboot"
echo "Después conecta la cámara y ejecuta:                         ZED_Diagnostic"

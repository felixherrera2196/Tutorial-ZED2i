#!/usr/bin/env bash
# Instala el ZED SDK a partir del archivo .zstd.run descargado de stereolabs.com
# Configuración oficial: Ubuntu 24 / CUDA 13 / TensorRT 11.
# Uso: bash scripts/03_instalar_zed_sdk.sh ~/Descargas/ZED_SDK_Ubuntu24_cuda13*.zstd.run [silent]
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

# Validar que sea el instalador oficial del proyecto
PROBLEMAS=0
echo "$NOMBRE" | grep -q "Ubuntu24" || { echo "AVISO: el instalador no es para Ubuntu 24."; PROBLEMAS=1; }
[[ "${CUDA_REQ:-}" == 13* ]] || { echo "AVISO: el instalador no es de CUDA 13 (es ${CUDA_REQ:-?})."; PROBLEMAS=1; }
if echo "$NOMBRE" | grep -qi "tensorrt"; then
  echo "$NOMBRE" | grep -qi "tensorrt11" || { echo "AVISO: el instalador no es de TensorRT 11."; PROBLEMAS=1; }
fi
if [ "$PROBLEMAS" -ne 0 ]; then
  echo "La configuración oficial del proyecto es: Ubuntu 24 / CUDA 13 / TensorRT 11."
  read -r -p "¿Seguro que quieres continuar con este instalador? [s/N] " r
  [[ "$r" =~ ^[sS]$ ]] || exit 1
fi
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

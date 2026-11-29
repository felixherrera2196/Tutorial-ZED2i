#!/usr/bin/env bash
# Instala el CUDA Toolkit (sin tocar el driver) desde el repositorio oficial de NVIDIA.
# Usa la versión que indique el nombre del instalador del ZED SDK (…_cuda12.8_…).
# Uso: bash scripts/02_instalar_cuda.sh 12.8

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Uso: $0 <version_cuda>   (ej. 12.8)"
  echo "Mira la versión en el nombre del instalador del ZED SDK que descargaste."
  exit 1
fi

VERSION="$1"                  # 12.8
PAQUETE="cuda-toolkit-${VERSION/./-}"   # cuda-toolkit-12-8

if [ ! -f /etc/lsb-release ]; then
  echo "Este script es para Ubuntu."; exit 1
fi
. /etc/lsb-release
UBUNTU_VERSION="ubuntu${DISTRIB_RELEASE/./}"
ARCH="x86_64"
[ "$(uname -m)" = "aarch64" ] && ARCH="sbsa"

if [ -f /etc/nv_tegra_release ]; then
  echo "Jetson detectado: CUDA viene con JetPack, no lo instales con este script."; exit 1
fi

echo "[1/4] Repositorio CUDA para ${UBUNTU_VERSION}/${ARCH}"
TMP=$(mktemp -d)
wget -q --show-progress -O "${TMP}/cuda-keyring.deb" \
  "https://developer.download.nvidia.com/compute/cuda/repos/${UBUNTU_VERSION}/${ARCH}/cuda-keyring_1.1-1_all.deb"
sudo dpkg -i "${TMP}/cuda-keyring.deb"
sudo apt-get update

echo "[2/4] Instalando ${PAQUETE} (solo toolkit, no cambia el driver)..."
sudo apt-get -y install "${PAQUETE}"

echo "[3/4] Agregando CUDA al PATH en ~/.bashrc (si no estaba)..."
if ! grep -q '/usr/local/cuda/bin' ~/.bashrc; then
  {
    echo ''
    echo '# CUDA (agregado por Tutorial-ZED2i)'
    echo 'export PATH=/usr/local/cuda/bin:$PATH'
    echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:${LD_LIBRARY_PATH:-}'
  } >> ~/.bashrc
fi
export PATH=/usr/local/cuda/bin:$PATH

echo "[4/4] Verificación:"
nvcc --version | tail -n 2
ls -l /usr/local/cuda

echo
echo "Listo. Abre una terminal nueva (o 'source ~/.bashrc') para que el PATH quede activo."

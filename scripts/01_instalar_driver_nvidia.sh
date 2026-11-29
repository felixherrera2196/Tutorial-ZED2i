#!/usr/bin/env bash
# Instala el driver NVIDIA recomendado por Ubuntu.
# Uso: bash scripts/01_instalar_driver_nvidia.sh            (driver recomendado)
#      bash scripts/01_instalar_driver_nvidia.sh 580        (rama específica: nvidia-driver-580)

set -euo pipefail

RAMA="${1:-}"

if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
  echo "Ya hay un driver NVIDIA funcionando:"
  nvidia-smi --query-gpu=name,driver_version --format=csv
  read -r -p "¿Quieres continuar de todos modos? [s/N] " r
  [[ "$r" =~ ^[sS]$ ]] || exit 0
fi

echo "[1/4] Actualizando paquetes..."
sudo apt update
sudo apt -y upgrade

echo "[2/4] Instalando herramientas de compilación y headers del kernel..."
sudo apt -y install build-essential dkms "linux-headers-$(uname -r)" ubuntu-drivers-common

echo "[3/4] Drivers disponibles para tu GPU:"
ubuntu-drivers devices || true

if [ -n "$RAMA" ]; then
  echo "[4/4] Instalando nvidia-driver-${RAMA}..."
  sudo apt -y install "nvidia-driver-${RAMA}"
else
  echo "[4/4] Instalando el driver recomendado..."
  sudo ubuntu-drivers install
fi

if command -v mokutil >/dev/null 2>&1 && mokutil --sb-state 2>/dev/null | grep -qi enabled; then
  echo
  echo "AVISO: Secure Boot está ACTIVADO."
  echo "Al reiniciar aparecerá una pantalla azul 'Perform MOK management':"
  echo "  Enroll MOK → Continue → Yes → escribe la contraseña que pusiste → Reboot"
fi

echo
echo "Listo. Reinicia la computadora con:  sudo reboot"
echo "Después verifica con:                nvidia-smi"

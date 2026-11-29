#!/usr/bin/env bash
# Crea el atajo "nvrun" en ~/.bashrc para laptops con gráficos híbridos (modo on-demand).
# "nvrun <programa>" ejecuta ese programa usando la GPU NVIDIA para OpenGL, sin cambiar
# el modo del sistema (se conserva la batería). Ver docs/01_driver_nvidia.md, sección 1.6.
#
# Uso:  bash scripts/05_crear_alias_nvrun.sh
#       source ~/.bashrc
#       nvrun ZED_Diagnostic

set -euo pipefail

LINEA="alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'"

if grep -q "alias nvrun=" ~/.bashrc 2>/dev/null; then
  echo "[OK] El atajo 'nvrun' ya existe en ~/.bashrc:"
  grep "alias nvrun=" ~/.bashrc
else
  {
    echo ''
    echo '# Ejecutar un programa con la GPU NVIDIA (laptops con gráficos híbridos) — Tutorial-ZED2i'
    echo "$LINEA"
  } >> ~/.bashrc
  echo "[OK] Atajo 'nvrun' agregado a ~/.bashrc"
fi

echo
echo "Para usarlo en ESTA terminal ejecuta:   source ~/.bashrc"
echo "(las terminales nuevas ya lo tendrán)"
echo
echo "Ejemplos:"
echo "  nvrun ZED_Diagnostic"
echo "  nvrun ZED_Explorer        # o ZED_Studio"
echo "  nvrun ZED_Depth_Viewer"
echo "  nvrun glxinfo | grep 'OpenGL vendor'   # debe decir NVIDIA"

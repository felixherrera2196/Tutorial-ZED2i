#!/usr/bin/env bash
# Revisa el estado del sistema para usar la ZED 2i: SO, GPU, driver, CUDA, ZED SDK, cámara, Python.
# Uso: bash scripts/00_verificar_sistema.sh

set -u

VERDE="\033[32m"; ROJO="\033[31m"; AMARILLO="\033[33m"; NC="\033[0m"
ok()   { echo -e "  ${VERDE}[OK]${NC}    $*"; }
mal()  { echo -e "  ${ROJO}[FALTA]${NC} $*"; }
aviso(){ echo -e "  ${AMARILLO}[AVISO]${NC} $*"; }
titulo(){ echo; echo "== $* =="; }

titulo "Sistema operativo"
if [ -f /etc/lsb-release ]; then
  . /etc/lsb-release
  case "${DISTRIB_RELEASE:-}" in
    24.04) ok "Ubuntu ${DISTRIB_RELEASE} (versión oficial del proyecto)";;
    *) aviso "Ubuntu ${DISTRIB_RELEASE:-desconocido}: el proyecto usa Ubuntu 24.04";;
  esac
else
  aviso "No parece Ubuntu"
fi
echo "         Kernel: $(uname -r)   Arquitectura: $(uname -m)"
if [ -f /etc/nv_tegra_release ]; then
  aviso "Jetson detectado: $(head -n1 /etc/nv_tegra_release) — usa el SDK para JetPack/L4T"
fi

titulo "GPU NVIDIA"
if lspci 2>/dev/null | grep -qi nvidia; then
  ok "$(lspci | grep -i nvidia | grep -i -m1 'vga\|3d\|display' | sed 's/^[^ ]* [^:]*: //')"
else
  mal "No se detectó GPU NVIDIA con lspci"
fi

titulo "Driver NVIDIA"
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
  DRV=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -n1)
  GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -n1)
  MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader | head -n1)
  CC=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -n1)
  MAXCUDA=$(nvidia-smi | grep -o 'CUDA Version: [0-9.]*' | awk '{print $3}')
  ok "Driver ${DRV} — ${GPU} — ${MEM}"
  echo "         CUDA máxima soportada por el driver: ${MAXCUDA:-?}"
  if [ -n "${MAXCUDA:-}" ] && [ "${MAXCUDA%%.*}" -ge 13 ] 2>/dev/null; then
    ok "El driver soporta CUDA 13 (requerido por el proyecto)"
  else
    mal "El driver no soporta CUDA 13 → instala driver 580 o superior (capítulo 1)"
  fi
  if [ -n "${CC:-}" ]; then
    if awk "BEGIN{exit !(${CC} >= 7.5)}"; then
      ok "Compute Capability ${CC} (>= 7.5)"
    else
      aviso "Compute Capability ${CC} (< 7.5): las versiones recientes del ZED SDK no la soportan"
    fi
  fi
else
  mal "nvidia-smi no funciona → capítulo 1 (driver)"
fi
if lsmod | grep -q '^nouveau'; then
  aviso "El driver libre 'nouveau' está cargado"
fi
if command -v prime-select >/dev/null 2>&1; then
  MODO=$(prime-select query 2>/dev/null)
  echo "         Modo PRIME (gráficos híbridos): ${MODO:-?}"
fi
if command -v glxinfo >/dev/null 2>&1; then
  GLV=$(glxinfo 2>/dev/null | grep "OpenGL vendor" | sed 's/.*: //')
  if echo "$GLV" | grep -qi nvidia; then
    ok "OpenGL usa la NVIDIA (${GLV})"
  else
    aviso "OpenGL usa '${GLV:-?}', no la NVIDIA. Las herramientas de Stereolabs pueden fallar:"
    echo "         usa 'nvrun ZED_Diagnostic' (crea el atajo con: bash scripts/05_crear_alias_nvrun.sh)"
    echo "         o 'sudo prime-select nvidia' (capítulo 1.6)"
    if __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia glxinfo 2>/dev/null | grep "OpenGL vendor" | grep -qi nvidia; then
      ok "Con las variables de PRIME offload sí usa la NVIDIA (forma A del capítulo 1.6 funcionará)"
    fi
  fi
else
  aviso "glxinfo no instalado (sudo apt install mesa-utils) — no se pudo revisar OpenGL"
fi
if command -v mokutil >/dev/null 2>&1; then
  echo "         Secure Boot: $(mokutil --sb-state 2>/dev/null | head -n1)"
fi

titulo "CUDA Toolkit"
if command -v nvcc >/dev/null 2>&1; then
  NVCC_VER=$(nvcc --version | grep -o 'release [0-9.]*' | awk '{print $2}')
  if [[ "$NVCC_VER" == 13* ]]; then
    ok "nvcc ${NVCC_VER} (CUDA 13, correcto)"
  else
    aviso "nvcc ${NVCC_VER}: el proyecto usa CUDA 13 (revisa 'sudo update-alternatives --config cuda')"
  fi
elif [ -x /usr/local/cuda/bin/nvcc ]; then
  aviso "CUDA instalado en /usr/local/cuda pero no está en el PATH (capítulo 2, paso 4)"
else
  mal "No se encontró nvcc → capítulo 2 (CUDA) o deja que el instalador del ZED SDK lo instale"
fi
ls -d /usr/local/cuda-* 2>/dev/null | sed 's/^/         Instalado: /'

titulo "ZED SDK"
if [ -d /usr/local/zed ]; then
  VER=""
  if [ -f /usr/local/zed/include/sl/Camera.hpp ]; then
    MA=$(grep -m1 'define ZED_SDK_MAJOR_VERSION' /usr/local/zed/include/sl/Camera.hpp | awk '{print $3}')
    MI=$(grep -m1 'define ZED_SDK_MINOR_VERSION' /usr/local/zed/include/sl/Camera.hpp | awk '{print $3}')
    PA=$(grep -m1 'define ZED_SDK_PATCH_VERSION' /usr/local/zed/include/sl/Camera.hpp | awk '{print $3}')
    [ -n "$MA" ] && VER="${MA}.${MI}.${PA}"
  fi
  ok "Instalado en /usr/local/zed ${VER:+(v$VER)}"
  case "$VER" in
    5.5.*) ok "Versión 5.5.x (la oficial del proyecto)";;
    5.6.*) mal "ZED SDK ${VER}: la 5.6 dio profundidad defectuosa → instala encima la 5.5.1 (capítulo 3.1)";;
    "") ;;
    *) aviso "ZED SDK ${VER}: el proyecto usa la 5.5.1 (capítulo 3.1)";;
  esac
  echo "         Herramientas: $(ls /usr/local/zed/tools 2>/dev/null | tr '\n' ' ')"
  if ls /usr/local/zed/settings/SN*.conf >/dev/null 2>&1; then
    ok "Calibración: $(ls /usr/local/zed/settings/SN*.conf | xargs -n1 basename | tr '\n' ' ')"
  else
    aviso "Sin archivo de calibración aún (se descarga al abrir la cámara con internet)"
  fi
else
  mal "ZED SDK no instalado → capítulo 3"
fi

titulo "Cámara ZED (USB)"
if lsusb 2>/dev/null | grep -qi '2b03'; then
  lsusb | grep -i '2b03' | sed 's/^/         /'
  ok "Dispositivo Stereolabs detectado"
  echo "         Revisa con 'lsusb -t' que la cámara esté a 5000M o más (USB 3)."
else
  aviso "No se detecta ninguna ZED conectada (vendor 2b03)"
fi

titulo "Python"
PY=python3
if [ -n "${VIRTUAL_ENV:-}" ]; then
  ok "Entorno virtual activo: ${VIRTUAL_ENV}"
  PY=python
else
  aviso "No hay entorno virtual activo (source ~/zed_venv/bin/activate)"
fi
echo "         $($PY --version 2>&1)"
for mod in numpy cv2 pyzed.sl torch ultralytics; do
  if $PY -c "import ${mod}" >/dev/null 2>&1; then
    ok "módulo ${mod}"
  else
    mal "módulo ${mod}"
  fi
done
if $PY -c "import torch" >/dev/null 2>&1; then
  $PY - <<'EOF'
import torch
print("         PyTorch", torch.__version__, "| CUDA disponible:", torch.cuda.is_available())
EOF
fi

echo
echo "Listo. Revisa los [FALTA] y [AVISO] y ve al capítulo correspondiente en docs/."

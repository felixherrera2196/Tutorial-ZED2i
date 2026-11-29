# 2. CUDA

CUDA es la plataforma de NVIDIA para hacer cómputo en la GPU. El ZED SDK la usa para calcular la profundidad, la nube de puntos, el tracking y los modelos de IA.

## 2.1 La regla de oro: CUDA lo decide el instalador del ZED SDK

Stereolabs publica **un instalador por combinación** de Ubuntu + CUDA (+ TensorRT). El nombre del archivo te lo dice todo:

```
ZED_SDK_Ubuntu22_cuda12.8_tensorrt10.9_v5.x.x.zstd.run
          │          │           │          └── versión del SDK
          │          │           └───────────── TensorRT con el que fue compilado
          │          └───────────────────────── CUDA que necesitas instalar
          └──────────────────────────────────── versión de Ubuntu
```

**Por lo tanto, el orden correcto es:**

1. Ve a la página de descargas: <https://www.stereolabs.com/developers/release>
2. Elige tu Ubuntu (22 o 24) y mira qué versiones de CUDA ofrecen.
3. Elige una versión de CUDA que tu **driver soporte** (la de `nvidia-smi` debe ser ≥).
4. Descarga ese `.run` y guárdalo (lo usas en el capítulo 3).
5. Instala **exactamente ese CUDA mayor.menor** (ej. `12.8`).

## 2.2 Dos caminos

### Opción A — Dejar que el instalador del ZED SDK instale CUDA (la más fácil)

Si el instalador del SDK no encuentra CUDA, **te ofrece descargarlo e instalarlo**. Si eres principiante, puedes saltar directo al [capítulo 3](03_zed_sdk.md) y decir que sí cuando pregunte.

### Opción B — Instalar CUDA manualmente (recomendada si quieres control)

Paso a paso para Ubuntu (repositorio oficial de NVIDIA, método *deb network*):

**Paso 1.** Detecta tu versión de Ubuntu y arma el nombre del repo:

```bash
source /etc/lsb-release
UBUNTU_VERSION=ubuntu${DISTRIB_RELEASE/./}   # → ubuntu2204 o ubuntu2404
echo $UBUNTU_VERSION
```

**Paso 2.** Agrega el repositorio de NVIDIA:

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/${UBUNTU_VERSION}/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update
```

**Paso 3.** Instala **solo el toolkit** de la versión que pide tu instalador del SDK (ejemplo 12.8):

```bash
sudo apt-get -y install cuda-toolkit-12-8
```

> ⚠️ Diferencia importante entre paquetes:
> - `cuda-toolkit-12-8` → instala solo CUDA (**no toca tu driver**). ✅ Recomendado.
> - `cuda-12-8` → instala CUDA **y además un driver**, que puede reemplazar el que pusiste en el capítulo 1.
> - `cuda` (sin número) → la última versión disponible, que probablemente **no** coincida con el SDK. ❌ Evítalo.

**Paso 4.** Agrega CUDA al `PATH` (para que exista `nvcc`). Añade al final de `~/.bashrc`:

```bash
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

`/usr/local/cuda` es un enlace simbólico a la versión activa (ej. `/usr/local/cuda-12.8`).

**O con el script del repo:**

```bash
bash scripts/02_instalar_cuda.sh 12.8
```

## 2.3 Verificación

```bash
nvcc --version          # debe decir "release 12.8" (o la que instalaste)
ls -l /usr/local/cuda   # debe apuntar a cuda-12.8
nvidia-smi              # la "CUDA Version" de arriba debe ser >= 12.8
```

Prueba opcional (compilar y correr un programa en la GPU):

```bash
cat > /tmp/hola.cu <<'EOF'
#include <cstdio>
__global__ void k(){ printf("Hola desde el hilo %d de la GPU\n", threadIdx.x); }
int main(){ k<<<1,4>>>(); cudaDeviceSynchronize(); return 0; }
EOF
nvcc /tmp/hola.cu -o /tmp/hola && /tmp/hola
```

Debe imprimir 4 líneas "Hola desde el hilo ...".

## 2.4 ¿Tengo varias versiones de CUDA?

Puedes tener `/usr/local/cuda-12.6` y `/usr/local/cuda-12.8` a la vez. El SDK usa la que le corresponde. Para cambiar la activa:

```bash
sudo update-alternatives --config cuda
```

## 2.5 ¿Y PyTorch / YOLO? ¿Usan este CUDA?

No necesariamente. `pip install torch` (que instala Ultralytics) **trae sus propias librerías CUDA** dentro del paquete. Solo necesita un **driver** suficientemente nuevo. Por eso es normal tener CUDA 12.8 para el ZED SDK y PyTorch con CUDA 12.x distinto: conviven sin problema. Lo verificamos en el capítulo 6.

## 2.6 Jetson

En Jetson **no instales CUDA a mano**: viene con JetPack. Descarga el ZED SDK para tu versión de JetPack/L4T (`cat /etc/nv_tegra_release`).

---

✅ **Listo para continuar cuando:** `nvcc --version` muestra la versión que pide tu instalador del ZED SDK (o elegiste la opción A).

➡️ Siguiente: [3. ZED SDK](03_zed_sdk.md)

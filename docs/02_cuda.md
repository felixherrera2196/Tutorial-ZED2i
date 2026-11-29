# 2. CUDA

CUDA es la plataforma de NVIDIA para hacer cómputo en la GPU. El ZED SDK la usa para calcular la profundidad, la nube de puntos, el tracking y los modelos de IA.

## 2.1 La versión de este proyecto: CUDA 13 + TensorRT 11

Stereolabs publica **un instalador del ZED SDK por cada combinación** de Ubuntu + CUDA + TensorRT. Para Ubuntu 24 verás varias filas con el mismo nombre ("ZED SDK for Ubuntu 24 5.x"); solo cambian las columnas de CUDA y TensorRT:

| CUDA | TensorRT | ¿Usar en este proyecto? |
|------|----------|-------------------------|
| **13** | **11** | ✅ **SÍ — esta es la oficial** |
| 13 | 10 | ❌ No |
| 12 | 11 | ❌ No |
| 12 | 10 | ❌ No |

> **¿Por qué no CUDA 12, si también funciona en la PC?** Porque este proyecto se diseñó para pasar después a la plataforma final del robot, que usa CUDA 13. Si todos desarrollan con **CUDA 13 + TensorRT 11**, lo que funciona en la PC funciona igual allá y no hay sorpresas de versiones. **No cambies esta combinación.**

**El orden correcto es:**

1. Verifica que tu driver soporte CUDA 13: `nvidia-smi` debe decir `CUDA Version: 13.x` (capítulo 1).
2. Ve a la página de descargas: <https://www.stereolabs.com/developers/release>
3. En la sección **Ubuntu 24**, descarga la fila **CUDA 13 / TensorRT 11**.
4. Guarda el `.run` en `~/Descargas` (lo usas en el capítulo 3).
5. Instala CUDA 13 con la opción A (lo instala el SDK) o con la opción B (manual), usando **exactamente el 13.X** que indique el nombre del archivo descargado (`..._cuda13.X_...`).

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

**Paso 3.** Instala **solo el toolkit** de CUDA 13 con el número exacto que trae el nombre de tu instalador del SDK. Reemplaza `X` por ese número (ej. si el archivo dice `cuda13.0`, usa `cuda-toolkit-13-0`):

```bash
sudo apt-get -y install cuda-toolkit-13-X
```

> ⚠️ Diferencia importante entre paquetes:
> - `cuda-toolkit-13-X` → instala solo CUDA (**no toca tu driver**). ✅ Recomendado.
> - `cuda-13-X` → instala CUDA **y además un driver**, que puede reemplazar el que pusiste en el capítulo 1.
> - `cuda` (sin número) → la última versión disponible, que probablemente **no** coincida con el SDK. ❌ Evítalo.

**Paso 4.** Agrega CUDA al `PATH` (para que exista `nvcc`). Añade al final de `~/.bashrc`:

```bash
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

`/usr/local/cuda` es un enlace simbólico a la versión activa (ej. `/usr/local/cuda-13.X`).

**O con el script del repo:**

```bash
bash scripts/02_instalar_cuda.sh 13.X    # X = el número del nombre de tu instalador del SDK
```

## 2.3 Verificación

```bash
nvcc --version          # debe decir "release 13.X"
ls -l /usr/local/cuda   # debe apuntar a cuda-13.X
nvidia-smi              # la "CUDA Version" de arriba debe ser >= 13.X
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

Puedes tener, por ejemplo, `/usr/local/cuda-12.8` (de otro proyecto) y `/usr/local/cuda-13.X` a la vez. El ZED SDK usa la suya. Para este proyecto, la activa debe ser la 13. Para cambiarla:

```bash
sudo update-alternatives --config cuda
```

## 2.5 ¿Y PyTorch / YOLO? ¿Usan este CUDA?

No necesariamente. `pip install torch` (que instala Ultralytics) **trae sus propias librerías CUDA** dentro del paquete. Solo necesita un **driver** suficientemente nuevo. Desde PyTorch 2.11, el paquete de PyPI ya viene con **CUDA 13.0**, así que con `pip install ultralytics` todo el proyecto queda en la serie 13. Aunque la versión menor no coincida exactamente con la del ZED SDK (ej. 13.0 vs 13.2), conviven sin problema. Lo verificamos en el capítulo 6.

## 2.6 Jetson

En Jetson **no instales CUDA a mano**: viene con JetPack. Descarga el ZED SDK para tu versión de JetPack/L4T (`cat /etc/nv_tegra_release`).

---

✅ **Listo para continuar cuando:** descargaste el instalador **Ubuntu 24 / CUDA 13 / TensorRT 11** y `nvcc --version` muestra 13.X (o elegiste la opción A y dejarás que el SDK instale CUDA 13).

➡️ Siguiente: [3. ZED SDK](03_zed_sdk.md)

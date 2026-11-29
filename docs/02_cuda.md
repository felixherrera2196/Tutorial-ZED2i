# 2. CUDA

CUDA es la plataforma de NVIDIA para hacer cómputo en la GPU. El ZED SDK la usa para calcular la profundidad, la nube de puntos, el tracking y los modelos de IA.

## 2.1 La versión de este proyecto: ZED SDK 5.5.1 + CUDA 13 + TensorRT 10

Stereolabs publica **un instalador del ZED SDK por cada combinación** de Ubuntu + CUDA + TensorRT. En la página de cada versión, para Ubuntu 24 verás varias filas con el mismo nombre; solo cambian las columnas de CUDA y TensorRT:

| ZED SDK | CUDA | TensorRT | ¿Usar en este proyecto? |
|---------|------|----------|-------------------------|
| **5.5** | **13** | **10** | ✅ **SÍ — esta es la oficial** |
| 5.5 | 13 | 11 | ❌ No |
| 5.5 | 12 | 10 / 11 | ❌ No |
| 5.6 | cualquiera | cualquiera | ❌ **No** — profundidad defectuosa en nuestras pruebas (ver capítulo 3) |

El archivo correcto se llama:

```
ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
          │         │           │            └── ZED SDK 5.5.1
          │         │           └─────────────── TensorRT 10.13
          │         └─────────────────────────── CUDA 13.0
          └───────────────────────────────────── Ubuntu 24
```

> **¿Por qué CUDA 13 y no 12?** Porque este proyecto se diseñó para pasar después a la plataforma final del robot, que usa CUDA 13. Si todos desarrollan con CUDA 13, lo que funciona en la PC funciona igual allá. **No cambies esta combinación.**

**El orden correcto es:**

1. Verifica que tu driver soporte CUDA 13: `nvidia-smi` debe decir `CUDA Version: 13.x` (capítulo 1).
2. Descarga el instalador **desde la página de la versión 5.5**: <https://www.stereolabs.com/en-mx/developers/release/5.5> → sección **Ubuntu 24** → fila **CUDA 13 / TensorRT 10**. (La página principal de descargas muestra la 5.6: no es la que queremos.)
3. Guarda el `.run` en `~/Descargas` (lo usas en el capítulo 3).
4. Instala CUDA 13 con la opción A (lo instala el SDK — recomendada) o con la opción B (manual).

## 2.2 Dos caminos

### Opción A — Dejar que el instalador del ZED SDK instale CUDA (la más fácil)

Si el instalador del SDK no encuentra CUDA, **te ofrece descargarlo e instalarlo**. Si eres principiante, puedes saltar directo al [capítulo 3](03_zed_sdk.md) y decir que sí cuando pregunte.

> 📌 **Dos cosas que pasan con la opción A (son normales):**
>
> 1. **Puede instalar una versión menor más nueva de CUDA 13** (por ejemplo `/usr/local/cuda-13.5`) aunque el instalador diga `cuda13.0`. Así nos pasó y **funciona bien**: la librería del ZED SDK solo depende directamente de `libcuda.so` (la del driver), no del toolkit de `/usr/local`. `ZED_Diagnostic` puede mostrar `CUDA version: V13.5…`; no pasa nada.
> 2. **No agrega CUDA al `PATH`**, así que `nvcc` "no se encuentra". Haz el **paso 4 de la opción B** (agregar el `PATH`) aunque hayas usado la opción A.
>
> ⚠️ Si la terminal te sugiere `sudo apt install nvidia-cuda-toolkit`, **NO lo hagas**: ese es el CUDA viejo de los repositorios de Ubuntu, no el de NVIDIA, y mezcla versiones.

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

**Paso 3.** Instala **solo el toolkit** de CUDA 13.0 (la versión del nombre del instalador, `cuda13.0`):

```bash
sudo apt-get -y install cuda-toolkit-13-0
```

> ⚠️ Diferencia importante entre paquetes:
> - `cuda-toolkit-13-0` → instala solo CUDA (**no toca tu driver**). ✅ Recomendado.
> - `cuda-13-0` → instala CUDA **y además un driver**, que puede reemplazar el que pusiste en el capítulo 1.
> - `cuda` (sin número) → la última versión disponible, que probablemente **no** coincida con el SDK. ❌ Evítalo.

**Paso 4.** Agrega CUDA al `PATH` (para que exista `nvcc`). Añade al final de `~/.bashrc`:

```bash
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

`/usr/local/cuda` es un enlace simbólico a la versión activa (ej. `/usr/local/cuda-13.0`, o `cuda-13.5` si lo instaló el SDK).

**O con el script del repo:**

```bash
bash scripts/02_instalar_cuda.sh 13.0
```

## 2.3 Verificación

```bash
nvcc --version          # debe decir "release 13.x" (13.0, o 13.5 si lo instaló el SDK)
ls -ld /usr/local/cuda* # debe existir una carpeta cuda-13.x
nvidia-smi              # la "CUDA Version" de arriba debe ser 13.x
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

Puedes tener, por ejemplo, `/usr/local/cuda-12.8` (de otro proyecto) y `/usr/local/cuda-13.0` a la vez. El ZED SDK usa la suya. Para este proyecto, la activa debe ser la 13. Para cambiarla:

```bash
sudo update-alternatives --config cuda
```

## 2.5 ¿Y PyTorch / YOLO? ¿Usan este CUDA?

No necesariamente. `pip install torch` (que instala Ultralytics) **trae sus propias librerías CUDA** dentro del paquete. Solo necesita un **driver** suficientemente nuevo. Desde PyTorch 2.11, el paquete de PyPI ya viene con **CUDA 13.0**, así que con `pip install ultralytics` todo el proyecto queda en la serie 13. Aunque la versión menor no coincida exactamente con la del ZED SDK (ej. 13.0 vs 13.2), conviven sin problema. Lo verificamos en el capítulo 6.

## 2.6 Jetson

En Jetson **no instales CUDA a mano**: viene con JetPack. Para la **Jetson Thor del robot** usa JetPack 7.2 (CUDA 13.2) y el ZED SDK 5.5 para L4T 39.2: todo el procedimiento está en el [capítulo 9](09_jetson_thor.md).

---

✅ **Listo para continuar cuando:** descargaste `ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run` y `nvcc --version` muestra 13.x (o elegiste la opción A y dejarás que el SDK instale CUDA 13).

➡️ Siguiente: [3. ZED SDK](03_zed_sdk.md)

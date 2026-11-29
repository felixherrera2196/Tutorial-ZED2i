# ZED 2i desde cero — Tutorial paso a paso (en español)

Guía práctica para poner a funcionar una cámara estéreo **Stereolabs ZED 2i** desde una PC con Ubuntu recién instalada hasta un **detector YOLO en Python que te dice dónde está cada objeto en 3D** (X, Y, Z en metros).

> 🗺️ **Hoja de ruta**: esta versión cubre hasta YOLO + Python. La integración con **ROS 2** se agregará en una fase posterior (ver [Roadmap](#roadmap)).

---

## ¿Qué vas a lograr?

```
 PC con GPU NVIDIA
   │
   ├─ 1. Driver NVIDIA ──────────► nvidia-smi funciona
   ├─ 2. CUDA Toolkit ───────────► nvcc --version funciona
   ├─ 3. ZED SDK ────────────────► ZED_Diagnostic sale en verde
   ├─ 4. Herramientas Stereolabs ► ves imagen, profundidad, nube de puntos, IMU
   ├─ 5. Calibración ────────────► verificas / restauras / recalibras
   ├─ 6. API de Python (pyzed) ──► tus propios scripts leen la cámara
   └─ 7. YOLO + ZED ─────────────► "persona a 2.35 m  (X=-0.41, Y=0.12, Z=2.31)"
```

## Índice del tutorial

Síguelo **en orden**; cada capítulo termina con una verificación para que sepas que puedes pasar al siguiente.

| # | Capítulo | Qué haces |
|---|----------|-----------|
| 0 | [Requisitos de hardware](docs/00_requisitos.md) | Revisar GPU, USB 3, sistema operativo |
| 1 | [Driver de la tarjeta NVIDIA](docs/01_driver_nvidia.md) | Instalar y verificar el driver |
| 2 | [CUDA](docs/02_cuda.md) | Elegir e instalar la versión correcta de CUDA |
| 3 | [ZED SDK](docs/03_zed_sdk.md) | Instalar el SDK y validar con ZED Diagnostic |
| 4 | [Herramientas de Stereolabs](docs/04_herramientas_stereolabs.md) | ZED Explorer/Studio, Depth Viewer, Sensor Viewer, ZEDfu, grabación SVO |
| 5 | [Calibración](docs/05_calibracion.md) | Calibración de fábrica, autocalibración, ZED Calibration, IMU, OpenCV |
| 6 | [API de Python](docs/06_python_api.md) | Entorno virtual, `pyzed`, primeros scripts |
| 7 | [YOLO + ubicación 3D](docs/07_yolo_ubicacion_3d.md) | Ultralytics + OpenCV + nube de puntos |
| 8 | [Solución de problemas](docs/08_solucion_problemas.md) | Errores comunes y cómo arreglarlos |
| 9 | [Pasar a la Jetson Thor (robot)](docs/09_jetson_thor.md) | JetPack 7.2, ZED SDK 5.5 para L4T 39.2, PyTorch en Jetson |
| A | [Anexo: Windows](docs/anexo_windows.md) | Mismo flujo resumido para Windows |

## Estructura del repositorio

```
Tutorial-ZED2i/
├── README.md                  ← estás aquí
├── docs/                      ← el tutorial, capítulo por capítulo
├── scripts/                   ← ayudas de instalación/verificación (bash)
│   ├── 00_verificar_sistema.sh
│   ├── 01_instalar_driver_nvidia.sh
│   ├── 02_instalar_cuda.sh
│   ├── 03_instalar_zed_sdk.sh
│   ├── 04_crear_entorno_python.sh
│   └── 05_crear_alias_nvrun.sh   ← atajo nvrun para laptops con gráficos híbridos
└── python/                    ← ejemplos en Python
    ├── requirements.txt
    ├── zed_comun.py           ← funciones compartidas (abrir cámara, args, etc.)
    ├── 00_verificar_entorno.py
    ├── 01_hola_zed.py
    ├── 02_profundidad_click.py
    ├── 03_sensores_imu.py
    ├── 04_grabar_svo.py
    ├── 05_yolo_ubicacion_3d.py     ← detector principal (sencillo)
    └── 06_yolo_zed_tracking.py     ← versión avanzada con tracking del SDK
```

## Inicio rápido (si ya sabes lo que haces)

```bash
git clone https://github.com/felixherrera2196/Tutorial-ZED2i.git && cd Tutorial-ZED2i

bash scripts/00_verificar_sistema.sh          # ¿qué tengo instalado?
bash scripts/01_instalar_driver_nvidia.sh     # driver (reinicia después)
bash scripts/02_instalar_cuda.sh 13.0         # opcional: el instalador del ZED SDK puede instalar CUDA 13 por ti
bash scripts/03_instalar_zed_sdk.sh ~/Descargas/ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
bash scripts/04_crear_entorno_python.sh       # venv + pyzed + ultralytics + opencv
bash scripts/05_crear_alias_nvrun.sh          # solo laptops con 2 GPUs: atajo "nvrun" (cap. 1.6)

source ~/zed_venv/bin/activate
cd python
python 00_verificar_entorno.py
python 05_yolo_ubicacion_3d.py
```

## 💻 ¿Laptop con dos GPUs (Intel/AMD + NVIDIA)?

Si `ZED_Diagnostic` dice `Errors occurred` / `OpenGL default GPU appears incorrect`, tu instalación está bien: las herramientas gráficas están usando la gráfica integrada. Crea una vez el atajo `nvrun` y ábrelas con él:

```bash
echo "alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'" >> ~/.bashrc
source ~/.bashrc

nvrun ZED_Diagnostic
nvrun ZED_Depth_Viewer
```

> Con `nvrun` funcionan ZED_Diagnostic y ZED_Depth_Viewer. ZED_Explorer puede parpadear: para esa usa temporalmente `sudo prime-select nvidia`.

Así conservas la batería (modo `on-demand`). La alternativa de usar siempre la NVIDIA (`sudo prime-select nvidia`) y todos los detalles están en el [capítulo 1.6](docs/01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia).

## Configuración oficial del proyecto (no la cambies)

Este tutorial existe para que **cualquier persona pueda recrear exactamente el mismo entorno**. Usa esta combinación y no otra:

| Componente | Versión obligatoria |
|-----------|---------------------|
| Sistema operativo | **Ubuntu 24.04 LTS** (x86_64) |
| Driver NVIDIA | **580 o superior** (`nvidia-smi` debe mostrar "CUDA Version: 13.x") |
| CUDA | **13** |
| TensorRT | **10** (10.13) |
| ZED SDK | **5.5.1** — instalador `ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run` desde <https://www.stereolabs.com/en-mx/developers/release/5.5> |
| GPU | NVIDIA con **Compute Capability ≥ 7.5** (RTX 20xx o más nueva) |

> ⚠️ **NO uses el ZED SDK 5.6** (el que aparece primero en la página principal de descargas). En nuestras pruebas, con la misma laptop (RTX 4060), la misma cámara, la misma escena y los ajustes de fábrica, la **5.6 dio una profundidad casi vacía o llena de ruido**, mientras que la **5.5.1 la dio completa y estable**. Cambiar entre TensorRT 10 y 11 en la 5.6 no lo arregló. Detalles en el [capítulo 3](docs/03_zed_sdk.md#31-descargar-la-versión-correcta-551).
>
> Tampoco uses los instaladores de **CUDA 12**: el proyecto está estandarizado en **CUDA 13** para que todo lo que se desarrolle aquí sea compatible con la plataforma final. Si tienes CUDA 12 instalado de antes, no pasa nada: convive con CUDA 13 (ver capítulo 2).

**¿Vas a pasar el proyecto a la Jetson Thor del robot?** Ahí no se instala driver ni CUDA (vienen con **JetPack 7.2**) y se usa el ZED SDK **5.5 para L4T 39.2**. Todo en el [capítulo 9](docs/09_jetson_thor.md).

Windows 10/11: ver el [anexo](docs/anexo_windows.md) (solo como referencia; la plataforma oficial es Ubuntu 24.04).

## Roadmap

- [x] Driver NVIDIA, CUDA, ZED SDK
- [x] Herramientas de Stereolabs y calibración
- [x] API de Python
- [x] YOLO (Ultralytics) + OpenCV con posición 3D
- [x] Guía para pasar a la Jetson Thor (capítulo 9)
- [ ] **ROS 2** (`zed-ros2-wrapper`, tópicos, RViz2, nodo YOLO en ROS 2)
- [ ] Exportar YOLO a TensorRT para más FPS
- [ ] Entrenar YOLO con tus propias clases

## Licencia

MIT — ver [LICENSE](LICENSE). ZED, ZED SDK y ZED 2i son marcas de Stereolabs; este repositorio no es oficial.

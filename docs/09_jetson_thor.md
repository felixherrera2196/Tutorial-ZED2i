# 9. Pasar el proyecto a la Jetson Thor (robot)

Este capítulo es para cuando el proyecto ya funciona en la PC/laptop (capítulos 0–7) y se quiere llevar al **robot con NVIDIA Jetson Thor** (T5000 / AGX Thor). El **código de Python es el mismo**; lo que cambia es cómo se instala la base.

> Si solo trabajas en la PC, puedes saltarte este capítulo.

## 9.1 Qué cambia respecto a la PC

| Tema | PC / laptop (capítulos 1–6) | Jetson Thor |
|------|-----------------------------|-------------|
| Sistema operativo | Ubuntu 24.04 que instalas tú | **JetPack 7.2** (trae Ubuntu 24.04) |
| Driver NVIDIA | Lo instalas (capítulo 1) | **Viene con JetPack. No instales ninguno.** |
| CUDA | 13.x (capítulo 2) | **CUDA 13.2, viene con JetPack. No lo instales.** |
| TensorRT | Lo trae el SDK | Viene con JetPack |
| ZED SDK | 5.5.1 para "Ubuntu 24 / CUDA 13 / TensorRT 10" | **5.5 para "JetPack 7.2 (L4T 39.2)"** |
| Cambio de gráfica (`prime-select`) | Solo laptops con dos GPUs | **No aplica** (una sola GPU) |
| Modo de energía | — | Hay que ponerlo en máximo rendimiento (9.3) |
| PyTorch | `pip install` normal | Puede requerir ruedas especiales (9.6) |
| Modelos YOLO `.engine` (TensorRT) | Se exportan en la PC | **Se vuelven a exportar en la Thor** |

## 9.2 Paso 1 — Verificar la versión de JetPack

```bash
cat /etc/nv_tegra_release        # debe decir R39 (L4T 39.x) → JetPack 7.2
uname -m                         # aarch64
```

| Lo que ves | Qué significa | Qué hacer |
|------------|---------------|-----------|
| `R39`, revisión 2 o mayor | JetPack 7.2 o más nuevo | ✅ Continúa |
| `R38` | JetPack 7.0 / 7.1 | ⚠️ **Actualiza a JetPack 7.2** (ver abajo) |

**¿Por qué JetPack 7.2?** En JetPack 7.0 y 7.1 hay un bug de TensorRT que hacía que la profundidad NEURAL saliera **casi toda inválida, en franjas horizontales**. Stereolabs lo esquivó en el SDK 5.6, y recomienda JetPack 7.2 o más nuevo en Thor. Con JetPack 7.2 ese bug no aplica, así que podemos usar la **misma versión 5.5** que en la PC.

Para actualizar JetPack sigue la guía oficial de NVIDIA para Jetson Thor (instalación por ISO o SDK Manager). **Reinstalar JetPack borra el sistema**: respalda antes tu trabajo.

## 9.3 Paso 2 — Modo de máximo rendimiento

La Jetson arranca en un modo de energía que puede limitar la GPU. Para la cámara + YOLO conviene el máximo:

```bash
sudo nvpmodel -q           # muestra el modo actual
sudo nvpmodel -m 0         # modo 0 = MAXN (máximo rendimiento) en la mayoría de los módulos
sudo jetson_clocks         # fija relojes al máximo (se pierde al reiniciar)
```

> Revisa en `sudo nvpmodel -q` / la documentación de tu módulo que el modo 0 sea MAXN; en un robot con batería quizá prefieras un modo intermedio.

Para monitorear CPU/GPU/temperatura en vivo:

```bash
tegrastats
```

## 9.4 Paso 3 — Verificar CUDA (sin instalar nada)

```bash
ls -d /usr/local/cuda*
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
nvcc --version | tail -2   # debe decir release 13.x
```

> ⚠️ **No uses** `scripts/01_instalar_driver_nvidia.sh` ni `scripts/02_instalar_cuda.sh` en la Jetson (el script de CUDA se niega a correr si detecta Jetson). Tampoco instales `nvidia-cuda-toolkit` con apt.

## 9.5 Paso 4 — Instalar el ZED SDK 5.5 para JetPack 7.2

1. En la Thor (o en la PC y luego copias el archivo), entra a <https://www.stereolabs.com/en-mx/developers/release/5.5>.
2. Ve a la sección **Jetson** y descarga **JetPack 7.2 (L4T 39.2)** — "Jetson Orin and Thor".
   El archivo se llama parecido a `ZED_SDK_Tegra_L4T39.2_v5.5.x.zstd.run`. Debe decir **`L4T39.2`**.
3. Instala igual que en la PC (sin `sudo`, Python API = `n`):

   ```bash
   sudo apt install zstd python3-pip python3-venv
   chmod +x ZED_SDK_Tegra_L4T39.2_v5.5*.zstd.run
   ./ZED_SDK_Tegra_L4T39.2_v5.5*.zstd.run
   sudo reboot
   ```

   > El script `scripts/03_instalar_zed_sdk.sh` está pensado para el instalador de PC (avisará que no es "Ubuntu24"); en la Jetson ejecuta el `.run` directamente.

4. Conecta la ZED 2i a un puerto **USB 3** de la Thor y verifica (con internet la primera vez, para la calibración y los modelos de IA):

   ```bash
   ZED_Diagnostic -c
   ls /usr/local/zed/settings/      # debe aparecer SN<tu serial>.conf
   ```

   Si la Thor no tiene internet en el robot, copia desde la PC el archivo `/usr/local/zed/settings/SN<serial>.conf` (capítulo 5.2) y asegúrate de tener internet al menos en el primer arranque del SDK para descargar los modelos de IA.

## 9.6 Paso 5 — Validar la profundidad (¡no te lo saltes!)

Haz **la misma prueba que en la PC** (capítulo 3.1 y 4.2): `ZED_Depth_Viewer` en modo NEURAL con ajustes de fábrica, buena luz, objetos a 1–3 m. Debe verse completo y suave.

Si la Thor no tiene pantalla, graba un SVO en la PC (`python/04_grabar_svo.py`) y compáralo; o graba en la Thor y revisa el SVO en la PC.

**Si en la Thor la 5.5 se ve mal** (franjas, casi vacío, ruido):

1. Confirma que sea JetPack 7.2 (`cat /etc/nv_tegra_release`).
2. Prueba el **ZED SDK 5.6 para JetPack 7.2** instalándolo encima. El problema de la 5.6 que vimos fue en la **PC** (RTX 4060); en Jetson es otro binario y podría comportarse distinto.
3. Usa **la misma grabación SVO** para comparar 5.5 vs 5.6 de forma justa y deja documentado el resultado en este capítulo.

## 9.7 Paso 6 — Python, pyzed, PyTorch y YOLO

**Paso 6.1** — Entorno virtual (igual que en la PC; protege el Python del sistema, que en el robot también usará ROS 2):

```bash
python3 -m venv ~/zed_venv
source ~/zed_venv/bin/activate
python -m pip install --upgrade pip
pip install numpy cython requests
python /usr/local/zed/get_python_api.py
```

**Paso 6.2** — PyTorch con CUDA. **Instálalo ANTES que Ultralytics** y verifica que vea la GPU:

```bash
pip install torch torchvision
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

- Si imprime `True` → ✅ sigue al paso 6.3.
- Si imprime `False` → esa rueda no trae CUDA para Jetson. Desinstala (`pip uninstall -y torch torchvision`) e instala la versión de PyTorch **para Jetson / JetPack 7** que publica NVIDIA (ruedas o contenedores; consulta la documentación y foros de Jetson para JetPack 7.2). Repite la verificación hasta que salga `True`.

**Paso 6.3** — Ultralytics y OpenCV sin que reemplacen tu PyTorch:

```bash
cd Tutorial-ZED2i/python
pip install -r requirements.txt
python -c "import torch; print(torch.cuda.is_available())"   # debe seguir en True
python 00_verificar_entorno.py
```

Si después de este paso `torch.cuda.is_available()` cambió a `False`, pip reemplazó tu PyTorch: repite el paso 6.2 y luego `pip install ultralytics --no-deps` + las dependencias que falten.

**Paso 6.4** — Correr el detector:

```bash
python 05_yolo_ubicacion_3d.py --sin-ventana --sistema ros     # sin pantalla, coordenadas estilo ROS
```

**Paso 6.5** — Más FPS con TensorRT (recomendado en Jetson). Exporta **en la Thor** (un `.engine` solo sirve en la GPU y versión de TensorRT donde se creó):

```bash
yolo export model=yolo26n.pt format=engine quantize=16
python 05_yolo_ubicacion_3d.py --modelo yolo26n.engine --sin-ventana
```

## 9.8 Checklist final en la Thor

- [ ] `cat /etc/nv_tegra_release` → R39 (JetPack 7.2+)
- [ ] `sudo nvpmodel -q` → modo de rendimiento deseado; `jetson_clocks` aplicado
- [ ] `nvcc --version` → 13.x
- [ ] ZED SDK 5.5 para L4T 39.2 instalado; `ZED_Diagnostic -c` sin errores
- [ ] `SN<serial>.conf` en `/usr/local/zed/settings/`
- [ ] Profundidad validada (9.6)
- [ ] `torch.cuda.is_available()` → `True` dentro del venv
- [ ] `05_yolo_ubicacion_3d.py` reporta posiciones 3D coherentes

---

➡️ Siguiente fase (pendiente): integración con **ROS 2** en el robot.

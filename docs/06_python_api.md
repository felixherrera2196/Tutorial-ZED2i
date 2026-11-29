# 6. API de Python (`pyzed`)

`pyzed` es la librería de Python de Stereolabs. Es un *wrapper* del SDK en C++, así que **debe coincidir con la versión del ZED SDK instalada**. Por eso no se instala con un simple `pip install pyzed` desde PyPI: se instala con el script `get_python_api.py` que viene con el SDK.

> 🔀 **Gráfica:** para los scripts de Python **no hace falta cambiar de gráfica**: funcionan igual en `on-demand` (ahorro de batería) que en `nvidia`, porque usan CUDA (siempre la NVIDIA) y ventanas de OpenCV. Si alguna ventana se viera en negro, cambia a `nvidia` como en el capítulo 1.6.

> 📦 **¿Con o sin el repositorio?** Cada paso de este capítulo trae dos opciones:
> - **Con el repositorio:** usas los archivos ya hechos (`requirements.txt`, `python/00_verificar_entorno.py`, ...). Para tenerlos: `git clone https://github.com/felixherrera2196/Tutorial-ZED2i.git`.
> - **Sin el repositorio:** escribes los comandos y creas los archivos tú mismo, copiando y pegando desde aquí. El resultado es el mismo.

## 6.1 Crear un entorno virtual (recomendado)

Un *venv* evita choques entre paquetes del sistema y los de YOLO/PyTorch.

**Paso 1.** Crea y activa el entorno:

```bash
python3 -m venv ~/zed_venv
source ~/zed_venv/bin/activate
python -m pip install --upgrade pip
```

> Cada vez que abras una terminal nueva tendrás que volver a ejecutar `source ~/zed_venv/bin/activate`. Verás `(zed_venv)` al inicio del prompt.

**Paso 2.** Instala dependencias base de `pyzed`:

```bash
pip install numpy cython requests
```

**Paso 3.** Instala `pyzed` **dentro del venv activo**:

```bash
python /usr/local/zed/get_python_api.py
```

El script detecta tu versión de Python, del SDK y de CUDA, descarga el *wheel* correcto y lo instala en el Python con el que lo ejecutaste (el del venv).

> Si te da error de permisos al escribir el archivo `.whl`, ejecútalo desde una carpeta tuya: `cd ~ && python /usr/local/zed/get_python_api.py`.

**Paso 4.** Instala Ultralytics (que trae **PyTorch con CUDA**) y OpenCV.

*Opción A — con el repositorio:*

```bash
cd Tutorial-ZED2i/python
pip install -r requirements.txt
```

*Opción B — sin el repositorio (directo con pip):*

```bash
pip install numpy "opencv-python>=4.8" "ultralytics>=8.4"
```

Si además quieres tener tu propio `requirements.txt` (útil para reinstalar igual en otra máquina), créalo así:

```bash
cat > requirements.txt <<'FIN'
numpy
opencv-python>=4.8
ultralytics>=8.4
FIN

pip install -r requirements.txt
```

> ⚠️ Instala `opencv-python` y **no** `opencv-python-headless`: la versión *headless* no puede abrir ventanas (`cv2.imshow`).
>
> `pyzed` **no** va en `requirements.txt`: siempre se instala con `python /usr/local/zed/get_python_api.py` (paso 3), porque debe coincidir con tu ZED SDK.

**Con el repositorio, todo lo anterior (pasos 1–4) en un solo comando:**

```bash
bash scripts/04_crear_entorno_python.sh
```

## 6.2 Verificar el entorno

*Opción A — con el repositorio:*

```bash
python python/00_verificar_entorno.py
```

*Opción B — sin el repositorio.* Verificación rápida, una línea por cada cosa:

```bash
python -c "import numpy; print('numpy', numpy.__version__)"
python -c "import cv2; print('OpenCV', cv2.__version__)"
python -c "import pyzed.sl as sl; print('ZED SDK', sl.Camera.get_sdk_version())"
python -c "import torch; print('PyTorch', torch.__version__, '| CUDA:', torch.cuda.is_available())"
python -c "import ultralytics; print('Ultralytics', ultralytics.__version__)"
python -c "import pyzed.sl as sl; print([(c.camera_model, c.serial_number) for c in sl.Camera.get_device_list()])"
```

O, si prefieres un solo script, crea `verificar_entorno.py`:

```python
# verificar_entorno.py — revisa que el entorno tenga todo lo necesario
import sys

print("Python", sys.version.split()[0], "-", sys.executable)
if sys.prefix == sys.base_prefix:
    print("[AVISO] No estás en un entorno virtual (source ~/zed_venv/bin/activate)")

for modulo in ["numpy", "cv2", "torch", "ultralytics"]:
    try:
        m = __import__(modulo)
        print(f"[OK]    {modulo} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"[FALTA] {modulo}")

try:
    import torch
    print("        CUDA disponible para PyTorch:", torch.cuda.is_available(),
          "-", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
except ImportError:
    pass

try:
    import pyzed.sl as sl
    print("[OK]    pyzed - ZED SDK", sl.Camera.get_sdk_version())
    camaras = sl.Camera.get_device_list()
    if camaras:
        for c in camaras:
            print(f"[OK]    Cámara: {c.camera_model}  S/N {c.serial_number}")
    else:
        print("[AVISO] No se detectó ninguna cámara ZED conectada")
except ImportError:
    print("[FALTA] pyzed  → python /usr/local/zed/get_python_api.py  (con el venv activo)")
```

Para crear el archivo, en la terminal:

```bash
nano verificar_entorno.py
```

Pega el código, guarda con **Ctrl+O** → **Enter** y sal con **Ctrl+X**. (También puedes usar cualquier editor: VS Code, gedit, etc.)

Y ejecútalo (con el venv activo):

```bash
python verificar_entorno.py
```

Salida esperada con la opción A (con la B verás la misma información en otro formato; las versiones variarán):

```
[OK] Python 3.10.12
[OK] numpy 1.26.4
[OK] OpenCV 4.10.0
[OK] pyzed importado — ZED SDK 5.5.1
[OK] PyTorch 2.x  — CUDA disponible: True — GPU: NVIDIA GeForce RTX 3060
[OK] Ultralytics 8.x
[OK] Cámara ZED detectada: ZED2i  S/N 12345678
```

Si `CUDA disponible: False`, ver capítulo 8 (*PyTorch no ve la GPU*).

## 6.3 Conceptos básicos de la API (lo mínimo que hay que entender)

Todo programa con la ZED sigue este patrón:

```python
import pyzed.sl as sl

zed = sl.Camera()                       # 1. Objeto cámara

init = sl.InitParameters()              # 2. Parámetros de apertura
init.camera_resolution = sl.RESOLUTION.HD720
init.camera_fps = 30
init.depth_mode = sl.DEPTH_MODE.NEURAL
init.coordinate_units = sl.UNIT.METER

if zed.open(init) != sl.ERROR_CODE.SUCCESS:   # 3. Abrir
    exit(1)

runtime = sl.RuntimeParameters()        # 4. Parámetros por cuadro
image = sl.Mat()                        #    Contenedores (viven en CPU o GPU)
depth = sl.Mat()

while True:
    if zed.grab(runtime) == sl.ERROR_CODE.SUCCESS:     # 5. Capturar + calcular
        zed.retrieve_image(image, sl.VIEW.LEFT)        # 6. Pedir resultados
        zed.retrieve_measure(depth, sl.MEASURE.DEPTH)
        frame = image.get_data()                       #    → numpy (H, W, 4) BGRA
        # ... tu código ...

zed.close()                             # 7. Cerrar
```

| Concepto | Explicación |
|----------|-------------|
| `grab()` | Toma un par de imágenes **y calcula la profundidad**. Es el "tick" del programa. |
| `retrieve_image()` | Imágenes para **ver** (8 bits): `LEFT`, `RIGHT`, `DEPTH` (visualización), `SIDE_BY_SIDE`... |
| `retrieve_measure()` | Datos para **medir** (float32): `DEPTH` (Z), `XYZ`/`XYZRGBA` (nube de puntos), `DISPARITY`, `CONFIDENCE`... |
| `sl.Mat.get_data()` | Convierte a un arreglo de NumPy que OpenCV entiende. |
| Imagen izquierda | Es la referencia: profundidad y nube de puntos están alineadas **píxel a píxel** con `VIEW.LEFT`. |
| Valores inválidos | Píxeles sin profundidad valen `NaN`, `+inf` (muy lejos) o `-inf` (muy cerca). **Siempre fíltralos.** |

### Sistema de coordenadas

Por defecto (`COORDINATE_SYSTEM.IMAGE`) el origen está en el **centro óptico de la cámara izquierda**:

```
        Z (hacia adelante, profundidad)
       ↗
      /
     o────→ X (derecha)
     │
     ↓
     Y (abajo)
```

Se puede cambiar, por ejemplo a la convención de ROS (`RIGHT_HANDED_Z_UP_X_FWD`: X adelante, Y izquierda, Z arriba). Lo usaremos en el futuro con ROS 2.

## 6.4 Los ejemplos de este repositorio

> Sin el repositorio: salta a la [sección 6.5](#65-sin-el-repositorio-ejemplos-mínimos-en-un-solo-archivo), donde están versiones de un solo archivo.

Todos aceptan `--svo archivo.svo2` para usar una grabación en lugar de la cámara en vivo, y `--resolucion` (`HD2K`, `HD1080`, `HD720`, `VGA`). También `--confianza N` (1–100, por defecto 95) para el filtro de profundidad: con poca luz puedes probar `--confianza 100` (menos huecos, más ruido). Usa `-h` para ver todas las opciones.

### `01_hola_zed.py` — información de la cámara

```bash
python 01_hola_zed.py
```

Imprime modelo, número de serie, firmware, resolución, FPS y **parámetros de calibración** (`fx`, `fy`, `cx`, `cy`, baseline). Captura 50 cuadros y reporta la distancia del píxel central.

### `02_profundidad_click.py` — medir distancias con el mouse

```bash
python 02_profundidad_click.py
```

- Ventana izquierda: imagen. Derecha: mapa de profundidad.
- **Clic** en cualquier punto → muestra distancia y coordenadas X, Y, Z.
- Teclas: `c` borra las mediciones, `q` sale.

Ideal para la prueba de calibración del capítulo 5.

### `03_sensores_imu.py` — leer sensores

```bash
python 03_sensores_imu.py
```

Imprime orientación (cuaternión y ángulos), aceleración, velocidad angular, campo magnético, presión y temperatura.

### `04_grabar_svo.py` — grabar para probar después

```bash
python 04_grabar_svo.py --salida prueba.svo2 --segundos 30
```

Luego puedes correr cualquier script con `--svo prueba.svo2`.


## 6.5 Sin el repositorio: ejemplos mínimos en un solo archivo

Los ejemplos de 6.4 comparten un archivo de apoyo (`zed_comun.py`), así que necesitan el repositorio. Si no lo quieres descargar, aquí tienes versiones **mínimas e independientes** (un solo archivo cada una) que hacen lo esencial. Crea una carpeta de trabajo y entra en ella:

```bash
mkdir -p ~/zed_pruebas && cd ~/zed_pruebas
source ~/zed_venv/bin/activate
```

### Ejemplo 1 — `hola_zed.py`: información de la cámara y distancia al centro

```python
# hola_zed.py — abre la ZED, muestra su información y la distancia al centro de la imagen
import math
import pyzed.sl as sl

zed = sl.Camera()

init = sl.InitParameters()
init.camera_resolution = sl.RESOLUTION.HD720
init.camera_fps = 30
init.depth_mode = sl.DEPTH_MODE.NEURAL
init.coordinate_units = sl.UNIT.METER

err = zed.open(init)
if err != sl.ERROR_CODE.SUCCESS:
    print("No se pudo abrir la cámara:", err)
    exit(1)

info = zed.get_camera_information()
calib = info.camera_configuration.calibration_parameters.left_cam
print("Modelo:", info.camera_model, "| S/N:", info.serial_number)
print(f"Calibración izquierda: fx={calib.fx:.1f} fy={calib.fy:.1f} cx={calib.cx:.1f} cy={calib.cy:.1f}")

runtime = sl.RuntimeParameters()
nube = sl.Mat()

for i in range(50):
    if zed.grab(runtime) != sl.ERROR_CODE.SUCCESS:
        continue
    zed.retrieve_measure(nube, sl.MEASURE.XYZ)
    u, v = nube.get_width() // 2, nube.get_height() // 2
    _, p = nube.get_value(u, v)
    x, y, z = p[0], p[1], p[2]
    if all(math.isfinite(c) for c in (x, y, z)):
        print(f"cuadro {i:02d}: X={x:+.2f} Y={y:+.2f} Z={z:+.2f} m | distancia {math.sqrt(x*x + y*y + z*z):.2f} m")
    else:
        print(f"cuadro {i:02d}: sin profundidad válida en el centro")

zed.close()
```

Para crear el archivo, en la terminal:

```bash
nano hola_zed.py
```

Pega el código, guarda con **Ctrl+O** → **Enter** y sal con **Ctrl+X**. (También puedes usar cualquier editor: VS Code, gedit, etc.)

```bash
python hola_zed.py
```

### Ejemplo 2 — `profundidad_click.py`: medir distancias con el mouse

```python
# profundidad_click.py — imagen + mapa de profundidad; clic para medir distancia. q = salir
import math
import cv2
import numpy as np
import pyzed.sl as sl

zed = sl.Camera()
init = sl.InitParameters()
init.camera_resolution = sl.RESOLUTION.HD720
init.depth_mode = sl.DEPTH_MODE.NEURAL
init.coordinate_units = sl.UNIT.METER
if zed.open(init) != sl.ERROR_CODE.SUCCESS:
    print("No se pudo abrir la cámara")
    exit(1)

ancho = zed.get_camera_information().camera_configuration.resolution.width
punto = None

def al_hacer_clic(evento, x, y, flags, param):
    global punto
    if evento == cv2.EVENT_LBUTTONDOWN:
        punto = (x % ancho, y)   # si das clic en la mitad derecha, se usa el mismo píxel de la izquierda

cv2.namedWindow("ZED", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("ZED", al_hacer_clic)

runtime = sl.RuntimeParameters()
imagen, profundidad_vista, nube = sl.Mat(), sl.Mat(), sl.Mat()

while True:
    if zed.grab(runtime) != sl.ERROR_CODE.SUCCESS:
        continue
    zed.retrieve_image(imagen, sl.VIEW.LEFT)
    zed.retrieve_image(profundidad_vista, sl.VIEW.DEPTH)
    zed.retrieve_measure(nube, sl.MEASURE.XYZ)

    izq = cv2.cvtColor(imagen.get_data(), cv2.COLOR_BGRA2BGR)
    der = cv2.cvtColor(profundidad_vista.get_data(), cv2.COLOR_BGRA2BGR)

    if punto:
        u, v = punto
        x, y, z = (float(c) for c in nube.get_data()[v, u, :3])
        texto = f"{math.sqrt(x*x + y*y + z*z):.2f} m" if math.isfinite(z) else "sin dato"
        for lienzo in (izq, der):
            cv2.drawMarker(lienzo, (u, v), (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
            cv2.putText(lienzo, texto, (u + 10, v - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("ZED", np.hstack([izq, der]))
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cv2.destroyAllWindows()
zed.close()
```

Para crear el archivo, en la terminal:

```bash
nano profundidad_click.py
```

Pega el código, guarda con **Ctrl+O** → **Enter** y sal con **Ctrl+X**. (También puedes usar cualquier editor: VS Code, gedit, etc.)

```bash
python profundidad_click.py      # clic sobre la imagen para medir; q para salir
```

> El detector YOLO en un solo archivo está en el [capítulo 7.3](07_yolo_ubicacion_3d.md#sin-el-repositorio-detector-mínimo-en-un-solo-archivo).

---

✅ **Listo para continuar cuando:** la verificación (6.2, opción A o B) sale todo en orden y `02_profundidad_click.py` (o `profundidad_click.py` de 6.5) mide distancias razonables.

➡️ Siguiente: [7. YOLO + ubicación 3D](07_yolo_ubicacion_3d.md)

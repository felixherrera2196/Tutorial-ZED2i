# 6. API de Python (`pyzed`)

`pyzed` es la librería de Python de Stereolabs. Es un *wrapper* del SDK en C++, así que **debe coincidir con la versión del ZED SDK instalada**. Por eso no se instala con un simple `pip install pyzed` desde PyPI: se instala con el script `get_python_api.py` que viene con el SDK.

> 🔀 **Gráfica:** para los scripts de Python **no hace falta cambiar de gráfica**: funcionan igual en `on-demand` (ahorro de batería) que en `nvidia`, porque usan CUDA (siempre la NVIDIA) y ventanas de OpenCV. Si alguna ventana se viera en negro, cambia a `nvidia` como en el capítulo 1.6.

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

**Paso 4.** Instala el resto de este tutorial:

```bash
cd Tutorial-ZED2i/python
pip install -r requirements.txt
```

Esto instala **Ultralytics** (que trae **PyTorch con CUDA**) y **OpenCV**.

**Todo lo anterior en un solo comando:**

```bash
bash scripts/04_crear_entorno_python.sh
```

## 6.2 Verificar el entorno

```bash
python python/00_verificar_entorno.py
```

Salida esperada (las versiones variarán):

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

---

✅ **Listo para continuar cuando:** `00_verificar_entorno.py` sale todo en `[OK]` y `02_profundidad_click.py` mide distancias razonables.

➡️ Siguiente: [7. YOLO + ubicación 3D](07_yolo_ubicacion_3d.md)

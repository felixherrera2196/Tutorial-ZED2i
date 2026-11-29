# 7. Detector YOLO + ubicación 3D del objeto

Objetivo: detectar objetos con **YOLO (Ultralytics)** en la imagen izquierda de la ZED y, usando la **nube de puntos**, saber **dónde está cada objeto en el espacio** (X, Y, Z en metros) y a qué distancia.

> 🔀 **Gráfica:** para los scripts de Python **no hace falta cambiar de gráfica**: funcionan igual en `on-demand` (ahorro de batería) que en `nvidia`, porque usan CUDA (siempre la NVIDIA) y ventanas de OpenCV. Si alguna ventana se viera en negro, cambia a `nvidia` como en el capítulo 1.6.

## 7.1 La idea en un dibujo

```
  ZED 2i ──grab()──► Imagen izquierda (BGR) ──► YOLO ──► cajas 2D [x1,y1,x2,y2] + clase + confianza
     │                                                         │
     └───────────────► Nube de puntos XYZ (H×W×3) ◄────────────┘
                       (alineada píxel a píxel)        tomar los puntos 3D dentro de la caja
                                                       → filtrar NaN/inf
                                                       → MEDIANA de X, Y, Z
                                                       → distancia = √(X²+Y²+Z²)
```

**¿Por qué la mediana y no el píxel central?** El centro de la caja puede caer en el fondo (p. ej. entre los brazos de una persona o en un agujero de profundidad). La mediana de una zona central de la caja es mucho más robusta.

## 7.2 Requisitos

Ya los tienes si seguiste el capítulo 6:

- `pyzed` instalado en el venv
- `ultralytics` (con PyTorch + CUDA) y `opencv-python`

```bash
source ~/zed_venv/bin/activate
cd Tutorial-ZED2i/python
```

## 7.3 Ejecutar el detector sencillo

```bash
python 05_yolo_ubicacion_3d.py
```

La primera vez Ultralytics **descarga automáticamente** el modelo (`yolo26n.pt` por defecto, unos pocos MB).

Verás una ventana con las cajas y etiquetas tipo:

```
person 0.87 | 2.35 m
X=-0.41 Y=0.12 Z=2.31
```

y en la terminal:

```
[cuadro 152] 2 objeto(s)
  #0 person  conf=0.87  X=-0.41  Y=+0.12  Z=+2.31 m  dist=2.35 m
  #1 chair   conf=0.64  X=+0.80  Y=+0.45  Z=+3.10 m  dist=3.23 m
```

Teclas: `q` o `Esc` para salir, `p` para pausar.

### Opciones útiles

```bash
# Otro modelo: yolo26s.pt (más preciso), yolo11n.pt (generación anterior) ...
python 05_yolo_ubicacion_3d.py --modelo yolo26s.pt

# Solo detectar personas (clase 0 de COCO) y botellas (39)
python 05_yolo_ubicacion_3d.py --clases 0 39

# Confianza mínima
python 05_yolo_ubicacion_3d.py --conf 0.5

# Usar una grabación SVO en lugar de la cámara
python 05_yolo_ubicacion_3d.py --svo prueba.svo2

# Guardar todas las detecciones en CSV (para analizarlas después)
python 05_yolo_ubicacion_3d.py --csv detecciones.csv

# Coordenadas en convención ROS (X adelante, Y izquierda, Z arriba)
python 05_yolo_ubicacion_3d.py --sistema ros

# Sin ventana (por SSH), solo imprime
python 05_yolo_ubicacion_3d.py --sin-ventana
```

> **¿Qué modelo usar?** Cualquier modelo de detección de Ultralytics funciona (`yolov8*.pt`, `yolo11*.pt`, `yolo26*.pt`; el predeterminado es `yolo26n.pt`, el más reciente de Ultralytics). Empieza con un modelo `n` (nano) para tener buen FPS y sube a `s`/`m` si necesitas más precisión. Los modelos preentrenados detectan las 80 clases de COCO (persona, carro, botella, silla, perro, laptop...).

## 7.4 Cómo funciona el código (explicado por partes)

Abre `python/05_yolo_ubicacion_3d.py` mientras lees esto.

**Paso 1 — Abrir la cámara con unidades en metros:**

```python
init.depth_mode = sl.DEPTH_MODE.NEURAL
init.coordinate_units = sl.UNIT.METER
init.coordinate_system = sl.COORDINATE_SYSTEM.IMAGE   # X der, Y abajo, Z adelante
```

**Paso 2 — Cargar YOLO una sola vez** (fuera del ciclo):

```python
modelo = YOLO("yolo26n.pt")
```

**Paso 3 — En cada cuadro, pedir imagen y nube de puntos:**

```python
zed.grab(runtime)
zed.retrieve_image(img_zed, sl.VIEW.LEFT)
zed.retrieve_measure(nube_zed, sl.MEASURE.XYZRGBA)
frame = cv2.cvtColor(img_zed.get_data(), cv2.COLOR_BGRA2BGR)   # YOLO quiere 3 canales
nube = nube_zed.get_data()[:, :, :3]                          # nos quedamos con X, Y, Z
```

**Paso 4 — Detectar:**

```python
resultados = modelo.predict(frame, conf=0.4, verbose=False)[0]
for caja in resultados.boxes:
    x1, y1, x2, y2 = caja.xyxy[0].tolist()
```

**Paso 5 — Posición 3D robusta** (función `posicion_3d_caja`):

```python
# Recortamos la zona central de la caja (50% por defecto) para evitar el fondo
region = nube[ya:yb, xa:xb].reshape(-1, 3)
validos = region[np.isfinite(region).all(axis=1)]
X, Y, Z = np.median(validos, axis=0)
distancia = np.linalg.norm([X, Y, Z])
```

**Paso 6 — Dibujar y reportar** con OpenCV.

## 7.5 Versión avanzada: dejar que el SDK haga el 3D y el tracking

`python/06_yolo_zed_tracking.py` usa la función de **"custom object detection"** del ZED SDK: tú le das las cajas 2D de YOLO y el SDK te regresa por cada objeto:

- **ID persistente** (tracking entre cuadros)
- **Posición 3D**, **velocidad** (m/s) y **caja 3D**
- Estado de seguimiento (`OK`, `SEARCHING`, ...)

Y como activa el **tracking de posición** de la cámara, las posiciones pueden quedar en un marco **mundo** (fijo en la habitación) en lugar de relativo a la cámara: si mueves la cámara, el objeto quieto conserva su posición.

```bash
python 06_yolo_zed_tracking.py                     # coordenadas relativas a la cámara
python 06_yolo_zed_tracking.py --marco mundo       # coordenadas en el marco mundo
```

Es el mismo enfoque que el ejemplo oficial de Stereolabs: <https://github.com/stereolabs/zed-yolo>.

| | `05_yolo_ubicacion_3d.py` | `06_yolo_zed_tracking.py` |
|---|---|---|
| Dificultad | Sencillo, todo visible | Intermedio |
| 3D | Mediana de la nube de puntos (tú) | SDK (más robusto) |
| ID de tracking | No | Sí |
| Velocidad del objeto | No | Sí |
| Marco mundo | No | Opcional |

## 7.6 Rendimiento: cómo ganar FPS

1. **Resolución**: `--resolucion VGA` o HD720 (no HD2K).
2. **Modo de profundidad**: `--profundidad NEURAL_LIGHT`.
3. **Modelo YOLO**: `n` en vez de `s`/`m`; `--imgsz 480`.
4. **Media precisión**: `--half` (FP16 en GPU, casi sin pérdida).
5. **TensorRT** (más adelante): `yolo export model=yolo26n.pt format=engine half=True` y luego `--modelo yolo26n.engine`.
6. Ambos (ZED SDK y PyTorch) comparten la GPU: en GPUs de 4 GB usa modelos pequeños.

## 7.7 Limitaciones a tener en cuenta

- La profundidad es fiable aprox. de **0.3 m a ~10–15 m**; con la distancia el error crece (cuadráticamente).
- Superficies **sin textura**, **reflejantes** o **transparentes** (vidrio) dan huecos o valores falsos.
- La posición es del **centro de la superficie visible** del objeto, no de su centro real (para eso sirve la caja 3D del script avanzado).
- Con objetos muy pegados/encimados, la caja 2D puede incluir otro objeto; reduce `--fraccion-centro` (ej. `0.3`).

## 7.8 Siguiente paso (futuro): ROS 2

En la siguiente fase de este repositorio:

- `zed-ros2-wrapper` para publicar imagen, profundidad, nube de puntos, IMU y TF.
- Un nodo de ROS 2 con YOLO que publique las detecciones 3D (`vision_msgs/Detection3DArray`).
- Visualización en RViz2.

La opción `--sistema ros` ya te deja las coordenadas en la convención que se usará ahí.

---

➡️ Si algo falla: [8. Solución de problemas](08_solucion_problemas.md)

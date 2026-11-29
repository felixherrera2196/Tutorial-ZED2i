# 5. Calibración de la ZED 2i

## 5.1 Qué significa "calibrar" una cámara estéreo

Para medir distancias, el SDK necesita saber con precisión:

- **Intrínsecos** de cada cámara: distancia focal (`fx`, `fy`), centro óptico (`cx`, `cy`) y distorsión del lente (`k1, k2, p1, p2, k3`).
- **Extrínsecos** entre cámaras: cuánto está separada y rotada la cámara derecha respecto a la izquierda (la **baseline** ≈ 120 mm en la ZED 2i).
- **Cámara ↔ IMU**: cómo está montada la IMU respecto a la cámara izquierda.

Con eso el SDK *rectifica* las imágenes (las alinea fila con fila) y calcula la profundidad con:

```
Z = (f · B) / d       f = focal en píxeles, B = baseline, d = disparidad en píxeles
```

Un error pequeño en la calibración = error grande en distancia, sobre todo lejos.

## 5.2 Buenas noticias: la ZED 2i viene calibrada de fábrica

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

**Cada ZED sale calibrada de fábrica** y esa calibración suele ser *más precisa* que una hecha por el usuario. Normalmente **no necesitas recalibrar**. Lo que sí debes hacer es asegurarte de que el SDK tenga el archivo correcto.

### Paso a paso: verificar el archivo de calibración

1. Abre la cámara con internet una vez (cualquier herramienta o `python/01_hola_zed.py`). El SDK descarga el archivo automáticamente.
2. Verifica que exista:

   ```bash
   ls -l /usr/local/zed/settings/
   # SN12345678.conf   ← el número es el serial de TU cámara
   ```

3. El serial también lo ves en la etiqueta de la cámara, en ZED Explorer o con `python/01_hola_zed.py`.
4. Ábrelo para curiosear (es texto plano):

   ```bash
   cat /usr/local/zed/settings/SN*.conf
   ```

   Verás secciones como `[LEFT_CAM_HD]`, `[RIGHT_CAM_HD]`, `[STEREO]` con `fx`, `fy`, `cx`, `cy`, `k1`... y `Baseline`.

### PC sin internet

1. En otra PC entra a <https://calib.stereolabs.com>, escribe el número de serie y descarga `SNxxxxxxx.conf`.
2. Cópialo a `/usr/local/zed/settings/` en la PC sin internet:

   ```bash
   sudo cp SN12345678.conf /usr/local/zed/settings/
   ```

## 5.3 Autocalibración al abrir la cámara

Cada vez que abres la cámara, el SDK hace una **auto‑calibración** que refina ligeramente los extrínsecos (compensa pequeños cambios por temperatura o golpes leves). Para que funcione bien:

- Al iniciar, apunta la cámara a una escena **con textura** (no una pared blanca) y **no la muevas bruscamente** los primeros segundos.
- Se puede desactivar (`init.camera_disable_self_calib = True`) si necesitas resultados 100% repetibles, pero normalmente conviene dejarla activa.

## 5.4 ¿Cuándo SÍ recalibrar?

Solo si tienes una razón concreta:

- La cámara recibió un **golpe fuerte** o caída.
- La pusiste detrás de un **vidrio/acrílico** (ventana de un robot, carcasa) o **bajo el agua**.
- Notas **profundidad degradada** después de exposición a temperaturas extremas.
- Mediciones de distancia sistemáticamente malas aunque la escena tenga buena textura y luz.

### Prueba rápida antes de decidir

1. Pon una caja a **1.00 m**, **2.00 m** y **3.00 m** medidos con cinta desde la cámara (el origen es el **lente izquierdo**).
2. Corre `python/02_profundidad_click.py` y da clic sobre la caja.
3. Error esperado aproximado con buena calibración: **< 1–2 % a 1–3 m**. Si ves errores del 5–10 % o más, considera recalibrar.

## 5.5 Recalibrar con ZED Calibration (paso a paso)

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

> ⚠️ Guardar **sobrescribe** tu `SNxxxxxxx.conf`. Haz respaldo antes:
>
> ```bash
> cp /usr/local/zed/settings/SN*.conf ~/respaldo_calibracion_zed/
> ```

**Preparación:**

- Necesitas un **monitor grande** (la herramienta muestra el patrón en la pantalla), cuarto iluminado, sin reflejos fuertes.
- Deja que la cámara **caliente** unos 10–15 min encendida (la calibración cambia ligeramente con temperatura).

**Procedimiento:**

1. Conecta la cámara.
2. Ejecuta:

   ```bash
   ZED_Calibration
   ```

3. (Opcional, recomendado la primera vez) presiona **Tutorial**: es una guía de 7 pasos sobre cómo mover la cámara.
4. Presiona **Start**.
5. Aparece un **círculo azul** que cambia de tamaño y forma según la distancia y el ángulo de la cámara respecto a la pantalla, y un **círculo rojo** objetivo. **Mueve y gira la cámara hasta que el azul coincida con el rojo** en tamaño, forma y posición.
6. Lee el texto de la parte superior: te va diciendo cómo moverte.
7. Usa los indicadores laterales e inferior (*pan* y *tilt*): mantén el punto en la zona central.
8. Repite con cada círculo rojo nuevo (distintos ángulos y distancias).
9. Al terminar presiona **Exit** para guardar.
10. Verifica con `ZED_Depth_Viewer` y repite la prueba de 5.4.

### Restaurar la calibración de fábrica

- Desde **ZED Explorer** → sección de parámetros de calibración → *reset* a fábrica, **o**
- Borra el archivo y deja que el SDK lo vuelva a descargar:

  ```bash
  sudo rm /usr/local/zed/settings/SN12345678.conf
  # abre la cámara con internet
  ```

## 5.6 Calibración de la IMU (opcional)

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

La IMU de la ZED 2i también viene calibrada. Si notas *drift* del giroscopio (la orientación "se va" con la cámara quieta), puedes recalibrar el sesgo:

```bash
ZED_Calibration --cimu        # calibración estática: deja la cámara QUIETA sobre una mesa
```

El **magnetómetro** sí conviene calibrarlo en el lugar de uso (las estructuras metálicas lo afectan): en `ZED_Sensor_Viewer` hay una opción de calibración del magnetómetro; se hace girando la cámara en todas direcciones. Solo importa si vas a usar el rumbo magnético.

## 5.7 Alternativa avanzada: calibrar con OpenCV y tablero de ajedrez

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

Stereolabs mantiene un repositorio con herramientas de calibración basadas en OpenCV: <https://github.com/stereolabs/zed-opencv-calibration>. Útil si quieres control total o un reporte de error de reproyección.

**Compilar:**

```bash
sudo apt -y install cmake build-essential libopencv-dev libglew-dev freeglut3-dev
git clone https://github.com/stereolabs/zed-opencv-calibration.git
cd zed-opencv-calibration
mkdir build && cd build
cmake ..
make -j$(nproc)
```

**Tablero:** por defecto **9×6 esquinas interiores** con cuadros de **25.4 mm**. Imprímelo lo más grande posible, pégalo en algo **rígido y plano**, sin brillos. Si usas otro tablero, indica `--h_edges`, `--v_edges`, `--square_size` (mm).

**Calibrar:**

```bash
cd stereo_calibration
./zed_stereo_calibration --h_edges 9 --v_edges 6 --square_size 25.4
```

- Captura muestras con **Espacio** o **S**, moviendo el tablero por toda la imagen, a distintas distancias e inclinaciones.
- La herramienta calcula sola cuando hay suficiente cobertura.
- Un **error de reproyección < ~0.5 px** es un buen resultado.
- Genera `zed_calibration_<sn>.yml` (formato OpenCV) y `SN<sn>.conf` (formato ZED).
- Valídalo con `./zed_stereo_checker`.

**Usar el resultado sin tocar la calibración de fábrica** (desde Python):

```python
init = sl.InitParameters()
init.optional_opencv_calibration_file = "/ruta/zed_calibration_12345678.yml"
```

o copia el `.conf` a `/usr/local/zed/settings/` (reemplaza el de fábrica — respáldalo antes).

## 5.8 Leer la calibración desde tu código

`python/01_hola_zed.py` imprime los parámetros que el SDK está usando (ya rectificados):

```
Calibración (imagen izquierda rectificada):
  fx=528.4  fy=528.4  cx=640.2  cy=361.7
  baseline = 119.9 mm
```

Los necesitarás si algún día haces proyecciones 3D↔2D por tu cuenta o integras con ROS 2 (`camera_info`).

---

✅ **Listo para continuar cuando:** existe `/usr/local/zed/settings/SN<tu-serial>.conf` y la prueba de distancia a 1–3 m da errores pequeños.

➡️ Siguiente: [6. API de Python](06_python_api.md)

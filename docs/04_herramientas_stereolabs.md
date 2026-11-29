# 4. Herramientas (software demo) de Stereolabs

El SDK instala aplicaciones listas para usar. Úsalas para **comprobar que la cámara funciona antes de escribir código** y para entender qué puede hacer.

Todas están en `/usr/local/zed/tools/` y se abren desde la terminal por su nombre.

| Herramienta | Comando | Para qué sirve |
|-------------|---------|----------------|
| ZED Explorer | `ZED_Explorer` | Video crudo, cambiar resolución/FPS, exposición, grabar SVO, ver/restaurar calibración |
| ZED Studio | `ZED_Studio` | Igual que Explorer pero multi‑cámara, mapa de profundidad 2D, streaming por red |
| ZED Depth Viewer | `ZED_Depth_Viewer` | Mapa de profundidad y **nube de puntos 3D**; probar modos de profundidad |
| ZED Sensor Viewer | `ZED_Sensor_Viewer` | IMU, magnetómetro, barómetro, temperatura en gráficas |
| ZEDfu | `ZEDfu` | Mapeo 3D / escaneo de espacios (malla o nube fusionada) |
| ZED Diagnostic | `ZED_Diagnostic` | Diagnóstico completo y optimización de modelos IA |
| ZED Calibration | `ZED_Calibration` | Recalibrar (ver capítulo 5) |
| ZED360 | `ZED360` | Calibrar sistemas de varias cámaras (Fusion) — no lo necesitas con una sola |

> 🔀 **Laptop con dos GPUs (Intel/AMD + NVIDIA) — ANTES de usar estas herramientas, cambia a la gráfica NVIDIA** (requiere reiniciar):
>
> ```bash
> prime-select query          # si ya dice "nvidia", sáltate los dos comandos siguientes
> sudo prime-select nvidia
> sudo reboot
> ```
>
> **Cuando termines** y quieras ahorrar batería, regresa al modo de ahorro:
>
> ```bash
> sudo prime-select on-demand
> sudo reboot
> ```
>
> PC de escritorio o una sola GPU: ignora esto. Detalles en el [capítulo 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia).

> Según la versión del SDK, algunas herramientas pueden cambiar de nombre o fusionarse (p. ej. ZED Studio integra funciones de Explorer). Lista lo que tienes con `ls /usr/local/zed/tools`.

---

## 4.1 ZED Explorer / ZED Studio — ¿se ve la imagen?

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

**Paso a paso:**

1. Conecta la cámara y ejecuta `ZED_Explorer` (o `ZED_Studio`).
2. Debes ver la imagen **izquierda y derecha lado a lado**.
3. Prueba resoluciones (menú *Resolution*):

   | Resolución | Tamaño por ojo | FPS disponibles |
   |-----------|----------------|-----------------|
   | HD2K | 2208×1242 | 15 |
   | HD1080 | 1920×1080 | 15, 30 |
   | HD720 | 1280×720 | 15, 30, 60 |
   | VGA | 672×376 | 15, 30, 60, 100 |

   Para YOLO en tiempo real, **HD720 @ 30 fps** es un buen equilibrio.

4. Cambia **exposición / ganancia / balance de blancos** en el panel de controles. Deja *auto* salvo que tengas iluminación difícil.
5. Si la imagen se congela o solo te deja VGA → la cámara está en USB 2 (ver capítulo 8).

### Grabar un SVO (¡muy útil!)

Un archivo **SVO** guarda las dos imágenes + sensores + timestamps. Después puedes **reproducirlo como si fuera la cámara en vivo**, incluso en otra PC sin cámara. Ideal para probar tu detector YOLO sin estar frente a la escena.

1. En Explorer/Studio presiona el botón de **REC**.
2. Elige compresión **H264** (archivos chicos) o **LOSSLESS** (máxima calidad, archivos enormes).
3. Detén la grabación. El archivo queda como `.svo2` (o `.svo` en versiones antiguas).

También puedes grabar con el script `python/04_grabar_svo.py` (capítulo 6).

## 4.2 ZED Depth Viewer — ¿funciona la profundidad?

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

1. Ejecuta `ZED_Depth_Viewer`.
2. Verás la imagen, el **mapa de profundidad** (blanco = cerca, negro = lejos) y la **nube de puntos 3D** (gírala con el mouse).
3. Prueba los **modos de profundidad**:

   | Modo | Calidad | Velocidad | Comentario |
   |------|---------|-----------|------------|
   | `NEURAL_LIGHT` | buena | muy rápida | Para GPUs modestas / Jetson |
   | `NEURAL` | muy buena | rápida | **Recomendado por defecto** |
   | `NEURAL_PLUS` | la mejor | más lenta | Máximo detalle |
   | `PERFORMANCE` / `QUALITY` / `ULTRA` | clásicos | — | Modos heredados; disponibilidad según versión |

   La **primera vez** que uses un modo `NEURAL*` el SDK *optimiza el modelo* para tu GPU (puede tardar varios minutos). Es normal; solo pasa una vez por modelo y GPU.

4. Ajusta el **umbral de confianza** (*confidence*, 1–100, por defecto 95): **más alto** (hasta 100) = menos agujeros pero más ruido; **más bajo** = menos ruido pero más agujeros.
5. **Usa los ajustes de fábrica** (modo NEURAL, CONFIDENCE 95, STABILIZATION 30) y apunta a **objetos con detalle a 1–3 m con buena luz**. Una pared lisa, el techo o un cuarto de noche con un solo foco dan huecos aunque todo esté bien. Con el SDK 5.5.1 y buena escena, el mapa debe salir **completo y suave** (los objetos cercanos de un color, el fondo de otro). Si sale casi vacío o con "ruido arcoíris" en una buena escena, revisa que no tengas el SDK 5.6 ([capítulo 3.1](03_zed_sdk.md#31-descargar-la-versión-correcta-551)).
6. Pasa el mouse sobre la imagen: verás la **distancia en ese píxel**. Pon algo a una distancia conocida (mídela con cinta) y compara: es tu primera validación de calibración.

## 4.3 ZED Sensor Viewer — ¿funcionan los sensores?

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

1. Ejecuta `ZED_Sensor_Viewer`.
2. Mueve y gira la cámara: deben reaccionar las gráficas de **aceleración** y **velocidad angular**; la orientación 3D debe seguir tus movimientos.
3. Con la cámara quieta y horizontal, la aceleración en el eje vertical debe ser ≈ **9.8 m/s²** (gravedad).
4. Revisa magnetómetro (necesita calibrarse girando la cámara en "ocho"), barómetro y temperatura.

Si no aparecen datos de sensores → faltan reglas *udev* o no reiniciaste tras instalar el SDK (capítulo 8).

## 4.4 ZEDfu — mapeo 3D (opcional, pero impresiona)

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)).

1. Ejecuta `ZEDfu`.
2. Elige *Mesh* o *Fused Point Cloud* y presiona **Start**.
3. Camina **despacio** por una habitación apuntando a superficies con textura.
4. Presiona **Stop** y guarda (`.obj` / `.ply`). Puedes abrirlo en MeshLab o Blender.

Esto usa el **tracking de posición** (visual + IMU), el mismo que luego podrás usar para tener coordenadas de objetos en un marco "mundo".

## 4.5 Ejemplos oficiales del SDK

Si instalaste los *samples*:

```bash
ls /usr/local/zed/samples
```

Hay ejemplos en C++ y Python de profundidad, tracking, detección de objetos, body tracking, grabación, etc. También están en GitHub: <https://github.com/stereolabs/zed-sdk>.

---

✅ **Listo para continuar cuando:** ves imagen en Explorer/Studio, profundidad coherente en Depth Viewer y los sensores responden en Sensor Viewer.

➡️ Siguiente: [5. Calibración](05_calibracion.md)

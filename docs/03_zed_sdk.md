# 3. Instalar el ZED SDK

El ZED SDK contiene las librerías que convierten las dos imágenes de la cámara en profundidad, nube de puntos, tracking de posición, mapeo y detección de objetos. También instala las **herramientas gráficas** (capítulo 4) y la **API de Python** (capítulo 6).

## 3.1 Descargar la versión correcta (5.5.1)

> ⚠️ **Importante: usa el ZED SDK 5.5.1, NO el 5.6.** La página principal de descargas muestra la 5.6 primero; ignórala.

**Paso a paso:**

1. Entra a la página **de la versión 5.5**: <https://www.stereolabs.com/en-mx/developers/release/5.5>
   (también se llega desde <https://www.stereolabs.com/en-mx/developers/release/archives> → "ZED SDK 5.5").
2. Baja a la sección **Ubuntu 24**.
3. Descarga la fila **CUDA 13 / TensorRT 10** (todas las filas se llaman igual, "ZED SDK for Ubuntu 24 5.5"; fíjate en las columnas). Pesa ~1.5 GB.
4. Revisa que el archivo se llame **exactamente**:

   ```
   ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
   ```

   Si dice `v5.6`, `tensorrt11`, `cuda12` o `Ubuntu22`, descargaste el equivocado.

### ¿Por qué no la 5.6?

Lo comprobamos con una prueba controlada: **misma laptop (RTX 4060 Laptop, driver 595), misma ZED 2i, misma escena, misma luz, ajustes de fábrica**:

| ZED SDK | TensorRT | Resultado en ZED Depth Viewer (modo NEURAL, confidence 95) |
|---------|----------|-------------------------------------------------------------|
| 5.6.0 | 11 | ❌ Mapa casi vacío (solo bordes sueltos) |
| 5.6.0 | 10.13 | ❌ Igual de mal |
| 5.6.0 (confidence 100) | 10/11 | ❌ Aparece profundidad pero con mucho "ruido arcoíris" e inestable |
| **5.5.1** | **10.13** | ✅ **Mapa completo, suave y estable; nube de puntos correcta** |

> 🤖 **¿Jetson Thor?** No uses este instalador: en el robot se usa el ZED SDK 5.5 para **JetPack 7.2 (L4T 39.2)**. Ver [capítulo 9](09_jetson_thor.md).

La calibración de fábrica, el USB 3, CUDA y la cámara estaban bien en todos los casos: lo único que cambió fue la versión del SDK. Si en el futuro Stereolabs publica una versión que corrija esto, se puede volver a probar con el mismo procedimiento.

## 3.2 Instalar paso a paso

**Paso 1.** Dependencias mínimas:

```bash
sudo apt update
sudo apt -y install zstd python3-pip python3-venv
```

**Paso 2.** Ve a la carpeta de descarga y dale permisos de ejecución:

```bash
cd ~/Descargas            # o ~/Downloads
chmod +x ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
```

**Paso 3.** Ejecútalo **como usuario normal, SIN `sudo`** (te pedirá la contraseña cuando la necesite):

```bash
./ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
```

**Paso 4.** Responde las preguntas:

| Pregunta (aprox.) | Respuesta recomendada | Por qué |
|-------------------|-----------------------|---------|
| Licencia | `q` para salir del texto, luego `y` | Aceptar |
| Instalar dependencias | `y` | Librerías del sistema que necesita |
| Instalar CUDA (si no lo detecta) | `y` (opción A del cap. 2) | Instala CUDA 13 (puede quedar 13.x más nueva, es normal). No toca tu driver si ya es 580+ |
| AI module (Object Detection / Neural Depth) | `y` | Necesario para `DEPTH_MODE.NEURAL` y detección nativa |
| Optimizar modelos de IA ahora | `n` (o `y` si tienes tiempo) | Tarda; se puede hacer después |
| Samples | `y` | Ejemplos oficiales en `/usr/local/zed/samples` |
| Python API | **`n` por ahora** | La instalaremos dentro de un entorno virtual (cap. 6) |
| Tools | `y` | ZED Explorer/Studio, Depth Viewer, etc. |

> Si ya respondiste `y` a la Python API no pasa nada: quedó en el Python del sistema. Igual la instalaremos también en el venv.

**Paso 5.** Agrega CUDA al `PATH` (el instalador no lo hace):

```bash
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
nvcc --version | tail -2      # debe decir release 13.x
```

> Si `nvcc` no se encuentra y la terminal sugiere `sudo apt install nvidia-cuda-toolkit`, **no lo instales** (es el CUDA viejo de Ubuntu). Solo te faltaba este paso.

**Paso 6.** **Reinicia** la computadora (necesario para que se apliquen las reglas *udev* de la cámara y los sensores).

```bash
sudo reboot
```

**O con el script del repo:**

```bash
bash scripts/03_instalar_zed_sdk.sh ~/Descargas/ZED_SDK_Ubuntu24_cuda13.0_tensorrt10.13_v5.5.1.zstd.run
```

### Modo silencioso (servidores / instalación repetible)

```bash
./ZED_SDK_Ubuntu*.zstd.run -- silent              # todo por defecto
./ZED_SDK_Ubuntu*.zstd.run -- silent skip_python  # sin API de Python
```

Otras opciones: `runtime_only`, `skip_cuda`, `skip_od_module`, `skip_tools`, `skip_hub`. Ojo: es `--` *espacio* `silent`.

## 3.3 ¿Qué quedó instalado y dónde?

```
/usr/local/zed/
├── include/          ← headers C++
├── lib/              ← librerías del SDK
├── tools/            ← ZED_Explorer, ZED_Studio, ZED_Depth_Viewer, ZED_Diagnostic, ...
├── samples/          ← ejemplos oficiales (C++ y Python)
├── settings/         ← archivos de calibración SNxxxxxxx.conf
├── resources/        ← modelos de IA optimizados
└── get_python_api.py ← instalador de pyzed
```

Las herramientas quedan en el `PATH`, así que puedes escribir `ZED_Diagnostic` en cualquier terminal.

## 3.4 Primera conexión de la cámara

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
>
> 💡 También existe un atajo sin reiniciar (`nvrun`, ver capítulo 1.6), pero **puede fallar**: en nuestra prueba `ZED_Explorer` parpadeaba con él. **Es mejor cambiar de modo con `prime-select`** como se indica arriba.

1. Conecta la ZED 2i a un puerto **USB 3**.
2. Verifica que Linux la ve:

   ```bash
   lsusb | grep -i -E "2b03|stereolabs"
   lsusb -t      # busca la línea de la cámara: debe ser 5000M (USB 3)
   ```

   Verás dos dispositivos de Stereolabs (vendor `2b03`): la **cámara (video)** y los **sensores (HID)**.

3. **Con internet**, abre cualquier herramienta (p. ej. `ZED_Explorer` o `ZED_Studio`). El SDK descargará automáticamente la **calibración de fábrica** de tu cámara (`SN<número de serie>.conf`) a `/usr/local/zed/settings/`. Más detalle en el [capítulo 5](05_calibracion.md).

## 3.5 Verificar con ZED Diagnostic

```bash
ZED_Diagnostic
```

> 🔀 **Gráfica:** necesitas la NVIDIA activa (`prime-select query` → `nvidia`). Si dice `on-demand`: `sudo prime-select nvidia && sudo reboot` ([cap. 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)). Si aparece `Errors occurred` + `OpenGL default GPU appears incorrect`, es justo porque no cambiaste de gráfica: la instalación está bien.

Presiona **Start**. Revisa que salgan en verde:

- ZED SDK / CUDA / GPU
- Camera (USB 3, firmware)
- Sensors
- AI models (si aparecen como "not optimized", puedes optimizarlos desde aquí; tarda varios minutos pero evita esperas la primera vez que uses `NEURAL`)

Sin pantalla (por SSH):

```bash
ZED_Diagnostic -c
```

Si algo falla, presiona **Save** para exportar el reporte JSON (útil para pedir ayuda en el foro de Stereolabs) y revisa el [capítulo 8](08_solucion_problemas.md).

## 3.6 Actualizar o desinstalar

- **Actualizar / bajar de versión:** corre el otro instalador encima; reemplaza el anterior sin desinstalar (así pasamos de 5.6 a 5.5.1). La calibración `SNxxxx.conf` se conserva y los modelos de IA se vuelven a optimizar la primera vez. Después **reinstala `pyzed`** (cap. 6), porque debe coincidir con la versión del SDK.
- **Desinstalar:**

  ```bash
  sudo rm -rf /usr/local/zed
  python3 -m pip uninstall pyzed
  ```

  CUDA no se borra; si quieres quitarlo: `sudo apt remove --purge "cuda-toolkit-13-*"`.

---

✅ **Listo para continuar cuando:** `ZED_Diagnostic` no muestra errores con la cámara conectada.

➡️ Siguiente: [4. Herramientas de Stereolabs](04_herramientas_stereolabs.md)

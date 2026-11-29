# 3. Instalar el ZED SDK

El ZED SDK contiene las librerías que convierten las dos imágenes de la cámara en profundidad, nube de puntos, tracking de posición, mapeo y detección de objetos. También instala las **herramientas gráficas** (capítulo 4) y la **API de Python** (capítulo 6).

## 3.1 Descargar

1. Entra a <https://www.stereolabs.com/developers/release>.
2. Baja a la sección **Ubuntu 24**.
3. Descarga la fila **CUDA 13 / TensorRT 11** (todas las filas se llaman igual, "ZED SDK for Ubuntu 24 5.x"; fíjate en las columnas de CUDA y TensorRT). Pesa varios cientos de MB.
4. Revisa el nombre del archivo descargado: debe ser `ZED_SDK_Ubuntu24_cuda13...zstd.run`. Si dice `Ubuntu22` o `cuda12`, descargaste el equivocado.

> ⚠️ **No uses los instaladores de CUDA 12 ni TensorRT 10**, aunque también aparezcan para Ubuntu 24. La configuración oficial del proyecto es **CUDA 13 + TensorRT 11** (ver capítulo 2).

## 3.2 Instalar paso a paso

**Paso 1.** Dependencias mínimas:

```bash
sudo apt update
sudo apt -y install zstd python3-pip python3-venv
```

**Paso 2.** Ve a la carpeta de descarga y dale permisos de ejecución:

```bash
cd ~/Descargas            # o ~/Downloads
chmod +x ZED_SDK_Ubuntu*.zstd.run
```

**Paso 3.** Ejecútalo **como usuario normal, SIN `sudo`** (te pedirá la contraseña cuando la necesite):

```bash
./ZED_SDK_Ubuntu*.zstd.run
```

**Paso 4.** Responde las preguntas:

| Pregunta (aprox.) | Respuesta recomendada | Por qué |
|-------------------|-----------------------|---------|
| Licencia | `q` para salir del texto, luego `y` | Aceptar |
| Instalar dependencias | `y` | Librerías del sistema que necesita |
| Instalar CUDA (si no lo detecta) | `y` (opción A del cap. 2) | Instala CUDA 13, la versión exacta de este instalador. No toca tu driver si ya es 580+ |
| AI module (Object Detection / Neural Depth) | `y` | Necesario para `DEPTH_MODE.NEURAL` y detección nativa |
| Optimizar modelos de IA ahora | `n` (o `y` si tienes tiempo) | Tarda; se puede hacer después |
| Samples | `y` | Ejemplos oficiales en `/usr/local/zed/samples` |
| Python API | **`n` por ahora** | La instalaremos dentro de un entorno virtual (cap. 6) |
| Tools | `y` | ZED Explorer/Studio, Depth Viewer, etc. |

> Si ya respondiste `y` a la Python API no pasa nada: quedó en el Python del sistema. Igual la instalaremos también en el venv.

**Paso 5.** **Reinicia** la computadora (necesario para que se apliquen las reglas *udev* de la cámara y los sensores).

```bash
sudo reboot
```

**O con el script del repo:**

```bash
bash scripts/03_instalar_zed_sdk.sh ~/Descargas/ZED_SDK_Ubuntu24_cuda13*.zstd.run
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

> 💻 **¿Laptop con gráficos híbridos?** Si ves `Errors occurred` y `OpenGL default GPU appears incorrect`, no es un problema de la instalación: OpenGL está usando la gráfica integrada. Ejecútalo así:
>
> ```bash
> __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia ZED_Diagnostic
> ```
>
>
> Para no escribir eso cada vez, crea **una sola vez** el atajo `nvrun`:
>
> ```bash
> echo "alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'" >> ~/.bashrc
> source ~/.bashrc
> nvrun ZED_Diagnostic
> ```
>
> (o `bash scripts/05_crear_alias_nvrun.sh`). Para usar siempre la NVIDIA en lugar del atajo, ve al [capítulo 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia).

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

- **Actualizar / bajar de versión:** corre el nuevo instalador encima; reemplaza el anterior. Después **reinstala `pyzed`** (cap. 6), porque debe coincidir con la versión del SDK.
- **Desinstalar:**

  ```bash
  sudo rm -rf /usr/local/zed
  python3 -m pip uninstall pyzed
  ```

  CUDA no se borra; si quieres quitarlo: `sudo apt remove --purge "cuda-toolkit-13-X"`.

---

✅ **Listo para continuar cuando:** `ZED_Diagnostic` no muestra errores con la cámara conectada.

➡️ Siguiente: [4. Herramientas de Stereolabs](04_herramientas_stereolabs.md)

# 8. Solución de problemas

Busca tu síntoma. Antes de nada, corre:

```bash
bash scripts/00_verificar_sistema.sh
ZED_Diagnostic -c
```

---

## Driver / GPU

### `nvidia-smi: command not found` o `NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver`

1. ¿Reiniciaste después de instalar el driver? → `sudo reboot`
2. ¿Secure Boot? → `mokutil --sb-state`. Si dice `enabled`, enrola la clave MOK (capítulo 1.3) o desactívalo en la BIOS.
3. ¿Nouveau cargado? → `lsmod | grep nouveau`. Si aparece:

   ```bash
   sudo bash -c 'echo -e "blacklist nouveau\noptions nouveau modeset=0" > /etc/modprobe.d/blacklist-nouveau.conf'
   sudo update-initramfs -u && sudo reboot
   ```

4. ¿Actualizaste el kernel? El módulo DKMS debe recompilarse: `sudo apt install --reinstall nvidia-driver-XXX`.

### `ZED_Diagnostic`: `Errors occurred` + `OpenGL default GPU appears incorrect`

Pasa en **laptops con gráficos híbridos** (Intel/AMD + NVIDIA) en modo `on-demand`: las herramientas de Stereolabs usan OpenGL y este corre en la gráfica integrada. **La instalación del SDK y CUDA están bien.**

Diagnóstico:

```bash
glxinfo | grep "OpenGL vendor"   # dice Intel/AMD → ese es el problema
prime-select query               # normalmente: on-demand
```

Dos soluciones (detalle en el [capítulo 1.6](01_driver_nvidia.md#16-laptops-con-gráficos-híbridos-intelamd--nvidia)):

- **A — Conservar batería:** ejecutar las herramientas forzando la NVIDIA solo para ese programa:

  ```bash
  __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia ZED_Diagnostic
  ```

  Atajo para no escribirlo cada vez (se crea una sola vez):

  ```bash
  echo "alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'" >> ~/.bashrc
  source ~/.bashrc
  nvrun ZED_Diagnostic      # nvrun ZED_Explorer, nvrun ZED_Depth_Viewer, ...
  ```

  (o `bash scripts/05_crear_alias_nvrun.sh`)

- **B — Siempre NVIDIA:** `sudo prime-select nvidia && sudo reboot` (para volver: `sudo prime-select on-demand && sudo reboot`).

### Las herramientas de Stereolabs se ven en negro o se cierran al abrir

Misma causa que el punto anterior (OpenGL en la gráfica integrada). Ábrelas con `nvrun` o usa la forma B.

### Pantalla negra tras instalar el driver

Arranca en modo recuperación (mantén `Shift`/`Esc` en el arranque) → *root shell* → `sudo apt purge 'nvidia-*' && sudo reboot` y reinstala con `ubuntu-drivers install`.

## CUDA

### `nvcc: command not found`

Falta el PATH (capítulo 2.2, paso 4) o solo instalaste el driver. `ls /usr/local/ | grep cuda`.

### El instalador del ZED SDK dice que no encuentra CUDA o que la versión no coincide

La versión de CUDA instalada debe coincidir con la del nombre del instalador (`..._cuda13.X_...`). Instala esa versión (`sudo apt install cuda-toolkit-13-X`) o deja que el instalador la instale. **No cambies a un instalador de CUDA 12**: el proyecto usa CUDA 13 + TensorRT 11.

### `CUDA driver version is insufficient for CUDA runtime version`

Tu driver es más viejo que el CUDA que intentas usar. Para CUDA 13 necesitas driver **580 o superior** (capítulo 1); `nvidia-smi` debe mostrar "CUDA Version: 13.x".

## Cámara

### `CAMERA NOT DETECTED` / `CAMERA_NOT_DETECTED`

1. `lsusb | grep 2b03` → ¿aparece? Si no: cambia cable/puerto, evita hubs.
2. Otra aplicación la está usando (otro script, ZED Explorer abierto) → ciérrala.
3. Desconecta y reconecta la cámara.
4. Permisos: reinicia después de instalar el SDK (instala reglas udev). Puedes verificar: `ls /etc/udev/rules.d/ | grep -i slabs`.

### Solo funciona en VGA / FPS muy bajos / se congela

Está en **USB 2**. `lsusb -t` → si dice `480M`:

- Usa un puerto USB 3 (azul, o marcado SS) directamente en la placa.
- Gira el conector USB‑C.
- Cambia el cable (o usa uno activo si es largo).

### `LOW USB BANDWIDTH` o `CAMERA_EXCEEDS_BANDWIDTH`

Demasiados dispositivos en el mismo controlador USB. Conecta la cámara a otro puerto (otro controlador) o baja resolución/FPS.

### No hay datos de sensores (IMU) / `SENSORS NOT AVAILABLE`

- Reinicia tras instalar el SDK (reglas udev para el dispositivo HID).
- Actualiza el firmware: ZED Explorer lo ofrece si está desactualizado.

### `INVALID CALIBRATION FILE` / el SDK no descarga la calibración

- Revisa internet y `ls /usr/local/zed/settings/`.
- Descarga manual desde <https://calib.stereolabs.com> (capítulo 5.2).

## Profundidad

### La primera ejecución con `NEURAL` tarda muchísimo

Normal: el SDK optimiza el modelo de IA para tu GPU (una vez por modelo/GPU). Hazlo con anticipación desde `ZED_Diagnostic` (sección *AI models*).

### Profundidad con muchos huecos o ruidosa

- Escena con poca textura o poca luz → mejora iluminación.
- Lentes sucios → límpialos con paño de microfibra.
- Prueba `NEURAL` o `NEURAL_PLUS`.
- Ajusta `confidence_threshold` (más alto = menos ruido, más huecos).
- Objeto más cerca que la distancia mínima (~0.3 m).

### Distancias sistemáticamente erróneas

Ver capítulo 5.4 (prueba con cinta métrica) y 5.5 (recalibrar o restaurar fábrica).

## Python

### `ModuleNotFoundError: No module named 'pyzed'`

- ¿Activaste el venv? `source ~/zed_venv/bin/activate`
- ¿Instalaste `pyzed` dentro del venv? `python /usr/local/zed/get_python_api.py` (con el venv activo).
- `python -c "import sys; print(sys.executable)"` debe apuntar a `~/zed_venv/bin/python`.

### `ImportError: libsl_zed.so` o error de símbolos al importar `pyzed`

La versión de `pyzed` no coincide con el SDK (pasa tras actualizar el SDK). Reinstala: `pip uninstall -y pyzed && python /usr/local/zed/get_python_api.py`.

### Error de NumPy al importar `pyzed` (`numpy.dtype size changed`, `_ARRAY_API not found`)

`pyzed` se compiló contra otra versión mayor de NumPy. Reinstala `pyzed` *después* de fijar NumPy, o prueba `pip install "numpy<2"` y vuelve a ejecutar `get_python_api.py`.

### PyTorch no ve la GPU (`torch.cuda.is_available() == False`)

1. `nvidia-smi` funciona? Si no, problema de driver.
2. Se instaló la versión CPU de torch. Reinstala con CUDA:

   ```bash
   pip uninstall -y torch torchvision
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130
   ```

   (`cu130` = CUDA 13.0; también existe `cu132` = CUDA 13.2. No uses `cu12x`: el proyecto está en CUDA 13. Confirma las opciones en <https://pytorch.org/get-started/locally/>.)

### `cv2.imshow` falla (`The function is not implemented`, `qt.qpa.plugin`)

- Tienes `opencv-python-headless` instalado. `pip uninstall -y opencv-python-headless && pip install --force-reinstall opencv-python`.
- Por SSH sin pantalla: usa `--sin-ventana`.

### Error de plugin Qt "xcb" al abrir ventanas

```bash
sudo apt -y install libxcb-xinerama0 libxkbcommon-x11-0
```

### GPU sin memoria (`CUDA out of memory`)

Usa modelo YOLO más pequeño (`yolo11n.pt`), `--half`, resolución menor, `--profundidad NEURAL_LIGHT`, y cierra otras apps que usen GPU.

## ¿Nada de esto funcionó?

- Foro oficial: <https://community.stereolabs.com>
- Documentación: <https://www.stereolabs.com/docs>
- Adjunta el JSON de `ZED_Diagnostic` y la salida de `scripts/00_verificar_sistema.sh`.

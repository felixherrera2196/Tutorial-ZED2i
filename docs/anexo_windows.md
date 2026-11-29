# Anexo: ZED 2i en Windows 10/11 (resumen)

El flujo es el mismo que en Linux; solo cambian los instaladores.

## Paso a paso

1. **Driver NVIDIA**: instala el más reciente desde <https://www.nvidia.com/Download/index.aspx> o con la app de NVIDIA. Verifica en PowerShell:

   ```powershell
   nvidia-smi
   ```

2. **ZED SDK**: descarga el instalador de Windows desde <https://www.stereolabs.com/developers/release> eligiendo la versión de CUDA. Ejecútalo; si no detecta CUDA te ofrecerá instalarlo. Reinicia.

3. **CUDA manual (opcional)**: si prefieres instalarlo tú, descarga *exactamente* la versión que indica el instalador del SDK desde el [CUDA Toolkit Archive](https://developer.nvidia.com/cuda-toolkit-archive). Verifica con `nvcc --version`.

4. **Herramientas**: menú Inicio → carpeta **ZED SDK** (ZED Explorer/Studio, Depth Viewer, Sensor Viewer, ZEDfu, Diagnostic, Calibration). También en `C:\Program Files (x86)\ZED SDK\tools\`.

5. **Calibración**: los archivos están en `C:\ProgramData\Stereolabs\settings\SNxxxxxxx.conf`.

6. **Python**:

   ```powershell
   py -3 -m venv $HOME\zed_venv
   $HOME\zed_venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip numpy cython requests
   python "C:\Program Files (x86)\ZED SDK\get_python_api.py"
   cd Tutorial-ZED2i\python
   pip install -r requirements.txt
   python 00_verificar_entorno.py
   python 05_yolo_ubicacion_3d.py
   ```

   > Si PowerShell bloquea `Activate.ps1`: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Los scripts de Python de este repositorio funcionan igual en Windows. Los scripts `.sh` de la carpeta `scripts/` son solo para Linux.

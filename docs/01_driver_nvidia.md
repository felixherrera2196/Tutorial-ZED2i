# 1. Driver de la tarjeta NVIDIA

El driver es la pieza que permite que Linux hable con tu GPU. **CUDA y el ZED SDK dependen de él.** Si el driver está mal, nada de lo demás funciona.

## 1.1 Entender las tres piezas (importante)

| Pieza | Qué es | Comando para verlo |
|-------|--------|--------------------|
| **Driver NVIDIA** | Módulo del kernel + librerías (`libcuda.so`) | `nvidia-smi` |
| **CUDA Toolkit** | Compilador `nvcc` + librerías CUDA (cuBLAS, etc.) | `nvcc --version` |
| **ZED SDK** | Librerías de Stereolabs compiladas para *una* versión de CUDA | `ZED_Diagnostic` |

> 💡 `nvidia-smi` muestra arriba a la derecha "CUDA Version: XX.X". Eso **NO** es el CUDA instalado: es la versión **máxima** de CUDA que tu driver soporta. Regla: *driver nuevo soporta CUDA viejo, pero driver viejo no soporta CUDA nuevo*.

## 1.2 Paso a paso: revisar qué tienes

```bash
# ¿Linux ve la tarjeta?
lspci | grep -i nvidia

# ¿Ya hay driver NVIDIA cargado?
nvidia-smi
```

- Si `nvidia-smi` imprime una tabla con tu GPU → **ya tienes driver**. Revisa que la "CUDA Version" sea ≥ la que vas a usar (capítulo 2) y salta a 1.5.
- Si dice `command not found` o `NVIDIA-SMI has failed` → sigue con 1.3.

## 1.3 Paso a paso: instalar el driver (método recomendado de Ubuntu)

**Paso 1.** Actualiza el sistema:

```bash
sudo apt update && sudo apt -y upgrade
sudo apt -y install build-essential dkms linux-headers-$(uname -r)
```

**Paso 2.** Mira qué drivers recomienda Ubuntu para tu tarjeta:

```bash
ubuntu-drivers devices
```

Verás algo como:

```
driver   : nvidia-driver-580 - distro non-free recommended
driver   : nvidia-driver-570 - distro non-free
```

**Paso 3.** Instala el recomendado:

```bash
sudo ubuntu-drivers install
# o uno específico, p. ej.:
# sudo apt -y install nvidia-driver-580
```

> ⚠️ **Este proyecto usa CUDA 13, que necesita driver 580 o superior.** Si `ubuntu-drivers devices` recomienda uno más viejo, instala explícitamente la rama 580 o una más nueva (ej. `sudo apt -y install nvidia-driver-580`).

**Paso 4.** Reinicia:

```bash
sudo reboot
```

### Si tienes Secure Boot activado

Durante la instalación te puede aparecer una pantalla azul pidiendo una contraseña para **MOK (Machine Owner Key)**:

1. Escribe una contraseña temporal (la vas a pedir una vez).
2. Al reiniciar aparece una pantalla azul "Perform MOK management" → **Enroll MOK** → **Continue** → **Yes** → escribe la contraseña → **Reboot**.
3. Si te la saltas, el driver no carga (`nvidia-smi` falla). Solución: `sudo mokutil --import /var/lib/shim-signed/mok/MOK.der` y reinicia, o desactiva Secure Boot en la BIOS.

## 1.4 Alternativa: script de este repo

```bash
bash scripts/01_instalar_driver_nvidia.sh
```

Hace exactamente los pasos de 1.3 (con confirmaciones) y te recuerda reiniciar.

## 1.5 Verificación

```bash
nvidia-smi
```

Debes ver algo parecido a:

```
+-----------------------------------------------------------------------------+
| NVIDIA-SMI 580.xx       Driver Version: 580.xx       CUDA Version: 13.0     |
|-------------------------------+----------------------+----------------------+
| GPU  Name        ...          | Bus-Id        ...    | ...                  |
|   0  NVIDIA GeForce RTX 3060  | 00000000:01:00.0 On  |                  N/A |
+-----------------------------------------------------------------------------+
```

**Revisa la esquina superior derecha:** debe decir `CUDA Version: 13.0` o más. Si dice 12.x, tu driver es demasiado viejo para este proyecto → instala la rama 580 o superior (paso 3).

Comprueba también que el driver *nouveau* (libre) no esté cargado:

```bash
lsmod | grep nouveau   # no debe imprimir nada
```

## 1.6 Laptops con gráficos híbridos (Intel/AMD + NVIDIA)

Muchas laptops (por ejemplo ASUS ROG, Legion, Omen, etc.) tienen **dos GPUs**: la integrada (Intel/AMD) y la NVIDIA. En Ubuntu, por defecto quedan en modo **`on-demand`**: la pantalla y las ventanas se dibujan con la integrada y la NVIDIA solo se usa cuando se le pide.

**¿Afecta a la ZED?**

- **CUDA (profundidad, YOLO, Python): NO.** CUDA siempre usa la NVIDIA, sin importar el modo.
- **Herramientas gráficas de Stereolabs (OpenGL): SÍ.** `ZED_Diagnostic`, `ZED_Explorer`, `ZED_Depth_Viewer`, `ZEDfu`, etc. pueden fallar o verse en negro si OpenGL usa la integrada.

### Síntoma típico

```text
$ ZED_Diagnostic
Errors occurred
OpenGL default GPU appears incorrect, make sure that your NVIDIA driver is installed and
run "sudo prime-select nvidia" if applicable, then reboot.
"glxinfo | grep "OpenGL vendor"" should output "NVIDIA"
```

### Paso 1 — Confirmar el modo actual

```bash
sudo apt -y install mesa-utils            # trae el comando glxinfo
glxinfo | grep "OpenGL vendor"            # "Intel" o "AMD" → OpenGL NO está usando la NVIDIA
prime-select query                        # on-demand | nvidia | intel
supergfxctl -g 2>/dev/null                # solo existe si instalaste las herramientas de ASUS (asusctl/supergfxctl)
```

Si `OpenGL vendor` dice **Intel/AMD**, elige una de las dos formas siguientes.

### Forma A — Seguir en `on-demand` (ahorra batería) y usar la NVIDIA solo cuando haga falta ✅ recomendada en laptop

No cambias nada del sistema: antepones dos variables al comando para que **ese programa** use la NVIDIA.

**Paso A.1** — Probarlo:

```bash
__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia ZED_Diagnostic
```

Si así sale sin errores, tu instalación está bien.

**Paso A.2** — Crear el atajo **`nvrun`** para no escribir las variables cada vez. Se hace **una sola vez** y queda guardado en `~/.bashrc` (todas las terminales nuevas lo tendrán).

Opción 1, con el script del repo (no lo duplica si ya existe):

```bash
bash scripts/05_crear_alias_nvrun.sh
source ~/.bashrc
```

Opción 2, a mano:

```bash
echo "alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'" >> ~/.bashrc
source ~/.bashrc
```

Verifica que exista:

```bash
type nvrun     # debe decir: nvrun is aliased to `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'
```

**Paso A.3** — Usarlo con cualquier herramienta:

```bash
nvrun ZED_Diagnostic
nvrun ZED_Explorer          # o ZED_Studio
nvrun ZED_Depth_Viewer
nvrun ZED_Sensor_Viewer
nvrun ZEDfu
nvrun ZED_Calibration
```

Comprobación (debe decir NVIDIA):

```bash
nvrun glxinfo | grep "OpenGL vendor"
```

> ✅ **Probado en nuestra laptop** (ASUS ROG, RTX 4060, Ubuntu 24.04 en Xorg):
>
> | Herramienta | Con `nvrun` (forma A) |
> |-------------|------------------------|
> | `nvrun ZED_Diagnostic` | ✅ Funciona |
> | `nvrun ZED_Depth_Viewer` | ✅ Funciona — **úsalo así**, el atajo sirve |
> | `nvrun ZED_Explorer` | ⚠️ La ventana parpadea (cuadros negros intermitentes) |
>
> Para **ZED_Explorer** agregar `__GL_SYNC_TO_VBLANK=1` **no** lo arregló; con la **forma B** el parpadeo desaparece. Recomendación: usa `nvrun` para todo, y solo si necesitas ZED_Explorer (o alguna herramienta parpadea) cambia temporalmente a la forma B y luego regresa a `on-demand` para ahorrar batería.

> Los scripts de Python del tutorial **no necesitan** `nvrun`: usan CUDA (siempre NVIDIA) y las ventanas de OpenCV no dependen de OpenGL. Si algún día una ventana de un script se ve en negro, puedes correrlo igual: `nvrun python 05_yolo_ubicacion_3d.py`.

### Forma B — Usar SIEMPRE la NVIDIA (más simple, gasta más batería)

Recomendable en equipos de escritorio o si la laptop pasa conectada a la corriente.

```bash
sudo prime-select nvidia
sudo reboot
```

Después de reiniciar:

```bash
glxinfo | grep "OpenGL vendor"   # debe decir: NVIDIA Corporation
ZED_Diagnostic                    # ya sin variables ni alias
```

Para regresar al modo de ahorro de batería:

```bash
sudo prime-select on-demand
sudo reboot
```

> **Si tienes `supergfxctl`** (laptops ASUS con asusctl), usa esa herramienta en lugar de `prime-select`, porque pueden interferir entre sí: `supergfxctl -s` muestra los modos disponibles; `supergfxctl -m Hybrid` equivale a la forma A y `supergfxctl -m AsusMuxDgpu` (si existe) a la forma B.
>
> **Si tras cambiar de modo la pantalla queda en negro:** presiona `Ctrl+Alt+F3`, inicia sesión y ejecuta `sudo prime-select on-demand && sudo reboot`.

| | Forma A (`on-demand` + `nvrun`) | Forma B (`prime-select nvidia`) |
|---|---|---|
| Batería | ✅ Dura más | ❌ Dura menos |
| Comodidad | Hay que anteponer `nvrun` a las herramientas | Todo funciona directo |
| Herramientas de Stereolabs | ✅ Diagnostic y Depth Viewer; ⚠️ ZED_Explorer puede parpadear | ✅ Todas sin parpadeo |
| Cambia el sistema | No | Sí (requiere reiniciar) |
| CUDA / Python / YOLO | Funciona igual | Funciona igual |

---

✅ **Listo para continuar cuando:** `nvidia-smi` muestra tu GPU, driver 580 o superior y `CUDA Version: 13.x`.

➡️ Siguiente: [2. CUDA](02_cuda.md)

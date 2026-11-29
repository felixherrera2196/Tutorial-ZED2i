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

Muchas laptops (por ejemplo ASUS ROG, Legion, Omen, etc.) tienen **dos GPUs**: la integrada (Intel/AMD) y la NVIDIA. En Ubuntu, por defecto quedan en modo **`on-demand`**: la pantalla y las ventanas se dibujan con la integrada (ahorra batería) y la NVIDIA solo se usa cuando se le pide.

**¿Afecta a la ZED?**

| Qué vas a usar | ¿Hay que cambiar a la gráfica NVIDIA? |
|----------------|----------------------------------------|
| **Herramientas de Stereolabs** (`ZED_Diagnostic`, `ZED_Explorer`, `ZED_Depth_Viewer`, `ZED_Sensor_Viewer`, `ZEDfu`, `ZED_Calibration`) — capítulos 3, 4 y 5 | ✅ **Sí.** Usan OpenGL y en `on-demand` fallan o parpadean |
| **Scripts de Python** (`pyzed`, YOLO, OpenCV) — capítulos 6 y 7 | ❌ No hace falta: usan CUDA (siempre la NVIDIA) |

En cada capítulo del tutorial verás un recuadro 🔀 que te indica si debes cambiar de gráfica antes de seguir.

### Síntoma típico si no cambias

```text
$ ZED_Diagnostic
Errors occurred
OpenGL default GPU appears incorrect, make sure that your NVIDIA driver is installed and
run "sudo prime-select nvidia" if applicable, then reboot.
"glxinfo | grep "OpenGL vendor"" should output "NVIDIA"
```

o la ventana de `ZED_Explorer` **parpadea** (cuadros negros intermitentes).

### Paso 1 — Ver en qué modo estás

```bash
sudo apt -y install mesa-utils            # trae el comando glxinfo (solo la primera vez)
prime-select query                        # on-demand | nvidia | intel
glxinfo | grep "OpenGL vendor"            # "Intel"/"AMD" → NO estás en la NVIDIA
```

### Paso 2 — Cambiar a la gráfica NVIDIA (antes de usar las herramientas de Stereolabs)

```bash
sudo prime-select nvidia
sudo reboot
```

Después de reiniciar, verifica:

```bash
prime-select query                # debe decir: nvidia
glxinfo | grep "OpenGL vendor"    # debe decir: NVIDIA Corporation
```

Ya puedes abrir las herramientas normalmente (`ZED_Diagnostic`, `ZED_Depth_Viewer`, `ZED_Explorer`, ...).

### Paso 3 — Regresar al modo de ahorro de batería (cuando termines)

```bash
sudo prime-select on-demand
sudo reboot
```

En este modo **sí puedes** seguir usando los scripts de Python (capítulos 6 y 7).

### Alternativa sin reiniciar: el atajo `nvrun` (⚠️ puede fallar)

Existe una forma de forzar la NVIDIA **solo para un programa**, sin cambiar de modo ni reiniciar (*PRIME render offload*):

```bash
__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia ZED_Depth_Viewer
```

Y se puede guardar como atajo (una sola vez):

```bash
echo "alias nvrun='__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia'" >> ~/.bashrc
source ~/.bashrc
nvrun ZED_Depth_Viewer
```

> ⚠️ **No es confiable con todas las herramientas.** En nuestra prueba (ASUS ROG, RTX 4060, Ubuntu 24.04 en Xorg):
>
> | Herramienta | Con `nvrun` |
> |-------------|-------------|
> | `ZED_Diagnostic` | ✅ Funcionó |
> | `ZED_Depth_Viewer` | ✅ Funcionó |
> | `ZED_Explorer` | ❌ **La ventana parpadeaba** (cuadros negros intermitentes); ni `__GL_SYNC_TO_VBLANK=1` lo arregló |
>
> Además, cuando algo se ve raro con `nvrun` es difícil saber si el problema es la cámara o el atajo, y eso hace perder tiempo diagnosticando. **Por eso recomendamos cambiar de modo con `prime-select` (pasos 2 y 3)** en lugar de usar el atajo. Úsalo solo para algo rápido y, si cualquier ventana falla o parpadea, cambia de modo.

### Notas

- `prime-select` **siempre requiere reiniciar** para que el cambio se aplique.
- En PC de escritorio (una sola GPU) nada de esto aplica.
- **Si tienes `supergfxctl`** (laptops ASUS con asusctl), usa esa herramienta en lugar de `prime-select`, porque pueden interferir entre sí: `supergfxctl -s` muestra los modos; `supergfxctl -m AsusMuxDgpu` (si existe) equivale a `nvidia` y `supergfxctl -m Hybrid` a `on-demand`.
- **Si tras cambiar de modo la pantalla queda en negro:** presiona `Ctrl+Alt+F3`, inicia sesión y ejecuta `sudo prime-select on-demand && sudo reboot`.
- **Probado** en ASUS ROG Strix G16 (RTX 4060 Laptop), Ubuntu 24.04 en Xorg: en `on-demand`, `ZED_Diagnostic` daba el error de OpenGL y `ZED_Explorer` parpadeaba; con `prime-select nvidia` todo funcionó sin problemas.

---

✅ **Listo para continuar cuando:** `nvidia-smi` muestra tu GPU, driver 580 o superior y `CUDA Version: 13.x`. En laptop con dos GPUs, ya sabes cambiar de gráfica (1.6).

➡️ Siguiente: [2. CUDA](02_cuda.md)

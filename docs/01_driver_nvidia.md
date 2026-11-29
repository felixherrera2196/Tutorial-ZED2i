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

Para que todo corra en la NVIDIA:

```bash
sudo prime-select nvidia   # o "on-demand"
sudo reboot
```

En modo `on-demand` CUDA sigue funcionando (CUDA no necesita que la NVIDIA maneje la pantalla), pero si algún visor OpenGL de Stereolabs se ve en negro, prueba el modo `nvidia`.

---

✅ **Listo para continuar cuando:** `nvidia-smi` muestra tu GPU, driver 580 o superior y `CUDA Version: 13.x`.

➡️ Siguiente: [2. CUDA](02_cuda.md)

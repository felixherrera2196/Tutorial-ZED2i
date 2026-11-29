# 0. Requisitos de hardware y software

Antes de instalar nada, confirma que tu equipo puede mover la ZED 2i. Este capítulo te ahorra horas de errores raros después.

## 0.1 Qué es la ZED 2i (en 30 segundos)

La ZED 2i es una **cámara estéreo**: tiene dos cámaras separadas ~12 cm (la *línea base* o *baseline*). Como nuestros ojos, compara las dos imágenes y calcula **qué tan lejos está cada píxel**. Además trae:

- **IMU** (acelerómetro + giroscopio), **magnetómetro**, **barómetro** y **sensores de temperatura**.
- Carcasa IP66 y filtro polarizador (versión 2i).
- Rango de profundidad aproximado de 0.3 m a 20 m (útil sobre todo a menos de ~10 m).

**Clave:** la cámara por sí sola solo manda imágenes por USB. **Todo el cálculo de profundidad lo hace tu GPU NVIDIA** a través del ZED SDK (que usa CUDA). Por eso sin tarjeta NVIDIA no funciona.

## 0.2 Checklist de hardware

| Requisito | Mínimo recomendado | Cómo verificarlo |
|-----------|-------------------|------------------|
| GPU NVIDIA | Compute Capability **≥ 7.5** para SDK 5.x (RTX 20xx, 30xx, 40xx, 50xx, Quadro/RTX Ax000 recientes) | `lspci \| grep -i nvidia` y la tabla de [NVIDIA CUDA GPUs](https://developer.nvidia.com/cuda-gpus) |
| VRAM | 4 GB (8 GB si vas a correr YOLO + profundidad NEURAL) | `nvidia-smi` (después del capítulo 1) |
| Puerto USB | **USB 3.0 o superior** (puerto azul / SS) | `lsusb -t` → debe decir `5000M` o más |
| CPU | 4 núcleos o más | `nproc` |
| RAM | 8 GB (16 GB recomendado) | `free -h` |
| Disco | ~10 GB libres (CUDA + SDK + modelos IA + PyTorch) | `df -h ~` |

### ¿Y si mi GPU es más vieja (GTX 10xx, Pascal)?

Las versiones nuevas del ZED SDK subieron el mínimo. Opciones:

1. Usar una versión anterior del SDK (el *release archive* de Stereolabs) compatible con tu GPU — p. ej. ramas 4.x — y la API de Python de esa misma versión.
2. Cambiar de GPU.

Revisa siempre la página de [especificaciones recomendadas](https://www.stereolabs.com/docs/development/zed-sdk/specifications) antes de descargar.

## 0.3 Sistema operativo

- **Ubuntu 24.04 LTS** de 64 bits. Es la versión **oficial del proyecto**: toda la configuración (ZED SDK 5.5.1 + CUDA 13 + TensorRT 10) está definida y probada en 24.04. No uses 22.04 ni otra distribución.
- Kernel genérico de Ubuntu (evita kernels personalizados; complican el driver NVIDIA).
- Usuario con permisos `sudo`.
- Conexión a internet (para drivers, CUDA, SDK y para que el SDK descargue la **calibración de fábrica** la primera vez que conectas la cámara).

Verifica tu versión:

```bash
lsb_release -a
uname -r
```

## 0.4 Sobre el cable USB

La ZED 2i trae un cable USB-C → USB-A con tornillo de seguridad. Recomendaciones:

- Conéctala **directo** a la PC, no a un hub sin alimentación.
- Si necesitas más de ~3 m usa un cable **activo / de fibra óptica USB 3**. Los cables largos pasivos causan que la cámara se detecte como USB 2 o se desconecte.
- El conector USB-C es reversible pero la cámara puede comportarse distinto en una orientación con algunos cables malos: si ves `USB 2`, gíralo.

## 0.5 Ejecuta el script de diagnóstico

Este repositorio trae un script que revisa todo lo anterior y te dice qué falta:

```bash
bash scripts/00_verificar_sistema.sh
```

Lo vas a volver a correr al final de cada capítulo: es tu "semáforo".

---

✅ **Listo para continuar cuando:** tienes GPU NVIDIA compatible, puerto USB 3 y Ubuntu 24.04.

➡️ Siguiente: [1. Driver de la tarjeta NVIDIA](01_driver_nvidia.md)

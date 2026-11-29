"""
Paso 0: verifica que el entorno de Python tiene todo lo necesario.

    python 00_verificar_entorno.py
"""

import platform
import sys


def ok(msg):
    print(f"[OK]    {msg}")


def mal(msg):
    print(f"[FALTA] {msg}")


errores = 0

ok(f"Python {platform.python_version()}  ({sys.executable})")
if sys.prefix == sys.base_prefix:
    print("[AVISO] No estás en un entorno virtual (source ~/zed_venv/bin/activate)")

try:
    import numpy as np
    ok(f"numpy {np.__version__}")
except ImportError:
    mal("numpy  → pip install numpy"); errores += 1

try:
    import cv2
    ok(f"OpenCV {cv2.__version__}")
except ImportError:
    mal("OpenCV → pip install opencv-python"); errores += 1

sl = None
try:
    import pyzed.sl as sl
    try:
        version = sl.Camera.get_sdk_version()
    except Exception:
        version = "?"
    ok(f"pyzed importado — ZED SDK {version}")
except ImportError as e:
    mal(f"pyzed ({e}) → python /usr/local/zed/get_python_api.py  (con el venv activo)"); errores += 1

try:
    import torch
    cuda = torch.cuda.is_available()
    gpu = torch.cuda.get_device_name(0) if cuda else "-"
    (ok if cuda else mal)(f"PyTorch {torch.__version__} — CUDA disponible: {cuda} — GPU: {gpu}")
    if not cuda:
        errores += 1
except ImportError:
    mal("PyTorch → pip install -r requirements.txt"); errores += 1

try:
    import ultralytics
    ok(f"Ultralytics {ultralytics.__version__}")
except ImportError:
    mal("Ultralytics → pip install ultralytics"); errores += 1

if sl is not None:
    try:
        camaras = sl.Camera.get_device_list()
        if camaras:
            for c in camaras:
                ok(f"Cámara ZED detectada: {c.camera_model}  S/N {c.serial_number}  estado={c.camera_state}")
        else:
            print("[AVISO] No se detectó ninguna cámara ZED conectada (¿USB 3? ¿la está usando otra app?)")
    except Exception as e:
        print(f"[AVISO] No se pudo listar cámaras: {e}")

print()
print("Todo listo ✅" if errores == 0 else f"Hay {errores} problema(s). Ver docs/08_solucion_problemas.md")
sys.exit(1 if errores else 0)

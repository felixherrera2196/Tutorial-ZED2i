"""
Funciones compartidas por los ejemplos: argumentos comunes y apertura de la cámara ZED.

Todos los scripts aceptan:
  --svo ARCHIVO        usar una grabación .svo/.svo2 en vez de la cámara en vivo
  --resolucion R       HD2K | HD1080 | HD720 | VGA   (por defecto HD720)
  --fps N              15 | 30 | 60 | 100           (por defecto 30)
  --profundidad M      NEURAL_LIGHT | NEURAL | NEURAL_PLUS | PERFORMANCE | QUALITY | ULTRA | NONE
  --sistema S          imagen (X der, Y abajo, Z adelante) | ros (X adelante, Y izq, Z arriba)
  --serial N           abrir una cámara concreta por número de serie
  --confianza N        umbral de confianza de profundidad 1-100 (por defecto 95; con poca luz prueba 100)
"""

import argparse
import sys

try:
    import pyzed.sl as sl
except ImportError:  # mensaje claro en vez de un traceback
    print("[ERROR] No se pudo importar pyzed.\n"
          "  1) ¿Activaste el entorno?   source ~/zed_venv/bin/activate\n"
          "  2) ¿Instalaste pyzed en él? python /usr/local/zed/get_python_api.py")
    sys.exit(1)


RESOLUCIONES = {
    "HD2K": sl.RESOLUTION.HD2K,
    "HD1080": sl.RESOLUTION.HD1080,
    "HD720": sl.RESOLUTION.HD720,
    "VGA": sl.RESOLUTION.VGA,
}

SISTEMAS = {
    # Origen en el lente izquierdo. X derecha, Y abajo, Z hacia adelante (convención de imagen/OpenCV)
    "imagen": sl.COORDINATE_SYSTEM.IMAGE,
    # Convención ROS (REP-103): X adelante, Y izquierda, Z arriba
    "ros": sl.COORDINATE_SYSTEM.RIGHT_HANDED_Z_UP_X_FWD,
}


def modo_profundidad(nombre: str):
    """Convierte un texto a sl.DEPTH_MODE, avisando si la versión del SDK no lo tiene."""
    nombre = nombre.upper()
    if hasattr(sl.DEPTH_MODE, nombre):
        return getattr(sl.DEPTH_MODE, nombre)
    disponibles = [m for m in ("NEURAL_LIGHT", "NEURAL", "NEURAL_PLUS", "PERFORMANCE",
                               "QUALITY", "ULTRA", "NONE") if hasattr(sl.DEPTH_MODE, m)]
    print(f"[AVISO] DEPTH_MODE.{nombre} no existe en tu versión del SDK. "
          f"Disponibles: {', '.join(disponibles)}. Usando NEURAL.")
    return sl.DEPTH_MODE.NEURAL


def argumentos_base(descripcion: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=descripcion,
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--svo", default=None, help="Archivo .svo/.svo2 a reproducir en vez de la cámara")
    p.add_argument("--resolucion", default="HD720", choices=list(RESOLUCIONES))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--profundidad", default="NEURAL",
                   help="NEURAL_LIGHT | NEURAL | NEURAL_PLUS | PERFORMANCE | QUALITY | ULTRA | NONE")
    p.add_argument("--sistema", default="imagen", choices=list(SISTEMAS),
                   help="Sistema de coordenadas de las mediciones 3D")
    p.add_argument("--min-dist", type=float, default=0.3, help="Distancia mínima de profundidad (m)")
    p.add_argument("--max-dist", type=float, default=20.0, help="Distancia máxima de profundidad (m)")
    p.add_argument("--serial", type=int, default=None, help="Número de serie de la cámara a abrir")
    p.add_argument("--confianza", type=int, default=95,
                   help="Umbral de confianza de profundidad 1-100 (más alto = menos huecos, más ruido)")
    p.add_argument("--confianza-textura", type=int, default=100,
                   help="Umbral de confianza por textura 1-100")
    return p


def crear_init_params(args) -> "sl.InitParameters":
    init = sl.InitParameters()
    if args.svo:
        init.set_from_svo_file(args.svo)
        init.svo_real_time_mode = False  # procesa todos los cuadros aunque vaya lento
    else:
        if args.serial is not None:
            init.set_from_serial_number(args.serial)
        init.camera_resolution = RESOLUCIONES[args.resolucion]
        init.camera_fps = args.fps
    init.depth_mode = modo_profundidad(args.profundidad)
    init.coordinate_units = sl.UNIT.METER
    init.coordinate_system = SISTEMAS[args.sistema]
    init.depth_minimum_distance = args.min_dist
    init.depth_maximum_distance = args.max_dist
    return init


def abrir_camara(args, init=None) -> "sl.Camera":
    """Abre la cámara (o el SVO) y termina el programa con un mensaje útil si falla."""
    if init is None:
        init = crear_init_params(args)
    zed = sl.Camera()
    print("[INFO] Abriendo", f"SVO {args.svo}" if args.svo else "cámara ZED", "...")
    print("[INFO] (la primera vez con un modo NEURAL el SDK optimiza el modelo: puede tardar minutos)")
    err = zed.open(init)
    if err != sl.ERROR_CODE.SUCCESS:
        print(f"[ERROR] No se pudo abrir: {err}")
        if "NOT_DETECTED" in str(err) or "NOT DETECTED" in str(err):
            print("  - ¿Está conectada a un puerto USB 3? ¿Otra aplicación la está usando?")
            print("  - Revisa con: lsusb | grep 2b03   y   ZED_Diagnostic")
        sys.exit(1)
    info = zed.get_camera_information()
    res = info.camera_configuration.resolution
    print(f"[OK] {info.camera_model}  S/N {info.serial_number}  "
          f"{res.width}x{res.height} @ {info.camera_configuration.fps:.0f} fps")
    return zed


def crear_runtime(args) -> "sl.RuntimeParameters":
    """Parámetros por cuadro, con los umbrales de confianza elegidos en la línea de comandos."""
    runtime = sl.RuntimeParameters()
    runtime.confidence_threshold = getattr(args, "confianza", 95)
    runtime.texture_confidence_threshold = getattr(args, "confianza_textura", 100)
    return runtime


def es_fin_de_svo(err) -> bool:
    return err == sl.ERROR_CODE.END_OF_SVOFILE_REACHED


def opciones_precision(usar_fp16: bool) -> dict:
    """Argumentos de precisión para model.predict().

    Ultralytics >= 8.4.80 reemplazó 'half' por 'quantize' (16 = FP16) y avisa si se usa 'half'.
    Solo pasamos la opción cuando se pide FP16, y con el nombre que entienda la versión instalada.
    """
    if not usar_fp16:
        return {}
    try:
        import ultralytics
        partes = tuple(int(x) for x in ultralytics.__version__.split(".")[:3])
    except Exception:
        partes = (0, 0, 0)
    return {"quantize": 16} if partes >= (8, 4, 80) else {"half": True}

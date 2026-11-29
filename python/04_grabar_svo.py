"""
Paso 4: grabar un archivo SVO (imágenes estéreo + sensores) para reproducirlo después.

    python 04_grabar_svo.py --salida prueba.svo2 --segundos 30
    # luego:
    python 05_yolo_ubicacion_3d.py --svo prueba.svo2
"""

import time

import cv2
import pyzed.sl as sl

from zed_comun import abrir_camara, argumentos_base

COMPRESION = {
    "H264": sl.SVO_COMPRESSION_MODE.H264,
    "H265": sl.SVO_COMPRESSION_MODE.H265,
    "LOSSLESS": sl.SVO_COMPRESSION_MODE.LOSSLESS,
}


def main():
    p = argumentos_base("Grabar SVO")
    p.add_argument("--salida", default="grabacion.svo2")
    p.add_argument("--segundos", type=float, default=30.0)
    p.add_argument("--compresion", default="H264", choices=list(COMPRESION))
    p.add_argument("--sin-ventana", action="store_true")
    args = p.parse_args()
    args.svo = None
    args.profundidad = "NONE"  # la profundidad se calcula al reproducir, no hace falta ahora

    zed = abrir_camara(args)
    rec = sl.RecordingParameters(args.salida, COMPRESION[args.compresion])
    err = zed.enable_recording(rec)
    if err != sl.ERROR_CODE.SUCCESS:
        print(f"[ERROR] No se pudo iniciar la grabación: {err}")
        zed.close()
        return

    runtime = sl.RuntimeParameters()
    img = sl.Mat()
    cuadros = 0
    t0 = time.time()
    print(f"[REC] Grabando {args.segundos:.0f} s en {args.salida} ... (q para detener)")
    while time.time() - t0 < args.segundos:
        if zed.grab(runtime) != sl.ERROR_CODE.SUCCESS:
            continue
        cuadros += 1
        if not args.sin_ventana:
            zed.retrieve_image(img, sl.VIEW.LEFT)
            vista = cv2.cvtColor(img.get_data(), cv2.COLOR_BGRA2BGR)
            cv2.putText(vista, f"REC {time.time() - t0:5.1f}s  cuadros={cuadros}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2, cv2.LINE_AA)
            cv2.imshow("Grabando SVO", vista)
            if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
                break

    zed.disable_recording()
    zed.close()
    cv2.destroyAllWindows()
    print(f"[OK] {cuadros} cuadros guardados en {args.salida}")


if __name__ == "__main__":
    main()

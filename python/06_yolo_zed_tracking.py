"""
Paso 6 (avanzado): YOLO detecta en 2D y el ZED SDK calcula 3D + tracking.

Usamos la detección de objetos "custom" del ZED SDK: le pasamos (ingest) las cajas de YOLO
y el SDK nos devuelve por cada objeto:
  - un ID que se mantiene entre cuadros (tracking)
  - posición 3D, velocidad y dimensiones (caja 3D)
  - estado de seguimiento

Con --marco mundo las posiciones quedan en un marco fijo (el punto donde arrancó la cámara),
gracias al tracking de posición visual-inercial de la ZED.

Uso:
    python 06_yolo_zed_tracking.py
    python 06_yolo_zed_tracking.py --marco mundo --clases 0
"""

import time

import cv2
import numpy as np
import pyzed.sl as sl
from ultralytics import YOLO

from zed_comun import abrir_camara, crear_runtime, argumentos_base, es_fin_de_svo, opciones_precision


def cajas_yolo_a_zed(resultado):
    """Convierte las cajas de Ultralytics a la lista de sl.CustomBoxObjectData que espera el SDK."""
    objetos = []
    for caja in resultado.boxes:
        x1, y1, x2, y2 = caja.xyxy[0].tolist()
        o = sl.CustomBoxObjectData()
        o.unique_object_id = sl.generate_unique_id()
        o.probability = float(caja.conf[0])
        o.label = int(caja.cls[0])
        # 4 esquinas en orden: sup-izq, sup-der, inf-der, inf-izq
        o.bounding_box_2d = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype=np.float32)
        o.is_grounded = False  # True si el objeto siempre está en el piso (personas, carros) → tracking más estable
        objetos.append(o)
    return objetos


def color_por_id(i: int):
    rng = np.random.default_rng(i * 13 + 1)
    return tuple(int(c) for c in rng.integers(60, 255, size=3))


def main():
    p = argumentos_base("YOLO + ZED SDK: posición 3D y tracking")
    p.add_argument("--modelo", default="yolo26n.pt")
    p.add_argument("--conf", type=float, default=0.4)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--clases", type=int, nargs="*", default=None)
    p.add_argument("--half", action="store_true")
    p.add_argument("--marco", default="camara", choices=["camara", "mundo"],
                   help="Marco de referencia de las posiciones 3D")
    p.add_argument("--sin-ventana", action="store_true")
    args = p.parse_args()

    zed = abrir_camara(args)

    # 1) Tracking de posición (lo requiere el tracking de objetos) ------------------------
    err = zed.enable_positional_tracking(sl.PositionalTrackingParameters())
    if err != sl.ERROR_CODE.SUCCESS:
        print(f"[ERROR] Tracking de posición: {err}")
        zed.close()
        return

    # 2) Detección de objetos en modo "cajas personalizadas" -----------------------------
    obj_param = sl.ObjectDetectionParameters()
    obj_param.detection_model = sl.OBJECT_DETECTION_MODEL.CUSTOM_BOX_OBJECTS
    obj_param.enable_tracking = True
    err = zed.enable_object_detection(obj_param)
    if err != sl.ERROR_CODE.SUCCESS:
        print(f"[ERROR] enable_object_detection: {err}")
        zed.close()
        return

    runtime = crear_runtime(args)
    runtime.measure3D_reference_frame = (sl.REFERENCE_FRAME.WORLD if args.marco == "mundo"
                                         else sl.REFERENCE_FRAME.CAMERA)

    # Según la versión del SDK los objetos custom se piden con una u otra función
    usar_custom = hasattr(zed, "retrieve_custom_objects") and hasattr(sl, "CustomObjectDetectionRuntimeParameters")
    od_runtime = (sl.CustomObjectDetectionRuntimeParameters() if usar_custom
                  else sl.ObjectDetectionRuntimeParameters())

    modelo = YOLO(args.modelo)
    try:
        import torch
        dispositivo = 0 if torch.cuda.is_available() else "cpu"
    except ImportError:
        dispositivo = "cpu"
    nombres = modelo.names

    img_zed = sl.Mat()
    objetos = sl.Objects()
    pose = sl.Pose()
    cuadro, t_prev, fps = 0, time.time(), 0.0
    print(f"[INFO] Posiciones en marco '{args.marco}' (metros). q para salir.")

    try:
        while True:
            err = zed.grab(runtime)
            if es_fin_de_svo(err):
                break
            if err != sl.ERROR_CODE.SUCCESS:
                continue

            zed.retrieve_image(img_zed, sl.VIEW.LEFT)
            frame = cv2.cvtColor(img_zed.get_data(), cv2.COLOR_BGRA2BGR)

            # 3) YOLO en 2D → se lo damos al SDK -----------------------------------------
            res = modelo.predict(frame, conf=args.conf, imgsz=args.imgsz, classes=args.clases,
                                 device=dispositivo, verbose=False, **opciones_precision(args.half))[0]
            zed.ingest_custom_box_objects(cajas_yolo_a_zed(res))

            # 4) El SDK devuelve objetos 3D con ID --------------------------------------
            if usar_custom:
                zed.retrieve_custom_objects(objetos, od_runtime)
            else:
                zed.retrieve_objects(objetos, od_runtime)

            estado_cam = zed.get_position(pose, sl.REFERENCE_FRAME.WORLD)
            cam_t = pose.get_translation(sl.Translation()).get()

            if cuadro % 10 == 0:
                print(f"[cuadro {cuadro}] {len(objetos.object_list)} objeto(s) ~{fps:.1f} fps | "
                      f"cámara en mundo: ({cam_t[0]:+.2f}, {cam_t[1]:+.2f}, {cam_t[2]:+.2f}) [{estado_cam}]")

            for obj in objetos.object_list:
                if obj.tracking_state != sl.OBJECT_TRACKING_STATE.OK:
                    continue
                nombre = nombres.get(obj.raw_label, str(obj.raw_label)) if isinstance(nombres, dict) \
                    else nombres[obj.raw_label]
                X, Y, Z = obj.position
                vx, vy, vz = obj.velocity
                dist = float(np.linalg.norm(obj.position))
                rapidez = float(np.linalg.norm(obj.velocity))

                if cuadro % 10 == 0:
                    print(f"  id={obj.id:<3} {nombre:<12} X={X:+.2f} Y={Y:+.2f} Z={Z:+.2f} m  "
                          f"dist={dist:.2f} m  vel={rapidez:.2f} m/s")

                caja = np.array(obj.bounding_box_2d)
                if caja.shape[0] == 4:
                    (x1, y1), (x2, y2) = caja[0].astype(int), caja[2].astype(int)
                    color = color_por_id(obj.id)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    texto = f"#{obj.id} {nombre} {dist:.2f}m"
                    cv2.putText(frame, texto, (x1, max(15, y1 - 22)), cv2.FONT_HERSHEY_SIMPLEX,
                                0.55, color, 2, cv2.LINE_AA)
                    cv2.putText(frame, f"({X:+.2f},{Y:+.2f},{Z:+.2f}) {rapidez:.1f}m/s",
                                (x1, max(30, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

            ahora = time.time()
            fps = 0.9 * fps + 0.1 / max(1e-6, ahora - t_prev)
            t_prev = ahora
            cuadro += 1

            if not args.sin_ventana:
                cv2.imshow("ZED 2i + YOLO + tracking (q para salir)", frame)
                if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        zed.disable_object_detection()
        zed.disable_positional_tracking()
        zed.close()


if __name__ == "__main__":
    main()

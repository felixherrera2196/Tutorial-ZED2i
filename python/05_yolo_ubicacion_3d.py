"""
Paso 5: detector YOLO (Ultralytics) + ZED 2i → ubicación 3D de cada objeto detectado.

Idea:
  1. La ZED entrega la imagen izquierda y una nube de puntos XYZ alineada píxel a píxel.
  2. YOLO detecta cajas 2D en la imagen.
  3. Para cada caja tomamos los puntos 3D de su zona central, quitamos los inválidos
     (NaN / inf) y calculamos la MEDIANA → posición (X, Y, Z) robusta del objeto.

Uso:
    python 05_yolo_ubicacion_3d.py
    python 05_yolo_ubicacion_3d.py --modelo yolo26s.pt --conf 0.5 --clases 0 39
    python 05_yolo_ubicacion_3d.py --svo prueba.svo2 --csv detecciones.csv
    python 05_yolo_ubicacion_3d.py --sistema ros          # X adelante, Y izquierda, Z arriba

Teclas: q / Esc = salir   |   p = pausa
"""

import csv
import time

import cv2
import numpy as np
import pyzed.sl as sl
from ultralytics import YOLO

from zed_comun import abrir_camara, crear_runtime, argumentos_base, es_fin_de_svo, opciones_precision


# --------------------------------------------------------------------------------------
# Núcleo: de caja 2D a posición 3D
# --------------------------------------------------------------------------------------
def posicion_3d_caja(nube_xyz: np.ndarray, x1, y1, x2, y2, fraccion_centro=0.5, min_puntos=20):
    """
    Calcula la posición 3D (mediana) de los puntos dentro de la zona central de una caja.

    nube_xyz         arreglo (H, W, 3) float32 con X, Y, Z en metros
    x1..y2           esquinas de la caja en píxeles
    fraccion_centro  qué fracción (ancho/alto) de la caja usar, centrada. 0.5 = la mitad central
    Devuelve (X, Y, Z, distancia, n_puntos) o None si no hay suficientes puntos válidos.
    """
    h, w = nube_xyz.shape[:2]
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    medio_ancho = max(1.0, (x2 - x1) * fraccion_centro / 2.0)
    medio_alto = max(1.0, (y2 - y1) * fraccion_centro / 2.0)

    xa, xb = int(max(0, cx - medio_ancho)), int(min(w, cx + medio_ancho))
    ya, yb = int(max(0, cy - medio_alto)), int(min(h, cy + medio_alto))
    if xb <= xa or yb <= ya:
        return None

    region = nube_xyz[ya:yb, xa:xb].reshape(-1, 3)
    validos = region[np.isfinite(region).all(axis=1)]
    if len(validos) < min_puntos:
        return None

    X, Y, Z = np.median(validos, axis=0)
    distancia = float(np.sqrt(X * X + Y * Y + Z * Z))
    return float(X), float(Y), float(Z), distancia, len(validos)


# --------------------------------------------------------------------------------------
# Dibujo
# --------------------------------------------------------------------------------------
def color_por_clase(clase_id: int):
    rng = np.random.default_rng(clase_id * 7 + 3)
    return tuple(int(c) for c in rng.integers(60, 255, size=3))


def dibujar(frame, x1, y1, x2, y2, etiqueta, linea2, color):
    """Dibuja la caja y hasta dos líneas de texto encima (o dentro si no cabe)."""
    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    lineas = [t for t in (etiqueta, linea2) if t]
    fuente, escala = cv2.FONT_HERSHEY_SIMPLEX, 0.5
    alto_linea = cv2.getTextSize("Ag", fuente, escala, 1)[0][1] + 8
    y_inicio = y1 - alto_linea * len(lineas)
    if y_inicio < 0:  # no cabe arriba → dentro de la caja
        y_inicio = y1
    for i, txt in enumerate(lineas):
        (tw, th), _ = cv2.getTextSize(txt, fuente, escala, 1)
        y_base = y_inicio + (i + 1) * alto_linea - 4
        cv2.rectangle(frame, (x1, y_base - th - 4), (x1 + tw + 6, y_base + 4), color, -1)
        cv2.putText(frame, txt, (x1 + 3, y_base), fuente, escala, (0, 0, 0), 1, cv2.LINE_AA)


# --------------------------------------------------------------------------------------
# Programa principal
# --------------------------------------------------------------------------------------
def main():
    p = argumentos_base("YOLO + ZED 2i: ubicación 3D de objetos")
    p.add_argument("--modelo", default="yolo26n.pt",
                   help="Modelo de detección de Ultralytics (.pt, .onnx, .engine). Ej: yolo11n.pt, yolo26s.pt")
    p.add_argument("--conf", type=float, default=0.4, help="Confianza mínima de YOLO")
    p.add_argument("--iou", type=float, default=0.5, help="Umbral IoU para NMS")
    p.add_argument("--imgsz", type=int, default=640, help="Tamaño de entrada de YOLO")
    p.add_argument("--clases", type=int, nargs="*", default=None,
                   help="IDs de clases a detectar (COCO: 0=persona, 2=carro, 39=botella, 56=silla...)")
    p.add_argument("--half", action="store_true", help="Inferencia FP16 en GPU (más rápido)")
    p.add_argument("--fraccion-centro", type=float, default=0.5,
                   help="Fracción central de la caja usada para calcular la posición 3D")
    p.add_argument("--csv", default=None, help="Guardar detecciones en este archivo CSV")
    p.add_argument("--sin-ventana", action="store_true", help="No mostrar ventana (solo terminal)")
    p.add_argument("--imprimir-cada", type=int, default=10, help="Imprimir en terminal cada N cuadros")
    args = p.parse_args()

    # 1) Cámara -----------------------------------------------------------------------
    zed = abrir_camara(args)
    runtime = crear_runtime(args)
    img_zed = sl.Mat()
    nube_zed = sl.Mat()

    # 2) YOLO (se carga una sola vez; la primera vez descarga los pesos) ----------------
    print(f"[INFO] Cargando modelo {args.modelo} ...")
    modelo = YOLO(args.modelo)
    try:
        import torch
        dispositivo = 0 if torch.cuda.is_available() else "cpu"
    except ImportError:
        dispositivo = "cpu"
    print(f"[INFO] YOLO en dispositivo: {'GPU' if dispositivo == 0 else 'CPU (lento)'}")
    nombres = modelo.names

    # 3) CSV opcional ------------------------------------------------------------------
    archivo_csv = escritor = None
    if args.csv:
        archivo_csv = open(args.csv, "w", newline="")
        escritor = csv.writer(archivo_csv)
        escritor.writerow(["cuadro", "timestamp_ns", "clase", "conf", "x1", "y1", "x2", "y2",
                           "X_m", "Y_m", "Z_m", "distancia_m", "sistema"])

    ejes = "X der, Y abajo, Z adelante" if args.sistema == "imagen" else "X adelante, Y izq, Z arriba"
    print(f"[INFO] Coordenadas en metros, origen en el lente izquierdo ({ejes})")

    cuadro = 0
    pausado = False
    t_prev = time.time()
    fps = 0.0
    frame = None

    try:
        while True:
            if not pausado:
                err = zed.grab(runtime)
                if es_fin_de_svo(err):
                    print("[INFO] Fin del SVO")
                    break
                if err != sl.ERROR_CODE.SUCCESS:
                    continue

                # 4) Imagen izquierda + nube de puntos (alineadas) ------------------------
                zed.retrieve_image(img_zed, sl.VIEW.LEFT)
                zed.retrieve_measure(nube_zed, sl.MEASURE.XYZRGBA)
                frame = cv2.cvtColor(img_zed.get_data(), cv2.COLOR_BGRA2BGR)
                nube = nube_zed.get_data()[:, :, :3]
                ts = zed.get_timestamp(sl.TIME_REFERENCE.IMAGE).get_nanoseconds()

                # 5) Detección ------------------------------------------------------------
                res = modelo.predict(frame, conf=args.conf, iou=args.iou, imgsz=args.imgsz,
                                     classes=args.clases, device=dispositivo, **opciones_precision(args.half),
                                     verbose=False)[0]

                detecciones = []
                for caja in res.boxes:
                    x1, y1, x2, y2 = caja.xyxy[0].tolist()
                    clase_id = int(caja.cls[0])
                    conf = float(caja.conf[0])
                    nombre = nombres.get(clase_id, str(clase_id)) if isinstance(nombres, dict) else nombres[clase_id]

                    # 6) Posición 3D ------------------------------------------------------
                    pos = posicion_3d_caja(nube, x1, y1, x2, y2, args.fraccion_centro)
                    detecciones.append((nombre, clase_id, conf, (x1, y1, x2, y2), pos))

                    color = color_por_clase(clase_id)
                    if pos:
                        X, Y, Z, dist, _ = pos
                        etiqueta = f"{nombre} {conf:.2f} | {dist:.2f} m"
                        linea2 = f"X={X:+.2f} Y={Y:+.2f} Z={Z:+.2f}"
                    else:
                        etiqueta = f"{nombre} {conf:.2f} | sin profundidad"
                        linea2 = ""
                    dibujar(frame, x1, y1, x2, y2, etiqueta, linea2, color)

                    if escritor:
                        fila = [cuadro, ts, nombre, f"{conf:.3f}", int(x1), int(y1), int(x2), int(y2)]
                        fila += [f"{v:.3f}" for v in pos[:4]] if pos else ["", "", "", ""]
                        escritor.writerow(fila + [args.sistema])

                # 7) Reporte en terminal -------------------------------------------------
                if cuadro % args.imprimir_cada == 0:
                    print(f"[cuadro {cuadro}] {len(detecciones)} objeto(s)  ~{fps:.1f} fps")
                    for i, (nombre, _, conf, _, pos) in enumerate(detecciones):
                        if pos:
                            X, Y, Z, dist, _ = pos
                            print(f"  #{i} {nombre:<12} conf={conf:.2f}  X={X:+.2f}  Y={Y:+.2f}  "
                                  f"Z={Z:+.2f} m  dist={dist:.2f} m")
                        else:
                            print(f"  #{i} {nombre:<12} conf={conf:.2f}  (sin profundidad válida)")

                ahora = time.time()
                fps = 0.9 * fps + 0.1 * (1.0 / max(1e-6, ahora - t_prev))
                t_prev = ahora
                cuadro += 1

            # 8) Mostrar -----------------------------------------------------------------
            if not args.sin_ventana and frame is not None:
                vista = frame.copy()
                cv2.putText(vista, f"{fps:.1f} FPS" + ("  [PAUSA]" if pausado else ""), (10, 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow("ZED 2i + YOLO (q para salir)", vista)
                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), 27):
                    break
                if tecla == ord("p"):
                    pausado = not pausado
    except KeyboardInterrupt:
        pass
    finally:
        if archivo_csv:
            archivo_csv.close()
            print(f"[OK] Detecciones guardadas en {args.csv}")
        cv2.destroyAllWindows()
        zed.close()


if __name__ == "__main__":
    main()

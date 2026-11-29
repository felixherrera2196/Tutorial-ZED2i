"""
Paso 2: ver imagen + mapa de profundidad y medir distancias haciendo clic.

    python 02_profundidad_click.py
    Teclas:  clic izquierdo = medir   |  c = borrar mediciones  |  q / Esc = salir
"""

import math

import cv2
import numpy as np
import pyzed.sl as sl

from zed_comun import abrir_camara, crear_runtime, argumentos_base, es_fin_de_svo

VENTANA = "ZED 2i - imagen | profundidad  (clic para medir, q para salir)"
puntos = []  # píxeles (u, v) en la imagen izquierda


def on_mouse(evento, x, y, flags, ancho_img):
    if evento == cv2.EVENT_LBUTTONDOWN:
        # Si hacen clic en la mitad derecha (profundidad), lo convertimos a la imagen izquierda
        puntos.append((x % ancho_img, y))
        if len(puntos) > 8:
            puntos.pop(0)


def main():
    args = argumentos_base("Mide distancias con el mouse").parse_args()
    zed = abrir_camara(args)

    runtime = crear_runtime(args)
    img_zed, prof_vis_zed, nube_zed = sl.Mat(), sl.Mat(), sl.Mat()

    res = zed.get_camera_information().camera_configuration.resolution
    cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(VENTANA, on_mouse, res.width)

    while True:
        err = zed.grab(runtime)
        if es_fin_de_svo(err):
            zed.set_svo_position(0)  # repetir el SVO
            continue
        if err != sl.ERROR_CODE.SUCCESS:
            continue

        zed.retrieve_image(img_zed, sl.VIEW.LEFT)
        zed.retrieve_image(prof_vis_zed, sl.VIEW.DEPTH)       # solo para VER (8 bits)
        zed.retrieve_measure(nube_zed, sl.MEASURE.XYZ)       # para MEDIR (float32, metros)

        img = cv2.cvtColor(img_zed.get_data(), cv2.COLOR_BGRA2BGR)
        prof = cv2.cvtColor(prof_vis_zed.get_data(), cv2.COLOR_BGRA2BGR)
        nube = nube_zed.get_data()

        for (u, v) in puntos:
            x, y, z = (float(c) for c in nube[v, u, :3])
            if all(math.isfinite(c) for c in (x, y, z)):
                d = math.sqrt(x * x + y * y + z * z)
                texto = f"{d:.2f} m  (X={x:+.2f} Y={y:+.2f} Z={z:+.2f})"
                color = (0, 255, 0)
            else:
                texto = "sin dato"
                color = (0, 0, 255)
            for lienzo in (img, prof):
                cv2.drawMarker(lienzo, (u, v), color, cv2.MARKER_CROSS, 20, 2)
                cv2.putText(lienzo, texto, (u + 8, v - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                            (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(lienzo, texto, (u + 8, v - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                            color, 1, cv2.LINE_AA)

        cv2.imshow(VENTANA, np.hstack([img, prof]))
        tecla = cv2.waitKey(1) & 0xFF
        if tecla in (ord("q"), 27):
            break
        if tecla == ord("c"):
            puntos.clear()

    cv2.destroyAllWindows()
    zed.close()


if __name__ == "__main__":
    main()

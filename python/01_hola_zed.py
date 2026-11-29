"""
Paso 1: abrir la ZED 2i, mostrar su información y calibración, y medir la distancia del píxel central.

    python 01_hola_zed.py
    python 01_hola_zed.py --svo prueba.svo2
"""

import math

import pyzed.sl as sl

from zed_comun import abrir_camara, crear_runtime, argumentos_base, es_fin_de_svo


def imprimir_info(zed: sl.Camera):
    info = zed.get_camera_information()
    conf = info.camera_configuration
    print("\n=== Información de la cámara ===")
    print(f"Modelo:           {info.camera_model}")
    print(f"Número de serie:  {info.serial_number}")
    print(f"Firmware cámara:  {conf.firmware_version}")
    try:
        print(f"Firmware sensores:{info.sensors_configuration.firmware_version:>6}")
    except AttributeError:
        pass
    print(f"Resolución:       {conf.resolution.width} x {conf.resolution.height}")
    print(f"FPS:              {conf.fps:.0f}")

    calib = conf.calibration_parameters  # parámetros de las imágenes RECTIFICADAS
    izq = calib.left_cam
    print("\n=== Calibración (imagen izquierda rectificada) ===")
    print(f"fx={izq.fx:.1f}  fy={izq.fy:.1f}  cx={izq.cx:.1f}  cy={izq.cy:.1f}")
    print(f"FOV horizontal={izq.h_fov:.1f}°  vertical={izq.v_fov:.1f}°")
    try:
        baseline = calib.get_camera_baseline()
    except AttributeError:
        baseline = abs(calib.stereo_transform.get_translation().get()[0])
    print(f"Baseline = {baseline * 1000:.1f} mm   (unidades configuradas: metros)")
    print(f"Archivo de calibración: /usr/local/zed/settings/SN{info.serial_number}.conf")


def main():
    args = argumentos_base("Hola ZED: info de la cámara y distancia del centro").parse_args()
    zed = abrir_camara(args)
    imprimir_info(zed)

    runtime = crear_runtime(args)
    nube = sl.Mat()
    print("\n=== Capturando 50 cuadros ===")
    for i in range(50):
        err = zed.grab(runtime)
        if es_fin_de_svo(err):
            break
        if err != sl.ERROR_CODE.SUCCESS:
            continue
        zed.retrieve_measure(nube, sl.MEASURE.XYZ)
        u, v = nube.get_width() // 2, nube.get_height() // 2
        _, p = nube.get_value(u, v)  # p = [X, Y, Z, (relleno)]
        x, y, z = p[0], p[1], p[2]
        if all(math.isfinite(c) for c in (x, y, z)):
            dist = math.sqrt(x * x + y * y + z * z)
            print(f"cuadro {i:02d}: centro ({u},{v}) → X={x:+.2f} Y={y:+.2f} Z={z:+.2f} m | distancia {dist:.2f} m")
        else:
            print(f"cuadro {i:02d}: sin profundidad válida en el centro (muy cerca/lejos o sin textura)")

    zed.close()
    print("\nListo ✅")


if __name__ == "__main__":
    main()

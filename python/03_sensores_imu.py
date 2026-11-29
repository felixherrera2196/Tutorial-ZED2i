"""
Paso 3: leer los sensores de la ZED 2i (IMU, magnetómetro, barómetro, temperatura).

    python 03_sensores_imu.py
    python 03_sensores_imu.py --segundos 20
"""

import math
import time

import pyzed.sl as sl

from zed_comun import abrir_camara, argumentos_base


def cuaternion_a_euler(qx, qy, qz, qw):
    """Devuelve (roll, pitch, yaw) en grados."""
    roll = math.atan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx * qx + qy * qy))
    s = max(-1.0, min(1.0, 2 * (qw * qy - qz * qx)))
    pitch = math.asin(s)
    yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
    return tuple(math.degrees(a) for a in (roll, pitch, yaw))


def main():
    p = argumentos_base("Lectura de sensores de la ZED 2i")
    p.add_argument("--segundos", type=float, default=10.0)
    args = p.parse_args()
    args.profundidad = "NONE"  # no necesitamos profundidad para los sensores
    zed = abrir_camara(args)

    datos = sl.SensorsData()
    t_fin = time.time() + args.segundos
    ultimo_ts = 0

    print("Mueve la cámara para ver cómo cambian los valores. Ctrl+C para salir.\n")
    try:
        while time.time() < t_fin:
            if zed.get_sensors_data(datos, sl.TIME_REFERENCE.CURRENT) != sl.ERROR_CODE.SUCCESS:
                continue
            imu = datos.get_imu_data()
            ts = imu.timestamp.get_milliseconds()
            if ts == ultimo_ts:
                continue
            ultimo_ts = ts

            qx, qy, qz, qw = imu.get_pose().get_orientation().get()
            roll, pitch, yaw = cuaternion_a_euler(qx, qy, qz, qw)
            ax, ay, az = imu.get_linear_acceleration()
            gx, gy, gz = imu.get_angular_velocity()

            mag = datos.get_magnetometer_data().get_magnetic_field_calibrated()
            baro = datos.get_barometer_data()
            temp = datos.get_temperature_data()
            t_imu = temp.get(sl.SENSOR_LOCATION.IMU)

            print(f"Orientación  roll={roll:+7.1f}° pitch={pitch:+7.1f}° yaw={yaw:+7.1f}°")
            print(f"Aceleración  [{ax:+6.2f}, {ay:+6.2f}, {az:+6.2f}] m/s²   |a|={math.sqrt(ax*ax+ay*ay+az*az):.2f}")
            print(f"Giro         [{gx:+7.2f}, {gy:+7.2f}, {gz:+7.2f}] °/s")
            print(f"Magnético    [{mag[0]:+6.1f}, {mag[1]:+6.1f}, {mag[2]:+6.1f}] µT")
            print(f"Presión      {baro.pressure:.1f} hPa   Temperatura IMU {t_imu:.1f} °C")
            print("-" * 60)
            time.sleep(0.25)  # imprimimos ~4 veces por segundo (la IMU corre a ~400 Hz)
    except KeyboardInterrupt:
        pass

    zed.close()


if __name__ == "__main__":
    main()

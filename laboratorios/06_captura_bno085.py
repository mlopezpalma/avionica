"""Captura opcional de una IMU real (Adafruit BNO085) para el lab. 6.

Graba t, gx, gy, gz (rad/s) y ax, ay, az (m/s²) en el formato que lee
06_deriva_imu.py --csv. Necesita una placa con I²C y Blinka (por
ejemplo, una Raspberry Pi) y la biblioteca de Adafruit:
    pip install adafruit-circuitpython-bno08x
No forma parte del montaje del libro ni de las pruebas, y los autores
no la han ejecutado con hardware: compruébala con la IMU quieta antes
de usarla (debe dar az ≈ −9,8 m/s² con la placa horizontal).

Ejes: el BNO085 usa z hacia arriba; el libro, x adelante, y a la
derecha y z abajo. Se convierte con (x, −y, −z).

Uso: python laboratorios/06_captura_bno085.py salida.csv 240
"""
import sys
import time


def main(ruta, segundos, hz=25.0):
    import board  # noqa: PLC0415  (solo con el hardware)
    from adafruit_bno08x import (BNO_REPORT_ACCELEROMETER,
                                 BNO_REPORT_GYROSCOPE)
    from adafruit_bno08x.i2c import BNO08X_I2C
    imu = BNO08X_I2C(board.I2C())
    imu.enable_feature(BNO_REPORT_ACCELEROMETER)
    imu.enable_feature(BNO_REPORT_GYROSCOPE)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("t,gx,gy,gz,ax,ay,az\n")
        t0 = time.monotonic()
        k = 0
        while k / hz < segundos:
            while time.monotonic() - t0 < k / hz:
                time.sleep(0.001)
            gx, gy, gz = imu.gyro
            ax, ay, az = imu.acceleration
            f.write(f"{k / hz:.2f},{gx:.6f},{-gy:.6f},{-gz:.6f},"
                    f"{ax:.6f},{-ay:.6f},{-az:.6f}\n")
            k += 1


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))

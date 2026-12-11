"""Captura opcional de un barómetro real (Adafruit BMP390) para el lab. 5.

Graba t (s), presión (Pa) y temperatura (°C) a 4 Hz. Sirve para medir
la altitud de presión subiendo una escalera o en un ascensor y para
comparar el ruido con el que da el fabricante (±3 Pa relativos).
Necesita una placa con I²C y Blinka (por ejemplo, una Raspberry Pi) y
    pip install adafruit-circuitpython-bmp3xx
No forma parte del montaje del libro ni de las pruebas, y los autores
no la han ejecutado con hardware: compruébala antes de fiarte de ella.

Uso: python laboratorios/05_captura_bmp390.py salida.csv 120
"""
import sys
import time


def main(ruta, segundos, hz=4.0):
    import adafruit_bmp3xx  # noqa: PLC0415  (solo con el hardware)
    import board  # noqa: PLC0415
    bmp = adafruit_bmp3xx.BMP3XX_I2C(board.I2C())
    bmp.pressure_oversampling = 8
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("t,p,temp\n")
        t0 = time.monotonic()
        k = 0
        while k / hz < segundos:
            while time.monotonic() - t0 < k / hz:
                time.sleep(0.005)
            f.write(f"{k / hz:.2f},{bmp.pressure * 100:.2f},"
                    f"{bmp.temperature:.2f}\n")
            k += 1


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))

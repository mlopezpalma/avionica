"""Ejercicios paramétricos del capítulo 24: datos de aire del dron
(CAS, TAS y altitud de presión) y respuesta del variómetro.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap24.py --estudiante 23517
     python ejercicios/cap24.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import adc_dron as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"24|{plantilla}|{estudiante}".encode()))


def cas_qc(est):
    r = azar(est, "cas")
    qc = r.choice([60, 150, 300, 600, 1200, 2000])
    c = A.cas(qc)
    inc = math.sqrt(2 * qc / ISA.RHO0)
    enun = (f"El sensor diferencial del dron mide qc = {qc} Pa. a) ¿Qué "
            "velocidad calibrada calcula el ADC? b) ¿Qué daría la fórmula "
            "incompresible √(2qc/ρ0)? c) ¿Qué diferencia relativa hay?")
    sol = (f"a) {es(c, 2)} m/s. b) {es(inc, 2)} m/s. c) {pc(inc / c - 1, 2)}"
           ": a estas velocidades la compresibilidad apenas pesa.")
    return {"id": "24-cas", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"cas": c}}


def altitud(est):
    r = azar(est, "altitud")
    p = r.choice([99_000, 95_000, 90_000, 85_000, 80_000, 70_000])
    h = A.altitud(p)
    h1 = A.altitud(p - 100)
    enun = (f"El sensor estático mide {es(p, 0)} Pa. a) ¿Qué altitud de "
            "presión ISA calcula el ADC? b) ¿Cuánto cambia si la presión "
            "baja 1 hPa? c) ¿Es la altura sobre el terreno?")
    sol = (f"a) {es(h, 0)} m. b) {es(h1 - h, 1)} m. c) No: es la altitud "
           "ISA con esa presión; la altura real depende del QNH, de la "
           "temperatura y del terreno.")
    return {"id": "24-altitud", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"h": h}}


def tas(est):
    r = azar(est, "tas")
    qc = r.choice([200, 300, 400, 600])
    h = r.choice([500, 1000, 2000, 3000])
    dt = r.choice([-10, 0, 15, 25])
    p, t = ISA.presion(h), ISA.temperatura(h, dt)
    v = A.tas(qc, p, t)
    c = A.cas(qc)
    enun = (f"El dron vuela a {h} m de altitud de presión con ISA{dt:+d} "
            f"y mide qc = {qc} Pa. a) ¿Presión estática y temperatura? "
            "b) ¿CAS y TAS? c) ¿En qué porcentaje supera la TAS a la CAS?")
    sol = (f"a) p = {es(p, 0)} Pa, T = {es(t, 2)} K. b) CAS = {es(c, 2)} "
           f"m/s, TAS = {es(v, 2)} m/s. c) {pc(v / c - 1)}.")
    return {"id": "24-tas", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"tas": v, "cas": c}}


PLANTILLAS = [cas_qc, altitud, tas]


def generar(estudiante):
    return [f(estudiante) for f in PLANTILLAS]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--estudiante", required=True)
    ap.add_argument("--soluciones", action="store_true")
    a = ap.parse_args()
    for i, e in enumerate(generar(a.estudiante), 1):
        print(f"{i}. [{e['id']}, nivel {e['nivel']}] {e['enunciado']}")
        if a.soluciones:
            print(f"   Solución: {e['solucion']}")
        print()

"""Ejercicios paramétricos del capítulo 7: radionavegación, con datos
propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap07.py --estudiante 23517
     python ejercicios/cap07.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import radionav as R  # noqa: E402
from avionica.formato import es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"07|{plantilla}|{estudiante}".encode()))


def dme(est):
    r = azar(est, "dme")
    ft = r.choice([3000, 8000, 15000, 25000, 37000])
    h_nm = r.choice([2, 5, 12, 30, 60, 110])     # horizontal oculta
    t_us = round(R.dme_tiempo(math.hypot(h_nm * R.MILLA,
                                         ft * R.PIE)) * 1e6, 1)
    obl = R.dme_distancia(t_us * 1e-6)
    hor = R.horizontal(obl, ft * R.PIE)
    enun = (f"El interrogador DME de un avión que vuela {es(ft, 0)} ft "
            f"por encima de la estación mide {es(t_us, 1)} µs entre su "
            "interrogación y la respuesta (canal X, retardo fijo de "
            "50 µs). a) ¿Qué distancia oblicua indica, en NM? b) ¿Qué "
            "distancia horizontal hay? c) ¿Qué error relativo comete "
            "quien toma la oblicua por horizontal?")
    sol = (f"a) c·(t − 50 µs)/2 = {es(obl / R.MILLA, 2)} NM. b) "
           f"√(oblicua² − h²) = {es(hor / R.MILLA, 2)} NM. c) "
           + f"{es(100 * (obl / hor - 1), 1)} %.")
    return {"id": "07-dme", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"obl": obl, "hor": hor}}


def vor_desvio(est):
    r = azar(est, "vor_desvio")
    err = r.choice([0.5, 1.0, 1.5, 2.0, 3.0])
    dnm = r.choice([5, 15, 30, 60, 90])
    pas = r.choice([2, 4, 5, 8])
    desv = R.desvio_lateral(dnm * R.MILLA, err) / R.MILLA
    dmax = pas / math.sin(math.radians(err))
    enun = (f"Un VOR tiene un error de {es(err, 1)}° en el radial que "
            f"sigues, a {dnm} NM de la estación. a) ¿Cuánto te desvías "
            f"lateralmente? b) Si la ruta tolera {pas} NM a cada lado, "
            "¿hasta qué distancia de la estación vale ese VOR? c) ¿Por "
            "qué el error crece con la distancia y el del DME no?")
    sol = (f"a) D·sen(error) = {es(desv, 2)} NM. b) {es(dmax, 0)} NM. "
           "c) El VOR mide un ángulo, y un error angular fijo se "
           "convierte en un desvío proporcional a la distancia; el DME "
           "mide un tiempo, con un error en metros casi constante.")
    return {"id": "07-vor-desvio", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"desv": desv, "dmax": dmax}}


def alcance(est):
    r = azar(est, "alcance")
    ft = r.choice([1500, 3000, 6000, 12000, 24000, 39000])
    ant = r.choice([5, 15, 30, 100, 400])
    d = R.horizonte(ft * R.PIE, ant)
    enun = (f"Un avión vuela a {es(ft, 0)} ft y la antena de un VOR está "
            f"a {ant} m sobre el terreno, que es llano. Con un radio "
            "terrestre equivalente de 4/3 del real, a) ¿hasta qué "
            "distancia hay visión directa? b) ¿Qué parte se debe a la "
            "altura de la antena? c) ¿Por qué el VHF no llega más lejos?")
    da = R.horizonte(0, ant)
    sol = (f"a) √(2kRh₁) + √(2kRh₂) = {es(d / R.MILLA, 0)} NM. b) "
           f"{es(da / R.MILLA, 1)} NM. c) Porque en VHF y UHF la onda "
           "viaja en línea recta (con una ligera curvatura por "
           "refracción): más allá del horizonte no hay señal.")
    return {"id": "07-alcance", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"d": d}}


PLANTILLAS = [dme, vor_desvio, alcance]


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

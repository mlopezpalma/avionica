"""Ejercicios paramétricos del capítulo 10: horizonte, mensajes de
datos y retardo por satélite, con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap10.py --estudiante 23517
     python ejercicios/cap10.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import comunicaciones as K  # noqa: E402
from avionica.formato import es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"10|{plantilla}|{estudiante}".encode()))


def horizonte(est):
    r = azar(est, "horizonte")
    h = r.choice([300, 900, 1500, 3000, 6000, 9000, 12000])
    ht = r.choice([10, 15, 20, 30, 50])
    d43 = K.horizonte_km(h, ht)
    d1 = K.horizonte_km(h, ht, k=1.0)
    da = K.horizonte_km(h, 0)
    enun = (f"Un avión vuela a {es(h, 0)} m y la antena de tierra está a "
            f"{ht} m. a) ¿Hasta qué distancia hay visión directa con "
            "k = 4/3? b) ¿Y sin refracción (k = 1)? c) ¿Qué parte del "
            "alcance pone el avión?")
    sol = (f"a) {es(d43, 0)} km. b) {es(d1, 0)} km. c) {es(da, 0)} km "
           f"del avión y {es(d43 - da, 0)} km de la antena "
           "(d = √(2kRh) para cada una, R = 6371 km).")
    return {"id": "10-horizonte", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"d43": d43, "d1": d1}}


def mensaje(est):
    r = azar(est, "mensaje")
    n = r.choice([80, 120, 150, 220, 300, 500])
    ta = K.tiempo_mensaje_s(n, 2400)
    tv = K.tiempo_mensaje_s(n, 31_500)
    enun = (f"Un mensaje tiene {n} caracteres de 8 bits. a) ¿Cuánto "
            "tarda en bits por ACARS a 2400 bit/s? b) ¿Y por VDL modo 2 "
            "a 31,5 kbit/s? c) ¿Por qué el tiempo real es mayor?")
    sol = (f"a) {es(ta, 2)} s. b) {es(1000 * tv, 1)} ms. c) Cabeceras, "
           "control de errores, acceso al canal compartido y "
           "repeticiones; 31,5 kbit/s es la tasa bruta.")
    return {"id": "10-mensaje", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"ta": ta, "tv": tv}}


def satelite(est):
    r = azar(est, "satelite")
    el = r.choice([5, 10, 20, 30, 45, 60, 90])
    h_leo = r.choice([550, 780, 1200])
    dg = K.distancia_satelite_km(K.altura_geo_km(), el)
    dl = K.distancia_satelite_km(h_leo, el)
    tg, tl = 2 * K.retardo_ms(dg), 2 * K.retardo_ms(dl)
    enun = (f"Un avión ve un satélite geoestacionario con {el}° de "
            "elevación; la estación de tierra lo ve igual. a) ¿A qué "
            "distancia está y cuánto tarda la señal avión-satélite-"
            f"tierra? b) Repite con un satélite a {h_leo} km de altura "
            "con la misma elevación. c) ¿Cuánto suma, solo de "
            "propagación, una pregunta y su respuesta en cada caso?")
    sol = (f"a) {es(dg, 0)} km y {es(tg, 0)} ms (altura geoestacionaria "
           f"{es(K.altura_geo_km(), 0)} km, de la tercera ley de Kepler)."
           f" b) {es(dl, 0)} km y {es(tl, 1)} ms. c) {es(2 * tg, 0)} ms "
           f"y {es(2 * tl, 1)} ms.")
    return {"id": "10-satelite", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"tg": tg, "tl": tl}}


PLANTILLAS = [horizonte, mensaje, satelite]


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

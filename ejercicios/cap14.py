"""Ejercicios paramétricos del capítulo 14: tramas AFDX, enlaces
virtuales y cotas de latencia con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap14.py --estudiante 23517
     python ejercicios/cap14.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import afdx  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"14|{plantilla}|{estudiante}".encode()))


def trama(est):
    r = azar(est, "trama")
    util = r.choice([8, 16, 40, 100, 250, 600, 1000, 1471])
    lmax = afdx.trama(util)
    t = afdx.t_trama(lmax)
    enun = (f"Un enlace virtual AFDX lleva una carga útil de {util} bytes "
            "por trama. a) ¿Cuántos bytes tiene la trama Ethernet? b) "
            "¿Cuántos ocupa en el cable con preámbulo y hueco? c) ¿Cuánto "
            "tarda en salir a 100 Mbit/s y qué fracción son datos útiles?")
    sol = (f"a) {lmax} bytes (cabeceras MAC, IP y UDP, número de secuencia "
           "y FCS; relleno hasta 17 bytes de carga si hace falta). b) "
           f"{afdx.en_linea(lmax)} bytes. c) {es(t * 1e6, 2)} µs; datos "
           f"útiles: {pc(util / afdx.en_linea(lmax))}.")
    return {"id": "14-trama", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"lmax": lmax, "t": t}}


def ancho(est):
    r = azar(est, "ancho")
    lmax = r.choice([128, 256, 512, 1024, 1518])
    bag = r.choice(afdx.BAGS_MS)
    bw = afdx.ancho_vl(lmax, bag)
    n = math.floor(0.5 * afdx.NBW / bw)
    enun = (f"Un enlace virtual tiene Lmax = {lmax} bytes y BAG = {bag} "
            "ms. a) ¿Qué ancho de banda reserva? b) ¿Cuántos enlaces "
            "virtuales iguales caben en un enlace de 100 Mbit/s sin pasar "
            "del 50 %? c) ¿Cumple un sistema final con 4 de ellos la cota "
            "de jitter de 500 µs?")
    j = afdx.jitter_es([lmax] * 4)
    sol = (f"a) {es(bw / 1000, 1)} kbit/s ((Lmax + 20)·8/BAG). b) {n}. "
           f"c) Jitter = 40 µs + 4·(Lmax + 20)·8/100 Mbit/s = "
           f"{es(j * 1e6, 1)} µs: "
           + ("cumple." if j <= afdx.JITTER_MAX else "no cumple."))
    return {"id": "14-ancho", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"bw": bw, "n": n, "jit": j}}


def puerto(est):
    r = azar(est, "puerto")
    vls = [(r.choice([200, 500, 1000, 1518]), r.choice([2, 4, 8, 16]))
           for _ in range(r.choice([3, 4, 5]))]
    lat = r.choice([10, 16, 30, 60]) * 1e-6
    flujos = [(afdx.en_linea(lm) * 8, afdx.ancho_vl(lm, b))
              for lm, b in vls]
    d, sal = afdx.cota_puerto(flujos, lat)
    lista = "; ".join(f"Lmax {lm} bytes y BAG {b} ms" for lm, b in vls)
    enun = (f"Por un puerto de un conmutador AFDX de 100 Mbit/s con "
            f"latencia tecnológica de {es(lat * 1e6, 0)} µs salen estos "
            f"enlaces virtuales: {lista}. a) Escribe la ráfaga (en bits, "
            "con preámbulo y hueco) y la tasa de cada uno. b) ¿Cuál es la "
            "cota del retardo del puerto? c) ¿Cuánto crece la ráfaga del "
            "primero a la salida?")
    sol = ("a) " + "; ".join(f"{es(b, 0)} bits y {es(x / 1000, 0)} kbit/s"
                             for b, x in flujos)
           + f". b) T + Σb/R = {es(d * 1e6, 2)} µs. c) De "
           f"{es(flujos[0][0], 0)} a {es(sal[0], 0)} bits (b + r·D).")
    return {"id": "14-puerto", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"d": d, "flujos": flujos}}


PLANTILLAS = [trama, ancho, puerto]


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

"""Ejercicios paramétricos del capítulo 22: autenticar ADS-B, ocupación
del canal de 1090 MHz y detección de una suplantación de GNSS.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap22.py --estudiante 23517
     python ejercicios/cap22.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import ciber as C  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"22|{plantilla}|{estudiante}".encode()))


def autenticador(est):
    r = azar(est, "autenticador")
    bits = r.choice([32, 64, 128, 256, 384, 512])
    n = C.mensajes_extra(bits)
    enun = (f"Quieres añadir a ADS-B un autenticador de {bits} bits. Cada "
            "mensaje de squitter extendido dura 120 µs y lleva 56 bits "
            "de datos útiles. a) ¿Cuántos mensajes extra necesitas por "
            "autenticador? b) ¿Cuánto tiempo de canal ocupan? c) ¿Qué "
            "ganas y qué pierdes si truncas el autenticador a la mitad?")
    sol = (f"a) ⌈{bits}/56⌉ = {n}. b) {es(n * C.DURACION_US, 0)} µs. "
           "c) Ganas canal; pierdes resistencia a la falsificación: con "
           "la mitad de bits, adivinar un autenticador válido es 2 "
           "elevado a la mitad de bits veces más fácil.")
    return {"id": "22-autenticador", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"n": n}}


def ocupacion(est):
    r = azar(est, "ocupacion")
    n = r.choice([100, 200, 300, 450, 600])
    tasa = r.choice([5.0, 6.2, 8.0])
    extra = r.choice([2, 5, 10, 20])
    g0 = C.ocupacion(n, tasa)
    ok0 = C.sin_colision(n, tasa)
    ok1 = C.sin_colision(n, tasa + extra)
    enun = (f"Al alcance de un receptor hay {n} aviones, cada uno con "
            f"{es(tasa, 1)} squitters por segundo de 120 µs, emitidos sin "
            "coordinación (modelo ALOHA puro). a) ¿Qué fracción del "
            "tiempo está ocupado el canal? b) ¿Probabilidad de que un "
            "mensaje llegue sin solaparse? c) ¿Y si cada avión añade "
            f"{extra} mensajes por segundo de autenticación?")
    sol = (f"a) G = {pc(g0)}. b) e^(−2G) = {pc(ok0)}. c) {pc(ok1)}.")
    return {"id": "22-ocupacion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"g0": g0, "ok0": ok0, "ok1": ok1}}


def deteccion(est):
    r = azar(est, "deteccion")
    sb = r.choice([2.5e-4, 1e-3, 2e-3, 1e-2])
    a = r.choice([2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 0.1])
    sg = r.choice([2.0, 3.0, 5.0])
    k = r.choice([4, 5, 6])
    t = C.t_deteccion(a, sb, sg, k)
    enun = (f"Un suplantador arrastra la posición GNSS con {pot(a)} m/s². "
            f"La inercial tiene un sesgo típico de {pot(sb)} m/s², el "
            f"ruido GNSS es de {es(sg, 0)} m y el umbral es k = {k}. "
            "a) ¿Cuál es la aceleración más grande que no se detecta? "
            "b) ¿Cuándo se detecta este suplantador? c) ¿Cuánto ha "
            "desplazado la posición en ese momento?")
    if math.isinf(t):
        sol = (f"a) k·σb = {pot(k * sb)} m/s². b) Nunca, con esta "
               "prueba: el arrastre queda dentro de la deriva de la "
               "inercial. c) Crece sin límite como ½·a·t².")
    else:
        sol = (f"a) k·σb = {pot(k * sb)} m/s². b) t = (4k²σg²/(a² − "
               f"k²σb²))^(1/4) = {es(t, 0)} s. c) ½·a·t² = "
               f"{es(C.deriva(a, t), 0)} m.")
    return {"id": "22-deteccion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"t": t}}


PLANTILLAS = [autenticador, ocupacion, deteccion]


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

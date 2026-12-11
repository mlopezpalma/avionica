"""Ejercicios paramétricos del capítulo 17: legibilidad, contraste y
latencia de una pantalla, con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap17.py --estudiante 23517
     python ejercicios/cap17.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import pantallas as P  # noqa: E402
from avionica.formato import es  # noqa: E402

MIN_ARC = 16.0   # MIL-STD-1472F, § 5.2.6.7.4


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"17|{plantilla}|{estudiante}".encode()))


def legibilidad(est):
    r = azar(est, "legibilidad")
    h = r.choice([2.5, 3.0, 3.5, 4.0, 4.5])
    d = r.choice([650, 700, 750, 800, 900, 1000])
    a = P.angulo_visual(h, d)
    hmin = P.altura_minima(MIN_ARC, d)
    enun = (f"Las cifras de una cinta de altitud miden {es(h, 1)} mm y el "
            f"piloto las ve a {d} mm. a) ¿Qué ángulo visual subtienden, en "
            "minutos de arco? b) ¿Cumplen el criterio de 16 minutos de "
            "arco? c) ¿Qué altura mínima haría falta a esa distancia?")
    sol = (f"a) θ = 2·atan(h/2d) = {es(a, 1)} minutos de arco. b) "
           + ("Sí." if a >= MIN_ARC else "No.")
           + f" c) h = 2d·tan(8′) = {es(hmin, 2)} mm.")
    return {"id": "17-legibilidad", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"arcmin": a, "hmin": hmin}}


def contraste(est):
    r = azar(est, "contraste")
    lon = r.choice([300, 500, 800, 1200])
    loff = r.choice([0.5, 1.0, 2.0])
    rho = r.choice([0.005, 0.01, 0.02, 0.04])
    E = r.choice([1e3, 1e4, 5e4, 1e5])
    lr = P.luminancia_reflejada(E, rho)
    cr = P.contraste(lon, loff, E, rho)
    enun = (f"Una pantalla da {lon} cd/m² en los símbolos y {es(loff, 1)} "
            f"cd/m² en el fondo; su reflectancia difusa es del "
            f"{es(100 * rho, 1)} %. Le llegan {es(E, 0)} lux. a) ¿Qué "
            "luminancia añade el reflejo? b) ¿Qué contraste queda? "
            "c) ¿Supera un contraste de 3?")
    sol = (f"a) Lr = ρE/π = {es(lr, 1)} cd/m². b) CR = (Lon + Lr)/"
           f"(Loff + Lr) = {es(cr, 2)}. c) " + ("Sí." if cr >= 3 else
                                               "No."))
    return {"id": "17-contraste", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"lr": lr, "cr": cr}}


def latencia(est):
    r = azar(est, "latencia")
    f_s = r.choice([16, 20, 32, 50, 64])
    calc = r.choice([0.010, 0.020, 0.030, 0.040])
    f_c = r.choice([30, 50, 60])
    lcd = r.choice([0.005, 0.010, 0.020])
    q = r.choice([3, 5, 10, 15])
    lat = P.latencia([("sensor", "muestreo", 1 / f_s),
                      ("cálculo", "fijo", calc),
                      ("cuadro", "muestreo", 1 / f_c),
                      ("cristal", "fijo", lcd)])
    err = P.error_por_latencia(q, lat["peor"])
    enun = (f"Un sensor de actitud se muestrea a {f_s} Hz; el generador "
            f"gráfico tarda {es(1000 * calc, 0)} ms; la pantalla dibuja a "
            f"{f_c} Hz y el cristal responde en {es(1000 * lcd, 0)} ms. "
            "Desprecia el bus. a) Latencia media y del peor caso. b) Si "
            f"el avión alabea a {q} °/s, ¿cuánto se desplaza la actitud "
            "presentada de la real en el peor caso?")
    sol = (f"a) Media: {es(1000 * lat['media'], 1)} ms (cada etapa "
           f"muestreada aporta medio periodo); peor caso: "
           f"{es(1000 * lat['peor'], 1)} ms. b) q·τ = {es(err, 2)}°.")
    return {"id": "17-latencia", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"media": lat["media"],
                                       "peor": lat["peor"], "err": err}}


PLANTILLAS = [legibilidad, contraste, latencia]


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

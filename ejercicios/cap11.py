"""Ejercicios paramétricos del capítulo 11: distancia de un eco,
alcance de un radar y ocupación de 1090 MHz, con datos propios de
cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap11.py --estudiante 23517
     python ejercicios/cap11.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import vigilancia as V  # noqa: E402
from avionica.formato import es, pc, prob  # noqa: E402

TASA = 5.6          # mensajes/s de un avión en vuelo (ADS-B v2)
TAU = 120e-6        # s, mensaje largo con preámbulo


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"11|{plantilla}|{estudiante}".encode()))


def eco(est):
    r = azar(est, "eco")
    t = r.choice([120, 250, 400, 600, 900, 1500, 2000])
    km = V.distancia_eco_km(t)
    enun = (f"La respuesta a una interrogación llega {t} µs después. "
            "a) ¿A qué distancia está el avión, en km y en NM, si se "
            "desprecia el retardo del transpondedor? b) ¿Qué distancia "
            "recorre la onda en 1 µs de ida y vuelta? c) ¿Por qué se "
            "divide por dos?")
    sol = (f"a) {es(km, 1)} km, {es(km / 1.852, 1)} NM (R = c·t/2). "
           f"b) {es(V.distancia_eco_km(1) * 1000, 0)} m de distancia al "
           "blanco. c) Porque la onda va y vuelve.")
    return {"id": "11-eco", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"km": km}}


def alcance(est):
    r = azar(est, "alcance")
    k = r.choice([2, 3, 4, 5, 8, 10, 20])
    gp, gs = V.ganancia_alcance(k, True), V.ganancia_alcance(k, False)
    enun = (f"Un radar primario y uno secundario multiplican su potencia "
            f"por {k}. a) ¿Por cuánto se multiplica el alcance de cada "
            "uno? b) ¿Qué porcentaje gana cada uno? c) ¿Por qué son "
            "distintos?")
    sol = (f"a) Primario: {es(gp, 2)}; secundario: {es(gs, 2)}. "
           f"b) {pc(gp - 1, 0)} y {pc(gs - 1, 0)}. c) El primario "
           "depende de R⁴ (ida y vuelta pasiva) y el secundario de R² "
           "(cada camino, una vez).")
    return {"id": "11-alcance", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"gp": gp, "gs": gs}}


def ocupacion(est):
    r = azar(est, "ocupacion")
    n = r.choice([50, 100, 200, 300, 500, 800, 1200])
    p = V.p_sin_solape(n, TASA, TAU)
    enun = (f"Un receptor ve {n} aviones; cada uno emite {es(TASA, 1)} "
            "mensajes ADS-B por segundo de 120 µs, al azar. a) ¿Qué "
            "probabilidad tiene un mensaje de llegar sin solape? "
            "b) ¿Y de recibir al menos uno de dos mensajes seguidos? "
            "c) ¿Qué modelo has usado y qué supone?")
    sol = (f"a) exp(−2·(N − 1)·r·τ) = {prob(p)}. b) "
           f"{prob(1 - (1 - p) ** 2)}. c) ALOHA puro: emisiones "
           "independientes y aleatorias, y un solape destruye los dos "
           "mensajes.")
    return {"id": "11-ocupacion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p": p}}


PLANTILLAS = [eco, alcance, ocupacion]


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

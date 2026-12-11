"""Ejercicios paramétricos del capítulo 18: estabilidad relajada,
votación de sensores y límite de velocidad de los actuadores.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap18.py --estudiante 23517
     python ejercicios/cap18.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import control as C  # noqa: E402
from avionica import mandos as M  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"18|{plantilla}|{estudiante}".encode()))


def margen(est):
    r = azar(est, "margen")
    cla = r.choice([4.5, 5.0, 5.5, 6.0])
    cma = r.choice([-1.0, -0.6, -0.2, 0.1, 0.2, 0.3])
    s = r.choice([0.1, 0.2, 0.3, 0.5])
    me = M.margen_estatico(cma, cla)
    td = M.t_doble(s)
    enun = (f"Un avión tiene CLα = {es(cla, 1)} /rad y Cmα = {es(cma, 1)} "
            "/rad. a) ¿Cuál es su margen estático, en fracción de la "
            "cuerda? b) ¿Es estable sin ayuda? c) Si el modo divergente "
            f"tiene un polo real de {es(s, 1)} s⁻¹, ¿en cuánto tiempo se "
            "dobla una perturbación y cuánto crece en 3 s?")
    sol = (f"a) Margen = −Cmα/CLα = {pc(me)}. b) "
           + ("Sí: el centro de gravedad está delante del punto neutro."
              if me > 0 else "No: el centro de gravedad está detrás del "
              "punto neutro (o en él) y hace falta una ley de mando.")
           + f" c) ln 2/s = {es(td, 2)} s; en 3 s crece "
           f"e^(3s) = {es(math.exp(3 * s), 2)} veces.")
    return {"id": "18-margen", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"me": me, "td": td}}


def votacion(est):
    r = azar(est, "votacion")
    verdad = r.choice([1.5, 2.0, 2.5, 3.0, 4.0])
    ruido = [round(verdad + r.choice([-0.2, -0.1, 0.0, 0.1, 0.2]), 1)
             for _ in range(2)]
    pico = r.choice([30.0, 40.0, 50.6, 60.0])
    a, b, c = pico, ruido[0], ruido[1]
    med = C.voto_medio(a, b, c)
    avg = C.voto_promedio(a, b, c)
    enun = (f"Tres sensores de ángulo de ataque leen {es(a, 1)}°, "
            f"{es(b, 1)}° y {es(c, 1)}°. a) ¿Qué da la selección del "
            "valor medio? b) ¿Y el promedio de los tres? c) Si la "
            "protección se activa a 8°, ¿cuál de los dos la dispara?")
    sol = (f"a) {es(med, 1)}°. b) {es(avg, 1)}°. c) "
           + ("El promedio." if avg >= 8 > med else
              "Ninguno." if avg < 8 else "Los dos.")
           + " El valor medio deja fuera un canal loco; el promedio "
           "arrastra un tercio de su error.")
    return {"id": "18-votacion", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"med": med, "avg": avg}}


def limite(est):
    r = azar(est, "limite")
    R = r.choice([5, 8, 10, 15, 20, 30, 40])
    A = r.choice([2, 3, 4, 5, 8])
    wsp = r.choice([1.5, 2.0, 2.5, 3.0])
    w = M.inicio_limite(R, A)
    enun = (f"El actuador del timón de profundidad mueve como mucho "
            f"{R} °/s. a) ¿A partir de qué frecuencia satura una orden "
            f"senoidal de {A}° de amplitud? b) La ley de mando trabaja "
            f"cerca de {es(wsp, 1)} rad/s. ¿Habrá limitación a esa "
            "frecuencia con esa amplitud? c) ¿Qué le pasa a la fase del "
            "lazo cuando el actuador satura?")
    sol = (f"a) La velocidad máxima de A·sen(ωt) es A·ω, así que satura "
           f"desde ω = R/A = {es(w, 2)} rad/s. b) "
           + ("Sí: " if wsp > w else "No: ")
           + f"{es(wsp, 1)} rad/s {'>' if wsp > w else '<'} {es(w, 2)} "
           "rad/s. c) La salida pasa a ser una onda triangular más "
           "pequeña y retrasada: el lazo pierde ganancia y fase, y "
           "puede aparecer una oscilación sostenida (PIO).")
    return {"id": "18-limite", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"w": w}}


PLANTILLAS = [margen, votacion, limite]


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

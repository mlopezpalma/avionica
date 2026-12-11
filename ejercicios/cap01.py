"""Ejercicios paramétricos del capítulo 1: los mismos de siempre, con
datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap01.py --estudiante 23517
     python ejercicios/cap01.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import arquitectura as A  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import cifras, es, pc, pot, prob  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"01|{plantilla}|{estudiante}".encode()))


def carga_bus(est):
    r = azar(est, "carga_bus")
    n_r = r.choice([6, 8, 10, 12, 16])
    f_r = r.choice([25, 32, 50, 64])
    n_l = r.choice([10, 15, 20, 30])
    f_l = r.choice([2, 4, 5, 10])
    w = n_r * f_r + n_l * f_l
    cb = w / A.palabras_max(A.A429_BAJA)
    ca = w / A.palabras_max(A.A429_ALTA)
    vel = "baja" if cb <= 0.5 else "alta"
    enun = (f"Un equipo emite {n_r} parámetros a {f_r} Hz y {n_l} a "
            f"{f_l} Hz, una palabra ARINC 429 cada uno. a) ¿Cuántas "
            "palabras por segundo emite? b) ¿Qué fracción de un bus de "
            "baja velocidad y de uno de alta ocuparía? c) Con la regla "
            "de no pasar del 50 %, ¿qué velocidad eliges?")
    sol = (f"a) {es(w, 0)} palabras/s. b) Baja: {pc(cb)}; alta: "
           f"{pc(ca)} (caben {es(A.palabras_max(A.A429_BAJA), 0)} y "
           f"{es(A.palabras_max(A.A429_ALTA), 0)} palabras/s, porque "
           f"cada palabra ocupa 32 + 4 tiempos de bit). c) Velocidad "
           f"{vel}.")
    return {"id": "01-carga-bus", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"w": w, "cb": cb, "ca": ca}}


def flota(est):
    r = azar(est, "flota")
    av = r.choice([150, 300, 600, 1200, 2500])
    h = r.choice([1500, 2000, 2800, 3500])
    an = r.choice([15, 20, 25, 30])
    p = r.choice([1e-5, 1e-7, 1e-9])
    n = S.eventos_esperados(p, av, h, an)
    enun = (f"Una flota de {es(av, 0)} aviones vuela {es(h, 0)} h al año "
            f"cada uno durante {an} años. Una condición de fallo tiene "
            f"una probabilidad media de {pot(p)} por hora de vuelo. "
            "a) ¿Cuántas veces se espera en la vida de la flota? "
            "b) ¿Qué probabilidad hay de que ocurra al menos una vez? "
            "c) ¿Qué clase de condición podría ser, según AMC 25.1309?")
    clase = {1e-5: "mayor", 1e-7: "peligrosa", 1e-9: "catastrófica"}[p]
    sol = (f"a) {pot(av * h * an, 3)} h × {pot(p)} = {cifras(n)} veces. "
           f"b) 1 − e⁻ⁿ = {prob(S.al_menos_uno(n))}. c) El valor es "
           f"el límite de una condición {clase}.")
    return {"id": "01-flota", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"n": n}}


def redundancia(est):
    r = azar(est, "redundancia")
    lam = r.choice([5e-5, 1e-4, 2e-4, 5e-4])
    t = r.choice([1.0, 2.0, 4.0, 8.0])
    beta = r.choice([0.001, 0.005, 0.01, 0.02])
    p1 = S.por_hora(S.p_perdida(lam, t, 1), t)
    p2 = S.por_hora(S.p_perdida(lam, t, 2, 0.0), t)
    p2b = S.por_hora(S.p_perdida(lam, t, 2, beta), t)
    p3b = S.por_hora(S.p_perdida(lam, t, 3, beta), t)
    enun = (f"Un canal de datos de aire falla con una tasa de {pot(lam)} "
            f"por hora. Los vuelos duran {es(t, 0)} h y no se repara en "
            "vuelo. a) Probabilidad de perder la función por hora de "
            "vuelo con un canal y con dos independientes. b) Repite con "
            f"dos y con tres canales si un {pc(beta)} de la tasa es de "
            "causa común. c) ¿Alcanza alguna opción 10⁻⁹ por hora?")
    sol = (f"a) Un canal: {pot(p1)}; dos: {pot(p2)}. b) Dos: {pot(p2b)}; "
           f"tres: {pot(p3b)}: el tercer canal casi no ayuda, porque "
           f"manda la causa común, β·λ = {pot(beta * lam)}. c) "
           + ("Sí." if min(p2b, p3b) <= 1e-9 else
              "No: hace falta disimilitud que reduzca β, no más canales."))
    return {"id": "01-redundancia", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p1": p1, "p2": p2, "p2b": p2b,
                                       "p3b": p3b}}


PLANTILLAS = [carga_bus, flota, redundancia]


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

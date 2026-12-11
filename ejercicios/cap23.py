"""Ejercicios paramétricos del capítulo 23: estacionario por carga de
disco, energía de crucero, propulsión distribuida y pruebas de un
componente con aprendizaje automático.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap23.py --estudiante 23517
     python ejercicios/cap23.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import evtol as E  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"23|{plantilla}|{estudiante}".encode()))


def estacionario(est):
    r = azar(est, "estacionario")
    dl = r.choice([200, 350, 500, 800, 1200])
    h, dt = r.choice([(0, 0), (1000, 20), (2000, 15)])
    rho = ISA.densidad(h, dt)
    pt = E.potencia_por_peso_ideal(dl, rho)
    pt0 = E.potencia_por_peso_ideal(dl, ISA.RHO0)
    enun = (f"Un eVTOL tiene una carga de disco de {dl} N/m². a) ¿Potencia "
            "ideal por newton de empuje en estacionario al nivel del mar? "
            f"b) ¿Y a {h} m con ISA+{dt}? c) ¿En qué porcentaje sube?")
    sol = (f"a) √(DL/2ρ) = {es(pt0, 1)} W/N. b) ρ = {es(rho, 3)} kg/m³, "
           f"{es(pt, 1)} W/N. c) {pc(pt / pt0 - 1)}.")
    return {"id": "23-estacionario", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"pt": pt}}


def crucero(est):
    r = azar(est, "crucero")
    m = r.choice([900, 1500, 2200, 3000])
    v = r.choice([40, 50, 60, 70])
    ld = r.choice([8, 10, 12, 15])
    km = r.choice([20, 40, 60, 100])
    p = E.potencia_crucero(m, v, ld, 0.72)
    e = p * km * 1000 / v / 3.6e6
    enun = (f"Un eVTOL de {m} kg vuela en crucero a {v} m/s con L/D = {ld}"
            " y un rendimiento de 0,72 de la batería al aire. a) ¿Potencia"
            f" eléctrica? b) ¿Energía para {km} km? c) ¿Cómo cambia la "
            "energía por kilómetro si dobla la velocidad con la misma L/D?")
    sol = (f"a) W·V/(L/D·η) = {es(p / 1000, 0)} kW. b) {es(e, 1)} kWh. "
           "c) No cambia: la energía por kilómetro es W/(L/D·η); lo que "
           "cambia con la velocidad es L/D.")
    return {"id": "23-crucero", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p": p, "e": e}}


def rotores(est):
    r = azar(est, "rotores")
    n, k = r.choice([(6, 5), (8, 6), (8, 7), (12, 10)])
    lam = r.choice([5e-5, 1e-4, 2e-4])
    t = r.choice([0.25, 0.5, 1.0])
    beta = r.choice([0.005, 0.01, 0.02])
    p0 = E.perdida_k_de_n(lam, t, n, k) / t
    pb = E.perdida_k_de_n(lam, t, n, k, beta) / t
    enun = (f"Un eVTOL tiene {n} unidades de propulsión y el control "
            f"necesita {k}. Cada unidad falla con {pot(lam)} por hora y "
            f"los vuelos duran {es(t, 2)} h. a) ¿Pérdida de la propulsión"
            " por hora si los fallos son independientes? b) ¿Y con un "
            f"{pc(beta)} de causa común? c) ¿Cuál es el suelo?")
    sol = (f"a) {pot(p0)}. b) {pot(pb)}. c) β·λ = {pot(beta * lam)} por "
           "hora: más rotores no lo bajan.")
    return {"id": "23-rotores", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p0": p0, "pb": pb}}


def pruebas(est):
    r = azar(est, "pruebas")
    p0 = r.choice([1e-3, 1e-4, 1e-5, 1e-6])
    conf = r.choice([0.9, 0.95, 0.99])
    n = E.casos_sin_fallo(p0, conf)
    enun = (f"Un detector de pista basado en una red neuronal debe fallar "
            f"menos de {pot(p0)} por imagen. a) ¿Cuántas imágenes "
            f"independientes sin un fallo necesitas para afirmarlo con "
            f"una confianza del {pc(conf, 0)}? b) ¿Por qué no sirven "
            "imágenes consecutivas de un mismo vídeo?")
    sol = (f"a) n = ln(1 − C)/ln(1 − p) = {pot(n)}. b) Porque no son "
           "independientes: dos imágenes seguidas casi iguales cuentan "
           "como una sola prueba.")
    return {"id": "23-pruebas", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"n": n}}


PLANTILLAS = [estacionario, crucero, rotores, pruebas]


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

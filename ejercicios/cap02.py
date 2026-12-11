"""Ejercicios paramétricos del capítulo 2, con datos propios de cada
estudiante. El enunciado y la solución salen de este script con la
biblioteca del libro; la IA no inventa cifras. Mismo identificador ->
mismos datos.

Uso: python ejercicios/cap02.py --estudiante 23517
     python ejercicios/cap02.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import vuelo as V  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"02|{plantilla}|{estudiante}".encode()))


def isa(est):
    r = azar(est, "isa")
    h1 = r.choice([1500, 3000, 4500, 6000, 8000, 9500])
    h2 = r.choice([12000, 13500, 16000, 18000])
    enun = (f"Con la atmósfera estándar, calcula a) la temperatura, la "
            f"presión y la densidad a {es(h1, 0)} m, y b) las mismas "
            f"magnitudes a {es(h2, 0)} m. c) ¿Qué fórmula de la presión "
            "usas en cada caso y por qué?")
    sol = (f"a) {es(ISA.temperatura(h1), 2)} K, "
           f"{es(ISA.presion(h1) / 1000, 2)} kPa, "
           f"{es(ISA.densidad(h1), 4)} kg/m³. b) "
           f"{es(ISA.temperatura(h2), 2)} K, "
           f"{es(ISA.presion(h2) / 1000, 2)} kPa, "
           f"{es(ISA.densidad(h2), 4)} kg/m³. c) Por debajo de 11 km, "
           "la potencial p = p₀·(T/T₀) elevado a −g/(aR) = "
           f"{es(ISA.G0 / (0.0065 * ISA.R), 3)}, "
           "porque T baja "
           "linealmente; entre 11 y 20 km, la exponencial "
           "p = p₁₁·exp(−g(h − 11 000)/(R·T₁₁)), porque T es constante.")
    return {"id": "02-isa", "nivel": 1, "enunciado": enun,
            "solucion": sol,
            "datos": {"h1": h1, "h2": h2, "p1": ISA.presion(h1),
                      "p2": ISA.presion(h2)}}


def sustentacion(est):
    r = azar(est, "sustentacion")
    m = r.choice([700, 900, 1100, 1300, 1600])
    s = r.choice([11.0, 13.5, 16.2, 18.0])
    clmax = r.choice([1.3, 1.5, 1.7, 2.0])
    h = r.choice([0, 1000, 2000, 3000])
    rho = ISA.densidad(h)
    vs = V.v_perdida(m, rho, s, clmax)
    cl = V.cl_necesario(m, rho, 1.5 * vs, s)
    enun = (f"Una avioneta de {es(m, 0)} kg y {es(s, 1)} m² de ala tiene "
            f"CLmax = {es(clmax, 1)}. Vuela a {es(h, 0)} m ISA. a) ¿Cuál "
            "es su velocidad de pérdida en vuelo nivelado? b) ¿Qué CL "
            "necesita a 1,5 veces esa velocidad? c) ¿Cuánto vale la "
            "velocidad de pérdida en un viraje de 45° nivelado?")
    vs45 = V.v_perdida(m, rho, s, clmax, V.factor_carga(math.radians(45)))
    sol = (f"a) ρ = {es(rho, 3)} kg/m³; Vs = √(2mg/(ρ·S·CLmax)) = "
           f"{es(vs, 1)} m/s. b) CL = CLmax/1,5² = {es(cl, 2)}. c) "
           f"n = 1/cos 45° = {es(V.factor_carga(math.radians(45)), 2)}, "
           f"Vs·√n = {es(vs45, 1)} m/s.")
    return {"id": "02-sustentacion", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"vs": vs, "cl": cl, "vs45": vs45}}


def fugoide(est):
    r = azar(est, "fugoide")
    v = r.choice([40, 55, 70, 120, 180, 230])
    ld = r.choice([8, 10, 12, 15, 18])
    t, z = V.fugoide_lanchester(v, ld)
    enun = (f"Un avión vuela a {es(v, 0)} m/s con una finesa L/D = {ld}. "
            "Con la aproximación de Lanchester: a) ¿cuál es el periodo "
            "de la fugoide?, b) ¿cuánto vale su amortiguamiento?, c) "
            "¿cuántos ciclos tarda la amplitud en bajar a la mitad?")
    delta = 2 * math.pi * z / math.sqrt(1 - z * z)
    ciclos = math.log(2) / delta
    sol = (f"a) T = π√2·V/g = {es(t, 1)} s. b) ζ ≈ 1/(√2·L/D) = "
           f"{es(z, 3)}. c) El decremento por ciclo es δ = 2πζ/√(1 − ζ²) "
           f"= {es(delta, 3)}; la mitad se alcanza en ln 2/δ = "
           f"{es(ciclos, 1)} ciclos, unos {es(ciclos * t, 0)} s.")
    return {"id": "02-fugoide", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"t": t, "z": z, "ciclos": ciclos}}


def altitud_densidad(est):
    r = azar(est, "altitud_densidad")
    h = r.choice([0, 500, 1200, 1800, 2500])
    dT = r.choice([10, 15, 20, 25, 30])
    rho = ISA.densidad(h, dT)
    hd = ISA.altitud_densidad(rho)
    enun = (f"Un aeródromo está a {es(h, 0)} m y el día es ISA+{dT} "
            "(presión estándar, temperatura más alta). a) ¿Qué densidad "
            "hay? b) ¿Cuál es la altitud de densidad? c) ¿En qué "
            "porcentaje cae la sustentación a la misma velocidad "
            "verdadera respecto a un día ISA?")
    sol = (f"a) T = {es(ISA.temperatura(h, dT), 2)} K; ρ = p/(RT) = "
           f"{es(rho, 4)} kg/m³. b) {es(hd, 0)} m. c) Un "
           f"{pc(1 - rho / ISA.densidad(h), 1)}: L es proporcional a ρ.")
    return {"id": "02-altitud-densidad", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"rho": rho, "hd": hd}}


PLANTILLAS = [isa, sustentacion, fugoide, altitud_densidad]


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

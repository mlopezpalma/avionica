"""Ejercicios paramétricos del capítulo 5: datos de aire, con datos
propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap05.py --estudiante 23517
     python ejercicios/cap05.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as A  # noqa: E402
from avionica import datos_aire as D  # noqa: E402
from avionica.formato import es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"05|{plantilla}|{estudiante}".encode()))


def isa(est):
    r = azar(est, "isa")
    fl = r.choice([50, 120, 180, 250, 330, 370, 410])
    h = fl * 100 * D.FT
    enun = (f"Calcula la atmósfera estándar en el nivel de vuelo {fl} "
            "(altitud de presión). a) Temperatura y presión. b) Densidad "
            "y su cociente con la del nivel del mar. c) Velocidad del "
            "sonido, en nudos.")
    sol = (f"a) T = {es(A.temperatura(h) - 273.15, 1)} °C; p = "
           f"{es(A.presion(h) / 100, 1)} hPa. b) ρ = "
           f"{es(A.densidad(h), 3)} kg/m³, σ = "
           f"{es(A.densidad(h) / A.RHO0, 3)}. c) a = "
           f"{es(A.sonido(h) / D.KT, 0)} kt.")
    return {"id": "05-isa", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"h": h}}


def velocidades(est):
    r = azar(est, "velocidades")
    fl = r.choice([100, 180, 240, 300, 350, 390])
    cas = r.choice([220, 250, 270, 290, 310])
    dt = r.choice([-15, -5, 0, 10, 20])
    h = fl * 100 * D.FT
    ps = A.presion(h)
    qc = D.qc_desde_cas(cas * D.KT)
    m = D.mach_desde_presiones(qc, ps)
    t = A.temperatura(h, dt)
    v = D.tas(m, t)
    enun = (f"Un avión vuela en el nivel {fl} con {cas} kt de CAS en un "
            f"día ISA{dt:+d}. a) ¿Qué presión de impacto qc mide? "
            "b) ¿Qué Mach y qué TAS lleva? c) ¿Qué temperatura total "
            "marca una sonda con factor de recuperación 1?")
    sol = (f"a) qc = {es(qc / 100, 1)} hPa. b) M = {es(m, 3)}; TAS = "
           f"{es(v / D.KT, 0)} kt. c) TAT = "
           f"{es(t * (1 + D.K * m ** 2) - 273.15, 1)} °C (SAT "
           f"{es(t - 273.15, 1)} °C).")
    return {"id": "05-velocidades", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"mach": m, "tas": v}}


def altimetro(est):
    r = azar(est, "altimetro")
    qnh = r.choice([978, 989, 996, 1003, 1021, 1032, 1040])
    enun = (f"El QNH es de {qnh} hPa, pero el piloto deja el altímetro "
            "en 1013,25 hPa. a) ¿Marca más o menos altitud que la real? "
            "b) ¿Cuánto, en pies, cerca del suelo? c) ¿Qué peligro "
            "tiene el caso en que marca de más?")
    err = D.altitud_indicada(qnh * 100, 101325.0)
    sol = (f"a) {'Más' if err > 0 else 'Menos'}: con la presión real "
           f"{'más baja' if err > 0 else 'más alta'} que la estándar, el "
           f"altímetro cree estar más {'alto' if err > 0 else 'bajo'}. "
           f"b) {es(abs(err) / D.FT, 0)} ft. c) El avión vuela más bajo "
           "de lo que cree: menos margen sobre el terreno («de alta a "
           "baja, ojo abajo»).")
    return {"id": "05-altimetro", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"err": err}}


PLANTILLAS = [isa, altimetro, velocidades]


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

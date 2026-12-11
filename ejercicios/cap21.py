"""Ejercicios paramétricos del capítulo 21: potencia de un multirrotor,
máximo acercamiento de un intruso y carga de un enlace MAVLink.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap21.py --estudiante 23517
     python ejercicios/cap21.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import dron as D  # noqa: E402
from avionica import mavlink as M  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"21|{plantilla}|{estudiante}".encode()))


def potencia(est):
    r = azar(est, "potencia")
    masa, dia, wh = r.choice([(1.2, 0.20, 60), (2.0, 0.25, 100),
                              (3.5, 0.30, 150), (6.0, 0.38, 220)])
    n = r.choice([4, 6, 8])
    area = D.area_rotores(n, dia)
    p = D.potencia_estacionario(masa, area, ISA.RHO0, 0.6, 0.85)
    aut = D.autonomia_min(wh, 0.8, p)
    enun = (f"Un multirrotor de {es(masa, 1)} kg tiene {n} rotores de "
            f"{es(dia, 2)} m de diámetro, una figura de mérito de 0,6 "
            "y un rendimiento eléctrico de 0,85. Vuela al nivel del mar "
            f"(ISA). Su batería es de {wh} Wh, de la que usa el 80 %. "
            "a) ¿Área de disco total? b) ¿Potencia eléctrica en vuelo "
            "estacionario? c) ¿Autonomía en minutos?")
    sol = (f"a) {es(area, 4)} m². b) P = (mg)^(3/2)/√(2ρA)/(FM·η) = "
           f"{es(p, 0)} W. c) {es(aut, 1)} min.")
    return {"id": "21-potencia", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"p": p, "aut": aut}}


def aproximacion(est):
    r = azar(est, "aproximacion")
    n0 = r.choice([1200, 1500, 2000, 2500])
    e0 = r.choice([-300, -120, 100, 250])
    vn = r.choice([-40, -55, -70])
    ve = r.choice([-5, 0, 3, 8])
    t, d = D.cpa([n0, e0, 0], [vn, ve, 0])
    alerta = d < 150 and t < 30
    enun = (f"Un intruso está a {n0} m al norte y {es(e0, 0)} m al este "
            "del dron, a la misma altura, con velocidad relativa "
            f"({es(vn, 0)}; {es(ve, 0)}) m/s "
            "(norte, este). a) ¿Cuándo es el máximo acercamiento? "
            "b) ¿A qué distancia? c) Si el criterio de alerta es menos "
            "de 150 m antes de 30 s, ¿salta la alerta?")
    sol = (f"a) t = −(r·v)/|v|² = {es(t, 1)} s. b) {es(d, 0)} m. "
           f"c) {'Sí' if alerta else 'No'}.")
    return {"id": "21-aproximacion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"t": t, "d": d}}


def enlace(est):
    r = azar(est, "enlace")
    att = r.choice([4, 10, 20, 50])
    gpi = r.choice([2, 5, 10])
    baud = r.choice([19_200, 57_600, 115_200])
    flujo = {"HEARTBEAT": 1, "ATTITUDE": att, "GLOBAL_POSITION_INT": gpi}
    c = M.carga_enlace(flujo, baud)
    cf = M.carga_enlace(flujo, baud, firmada=True)
    enun = (f"Un autopiloto envía HEARTBEAT a 1 Hz (carga de 9 bytes), "
            f"ATTITUDE a {att} Hz y GLOBAL_POSITION_INT a {gpi} Hz "
            "(28 bytes cada uno) por un puerto serie 8N1 de "
            f"{es(baud, 0)} baudios, con MAVLink 2. a) ¿Bytes por trama "
            "de cada mensaje? b) ¿Qué fracción del enlace ocupa? c) ¿Y "
            "si se firman las tramas?")
    sol = (f"a) 21, 40 y 40 bytes (10 de cabecera y 2 de suma). "
           f"b) {pc(c)}. c) {pc(cf)}: la firma añade 13 bytes por "
           "trama.")
    return {"id": "21-enlace", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"c": c, "cf": cf}}


PLANTILLAS = [potencia, aproximacion, enlace]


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

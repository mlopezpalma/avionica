"""Ejercicios paramétricos del capítulo 20: los del texto, con datos
propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap20.py --estudiante 23517
     python ejercicios/cap20.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import datos_vuelo as F  # noqa: E402
from avionica.formato import cifras, es, pc, pot  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"20|{plantilla}|{estudiante}".encode()))


def num(x):
    return cifras(x) if 0.01 <= abs(x) < 1000 else pot(x)


def fiabilidad(est):
    r = azar(est, "fiabilidad")
    av = r.choice([20, 30, 40, 60])
    lru = r.choice([1, 2, 3])
    h = r.choice([2500, 3000, 3500])
    an = r.choice([2, 3, 4])
    ret = r.choice([60, 90, 120, 150])
    conf = int(ret * r.choice([0.3, 0.4, 0.5, 0.6]))
    horas = av * lru * h * an
    f = F.fiabilidad(horas, ret, conf)
    enun = (f"Una flota de {av} aviones lleva {lru} unidades iguales de "
            f"un equipo cada uno y vuela {es(h, 0)} h al año por avión. "
            f"En {an} años se retiran {ret} unidades y el taller "
            f"confirma el fallo en {conf}. a) ¿Cuántas horas de equipo "
            "suma la flota? b) Calcula el MTBUR y el MTBF. c) ¿Qué "
            "fracción de las retiradas es «no fault found»?")
    sol = (f"a) {av} · {lru} · {es(h, 0)} · {an} = {es(horas, 0)} h. "
           f"b) MTBUR = {es(f['mtbur'], 0)} h; MTBF = "
           f"{es(f['mtbf'], 0)} h. c) {pc(f['nff'], 1)}.")
    return {"id": "20-fiabilidad", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": f}


def capacidad(est):
    r = azar(est, "capacidad")
    w = r.choice([64, 128, 256, 512, 1024])
    h = r.choice([25, 50])
    b = F.capacidad_registro(w, 12, h)
    enun = (f"Un registrador de datos de vuelo recibe {w} palabras de "
            f"12 bits por segundo y debe guardar las últimas {h} h. "
            "a) ¿Cuántos bits por segundo recibe? b) ¿Cuántos bits y "
            "cuántos megabytes debe guardar como mínimo, sin cabeceras "
            "ni compresión?")
    sol = (f"a) {es(w * 12, 0)} bit/s. b) {pot(b, 3)} bit = "
           f"{es(b / 8e6, 1)} MB.")
    return {"id": "20-capacidad", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"bits": b}}


def suceso_corto(est):
    r = azar(est, "suceso_corto")
    d = r.choice([0.3, 0.5, 0.6, 0.9, 1.2])
    fs = r.choice([2, 4, 8])
    k = r.choice([2, 3, 4])
    p = F.p_detectar(d, fs, k)
    enun = (f"Un suceso dura {es(d, 1)} s y el parámetro se muestrea a "
            f"{fs} Hz con fase al azar. La regla exige {k} muestras "
            "seguidas fuera de umbral. a) ¿Cuántas muestras caen, como "
            "mínimo y como máximo, dentro del suceso? b) ¿Qué "
            "probabilidad hay de detectarlo?")
    n = d * fs
    sol = (f"a) d·fs = {es(n, 1)}: caen {int(n + 1e-12)} o "
           f"{int(n + 1e-12) + 1} muestras. b) {pc(p, 0)}.")
    return {"id": "20-suceso-corto", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p": p}}


def falsas_alarmas(est):
    r = azar(est, "falsas_alarmas")
    sigma = r.choice([50, 60, 80, 100])
    margen = r.choice([150, 200, 250])
    fs = r.choice([4, 8, 16])
    q = F.q_gauss(margen, sigma)
    v = {k: F.falsas_alarmas_hora(margen, sigma, fs, k) for k in (1, 2, 4)}
    enun = (f"La velocidad vertical en una aproximación estable va "
            f"{margen} ft/min por debajo del umbral de alarma y lleva un "
            f"ruido gaussiano independiente de σ = {sigma} ft/min, "
            f"muestreado a {fs} Hz. a) ¿Qué probabilidad tiene una "
            "muestra de cruzar el umbral? b) ¿Cuántas falsas alarmas "
            "por hora da la regla sin persistencia, con 2 muestras y "
            "con 4?")
    sol = (f"a) q = {pot(q)}. b) Con 1 muestra: {num(v[1])} por hora; "
           f"con 2: {num(v[2])}; con 4: {num(v[4])} "
           "(tasa ≈ fs·3600·(1 − q)·qᵏ).")
    return {"id": "20-falsas-alarmas", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"q": q, **{f"k{k}": x
                                                  for k, x in v.items()}}}


PLANTILLAS = [fiabilidad, capacidad, suceso_corto, falsas_alarmas]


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

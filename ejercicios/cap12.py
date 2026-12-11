"""Ejercicios paramétricos del capítulo 12: tau de un encuentro,
reflectividad y lluvia, y factor F de una cizalladura, con datos
propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap12.py --estudiante 23517
     python ejercicios/cap12.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import anticolision as K  # noqa: E402
from avionica.formato import es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"12|{plantilla}|{estudiante}".encode()))


def tau(est):
    r = azar(est, "tau")
    d = r.choice([3, 4, 5, 6, 8, 10])
    v = r.choice([300, 420, 480, 600, 750, 900])
    alt = r.choice([4000, 8000, 15000, 25000, 35000])
    sl = K.nivel_sensibilidad(alt)
    u = K.UMBRALES[sl]
    t = K.tau_s(d, -v / 3600)
    tm = K.tau_modificada_s(d, -v / 3600, u[3])
    enun = (f"Vuelas a {es(alt, 0)} ft. Un intruso al mismo nivel está a "
            f"{d} NM y se acerca a {v} kt. a) ¿Cuánto vale la tau? "
            "b) ¿Y la tau modificada con el DMOD de RA de tu nivel? "
            "c) ¿Hay ya RA?")
    sol = (f"a) τ = 3600·r/v = {es(t, 1)} s. b) Nivel {sl}, DMOD "
           f"{es(u[3], 2)} NM: {es(tm, 1)} s. c) "
           + ("Sí" if tm < u[1] else "No") + f": el umbral de RA es "
           f"{u[1]} s (y la prueba vertical se cumple al mismo nivel).")
    return {"id": "12-tau", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"t": t, "tm": tm, "sl": sl}}


def reflectividad(est):
    r = azar(est, "reflectividad")
    dbz = r.choice([20, 25, 30, 35, 40, 45, 50, 55])
    rr = r.choice([2, 5, 10, 20, 40, 80])
    enun = (f"a) ¿Qué lluvia corresponde a {dbz} dBZ con Marshall y "
            f"Palmer (Z = 200·R¹·⁶)? b) ¿Cuántos dBZ da una lluvia de "
            f"{rr} mm/h? c) ¿Por qué es una relación empírica?")
    sol = (f"a) {es(K.lluvia_mm_h(dbz), 1)} mm/h. b) "
           f"{es(K.reflectividad_dbz(rr), 1)} dBZ. c) Supone una "
           "distribución de tamaños de gota (exponencial) que cambia "
           "de una lluvia a otra.")
    return {"id": "12-reflectividad", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"r": K.lluvia_mm_h(dbz)}}


def factor(est):
    r = azar(est, "factor")
    v_kt = r.choice([130, 140, 150, 160])
    dw = r.choice([15, 20, 25, 30, 40])
    dt = r.choice([5, 8, 10, 15])
    w = r.choice([0, 300, 500, 800, 1200])
    v = v_kt * K.KT
    f = K.factor_f(dw * K.KT / dt, -w * K.FPM, v)
    enun = (f"En la aproximación a {v_kt} kt, el viento de cola aumenta "
            f"{dw} kt en {dt} s y hay una corriente descendente de "
            f"{w} ft/min. a) Calcula el factor F. b) ¿Qué capacidad de "
            "ascenso pierde el avión? c) ¿Supera el umbral de 0,1?")
    sol = (f"a) F = (dWx/dt)/g − w/V = {es(f, 3)}. b) F·V = "
           f"{es(K.perdida_ascenso_fpm(f, v), 0)} ft/min. c) "
           + ("Sí." if f > 0.1 else "No."))
    return {"id": "12-factor-f", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"f": f}}


PLANTILLAS = [tau, reflectividad, factor]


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

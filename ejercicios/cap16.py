"""Ejercicios paramétricos del capítulo 16: refrigeración, Arrhenius y
condensador de mantenimiento con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap16.py --estudiante 23517
     python ejercicios/cap16.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import hardware as H  # noqa: E402
from avionica.formato import es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"16|{plantilla}|{estudiante}".encode()))


def aire(est):
    r = azar(est, "aire")
    p = r.choice([20, 35, 50, 80, 120, 200])
    dt = r.choice([5, 8, 10, 15])
    q = H.caudal_para(p, dt)
    enun = (f"Una LRU disipa {p} W y el aire de refrigeración no debe "
            f"calentarse más de {dt} K. Usa cp = 1005 J/(kg·K). a) ¿Qué "
            "caudal másico hace falta? b) ¿Qué caudal volumétrico a nivel "
            "del mar (1,225 kg/m³)? c) ¿Por qué no basta el mismo "
            "ventilador en un compartimento sin presurizar?")
    sol = (f"a) {es(q, 1)} kg/h. b) {es(q / 1.225, 1)} m³/h. c) El "
           "ventilador mueve volumen; con menos densidad mueve menos masa "
           "y el aire se calienta más.")
    return {"id": "16-aire", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"q": q}}


def arrhenius(est):
    r = azar(est, "arrhenius")
    ea = r.choice([0.3, 0.5, 0.7, 0.9])
    t0 = r.choice([25, 40, 55])
    t1 = t0 + r.choice([10, 20, 30, 40])
    lam = r.choice([0.5, 1.0, 2.0, 5.0])
    f = H.factor_arrhenius(t1, t0, ea)
    enun = (f"Un componente tiene {es(lam, 1)} fallos por 10⁶ h a {t0} °C "
            f"y una energía de activación supuesta de {es(ea, 1)} eV. "
            f"a) ¿Por cuánto se multiplica su tasa a {t1} °C? b) ¿Qué "
            "tasa y qué MTBF tiene entonces? c) ¿Es fiable la regla de "
            "«cada 10 °C se duplica»?")
    sol = (f"a) {es(f, 2)}. b) {es(lam * f, 2)} fallos por 10⁶ h; MTBF "
           f"{es(1e6 / (lam * f), 0)} h. c) Solo para energías de "
           "activación de unos 0,7 eV cerca de la temperatura ambiente; "
           "depende del mecanismo de fallo.")
    return {"id": "16-arrhenius", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"f": f}}


def corte(est):
    r = azar(est, "corte")
    p = r.choice([15, 25, 40, 60, 100])
    t = r.choice([0.01, 0.025, 0.05, 0.2])
    v2 = r.choice([12.0, 16.0, 18.0])
    c22 = H.condensador(p, t, 22.0, v2)
    c28 = H.condensador(p, t, 28.0, v2)
    enun = (f"Una LRU consume {p} W a la entrada de su convertidor "
            "(rendimiento 0,85) y debe seguir funcionando durante un corte "
            f"de {es(t * 1000, 0)} ms. El convertidor funciona hasta "
            f"{es(v2, 0)} V. a) ¿Qué condensador hace falta si el corte "
            "empieza con 22 V, el mínimo normal de MIL-STD-704F? b) ¿Y si "
            "empieza con 28 V? c) ¿Con cuál diseñas y por qué?")
    sol = (f"a) {es(c22 * 1e3, 2)} mF. b) {es(c28 * 1e3, 2)} mF. c) Con "
           "22 V: el corte puede llegar cuando la barra está en su mínimo "
           "normal.")
    return {"id": "16-corte", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"c22": c22, "c28": c28}}


PLANTILLAS = [aire, arrhenius, corte]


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

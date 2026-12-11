"""Ejercicios paramétricos del capítulo 15: MC/DC, planes de
particiones y contadores que desbordan, con datos propios de cada
estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap15.py --estudiante 23517
     python ejercicios/cap15.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import mcdc  # noqa: E402
from avionica import particiones as P  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

DECISIONES = {
    "A and (B or C)": (3, lambda a, b, c: a and (b or c)),
    "(A or B) and C": (3, lambda a, b, c: (a or b) and c),
    "A and B and C": (3, lambda a, b, c: a and b and c),
    "(A and B) or C": (3, lambda a, b, c: (a and b) or c),
    "(A and B) or (C and D)": (4, lambda a, b, c, d: (a and b) or
                               (c and d)),
    "A and (B or C or D)": (4, lambda a, b, c, d: a and (b or c or d)),
}


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"15|{plantilla}|{estudiante}".encode()))


def mcdc_min(est):
    r = azar(est, "mcdc")
    texto = r.choice(sorted(DECISIONES))
    n, f = DECISIONES[texto]
    m = mcdc.minimo_mcdc(f, n)
    enun = (f"Una decisión de una función de vuelo es «{texto}». a) "
            "¿Cuántos casos tiene la prueba exhaustiva? b) ¿Cuántos hacen "
            "falta como mínimo para MC/DC de causa única? c) Da un "
            "conjunto mínimo y, para cada condición, la pareja que "
            "muestra su efecto.")
    pares = mcdc.pares_mcdc(f, m, n)
    sol = (f"a) {2 ** n}. b) {len(m)}. c) Casos: "
           + ", ".join(f"{c} → {'V' if f(*c) else 'F'}" for c in m)
           + ". Parejas: " + "; ".join(
               f"{'ABCD'[i]}: {p[0][0]} y {p[0][1]}"
               for i, p in pares.items()) + ".")
    return {"id": "15-mcdc", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"n": n, "minimo": len(m)}}


def plan(est):
    r = azar(est, "plan")
    per = sorted(r.sample([100, 200, 250, 500, 1000], 3))
    part = [{"nombre": "ABC"[k], "periodo": p,
             "presupuesto": r.choice([10, 20, 30]) * p // 100}
            for k, p in enumerate(per)]
    ven, mm = P.plan(part)
    enun = ("Tres particiones tienen periodo y presupuesto (en décimas de "
            "ms): " + "; ".join(f"{p['nombre']}: {p['periodo']} y "
                                f"{p['presupuesto']}" for p in part)
            + ". a) ¿Cuánto dura el marco mayor? b) ¿Qué fracción del "
            "procesador usan? c) Con un plan de ventanas lo antes posible "
            "por orden de periodo, ¿cuál es el mayor hueco de la C?")
    sol = (f"a) {es(mm / 10, 1)} ms (mínimo común múltiplo). b) "
           f"{pc(P.uso(part), 1)}. c) "
           f"{es(P.hueco_max(ven, mm, 'C') / 10, 1)} ms.")
    return {"id": "15-plan", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"mm": mm, "uso": P.uso(part)}}


def contador(est):
    r = azar(est, "contador")
    bits = r.choice([16, 24, 32])
    signo = r.choice([True, False])
    paso = r.choice([("1 ms", 1e-3), ("10 ms", 1e-2), ("1 µs", 1e-6),
                     ("1/100 s", 1e-2), ("1 s", 1.0)])
    maximo = 2 ** (bits - 1) if signo else 2 ** bits
    t = maximo * paso[1]
    enun = (f"Un programa cuenta el tiempo encendido en un entero "
            f"{'con' if signo else 'sin'} signo de {bits} bits que suma 1 "
            f"cada {paso[0]}. a) ¿Cuál es el mayor valor que cabe? b) "
            "¿Cuánto tarda en desbordar? c) ¿Bastaría con apagar el equipo "
            "cada día, como en el 787?")
    sol = (f"a) {es(maximo - 1, 0)}. b) {es(t, 1)} s = "
           f"{es(t / 3600, 2)} h = {es(t / 86400, 2)} días. c) "
           + ("Sí, con margen, si el apagado está garantizado; pero la "
              "solución es corregir el software." if t > 2 * 86400 else
              "No: desborda en menos de dos días; hay que cambiar el "
              "tipo o la lógica."))
    return {"id": "15-contador", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"t": t}}


PLANTILLAS = [mcdc_min, plan, contador]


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

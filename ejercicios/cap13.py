"""Ejercicios paramétricos del capítulo 13: ARINC 429, MIL-STD-1553 y
CAN con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap13.py --estudiante 23517
     python ejercicios/cap13.py --estudiante 23517 --soluciones
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import a429  # noqa: E402
from avionica import can  # noqa: E402
from avionica import m1553 as M  # noqa: E402
from avionica.formato import es, pc  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"13|{plantilla}|{estudiante}".encode()))


def bnr(est):
    r = azar(est, "bnr")
    rango, bits = r.choice([(180, 12), (1024, 14), (131072, 17),
                            (32768, 11)])
    lsb = a429.resolucion(rango, bits)
    valor = round(r.uniform(-0.6, 0.6) * rango / lsb) * lsb
    etq = r.choice(["221", "206", "203", "212", "324"])
    w = a429.codificar_bnr(valor, etq, rango, bits)
    c = a429.campos(w)
    enun = (f"Recibes la palabra ARINC 429 {w:08X} (hexadecimal). Su "
            f"etiqueta tiene un dato BNR con rango {es(rango, 0)} y "
            f"{bits} bits significativos. a) ¿Qué etiqueta octal lleva? "
            "b) ¿Cuánto valen el SSM y la paridad, y es correcta? "
            "c) ¿Qué valor transporta y con qué resolución?")
    sol = (f"a) Bits 1-8 invertidos: etiqueta {c['etiqueta']}. b) SSM = "
           f"{c['ssm']:02b} ({a429.SSM_BNR[c['ssm']]}); la paridad es "
           f"{'correcta' if c['paridad_ok'] else 'incorrecta'} (número "
           "impar de unos). c) Valor "
           f"{es(a429.decodificar_bnr(w, rango, bits), 4)}, con "
           f"resolución {es(lsb, 4)}.")
    return {"id": "13-bnr", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"w": w, "valor": valor,
                                       "rango": rango, "bits": bits}}


def m1553(est):
    r = azar(est, "m1553")
    n = r.choice([2, 4, 6, 8, 12, 16, 24, 32])
    tipo = r.choice(["BC-RT", "RT-BC", "RT-RT"])
    hz = r.choice([25, 50, 80, 100])
    k = r.choice([4, 6, 8, 10])
    t = M.mensaje(n, tipo)
    u = M.carga([(n, tipo, k * hz)], 1)
    enun = (f"Un bus MIL-STD-1553 lleva {k} mensajes {tipo} de {n} "
            f"palabras de datos, cada uno a {hz} Hz. Supón la respuesta "
            "más lenta permitida (12 µs) y el hueco mínimo (4 µs). "
            "a) ¿Cuánto dura un mensaje? b) ¿Qué eficiencia tiene? "
            "c) ¿Qué fracción del bus ocupan todos?")
    sol = (f"a) {es(t * 1e6, 0)} µs. b) {pc(M.eficiencia(n, tipo), 0)} "
           f"del tiempo son datos. c) {pc(u, 1)} del bus.")
    return {"id": "13-1553", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"t": t, "n": n, "tipo": tipo}}


def can_bus(est):
    r = azar(est, "can")
    vel = r.choice([125e3, 250e3, 500e3, 1e6])
    s = r.choice([2, 4, 6, 8])
    per = r.choice([0.005, 0.010, 0.020, 0.050])
    n = r.choice([5, 10, 20, 40])
    b = can.bits_trama(s, 29)
    u = can.carga([(s, per)] * n, vel)
    enun = (f"Un bus CAN a {es(vel / 1000, 0)} kbit/s con identificadores "
            f"de 29 bits (como en ARINC 825) lleva {n} mensajes de {s} "
            f"bytes, cada uno cada {es(per * 1000, 0)} ms. a) ¿Cuántos "
            "bits ocupa una trama en el peor caso de relleno? b) ¿Cuánto "
            "tarda? c) ¿Qué carga tiene el bus? ¿Lo aceptarías?")
    sol = (f"a) {b} bits (54 + 8·{s} + 13 + ⌊(54 + 8·{s} − 1)/4⌋). "
           f"b) {es(b / vel * 1e6, 0)} µs. c) {pc(u, 1)}. "
           + ("Cabe con margen." if u < 0.5 else
              "Demasiado: pasa del 50 % y los menos prioritarios sufrirán."
              if u < 1 else "No cabe: más del 100 %."))
    return {"id": "13-can", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"bits": b, "carga": u}}


PLANTILLAS = [bnr, m1553, can_bus]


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

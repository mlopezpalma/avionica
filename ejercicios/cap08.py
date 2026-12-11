"""Ejercicios paramétricos del capítulo 8: GNSS con datos propios.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap08.py --estudiante 23517
     python ejercicios/cap08.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import gnss as G  # noqa: E402
from avionica.formato import cifras, es  # noqa: E402

K95_H = math.sqrt(-2 * math.log(0.05)) / math.sqrt(2)


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"08|{plantilla}|{estudiante}".encode()))


def reloj(est):
    r = azar(est, "reloj")
    d = r.choice([19_500, 20_200, 22_000, 24_000, 25_500])
    dt = r.choice([10, 50, 100, 500, 1000])
    t = d * 1e3 / G.C
    enun = (f"Un satélite está a {es(d, 0)} km del receptor. a) ¿Cuánto "
            "tarda la señal en llegar? b) Si el reloj del receptor va "
            f"adelantado {dt} ns, ¿qué error introduce en cada "
            "pseudodistancia? c) ¿Por qué ese error no estropea la "
            "posición si se resuelve con cuatro satélites o más?")
    sol = (f"a) {es(1000 * t, 2)} ms. b) c·δt = {cifras(G.C * dt * 1e-9, 3)}"
           " m, el mismo para todos los satélites. c) Porque es común a "
           "todas las medidas: se trata como una cuarta incógnita junto "
           "a x, y, z.")
    return {"id": "08-reloj", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"t": t, "err": G.C * dt * 1e-9}}


def dop_error(est):
    r = azar(est, "dop")
    s = r.choice([1.5, 2.0, 3.0, 4.0, 5.0])
    h = r.choice([0.8, 1.1, 1.4, 1.9, 2.5])
    v = round(h * r.choice([1.4, 1.6, 1.8]), 1)
    eh, ev = s * h, s * v
    enun = (f"Cada pseudodistancia tiene un error de σ = {es(s, 1)} m, "
            f"independiente. La geometría da HDOP = {es(h, 1)} y VDOP = "
            f"{es(v, 1)}. a) Error horizontal y vertical rms. b) Radio "
            "horizontal que contiene el 95 % de los fijos, si el error es "
            "circular. c) Error vertical al 95 %.")
    sol = (f"a) H: σ·HDOP = {es(eh, 2)} m; V: σ·VDOP = {es(ev, 2)} m. "
           f"b) {es(K95_H, 2)} · {es(eh, 2)} = {es(K95_H * eh, 2)} m. "
           f"c) 1,96 · {es(ev, 2)} = {es(1.96 * ev, 2)} m.")
    return {"id": "08-dop", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"eh": eh, "ev": ev,
                                       "h95": K95_H * eh}}


def inhibidor(est):
    r = azar(est, "inhibidor")
    p = r.choice([0.01, 0.1, 1.0, 10.0])
    d = r.choice([5, 20, 50, 100, 200])
    js = r.choice([30, 40, 50])
    pj = G.potencia_interferente(p, d * 1e3)
    dmax = G.distancia_js(p, js)
    pot_txt = f"{es(p, 0)} W" if p >= 1 else f"{es(p * 1000, 0)} mW"
    enun = (f"Un inhibidor isótropo hipotético de {pot_txt} "
            f"emite en L1. Un avión está a {d} km. a) Pérdida en espacio "
            "libre. b) Potencia interferente recibida (antena de 0 dBi) y "
            "J/S frente a la señal mínima de −158,5 dBW. c) Si el "
            f"receptor aguanta J/S = {js} dB, ¿hasta qué distancia del "
            "inhibidor pierde la señal?")
    sol = (f"a) {es(G.perdida_espacio_libre(d * 1e3), 1)} dB. b) "
           f"{es(pj, 1)} dBW; J/S = {es(pj - G.P_MIN_L1_DBW, 1)} dB. c) "
           f"{cifras(dmax / 1000, 3)} km (si el horizonte radioeléctrico "
           "no la corta antes).")
    return {"id": "08-inhibidor", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"js": pj - G.P_MIN_L1_DBW,
                                       "dmax": dmax}}


def proteccion(est):
    r = azar(est, "proteccion")
    dmay = r.choice([1.5, 2.0, 2.5, 3.0, 4.0, 6.0])
    du = r.choice([3.0, 4.0, 5.5, 6.5, 7.5])
    hpl, vpl = G.K_H_PA * dmay, G.K_V * du
    ok = hpl <= 40 and vpl <= 35
    enun = (f"Un receptor SBAS calcula un semieje mayor de la elipse de error "
            f"de {es(dmay, 1)} m y una σ vertical de {es(du, 1)} m. a) HPL y VPL de una "
            "aproximación con guía vertical (K = 6,0 y 5,33). b) ¿Puede "
            "volar un LPV-200 (límites de 40 m y 35 m)? c) ¿Qué pasa si "
            "el error real supera al VPL sin que salte la alarma?")
    sol = (f"a) HPL = {es(hpl, 1)} m; VPL = {es(vpl, 1)} m. b) "
           + ("Sí: los dos niveles quedan bajo sus límites." if ok else
              "No: algún nivel supera su límite y el receptor declara la "
              "aproximación no disponible.")
           + " c) Es un fallo de integridad: lo que el sistema debe hacer "
           "extremadamente improbable.")
    return {"id": "08-proteccion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"hpl": hpl, "vpl": vpl, "ok": ok}}


PLANTILLAS = [reloj, dop_error, inhibidor, proteccion]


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

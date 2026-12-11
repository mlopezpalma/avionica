"""Ejercicios paramétricos del capítulo 19: giros, energía, captura y
enderezada, con datos propios de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap19.py --estudiante 23517
     python ejercicios/cap19.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import guiado as GU  # noqa: E402
from avionica.formato import es  # noqa: E402

PIE = 0.3048
NUDO = 1852 / 3600


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"19|{plantilla}|{estudiante}".encode()))


def giro(est):
    r = azar(est, "giro")
    kt = r.choice([110, 140, 180, 220, 280, 350])
    lim = r.choice([25, 30])
    V = kt * NUDO
    phi = GU.alabeo_para_giro(V, math.radians(3))
    phi_r = min(phi, math.radians(lim))
    R = GU.radio_giro(V, phi_r)
    w = math.degrees(GU.G * math.tan(phi_r) / V)
    enun = (f"Un avión vuela a {kt} kt de velocidad verdadera y el piloto "
            f"automático limita el alabeo a {lim}°. a) ¿Qué alabeo "
            "necesita un giro de régimen 1 (3 °/s)? b) ¿Puede hacerlo? "
            "c) Con el alabeo que use, ¿cuál es el radio de giro y la "
            "velocidad angular?")
    sol = (f"a) tan φ = V·ω/g: φ = {es(math.degrees(phi), 1)}°. b) "
           + ("Sí." if phi <= math.radians(lim) else
              f"No: se queda en {lim}°.")
           + f" c) R = V²/(g·tan φ) = {es(R, 0)} m; ω = "
           f"{es(w, 2)} °/s.")
    return {"id": "19-giro", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"phi": phi, "R": R, "w": w}}


def energia(est):
    r = azar(est, "energia")
    V = r.choice([120, 150, 180, 210, 240])
    dh_ft = r.choice([500, 1000, 1500, 2000])
    dh = dh_ft * PIE
    V2 = math.sqrt(V * V - 2 * GU.G * dh)
    enun = (f"Un avión vuela a {V} m/s y sube {dh_ft} ft con los gases "
            "fijos. a) Si el empuje sigue igualando a la resistencia, "
            "¿qué velocidad tendrá arriba, según la energía? b) ¿Cuánto "
            "ha perdido, en m/s y en kt? c) ¿Qué lazo lo evita?")
    sol = (f"a) ½V₁² = ½V₀² − g·Δh con Δh = {es(dh, 1)} m: V₁ = "
           f"{es(V2, 1)} m/s. b) {es(V - V2, 1)} m/s, "
           f"{es((V - V2) / NUDO, 0)} kt. c) El empuje automático, que "
           "aporta la energía que la subida saca de la velocidad.")
    return {"id": "19-energia", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"V2": V2}}


def enderezada(est):
    r = azar(est, "enderezada")
    V = r.choice([62, 66, 70, 74, 78])
    g = r.choice([2.5, 3.0, 3.5])
    h0 = r.choice([10, 12, 15, 18])
    vt = r.choice([0.3, 0.5, 0.6, 0.9])
    vz = GU.senda(V, g)
    e = GU.enderezada(h0, vz, vt)
    x = GU.distancia_enderezada(V, e["t_toma"])
    enun = (f"Aproximación a {V} m/s por una senda de {es(g, 1)}°. La "
            f"enderezada empieza a {h0} m con la ley h' = −(h − h₀)/τ y "
            f"debe tocar a {es(vt, 1)} m/s. a) Velocidad de descenso en "
            "la senda. b) τ y h₀. c) Tiempo y distancia hasta la toma.")
    sol = (f"a) V·sin γ = {es(vz, 2)} m/s. b) τ = h/(vz − vt) = "
           f"{es(e['tau'], 2)} s; h₀ = −vt·τ = {es(e['h_obj'], 2)} m. "
           f"c) t = τ·ln((h − h₀)/(−h₀)) = {es(e['t_toma'], 1)} s; "
           f"{es(x, 0)} m.")
    return {"id": "19-enderezada", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"vz": vz, **e, "x": x}}


def captura(est):
    r = azar(est, "captura")
    fpm = r.choice([1000, 1500, 2000, 2500, 3000])
    kh = r.choice([0.05, 0.1, 0.2, 0.25])
    vs = fpm * PIE / 60
    d = GU.altura_captura(vs, 1 / kh)
    enun = (f"El piloto automático sube a {fpm} ft/min y captura la "
            f"altitud ordenando una velocidad vertical kh·Δh, con kh = "
            f"{es(kh, 2)} 1/s. a) ¿A qué "
            "distancia de la altitud objetivo debe empezar la captura "
            "para que la velocidad vertical no salte? b) Dala en ft. "
            "c) ¿Qué constante de tiempo tiene la captura?")
    sol = (f"a) Δh = h'/kh = {es(vs, 2)}/{es(kh, 2)} = {es(d, 0)} m. "
           f"b) {es(d / PIE, 0)} ft. c) τ = 1/kh = {es(1 / kh, 0)} s.")
    return {"id": "19-captura", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"d": d}}


PLANTILLAS = [giro, energia, enderezada, captura]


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

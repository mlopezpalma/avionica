"""Ejercicios paramétricos del capítulo 9: navegación integrada y FMS.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap09.py --estudiante 23517
     python ejercicios/cap09.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import fms as M  # noqa: E402
from avionica import kalman as K  # noqa: E402
from avionica.formato import cifras, es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"09|{plantilla}|{estudiante}".encode()))


def deriva(est):
    r = azar(est, "deriva")
    b = r.choice([0.001, 0.002, 0.005, 0.01, 0.02])
    dv = r.choice([0.1, 0.2, 0.5, 1.0])
    t = r.choice([30, 60, 120, 300])
    eb, ev = K.deriva_sesgo(b, t), K.deriva_velocidad(dv, t)
    enun = (f"Una inercial hipotética tiene un sesgo de acelerómetro de "
            f"{es(b, 3)} m/s² y arranca con un error de velocidad de "
            f"{es(dv, 1)} m/s. Pierde el GNSS durante {t} s. a) Error "
            "de posición por el sesgo. b) Error por la velocidad. c) ¿Cuál "
            "domina y desde qué instante?")
    tc = 2 * dv / b
    sol = (f"a) ½·b·t² = {cifras(eb, 3)} m. b) δv·t = {cifras(ev, 3)} m. "
           f"c) Los dos son iguales en t = 2·δv/b = {cifras(tc, 3)} s; "
           "antes manda la velocidad, después el sesgo. Aquí domina "
           + ("el sesgo." if eb > ev else "la velocidad."))
    return {"id": "09-deriva", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"eb": eb, "ev": ev, "tc": tc}}


def kalman_escalar(est):
    r = azar(est, "kalman")
    sp = r.choice([2.0, 3.0, 5.0, 8.0, 12.0])
    sm = r.choice([1.5, 3.0, 5.0, 10.0])
    xp = r.choice([100.0, 250.0, 400.0])
    dz = r.choice([-6.0, -3.0, 4.0, 8.0])
    k = sp ** 2 / (sp ** 2 + sm ** 2)
    sig = math.sqrt((1 - k) * sp ** 2)
    enun = (f"La predicción de la inercial dice x = {es(xp, 0)} m con "
            f"σ = {es(sp, 1)} m. El GNSS mide {es(xp + dz, 0)} m con "
            f"σ = {es(sm, 1)} m. a) Ganancia de Kalman. b) Estimación "
            "corregida. c) σ después de la corrección. ¿Es menor que las "
            "dos de partida?")
    sol = (f"a) K = σp²/(σp² + σm²) = {es(k, 3)}. b) x = {es(xp, 0)} + "
           f"K·({es(dz, 0)}) = {es(xp + k * dz, 2)} m. c) "
           f"σ = √((1 − K)·σp²) = {es(sig, 2)} m: sí, menor que "
           f"{es(min(sp, sm), 1)} m.")
    return {"id": "09-kalman", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"k": k, "sigma": sig,
                                       "x": xp + k * dz}}


def giro(est):
    r = azar(est, "giro")
    v = r.choice([160, 200, 250, 280, 320])
    phi = r.choice([15, 20, 25, 30])
    dpsi = r.choice([30, 45, 60, 90, 120])
    R = M.radio_giro(v * M.KT, phi)
    enun = (f"Un avión vuela a {v} kt de velocidad verdadera, sin "
            f"viento, y el FMS limita el alabeo a {phi}°. En el punto de "
            f"recorrido siguiente el rumbo cambia {dpsi}°. a) Radio del "
            "giro. b) Distancia de anticipación. c) ¿A qué distancia del "
            "punto pasa el avión?")
    sol = (f"a) R = V²/(g·tan φ) = {es(R, 0)} m ({es(R / M.NM, 2)} NM). "
           f"b) R·tan(Δψ/2) = {es(M.anticipacion(R, dpsi), 0)} m. c) "
           f"R·(1/cos(Δψ/2) − 1) = {es(M.recorte_giro(R, dpsi), 0)} m.")
    return {"id": "09-giro", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"R": R}}


def descenso(est):
    r = azar(est, "descenso")
    fl = r.choice([280, 310, 350, 390])
    h_fin = r.choice([3000, 5000, 10_000])
    gs = r.choice([250, 280, 300, 320])
    ang = r.choice([2.5, 3.0, 3.5])
    dh = (fl * 100 - h_fin) * M.FT
    d = M.distancia_descenso(dh, ang)
    vz = M.velocidad_vertical(gs * M.KT, ang)
    enun = (f"Un avión en FL{fl} ({es(fl * 100, 0)} ft) debe llegar a "
            f"{es(h_fin, 0)} ft con una senda de {es(ang, 1)}° y "
            f"{gs} kt de velocidad respecto al suelo. a) ¿A cuántas NM "
            "empieza a descender? b) ¿Qué velocidad vertical en ft/min? "
            "c) ¿Qué pasa con la distancia si hay viento de cara?")
    sol = (f"a) Δh = {es(dh, 0)} m; d = Δh/tan γ = {es(d / M.NM, 1)} NM. "
           f"b) {es(vz / M.FT * 60, 0)} ft/min. c) La distancia no cambia "
           "(la senda es geométrica); baja la velocidad respecto al suelo "
           "y, con ella, la velocidad vertical necesaria.")
    return {"id": "09-descenso", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"d_nm": d / M.NM}}


PLANTILLAS = [deriva, kalman_escalar, giro, descenso]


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

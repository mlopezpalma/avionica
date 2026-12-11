"""Ejercicios paramétricos del capítulo 6: inerciales, con datos propios
de cada estudiante.

El enunciado y la solución salen de este script; la IA no inventa
cifras. Mismo identificador -> mismos datos, en cualquier ordenador.

Uso: python ejercicios/cap06.py --estudiante 23517
     python ejercicios/cap06.py --estudiante 23517 --soluciones
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import inercial as I  # noqa: E402
from avionica.formato import cifras, es  # noqa: E402


def azar(estudiante, plantilla):
    """Generador propio de cada estudiante y plantilla."""
    return random.Random(zlib.crc32(f"06|{plantilla}|{estudiante}".encode()))


def sesgo_acel(est):
    r = azar(est, "sesgo_acel")
    ug = r.choice([50, 100, 200, 500, 1000])
    minutos = r.choice([2, 5, 10, 30, 60])
    b = ug * 1e-6 * I.G
    t = 60 * minutos
    sin = float(I.error_acel(b, t, False))
    con = float(I.error_acel(b, t, True))
    tope = 2 * b / I.omega_schuler() ** 2
    enun = (f"Un acelerómetro horizontal tiene un sesgo de {ug} µg "
            f"(1 µg = 10⁻⁶ · 9,80665 m/s²). La inercial navega sola "
            f"durante {minutos} min. a) ¿Qué error de posición da el "
            "sesgo si se integra dos veces sin más? b) ¿Y con el lazo de "
            "Schuler? c) ¿Cuál es el error máximo con Schuler?")
    sol = (f"a) ½·b·t² = {cifras(sin, 3)} m. b) b/ωs²·(1 − cos ωs·t) = "
           f"{cifras(con, 3)} m, con ωs = √(g/R) y un periodo de "
           f"{es(I.periodo_schuler() / 60, 1)} min. c) 2b/ωs² = "
           f"{cifras(tope, 3)} m: el error oscila y no crece.")
    return {"id": "06-sesgo-acel", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"sin": sin, "con": con,
                                       "tope": tope}}


def deriva_giro(est):
    r = azar(est, "deriva_giro")
    eps_gh = r.choice([0.003, 0.005, 0.01, 0.02, 0.05, 0.1])
    horas = r.choice([2, 5, 8, 12])
    eps = eps_gh * I.GRADO_H
    pend = I.deriva_nm_h(eps)
    total = float(I.error_giro(eps, horas * 3600)) / I.MILLA
    enun = (f"Los giróscopos horizontales de una inercial tienen una "
            f"deriva de {es(eps_gh, 3).rstrip('0').rstrip(',')} °/h. "
            f"a) ¿Con qué pendiente crece el error de posición, en NM/h? "
            f"b) ¿Qué error hay tras {horas} h de navegación libre, con "
            "el lazo de Schuler? c) ¿Cumple los 2 NM/h del 14 CFR 121, "
            "apéndice G?")
    sol = (f"a) R·ε = {cifras(pend, 2)} NM/h. b) R·ε·(t − sin(ωs·t)/ωs)"
           f" = {cifras(total, 3)} NM. c) "
           + ("Sí." if pend <= 2 else "No: la pendiente pasa de 2 NM/h."))
    return {"id": "06-deriva-giro", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"pend": pend, "total": total}}


def alineamiento(est):
    r = azar(est, "alineamiento")
    lat = r.choice([0, 20, 37, 41.4, 52, 60, 70])
    eps_gh = r.choice([0.005, 0.01, 0.05, 0.1, 1.0])
    ug = r.choice([20, 50, 100, 300])
    nivel, rumbo = I.errores_alineamiento(ug * 1e-6 * I.G,
                                          eps_gh * I.GRADO_H,
                                          math.radians(lat))
    horiz = math.degrees(I.OMEGA_T * math.cos(math.radians(lat))) * 3600
    enun = (f"Una inercial se alinea en tierra a {es(lat, 1)}° de "
            f"latitud. Sus acelerómetros tienen un sesgo de {ug} µg y sus "
            f"giróscopos una deriva de {cifras(eps_gh, 2)} °/h. a) ¿Qué "
            "componente horizontal de la rotación terrestre mide? b) ¿Qué "
            "error de nivel queda? c) ¿Qué error de rumbo?")
    sol = (f"a) Ω·cos φ = {cifras(horiz, 3)} °/h. b) b/g = "
           f"{cifras(math.degrees(nivel), 2)}°. c) ε/(Ω·cos φ) = "
           f"{cifras(math.degrees(rumbo), 2)}°"
           + (": más de un radián, no se puede alinear por giróscopo."
              if rumbo > 1 else "."))
    return {"id": "06-alineamiento", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"nivel": nivel, "rumbo": rumbo}}


PLANTILLAS = [sesgo_acel, deriva_giro, alineamiento]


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

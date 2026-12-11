"""Ejercicios paramétricos del capítulo 4, con datos propios de cada
estudiante. Enunciado y solución salen de avionica/arboles.py.

Uso: python ejercicios/cap04.py --estudiante 23517 [--soluciones]
"""
import argparse
import math
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import arboles as F  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"04|{plantilla}|{estudiante}".encode()))


def puertas(est):
    r = azar(est, "puertas")
    lam = r.choice([5e-5, 1e-4, 2e-4, 5e-4])
    t = r.choice([1.0, 2.0, 3.0, 5.0])
    n = r.choice([2, 3, 4])
    q = 1 - math.exp(-lam * t)
    o_ex = 1 - (1 - q) ** n
    enun = (f"{n} sucesos básicos independientes tienen cada uno una tasa "
            f"de {pot(lam)} por hora y una exposición de {es(t, 0)} h. "
            "a) ¿Cuál es la probabilidad de cada uno por vuelo? b) ¿Y la "
            f"de una puerta O de los {n}, exacta y con la aproximación de "
            f"sucesos raros? c) ¿Y la de una puerta Y de los {n}, por "
            "vuelo y por hora?")
    sol = (f"a) q = 1 − exp(−λt) = {pot(q, 3)}. b) Exacta: 1 − (1 − q)ⁿ = "
           f"{pot(o_ex, 4)}; aproximada: n·q = {pot(n * q, 4)}, un "
           f"{pc(n * q / o_ex - 1, 3)} más. c) qⁿ = {pot(q ** n)} por "
           f"vuelo, {pot(q ** n / t)} por hora.")
    return {"id": "04-puertas", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"q": q, "o": o_ex, "y": q ** n}}


def latente(est):
    r = azar(est, "latente")
    lam = r.choice([1e-6, 5e-6, 1e-5, 5e-5])
    tau = r.choice([50, 200, 500, 1000, 3000])
    lam2 = r.choice([1e-5, 1e-4])
    t = 2.0
    q = F.q_basico({"lam": lam, "tau": tau}, t)
    q2 = 1 - math.exp(-lam2 * t)
    enun = (f"Un monitor falla de forma latente con una tasa de "
            f"{pot(lam)} por hora y se comprueba cada {es(tau, 0)} h. "
            f"Protege a una función de tasa {pot(lam2)} por hora en "
            "vuelos de 2 h. a) ¿Cuál es la probabilidad media de que el "
            "monitor esté fallado? b) ¿Cuál es la probabilidad por hora "
            "de perder la función sin aviso? c) ¿Cada cuánto habría que "
            "comprobarlo para bajar esa probabilidad a la décima parte?")
    sol = (f"a) q = 1 − (1 − e^(−λτ))/(λτ) = {pot(q, 3)} (≈ λτ/2 = "
           f"{pot(lam * tau / 2, 3)}). b) q·q₂/t = {pot(q * q2 / t)} por "
           f"hora, con q₂ = {pot(q2)}. c) q es casi proporcional a τ: "
           f"cada {es(tau / 10, 0)} h.")
    return {"id": "04-latente", "nivel": 1, "enunciado": enun,
            "solucion": sol.replace("^", " elevado a "),
            "datos": {"q": q, "p": q * q2 / t}}


def cortes(est):
    r = azar(est, "cortes")
    forma = r.choice(["(A O B) Y (A O C)", "(A Y B) O (A Y C) O D",
                      "(A O B) Y (C O D)", "2 de [A, B, C] Y D"])
    qa = r.choice([1e-3, 1e-4])
    a = {x: {"tipo": "BASICO", "q": qa} for x in "ABCD"}
    if forma == "(A O B) Y (A O C)":
        a.update(G1={"tipo": "O", "hijos": ["A", "B"]},
                 G2={"tipo": "O", "hijos": ["A", "C"]},
                 T={"tipo": "Y", "hijos": ["G1", "G2"]})
    elif forma == "(A Y B) O (A Y C) O D":
        a.update(G1={"tipo": "Y", "hijos": ["A", "B"]},
                 G2={"tipo": "Y", "hijos": ["A", "C"]},
                 T={"tipo": "O", "hijos": ["G1", "G2", "D"]})
    elif forma == "(A O B) Y (C O D)":
        a.update(G1={"tipo": "O", "hijos": ["A", "B"]},
                 G2={"tipo": "O", "hijos": ["C", "D"]},
                 T={"tipo": "Y", "hijos": ["G1", "G2"]})
    else:
        a.update(G1={"tipo": "KDN", "k": 2, "hijos": ["A", "B", "C"]},
                 T={"tipo": "Y", "hijos": ["G1", "D"]})
    c = F.cortes_minimos(a, "T")
    txt = "; ".join("{" + ", ".join(sorted(x)) + "}" for x in c)
    enun = (f"Un suceso cumbre es T = {forma}, con sucesos básicos "
            f"independientes de probabilidad {pot(qa)} por vuelo. "
            "a) ¿Cuáles son sus cortes mínimos? b) ¿Cuál es el orden del "
            "corte más corto? c) Calcula P(T) con la aproximación de "
            "sucesos raros.")
    sol = (f"a) {txt}. b) {min(len(x) for x in c)}. c) "
           f"{pot(F.p_cortes(a, c, 1.0), 3)} (exacta: "
           f"{pot(F.p_exacta(a, 'T', 1.0), 3)}).")
    return {"id": "04-cortes", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"cortes": [sorted(x) for x in c]}}


def k_de_n(est):
    r = azar(est, "k_de_n")
    n = r.choice([3, 4, 5])
    k = r.choice(range(2, n + 1))
    lam = r.choice([1e-4, 2e-4, 5e-4])
    t = r.choice([2.0, 5.0, 10.0])
    a = {f"C{i}": {"tipo": "BASICO", "lam": lam} for i in range(n)}
    a["T"] = {"tipo": "KDN", "k": k, "hijos": [f"C{i}" for i in range(n)]}
    p = F.p_exacta(a, "T", t)
    enun = (f"Un sistema de {n} canales iguales de tasa {pot(lam)} por "
            f"hora pierde su función si fallan {k} o más, en vuelos de "
            f"{es(t, 0)} h. a) ¿Cuántos cortes mínimos tiene? b) ¿Cuál es "
            "la probabilidad por hora de vuelo? c) ¿Qué pasa si se exige "
            "uno más para fallar?")
    a2 = dict(a)
    a2["T"] = {"tipo": "KDN", "k": min(k + 1, n), "hijos": a["T"]["hijos"]}
    p2 = F.p_exacta(a2, "T", t)
    sol = (f"a) C({n},{k}) = {math.comb(n, k)}. b) {pot(p / t)} por "
           f"hora. c) Con k = {min(k + 1, n)}: {pot(p2 / t)} por hora"
           + (" (ya era el máximo)." if k == n else "."))
    return {"id": "04-k-de-n", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p": p, "p2": p2}}


PLANTILLAS = [puertas, latente, cortes, k_de_n]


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

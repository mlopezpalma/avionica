"""Ejercicios paramétricos del capítulo 3, con datos propios de cada
estudiante. Enunciado y solución salen de avionica/certificacion.py.

Uso: python ejercicios/cap03.py --estudiante 23517 [--soluciones]
"""
import argparse
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import certificacion as C  # noqa: E402
from avionica.formato import es, pot  # noqa: E402

M = list(C.MARGENES)
T = list(C.TRIPULACION)
O = list(C.OCUPANTES)


def azar(estudiante, plantilla):
    return random.Random(zlib.crc32(f"03|{plantilla}|{estudiante}".encode()))


def clasificar(est):
    r = azar(est, "clasificar")
    ef = {"margenes": r.choice(M), "tripulacion": r.choice(T),
          "ocupantes": r.choice(O[:4])}
    clase = C.clasificar(ef)
    obj = C.objetivo(clase)
    enun = (f"Una condición de fallo tiene estos efectos: márgenes de "
            f"seguridad, «{ef['margenes']}»; carga de la tripulación, "
            f"«{ef['tripulacion']}»; ocupantes, «{ef['ocupantes']}». "
            "a) ¿Qué clase tiene, con la "
            "simplificación del capítulo? b) ¿Qué DAL pide la función? "
            "c) ¿Qué probabilidad media por hora de vuelo se le exige?")
    sol = (f"a) La peor de las tres: {clase}. b) DAL {C.dal(clase)}. c) "
           + (f"{pot(obj)} o menos." if obj else
              "Ninguna cuantitativa."))
    return {"id": "03-clasificar", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"efectos": ef, "clase": clase}}


def objetivos(est):
    r = azar(est, "objetivos")
    dals = [r.choice("ABCDE") for _ in range(r.choice([3, 4, 5]))]
    tot = sum(C.DO178C[d][0] for d in dals)
    ind = sum(C.DO178C[d][1] for d in dals)
    enun = (f"Un equipo tiene {len(dals)} elementos de software con "
            f"niveles {', '.join(dals)}. Con las cifras de DO-178C que "
            "se suelen citar: a) ¿cuántos objetivos hay que cumplir en "
            "total?, b) ¿cuántos con independencia?, c) ¿qué cobertura "
            "estructural pide el elemento más exigente?")
    peor = min(dals)
    sol = (f"a) {tot}. b) {ind}. c) Nivel {peor}: "
           f"{C.DO178C[peor][2]}.")
    return {"id": "03-objetivos", "nivel": 1, "enunciado": enun,
            "solucion": sol, "datos": {"tot": tot, "ind": ind}}


def presupuesto(est):
    r = azar(est, "presupuesto")
    lam = r.choice([1e-5, 5e-5, 1e-4, 2e-4])
    n = r.choice([1, 2, 3])
    beta = r.choice([0.0, 0.001, 0.01])
    t = r.choice([1.0, 2.0, 5.0])
    clase = r.choice(["mayor", "peligrosa", "catastrófica"])
    arq = {"canales": n, "lam": lam, "beta": beta}
    p = C.prob_hora(arq, t)
    obj = C.objetivo(clase)
    ok = p <= obj and not (clase == "catastrófica" and n == 1)
    enun = (f"Una condición de fallo {clase} depende de {n} canal(es) "
            f"iguales de tasa {pot(lam)} por hora, con una fracción de "
            f"causa común β = {es(100 * beta, 1)} %, en vuelos de "
            f"{es(t, 0)} h sin reparación. a) ¿Cuál es su probabilidad "
            "media por hora de vuelo? b) ¿Cumple el objetivo de su "
            "clase? c) Si no, ¿qué cambiarías?")
    sol = (f"a) {pot(p)} por hora de vuelo. b) Objetivo {pot(obj)}: "
           + ("cumple." if ok else "no cumple.") + " c) "
           + ("Nada obligatorio; queda margen." if ok else
              "Más canales solo ayudan si β es pequeña; si manda βλ, "
              "hace falta disimilitud o un monitor independiente; con "
              "un solo canal, una condición catastrófica no se admite."))
    return {"id": "03-presupuesto", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p": p, "ok": ok}}


def exposicion(est):
    r = azar(est, "exposicion")
    lam = r.choice([2e-5, 5e-5, 1e-4])
    t_exp = r.choice([0.02, 0.05, 0.1])
    t = r.choice([1.5, 2.0, 4.0])
    p_exp = C.prob_hora({"canales": 2, "lam": lam, "beta": 0.0,
                         "exposicion_h": t_exp}, t)
    p_tot = C.prob_hora({"canales": 2, "lam": lam, "beta": 0.0}, t)
    enun = (f"Dos canales independientes de tasa {pot(lam)} por hora "
            f"solo importan durante los últimos {es(60 * t_exp, 0)} min "
            f"de un vuelo de {es(t, 1)} h. a) ¿Cuál es la probabilidad "
            "por hora de vuelo de perder ambos en esa fase? b) ¿Y si "
            "importaran todo el vuelo? c) ¿Por qué no es lo mismo?")
    sol = (f"a) (λ·t exp)²/t vuelo = {pot(p_exp)}. b) {pot(p_tot)}. c) "
           "Con dos canales, la probabilidad crece con el cuadrado de "
           "la exposición: acortarla reduce mucho la pérdida.")
    return {"id": "03-exposicion", "nivel": 2, "enunciado": enun,
            "solucion": sol, "datos": {"p_exp": p_exp, "p_tot": p_tot}}


PLANTILLAS = [clasificar, objetivos, presupuesto, exposicion]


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

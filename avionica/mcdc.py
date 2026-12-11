"""Cobertura estructural de una decisión: sentencias, decisión,
condición y MC/DC de causa única.

Una decisión es una función booleana de n condiciones. Un caso de
prueba es una tupla de n valores (0 o 1). MC/DC de causa única: para
cada condición hay dos casos que solo difieren en ella y dan distinto
resultado (Hayhurst y otros, NASA/TM-2001-210876, 2001).
"""
from itertools import combinations, product


def resultados(decision, casos):
    return {c: bool(decision(*c)) for c in casos}


def cobertura_decision(decision, casos):
    """La decisión ha tomado los dos valores."""
    return len(set(resultados(decision, casos).values())) == 2


def cobertura_condicion(n, casos):
    """Cada condición ha tomado los dos valores."""
    return [len({c[i] for c in casos}) == 2 for i in range(n)]


def pares_mcdc(decision, casos, n):
    """Para cada condición, las parejas de casos que muestran su efecto
    independiente: difieren solo en ella y cambia el resultado."""
    res = resultados(decision, casos)
    pares = {i: [] for i in range(n)}
    for a, b in combinations(sorted(set(casos)), 2):
        dif = [i for i in range(n) if a[i] != b[i]]
        if len(dif) == 1 and res[a] != res[b]:
            pares[dif[0]].append((a, b))
    return pares


def mcdc(decision, casos, n):
    """Fracción de condiciones con MC/DC y lista de las que faltan."""
    p = pares_mcdc(decision, casos, n)
    faltan = [i for i in range(n) if not p[i]]
    return 1 - len(faltan) / n, faltan


def minimo_mcdc(decision, n):
    """Un conjunto mínimo de casos con MC/DC completa (fuerza bruta)."""
    todos = list(product((0, 1), repeat=n))
    for k in range(n + 1, 2 ** n + 1):
        for sub in combinations(todos, k):
            if not mcdc(decision, sub, n)[1]:
                return list(sub)
    return None


def casos_que_faltan(decision, casos, n, i):
    """Casos nuevos que, con uno de los existentes, cubren la
    condición i."""
    res = {c: bool(decision(*c)) for c in product((0, 1), repeat=n)}
    nuevos = set()
    for c in casos:
        otro = tuple(1 - v if k == i else v for k, v in enumerate(c))
        if res[otro] != res[tuple(c)] and otro not in casos:
            nuevos.add(otro)
    return sorted(nuevos)

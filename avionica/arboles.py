"""Árboles de fallos, cortes mínimos, importancia y FMEA (capítulo 4).

Un árbol es un diccionario de nodos. Cada puerta es
  {"tipo": "O" | "Y" | "KDN", "k": k (solo KDN), "hijos": [ids]}
y cada suceso básico
  {"tipo": "BASICO", "lam": tasa por hora, y una de estas:
   "t": exposición en horas (por defecto, la duración del vuelo),
   "tau": intervalo de inspección en horas (fallo latente),
   "q": probabilidad fija por vuelo}.

Probabilidad de un suceso básico por vuelo:
  activo   q = 1 − exp(−λt)
  latente  q = media en el intervalo τ de 1 − exp(−λs)
             = 1 − (1 − exp(−λτ))/(λτ) ≈ λτ/2
La probabilidad del suceso cumbre se calcula exacta (expansión de
Shannon, sucesos básicos independientes) y con la aproximación de
sucesos raros sobre los cortes mínimos. Todo por vuelo; para el
objetivo por hora se divide por la duración media del vuelo.
"""
import math
from itertools import combinations


def q_basico(ev, t_vuelo):
    """Probabilidad de que el básico esté presente en un vuelo."""
    if "q" in ev:
        return ev["q"]
    lam = ev["lam"]
    if "tau" in ev:
        x = lam * ev["tau"]
        return 1.0 - (1.0 - math.exp(-x)) / x if x > 0 else 0.0
    return 1.0 - math.exp(-lam * ev.get("t", t_vuelo))


def basicos(arbol):
    return sorted(n for n, v in arbol.items() if v["tipo"] == "BASICO")


def evaluar(arbol, nodo, estado):
    """Valor lógico del nodo con los básicos fijados en estado."""
    v = arbol[nodo]
    if v["tipo"] == "BASICO":
        return estado[nodo]
    h = [evaluar(arbol, c, estado) for c in v["hijos"]]
    if v["tipo"] == "O":
        return any(h)
    if v["tipo"] == "Y":
        return all(h)
    return sum(h) >= v["k"]                     # KDN: k de n


def p_exacta(arbol, cumbre, t_vuelo, fijos=None):
    """P(cumbre) por vuelo, exacta, por expansión de Shannon.

    fijos: {básico: True/False} para condicionar (importancia).
    Coste 2ⁿ en el peor caso: vale para árboles de unas 20 hojas.
    """
    hojas = [b for b in basicos(arbol) if b not in (fijos or {})]
    q = {b: q_basico(arbol[b], t_vuelo) for b in hojas}

    def rec(i, estado):
        if i == len(hojas):
            return 1.0 if evaluar(arbol, cumbre, estado) else 0.0
        b = hojas[i]
        return (q[b] * rec(i + 1, {**estado, b: True})
                + (1 - q[b]) * rec(i + 1, {**estado, b: False}))

    return rec(0, dict(fijos or {}))


def cortes_minimos(arbol, nodo):
    """Conjuntos mínimos de sucesos básicos que producen el nodo."""
    v = arbol[nodo]
    if v["tipo"] == "BASICO":
        return [frozenset([nodo])]
    hijos = [cortes_minimos(arbol, c) for c in v["hijos"]]
    if v["tipo"] == "O":
        cortes = [c for h in hijos for c in h]
    else:
        k = len(hijos) if v["tipo"] == "Y" else v["k"]
        cortes = []
        for grupo in combinations(hijos, k):
            parcial = [frozenset()]
            for h in grupo:
                parcial = [a | b for a in parcial for b in h]
            cortes += parcial
    unicos = set(cortes)                        # absorción: A + AB = A
    return sorted((c for c in unicos
                   if not any(o < c for o in unicos)),
                  key=lambda c: (len(c), sorted(c)))


def p_cortes(arbol, cortes, t_vuelo):
    """Aproximación de sucesos raros: suma de productos de cortes."""
    return sum(math.prod(q_basico(arbol[b], t_vuelo) for b in c)
               for c in cortes)


def importancia(arbol, cumbre, t_vuelo):
    """Birnbaum y Fussell-Vesely de cada suceso básico."""
    cortes = cortes_minimos(arbol, cumbre)
    total = p_cortes(arbol, cortes, t_vuelo)
    out = {}
    for b in basicos(arbol):
        si = p_exacta(arbol, cumbre, t_vuelo, {b: True})
        no = p_exacta(arbol, cumbre, t_vuelo, {b: False})
        fv = p_cortes(arbol, [c for c in cortes if b in c], t_vuelo)
        out[b] = {"birnbaum": si - no, "fussell_vesely": fv / total}
    return out


def fmea(componentes):
    """Tasa por efecto a partir de modos de fallo y sus fracciones.

    componentes: [{"nombre", "lam", "modos": [{"modo", "fraccion",
    "efecto", "detectado"}]}]. Devuelve las filas de la tabla y la
    tasa total de cada efecto (detectado o no).
    """
    filas, por_efecto = [], {}
    for c in componentes:
        assert abs(sum(m["fraccion"] for m in c["modos"]) - 1) < 1e-9
        for m in c["modos"]:
            lam = c["lam"] * m["fraccion"]
            clave = (m["efecto"], m["detectado"])
            por_efecto[clave] = por_efecto.get(clave, 0.0) + lam
            filas.append({"componente": c["nombre"], "modo": m["modo"],
                          "lam": lam, "efecto": m["efecto"],
                          "detectado": m["detectado"]})
    return filas, por_efecto

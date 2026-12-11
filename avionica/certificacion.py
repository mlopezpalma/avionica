"""Clasificación de condiciones de fallo y asignación del DAL (cap. 3).

Simplificación didáctica de las definiciones de AMC 25.1309 (EASA) y
AC 25.1309-1B (FAA): cada condición de fallo se describe por su efecto
sobre los márgenes de seguridad, la tripulación y los ocupantes, y la
clase es la peor de las tres. NO es el texto de la norma: las
definiciones oficiales tienen matices que un programa no recoge.

El DAL funcional sale de la peor clase (ARP4754B). Las reducciones por
independencia que la norma permite no se modelan: están en la norma
(de pago) y exigen demostrar la independencia en el análisis.

Objetivos de DO-178C por nivel: cifras que se suelen citar (tabla de
DO-178C en fuentes secundarias); la norma es de pago.
"""
from . import seguridad as S

CLASES = ["sin efecto", "menor", "mayor", "peligrosa", "catastrófica"]

# efecto -> índice de clase (0 = sin efecto ... 4 = catastrófica)
MARGENES = {"ninguno": 0, "ligero": 1, "significativo": 2,
            "grande": 3, "perdida": 4}
TRIPULACION = {"ninguna": 0, "ligera": 1, "significativa": 2,
               "excesiva": 3, "incapacitada": 4}
OCUPANTES = {"ninguno": 0, "molestias": 1, "lesiones leves": 2,
             "lesiones graves": 3, "muertes": 4}

# nivel -> (objetivos, con independencia, cobertura estructural)
DO178C = {"A": (71, 30, "MC/DC, decisiones y sentencias"),
          "B": (69, 18, "decisiones y sentencias"),
          "C": (62, 5, "sentencias"),
          "D": (26, 2, "ninguna"),
          "E": (0, 0, "ninguna")}


def clasificar(efectos):
    """Clase de una condición de fallo: la peor de sus tres efectos."""
    i = max(MARGENES[efectos.get("margenes", "ninguno")],
            TRIPULACION[efectos.get("tripulacion", "ninguna")],
            OCUPANTES[efectos.get("ocupantes", "ninguno")])
    return CLASES[i]


def clase_condicion(cond, t_reaccion=None):
    """Clase de la condición, teniendo en cuenta a la tripulación.

    Si la condición depende de que la tripulación reaccione
    («reaccion»: {"supuesto_s", "disponible_s", "sin_reaccion"}), se
    usan los efectos mitigados solo si el tiempo de reacción supuesto
    cabe en el disponible; si no, los efectos sin reacción.
    """
    efectos = cond["efectos"]
    r = cond.get("reaccion")
    if r:
        t = r["supuesto_s"] if t_reaccion is None else t_reaccion
        if t > r["disponible_s"]:
            efectos = r["sin_reaccion"]
    return clasificar(efectos)


def dal(clase):
    """Nivel de garantía de diseño asociado a una clase."""
    return S.OBJETIVOS[clase][1]


def objetivo(clase):
    """Probabilidad máxima por hora de vuelo (None si no hay).

    Las condiciones menores pueden ser «probables»: AMC 25.1309 no les
    pone un límite cuantitativo, así que aquí no se comprueban.
    """
    if clase in ("sin efecto", "menor"):
        return None
    return S.OBJETIVOS[clase][0]


def prob_hora(arq, t_vuelo):
    """Probabilidad media por hora de vuelo de la condición.

    arq: {"canales": n, "lam": tasa por hora de cada canal,
          "beta": fracción de causa común, "exposicion_h": horas del
          vuelo en que el fallo produce la condición (por defecto,
          todo el vuelo)}.
    """
    t = arq.get("exposicion_h", t_vuelo)
    p = S.p_perdida(arq["lam"], t, arq["canales"], arq.get("beta", 0.0))
    return S.por_hora(p, t_vuelo)


def fallo_unico(arq):
    """¿Un solo fallo basta para producir la condición?

    Aquí, si hay un solo canal. Una causa común (beta) también es, en
    la práctica, un fallo único: el análisis de causa común del
    capítulo 4 lo trata aparte.
    """
    return arq["canales"] == 1


def evaluar(funcion, t_vuelo, t_reaccion=None):
    """Filas de la matriz: clase, DAL, probabilidad y veredicto."""
    filas = []
    for c in funcion["condiciones"]:
        clase = clase_condicion(c, t_reaccion)
        obj = objetivo(clase)
        p = prob_hora(c["arquitectura"], t_vuelo)
        unico = fallo_unico(c["arquitectura"])
        cumple = (obj is None or p <= obj) and not (
            clase == "catastrófica" and unico)
        filas.append({"funcion": funcion["nombre"],
                      "condicion": c["descripcion"], "clase": clase,
                      "dal": dal(clase), "p_hora": p, "objetivo": obj,
                      "fallo_unico": unico, "cumple": cumple})
    return filas


def fdal(filas, nombre):
    """DAL funcional: el de la peor condición de la función."""
    orden = "EDCBA"
    return max((f["dal"] for f in filas if f["funcion"] == nombre),
               key=orden.index)

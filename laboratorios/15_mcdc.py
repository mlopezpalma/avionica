"""Laboratorio 15: cobertura MC/DC de una función de vuelo.

La función didáctica dato_valido() decide si se acepta una muestra de
ángulo de ataque. Se ejecutan los casos de prueba basados en requisitos
de datos/15_casos_prueba.json (inventados) y se mide la cobertura de
sentencias (con sys.settrace), de decisión, de condición y MC/DC. Falta
a propósito un caso: el análisis de cobertura lo descubre y, con él,
un requisito sin prueba.

Uso: python laboratorios/15_mcdc.py
"""
import inspect
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import mcdc  # noqa: E402

DATOS = RAIZ / "datos" / "15_casos_prueba.json"
RESULTADOS = RAIZ / "resultados"


def dato_valido(ssm_normal, paridad_ok, salto_pequeno, confirmado):
    """Acepta la muestra si el dato es válido y, además, su salto es
    pequeño o lo confirma otra fuente (función didáctica)."""
    if ssm_normal and paridad_ok and (salto_pequeno or confirmado):
        valido = True
    else:
        valido = False
    return valido


def sentencias(funcion, casos):
    """Fracción de las líneas del cuerpo que se han ejecutado (el
    cuerpo empieza tras la firma y el docstring de dos líneas; «else:»
    no genera evento de línea en CPython)."""
    codigo = funcion.__code__
    hechas = set()

    def traza(marco, evento, arg):
        if marco.f_code is codigo and evento == "line":
            hechas.add(marco.f_lineno)
        return traza

    sys.settrace(traza)
    try:
        for c in casos:
            funcion(*c)
    finally:
        sys.settrace(None)
    fuente, ini = inspect.getsourcelines(funcion)
    cuerpo = {ini + k for k, x in enumerate(fuente)
              if k > 2 and x.strip() not in ("", "else:")}
    return len(hechas & cuerpo) / len(cuerpo)


def ejecutar(con_caso_nuevo=False):
    d = json.loads(DATOS.read_text(encoding="utf-8"))
    pruebas = d["casos"] + ([d["caso_nuevo"]] if con_caso_nuevo else [])
    casos = [tuple(p["entradas"]) for p in pruebas]
    n = len(d["condiciones"])
    fallos = [p["id"] for p in pruebas
              if int(dato_valido(*p["entradas"])) != p["esperado"]]
    frac, faltan = mcdc.mcdc(dato_valido, casos, n)
    sin_prueba = sorted({r["id"] for r in d["requisitos"]}
                        - {p["requisito"] for p in pruebas})
    return {
        "casos": len(casos), "fallos": fallos,
        "sentencias": sentencias(dato_valido, casos),
        "decision": mcdc.cobertura_decision(dato_valido, casos),
        "condicion": all(mcdc.cobertura_condicion(n, casos)),
        "mcdc": frac,
        "sin_mcdc": [d["condiciones"][i] for i in faltan],
        "sugeridos": {d["condiciones"][i]: mcdc.casos_que_faltan(
            dato_valido, casos, n, i) for i in faltan},
        "requisitos_sin_prueba": sin_prueba,
        "minimo": len(mcdc.minimo_mcdc(dato_valido, n)),
    }


def informe(r):
    print(f"casos: {r['casos']}, fallidos: {r['fallos'] or 'ninguno'}")
    print(f"sentencias {r['sentencias']:.0%}, decisión "
          f"{'sí' if r['decision'] else 'no'}, condición "
          f"{'sí' if r['condicion'] else 'no'}, MC/DC {r['mcdc']:.0%}")
    for c, s in r["sugeridos"].items():
        print(f"sin MC/DC: {c}; casos que la darían: {s}")
    print(f"requisitos sin prueba: {r['requisitos_sin_prueba']}")
    print(f"mínimo de casos para MC/DC: {r['minimo']}")


if __name__ == "__main__":
    res = {"antes": ejecutar(), "despues": ejecutar(con_caso_nuevo=True)}
    informe(res["antes"])
    print("--- con el caso nuevo ---")
    informe(res["despues"])
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "15_mcdc.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

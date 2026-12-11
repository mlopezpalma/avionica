"""Trazabilidad requisitos ↔ código ↔ pruebas, al estilo DO-178C
simplificado.

Lee las marcas «Implementa: ID» de la documentación de las funciones y
clases del código, y «Verifica: ID» de la de las pruebas; ejecuta las
pruebas y construye la matriz. Señala lo que un auditor busca:
requisitos sin prueba, pruebas sin requisito, código sin requisito y
requisitos sin código.
"""
import inspect
import json
import re

RX = re.compile(r"(Implementa|Verifica):\s*([A-Z0-9, -]+)")


def ids(doc, clave):
    out = []
    for m in RX.finditer(doc or ""):
        if m.group(1) == clave:
            out += [x.strip() for x in m.group(2).split(",")
                    if x.strip()]
    return out


def leer_requisitos(ruta):
    d = json.loads(ruta.read_text(encoding="utf-8"))
    return {r["id"]: r for r in d["requisitos"]}


def leer_codigo(modulo):
    """{nombre de función o clase: [requisitos que implementa]}."""
    out = {}
    for nombre, obj in vars(modulo).items():
        if (inspect.isfunction(obj) or inspect.isclass(obj)) \
                and obj.__module__ == modulo.__name__:
            out[nombre] = ids(obj.__doc__, "Implementa")
    return out


def ejecutar_pruebas(pruebas):
    """[(nombre, [requisitos], 'pasa' | 'falla: …')]."""
    out = []
    for f in pruebas:
        try:
            f()
            res = "pasa"
        except AssertionError as e:
            res = f"falla: {e}"
        out.append((f.__name__, ids(f.__doc__, "Verifica"), res))
    return out


def matriz(reqs, codigo, pruebas):
    filas = []
    for rid, r in reqs.items():
        filas.append({
            "id": rid, "metodo": r["metodo"],
            "codigo": [n for n, x in codigo.items() if rid in x],
            "pruebas": [n for n, x, _ in pruebas if rid in x],
            "resultado": [res for _, x, res in pruebas if rid in x]})
    conocidos = set(reqs)
    return {
        "filas": filas,
        "req_sin_prueba": [f["id"] for f in filas
                           if f["metodo"] == "prueba"
                           and not f["pruebas"]],
        "req_sin_codigo": [f["id"] for f in filas if not f["codigo"]],
        "pruebas_sin_req": [n for n, x, _ in pruebas if not x],
        "pruebas_req_desconocido": [n for n, x, _ in pruebas
                                    if set(x) - conocidos],
        "codigo_sin_req": [n for n, x in codigo.items() if not x],
        "fallos": [n for n, _, res in pruebas if res != "pasa"],
    }

"""Laboratorio 3: del peligro al nivel de garantía de diseño.

Lee datos/03_funciones_didacticas.json, clasifica cada condición de
fallo, le asigna el DAL, calcula su probabilidad por hora de vuelo con
la arquitectura propuesta y comprueba el objetivo de AMC 25.1309 y la
regla de que ninguna condición catastrófica salga de un fallo único.
Después suma lo que cuesta, en objetivos de DO-178C, la matriz.

Uso: python laboratorios/03_asignar_dal.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import certificacion as C  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"


def cargar(datos="03_funciones_didacticas.json"):
    ruta = RAIZ / "datos" / datos
    return json.loads(ruta.read_text(encoding="utf-8"))


def matriz(avion, t_reaccion=None):
    """Una fila por condición de fallo y el FDAL de cada función."""
    filas = []
    for f in avion["funciones"]:
        filas += C.evaluar(f, avion["t_vuelo_h"], t_reaccion)
    fdal = {f["nombre"]: C.fdal(filas, f["nombre"])
            for f in avion["funciones"]}
    return filas, fdal


def coste(fdal):
    """Objetivos de DO-178C si cada función fuera un elemento de
    software con su FDAL (sin reducciones por independencia)."""
    tot = sum(C.DO178C[d][0] for d in fdal.values())
    ind = sum(C.DO178C[d][1] for d in fdal.values())
    return {"objetivos": tot, "con_independencia": ind}


def ejecutar(t_reaccion=None, cambios=None,
             datos="03_funciones_didacticas.json"):
    """t_reaccion: tiempo de reacción supuesto de la tripulación (s).
    cambios: {función: {campo de la arquitectura: valor}} para probar
    otras arquitecturas sin tocar el archivo."""
    avion = cargar(datos)
    for f in avion["funciones"]:
        for c in f["condiciones"]:
            nuevo = (cambios or {}).get(f["nombre"], {})
            c["arquitectura"].update(nuevo)
    filas, fdal = matriz(avion, t_reaccion)
    return {"filas": filas, "fdal": fdal, "coste": coste(fdal),
            "no_cumplen": [r["condicion"] for r in filas
                           if not r["cumple"]]}


def informe(r):
    print(f"{'condición':44}{'clase':>13}{'DAL':>4}{'p/h':>9}"
          f"{'ok':>4}")
    for f in r["filas"]:
        print(f"{f['condicion'][:43]:44}{f['clase']:>13}{f['dal']:>4}"
              f"{f['p_hora']:9.1e}{'sí' if f['cumple'] else 'NO':>4}")
    print("FDAL:", ", ".join(f"{k} {v}" for k, v in r["fdal"].items()))
    print(f"objetivos DO-178C: {r['coste']['objetivos']} "
          f"({r['coste']['con_independencia']} con independencia)")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "03_asignar_dal.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1),
        encoding="utf-8")

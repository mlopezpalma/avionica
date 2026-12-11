"""Corrige un diagnóstico inicial y asigna el itinerario.

Las preguntas y la clave son fijas (diagnostico/parteN.json); la IA solo
explica el resultado. No guarda datos personales: las respuestas entran
por la línea de órdenes y el resultado sale por pantalla.

Uso: python ia/diagnostico.py 1 A,B,D,B,A,B,B,A,B,C
     (una letra por pregunta, en orden; «-» si se deja en blanco)
"""
import json
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent / "diagnostico"
LETRAS = "ABCD"


def cargar(parte):
    return json.loads((CARPETA / f"parte{parte}.json")
                      .read_text(encoding="utf-8"))


def corregir(parte, respuestas):
    """respuestas: lista de letras o «-». Devuelve aciertos, itinerario
    y los temas fallados (para el tutor y el panel del profesor)."""
    d = cargar(parte)
    qs = d["preguntas"]
    if len(respuestas) != len(qs):
        raise ValueError(f"hay {len(qs)} preguntas y "
                         f"{len(respuestas)} respuestas")
    fallos = []
    for q, r in zip(qs, respuestas):
        r = r.strip().upper()
        if r not in LETRAS or LETRAS.index(r) != q["clave"]:
            fallos.append(q)
    aciertos = len(qs) - len(fallos)
    itinerario = next(k for k, (a, b) in d["umbrales"].items()
                      if a <= aciertos <= b)
    return {"aciertos": aciertos, "total": len(qs),
            "itinerario": itinerario,
            "temas_a_repasar": sorted({q["tema"] for q in fallos}),
            "fallos": [{"id": q["id"], "explicacion": q["explicacion"]}
                       for q in fallos]}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    res = corregir(int(sys.argv[1]), sys.argv[2].split(","))
    print(json.dumps(res, ensure_ascii=False, indent=1))

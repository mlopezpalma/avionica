"""Pruebas del capítulo 15: particiones, MC/DC y laboratorio."""
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import mcdc  # noqa: E402
from avionica import particiones as P  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plan():
    part = [{"nombre": "a", "periodo": 10, "presupuesto": 2},
            {"nombre": "b", "periodo": 20, "presupuesto": 5}]
    ven, mm = P.plan(part)
    assert mm == 20
    for p in part:
        total = sum(d for _, d, n in ven if n == p["nombre"])
        assert total == p["presupuesto"] * mm // p["periodo"]
    # ninguna ventana se solapa
    ocup = sorted((i, i + d) for i, d, _ in ven)
    assert all(a[1] <= b[0] for a, b in zip(ocup, ocup[1:]))
    assert P.hueco_max(ven, mm, "a") <= 2 * (10 - 2)
    assert P.respuesta(ven, mm, "a", 2) >= 2


def test_plan_imposible():
    try:
        P.plan([{"nombre": "x", "periodo": 10, "presupuesto": 11}])
        assert False
    except ValueError:
        pass


def test_mcdc():
    def y(a, b):
        return a and b
    assert len(mcdc.minimo_mcdc(y, 2)) == 3
    assert mcdc.mcdc(y, [(1, 1), (0, 1), (1, 0)], 2) == (1.0, [])
    assert mcdc.mcdc(y, [(1, 1), (0, 0)], 2)[1] == [0, 1]
    assert mcdc.cobertura_decision(y, [(1, 1), (0, 0)])


def test_laboratorio():
    lab = cargar("laboratorios/15_mcdc.py", "lab15")
    a, b = lab.ejecutar(), lab.ejecutar(con_caso_nuevo=True)
    assert a["sentencias"] == 1.0 and a["decision"] and a["condicion"]
    assert a["mcdc"] == 0.75 and a["sin_mcdc"] == ["confirmado"]
    assert a["requisitos_sin_prueba"] == ["REQ-04"]
    assert b["mcdc"] == 1.0 and not b["requisitos_sin_prueba"]
    assert not a["fallos"] and not b["fallos"]
    assert lab.ejecutar() == a


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap15.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["gcu_dias"] == "248,55 días"
    assert d["lab_mcdc"] == "75 %"


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap15.py", "ej15")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    for k in range(200):                 # ningún plan imposible
        e = ej.generar(str(k))
        assert e[0]["datos"]["minimo"] == e[0]["datos"]["n"] + 1


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap15.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap15.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

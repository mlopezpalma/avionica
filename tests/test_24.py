"""Pruebas del capítulo 24: datos de aire, trazabilidad, laboratorio,
cálculos, ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import adc_dron as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_cas_igual_tas_al_nivel_del_mar():
    for v in (5, 20, 60):
        qc = A.qc_de_mach(v / ISA.A0, ISA.P0)
        assert math.isclose(A.cas(qc), v, rel_tol=1e-9)
        assert math.isclose(A.tas(qc, ISA.P0, ISA.T0), v, rel_tol=1e-9)


def test_pruebas_del_proyecto_pasan():
    lab = cargar("laboratorios/24_adc.py", "lab24")
    m = lab.trazar()
    assert m["fallos"] == []
    assert m["req_sin_prueba"] == ["ADC-A-06"]
    assert m["pruebas_sin_req"] == ["prueba_mach_bajo"]
    assert "numero_reynolds_tubo" in m["codigo_sin_req"]


def test_laboratorio():
    lab = cargar("laboratorios/24_adc.py", "lab24")
    r = lab.ejecutar()
    v = r["vuelos"]
    assert v["ninguno"]["t_invalida"] is None
    assert v["drenaje"]["latencia"] > 2        # el requisito no basta
    assert v["total"]["latencia"] > v["drenaje"]["latencia"]
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap24.py"],
                       cwd=RAIZ, capture_output=True, text=True,
                       check=True)
    d = json.loads(r.stdout)
    assert d["tr_sin_prueba"] == "ADC-A-06"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap24.py", "ej24")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap24.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap24.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

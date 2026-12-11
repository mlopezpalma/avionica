"""Pruebas del capítulo 23: eVTOL, propulsión distribuida, pruebas
estadísticas, laboratorio, cálculos, ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import evtol as E  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_estacionario_escala():
    a = E.potencia_por_peso_ideal(300, ISA.RHO0)
    b = E.potencia_por_peso_ideal(1200, ISA.RHO0)
    assert math.isclose(b / a, 2.0)


def test_k_de_n():
    p = 1e-3
    # 1 de 2: hace falta que fallen las dos
    assert math.isclose(E.binom_cola(2, 2, p), p ** 2)
    # n de n: basta un fallo
    assert math.isclose(E.binom_cola(4, 1, p), 1 - (1 - p) ** 4)
    # con causa común, el suelo es beta·lam·t
    x = E.perdida_k_de_n(1e-4, 1.0, 12, 6, beta=0.01)
    assert math.isclose(x, 1e-6, rel_tol=1e-3)


def test_regla_del_tres():
    n = E.casos_sin_fallo(1e-6, 0.95)
    assert 2.99e6 < n < 3.0e6
    assert math.isclose((1 - 1e-6) ** n, 0.05, rel_tol=1e-9)


def test_laboratorio():
    lab = cargar("laboratorios/23_evtol.py", "lab23")
    r = lab.ejecutar()
    n = r["nominal"]
    assert n["p_estacionario_kW"] > n["p_crucero_kW"]
    assert n["sobra_kWh"] > 0
    assert r["calor"]["p_estacionario_kW"] > n["p_estacionario_kW"]
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap23.py"],
                       cwd=RAIZ, capture_output=True, text=True,
                       check=True)
    d = json.loads(r.stdout)
    assert d["ia_9"] == "3 × 10⁹"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap23.py", "ej23")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap23.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap23.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

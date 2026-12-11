"""Pruebas del capítulo 16: térmica, Arrhenius, alimentación y laboratorio."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import hardware as H  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_aire():
    # 1005 W con 1 kg/s calientan el aire 1 K
    assert math.isclose(H.dt_aire(1005, 3600), 1.0)
    assert math.isclose(H.caudal_para(100, H.dt_aire(100, 50)), 50)


def test_arrhenius():
    assert math.isclose(H.factor_arrhenius(40, 40, 0.7), 1.0)
    assert H.factor_arrhenius(60, 40, 0.7) > H.factor_arrhenius(60, 40, 0.3)
    assert H.factor_arrhenius(20, 40, 0.7) < 1


def test_condensador():
    c = H.condensador(40, 0.05, 22, 16, 1.0)
    assert math.isclose(0.5 * c * (22 ** 2 - 16 ** 2), 40 * 0.05)


def test_miles_y_repuestos():
    assert math.isclose(H.miles(100, 10, 0.1), math.sqrt(math.pi / 2 * 100))
    assert H.repuestos(0.0) == 0
    assert H.repuestos(1.2, 0.95) == 3


def test_laboratorio():
    lab = cargar("laboratorios/16_lru.py", "lab16")
    a, b = lab.ejecutar(), lab.ejecutar(altitud_m=12000.0)
    assert b["termico"]["caudal_kg_h"] < a["termico"]["caudal_kg_h"]
    assert b["termico"]["mtbf_h"] < a["termico"]["mtbf_h"]
    assert all(f["t"] >= a["termico"]["t_aire"] for f in
               a["termico"]["filas"])
    assert lab.ejecutar() == a


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap16.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["v704_min"] == "22 V" and d["lab_rep95"] == "3"
    assert not any("." in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap16.py", "ej16")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert a[2]["datos"]["c22"] > a[2]["datos"]["c28"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap16.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap16.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

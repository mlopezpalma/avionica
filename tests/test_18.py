"""Pruebas del capítulo 18: mandos, laboratorio, cálculos y ejercicios."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import control as C  # noqa: E402
from avionica import dinamica as D  # noqa: E402
from avionica import mandos as M  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_margen_y_doble():
    assert math.isclose(M.margen_estatico(-1.1, 5.5), 0.2)
    assert M.margen_estatico(0.1, 5.0) < 0
    assert math.isclose(M.t_doble(math.log(2)), 1.0)
    assert math.isclose(M.inicio_limite(40, 5), 8.0)


def test_inestable_y_ley():
    p = D.avion("crucero", Cma=0.15)
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    A, _ = D.linealizar(x0, u0, p)
    assert "divergente" in D.modos(A)
    lab = cargar("laboratorios/18_mandos.py", "lab18")
    f = lab.estabilidad(cmas=(0.15,))[0]
    assert f["zeta_ley"] > 0.5 and f["wn_ley"] > 1.0


def test_monitor_dos():
    mon = M.MonitorDos(umbral=4.0, memoria=0.1, dt=0.02)
    assert mon(2.0, 2.0) == 2.0
    assert mon(50.0, 2.0) == 2.0          # congela
    for _ in range(4):
        mon(2.0, 2.0)
    assert mon(50.0, 2.0) == 26.0         # acepta el pico al acabar


def test_votos():
    assert C.voto_medio(50.6, 2.1, 2.3) == 2.3
    assert math.isclose(C.voto_promedio(3, 3, 3), 3)


def test_laboratorio():
    lab = cargar("laboratorios/18_mandos.py", "lab18")
    r = lab.ejecutar()
    assert r["pio"]["-1.2|40"]["estado"] == "estable"
    assert r["pio"]["-1.2|5"]["estado"] == "oscilación sostenida"
    assert r["pio"]["0.15|10"]["estado"] == "pérdida de control"
    assert r["proteccion"]["con"] < r["proteccion"]["sin"]
    vo = r["votacion"]
    assert vo["valor medio de tres"]["dtheta_min"] > -0.5
    assert vo["promedio de dos con monitor"]["dtheta_min"] < -5
    assert lab.ejecutar() == r            # determinista


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap18.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["me_base"] == "21,8 %"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap18.py", "ej18")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3 and all(e["enunciado"] and e["solucion"] for e in a)


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap18.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap18.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

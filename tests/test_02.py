"""Pruebas del capítulo 2: atmósfera, mecánica de vuelo, laboratorio,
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

from avionica import atmosfera as ISA  # noqa: E402
from avionica import vuelo as V  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_isa_valores_tabla():
    # valores de la tabla de la ISA (OACI Doc 7488)
    assert math.isclose(ISA.RHO0, 1.225, rel_tol=1e-4)
    assert math.isclose(ISA.A0, 340.294, rel_tol=1e-5)
    assert math.isclose(ISA.presion(11000), 22632.1, rel_tol=1e-4)
    assert math.isclose(ISA.temperatura(11000), 216.65)
    assert math.isclose(ISA.presion(20000), 5474.89, rel_tol=1e-4)
    assert math.isclose(ISA.presion(32000), 868.02, rel_tol=1e-4)
    assert math.isclose(ISA.densidad(5000), 0.73612, rel_tol=1e-4)


def test_isa_inversas_y_continuidad():
    for h in (-500, 0, 3000, 10999, 11000, 15000, 25000, 31000):
        assert math.isclose(ISA.altitud_presion(ISA.presion(h)), h,
                            abs_tol=1e-6)
    for h in (0, 2000, 9000, 14000):
        assert math.isclose(ISA.altitud_densidad(ISA.densidad(h)), h,
                            abs_tol=1e-3)
    e = 1e-6
    assert math.isclose(ISA.presion(11000 - e), ISA.presion(11000 + e),
                        rel_tol=1e-9)
    assert math.isclose(ISA.geopotencial(ISA.geometrica(9000)), 9000)
    # día caluroso: misma presión, menos densidad
    assert ISA.densidad(1000, 20) < ISA.densidad(1000)


def test_vuelo():
    k = V.k_inducida(11.0, 16.2, 0.75)
    ld = V.finesa_max(0.032, k)
    cl = V.cl_finesa_max(0.032, k)
    assert math.isclose(cl / V.cd(cl, 0.032, k), ld)
    assert math.isclose(V.factor_carga(math.radians(60)), 2.0)
    t, z = V.fugoide_lanchester(100.0, 10.0)
    assert math.isclose(t, math.pi * math.sqrt(2) * 100 / ISA.G0)
    assert math.isclose(z, 1 / (10 * math.sqrt(2)))


def test_oscilacion_sintetica():
    T, zeta = 20.0, 0.1
    wn = 2 * math.pi / T / math.sqrt(1 - zeta ** 2)
    t = [0.05 * i for i in range(4000)]
    x = [5 + math.exp(-zeta * wn * s) * math.cos(wn * math.sqrt(
        1 - zeta ** 2) * s) for s in t]
    o = V.oscilacion(t, x)
    assert math.isclose(o["periodo"], T, rel_tol=0.02)
    assert math.isclose(o["zeta"], zeta, rel_tol=0.05)


def test_laboratorio_grabado():
    lab = cargar("laboratorios/02_primer_vuelo.py", "lab02")
    r = lab.ejecutar(fuente="grabado")
    assert r["fuente"] == "grabado"
    # la atmósfera de JSBSim coincide con la del libro
    for k in ("p_Pa", "T_K", "rho"):
        j, i = r["atmosfera"]["jsbsim"][k], r["atmosfera"]["isa"][k]
        assert abs(j - i) / i < 1e-3
    f = r["fugoide"]
    assert 0.8 < r["lanchester"] / f["periodo"] < 1.0
    assert 0 < f["zeta"] < 0.3
    t = lab.ejecutar(mando="timon", fuente="grabado")
    assert 1 < t["balanceo_holandes"]["periodo"] < 5
    assert lab.ejecutar(fuente="grabado") == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap02.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["isa_rho0"] == "1,225 kg/m³"
    assert d["ej3_n60"] == "2,00"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap02.py", "ej02")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"] and "^" not in e["solucion"]
    d = a[0]["datos"]
    assert math.isclose(d["p1"], ISA.presion(d["h1"]))


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap02.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    assert all(e["id"].startswith("E2.") for e in err["errores"])
    with open(RAIZ / "ia/tarjetas/cap02.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

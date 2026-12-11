"""Pruebas del capítulo 5: datos de aire, laboratorio y ejercicios."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as A  # noqa: E402
from avionica import datos_aire as D  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_cas_al_nivel_del_mar():
    # en ISA al nivel del mar, CAS = TAS = EAS
    for kt in (60, 150, 300):
        v = kt * D.KT
        qc = D.qc_desde_cas(v)
        m = D.mach_desde_presiones(qc, A.P0)
        assert math.isclose(D.cas_desde_qc(qc), v, rel_tol=1e-9)
        assert math.isclose(D.tas(m, A.T0), v, rel_tol=1e-9)


def test_bernoulli_limite():
    # a baja velocidad la fórmula compresible tiende a Bernoulli
    qc = D.qc_desde_cas(10.0)
    assert math.isclose(D.bernoulli(qc, A.RHO0), 10.0, rel_tol=1e-3)


def test_mach_supersonico():
    m = 2.0
    r = 166.92 * m ** 7 / (7 * m ** 2 - 1) ** 2.5
    assert math.isclose(D.mach_desde_presiones((r - 1) * 1e4, 1e4), 2.0,
                        rel_tol=1e-4)


def test_altimetro():
    assert D.altitud_indicada(101325.0, 101325.0) == 0
    # unos 8,3 m (27 ft) por hPa cerca del suelo
    assert 8.0 < D.sensibilidad_altimetro(0) < 8.6
    assert D.altitud_indicada(99300.0, 101325.0) > 0


def test_adc():
    h = 30000 * D.FT
    ps = A.presion(h)
    qc = D.qc_desde_mach(0.8, ps)
    sat = A.temperatura(h)
    s = D.adc(ps + qc, ps, sat * (1 + 0.2 * 0.64))
    assert math.isclose(s["mach"], 0.8, rel_tol=1e-9)
    assert math.isclose(s["sat"], sat, rel_tol=1e-9)
    assert math.isclose(s["h_presion"], h, abs_tol=0.01)


def test_laboratorio():
    lab = cargar("laboratorios/05_datos_aire.py", "lab05")
    r = lab.ejecutar()
    assert r["err_max"]["h_m"] < 10 and r["err_max"]["cas_kt"] < 1
    n = {f["t"]: f for f in r["normal"]}
    p = {f["t"]: f for f in r["pitot"]}
    e = {f["t"]: f for f in r["estatica"]}
    # pitot obstruido: la CAS sube al subir; estáticas: se queda corta
    assert p[900]["cas_kt"] > n[900]["cas_kt"] + 50
    assert e[300]["h_ft"] < n[300]["h_ft"]
    assert e[300]["cas_kt"] < n[300]["cas_kt"]
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap05.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["isa_p0"] == "101 325 Pa"
    assert d["bmp_rel_m"] == "0,25 m"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap05.py", "ej05")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap05.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    assert all(e["id"].startswith("E5.") for e in err["errores"])
    with open(RAIZ / "ia/tarjetas/cap05.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

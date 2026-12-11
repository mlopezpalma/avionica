"""Pruebas del capítulo 7: radionavegación, laboratorio y ejercicios."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import radionav as R  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vor_sin_ruido():
    for az in (0, 37.5, 90, 181, 300, 359.5):
        t, x = R.vor_senal(az, snr_db=80)
        assert abs(R.error_angular(R.vor_demodular(t, x), az)) < 0.2


def test_vor_reflejo():
    # un reflejo de amplitud a desplaza la fase como mucho asin(a)
    t, x = R.vor_senal(110, snr_db=80, reflejo=(0.1, 200))
    e = R.error_angular(R.vor_demodular(t, x), 110)
    assert abs(abs(e) - math.degrees(math.asin(0.1))) < 0.3


def test_dme():
    assert math.isclose(R.dme_distancia(R.dme_tiempo(10 * R.MILLA)),
                        10 * R.MILLA)
    # unos 12,36 µs por milla náutica de ida y vuelta
    assert math.isclose(2 * R.MILLA / R.C * 1e6, 12.36, abs_tol=0.01)
    assert R.horizontal(100.0, 200.0) == 0.0


def test_horizonte():
    # regla práctica: 1,23·√(h en ft) millas náuticas
    d = R.horizonte(10000 * R.PIE) / R.MILLA
    assert math.isclose(d, 1.23 * math.sqrt(10000), rel_tol=0.01)


def test_ils():
    l = 3300.0
    # 0,155 DDM en el borde del semisector en el umbral
    assert math.isclose(R.loc_ddm(R.SEMI_LOC, l, l), R.DDM_LOC,
                        rel_tol=1e-3)
    assert R.loc_ddm(0, 5000, l) == 0
    # 0,0875 DDM a 0,12·θ por debajo de la senda
    d = 5000.0
    h = d * math.tan(math.radians(3 * 0.88))
    assert math.isclose(R.gp_ddm(h, d), R.DDM_GP, rel_tol=1e-3)


def test_laboratorio():
    lab = cargar("laboratorios/07_vor_ils.py", "lab07")
    r = lab.ejecutar()
    assert r["vor"]["rms"] < 1.0
    assert r["vor_snr"][-5]["rms"] > r["vor_snr"][20]["rms"]
    f = r["ils"]["filas"]
    # con el mismo desvío en metros, la aguja se mueve más cerca
    assert abs(f[-1]["gp_puntos"]) > abs(f[0]["gp_puntos"])
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap07.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["dme_us_nm"] == "12,36 µs"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap07.py", "ej07")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]
    assert a[0]["datos"]["obl"] >= a[0]["datos"]["hor"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap07.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    assert all(e["id"].startswith("E7.") for e in err["errores"])
    with open(RAIZ / "ia/tarjetas/cap07.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

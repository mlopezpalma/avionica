"""Pruebas del capítulo 10: comunicaciones, laboratorio, cálculos,
ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import comunicaciones as K  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_canales():
    assert K.n_canales(25) == 760
    assert K.n_canales(25 / 3) == 2280


def test_horizonte_y_balance():
    # d = √(2kRh): con k = 1 y h = R/2, d = R
    assert math.isclose(K.horizonte_km(K.R_TIERRA_KM * 500, k=1.0),
                        K.R_TIERRA_KM)
    assert K.horizonte_km(11000, 20) > K.horizonte_km(11000, 20, k=1.0)
    # doblar la distancia: 6 dB más de pérdida
    assert math.isclose(K.fspl_db(2e5, 1e8) - K.fspl_db(1e5, 1e8),
                        20 * math.log10(2))
    # kTB a 290 K y 1 Hz: −174 dBm
    assert abs(K.ruido_dbm(1.0) + 174) < 0.1


def test_geo_y_retardo():
    assert abs(K.altura_geo_km() - 35786) < 1
    assert math.isclose(K.distancia_satelite_km(800, 90), 800)
    assert abs(K.retardo_ms(299.792458) - 1.0) < 1e-9


def test_latido():
    lab = cargar("laboratorios/10_enlace_vhf.py", "lab10")
    fuerte, debil = lab.latido(1500.0, 1.0), lab.latido(1500.0, 0.3)
    assert abs(fuerte["pico_hz"] - 1500) < 5
    assert fuerte["latido_db"] > debil["latido_db"]
    assert lab.ejecutar() == lab.ejecutar()       # determinista


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap10.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["c833"] == "2280"
    assert d["geo_km"] == "35 786 km"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap10.py", "ej10")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3 and all(e["enunciado"] and e["solucion"] for e in a)


def test_diagnostico_parte3():
    dg = cargar("ia/diagnostico.py", "diag")
    d = dg.cargar(3)
    assert 8 <= len(d["preguntas"]) <= 12
    bien = ["ABCD"[q["clave"]] for q in d["preguntas"]]
    assert dg.corregir(3, bien)["itinerario"] == "ampliacion"
    assert dg.corregir(3, ["-"] * len(bien))["itinerario"] == "refuerzo"


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap10.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap10.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

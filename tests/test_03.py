"""Pruebas del capítulo 3: clasificación, DAL, presupuesto,
laboratorio, cálculos, ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import certificacion as C  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_clasificar_y_dal():
    assert C.clasificar({}) == "sin efecto"
    assert C.clasificar({"ocupantes": "muertes"}) == "catastrófica"
    assert C.clasificar({"margenes": "ligero",
                         "tripulacion": "excesiva"}) == "peligrosa"
    assert [C.dal(c) for c in C.CLASES] == list("EDCBA")
    assert C.objetivo("menor") is None
    assert C.objetivo("catastrófica") == 1e-9


def test_reaccion_cambia_la_clase():
    cond = {"efectos": {"margenes": "significativo"},
            "reaccion": {"supuesto_s": 4, "disponible_s": 10,
                         "sin_reaccion": {"ocupantes": "muertes"}}}
    assert C.clase_condicion(cond) == "mayor"
    assert C.clase_condicion(cond, t_reaccion=12) == "catastrófica"


def test_presupuesto():
    p = C.prob_hora({"canales": 3, "lam": 1e-4, "beta": 0.01}, 2.0)
    assert math.isclose(p, 1e-6, rel_tol=1e-3)     # suelo beta·lambda
    p1 = C.prob_hora({"canales": 1, "lam": 1e-4, "exposicion_h": 0.5},
                     2.0)
    assert math.isclose(p1, (1 - math.exp(-0.5e-4)) / 2.0)


def test_do178c():
    assert C.DO178C["A"][:2] == (71, 30)
    assert [C.DO178C[n][0] for n in "ABCDE"] == [71, 69, 62, 26, 0]


def test_laboratorio():
    lab = cargar("laboratorios/03_asignar_dal.py", "lab03")
    r = lab.ejecutar()
    assert r["fdal"]["Control de cabeceo"] == "A"
    assert r["fdal"]["Registrador de datos"] == "E"
    assert len(r["no_cumplen"]) == 2
    r12 = lab.ejecutar(t_reaccion=12)
    assert r12["fdal"]["Aumento de cabeceo"] == "A"
    assert len(r12["no_cumplen"]) == 3
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap03.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["do_A"] == "71" and d["lab_alt_dis_ok"] == "sí"
    assert all(isinstance(v, str) for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap03.py", "ej03")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    d = a[0]["datos"]
    assert d["clase"] == C.clasificar(d["efectos"])


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap03.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap03.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

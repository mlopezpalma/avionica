"""Pruebas del capítulo 1: biblioteca, laboratorio, cálculos y ejercicios."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import arquitectura as A  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pot  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_formato():
    assert es(2777.78, 0) == "2778"
    assert es(12500, 0) == "12 500"
    assert es(-0.5, 1) == "−0,5"
    assert pot(1e-9) == "10⁻⁹"
    assert pot(2.0e-8) == "2 × 10⁻⁸"
    assert pot(7.5e7) == "7,5 × 10⁷"


def test_capacidad_429():
    # 36 tiempos de bit por palabra: 32 de datos y 4 de hueco
    assert math.isclose(A.palabras_max(A.A429_ALTA), 100_000 / 36)
    assert math.isclose(A.palabras_max(A.A429_BAJA), 12_500 / 36)
    assert A.buses_emisor(20) == 1 and A.buses_emisor(21) == 2


def test_malla():
    assert A.malla_429(2) == 2           # dos pares: uno por sentido
    assert A.malla_429(21) == 21         # 20 receptores caben en un par
    assert A.malla_429(22) == 44
    assert A.enlaces_afdx(10) == 20


def test_objetivo_amc():
    # 10⁻⁶ × 10 % / 100 condiciones = 10⁻⁹
    assert math.isclose(1e-6 * 0.10 / 100, S.OBJETIVOS["catastrófica"][0])
    assert [v[1] for v in S.OBJETIVOS.values()] == list("EDCBA")


def test_redundancia():
    lam, t = 1e-4, 2.0
    p1 = S.p_perdida(lam, t, 1)
    p2 = S.p_perdida(lam, t, 2)
    assert math.isclose(p2, p1 ** 2)
    # con causa común, el suelo es beta·lam·t aunque haya muchos canales
    p5 = S.p_perdida(lam, t, 5, beta=0.01)
    assert math.isclose(p5, 0.01 * lam * t, rel_tol=1e-3)


def test_laboratorio():
    lab = cargar("laboratorios/01_arquitectura.py", "lab01")
    r = lab.ejecutar()
    fe = r["federada"]
    assert fe["todos_caben"]
    assert all(f["carga"] <= r["margen"] for f in fe["filas"])
    irs = next(f for f in fe["filas"] if f["equipo"] == "IRS")
    assert irs["velocidad"] == A.A429_ALTA
    assert r["modular"]["enlaces"] == 2 * len(A.cargar_cabina()["equipos"])
    # el laboratorio es determinista
    assert lab.ejecutar() == r


def test_cabina_coherente():
    cab = A.cargar_cabina()
    equipos = set(cab["equipos"])
    for e in cab["emisores"]:
        assert e["equipo"] in equipos
        assert set(e["receptores"]) <= equipos
        assert e["equipo"] not in e["receptores"]


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap01.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["a429_alta_pal"] == "2778 palabras/s"
    assert d["amc_cat"] == "10⁻⁹ por hora de vuelo"
    assert all(isinstance(v, str) and "." not in v.replace("A.", "")
               for k, v in d.items() if k != "e8_cambian")


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap01.py", "ej01")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b                      # mismo estudiante, mismos datos
    assert a != c                      # otro estudiante, otros datos
    for e in a:
        assert e["enunciado"] and e["solucion"]
    w = a[0]["datos"]["w"]
    assert math.isclose(a[0]["datos"]["ca"], w / A.palabras_max(A.A429_ALTA))


def test_diagnostico():
    dg = cargar("ia/diagnostico.py", "diag")
    d = dg.cargar(1)
    assert 8 <= len(d["preguntas"]) <= 12
    bien = ["ABCD"[q["clave"]] for q in d["preguntas"]]
    assert dg.corregir(1, bien)["itinerario"] == "ampliacion"
    assert dg.corregir(1, ["-"] * len(bien))["itinerario"] == "refuerzo"
    ids = [q["id"] for q in d["preguntas"]]
    assert len(ids) == len(set(ids))


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap01.json").read_text())
    assert len(err["errores"]) >= 5
    with open(RAIZ / "ia/tarjetas/cap01.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert len(filas) >= 10 and all(len(x) == 3 for x in filas)

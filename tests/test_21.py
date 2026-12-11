"""Pruebas del capítulo 21: MAVLink, dron, laboratorio, cálculos,
ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import dron as D  # noqa: E402
from avionica import mavlink as M  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_crc_extra_conocidos():
    # valores publicados en common.xml / pymavlink
    assert M.crc_extra("HEARTBEAT") == 50
    assert M.crc_extra("ATTITUDE") == 39
    assert M.crc_extra("GLOBAL_POSITION_INT") == 104
    assert M.longitud("HEARTBEAT") == 9
    assert M.longitud("GLOBAL_POSITION_INT") == 28


def test_x25_vector():
    # CRC-16/MCRF4XX de «123456789» = 0x6F91
    assert M.x25(b"123456789") == 0x6F91


def test_ida_y_vuelta_y_corrupcion():
    v = {"time_boot_ms": 1234, "lat": 415000000, "lon": 20000000,
         "alt": 100000, "relative_alt": 60000, "vx": -5, "vy": 600,
         "vz": 0, "hdg": 9000}
    tr = M.empaquetar("GLOBAL_POSITION_INT", v, seq=7)
    assert tr[0] == 0xFD
    nombre, w = M.desempaquetar(tr)
    assert nombre == "GLOBAL_POSITION_INT" and w == v
    mala = bytearray(tr)
    mala[12] ^= 0x01
    with pytest.raises(ValueError):
        M.desempaquetar(bytes(mala))


def test_truncado_de_ceros():
    tr = M.empaquetar("HEARTBEAT", {"type": 2})
    assert tr[1] < M.longitud("HEARTBEAT")     # carga truncada
    assert M.desempaquetar(tr)[1]["type"] == 2


def test_potencia_rankine_froude():
    a = D.area_rotores(4, 0.38)
    p1 = D.potencia_estacionario(4.5, a, ISA.RHO0, 1.0, 1.0)
    t = 4.5 * ISA.G0
    assert math.isclose(p1, t ** 1.5 / math.sqrt(2 * ISA.RHO0 * a))
    # la potencia va como 1/√ρ
    p2 = D.potencia_estacionario(4.5, a, ISA.RHO0 / 4, 1.0, 1.0)
    assert math.isclose(p2 / p1, 2.0)


def test_cpa():
    t, d = D.cpa([1000, 0, 0], [-50, 0, 0])
    assert math.isclose(t, 20) and math.isclose(d, 0, abs_tol=1e-9)
    t, d = D.cpa([1000, 0, 0], [50, 0, 0])        # se alejan
    assert t == 0 and math.isclose(d, 1000)


def test_laboratorio():
    lab = cargar("laboratorios/21_mision.py", "lab21")
    r = lab.ejecutar()
    assert r["sucesos"][-1][1] == "en tierra"
    assert sum(s.startswith("punto") for _, s in r["sucesos"]) == 7
    assert r["energia_Wh"] < r["energia_util_Wh"]
    assert r["telemetria"]["error_max_m"] < 0.006   # 1e-7 grados
    s = lab.ejecutar(perdida_enlace=(90.0, 130.0))
    assert any("enlace perdido" in x for _, x in s["sucesos"])
    assert lab.ejecutar() == r                       # determinista
    b = lab.ejecutar(bateria_wh=30)
    assert any("batería" in x for _, x in b["sucesos"])


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap21.py"],
                       cwd=RAIZ, capture_output=True, text=True,
                       check=True)
    d = json.loads(r.stdout)
    assert d["hb_trama"] == "21 bytes" and d["hb_crc"] == "50"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap21.py", "ej21")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]


def test_diagnostico_parte6():
    dg = cargar("ia/diagnostico.py", "diag")
    d = dg.cargar(6)
    assert 8 <= len(d["preguntas"]) <= 12
    bien = ["ABCD"[q["clave"]] for q in d["preguntas"]]
    assert dg.corregir(6, bien)["itinerario"] == "ampliacion"
    assert dg.corregir(6, ["-"] * len(bien))["itinerario"] == "refuerzo"


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap21.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap21.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)

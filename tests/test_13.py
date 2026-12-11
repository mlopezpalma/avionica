"""Pruebas del capítulo 13: ARINC 429, MIL-STD-1553, CAN y laboratorio."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import a429  # noqa: E402
from avionica import can  # noqa: E402
from avionica import m1553 as M  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_etiqueta_y_paridad():
    w = a429.codificar_bnr(12000, "203", 131072, 17)
    assert w & 0xFF == 0b11000001          # 203 octal = 10000011, invertida
    assert bin(w).count("1") % 2 == 1        # paridad impar
    c = a429.campos(w)
    assert c["etiqueta"] == "203" and c["ssm"] == 0b11 and c["paridad_ok"]
    assert not a429.campos(w ^ 1 << 15)["paridad_ok"]
    assert a429.campos(w ^ 0b11 << 15)["paridad_ok"]   # doble: no se ve


def test_bnr_ida_y_vuelta():
    for rango, bits in ((180, 12), (1024, 14), (131072, 17)):
        lsb = a429.resolucion(rango, bits)
        for v in (0, lsb, -lsb, 0.3 * rango, -0.71 * rango):
            w = a429.codificar_bnr(v, "221", rango, bits)
            assert abs(a429.decodificar_bnr(w, rango, bits) - v) <= lsb / 2
    # satura en el fondo de escala en lugar de dar la vuelta
    w = a429.codificar_bnr(5000, "221", 180, 12)
    assert a429.decodificar_bnr(w, 180, 12) > 179


def test_bcd():
    w = a429.codificar_bcd(1013.2, "235", 0.1)
    assert math.isclose(a429.decodificar_bcd(w, 0.1), 1013.2)
    w = a429.codificar_bcd(-25.5, "235", 0.1)
    assert math.isclose(a429.decodificar_bcd(w, 0.1), -25.5)


def test_senal_y_demodulacion():
    pal = [a429.codificar_bnr(x, "206", 1024, 14) for x in (100, 250.5)]
    _, v = a429.senal(pal)
    assert [w for w, n in a429.demodular(v)] == pal


def test_1553():
    assert math.isclose(M.mensaje(4), 6 * 20e-6 + 12e-6 + 4e-6)
    assert math.isclose(M.mensaje(32, "RT-RT"),
                        36 * 20e-6 + 2 * 12e-6 + 4e-6)
    assert M.palabras_mensaje(70) == [32, 32, 6]


def test_can():
    assert can.bits_trama(8, 11) == 135      # valor clásico del peor caso
    assert can.bits_trama(8, 29) == 160
    assert can.bits_trama(8, 11, peor=False) == 111
    mens = [(8, 0.01), (8, 0.02)]
    r1 = can.respuesta(mens, 1, 500e3)
    assert r1 >= 2 * can.tiempo_trama(8, 500e3)


def test_laboratorio():
    lab = cargar("laboratorios/13_a429.py", "lab13")
    r = lab.ejecutar()
    assert r["palabras"] == r["recibidas"] == r["iguales"] == 76
    tipos = sorted(f["alarma"] for f in r["alarmas"])
    assert tipos == ["paridad", "salto de ángulo de ataque"]
    assert lab.ejecutar() == r                    # determinista
    sin = lab.ejecutar(fallos=False)
    assert not sin["alarmas"]
    # la captura sintética se decodifica igual
    pal = [w for _, _, w in lab.trafico(json.loads(lab.DATOS.read_text(
        encoding="utf-8")))[:8]]
    assert [w for w, _ in lab.leer_captura()] == pal


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap13.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["alt_hex"] == "E17700C1"
    assert d["can29_8"] == "160 bits"
    assert all(isinstance(v, str) for v in d.values())
    assert not any("." in v for k, v in d.items()
                   if not k.endswith(("hex", "campo", "c2", "bits")))


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap13.py", "ej13")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    w, d = a[0]["datos"]["w"], a[0]["datos"]
    assert abs(a429.decodificar_bnr(w, d["rango"], d["bits"])
               - d["valor"]) < 1e-9


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap13.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap13.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
    dg = cargar("ia/diagnostico.py", "diag")
    assert 8 <= len(dg.cargar(4)["preguntas"]) <= 12

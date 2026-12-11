"""Laboratorio 20: detectar excedencias en un registro de vuelo.

Registro INVENTADO de una aproximación a 8 Hz (datos/vuelo_didactico_20
.csv, generado por avionica/datos_vuelo.py con semilla fija). Reglas
inspiradas en los criterios de aproximación estabilizada de la Flight
Safety Foundation (por debajo de 1000 ft: velocidad entre VREF y
VREF + 20 kt, descenso no mayor de 1000 ft/min); el umbral de toma dura
(1,8 g) es inventado. Mide qué detecta cada regla con y sin
persistencia, cuántas falsas alarmas da el ruido y qué pico de
aceleración ve un registro según su frecuencia de muestreo.

Uso: python laboratorios/20_excedencias.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import datos_vuelo as F  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
CSV = RAIZ / "datos" / "vuelo_didactico_20.csv"
COLUMNAS = ["t", "alt_ft", "ias_kt", "vs_fpm", "nz_g"]

REGLAS = [  # nombre, columna, umbral, sentido, solo bajo 1000 ft
    ("velocidad alta", "ias_kt", F.VREF + 20, ">", True),
    ("velocidad baja", "ias_kt", F.VREF, "<", True),
    ("descenso fuerte", "vs_fpm", -1000.0, "<", True),
    ("toma dura", "nz_g", 1.8, ">", False),
]


def escribir_csv(reg, ruta=CSV):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNAS)
        for fila in zip(*(reg[c] for c in COLUMNAS)):
            w.writerow([f"{v:.3f}" for v in fila])


def leer_csv(ruta=CSV):
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    return {c: np.array([float(x[c]) for x in filas]) for c in COLUMNAS}


def detectar(reg, persistencia=2.0, techo=1000.0, reglas=REGLAS):
    """Aplica cada regla; devuelve los sucesos detectados.

    Las reglas de aproximación valen en el aire y bajo el techo; la de
    toma dura, en todo el registro.
    """
    bajo = (reg["alt_ft"] < techo) & (reg["alt_ft"] > 0)
    out = []
    for nombre, col, umbral, sentido, solo_bajo in reglas:
        ev = F.excedencias(reg["t"], reg[col], umbral, persistencia,
                           sentido, bajo if solo_bajo else None)
        for e in ev:
            i = e["i"]
            out.append({"regla": nombre, "inicio": e["inicio"],
                        "duracion": e["duracion"], "pico": e["pico"],
                        "altura": float(reg["alt_ft"][i])})
    return out


def falsas_alarmas(margen=240.0, sigma=100.0, fs=F.FS, horas=20,
                   ks=(1, 2, 3, 4, 16), semilla=7):
    """Alarmas por hora de ruido puro: teoría frente a simulación."""
    rng = np.random.default_rng(semilla)
    n = int(horas * 3600 * fs)
    ruido = rng.normal(0, sigma, n)
    t = np.arange(n) / fs
    out = []
    for k in ks:
        sim = len(F.excedencias(t, ruido, margen, k / fs, ">")) / horas
        out.append({"k": k, "persistencia_s": k / fs,
                    "teoria": F.falsas_alarmas_hora(margen, sigma,
                                                    fs, k),
                    "simulacion": sim})
    return out


def picos(amplitud=0.9, ancho=0.12, frecuencias=(4, 8, 16, 32),
          fases=64):
    """Pico de un pulso de toma visto con distintas frecuencias."""
    out = []
    for fs in frecuencias:
        v = [1 + F.pico_muestreado(0.0, ancho, amplitud, fs,
                                   f / fases / fs)
             for f in range(fases)]
        out.append({"fs": fs, "min": min(v), "max": max(v)})
    return out


def ejecutar(persistencia=2.0, techo=1000.0, semilla=2020):
    reg = F.registro_didactico(semilla)
    con = detectar(reg, persistencia, techo)
    sin = detectar(reg, 0.0, techo)
    return {"descripcion": "Registro inventado; umbral de toma dura "
                           "inventado; reglas según FSF ALAR 7.1",
            "persistencia": persistencia, "techo_ft": techo,
            "vref": F.VREF, "fs": F.FS, "t_toma": reg["t_toma"],
            "nz_max_registrado": float(reg["nz_g"].max()),
            "con_persistencia": con, "sin_persistencia": sin,
            "falsas_alarmas": falsas_alarmas(), "picos": picos()}


def informe(r):
    print(f"Persistencia {r['persistencia']:.1f} s, reglas bajo "
          f"{r['techo_ft']:.0f} ft, VREF {r['vref']:.0f} kt")
    print(f"{'regla':16}{'inicio s':>9}{'dur. s':>8}{'pico':>9}"
          f"{'alt. ft':>9}")
    for e in r["con_persistencia"]:
        print(f"{e['regla']:16}{e['inicio']:9.1f}{e['duracion']:8.2f}"
              f"{e['pico']:9.1f}{e['altura']:9.0f}")
    print(f"Sin persistencia: {len(r['sin_persistencia'])} sucesos")
    print(f"nz máximo registrado: {r['nz_max_registrado']:.2f} g")
    for a in r["falsas_alarmas"]:
        print(f"k={a['k']:2d}  teoría {a['teoria']:9.2f}/h  "
              f"simulación {a['simulacion']:9.2f}/h")
    for p in r["picos"]:
        print(f"{p['fs']:3d} Hz: pico visto entre {p['min']:.2f} y "
              f"{p['max']:.2f} g")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    escribir_csv(F.registro_didactico())
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "20_excedencias.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

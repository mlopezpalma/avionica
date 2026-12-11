"""Laboratorio 24: el ADC de un dron, de los requisitos a la prueba.

1) Ejecuta las pruebas basadas en requisitos (proyecto24/pruebas_adc.py)
   y construye la matriz de trazabilidad: requisitos sin prueba,
   pruebas sin requisito, código sin requisito.
2) Vuela un registro simulado a 50 Hz con un bloqueo del pitot a los
   70 s, de dos tipos: toma bloqueada con el drenaje libre (la presión
   de impacto se escapa a la estática) y toma y drenaje bloqueados con
   el dron subiendo (el pitot se comporta como un altímetro). Mide
   cuánto tarda el monitor en invalidar la velocidad.
Requisitos, dron y registro inventados.

Uso: python laboratorios/24_adc.py
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import adc_dron as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402
from avionica import trazabilidad as T  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"


def cargar_pruebas():
    spec = importlib.util.spec_from_file_location(
        "pruebas_adc", RAIZ / "proyecto24" / "pruebas_adc.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.PRUEBAS


def trazar():
    reqs = T.leer_requisitos(RAIZ / "datos/proyecto24/requisitos.json")
    pr = T.ejecutar_pruebas(cargar_pruebas())
    return T.matriz(reqs, T.leer_codigo(A), pr)


def volar(tipo, t_bloqueo=70.0, dur=120.0, hz=50, semilla=24,
          viento_max=A.VIENTO_MAX):
    """Registro simulado. tipo: 'drenaje' o 'total'."""
    rng = np.random.default_rng(semilla)
    dt = 1 / hz
    t = np.arange(0, dur, dt)
    v_aire = 22.0                                   # TAS, m/s
    viento = 6.0 * np.cos(2 * np.pi * t / 60)       # componente, m/s
    sube = (t > t_bloqueo) & (tipo == "total")
    h = 100 + np.where(sube, 3.0 * (t - t_bloqueo), 0.0)
    h = np.minimum(h, 400)
    p = np.array([ISA.presion(x) for x in h])
    tk = np.array([ISA.temperatura(x) for x in h])
    m = v_aire / np.sqrt(ISA.GAMMA * ISA.R * tk)
    qc = np.array([A.qc_de_mach(a, b) for a, b in zip(m, p)])
    k0 = int(t_bloqueo * hz)
    if tipo == "drenaje":                           # se vacía (τ = 3 s)
        qc[k0:] = qc[k0] * np.exp(-(t[k0:] - t_bloqueo) / 3.0)
    elif tipo == "total":                           # p total congelada
        pt = qc[k0] + p[k0]
        qc[k0:] = pt - p[k0:]
    qc = qc + rng.normal(0, 5.0, t.size)
    gs = v_aire - viento + rng.normal(0, 0.3, t.size)
    mon = A.Monitor(viento_max)
    v_tas, ok = [], []
    for k in range(t.size):
        v = A.tas(qc[k], p[k], tk[k])
        v_tas.append(v)
        ok.append(mon.paso(t[k], v, gs[k]) and A.valido(p[k], qc[k]))
    ok = np.array(ok)
    inv = t[~ok]
    t_inv = float(inv[0]) if inv.size else math.inf
    return {"t": t, "tas": np.array(v_tas), "gs": gs, "h": h, "ok": ok,
            "t_invalida": t_inv, "latencia": t_inv - t_bloqueo,
            "tas_max": float(np.max(v_tas)),
            "tas_100": float(np.interp(t_bloqueo + 30, t, v_tas))}


def ejecutar(viento_max=A.VIENTO_MAX):
    m = trazar()
    vuelos = {}
    for tipo in ("ninguno", "drenaje", "total"):
        v = volar(tipo, viento_max=viento_max)
        vuelos[tipo] = {k: (None if math.isinf(v[k]) else v[k])
                        for k in ("t_invalida", "latencia", "tas_max",
                                  "tas_100")}
    return {"trazabilidad": m, "vuelos": vuelos}


def informe(r):
    m = r["trazabilidad"]
    print(f"{'requisito':10} {'método':9} {'pruebas':>7}  resultado")
    for f in m["filas"]:
        res = "—" if not f["resultado"] else (
            "pasa" if all(x == "pasa" for x in f["resultado"])
            else "FALLA")
        print(f"{f['id']:10} {f['metodo']:9} {len(f['pruebas']):7d}  "
              f"{res}")
    for k in ("req_sin_prueba", "req_sin_codigo", "pruebas_sin_req",
              "codigo_sin_req", "fallos"):
        print(f"{k}: {', '.join(m[k]) or '—'}")
    for k, v in r["vuelos"].items():
        if v["t_invalida"] is None:
            print(f"bloqueo {k}: la velocidad sigue válida")
        else:
            print(f"bloqueo {k}: inválida a los {v['t_invalida']:.2f} s"
                  f" (latencia {v['latencia']:.2f} s)")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "24_adc.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

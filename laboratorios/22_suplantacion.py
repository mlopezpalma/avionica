"""Laboratorio 22: dos detectores de suplantación.

A) ADS-B: cuatro receptores en tierra miden la diferencia de tiempo de
llegada (TDOA) de cada mensaje y la comparan con la que tendría si el
emisor estuviera donde dice estar. Un avión real pasa la prueba; un
fantasma emitido desde tierra, no.
B) GNSS: un suplantador arrastra la posición poco a poco; la prueba
compara GNSS con una inercial que vuela sola desde el último dato
fiable. Se mide cuándo se detecta según la calidad de la inercial.
Escenario y parámetros inventados (datos/suplantacion.json).

Uso: python laboratorios/22_suplantacion.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import ciber as C  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"


def pista(tr, t):
    v = np.asarray(tr["vel_ms"], float)
    return np.asarray(tr["inicio_m"], float) + v * t


def adsb(d, semilla=22):
    """Estadístico χ² de cada mensaje del avión real y del fantasma."""
    rng = np.random.default_rng(semilla)
    rx = np.asarray(d["receptores_m"], float)
    sig = d["sigma_t_ns"] * 1e-9
    umbral = chi2.ppf(1 - d["prob_falsa_alarma"], len(rx) - 1)
    out = {"umbral": float(umbral)}
    for nombre in ("real", "fantasma"):
        tr = d[nombre]
        chis = []
        for t in np.arange(0, d["duracion_s"], 0.5):   # 2 posiciones/s
            declarada = pista(tr, t)
            emisor = tr.get("emisor_m", declarada)
            ruido = rng.normal(0, sig, len(rx) - 1)
            medida = C.tdoa(emisor, rx) + ruido
            chis.append(C.residuo_tdoa(declarada, medida, rx, sig))
        chis = np.array(chis)
        out[nombre] = {"mensajes": int(chis.size),
                       "mediana_chi2": float(np.median(chis)),
                       "rechazados": int((chis > umbral).sum()),
                       "chi2": chis.round(3).tolist()}
    return out


def gnss(g):
    """Tiempo de detección de la deriva según la clase de inercial."""
    out = {}
    for clase, sb in g["sigma_b_ms2"].items():
        filas = []
        for a in g["a_suplantador_ms2"]:
            mc = C.montecarlo_deteccion(a, sb, g["sigma_g_m"], g["k"],
                                        t_max=g["t_max_s"])
            filas.append({"a": a,
                          "t_teorico": C.t_deteccion(
                              a, sb, g["sigma_g_m"], g["k"]),
                          "fraccion": mc["fraccion"],
                          "mediana_s": mc["mediana_s"],
                          "deriva_m": C.deriva(a, min(mc["mediana_s"],
                                                      g["t_max_s"]))})
        out[clase] = {"sigma_b": sb, "a_limite": g["k"] * sb,
                      "filas": filas}
    falsas = C.montecarlo_deteccion(0.0, g["sigma_b_ms2"]["navegacion"],
                                    g["sigma_g_m"], g["k"],
                                    t_max=g["t_max_s"])
    out["falsas_alarmas"] = falsas["fraccion"]
    return out


def ejecutar(**cambios):
    d = json.loads((RAIZ / "datos" / "suplantacion.json")
                   .read_text(encoding="utf-8"))
    d.update(cambios)
    return {"adsb": adsb(d), "gnss": gnss(d["gnss"])}


def informe(r):
    a = r["adsb"]
    print(f"ADS-B: umbral χ² {a['umbral']:.2f}")
    for k in ("real", "fantasma"):
        x = a[k]
        print(f"  {k:9} mediana {x['mediana_chi2']:12.1f}  rechazados "
              f"{x['rechazados']}/{x['mensajes']}")
    print("GNSS: a (m/s²)  clase        detectado  mediana (s)")
    for clase, v in r["gnss"].items():
        if clase == "falsas_alarmas":
            continue
        for f in v["filas"]:
            print(f"  {f['a']:9.4f}  {clase:11} {f['fraccion']:9.1%}"
                  f"  {f['mediana_s']:9.0f}")
    print(f"falsas alarmas: {r['gnss']['falsas_alarmas']:.2%}")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "22_suplantacion.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1).replace(
            "Infinity", "null"), encoding="utf-8")

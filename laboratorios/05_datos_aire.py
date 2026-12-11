"""Laboratorio 5: un computador de datos de aire y sus fallos.

Lee un registro de presiones de un ascenso
(datos/vuelo_05_presiones.csv,
INVENTADO: perfil de un bimotor de transporte en ISA+10 generado con
la atmósfera estándar y un poco de ruido de sensor) y calcula lo que
calcularía un ADC: altitud de presión, CAS, Mach, TAS y temperatura
estática. Después simula tres fallos sobre los mismos datos:
  pitot   toma y drenaje del pitot obstruidos desde t = 200 s
  estatica tomas estáticas casi tapadas desde el despegue: la presión
           de dentro sigue a la de fuera con retraso (constante tau)
  hielo   pitot obstruido por hielo en crucero (drenaje abierto)

Uso: python laboratorios/05_datos_aire.py [--regenerar]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as A  # noqa: E402
from avionica import datos_aire as D  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
DATOS = REPO / "datos" / "vuelo_05_presiones.csv"
RESULTADOS = REPO / "resultados"
DT_ISA = 10.0                         # K: el día del vuelo es ISA+10
T_PITOT, T_HIELO = 200, (1500, 1560)  # s


def perfil(t):
    """Altitud de presión (m) del vuelo inventado."""
    ft = np.interp(t, [0, 300, 1300, 1800], [0, 10000, 35000, 35000])
    return ft * D.FT


def sintetizar(semilla=5):
    rng = np.random.default_rng(semilla)
    t = np.arange(0, 1800, 1.0)
    h = perfil(t)
    filas = []
    for ti, hi in zip(t, h):
        ps = A.presion(hi)
        cas = (250 if hi < 10000 * D.FT else 300) * D.KT
        m = D.mach_desde_presiones(D.qc_desde_cas(cas), ps)
        if m > 0.78:                  # por encima del cruce, Mach fijo
            m = 0.78
        qc = D.qc_desde_mach(m, ps)
        sat = A.temperatura(hi, DT_ISA)
        tat = sat * (1 + D.K * m ** 2)
        filas.append([ti, ps + qc + 5 * rng.standard_normal(),
                      ps + 5 * rng.standard_normal(),
                      tat + 0.2 * rng.standard_normal(), hi,
                      D.cas_desde_qc(qc), m, D.tas(m, sat)])
    cab = "t,pt,ps,tat,h_ref,cas_ref,mach_ref,tas_ref"
    np.savetxt(DATOS, np.array(filas), delimiter=",", header=cab,
               comments="", fmt=["%.0f"] + ["%.2f"] * 3 + ["%.4f"] * 4)


def cargar(ruta=DATOS):
    d = np.genfromtxt(ruta, delimiter=",", names=True)
    return {k: d[k] for k in d.dtype.names}


def con_fallo(d, fallo, frac_hielo=0.1, tau=120.0):
    """Copia de pt y ps tal como las ve el ADC con un fallo."""
    pt, ps = d["pt"].copy(), d["ps"].copy()
    t = d["t"]
    if fallo == "pitot":              # aire atrapado: pt congelada
        i = int(np.searchsorted(t, T_PITOT))
        pt[i:] = pt[i]
    elif fallo == "estatica":         # fuga pequeña: primer orden
        for k in range(1, ps.size):
            ps[k] = ps[k - 1] + (d["ps"][k] - ps[k - 1]) / tau
    elif fallo == "hielo":            # el hielo tapa la toma y el
        m = (t >= T_HIELO[0]) & (t < T_HIELO[1])   # drenaje purga pt
        pt[m] = ps[m] + frac_hielo * (pt[m] - ps[m])
    return pt, ps


def procesar(d, fallo=None, frac_hielo=0.1, tau=120.0):
    pt, ps = con_fallo(d, fallo, frac_hielo, tau)
    sal = [D.adc(a, b, c) for a, b, c in zip(pt, ps, d["tat"])]
    return {k: np.array([s[k] for s in sal]) for k in sal[0]}


def series(fallo=None, ruta=DATOS):
    """Series completas (para las figuras)."""
    d = cargar(ruta)
    return d, procesar(d, fallo)


def resumen(d, s, instantes=(0, 150, 300, 900, 1400, 1530)):
    filas = []
    for ti in instantes:
        i = int(np.searchsorted(d["t"], ti))
        filas.append({"t": ti,
                      "h_ft": float(s["h_presion"][i] / D.FT),
                      "cas_kt": float(s["cas"][i] / D.KT),
                      "mach": float(s["mach"][i]),
                      "tas_kt": float(s["tas"][i] / D.KT),
                      "sat_c": float(s["sat"][i] - 273.15)})
    return filas


def ejecutar(frac_hielo=0.1, tau=120.0, ruta=DATOS):
    d = cargar(ruta)
    bien = procesar(d)
    out = {"muestras": int(d["t"].size), "dt_isa": DT_ISA,
           "frac_hielo": frac_hielo, "tau_estatica": tau,
           "err_max": {
               "h_m": float(np.max(np.abs(bien["h_presion"]
                                          - d["h_ref"]))),
               "cas_kt": float(np.max(np.abs(bien["cas"]
                                             - d["cas_ref"])) / D.KT),
               "mach": float(np.max(np.abs(bien["mach"][60:]
                                           - d["mach_ref"][60:]))),
               "tas_kt": float(np.max(np.abs(bien["tas"]
                                             - d["tas_ref"])) / D.KT)},
           "normal": resumen(d, bien)}
    for f in ("pitot", "estatica", "hielo"):
        out[f] = resumen(d, procesar(d, f, frac_hielo, tau))
    return out


def informe(r):
    print(f"{'caso':9}{'t (s)':>6}{'h (ft)':>8}{'CAS (kt)':>9}"
          f"{'Mach':>6}{'TAS (kt)':>9}")
    for caso in ("normal", "pitot", "estatica", "hielo"):
        for f in r[caso]:
            print(f"{caso:9}{f['t']:6d}{f['h_ft']:8.0f}"
                  f"{f['cas_kt']:9.1f}"
                  f"{f['mach']:6.3f}{f['tas_kt']:9.1f}")
    e = r["err_max"]
    print(f"error máximo sin fallos: {e['h_m']:.1f} m, "
          f"{e['cas_kt']:.2f} kt, Mach {e['mach']:.4f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--regenerar", action="store_true")
    a = ap.parse_args()
    if a.regenerar or not DATOS.exists():
        sintetizar()
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "05_datos_aire.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

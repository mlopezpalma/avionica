"""Laboratorio 7: un receptor VOR, un ILS y un DME en Python.

Todo es sintético (no hace falta equipo): la envolvente de un VOR
convencional se genera con ruido y, si se pide, con el reflejo de un
obstáculo; el receptor la demodula y da el azimut. Después se calcula
la DDM del ILS a lo largo de una aproximación y la distancia oblicua
del DME. Las pistas, alturas y reflejos son inventados.

Uso: python laboratorios/07_vor_ils.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import radionav as R  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
AZIMUTS = list(range(0, 360, 15))


def vor_ruido(snr_db, dur):
    """Error RMS y máximo del azimut con ruido, en 24 azimuts."""
    err = []
    for k, az in enumerate(AZIMUTS):
        t, x = R.vor_senal(az, snr_db=snr_db, dur=dur, semilla=k)
        err.append(R.error_angular(R.vor_demodular(t, x), az))
    err = np.array(err)
    return {"rms": float(np.sqrt(np.mean(err ** 2))),
            "max": float(np.max(np.abs(err)))}


def vor_reflejo(amp, az_obst, dur):
    """Error del azimut en cada radial con un obstáculo que refleja."""
    err = []
    for az in AZIMUTS:
        t, x = R.vor_senal(az, snr_db=60, dur=dur,
                           reflejo=(amp, az_obst))
        err.append(R.error_angular(R.vor_demodular(t, x), az))
    return [float(e) for e in err]


def ils(l_pista, d_ant_loc, y, dh, distancias_nm):
    """DDM y puntos de escala en una aproximación con desvíos fijos.

    y: desvío lateral (m); dh: altura sobre la senda (m).
    """
    filas = []
    for dnm in distancias_nm:
        d = dnm * R.MILLA                       # al umbral
        x_ant = d + l_pista + d_ant_loc
        ddm_l = R.loc_ddm(y, x_ant, l_pista + d_ant_loc)
        ddm_g = R.gp_ddm(R.gp_altura(d) + dh, d)
        filas.append({
            "nm": dnm,
            "loc_ddm": ddm_l, "loc_puntos": R.puntos(ddm_l, 0.155 / 2),
            "gp_ddm": ddm_g, "gp_puntos": R.puntos(ddm_g, R.DDM_GP),
            "loc_semi_m": R.anchura_loc(x_ant, l_pista + d_ant_loc),
            "gp_altura_m": R.gp_altura(d)})
    return filas


def dme(altura_ft, distancias_nm):
    """Oblicua, tiempo medido y horizontal recuperada."""
    h = altura_ft * R.PIE
    filas = []
    for dnm in distancias_nm:
        obl = np.hypot(dnm * R.MILLA, h)
        tt = R.dme_tiempo(obl)
        filas.append({"nm": dnm, "oblicua_nm": obl / R.MILLA,
                      "tiempo_us": tt * 1e6,
                      "error_nm": (obl - dnm * R.MILLA) / R.MILLA})
    return filas


def ejecutar(snr_db=10.0, dur=0.5, reflejo=0.1, az_obst=200.0,
             l_pista=3000.0, d_ant_loc=300.0, y=50.0, dh=15.0):
    return {
        "snr_db": snr_db, "dur_s": dur,
        "vor": vor_ruido(snr_db, dur),
        "vor_snr": {s: vor_ruido(s, dur) for s in (-5, 0, 10, 20)},
        "reflejo": {"amp": reflejo, "az_obst": az_obst,
                    "azimuts": AZIMUTS,
                    "error": vor_reflejo(reflejo, az_obst, dur)},
        "ils": {"l_pista": l_pista, "d_ant_loc": d_ant_loc, "y": y,
                "dh": dh, "filas": ils(l_pista, d_ant_loc, y, dh,
                                       (10, 5, 2, 1))},
        "dme": dme(3000, (0.5, 1, 2, 5, 10)),
    }


def informe(r):
    print(f"VOR, SNR {r['snr_db']:.0f} dB: error RMS "
          f"{r['vor']['rms']:.2f}°, máximo {r['vor']['max']:.2f}°")
    e = np.abs(r["reflejo"]["error"])
    print(f"VOR con reflejo {r['reflejo']['amp']:.2f}: máximo "
          f"{e.max():.1f}° en el radial "
          f"{r['reflejo']['azimuts'][int(e.argmax())]}°")
    print(f"{'NM':>4}{'loc DDM':>9}{'puntos':>8}{'GP DDM':>9}"
          f"{'puntos':>8}{'semi (m)':>10}")
    for f in r["ils"]["filas"]:
        print(f"{f['nm']:4.0f}{f['loc_ddm']:9.4f}{f['loc_puntos']:8.2f}"
              f"{f['gp_ddm']:9.4f}{f['gp_puntos']:8.2f}"
              f"{f['loc_semi_m']:10.0f}")
    for f in r["dme"]:
        print(f"DME a {f['nm']:4.1f} NM: "
              f"oblicua {f['oblicua_nm']:.3f} NM,"
              f" {f['tiempo_us']:.1f} µs")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "07_vor_ils.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

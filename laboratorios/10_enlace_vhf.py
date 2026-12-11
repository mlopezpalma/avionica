"""Laboratorio 10: el enlace de voz y de datos, en números.

Cuatro partes, todas virtuales (solo NumPy):
  1. Alcance de la VHF: horizonte radioeléctrico y balance de enlace
     de una estación en tierra con aviones a varias altitudes.
  2. Canales: cuántos caben con 25 kHz y con 8,33 kHz.
  3. Dos emisoras a la vez en el mismo canal: el latido que tapa la
     voz (Tenerife, 1977), con un detector de envolvente.
  4. Retardos y tiempos de mensaje: satélite geoestacionario frente a
     órbita baja; ACARS frente a VDL modo 2.
Potencias, ganancias, figuras de ruido y desvíos de portadora son
HIPOTÉTICOS; las cifras de la banda y de los enlaces de datos están en
investigacion/fuentes-verificadas.md.

Uso: python laboratorios/10_enlace_vhf.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import comunicaciones as K  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
ACARS_BIT_S = 2400       # ACARS clásico por VHF (MSK)
VDL2_BIT_S = 31_500      # VDL modo 2 (D8PSK), tasa bruta


def alcance(altitudes_m, h_tierra_m, f_hz, pt_w, nf_db, b_hz):
    """Horizonte y SNR en el horizonte para cada altitud del avión."""
    filas = []
    for h in altitudes_m:
        d = K.horizonte_km(h, h_tierra_m)
        bal = K.balance(pt_w, d * 1000, f_hz, nf_db=nf_db, b_hz=b_hz)
        filas.append({"alt_m": h, "horizonte_km": d,
                      "fspl_db": bal["fspl_db"],
                      "pr_dbm": bal["pr_dbm"],
                      "snr_db": bal["snr_db"]})
    return filas


def latido(df_hz, a2, fs=48_000.0):
    """Dos emisoras AM con portadoras separadas df_hz: nivel del latido
    frente al tono útil (1 kHz) a la salida del detector."""
    t, env = K.envolvente_dos_portadoras(df_hz, a2=a2, fs=fs)
    f, x = K.espectro_db(env, fs)
    def nivel(f0):
        i = np.argmin(abs(f - f0))
        return float(x[max(i - 2, 0):i + 3].max())
    util = nivel(1000.0)
    i_pico = int(np.argmax(x[f > 50]) + np.sum(f <= 50))
    return {"df_hz": df_hz, "a2": a2, "pico_hz": float(f[i_pico]),
            "latido_db": nivel(df_hz) - util}


def ejecutar(altitudes_m=(300, 1500, 3000, 6000, 11000),
             h_tierra_m=20.0,
             f_hz=125e6, pt_w=25.0, nf_db=10.0, b_hz=8333.0,
             df_hz=1500.0, a2=(1.0, 0.3), mensaje_car=220,
             elev_grados=20.0, h_leo_km=800.0):
    geo = K.altura_geo_km()
    d_geo = K.distancia_satelite_km(geo, elev_grados)
    d_leo = K.distancia_satelite_km(h_leo_km, elev_grados)
    return {
        "hipotesis": {"h_tierra_m": h_tierra_m, "f_hz": f_hz,
                      "pt_w": pt_w, "nf_db": nf_db, "b_hz": b_hz,
                      "elev_grados": elev_grados, "h_leo_km": h_leo_km},
        "alcance": alcance(altitudes_m, h_tierra_m, f_hz, pt_w, nf_db,
                           b_hz),
        "canales": {"25": K.n_canales(K.SEP_25),
                    "8.33": K.n_canales(K.SEP_833)},
        "latido": [latido(df_hz, a) for a in a2],
        "satelite": {
            "geo_km": geo, "d_geo_km": d_geo, "d_leo_km": d_leo,
            # avión → satélite → estación en tierra: dos tramos
            "geo_ms": 2 * K.retardo_ms(d_geo),
            "leo_ms": 2 * K.retardo_ms(d_leo)},
        "datos": {"car": mensaje_car,
                  "acars_s": K.tiempo_mensaje_s(mensaje_car,
                                                ACARS_BIT_S),
                  "vdl2_s": K.tiempo_mensaje_s(mensaje_car,
                                               VDL2_BIT_S)},
    }


def informe(r):
    print(f"{'alt (m)':>8}{'horiz. km':>11}{'FSPL dB':>9}"
          f"{'Pr dBm':>9}{'SNR dB':>8}")
    for f in r["alcance"]:
        print(f"{f['alt_m']:8.0f}{f['horizonte_km']:11.0f}"
              f"{f['fspl_db']:9.1f}{f['pr_dbm']:9.1f}"
              f"{f['snr_db']:8.1f}")
    c = r["canales"]
    print(f"canales: {c['25']} con 25 kHz, {c['8.33']} con 8,33 kHz")
    for x in r["latido"]:
        print(f"dos emisoras (a2 = {x['a2']}): pico en "
              f"{x['pico_hz']:.0f}"
              f" Hz, latido {x['latido_db']:+.1f} dB sobre la voz")
    s, d = r["satelite"], r["datos"]
    print(f"GEO {s['geo_km']:.0f} km: {s['geo_ms']:.0f} ms; "
          f"LEO: {s['leo_ms']:.1f} ms (avión-satélite-tierra)")
    print(f"mensaje de {d['car']} caracteres: "
          f"ACARS {d['acars_s']:.2f} s,"
          f" VDL2 {d['vdl2_s'] * 1000:.0f} ms (sin cabeceras)")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "10_enlace_vhf.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

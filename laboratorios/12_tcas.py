"""Laboratorio 12: la lógica tau de TCAS II y una microrráfaga.

Tres partes, todas virtuales:
  1. Tiempos de aviso: un encuentro frontal a la altitud de cada nivel
     de sensibilidad; cuándo salta el TA y el RA antes del máximo
     acercamiento (CPA).
  2. Encuentros aleatorios (semilla fija): separación vertical en el CPA
     si los dos pilotos cumplen el RA, si ninguno responde y si uno
     sigue otra orden. Geometrías, velocidades y altitudes INVENTADAS.
  3. Factor F de cizalladura a lo largo de una microrráfaga de un
     modelo didáctico INVENTADO.
La lógica de avisos es una simplificación de la de TCAS II (ver
avionica/anticolision.py); sirve para entender, no para certificar.

Uso: python laboratorios/12_tcas.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import anticolision as K  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
ALT_NIVEL = {3: 1500, 4: 4000, 5: 8000, 6: 15000, 7: 35000}
NMAC_FT, NMAC_NM = 100.0, 500 * 0.3048 / 1852


def avisos_por_nivel(v_kt=250.0, t_cpa=90.0):
    """Encuentro frontal, misma altitud, a la altitud de cada nivel."""
    out = {}
    for sl, alt in ALT_NIVEL.items():
        a, b = K.geometria(180, v_kt, v_kt, t_cpa, alt, alt)
        r = K.encuentro(a, b, t_fin=t_cpa + 5, dt=0.25)
        out[sl] = {"alt_ft": alt, "ta_s": r["aviso_ta_s"],
                   "ra_s": r["aviso_ra_s"]}
    return out


def aleatorios(n=300, semilla=12, respuesta_s=K.RESPUESTA_S):
    """n encuentros: el mismo cruce con tres respuestas distintas."""
    rng = np.random.default_rng(semilla)
    casos = []
    for _ in range(n):
        g = dict(rumbo=float(rng.uniform(20, 180)),
                 va=float(rng.uniform(250, 480)),
                 vb=float(rng.uniform(250, 480)),
                 alt=float(rng.uniform(12000, 38000)),
                 dz=float(rng.uniform(-400, 400)),
                 vza=float(rng.choice([0, 0, 1000, -1000])),
                 fallo=float(rng.uniform(0, 0.3)))
        casos.append(g)
    res = {"cumplen": [], "ninguno": [], "uno_desciende": [], "ra": 0}
    for g in casos:
        for clave, ra_, rb_, orden in (
                ("cumplen", "cumple", "cumple", None),
                ("ninguno", "ignora", "ignora", None),
                ("uno_desciende", "ignora", "cumple", -1500.0)):
            a, b = K.geometria(g["rumbo"], g["va"], g["vb"], 90.0,
                               g["alt"], g["alt"] + g["dz"],
                               vz_a=g["vza"], fallo_nm=g["fallo"])
            a["respuesta"], b["respuesta"] = ra_, rb_
            r = K.encuentro(a, b, t_fin=100.0, dt=0.5,
                            respuesta_s=respuesta_s)
            if orden is not None and r["t_ra"] is not None:
                # «a» recibe del control una orden de descender en el
                # mismo instante del RA y la sigue en lugar del RA
                a, b = K.geometria(g["rumbo"], g["va"], g["vb"], 90.0,
                                   g["alt"], g["alt"] + g["dz"],
                                   vz_a=g["vza"], fallo_nm=g["fallo"])
                a["respuesta"], b["respuesta"] = ra_, rb_
                a["orden"] = (r["t_ra"], orden)
                r = K.encuentro(a, b, t_fin=100.0, dt=0.5,
                                respuesta_s=respuesta_s)
            res[clave].append((r["dz_cpa_ft"], r["r_cpa_nm"]))
            if clave == "cumplen" and r["t_ra"] is not None:
                res["ra"] += 1
    resumen = {"n": n, "con_ra": res["ra"]}
    for clave in ("cumplen", "ninguno", "uno_desciende"):
        dz = np.array([x[0] for x in res[clave]])
        rr = np.array([x[1] for x in res[clave]])
        resumen[clave] = {
            "dz_mediana_ft": float(np.median(dz)),
            "dz_p5_ft": float(np.percentile(dz, 5)),
            "nmac": int(np.sum((dz < NMAC_FT) & (rr < NMAC_NM))),
            "dz": dz.round(1).tolist()}
    return resumen


def uberlingen_idealizado(v_kt=480.0, alt=36000.0):
    """Cruce en ángulo recto al mismo nivel (geometría IDEALIZADA, no la
    reconstrucción del informe): «a» recibe RA de subir pero sigue una
    orden de descender; «b» recibe RA de bajar y cumple."""
    a, b = K.geometria(90, v_kt, v_kt, 90.0, alt, alt)
    base = K.encuentro(dict(a), dict(b))
    cumplen = base
    a2, b2 = dict(a), dict(b)
    a2["respuesta"], a2["orden"] = "ignora", (base["t_ra"], -1500.0)
    conflicto = K.encuentro(a2, b2)
    a3, b3 = dict(a), dict(b)
    a3["respuesta"] = b3["respuesta"] = "ignora"
    nadie = K.encuentro(a3, b3)
    return {"cumplen": cumplen, "conflicto": conflicto, "nadie": nadie}


def microrrafaga(v=75.0, wx_max=12.0, wd_max=5.0, radio_m=1500.0,
                 umbral=0.1, ancho_m=1000.0):
    """Factor F a lo largo de la aproximación (modelo INVENTADO)."""
    x = np.linspace(-6000, 6000, 2401)
    f = K.factor_f_trayectoria(x, v, wx_max, wd_max, radio_m)
    fm = K.media_movil(x, f, ancho_m)
    sobre = x[fm > umbral]
    return {"v": v, "wx_max": wx_max, "wd_max": wd_max,
            "radio_m": radio_m, "umbral": umbral, "ancho_m": ancho_m,
            "f_max": float(f.max()), "f_media_max": float(fm.max()),
            "tramo_m": float(sobre.max() - sobre.min()) if len(sobre)
            else 0.0,
            "perdida_fpm": float(K.perdida_ascenso_fpm(fm.max(), v)),
            "x": x[::40].tolist(), "f": f[::40].round(4).tolist()}


def ejecutar(n=300, respuesta_s=K.RESPUESTA_S):
    u = uberlingen_idealizado()
    for k in u:
        u[k] = {c: v for c, v in u[k].items() if c != "tray"}
    return {"niveles": avisos_por_nivel(),
            "aleatorios": aleatorios(n, respuesta_s=respuesta_s),
            "uberlingen": u, "microrrafaga": microrrafaga()}


def informe(r):
    print("nivel  alt (ft)  TA antes del CPA  RA antes del CPA")
    for sl, x in r["niveles"].items():
        print(f"{sl:5}{x['alt_ft']:10.0f}{x['ta_s']:12.1f} s"
              f"{x['ra_s']:16.1f} s")
    a = r["aleatorios"]
    print(f"{a['n']} encuentros; {a['con_ra']} con RA")
    for k in ("cumplen", "ninguno", "uno_desciende"):
        print(f"  {k:14} mediana {a[k]['dz_mediana_ft']:6.0f} ft, "
              f"p5 {a[k]['dz_p5_ft']:6.0f} ft, NMAC {a[k]['nmac']}")
    for k, v in r["uberlingen"].items():
        print(f"cruce idealizado, {k}: {v['dz_cpa_ft']:.0f} ft"
              " en el CPA")
    m = r["microrrafaga"]
    print(f"microrráfaga: F máx {m['f_max']:.3f}, media en "
          f"{m['ancho_m']:.0f} m {m['f_media_max']:.3f}; sobre "
          f"{m['umbral']}: {m['tramo_m']:.0f} m")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "12_tcas.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

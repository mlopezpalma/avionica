"""Anticolisión y alertas: lógica tau de TCAS II, encuentros,
cizalladura (factor F) y radar meteorológico. Capítulo 12.

Los umbrales por nivel de sensibilidad son los de la tabla 2-3 de la
circular FAA AC 90-120 (2024) y del folleto «Introduction to TCAS II
Version 7.1» de la FAA (ALIM). La respuesta supuesta del piloto (5 s y
0,25 g hasta 1500 ft/min) es la del mismo folleto. La lógica de este
módulo es una SIMPLIFICACIÓN didáctica: no es la de DO-185B, que
añade seguimiento, coordinación, inversión, refuerzo y muchas
comprobaciones más.

API:
  UMBRALES, nivel_sensibilidad(alt_ft, agl_ft)
  tau_s(r, rdot), tau_modificada_s(r, rdot, dmod)
  prueba_alerta(r_nm, rdot_kt, dz_ft, vz_fpm, sl, tipo)
  encuentro(a, b, ...)          simula dos aviones y la respuesta al RA
  viento_microrrafaga(x, ...)   viento de cola y vertical de un modelo
  factor_f(dwx_dt, w, v)        factor de riesgo de cizalladura
  reflectividad_dbz(r_mm_h)     Marshall-Palmer: Z = 200·R^1,6
"""
import math

import numpy as np

G = 9.80665
FT = 0.3048
NM = 1852.0
KT = NM / 3600
FPM = FT / 60

# nivel: (tau TA, tau RA, DMOD TA, DMOD RA, ZTHR TA, ZTHR RA, ALIM)
# s, s, NM, NM, ft, ft, ft. «8» es el nivel 7 por encima de 42 000 ft.
UMBRALES = {
    2: (20, None, 0.30, None, 850, None, None),
    3: (25, 15, 0.33, 0.20, 850, 600, 300),
    4: (30, 20, 0.48, 0.35, 850, 600, 300),
    5: (40, 25, 0.75, 0.55, 850, 600, 350),
    6: (45, 30, 1.00, 0.80, 850, 600, 400),
    7: (48, 35, 1.30, 1.10, 850, 700, 600),
    8: (48, 35, 1.30, 1.10, 1200, 800, 700),
}
RESPUESTA_S = 5.0            # retardo supuesto del piloto ante el RA
RESPUESTA_G = 0.25           # aceleración vertical supuesta
RESPUESTA_FPM = 1500.0       # velocidad vertical objetivo


def nivel_sensibilidad(alt_ft, agl_ft=None):
    """Nivel por altitud (los dos primeros, por radioaltímetro)."""
    agl = alt_ft if agl_ft is None else agl_ft
    if agl < 1000:
        return 2
    if agl < 2350:
        return 3
    for lim, sl in ((5000, 4), (10000, 5), (20000, 6), (42000, 7)):
        if alt_ft < lim:
            return sl
    return 8


def tau_s(r, rdot):
    """Tiempo hasta el punto de máximo acercamiento si la velocidad de
    acercamiento se mantiene: τ = −r/ṙ (inf si se alejan)."""
    return -r / rdot if rdot < 0 else math.inf


def tau_modificada_s(r, rdot, dmod):
    """Tau modificada: τ = −(r² − DMOD²)/(r·ṙ). Adelanta la alerta
    cuando el acercamiento es lento y protege un radio DMOD."""
    if r <= dmod:
        return 0.0
    if rdot >= 0:
        return math.inf
    return -(r ** 2 - dmod ** 2) / (r * rdot)


def prueba_alerta(r_nm, rdot_kt, dz_ft, vz_fpm, sl, tipo="RA"):
    """¿Se cumplen a la vez la prueba de distancia y la vertical?

    vz_fpm es la velocidad vertical relativa (d|dz|/dt negativa si se
    acercan en altura).
    """
    u = UMBRALES[sl]
    i = 0 if tipo == "TA" else 1
    tau_lim, dmod, zthr = u[0 + i], u[2 + i], u[4 + i]
    if tau_lim is None:
        return False
    t_h = tau_modificada_s(r_nm, rdot_kt / 3600, dmod)
    horizontal = t_h < tau_lim
    t_v = tau_s(abs(dz_ft), vz_fpm / 60)
    vertical = abs(dz_ft) < zthr or t_v < tau_lim
    return horizontal and vertical


def _vz_hacia(vz, objetivo, dt, a_fpm_s):
    paso = a_fpm_s * dt
    if abs(objetivo - vz) <= paso:
        return objetivo
    return vz + math.copysign(paso, objetivo - vz)


def encuentro(a, b, t_fin=120.0, dt=0.5, respuesta_s=RESPUESTA_S,
              respuesta_g=RESPUESTA_G):
    """Simula dos aviones en línea recta con su velocidad vertical.

    a y b son dict con x, y (NM), z (ft), vx, vy (kt), vz (ft/min) y:
      «respuesta»: «cumple», «ignora» u «opuesta» (hace lo contrario
      del RA); «orden»: (t, vz_obj) opcional, una orden del control
      que se sigue desde t (como la de descender en Überlingen).
    El sentido del RA: sube el que está más alto (o el «a» si
    empatan); lo comprueba el avión «a». Devuelve los tiempos de TA y
    RA, la separación en el máximo acercamiento y las trayectorias.
    """
    av = [dict(a), dict(b)]
    a_fpm_s = respuesta_g * G / FPM
    t_ta = t_ra = None
    sentido = None
    tray = {"t": [], "za": [], "zb": [], "r": []}
    mejor = (math.inf, None, None)
    t = 0.0
    while t <= t_fin + 1e-9:
        dx, dy = av[1]["x"] - av[0]["x"], av[1]["y"] - av[0]["y"]
        dvx, dvy = av[1]["vx"] - av[0]["vx"], av[1]["vy"] - av[0]["vy"]
        r = math.hypot(dx, dy)
        rdot = (dx * dvx + dy * dvy) / r if r > 0 else 0.0
        dz = av[1]["z"] - av[0]["z"]
        vz_rel = math.copysign(1, dz) * (av[1]["vz"] - av[0]["vz"]) \
            if dz else -abs(av[1]["vz"] - av[0]["vz"])
        sl = nivel_sensibilidad(min(av[0]["z"], av[1]["z"]))
        if t_ta is None and prueba_alerta(r, rdot, dz, vz_rel, sl,
                                          "TA"):
            t_ta = t
        if t_ra is None and prueba_alerta(r, rdot, dz, vz_rel, sl,
                                          "RA"):
            t_ra = t
            sentido = (1, -1) if av[0]["z"] >= av[1]["z"] else (-1, 1)
        tray["t"].append(t)
        tray["za"].append(av[0]["z"])
        tray["zb"].append(av[1]["z"])
        tray["r"].append(r)
        if r < mejor[0]:
            mejor = (r, abs(dz), t)
        for i, p in enumerate(av):
            obj = p["vz"]
            if p.get("orden") and t >= p["orden"][0]:
                obj = p["orden"][1]
            if t_ra is not None and t >= t_ra + respuesta_s:
                ra = sentido[i] * RESPUESTA_FPM
                if p.get("respuesta", "cumple") == "cumple":
                    if sentido[i] * p["vz"] < RESPUESTA_FPM:
                        obj = ra
                elif p.get("respuesta") == "opuesta":
                    obj = -ra if not p.get("orden") else obj
            p["vz"] = _vz_hacia(p["vz"], obj, dt, a_fpm_s)
            p["x"] += p["vx"] * dt / 3600
            p["y"] += p["vy"] * dt / 3600
            p["z"] += p["vz"] * dt / 60
        t += dt
    return {"t_ta": t_ta, "t_ra": t_ra, "t_cpa": mejor[2],
            "r_cpa_nm": mejor[0], "dz_cpa_ft": mejor[1],
            "aviso_ta_s": None if t_ta is None else mejor[2] - t_ta,
            "aviso_ra_s": None if t_ra is None else mejor[2] - t_ra,
            "tray": tray}


def geometria(rumbo_rel_grados, v_a_kt, v_b_kt, t_cpa_s, z_a_ft, z_b_ft,
              vz_a=0.0, vz_b=0.0, fallo_nm=0.0):
    """Dos aviones que llegarían al mismo punto (± fallo_nm) en t_cpa_s:
    a vuela hacia el norte; b, con el rumbo relativo dado."""
    rb = math.radians(rumbo_rel_grados)
    vbx, vby = v_b_kt * math.sin(rb), v_b_kt * math.cos(rb)
    h = t_cpa_s / 3600
    a = {"x": 0.0, "y": -v_a_kt * h, "z": z_a_ft, "vx": 0.0,
         "vy": v_a_kt, "vz": vz_a}
    b = {"x": -vbx * h + fallo_nm, "y": -vby * h, "z": z_b_ft,
         "vx": vbx, "vy": vby, "vz": vz_b}
    return a, b


# --- cizalladura y microrráfagas --------------------------------------
def viento_microrrafaga(x_m, wx_max, wd_max, radio_m):
    """Modelo didáctico (inventado) de una microrráfaga centrada en 0:
    viento horizontal a lo largo de la trayectoria, positivo de cola
    (de cara antes del centro, de cola después) y corriente vertical
    descendente máxima en el centro. Devuelve (wx, w) en m/s."""
    u = np.asarray(x_m, float) / radio_m
    wx = wx_max * u * np.exp(0.5 * (1 - u ** 2))
    w = -wd_max * np.exp(-u ** 2)
    return wx, w


def factor_f(dwx_dt, w, v):
    """F = (dWx/dt)/g − w/V: pérdida de energía específica por el
    viento, en unidades de g. Positivo = el viento roba energía."""
    return dwx_dt / G - w / v


def factor_f_trayectoria(x_m, v, wx_max, wd_max, radio_m):
    """F a lo largo de la trayectoria, con dWx/dt = (dWx/dx)·V."""
    wx, w = viento_microrrafaga(x_m, wx_max, wd_max, radio_m)
    dwx_dx = np.gradient(wx, x_m)
    return factor_f(dwx_dx * v, w, v)


def media_movil(x_m, y, ancho_m):
    """Media de y en una ventana de ancho_m a lo largo de x."""
    paso = x_m[1] - x_m[0]
    n = max(1, int(round(ancho_m / paso)))
    return np.convolve(y, np.ones(n) / n, mode="same")


def perdida_ascenso_fpm(f, v):
    """Una F mantenida equivale a perder F·V de velocidad vertical."""
    return f * v / FPM


# --- radar meteorológico ----------------------------------------------
def reflectividad_dbz(r_mm_h, a=200.0, b=1.6):
    """Z = a·R^b (mm⁶/m³) en dBZ; Marshall y Palmer (1948)."""
    return 10 * math.log10(a * r_mm_h ** b)


def lluvia_mm_h(dbz, a=200.0, b=1.6):
    return (10 ** (dbz / 10) / a) ** (1 / b)


def ancho_haz_grados(f_hz, diametro_m, k=70.0):
    """Regla práctica para una antena de apertura: θ ≈ k·λ/D grados."""
    return k * (299_792_458.0 / f_hz) / diametro_m


def huella_m(distancia_m, theta_grados):
    """Anchura del haz a una distancia dada (aproximación de arco)."""
    return distancia_m * math.radians(theta_grados)

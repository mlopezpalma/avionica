"""Dron multirrotor de laboratorio: potencia, misión, salvaguardas y
geometría de detectar y evitar.

Es un autopiloto «de juguete» que imita la lógica de PX4 y ArduPilot
(misión por puntos de paso, regreso a casa, geocerca, salvaguarda de
batería y de enlace) con una cinemática de punto material. No es el
código de ninguno de ellos: sirve para medir, no para volar.

Hipótesis de la potencia: teoría de cantidad de movimiento (Rankine-
Froude) en vuelo estacionario, P = T^(3/2) / √(2ρA) / FM, dividida por
el rendimiento eléctrico. En avance lento un multirrotor gasta algo
menos que en estacionario, así que tomarla constante es conservador.
"""
import math

import numpy as np

from avionica import atmosfera as ISA

R_TIERRA = 6_371_000.0   # m, radio medio (aproximación de tierra plana)


# --- potencia y autonomía -------------------------------------------
def area_rotores(n, diametro):
    """Área de disco total (m²) de n rotores de diámetro dado (m)."""
    return n * math.pi * (diametro / 2) ** 2


def potencia_estacionario(masa, area, rho, fm=0.6, eta=0.85):
    """Potencia eléctrica (W) para sostener masa (kg) en el aire."""
    empuje = masa * ISA.G0
    ideal = empuje ** 1.5 / math.sqrt(2 * rho * area)
    return ideal / fm / eta


def autonomia_min(energia_wh, util, potencia):
    """Minutos de vuelo con la fracción útil de la batería."""
    return 60 * energia_wh * util / potencia


# --- geometría de detectar y evitar ---------------------------------
def cpa(r, v):
    """Punto de máxima aproximación de dos tráficos rectilíneos.

    r: posición del intruso respecto al dron (m); v: velocidad relativa
    (m/s). Devuelve (t_cpa en s, distancia mínima en m). Si se alejan,
    t_cpa = 0 y la distancia mínima es la actual.
    """
    r, v = np.asarray(r, float), np.asarray(v, float)
    vv = float(v @ v)
    t = max(0.0, -float(r @ v) / vv) if vv > 0 else 0.0
    return t, float(np.linalg.norm(r + v * t))


def alcance_necesario(v_cierre, t_detectar, t_decidir, t_maniobra):
    """Distancia (m) a la que hay que detectar a un intruso."""
    return v_cierre * (t_detectar + t_decidir + t_maniobra)


# --- misión ---------------------------------------------------------
def a_latlon(norte, este, lat0, lon0):
    """Coordenadas locales (m) a grados, con tierra plana."""
    lat = lat0 + math.degrees(norte / R_TIERRA)
    lon = lon0 + math.degrees(este / (R_TIERRA
                                      * math.cos(math.radians(lat0))))
    return lat, lon


def volar(mision, dt=0.1, perdida_enlace=None, espera_enlace=5.0):
    """Simula la misión. Devuelve el registro y los sucesos.

    mision: dict con puntos de paso [[norte, este, altura], …] en m,
    velocidad de crucero, aceleración máxima, viento [norte, este] en
    m/s, radio de aceptación, geocerca y la batería. perdida_enlace:
    (t_inicio, t_fin) en s sin enlace con la estación de tierra.
    """
    m = mision
    rho = ISA.densidad(m["altitud_campo_m"], m.get("isa_dt", 0.0))
    pot = potencia_estacionario(m["masa_kg"], area_rotores(
        m["rotores"], m["diametro_m"]), rho, m["fm"], m["eta"])
    e_total = m["bateria_wh"] * m["util"] * 3600       # J útiles
    wps = [np.array(p, float) for p in m["puntos"]]
    viento = np.array(m["viento_ms"] + [0.0])
    x = np.zeros(3)
    va = np.zeros(3)                                    # vel. aire
    i, t, e = 0, 0.0, 0.0
    modo, sucesos, reg = "MISION", [], []
    sin_enlace_desde = None
    tramo_ini = x.copy()
    while True:
        # salvaguarda de enlace: sin latidos durante espera_enlace s
        pe = perdida_enlace
        if pe and pe[0] <= t < pe[1]:
            sin_enlace_desde = sin_enlace_desde if sin_enlace_desde \
                is not None else t
        else:
            sin_enlace_desde = None
        if (modo == "MISION" and sin_enlace_desde is not None
                and t - sin_enlace_desde >= espera_enlace):
            modo = "RTL"
            sucesos.append((round(t, 1), "enlace perdido: RTL"))
        # salvaguarda de batería: energía para volver más una reserva
        vuelta = (np.linalg.norm(x[:2]) / m["v_crucero"]
                  + x[2] / m["v_descenso"]) * pot
        queda = e_total - e
        if modo == "MISION" and queda <= vuelta * (1 + m["reserva"]):
            modo = "RTL"
            sucesos.append((round(t, 1), "batería baja: RTL"))
        # geocerca: cilindro de radio y altura máximos
        if modo == "MISION" and (np.linalg.norm(x[:2]) > m["geocerca_m"]
                                 or x[2] > m["altura_max_m"]):
            modo = "RTL"
            sucesos.append((round(t, 1), "geocerca: RTL"))
        # objetivo según el modo
        if modo == "MISION":
            obj = wps[i]
        elif modo == "RTL":
            obj = np.array([0.0, 0.0, max(x[2], m["altura_rtl_m"])])
            if np.linalg.norm(x[:2]) < m["radio_acept_m"]:
                modo = "ATERRIZAR"
                sucesos.append((round(t, 1), "sobre casa: aterrizar"))
        if modo == "ATERRIZAR":
            obj = np.array([0.0, 0.0, 0.0])
        d = obj - x
        if modo == "MISION" and np.linalg.norm(d) < m["radio_acept_m"]:
            sucesos.append((round(t, 1), f"punto {i + 1} alcanzado"))
            tramo_ini = wps[i].copy()
            i += 1
            if i == len(wps):
                modo = "ATERRIZAR"
                sucesos.append((round(t, 1), "misión hecha: aterrizar"))
            continue
        if modo == "ATERRIZAR" and x[2] <= 0.05:
            sucesos.append((round(t, 1), "en tierra"))
            break
        # guiado: velocidad sobre el suelo hacia el objetivo y, en la
        # misión, corrección proporcional del error lateral del tramo
        v_des = d / max(np.linalg.norm(d), 1e-9) * m["v_crucero"]
        if modo == "MISION":
            u = obj - tramo_ini
            if np.linalg.norm(u) > 1:
                u = u / np.linalg.norm(u)
                lat = (x - tramo_ini) - u * float((x - tramo_ini) @ u)
                v_des = v_des - m["k_lateral"] * lat
        vmax_z = m["v_descenso"] if d[2] < 0 else m["v_ascenso"]
        v_des[2] = float(np.clip(d[2], -vmax_z, vmax_z))
        if modo == "ATERRIZAR" and np.linalg.norm(d[:2]) < 2:
            v_des[:2] = -x[:2]
        cerca = np.linalg.norm(d[:2])
        v_h = min(m["v_crucero"], 0.5 * cerca + 0.5)
        if np.linalg.norm(v_des[:2]) > v_h:
            v_des[:2] *= v_h / np.linalg.norm(v_des[:2])
        va_des = v_des - viento * (x[2] > 0.5)
        dv = va_des - va
        lim = m["a_max"] * dt
        if np.linalg.norm(dv) > lim:
            dv *= lim / np.linalg.norm(dv)
        va = va + dv
        vs = va + viento * (x[2] > 0.5)
        x = x + vs * dt
        x[2] = max(x[2], 0.0)
        e += pot * dt
        t += dt
        enlace = sin_enlace_desde is None
        reg.append((t, *x, *vs, modo, enlace))
        if t > 3600:
            raise RuntimeError("la simulación no termina")
    return {"registro": reg, "sucesos": sucesos, "potencia_W": pot,
            "rho": rho, "energia_J": e, "energia_util_J": e_total,
            "tiempo_s": t}


def error_lateral(registro, puntos):
    """Error lateral máximo (m) respecto al tramo entre puntos de paso,
    solo mientras se vuela la misión."""
    pts = [np.zeros(3)] + [np.array(p, float) for p in puntos]
    peor = 0.0
    for fila in registro:
        if fila[7] != "MISION":
            continue
        x = np.array(fila[1:3])
        mejor = math.inf
        for a, b in zip(pts[:-1], pts[1:]):
            a2, b2 = a[:2], b[:2]
            u = b2 - a2
            s = np.clip(float((x - a2) @ u) / max(float(u @ u), 1e-9),
                        0, 1)
            mejor = min(mejor, float(np.linalg.norm(x - a2 - s * u)))
        peor = max(peor, mejor)
    return peor

"""GNSS del capítulo 8: geometría, posición, DOP, integridad y señal.

Contenido:
  WGS-84 y cambios de ejes (geodésicas, ECEF y ENU locales).
  Constelación ideal de tipo GPS: 24 satélites, 6 planos a 55°,
  órbitas circulares de medio día sidéreo. Es didáctica: no son las
  efemérides de ningún día real.
  Posición por mínimos cuadrados con pseudodistancias y DOP.
  RAIM por residuos (ji cuadrado) y su nivel de protección horizontal.
  Niveles de protección de tipo SBAS: HPL = K·d_mayor, VPL = K·d_U.
  Balance de enlace: señal de -158,5 dBW, ruido térmico e interferencia.
  NMEA 0183: lectura y escritura de frases GGA con su suma de control.

Las constantes de la señal (L1 a 1575,42 MHz, -158,5 dBW como mínimo
en el suelo) y los factores K (6,18, 6,0 y 5,33) están en
investigacion/fuentes-verificadas.md.
"""
import math

import numpy as np
from scipy import optimize, stats

# --- WGS-84 -----------------------------------------------------------
A_WGS = 6_378_137.0                 # semieje mayor (m)
F_WGS = 1 / 298.257223563           # achatamiento
E2_WGS = F_WGS * (2 - F_WGS)        # excentricidad al cuadrado
GM = 3.986004418e14                 # m³/s², constante gravitatoria
OMEGA_E = 7.2921151467e-5           # rad/s, rotación de la Tierra
C = 299_792_458.0                   # m/s

# --- constelación de tipo GPS (didáctica) -----------------------------
T_ORBITA = 86_164.0905 / 2          # medio día sidéreo (s)
A_ORBITA = (GM * (T_ORBITA / (2 * math.pi)) ** 2) ** (1 / 3)
INCLINACION = math.radians(55.0)
PLANOS, POR_PLANO = 6, 4

# --- señal L1 C/A (IS-GPS-200, potencia mínima en el suelo) -----------
F_L1 = 1575.42e6                    # Hz
P_MIN_L1_DBW = -158.5               # dBW (3 dBi, 5° de elevación)
B_L1 = 2.046e6                      # Hz, lóbulo principal C/A
K_BOLTZ = 1.380649e-23              # J/K
T0 = 290.0                          # K, temperatura de referencia

# --- factores K de los niveles de protección SBAS ---------------------
K_H_NPA = 6.18                      # en ruta y no precisión
K_H_PA = 6.0                        # APV y LPV
K_V = 5.33                          # vertical


# ==============================================================
# Ejes
# ==============================================================
def lla2ecef(lat_deg, lon_deg, h):
    """Latitud y longitud (grados) y altura (m) -> ECEF (m)."""
    la, lo = math.radians(lat_deg), math.radians(lon_deg)
    n = A_WGS / math.sqrt(1 - E2_WGS * math.sin(la) ** 2)
    return np.array([(n + h) * math.cos(la) * math.cos(lo),
                     (n + h) * math.cos(la) * math.sin(lo),
                     (n * (1 - E2_WGS) + h) * math.sin(la)])


def ecef2lla(x):
    """ECEF (m) -> (latitud, longitud en grados, altura en m)."""
    px, py, pz = x
    lo = math.atan2(py, px)
    p = math.hypot(px, py)
    la = math.atan2(pz, p * (1 - E2_WGS))
    for _ in range(8):
        n = A_WGS / math.sqrt(1 - E2_WGS * math.sin(la) ** 2)
        h = p / math.cos(la) - n
        la = math.atan2(pz, p * (1 - E2_WGS * n / (n + h)))
    n = A_WGS / math.sqrt(1 - E2_WGS * math.sin(la) ** 2)
    h = p / math.cos(la) - n
    return math.degrees(la), math.degrees(lo), h


def rot_enu(lat_deg, lon_deg):
    """Matriz que pasa un vector ECEF a ejes este-norte-arriba."""
    la, lo = math.radians(lat_deg), math.radians(lon_deg)
    sl, cl = math.sin(la), math.cos(la)
    so, co = math.sin(lo), math.cos(lo)
    return np.array([[-so, co, 0.0],
                     [-sl * co, -sl * so, cl],
                     [cl * co, cl * so, sl]])


def enu(x, ref_lla):
    """Vector ECEF x respecto al punto de referencia, en ENU (m)."""
    r0 = lla2ecef(*ref_lla)
    return rot_enu(ref_lla[0], ref_lla[1]) @ (np.asarray(x) - r0)


# ==============================================================
# Constelación y geometría
# ==============================================================
def constelacion(t, planos=PLANOS, por_plano=POR_PLANO):
    """Posiciones ECEF (m) de la constelación ideal en el instante t.

    Órbitas circulares; los planos se reparten cada 360°/planos en
    ascensión recta y cada plano desfasa sus satélites 360°/(2·planos·
    por_plano) respecto al anterior, para no alinearlos.
    """
    n = 2 * math.pi / T_ORBITA
    pos = []
    for k in range(planos):
        om = 2 * math.pi * k / planos - OMEGA_E * t
        for j in range(por_plano):
            u = (2 * math.pi * j / por_plano
                 + math.pi * k / (planos * por_plano) + n * t)
            cu, su = math.cos(u), math.sin(u)
            ci, si = math.cos(INCLINACION), math.sin(INCLINACION)
            pos.append(A_ORBITA * np.array(
                [math.cos(om) * cu - math.sin(om) * su * ci,
                 math.sin(om) * cu + math.cos(om) * su * ci,
                 su * si]))
    return np.array(pos)


def elev_azim(rx_ecef, sats, lat_deg, lon_deg):
    """Elevación y acimut (grados) de cada satélite visto desde rx."""
    R = rot_enu(lat_deg, lon_deg)
    d = (sats - rx_ecef) @ R.T
    el = np.degrees(np.arcsin(d[:, 2] / np.linalg.norm(d, axis=1)))
    az = np.degrees(np.arctan2(d[:, 0], d[:, 1])) % 360
    return el, az


def visibles(rx_ecef, sats, lat_deg, lon_deg, mascara=5.0):
    """Índices, elevaciones y acimuts de los satélites visibles."""
    el, az = elev_azim(rx_ecef, sats, lat_deg, lon_deg)
    i = np.where(el >= mascara)[0]
    return i, el[i], az[i]


def pseudodistancias(rx_ecef, sats, reloj_m, sigma, rng, sesgos=None):
    """ρ = distancia geométrica + c·δt del receptor + error (m)."""
    r = np.linalg.norm(sats - rx_ecef, axis=1) + reloj_m
    r = r + sigma * rng.standard_normal(len(sats))
    if sesgos is not None:
        r = r + sesgos
    return r


def matriz_g(x, sats):
    """Filas [-e_x, -e_y, -e_z, 1]: derivadas de ρ respecto a (x, b)."""
    d = sats - x[:3]
    e = d / np.linalg.norm(d, axis=1)[:, None]
    return np.hstack([-e, np.ones((len(sats), 1))])


def posicion(rho, sats, x0=None, pesos=None, iter_max=10):
    """Mínimos cuadrados (Gauss-Newton) para (x, y, z, c·δt).

    Devuelve el estado, los residuos finales y la matriz G.
    """
    x = np.zeros(4) if x0 is None else np.array(x0, float)
    W = np.eye(len(rho)) if pesos is None else np.diag(pesos)
    for _ in range(iter_max):
        pred = np.linalg.norm(sats - x[:3], axis=1) + x[3]
        G = matriz_g(x, sats)
        dx = np.linalg.solve(G.T @ W @ G, G.T @ W @ (rho - pred))
        x = x + dx
        if np.linalg.norm(dx) < 1e-4:
            break
    pred = np.linalg.norm(sats - x[:3], axis=1) + x[3]
    return x, rho - pred, matriz_g(x, sats)


def g_local(G, lat_deg, lon_deg):
    """La matriz G con las tres primeras columnas en ejes ENU."""
    R = rot_enu(lat_deg, lon_deg)
    return np.hstack([G[:, :3] @ R.T, G[:, 3:]])


def dop(G_enu):
    """GDOP, PDOP, HDOP, VDOP y TDOP de una geometría en ejes ENU."""
    Q = np.linalg.inv(G_enu.T @ G_enu)
    d = np.diag(Q)
    return {"GDOP": math.sqrt(d.sum()), "PDOP": math.sqrt(d[:3].sum()),
            "HDOP": math.sqrt(d[0] + d[1]), "VDOP": math.sqrt(d[2]),
            "TDOP": math.sqrt(d[3])}


# ==============================================================
# Integridad
# ==============================================================
def umbral_raim(n_sat, pfa):
    """Umbral de SSE/σ²: cuantil χ² con n − 4 grados de libertad."""
    return stats.chi2.ppf(1 - pfa, n_sat - 4)


def prueba_raim(residuos, sigma, pfa):
    """Detección de fallo: SSE/σ² frente al umbral χ² de n-4 grados."""
    n = len(residuos)
    if n < 5:
        return {"n": n, "disponible": False}
    sse = float(residuos @ residuos) / sigma ** 2
    T = umbral_raim(n, pfa)
    return {"n": n, "disponible": True, "estadistico": sse,
            "umbral": T, "alarma": sse > T}


def lambda_no_central(gl, umbral, pmd):
    """λ tal que P(χ²(gl, λ) < umbral) = pmd: sesgo mínimo visible."""
    f = lambda lam: stats.ncx2.cdf(umbral, gl, lam) - pmd  # noqa: E731
    return optimize.brentq(f, 1e-6, 1e4)


def pendientes(G_enu):
    """Pendiente de cada satélite: error horizontal / √SSE."""
    A = np.linalg.solve(G_enu.T @ G_enu, G_enu.T)      # 4 × n
    S = np.eye(len(G_enu)) - G_enu @ A
    s_ii = np.clip(np.diag(S), 1e-12, None)
    return np.hypot(A[0], A[1]) / np.sqrt(s_ii)


def hpl_raim(G_enu, sigma, pfa, pmd):
    """Nivel de protección horizontal del RAIM clásico (m)."""
    n = len(G_enu)
    if n < 5:
        return math.inf
    T = umbral_raim(n, pfa)
    lam = lambda_no_central(n - 4, T, pmd)
    return float(pendientes(G_enu).max() * sigma * math.sqrt(lam))


def niveles_sbas(G_enu, sigmas, k_h=K_H_PA, k_v=K_V):
    """HPL y VPL de tipo SBAS con pesos 1/σᵢ² (m)."""
    W = np.diag(1 / np.asarray(sigmas) ** 2)
    Q = np.linalg.inv(G_enu.T @ W @ G_enu)
    de, dn, den, du = Q[0, 0], Q[1, 1], Q[0, 1], Q[2, 2]
    d_mayor = math.sqrt((de + dn) / 2 + math.sqrt(((de - dn) / 2) ** 2
                                                  + den ** 2))
    return {"HPL": k_h * d_mayor, "VPL": k_v * math.sqrt(du),
            "d_mayor": d_mayor, "d_U": math.sqrt(du)}


def sigma_elev(el_deg, s0=0.8, s1=2.0):
    """Modelo didáctico de σ de un satélite según su elevación (m)."""
    return np.hypot(s0, s1 / np.sin(np.radians(el_deg)))


# ==============================================================
# Señal e interferencia
# ==============================================================
def dbw(p_w):
    return 10 * math.log10(p_w)


def perdida_espacio_libre(d_m, f_hz=F_L1):
    """Pérdida de propagación en espacio libre, 20·log(4πd/λ) en dB."""
    return 20 * math.log10(4 * math.pi * d_m * f_hz / C)


def ruido_termico_dbw(b_hz=B_L1, t_k=T0):
    """Potencia de ruido kTB (dBW)."""
    return dbw(K_BOLTZ * t_k * b_hz)


def n0_dbw_hz(t_k=T0):
    return dbw(K_BOLTZ * t_k)


def potencia_interferente(p_tx_w, d_m, g_tx_db=0.0, g_rx_db=0.0,
                          f_hz=F_L1):
    """Potencia recibida de un emisor isótropo a distancia d (dBW)."""
    return (dbw(p_tx_w) + g_tx_db + g_rx_db
            - perdida_espacio_libre(d_m, f_hz))


def distancia_js(p_tx_w, js_max_db, s_dbw=P_MIN_L1_DBW, g_tx_db=0.0,
                 g_rx_db=0.0, f_hz=F_L1):
    """Distancia (m) a la que J/S baja hasta js_max_db."""
    margen = dbw(p_tx_w) + g_tx_db + g_rx_db - s_dbw - js_max_db
    return C / (4 * math.pi * f_hz) * 10 ** (margen / 20)


def horizonte_radio(h1_m, h2_m=0.0, k=4 / 3):
    """Distancia del horizonte radioeléctrico entre dos alturas (m)."""
    r = k * 6_371_000.0
    return math.sqrt(2 * r * h1_m) + math.sqrt(2 * r * h2_m)


# ==============================================================
# NMEA 0183, frase GGA
# ==============================================================
def suma_nmea(cuerpo):
    """O exclusivo de los caracteres entre «$» y «*», en hexadecimal."""
    s = 0
    for ch in cuerpo:
        s ^= ord(ch)
    return f"{s:02X}"


def _grados_min(v, cifras_grado):
    g = int(abs(v))
    m = (abs(v) - g) * 60
    return f"{g:0{cifras_grado}d}{m:07.4f}"


def escribir_gga(t_s, lat, lon, h, calidad=1, n_sat=8, hdop=1.0,
                 ondulacion=50.0):
    """Frase GGA; h es la altura elipsoidal y se separa en MSL + N."""
    hh, rem = divmod(int(round(t_s * 100)), 360000)
    mm, rem = divmod(rem, 6000)
    ss = rem / 100
    cuerpo = (f"GPGGA,{hh % 24:02d}{mm:02d}{ss:05.2f},"
              f"{_grados_min(lat, 2)},{'N' if lat >= 0 else 'S'},"
              f"{_grados_min(lon, 3)},{'E' if lon >= 0 else 'W'},"
              f"{calidad},{n_sat:02d},{hdop:.1f},"
              f"{h - ondulacion:.1f},M,"
              f"{ondulacion:.1f},M,,")
    return f"${cuerpo}*{suma_nmea(cuerpo)}"


def leer_gga(linea):
    """Frase GGA -> dict; None si la suma falla o no hay posición."""
    linea = linea.strip()
    if not linea.startswith("$") or "*" not in linea:
        return None
    cuerpo, _, cs = linea[1:].partition("*")
    if suma_nmea(cuerpo) != cs.upper()[:2]:
        return None
    c = cuerpo.split(",")
    if not c[0].endswith("GGA") or c[6] in ("", "0"):
        return None
    lat = int(c[2][:2]) + float(c[2][2:]) / 60
    lon = int(c[4][:3]) + float(c[4][3:]) / 60
    if c[3] == "S":
        lat = -lat
    if c[5] == "W":
        lon = -lon
    hora = c[1]
    t = int(hora[:2]) * 3600 + int(hora[2:4]) * 60 + float(hora[4:])
    return {"t": t, "lat": lat, "lon": lon,
            "h": float(c[9]) + float(c[11]), "calidad": int(c[6]),
            "n_sat": int(c[7]), "hdop": float(c[8])}


def errores_horizontales(fijos, ref_lla):
    """Errores E, N, U (m) de cada fijo respecto a la referencia."""
    return np.array([enu(lla2ecef(f["lat"], f["lon"], f["h"]), ref_lla)
                     for f in fijos])

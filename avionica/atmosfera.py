"""Atmósfera estándar internacional (ISA) hasta 32 km.

Modelo de la OACI (Doc 7488/3, 1993), idéntico a la ISO 2533:1975
hasta 32 km. Capas por altitud geopotencial h (m):
  0–11 000 m       troposfera, T baja 6,5 K por km
  11 000–20 000 m  tropopausa, T constante (216,65 K)
  20 000–32 000 m  estratosfera baja, T sube 1 K por km
Las funciones aceptan un desvío dT (K) respecto a la ISA («ISA+15»):
la presión a una altitud de presión dada no cambia, la temperatura
y la densidad sí (hipótesis habitual en actuaciones).

API estable (la usan otros capítulos; no cambies las firmas):
  temperatura(h, dT=0)   K
  presion(h)             Pa   (presión estática ISA)
  densidad(h, dT=0)      kg/m³
  sonido(h, dT=0)        m/s
  viscosidad(h, dT=0)    Pa·s (Sutherland)
  altitud_presion(p)     m    (inversa de presion)
  altitud_densidad(rho)  m    (altitud ISA con esa densidad)
  geopotencial(z), geometrica(h)   m
  estado(h, dT=0)        dict con todo lo anterior
"""
import math

# Constantes de la ISA (OACI Doc 7488)
G0 = 9.80665          # m/s², gravedad de referencia
R = 287.05287         # J/(kg·K), constante del aire seco
GAMMA = 1.4           # cociente de calores específicos
T0 = 288.15           # K, nivel del mar
P0 = 101325.0         # Pa, nivel del mar
RHO0 = P0 / (R * T0)  # 1,225 kg/m³
A0 = math.sqrt(GAMMA * R * T0)  # 340,29 m/s
RADIO = 6356766.0     # m, radio terrestre de la ISA
MU_REF, S_SUTH = 1.458e-6, 110.4  # Sutherland (kg/(m·s·K^½), K)

# (h base m, T base K, gradiente K/m)
CAPAS = [
    (0.0, 288.15, -0.0065),
    (11000.0, 216.65, 0.0),
    (20000.0, 216.65, 0.001),
    (32000.0, 228.65, None),
]


def _bases():
    """Presión en la base de cada capa, integrando capa a capa."""
    p = [P0]
    for (hb, tb, a), (hs, _, _) in zip(CAPAS[:-1], CAPAS[1:]):
        dh = hs - hb
        if a == 0:
            p.append(p[-1] * math.exp(-G0 * dh / (R * tb)))
        else:
            ts = tb + a * dh
            p.append(p[-1] * (ts / tb) ** (-G0 / (a * R)))
    return p


P_BASES = _bases()


def _capa(h):
    if h < -5000 or h > 32000:
        raise ValueError(f"altitud fuera del modelo: {h} m")
    for i in range(len(CAPAS) - 2, -1, -1):
        if h >= CAPAS[i][0] or i == 0:
            return i
    return 0


def temperatura(h, dT=0.0):
    """Temperatura (K) a la altitud geopotencial h (m)."""
    i = _capa(h)
    hb, tb, a = CAPAS[i]
    return tb + a * (h - hb) + dT


def presion(h):
    """Presión estática ISA (Pa) a la altitud geopotencial h (m)."""
    i = _capa(h)
    hb, tb, a = CAPAS[i]
    pb = P_BASES[i]
    if a == 0:
        return pb * math.exp(-G0 * (h - hb) / (R * tb))
    return pb * ((tb + a * (h - hb)) / tb) ** (-G0 / (a * R))


def densidad(h, dT=0.0):
    """Densidad (kg/m³) por la ecuación de estado p = ρRT."""
    return presion(h) / (R * temperatura(h, dT))


def sonido(h, dT=0.0):
    """Velocidad del sonido (m/s): a = √(γRT)."""
    return math.sqrt(GAMMA * R * temperatura(h, dT))


def viscosidad(h, dT=0.0):
    """Viscosidad dinámica (Pa·s) por la ley de Sutherland."""
    t = temperatura(h, dT)
    return MU_REF * t ** 1.5 / (t + S_SUTH)


def altitud_presion(p):
    """Altitud de presión (m): la h ISA cuya presión es p (Pa)."""
    for i in range(len(CAPAS) - 2, -1, -1):
        if p <= P_BASES[i] or i == 0:
            break
    hb, tb, a = CAPAS[i]
    pb = P_BASES[i]
    if a == 0:
        return hb - R * tb / G0 * math.log(p / pb)
    return hb + tb / a * ((p / pb) ** (-a * R / G0) - 1)


def altitud_densidad(rho, tol=1e-6):
    """Altitud ISA (m) con densidad rho, por bisección."""
    lo, hi = -5000.0, 32000.0
    if not densidad(hi) <= rho <= densidad(lo):
        raise ValueError("densidad fuera del modelo")
    while hi - lo > tol:
        m = 0.5 * (lo + hi)
        if densidad(m) > rho:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def geopotencial(z):
    """Altitud geométrica z (m) -> geopotencial h (m)."""
    return RADIO * z / (RADIO + z)


def geometrica(h):
    """Altitud geopotencial h (m) -> geométrica z (m)."""
    return RADIO * h / (RADIO - h)


def estado(h, dT=0.0):
    """Todas las magnitudes ISA a la altitud h (m) con desvío dT (K)."""
    return {
        "h_m": h,
        "T_K": temperatura(h, dT),
        "p_Pa": presion(h),
        "rho_kg_m3": densidad(h, dT),
        "a_m_s": sonido(h, dT),
        "mu_Pa_s": viscosidad(h, dT),
        "sigma": densidad(h, dT) / RHO0,
        "delta": presion(h) / P0,
        "theta": temperatura(h, dT) / T0,
    }


PIE = 0.3048     # m
NUDO = 1852.0 / 3600.0  # m/s

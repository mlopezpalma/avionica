"""Datos de aire: altitud de presión, velocidades y Mach.

Usa la atmósfera estándar de avionica/atmosfera.py (OACI Doc 7488).
Fórmulas de flujo subsónico compresible e isentrópico (Saint-Venant)
para un aire con γ = 1,4:
  qc = pt − ps                         presión de impacto
  Mach:   qc/ps = (1 + 0,2·M²)^3,5 − 1
  CAS:    qc/p0 = (1 + 0,2·(Vc/a0)²)^3,5 − 1
  TAS:    V = M·√(γ·R·T)
  SAT:    T = TAT / (1 + 0,2·r·M²)   (r: factor de recuperación)
Por encima de Mach 1 la sonda ve una onda de choque normal y la
relación es la de Rayleigh (mach_desde_presiones la resuelve).
"""
import math

from avionica import atmosfera as A

K = (A.GAMMA - 1) / 2            # 0,2
E = A.GAMMA / (A.GAMMA - 1)      # 3,5
KT = A.NUDO                      # m/s por nudo
FT = A.PIE                       # m por pie


# --- velocidades a partir de presiones --------------------------------
def qc_desde_mach(mach, ps):
    """Presión de impacto (Pa) para un Mach subsónico y una ps (Pa)."""
    return ps * ((1 + K * mach ** 2) ** E - 1)


def mach_desde_presiones(qc, ps):
    """Mach a partir de qc y ps; resuelve también el supersónico."""
    m = math.sqrt(((qc / ps + 1) ** (1 / E) - 1) / K)
    if m <= 1:
        return m
    # Rayleigh: (qc + ps)/ps = 166,92·M⁷/(7M² − 1)^2,5, por punto fijo
    r = qc / ps + 1
    for _ in range(50):
        m = 0.881285 * math.sqrt(r * (1 - 1 / (7 * m ** 2)) ** 2.5)
    return m


def qc_desde_cas(vc):
    """Presión de impacto (Pa) que corresponde a una CAS (m/s)."""
    return A.P0 * ((1 + K * (vc / A.A0) ** 2) ** E - 1)


def cas_desde_qc(qc):
    """CAS (m/s): la que daría qc en ISA al nivel del mar."""
    return A.A0 * math.sqrt(((qc / A.P0 + 1) ** (1 / E) - 1) / K)


def tas(mach, t_estatica):
    """Velocidad verdadera (m/s): Mach por la velocidad del sonido."""
    return mach * math.sqrt(A.GAMMA * A.R * t_estatica)


def sat_desde_tat(tat, mach, r=1.0):
    """Temperatura estática (K) a partir de la total medida."""
    return tat / (1 + K * r * mach ** 2)


def eas(v_tas, rho):
    """Velocidad equivalente (m/s): TAS·√(ρ/ρ0)."""
    return v_tas * math.sqrt(rho / A.RHO0)


def bernoulli(qc, rho):
    """Velocidad (m/s) con Bernoulli incompresible: √(2·qc/ρ)."""
    return math.sqrt(2 * qc / rho)


# --- altitudes --------------------------------------------------------
def altitud_indicada(ps, qnh):
    """Altitud (m) que marca un altímetro calado a qnh (Pa).

    Es la diferencia de altitudes de presión ISA entre ps y qnh: el
    altímetro supone la atmósfera estándar desplazada.
    """
    return A.altitud_presion(ps) - A.altitud_presion(qnh)


def sensibilidad_altimetro(h):
    """Metros por hectopascal a la altitud de presión h (m)."""
    rho = A.densidad(h)
    return 100 / (rho * A.G0)


def vario(dps_dt, h):
    """Velocidad vertical (m/s) a partir de dps/dt (Pa/s): −ṗ/(ρg)."""
    return -dps_dt / (A.densidad(h) * A.G0)


# --- todo junto: lo que calcula un ADC --------------------------------
def adc(pt, ps, tat, qnh=A.P0, r=1.0):
    """Salidas de un computador de datos de aire ideal.

    pt, ps en Pa; tat en K. Devuelve altitudes en m y velocidades en
    m/s.
    """
    qc = max(pt - ps, 0.0)
    m = mach_desde_presiones(qc, ps) if qc > 0 else 0.0
    t = sat_desde_tat(tat, m, r)
    return {"h_presion": A.altitud_presion(ps),
            "h_qnh": altitud_indicada(ps, qnh),
            "cas": cas_desde_qc(qc), "mach": m, "sat": t,
            "tas": tas(m, t)}

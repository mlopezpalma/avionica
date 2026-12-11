"""Mecánica de vuelo para el ingeniero de aviónica (capítulo 2).

Fuerzas y actuaciones con una polar parabólica, viraje coordinado,
aproximación de Lanchester a la fugoide y medida de una oscilación
amortiguada a partir de un registro. Unidades SI; ángulos en radianes
salvo que el nombre diga «_deg».
"""
import math

from .atmosfera import G0, densidad, sonido


def presion_dinamica(rho, v):
    """q = ½ρV² (Pa)."""
    return 0.5 * rho * v * v


def cl_necesario(m, rho, v, s, n=1.0):
    """CL necesario para sostener n·m·g a la velocidad v."""
    return n * m * G0 / (presion_dinamica(rho, v) * s)


def v_perdida(m, rho, s, clmax, n=1.0):
    """Velocidad de pérdida (m/s) con factor de carga n."""
    return math.sqrt(2 * n * m * G0 / (rho * s * clmax))


def k_inducida(b, s, e):
    """k = 1/(π·e·A), con alargamiento A = b²/S."""
    return 1.0 / (math.pi * e * b * b / s)


def cd(cl, cd0, k):
    """Polar parabólica: CD = CD0 + k·CL²."""
    return cd0 + k * cl * cl


def finesa_max(cd0, k):
    """(L/D) máxima = 1/(2√(CD0·k)), con CL = √(CD0/k)."""
    return 1.0 / (2.0 * math.sqrt(cd0 * k))


def cl_finesa_max(cd0, k):
    return math.sqrt(cd0 / k)


def v_finesa_max(m, rho, s, cd0, k):
    """Velocidad de máxima finesa (m/s): la de mínima resistencia."""
    return math.sqrt(2 * m * G0 / (rho * s * cl_finesa_max(cd0, k)))


def resistencia(m, rho, v, s, cd0, k, n=1.0):
    """Resistencia aerodinámica (N) en vuelo con factor de carga n."""
    cl = cl_necesario(m, rho, v, s, n)
    return presion_dinamica(rho, v) * s * cd(cl, cd0, k)


def potencia_necesaria(m, rho, v, s, cd0, k):
    """P = D·V (W)."""
    return resistencia(m, rho, v, s, cd0, k) * v


def velocidad_subida(p_disp, m, rho, v, s, cd0, k):
    """Velocidad vertical (m/s) por exceso de potencia.

    (P − D·V)/(m·g)
    """
    pn = potencia_necesaria(m, rho, v, s, cd0, k)
    return (p_disp - pn) / (m * G0)


def factor_carga(phi):
    """Viraje coordinado nivelado: n = 1/cos φ."""
    return 1.0 / math.cos(phi)


def radio_viraje(v, phi):
    """R = V²/(g·tan φ) (m)."""
    return v * v / (G0 * math.tan(phi))


def tasa_viraje(v, phi):
    """ψ̇ = g·tan φ / V (rad/s)."""
    return G0 * math.tan(phi) / v


def fugoide_lanchester(v, finesa=None):
    """Periodo (s) y amortiguamiento de la fugoide según Lanchester.

    Hipótesis: ángulo de ataque y empuje constantes, sin
    compresibilidad. Periodo T = π·√2·V/g; amortiguamiento
    ζ ≈ 1/(√2·L/D) si se da la finesa.
    """
    periodo = math.pi * math.sqrt(2.0) * v / G0
    zeta = None if finesa is None else 1.0 / (math.sqrt(2.0) * finesa)
    return periodo, zeta


def mach(v, h, dT=0.0):
    return v / sonido(h, dT)


def tas_desde_mach(m, h, dT=0.0):
    return m * sonido(h, dT)


def reynolds(v, h, cuerda, dT=0.0):
    from .atmosfera import viscosidad
    return densidad(h, dT) * v * cuerda / viscosidad(h, dT)


def oscilacion(t, x, t_min=0.0, histeresis=0.05):
    """Periodo y amortiguamiento de una oscilación registrada.

    Resta la media de la segunda mitad del registro y cuenta los
    cruces por cero en los dos sentidos, con una histéresis del 5 % de
    la amplitud máxima para que el ruido no cuente como cruce. Entre
    cada dos cruces hay un extremo (máximo o mínimo).
      periodo: el doble de la separación media entre extremos (los
      nueve primeros);
      decremento logarítmico por periodo: δ = 2·ln(|xₖ|/|xₖ₊₁|), con
      extremos sucesivos (medio periodo); ζ = δ/√(4π² + δ²).
    Usa los cuatro primeros pares de extremos.
    """
    pares = [(ti, xi) for ti, xi in zip(t, x) if ti >= t_min]
    ts = [p[0] for p in pares]
    xs = [p[1] for p in pares]
    mitad = xs[len(xs) // 2:]
    media = sum(mitad) / len(mitad)
    d = [xi - media for xi in xs]
    h = histeresis * max(abs(v) for v in d)
    cruces, signo = [], 0
    for i, v in enumerate(d):
        s = 1 if v > h else (-1 if v < -h else 0)
        if s and s != signo:
            if signo:
                cruces.append(i)
            signo = s
    extremos = []
    for a, b in zip(cruces, cruces[1:]):
        k = max(range(a, b), key=lambda j: abs(d[j]))
        extremos.append((ts[k], d[k]))
    if len(extremos) < 2:
        return {"periodo": None, "zeta": None, "extremos": extremos}
    e = extremos[:9]
    periodo = 2 * (e[-1][0] - e[0][0]) / (len(e) - 1)
    dec = [2 * math.log(abs(a[1]) / abs(b[1]))
           for a, b in zip(extremos, extremos[1:])][:4]
    delta = sum(dec) / len(dec)
    zeta = delta / math.sqrt(4 * math.pi ** 2 + delta ** 2)
    return {"periodo": periodo, "zeta": zeta, "extremos": extremos}

"""Navegación inercial: Sagnac, Schuler, alineamiento y deriva.

Constantes de la Tierra del WGS 84 (NGA): velocidad angular nominal
7 292 115 × 10⁻¹¹ rad/s y semieje mayor 6 378 137 m. Gravedad de
referencia 9,80665 m/s². Los grados de sensor (sesgos y ruidos) de
los ejemplos son ilustrativos, no de ningún equipo concreto.

Modelos (todos lineales y de pequeño error, en un plano local):
  rlg_frecuencia     batido de un giróscopo láser en anillo (Sagnac)
  fog_fase           desfase de un giróscopo de fibra óptica (Sagnac)
  periodo_schuler    2π·√(R/g)
  error_acel         error de posición por sesgo de acelerómetro
  error_giro         error de posición por deriva de giróscopo
  nivelacion, rumbo_giroscopico, errores_alineamiento
  integrar_2d        mecanización strapdown en el plano
  complementario     filtro complementario de un AHRS (cabeceo)
"""
import math

import numpy as np

OMEGA_T = 7.292115e-5     # rad/s, rotación de la Tierra (WGS 84)
R_T = 6378137.0           # m, semieje mayor (WGS 84)
G = 9.80665               # m/s²
C = 299792458.0           # m/s
GRADO_H = math.pi / 180 / 3600   # 1 °/h en rad/s
MG = 1e-3 * G             # 1 mg en m/s²
MILLA = 1852.0            # m, milla náutica


# --- giróscopos ópticos: efecto Sagnac --------------------------------
def rlg_frecuencia(area, perimetro, lam, omega):
    """Batido (Hz) entre los dos haces de un láser en anillo.

    Δf = 4·A·Ω / (λ·L): A área encerrada (m²), L perímetro (m),
    λ longitud de onda (m), Ω velocidad angular (rad/s).
    """
    return 4 * area * omega / (lam * perimetro)


def fog_fase(longitud, diametro, lam, omega):
    """Desfase (rad) de un giróscopo de fibra: Δφ = 2π·L·D·Ω / (λ·c)."""
    return 2 * math.pi * longitud * diametro * omega / (lam * C)


def triangulo(lado):
    """Área y perímetro de un anillo en triángulo equilátero."""
    return math.sqrt(3) / 4 * lado ** 2, 3 * lado


# --- Schuler ----------------------------------------------------------
def omega_schuler(r=R_T, g=G):
    return math.sqrt(g / r)


def periodo_schuler(r=R_T, g=G):
    """Periodo (s) del péndulo de radio terrestre: 2π·√(R/g)."""
    return 2 * math.pi / omega_schuler(r, g)


def error_acel(b, t, schuler=True):
    """Error de posición (m) por un sesgo de acelerómetro b (m/s²).

    Sin realimentación de la gravedad: ½·b·t². Con el lazo de
    Schuler (canal horizontal): b/ωs²·(1 − cos ωs·t), acotado en 2b/ωs².
    """
    t = np.asarray(t, dtype=float)
    if not schuler:
        return 0.5 * b * t ** 2
    ws = omega_schuler()
    return b / ws ** 2 * (1 - np.cos(ws * t))


def error_giro(eps, t, schuler=True):
    """Error de posición (m) por una deriva de giróscopo eps (rad/s).

    La deriva inclina la plataforma de cálculo: g·ε·t de aceleración
    falsa. Sin Schuler el error crece como g·ε·t³/6; con Schuler,
    R·ε·(t − sin(ωs·t)/ωs), que a la larga crece como R·ε·t.
    """
    t = np.asarray(t, dtype=float)
    if not schuler:
        return G * eps * t ** 3 / 6
    ws = omega_schuler()
    return R_T * eps * (t - np.sin(ws * t) / ws)


def deriva_nm_h(eps):
    """Pendiente a largo plazo del error por deriva, en NM/h."""
    return R_T * eps * 3600 / MILLA


# --- alineamiento -----------------------------------------------------
def nivelacion(ax, ay, az):
    """Alabeo y cabeceo (rad) a partir de la gravedad medida en reposo.

    Ejes de cuerpo: x adelante, y derecha, z abajo. En reposo el
    acelerómetro mide −g en la vertical (fuerza específica).
    """
    alabeo = math.atan2(-ay, -az)
    cabeceo = math.atan2(ax, math.hypot(ay, az))
    return alabeo, cabeceo


def rumbo_giroscopico(wx, wy):
    """Rumbo (rad), con el avión nivelado, por la rotación terrestre.

    En reposo y nivelado, los giróscopos x e y miden la componente
    horizontal Ω·cos(φ) proyectada: wx = Ω cosφ cosψ, wy = −Ω cosφ sinψ.
    """
    return math.atan2(-wy, wx) % (2 * math.pi)


def medida_reposo(alabeo, cabeceo, rumbo, lat):
    """Lo que miden giróscopos y acelerómetros perfectos en reposo."""
    # matriz de navegación (norte, este, abajo) a cuerpo
    cr, sr = math.cos(alabeo), math.sin(alabeo)
    cp, sp = math.cos(cabeceo), math.sin(cabeceo)
    cy, sy = math.cos(rumbo), math.sin(rumbo)
    cnb = np.array([
        [cp * cy, cp * sy, -sp],
        [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, sr * cp],
        [cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp]])
    w_n = OMEGA_T * np.array([math.cos(lat), 0.0, -math.sin(lat)])
    f_n = np.array([0.0, 0.0, -G])
    return cnb @ w_n, cnb @ f_n


def errores_alineamiento(b_acel, eps, lat):
    """Errores de nivel (rad) y de rumbo (rad) tras un alineamiento.

    Nivel: b/g (el acelerómetro no distingue su sesgo de una
    inclinación). Rumbo: ε/(Ω·cos φ) (el giróscopo no distingue su
    deriva de la rotación terrestre).
    """
    return b_acel / G, eps / (OMEGA_T * math.cos(lat))


# --- mecanización strapdown en el plano -------------------------------
def integrar_2d(dt, gz, fx, fy, psi0=0.0, v0=(0.0, 0.0), p0=(0.0, 0.0)):
    """Navegación en el plano: un giróscopo y dos acelerómetros.

    gz: velocidad angular de guiñada (rad/s); fx, fy: aceleraciones en
    ejes de cuerpo (m/s²), ya sin gravedad. Devuelve rumbo, velocidad
    y posición en ejes de navegación (norte, este), por Euler.
    """
    n = len(gz)
    psi = psi0 + np.concatenate(([0.0], np.cumsum(gz[:-1]) * dt))
    an = fx * np.cos(psi) - fy * np.sin(psi)
    ae = fx * np.sin(psi) + fy * np.cos(psi)
    vn = v0[0] + np.concatenate(([0.0], np.cumsum(an[:-1]) * dt))
    ve = v0[1] + np.concatenate(([0.0], np.cumsum(ae[:-1]) * dt))
    pn = p0[0] + np.concatenate(([0.0], np.cumsum(vn[:-1]) * dt))
    pe = p0[1] + np.concatenate(([0.0], np.cumsum(ve[:-1]) * dt))
    assert len(pn) == n
    return {"psi": psi, "vn": vn, "ve": ve, "pn": pn, "pe": pe}


# --- AHRS: filtro complementario --------------------------------------
def cabeceo_acel(fx, fz):
    """Cabeceo (rad) según el acelerómetro (sin maniobra)."""
    return np.arctan2(fx, -fz)


def complementario(dt, q, theta_acel, tau, theta0=None):
    """Filtro complementario: giróscopo en alta, gravedad en baja.

    θ[k] = α·(θ[k−1] + q·dt) + (1 − α)·θacel[k], con α = τ/(τ + dt).
    tau (s) es la constante de tiempo del cruce.
    """
    a = tau / (tau + dt)
    th = np.empty(len(q))
    th[0] = theta_acel[0] if theta0 is None else theta0
    for k in range(1, len(q)):
        th[k] = (a * (th[k - 1] + q[k - 1] * dt)
                 + (1 - a) * theta_acel[k])
    return th


def paseo_angular(arw_grado_raiz_h, t):
    """Desviación típica del ángulo (°) por el ruido del giróscopo.

    arw en °/√h; t en s. σθ = N·√t.
    """
    return arw_grado_raiz_h * math.sqrt(np.asarray(t) / 3600.0)

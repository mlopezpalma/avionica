"""Dinámica longitudinal de un bimotor de transporte HIPOTÉTICO.

Modelo de un sólido con tres grados de libertad en el plano vertical
(velocidad, ángulo de ataque, cabeceo y altitud), con coeficientes
aerodinámicos lineales inventados pero del orden de magnitud de un
reactor de unos 60 t. No es ningún avión real: sirve para que los
capítulos de mandos de vuelo, piloto automático y pantallas tengan
un «avión» que responda con física razonable sin depender de JSBSim.

Estado x = [V (m/s), alfa (rad), q (rad/s), theta (rad), h (m)]
Mandos u = [timón de profundidad de (rad, + baja el morro),
            palanca de gases dt (0 a 1)]
Trayectoria: gamma = theta − alfa.

Ecuaciones (ejes viento, ala sin flecha, empuje en el eje del avión):
  m·V'      = T·cos(alfa) − D − m·g·sin(gamma)
  m·V·gamma' = L + T·sin(alfa) − m·g·cos(gamma)
  Iyy·q'    = M
  theta'    = q,   h' = V·sin(gamma)
  L = qd·S·CL,  D = qd·S·(CD0 + k·CL²),  M = qd·S·c·Cm,  qd = ½ρV²
  CL = CL0 + CLa·alfa + CLde·de
  Cm = Cm0 + Cma·alfa + Cmq·q·c/(2V) + Cmde·de
  T  = dt·TMAX·(ρ/ρ0)^0,8

API estable (la usan los capítulos 17 a 19; no cambies las firmas):
  AVION, CONFIG                    parámetros hipotéticos
  avion(config, **cambios)         dict de parámetros
  derivadas(x, u, p)               x' del modelo no lineal
  equilibrio(V, h, p)              (x0, u0) en vuelo horizontal
  linealizar(x0, u0, p)            matrices A (5×5) y B (5×2)
  modos(A)                         corto periodo y fugoide
  simular(p, x0, ley, t_fin, dt)   integra con RK4; ley(t, x) -> u
  fugoide_lanchester(V)            ω = √2·g/V
"""
import math

import numpy as np

from avionica import atmosfera as ISA

G = ISA.G0

# Avión hipotético (inventado): orden de magnitud de un bimotor de 60 t.
AVION = {
    "m": 60000.0,      # kg
    "S": 122.0,        # m², superficie alar
    "c": 4.2,          # m, cuerda media
    "Iyy": 4.0e6,      # kg·m², inercia en cabeceo
    "CL0": 0.25, "CLa": 5.5, "CLde": 0.35,
    "CD0": 0.022, "k": 0.045,
    "Cm0": 0.04, "Cma": -1.2, "Cmq": -15.0, "Cmde": -1.6,
    "TMAX": 240000.0,  # N, dos motores al nivel del mar
    "de_max": math.radians(25.0),
}

# Configuraciones: crucero (limpio) y aproximación (flaps y tren fuera).
CONFIG = {
    "crucero": {},
    "aproximacion": {"m": 55000.0, "CL0": 1.05, "CD0": 0.085,
                     "Cm0": -0.02, "Cma": -1.6, "Cmq": -22.0},
}


def avion(config="crucero", **cambios):
    """Parámetros del avión hipotético en una configuración."""
    p = dict(AVION)
    p.update(CONFIG[config])
    p.update(cambios)
    return p


def fuerzas(x, u, p):
    """Sustentación, resistencia, empuje y momento de cabeceo (SI)."""
    V, a, q, _, h = x
    de, dt = u
    rho = ISA.densidad(min(max(h, -400.0), 20000.0))
    qd = 0.5 * rho * V * V
    CL = p["CL0"] + p["CLa"] * a + p["CLde"] * de
    CD = p["CD0"] + p["k"] * CL * CL
    Cm = (p["Cm0"] + p["Cma"] * a + p["Cmq"] * q * p["c"] / (2 * V)
          + p["Cmde"] * de)
    T = dt * p["TMAX"] * (rho / ISA.RHO0) ** 0.8
    return {"L": qd * p["S"] * CL, "D": qd * p["S"] * CD, "T": T,
            "M": qd * p["S"] * p["c"] * Cm, "qd": qd, "CL": CL,
            "rho": rho}


def derivadas(x, u, p):
    """x' = f(x, u) del modelo longitudinal no lineal."""
    V, a, q, th, h = x
    f = fuerzas(x, u, p)
    g_ = th - a
    m = p["m"]
    Vd = (f["T"] * math.cos(a) - f["D"]) / m - G * math.sin(g_)
    gd = (f["L"] + f["T"] * math.sin(a) - m * G * math.cos(g_)) / m / V
    return np.array([Vd, q - gd, f["M"] / p["Iyy"], q, V*math.sin(g_)])


def equilibrio(V, h, p, gamma=0.0):
    """Vuelo rectilíneo estabilizado con trayectoria gamma (rad).

    Resuelve alfa, de y dt con Newton sobre V' = gamma' = q' = 0.
    """
    z = np.array([0.03, 0.0, 0.5])

    def res(z):
        a, de, dt = z
        x = np.array([V, a, 0.0, a + gamma, h])
        d = derivadas(x, (de, dt), p)
        return np.array([d[0], d[1], d[2]])

    for _ in range(50):
        r = res(z)
        J = np.empty((3, 3))
        for j in range(3):
            e = np.zeros(3)
            e[j] = 1e-6
            J[:, j] = (res(z + e) - res(z - e)) / 2e-6
        paso = np.linalg.solve(J, -r)
        z = z + paso
        if np.max(np.abs(paso)) < 1e-12:
            break
    a, de, dt = z
    return np.array([V, a, 0.0, a + gamma, h]), np.array([de, dt])


def linealizar(x0, u0, p):
    """Jacobianos A = ∂f/∂x y B = ∂f/∂u por diferencias centradas."""
    n, m = len(x0), len(u0)
    A, B = np.empty((n, n)), np.empty((n, m))
    for j in range(n):
        e = np.zeros(n)
        e[j] = 1e-6 * max(1.0, abs(x0[j]))
        A[:, j] = (derivadas(x0 + e, u0, p)
                   - derivadas(x0 - e, u0, p)) / (2 * e[j])
    for j in range(m):
        e = np.zeros(m)
        e[j] = 1e-6
        B[:, j] = (derivadas(x0, u0 + e, p)
                   - derivadas(x0, u0 - e, p)) / (2 * e[j])
    return A, B


def _modo(lam):
    w = abs(lam)
    return {"polo": lam, "wn": w, "zeta": -lam.real / w if w else 1.0,
            "periodo": 2*math.pi/abs(lam.imag) if lam.imag else None}


def modos(A):
    """Corto periodo y fugoide de la matriz A (polos complejos).

    El corto periodo es el par más rápido; el fugoide, el más lento.
    Si solo hay un par complejo (por ejemplo, con un lazo de actitud
    que convierte el fugoide en polos reales), se llama «corto» si
    ω > 0,5 rad/s y «fugoide» si no. Si hay un polo real positivo
    (avión inestable), lo devuelve como «divergente».
    """
    lam = np.linalg.eigvals(A)
    comp = sorted([l for l in lam if l.imag > 1e-9], key=abs)
    reales = sorted([l.real for l in lam if abs(l.imag) <= 1e-9])
    out = {"polos": lam}
    if len(comp) >= 2:
        out["fugoide"], out["corto"] = _modo(comp[0]), _modo(comp[-1])
    elif len(comp) == 1:   # un solo par: se nombra por su frecuencia
        out["corto" if abs(comp[0])>.5 else "fugoide"] = _modo(comp[0])
    out["reales"] = reales
    if reales and reales[-1] > 1e-6:
        s = reales[-1]
        out["divergente"] = {"polo": s, "t_doble": math.log(2) / s}
    return out


def fugoide_lanchester(V):
    """Aproximación de Lanchester: ω = √2·g/V (rad/s), es decir, 2π/T con
    el periodo T de vuelo.fugoide_lanchester (una sola implementación)."""
    from avionica import vuelo
    return 2 * math.pi / vuelo.fugoide_lanchester(V)[0]


def rk4(f, x, u, dt):
    k1 = f(x, u)
    k2 = f(x + 0.5 * dt * k1, u)
    k3 = f(x + 0.5 * dt * k2, u)
    k4 = f(x + dt * k3, u)
    return x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def simular(p, x0, ley, t_fin, dt=0.02):
    """Integra el modelo no lineal; ley(t, x) devuelve u = (de, dt).

    La ley se evalúa una vez por paso (mando muestreado, como en un
    computador digital) y se mantiene durante el paso.
    Devuelve t (N,), X (N, 5) y U (N, 2).
    """
    n = int(round(t_fin / dt)) + 1
    t = np.arange(n) * dt
    X = np.empty((n, 5))
    U = np.empty((n, 2))
    x = np.array(x0, float)
    for i in range(n):
        u = np.array(ley(t[i], x), float)
        X[i], U[i] = x, u
        if i < n - 1:
            x = rk4(lambda xx, uu: derivadas(xx, uu, p), x, u, dt)
    return t, X, U

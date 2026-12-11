"""Filtro de Kalman lineal y modelo INS/GNSS del capítulo 9.

El modelo es el más sencillo que conserva la física del problema: por
cada eje horizontal (norte y este), tres estados

    x = [posición p, velocidad v, sesgo del acelerómetro b]

con p' = v, v' = a_medida - b, y b' = ruido blanco (paseo aleatorio).
La actitud se supone perfecta (los acelerómetros ya dan la aceleración
en ejes norte-este) y se ignora la gravedad y la oscilación de Schuler:
lo que cuenta aquí es cómo crece el error sin GNSS y cómo lo corrige el
filtro. El capítulo de sistemas inerciales trata la mecanización
completa.

Toda magnitud en unidades SI: m, m/s, m/s², s.
"""
import math

import numpy as np

G0 = 9.80665                        # m/s², gravedad normal
R_TIERRA = 6_371_000.0              # m, radio medio (esfera)


def predecir(x, P, F, Q, u=None, B=None):
    """x⁻ = F·x + B·u ;  P⁻ = F·P·Fᵀ + Q."""
    x = F @ x if u is None else F @ x + B @ u
    return x, F @ P @ F.T + Q


def actualizar(x, P, z, H, R):
    """Corrección con la medida z. Devuelve x, P, innovación, S y K.

    Usa la forma de Joseph para P, que conserva la simetría y la
    definición positiva aunque K no sea exactamente la óptima.
    """
    nu = z - H @ x
    S = H @ P @ H.T + R
    K = np.linalg.solve(S.T, (P @ H.T).T).T
    x = x + K @ nu
    I_KH = np.eye(len(x)) - K @ H
    P = I_KH @ P @ I_KH.T + K @ R @ K.T
    return x, P, nu, S, K


def nis(nu, S):
    """Innovación normalizada: νᵀ S⁻¹ ν (χ² de dim(z) grados)."""
    return float(nu @ np.linalg.solve(S, nu))


# --- modelo INS/GNSS de un eje ----------------------------------------
def transicion_eje(dt):
    """Φ exacta de [p, v, b] con v' = a - b."""
    return np.array([[1.0, dt, -dt ** 2 / 2],
                     [0.0, 1.0, -dt],
                     [0.0, 0.0, 1.0]])


def control_eje(dt):
    """B de la aceleración medida."""
    return np.array([[dt ** 2 / 2], [dt], [0.0]])


def ruido_eje(dt, q_a, q_b):
    """Q discreta exacta.

    q_a: densidad espectral del ruido del acelerómetro (m²/s³);
    q_b: densidad del paseo aleatorio del sesgo (m²/s⁵).
    """
    Qa = q_a * np.array([[dt ** 3 / 3, dt ** 2 / 2, 0.0],
                         [dt ** 2 / 2, dt, 0.0],
                         [0.0, 0.0, 0.0]])
    Qb = q_b * np.array([[dt ** 5 / 20, dt ** 4 / 8, -dt ** 3 / 6],
                         [dt ** 4 / 8, dt ** 3 / 3, -dt ** 2 / 2],
                         [-dt ** 3 / 6, -dt ** 2 / 2, dt]])
    return Qa + Qb


def modelo_2d(dt, q_a, q_b, sigma_gnss):
    """F, B, Q, H y R de los dos ejes (estado [pN vN bN pE vE bE])."""
    I2 = np.eye(2)
    F = np.kron(I2, transicion_eje(dt))
    B = np.kron(I2, control_eje(dt))
    Q = np.kron(I2, ruido_eje(dt, q_a, q_b))
    H = np.kron(I2, np.array([[1.0, 0.0, 0.0]]))
    R = sigma_gnss ** 2 * np.eye(2)
    return F, B, Q, H, R


# --- crecimiento del error sin ayudas ---------------------------------
def deriva_sesgo(b, t):
    """Error de posición por un sesgo constante: ½·b·t²."""
    return 0.5 * b * t ** 2


def deriva_velocidad(dv, t):
    """Error de posición por un error inicial de velocidad: δv·t."""
    return dv * t


def sigma_paseo(q_a, t):
    """σ de posición por ruido blanco del acelerómetro: √(q_a·t³/3)."""
    return math.sqrt(q_a * t ** 3 / 3)


def periodo_schuler(r=None, g=G0):
    """Periodo de Schuler (s): el de avionica/inercial.py (R del WGS 84)."""
    from avionica import inercial
    return inercial.periodo_schuler(inercial.R_T if r is None else r, g)


def radio_95_circular(sigma):
    """Radio con el 95 % de un error 2D circular de σ por eje."""
    return sigma * math.sqrt(-2 * math.log(0.05))

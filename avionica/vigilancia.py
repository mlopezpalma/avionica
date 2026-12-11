"""Vigilancia: ecuaciones del radar, ocupación de 1090 MHz y
multilateración. Capítulo 11.

Potencias, ganancias, secciones radar y estaciones son hipotéticas.

API:
  alcance_primario(...)   alcance de un radar primario (ida y vuelta)
  alcance_secundario(...) alcance de un enlace de ida (SSR o ADS-B)
  ganancia_alcance(factor_potencia, primario)  cuánto crece el alcance
  distancia_eco_km(t_us)  distancia a partir del retardo de ida y vuelta
  codigos_modo_a()        4096 códigos de cuatro dígitos octales
  p_sin_solape(n, tasa, dur_s)  probabilidad de un mensaje sin solape
  multilateracion(est, toa, x0)   posición por diferencias de tiempo
"""
import math

import numpy as np

C = 299_792_458.0


def alcance_primario(pt_w, g, lam_m, sigma_m2, pmin_w):
    """Ecuación del radar primario: el eco recorre ida y vuelta.

    Pr = Pt·G²·λ²·σ / ((4π)³·R⁴)  →  R = [Pt·G²·λ²·σ / ((4π)³·Pmin)]^¼
    """
    return (pt_w * g ** 2 * lam_m ** 2 * sigma_m2
            / ((4 * math.pi) ** 3 * pmin_w)) ** 0.25


def alcance_secundario(pt_w, gt, gr, lam_m, pmin_w):
    """Enlace de un solo sentido (Friis): Pr = Pt·Gt·Gr·(λ/4πR)²."""
    return lam_m / (4 * math.pi) * math.sqrt(pt_w * gt * gr / pmin_w)


def ganancia_alcance(factor_potencia, primario=True):
    """Multiplicar la potencia por k multiplica el alcance por k^¼
    (primario, R⁴) o por k^½ (secundario, R²)."""
    return factor_potencia ** (0.25 if primario else 0.5)


def distancia_eco_km(t_us, retardo_fijo_us=0.0):
    """Distancia a partir del tiempo de ida y vuelta (y del retardo fijo
    que añade el transpondedor antes de contestar)."""
    return C * (t_us - retardo_fijo_us) * 1e-6 / 2 / 1000


def codigos_modo_a():
    """Cuatro dígitos de 0 a 7 (tres bits cada uno): 8⁴ códigos."""
    return 8 ** 4


def p_sin_solape(n_aviones, tasa_hz, dur_s):
    """Probabilidad de que un mensaje no se solape con ningún otro.

    Emisiones aleatorias e independientes (modelo ALOHA puro): un
    mensaje de duración τ se pierde si otro empieza en una ventana de
    2τ. Con N − 1 emisores de tasa r: P = exp(−2·(N − 1)·r·τ).
    """
    return math.exp(-2 * (n_aviones - 1) * tasa_hz * dur_s)


def toa(estaciones, pos, sigma_s=0.0, rng=None):
    """Tiempos de llegada (s) a cada estación, con ruido gaussiano."""
    est = np.asarray(estaciones, float)
    d = np.linalg.norm(est - np.asarray(pos, float), axis=1)
    t = d / C
    if sigma_s and rng is not None:
        t = t + rng.normal(0, sigma_s, len(t))
    return t


def multilateracion(estaciones, tiempos, x0, iter_max=20):
    """Posición a partir de diferencias de tiempo de llegada (TDOA).

    Mínimos cuadrados de Gauss-Newton sobre las diferencias respecto a
    la primera estación: no hace falta saber cuándo emitió el avión.
    """
    est = np.asarray(estaciones, float)
    dd = (np.asarray(tiempos) - tiempos[0])[1:] * C
    x = np.asarray(x0, float).copy()
    for _ in range(iter_max):
        r = np.linalg.norm(est - x, axis=1)
        f = (r[1:] - r[0]) - dd
        u = (x - est) / r[:, None]
        J = u[1:] - u[0]
        dx = np.linalg.lstsq(J, -f, rcond=None)[0]
        x += dx
        if np.linalg.norm(dx) < 1e-4:
            break
    return x


def gdop(estaciones, pos):
    """Dilución geométrica de la precisión de la TDOA: cuánto se
    amplifica el error de distancia al pasar a posición."""
    est = np.asarray(estaciones, float)
    r = np.linalg.norm(est - pos, axis=1)
    u = (pos - est) / r[:, None]
    J = u[1:] - u[0]
    n = len(est) - 1
    cov_dd = np.eye(n) + np.ones((n, n))   # diferencias con la 0
    q = np.linalg.inv(J.T @ np.linalg.inv(cov_dd) @ J)
    return math.sqrt(np.trace(q))

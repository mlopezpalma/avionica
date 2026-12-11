"""Ciberseguridad aeronáutica con números: autenticar ADS-B, verificar
una posición por diferencias de tiempo de llegada (TDOA) y detectar
una suplantación de GNSS con la inercial.

Hipótesis:
- ADS-B 1090ES: mensaje de 112 bits a 1 Mbit/s con un preámbulo de
  8 µs; el campo de datos útiles (ME) tiene 56 bits.
- TDOA: receptores en tierra sincronizados, propagación en línea
  recta a la velocidad de la luz, ruido de tiempo gaussiano.
- Inercial: canal horizontal con un sesgo de acelerómetro constante y
  tiempos cortos frente al periodo de Schuler (unos 84 min), de modo
  que su error crece como ½·b·t². Los sesgos y ruidos son hipotéticos,
  del orden de magnitud que se suele citar para cada clase de equipo.
"""
import math

import numpy as np

C = 299_792_458.0          # m/s
BITS_MENSAJE = 112
BITS_ME = 56
PREAMBULO_US = 8.0
DURACION_US = PREAMBULO_US + BITS_MENSAJE * 1.0   # 1 µs por bit


# --- autenticar ADS-B -----------------------------------------------
def mensajes_extra(bits_autenticador, bits_utiles=BITS_ME):
    """Mensajes ADS-B adicionales para llevar un autenticador."""
    return math.ceil(bits_autenticador / bits_utiles)


def ocupacion(aviones, mensajes_s, duracion_us=DURACION_US):
    """Fracción del tiempo que el canal de 1090 MHz está ocupado."""
    return aviones * mensajes_s * duracion_us * 1e-6


def sin_colision(aviones, mensajes_s, duracion_us=DURACION_US):
    """Probabilidad de que un mensaje no se solape con otro (ALOHA
    puro: emisiones de Poisson sin coordinación)."""
    g = ocupacion(aviones, mensajes_s, duracion_us)
    return math.exp(-2 * g)


# --- verificar una posición por TDOA --------------------------------
def tdoa(pos, receptores):
    """Diferencias de tiempo de llegada (s) respecto al receptor 0."""
    pos = np.asarray(pos, float)
    t = np.linalg.norm(np.asarray(receptores, float) - pos, axis=1) / C
    return t[1:] - t[0]


def residuo_tdoa(declarada, medida, receptores, sigma_t):
    """χ² de la posición declarada frente a las TDOA medidas.

    Si el emisor está donde dice, el estadístico sigue una χ² con
    tantos grados de libertad como diferencias (aproximación que ignora
    la correlación de las diferencias por el receptor común).
    """
    r = np.asarray(medida) - tdoa(declarada, receptores)
    return float(np.sum((r / sigma_t) ** 2))


# --- suplantación de GNSS frente a la inercial ----------------------
def t_deteccion(a, sigma_b, sigma_g, k):
    """Tiempo (s) en que la deriva de un suplantador que arrastra con
    aceleración a supera el umbral k·σ de la prueba INS frente a GNSS.

    ½·a·t² = k·√(σ_g² + (½·σ_b·t²)²). Si a ≤ k·σ_b no hay solución: el
    suplantador se esconde en la deriva de la inercial.
    """
    if a <= k * sigma_b:
        return math.inf
    return (4 * k ** 2 * sigma_g ** 2
            / (a ** 2 - (k * sigma_b) ** 2)) ** 0.25


def montecarlo_deteccion(a, sigma_b, sigma_g, k, t_max=600, dt=1.0,
                         n=2000, semilla=21):
    """Simula n vuelos y devuelve la fracción detectada antes de t_max
    y la mediana del tiempo de detección (s) de los detectados."""
    rng = np.random.default_rng(semilla)
    t = np.arange(dt, t_max + dt / 2, dt)
    b = rng.normal(0, sigma_b, (n, 1))
    ruido = rng.normal(0, sigma_g, (n, t.size))
    d = 0.5 * a * t ** 2 + ruido - 0.5 * b * t ** 2
    umbral = k * np.sqrt(sigma_g ** 2 + (0.5 * sigma_b * t ** 2) ** 2)
    sup = np.abs(d) > umbral
    det = sup.any(axis=1)
    idx = sup.argmax(axis=1)
    tiempos = t[idx[det]]
    return {"fraccion": float(det.mean()),
            "mediana_s": float(np.median(tiempos)) if det.any()
            else math.inf}


def deriva(a, t):
    """Desplazamiento (m) que el suplantador ha impuesto a los t s."""
    return 0.5 * a * t ** 2

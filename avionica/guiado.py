"""Guiado del piloto automático: giros, captura de altitud y enderezada.

Fórmulas de cinemática (sin datos de ningún avión real):
  giro coordinado     ψ' = g·tan(φ)/V,  R = V²/(g·tan φ)
  giro de régimen 1   3 °/s (dos minutos para 360°)
  senda de planeo     h' = −V·sin(γ)
  captura de altitud  empieza cuando |Δh| ≤ tau·|h'|
  enderezada          h' = −(h − h_obj)/tau  (aproximación exponencial)
"""
import math

from avionica import vuelo as _V
from avionica.atmosfera import G0 as G

# El giro coordinado y el factor de carga tienen una sola implementación,
# la del capítulo 2 (avionica/vuelo.py); aquí se reexportan con el nombre
# que usa el capítulo 19.


def alabeo_para_giro(V, psi_punto):
    """Alabeo (rad) para girar a psi_punto (rad/s) con V (m/s)."""
    return math.atan(V * psi_punto / G)


def radio_giro(V, phi):
    """Radio de giro (m) con alabeo phi (rad): vuelo.radio_viraje."""
    return _V.radio_viraje(V, phi)


def factor_carga(phi):
    """n = 1/cos(φ) en giro coordinado y nivelado: vuelo.factor_carga."""
    return _V.factor_carga(phi)


def senda(V, gamma_grados=3.0):
    """Velocidad vertical (m/s, positiva hacia abajo) en la senda."""
    return V * math.sin(math.radians(gamma_grados))


def altura_captura(h_punto, tau):
    """Distancia a la altitud objetivo (m) a la que empieza la captura.

    Si la ley de captura es h' = −Δh/tau, empezar cuando
    |Δh| = tau·|h'| evita el salto de velocidad vertical.
    """
    return tau * abs(h_punto)


def enderezada(h0, vz0, vz_toma):
    """Ley exponencial de enderezada.

    h0: altura (m) a la que empieza; vz0: velocidad de descenso (m/s,
    positiva) al empezar; vz_toma: la que se quiere en la toma.
    La ley h' = −(h − h_obj)/tau con h_obj < 0 da en la toma
    vz = −h_obj/tau. Devuelve tau (s), h_obj (m) y el tiempo hasta la
    toma (s).
    """
    # inicio: vz0 = (h0 − h_obj)/tau; toma: vz_toma = −h_obj/tau
    tau = h0 / (vz0 - vz_toma)
    h_obj = -vz_toma * tau
    t = tau * math.log((h0 - h_obj) / (0.0 - h_obj))
    return {"tau": tau, "h_obj": h_obj, "t_toma": t}


def distancia_enderezada(V, t):
    """Distancia recorrida (m) durante la enderezada a V constante."""
    return V * t

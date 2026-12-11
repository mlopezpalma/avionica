"""Objetivos de seguridad por hora de vuelo y redundancia.

Clasificación y probabilidades: AMC 25.1309 (EASA, CS-25) y
AC 25.1309-1B (FAA, 2024). Niveles de garantía: ARP4754B y DO-178C.
Las tasas de fallo de los ejemplos son hipotéticas.
"""
import math

# condición de fallo -> (probabilidad máxima por hora de vuelo, DAL)
OBJETIVOS = {
    "sin efecto": (None, "E"),
    "menor": (1e-3, "D"),
    "mayor": (1e-5, "C"),
    "peligrosa": (1e-7, "B"),
    "catastrófica": (1e-9, "A"),
}


def eventos_esperados(p_hora, aviones, horas_anio, anios):
    """Número medio de sucesos en la vida de una flota."""
    return p_hora * aviones * horas_anio * anios


def al_menos_uno(n_medio):
    """P(al menos un suceso) si los sucesos siguen una Poisson."""
    return 1 - math.exp(-n_medio)


def p_fallo(lam, t):
    """Probabilidad de que un canal de tasa lam (1/h) falle en t h."""
    return 1 - math.exp(-lam * t)


def p_perdida(lam, t, n, beta=0.0):
    """Pérdida de la función con n canales iguales en un vuelo de t h.

    Modelo de factor beta: una fracción beta de la tasa es de causa
    común y tumba todos los canales a la vez; el resto es
    independiente. Sin reparación en vuelo.
    """
    p_ind = p_fallo((1 - beta) * lam, t) ** n
    p_cc = p_fallo(beta * lam, t) if n > 1 else 0.0
    if n == 1:
        return p_fallo(lam, t)
    return 1 - (1 - p_ind) * (1 - p_cc)


def por_hora(p_vuelo, t):
    """Probabilidad media por hora de vuelo (AMC 25.1309)."""
    return p_vuelo / t

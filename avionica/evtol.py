"""eVTOL, propulsión distribuida, pruebas estadísticas y piloto único:
las cuentas de las tendencias.

- Potencia en estacionario por cantidad de movimiento (la de
  avionica.dron) y en crucero por la polar: P = W·V / (L/D) / η.
- Propulsión distribuida: la función se pierde si fallan más rotores
  de los que el control puede compensar (k de n), con causa común.
- Pruebas de un componente con aprendizaje automático: cuántos casos
  independientes sin fallo hacen falta para afirmar una tasa con una
  confianza dada.
Todas las aeronaves y tasas de los ejemplos son hipotéticas.
"""
import math

from avionica import atmosfera as ISA
from avionica import dron as D


def potencia_crucero(masa, v, l_d, eta):
    """Potencia eléctrica (W) en crucero horizontal a velocidad v."""
    return masa * ISA.G0 * v / (l_d * eta)


def potencia_estacionario(masa, area, rho, fm, eta):
    return D.potencia_estacionario(masa, area, rho, fm, eta)


def potencia_por_peso_ideal(carga_disco, rho):
    """P/T ideal (W/N) en estacionario: √(DL / 2ρ)."""
    return math.sqrt(carga_disco / (2 * rho))


def binom_cola(n, m, p):
    """P(fallan m o más de n unidades independientes de prob. p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i)
               for i in range(m, n + 1))


def perdida_k_de_n(lam, t, n, k, beta=0.0):
    """Probabilidad de perder la función en un vuelo de t h si hacen
    falta k de n unidades de tasa lam (1/h); beta: fracción de causa
    común que tumba todas a la vez."""
    p = 1 - math.exp(-(1 - beta) * lam * t)
    q = binom_cola(n, n - k + 1, p)
    c = 1 - math.exp(-beta * lam * t) if n > 1 else 0.0
    return 1 - (1 - q) * (1 - c)


def casos_sin_fallo(p0, confianza=0.95):
    """Casos independientes sin fallo para afirmar p ≤ p0 (≈ 3/p0
    al 95 %: la «regla del tres»)."""
    return math.log(1 - confianza) / math.log1p(-p0)


def piloto_unico(lam_incap, q_respaldo):
    """Pérdida por hora si el piloto queda incapacitado con tasa
    lam_incap (1/h) y el respaldo automático falla con prob. q."""
    return lam_incap * q_respaldo

"""Geometría del computador de gestión de vuelo (capítulo 9).

Navegación lateral sobre una Tierra esférica de radio medio (un FMS
real trabaja sobre el elipsoide WGS-84; la diferencia es de unas
décimas de punto porcentual y no cambia el razonamiento):
  distancia y rumbo inicial de gran círculo, error lateral a un tramo,
  radio y anticipación de un giro «fly-by», y trayectoria vertical.
Presupuesto de error de la navegación basada en prestaciones (PBN):
  TSE = √(NSE² + FTE² + PDE²), con valores al 95 %.

Unidades: metros, segundos y grados en la interfaz; NM y kt solo con
las funciones de conversión.
"""
import math

R_TIERRA = 6_371_000.0              # m, radio medio
G0 = 9.80665                        # m/s²
NM = 1852.0                         # m
KT = NM / 3600                      # m/s
FT = 0.3048                         # m


def distancia(lat1, lon1, lat2, lon2, r=R_TIERRA):
    """Distancia de gran círculo (m), fórmula del semiverseno."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) \
        * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def rumbo_inicial(lat1, lon1, lat2, lon2):
    """Rumbo verdadero inicial del gran círculo (grados, 0-360)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) \
        * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360


def error_lateral(lat1, lon1, lat2, lon2, lat, lon, r=R_TIERRA):
    """Distancia (m) al gran círculo 1→2; positiva a la derecha."""
    d13 = distancia(lat1, lon1, lat, lon, r) / r
    t13 = math.radians(rumbo_inicial(lat1, lon1, lat, lon))
    t12 = math.radians(rumbo_inicial(lat1, lon1, lat2, lon2))
    return math.asin(math.sin(d13) * math.sin(t13 - t12)) * r


def radio_giro(v_ms, alabeo_deg, g=G0):
    """Radio de un giro coordinado: R = V² / (g·tan φ) (vuelo.radio_viraje)."""
    from avionica import vuelo
    return vuelo.radio_viraje(v_ms, math.radians(alabeo_deg)) * G0 / g


def alabeo_regimen(v_ms, regimen_deg_s=3.0, g=G0):
    """Alabeo de un giro a régimen dado: tan φ = V·ω / g (grados)."""
    w = math.radians(regimen_deg_s)
    return math.degrees(math.atan(v_ms * w / g))


def anticipacion(radio_m, cambio_rumbo_deg):
    """Distancia antes del punto «fly-by» a la que empieza el giro."""
    return radio_m * math.tan(math.radians(cambio_rumbo_deg) / 2)


def recorte_giro(radio_m, cambio_rumbo_deg):
    """Distancia del arco al punto de recorrido: R·(1/cos(Δψ/2) − 1)."""
    mitad = math.radians(cambio_rumbo_deg) / 2
    return radio_m * (1 / math.cos(mitad) - 1)


def distancia_descenso(dh_m, angulo_deg=3.0):
    """Distancia horizontal para bajar dh con una senda dada."""
    return dh_m / math.tan(math.radians(angulo_deg))


def velocidad_vertical(v_suelo_ms, angulo_deg=3.0):
    """Velocidad vertical (m/s) de una senda de ángulo dado."""
    return v_suelo_ms * math.tan(math.radians(angulo_deg))


def tse(nse, fte, pde=0.0):
    """Error total del sistema al 95 %, suma cuadrática."""
    return math.sqrt(nse ** 2 + fte ** 2 + pde ** 2)


def nse_admisible(rnp, fte, pde=0.0):
    """NSE máximo al 95 % que deja TSE ≤ RNP (mismas unidades)."""
    resto = rnp ** 2 - fte ** 2 - pde ** 2
    return math.sqrt(resto) if resto > 0 else 0.0

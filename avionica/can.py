"""CAN clásico en aviación (ARINC 825 usa identificadores de 29 bits).

Longitud de trama en el peor caso de relleno de bits: tras cinco bits
iguales el emisor inserta uno contrario, así que en el peor caso hay
un bit de relleno cada cuatro de la parte que se rellena. Para s bytes
de datos y g bits rellenables de control (34 con identificador de
11 bits, 54 con 29), más 13 bits que no se rellenan:

    bits = g + 8s + 13 + floor((g + 8s − 1) / 4)

La deducción está en el capítulo; el análisis de tiempos de respuesta
de CAN revisado es el de Davis, Burns, Bril y Lukkien (2007).
"""
import math

G = {11: 34, 29: 54}
FIJOS = 13


def bits_trama(s, id_bits=29, peor=True):
    if not 0 <= s <= 8:
        raise ValueError("CAN clásico: de 0 a 8 bytes")
    g = G[id_bits]
    relleno = (g + 8 * s - 1) // 4 if peor else 0
    return g + 8 * s + FIJOS + relleno


def tiempo_trama(s, velocidad, id_bits=29, peor=True):
    return bits_trama(s, id_bits, peor) / velocidad


def carga(mensajes, velocidad, id_bits=29):
    """mensajes = [(bytes, periodo en s)] -> ocupación del bus."""
    return sum(tiempo_trama(s, velocidad, id_bits) / t
               for s, t in mensajes)


def respuesta(mensajes, i, velocidad, id_bits=29):
    """Tiempo de respuesta en el peor caso del mensaje i (prioridad
    por orden de la lista: el 0 es el más prioritario), sin fluctuación
    de cola. Iteración clásica: bloqueo por la trama más larga de menor
    prioridad más interferencia de las de mayor prioridad.

    Devuelve None si no converge antes de su periodo.
    """
    c = [tiempo_trama(s, velocidad, id_bits) for s, _ in mensajes]
    t = [p for _, p in mensajes]
    tau = 1 / velocidad
    b = max(c[i + 1:], default=0.0)
    w = b
    for _ in range(1000):
        nuevo = b + sum(math.ceil((w + tau) / t[k]) * c[k]
                        for k in range(i))
        if nuevo + c[i] > t[i]:
            return None
        if math.isclose(nuevo, w):
            return w + c[i]
        w = nuevo
    return None

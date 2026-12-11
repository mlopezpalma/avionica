"""AFDX (ARINC 664 parte 7): tramas, enlaces virtuales y latencias.

Datos públicos (Gutiérrez, Palencia y González Harbour, Universidad de
Cantabria, que citan la norma): BAG potencia de 2 entre 1 y 128 ms;
trama Ethernet de 64 a 1518 bytes (carga útil AFDX de 1 a 1471);
preámbulo e inicio de trama 8 bytes y hueco entre tramas 12; jitter
del sistema final acotado por 40 µs + Σ(20 + Lmax)·8/Nbw ≤ 500 µs.
La latencia tecnológica de los conmutadores de los ejemplos es
SUPUESTA: es un parámetro del equipo concreto.
"""
import math

NBW = 100_000_000            # bit/s por enlace
CABECERAS = 14 + 20 + 8      # MAC, IP y UDP
SN = 1                        # número de secuencia
FCS = 4
PREAMBULO = 8                 # preámbulo e inicio de trama
IFG = 12                      # hueco entre tramas
UTIL_MIN, UTIL_MAX = 17, 1471
BAGS_MS = [1, 2, 4, 8, 16, 32, 64, 128]
JITTER_FIJO = 40e-6           # s
JITTER_MAX = 500e-6           # s


def trama(util):
    """Bytes de la trama Ethernet (64 a 1518) para una carga útil."""
    if not 1 <= util <= UTIL_MAX:
        raise ValueError("carga útil AFDX entre 1 y 1471 bytes")
    return max(util, UTIL_MIN) + CABECERAS + SN + FCS


def en_linea(lmax):
    """Bytes que ocupa una trama en el cable: con preámbulo y hueco."""
    return lmax + PREAMBULO + IFG


def t_trama(lmax, nbw=NBW):
    return en_linea(lmax) * 8 / nbw


def ancho_vl(lmax, bag_ms):
    """Ancho de banda reservado por un enlace virtual, en bit/s."""
    return en_linea(lmax) * 8 / (bag_ms / 1000)


def jitter_es(lmaxs, nbw=NBW):
    """Cota del jitter de salida de un sistema final (ARINC 664 P7)."""
    return JITTER_FIJO + sum(en_linea(x) * 8 for x in lmaxs) / nbw


def cota_puerto(flujos, latencia, nbw=NBW):
    """Cálculo de red en un puerto FIFO de servicio tasa-latencia.

    flujos: [(b, r)] con ráfaga b en bits y tasa r en bit/s (curva de
    llegada b + r·t). Servicio: nbw·(t − latencia) a partir de
    latencia. Cota del retardo: latencia + Σb/nbw, válida si Σr < nbw.
    Devuelve (retardo, ráfagas de salida b + r·retardo).
    """
    if sum(r for _, r in flujos) >= nbw:
        raise ValueError("puerto saturado: la suma de tasas no cabe")
    d = latencia + sum(b for b, _ in flujos) / nbw
    return d, [b + r * d for b, r in flujos]

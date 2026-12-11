"""Buses y cableado de una cabina: federada (ARINC 429) frente a IMA.

ARINC 429: palabras de 32 bits, 12,5 o 100 kbit/s, hueco mínimo de
4 tiempos de bit entre palabras, un emisor y hasta 20 receptores por
par trenzado. AFDX (ARINC 664 parte 7): Ethernet conmutada a
100 Mbit/s con dos redes, A y B.
"""
import json
import math
from pathlib import Path

A429_ALTA = 100_000      # bit/s
A429_BAJA = 12_500       # bit/s
BITS_PALABRA = 32
HUECO = 4                # tiempos de bit nulos entre palabras
MAX_RECEPTORES = 20
AFDX = 100_000_000       # bit/s por enlace
REDES_AFDX = 2           # A y B

DATOS = Path(__file__).resolve().parents[1] / "datos"


def palabras_max(velocidad):
    """Palabras por segundo que caben en un bus 429."""
    return velocidad / (BITS_PALABRA + HUECO)


def palabras_s(parametros):
    """Palabras por segundo que emite un equipo."""
    return sum(p["hz"] * p.get("palabras", 1) for p in parametros)


def buses_emisor(n_receptores):
    """Pares 429 que necesita un emisor para llegar a n receptores."""
    return math.ceil(n_receptores / MAX_RECEPTORES)


def malla_429(n):
    """Pares 429 para que n equipos se hablen todos con todos."""
    return n * buses_emisor(n - 1)


def enlaces_afdx(n):
    """Enlaces de n equipos a los conmutadores de las redes A y B."""
    return n * REDES_AFDX


def cargar_cabina(nombre="cabina_didactica.json"):
    return json.loads((DATOS / nombre).read_text(encoding="utf-8"))


def analizar(cabina, margen=0.5):
    """Velocidad, carga y pares de cada emisor de la cabina.

    margen: fracción máxima de la capacidad que se acepta ocupar
    (deja sitio para crecer; 0,5 es una regla de diseño del libro).
    """
    filas = []
    for e in cabina["emisores"]:
        w = palabras_s(e["parametros"])
        vel = A429_BAJA
        if w > margen * palabras_max(A429_BAJA):
            vel = A429_ALTA
        filas.append({
            "equipo": e["equipo"],
            "palabras_s": w,
            "velocidad": vel,
            "carga": w / palabras_max(vel),
            "receptores": len(e["receptores"]),
            "pares": buses_emisor(len(e["receptores"])),
            "cabe": w <= margen * palabras_max(vel),
        })
    return filas

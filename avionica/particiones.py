"""Particiones temporales al estilo ARINC 653: plan y peor caso.

Cada partición tiene un periodo y un presupuesto de procesador por
periodo. El sistema operativo repite un marco mayor (el mínimo común
múltiplo de los periodos) con ventanas fijas. Aquí se construye un
plan sencillo (ventanas lo antes posible, por orden de periodo) y se
mide lo que importa a una aplicación: el uso, el mayor hueco sin
procesador y el tiempo de respuesta de un trabajo que llega en el
peor instante. Las particiones de los ejemplos son inventadas.
"""
import math
from functools import reduce


def marco_mayor(periodos):
    return reduce(math.lcm, periodos)


def uso(particiones):
    return sum(p["presupuesto"] / p["periodo"] for p in particiones)


def plan(particiones, cambio=0):
    """Ventanas [(inicio, duración, nombre)] en un marco mayor.

    Tiempos enteros (por ejemplo, en décimas de ms). cambio: tiempo
    de cambio de partición que se gasta antes de cada ventana.
    """
    mm = marco_mayor([p["periodo"] for p in particiones])
    libre = [True] * mm
    ventanas = []
    for p in sorted(particiones, key=lambda q: q["periodo"]):
        for k in range(mm // p["periodo"]):
            ini, fin = k * p["periodo"], (k + 1) * p["periodo"]
            falta, t, trozo = p["presupuesto"] + cambio, ini, None
            while falta and t < fin:
                if libre[t]:
                    libre[t] = False
                    falta -= 1
                    trozo = trozo or [t, 0]
                    trozo[1] += 1
                elif trozo:
                    ventanas.append((trozo[0], trozo[1], p["nombre"]))
                    trozo = None
                t += 1
            if falta:
                raise ValueError(f"{p['nombre']} no cabe en su periodo")
            ventanas.append((trozo[0], trozo[1], p["nombre"]))
    return sorted(ventanas), mm


def hueco_max(ventanas, mm, nombre):
    """Mayor intervalo (circular) sin ventanas de la partición."""
    mias = sorted((i, i + d) for i, d, n in ventanas if n == nombre)
    huecos = [b[0] - a[1] for a, b in zip(mias, mias[1:])]
    huecos.append(mias[0][0] + mm - mias[-1][1])
    return max(huecos)


def respuesta(ventanas, mm, nombre, trabajo):
    """Peor tiempo desde que llega un trabajo de `trabajo` unidades de
    procesador hasta que termina, si solo avanza en las ventanas de su
    partición. Se prueba la llegada justo al final de cada ventana."""
    mias = sorted((i, i + d) for i, d, n in ventanas if n == nombre)
    peor = 0
    for _, llegada in mias:
        falta, vuelta = trabajo, 0
        while falta > 0:
            for a, b in mias:
                a, b = a + vuelta * mm, b + vuelta * mm
                if b <= llegada:
                    continue
                hecho = min(falta, b - max(a, llegada))
                falta -= hecho
                if falta <= 0:
                    peor = max(peor, max(a, llegada) + hecho - llegada)
                    break
            vuelta += 1
    return peor

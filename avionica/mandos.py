"""Mandos de vuelo eléctricos: estabilidad, leyes, límites y votación.

Piezas del capítulo 18. Todo es didáctico: las ganancias, los ángulos
de protección y los umbrales son HIPOTÉTICOS, no los de ningún avión.

  margen_estatico(Cma, CLa)      margen estático en fracción de cuerda
  t_doble(s)                     tiempo en doblar amplitud (s)
  inicio_limite(R, A)            ω a la que un actuador de velocidad
                                 máxima R empieza a saturar con
                                 amplitud A (rad/s)
  LeyCabeceo                     orden de velocidad de cabeceo con
                                 realimentación de alfa y q
  proteger_alfa(qc, alfa, ...)   limita la orden para no pasar de
                                 alfa máxima
  MonitorDos                     promedio de dos sensores con monitor
                                 y memorización (modelo simplificado)
  Las votaciones de tres canales están en avionica.control.
"""
import math

from avionica import control as C


def margen_estatico(Cma, CLa):
    """Distancia del centro de gravedad al punto neutro, en cuerdas.

    Cm_alfa = −CL_alfa·(h_n − h): positivo = estable.
    """
    return -Cma / CLa


def t_doble(s):
    """Tiempo (s) en que se dobla una perturbación (polo real s > 0)."""
    return math.log(2) / s


def inicio_limite(R, A):
    """Frecuencia (rad/s) a la que una senoide de amplitud A satura un
    actuador de velocidad máxima R: la derivada máxima es A·ω."""
    return R / A


class LeyCabeceo:
    """Orden de velocidad de cabeceo (rate command, attitude hold).

    de = de0 + ka·(alfa − alfa0) − PI(qc − q)
    El término en alfa hace las veces de estabilidad estática
    artificial; el PI en q da la respuesta y mantiene la actitud
    cuando la orden es cero. Signo: de > 0 baja el morro.
    """

    def __init__(self, de0, alfa0, ka=1.0, kq=1.0, ki=1.0, dt=0.02):
        self.de0, self.alfa0, self.ka = de0, alfa0, ka
        self.pi = C.PID(kq, ki, 0.0, dt)

    def __call__(self, qc, alfa, q):
        return (self.de0 + self.ka * (alfa - self.alfa0)
                - self.pi(qc - q))


def proteger_alfa(qc, alfa, alfa_max, k=1.0, q_min=math.radians(-6)):
    """Orden de cabeceo protegida: nunca pide más q de la que deja
    llegar a alfa_max con la ley q = k·(alfa_max − alfa)."""
    return max(q_min, min(qc, k * (alfa_max - alfa)))


class MonitorDos:
    """Promedio de dos sensores con monitor de discrepancia.

    Modelo didáctico SIMPLIFICADO, inspirado en la descripción pública
    del ATSB (QF72), no el algoritmo real: si |a1 − a2| > umbral,
    congela la salida durante «memoria» segundos; al acabar, toma el
    promedio del instante y vuelve a vigilar desde ahí.
    """

    def __init__(self, umbral, memoria, dt):
        self.umbral, self.n = umbral, int(round(memoria / dt))
        self.cuenta, self.salida = 0, None

    def __call__(self, a1, a2):
        media = 0.5 * (a1 + a2)
        if self.salida is None:
            self.salida = media
        if self.cuenta > 0:
            self.cuenta -= 1
            if self.cuenta == 0:          # fin de la memorización:
                self.salida = media       # acepta el dato del instante
            return self.salida
        if abs(a1 - a2) > self.umbral:
            self.cuenta = self.n          # congela la última salida
            return self.salida
        self.salida = media
        return self.salida

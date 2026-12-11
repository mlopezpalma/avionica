"""Piezas de control digital para los capítulos 18 y 19.

  PID              regulador discreto con saturación y antiwindup
  Actuador         primer orden con límite de velocidad y de recorrido
  voto_medio(...)  selección del valor medio de tres canales
  respuesta(...)   sobrepaso, tiempo de subida y de establecimiento
  margenes(...)    márgenes de ganancia y de fase de un lazo L(jω)

Todo es determinista y sin dependencias fuera de NumPy.
"""
import math

import numpy as np


class PID:
    """u = kp·e + ki·∫e + kd·e', muestreado cada dt, con saturación.

    Antiwindup por integración condicional: si la salida está saturada
    y el error empuja hacia la saturación, el integrador no acumula.
    """

    def __init__(self, kp, ki=0.0, kd=0.0, dt=0.02, lim=math.inf):
        self.kp, self.ki, self.kd, self.dt, self.lim = (kp, ki, kd,
                                                        dt, lim)
        self.i, self.e_ant = 0.0, None

    def __call__(self, e, de=None):
        if de is None:
            de = 0 if self.e_ant is None else (e - self.e_ant) / self.dt
        self.e_ant = e
        u = self.kp * e + self.ki * self.i + self.kd * de
        sat = max(-self.lim, min(self.lim, u))
        if sat == u or (u > 0) != (e > 0):
            self.i += e * self.dt
        return sat


class Actuador:
    """Servo de primer orden (constante tau) con límites.

    vmax: velocidad máxima (unidad/s); pmax: recorrido máximo.
    Con tau = 0 es un limitador de velocidad puro.
    """

    def __init__(self, tau=0.05, vmax=math.inf, pmax=math.inf, x0=0.0):
        self.tau, self.vmax, self.pmax, self.x = tau, vmax, pmax, x0

    def paso(self, orden, dt):
        orden = max(-self.pmax, min(self.pmax, orden))
        v = (orden - self.x) / self.tau if self.tau > 0 else \
            (orden - self.x) / dt
        v = max(-self.vmax, min(self.vmax, v))
        self.x += v * dt
        return self.x


def voto_medio(a, b, c):
    """Valor medio de tres canales: un canal loco no pasa."""
    return sorted((a, b, c))[1]


def voto_promedio(a, b, c):
    """Promedio de tres canales: un canal loco arrastra un tercio."""
    return (a + b + c) / 3.0


def respuesta(t, y, y0, yf, banda=0.05):
    """Métricas de un escalón de y0 a yf.

    sobrepaso: fracción del salto; subida: del 10 % al 90 %;
    establecimiento: último instante fuera de la banda (± banda·salto).
    """
    t, y = np.asarray(t), np.asarray(y)
    salto = yf - y0
    z = (y - y0) / salto
    sob = max(0.0, float(np.max(z)) - 1.0)
    try:
        t10 = t[np.argmax(z >= 0.1)]
        t90 = t[np.argmax(z >= 0.9)]
        sub = float(t90 - t10) if np.any(z >= 0.9) else math.nan
    except ValueError:
        sub = math.nan
    fuera = np.nonzero(np.abs(z - 1.0) > banda)[0]
    k = fuera[-1] + 1 if len(fuera) else 0
    est = float(t[k]) if k < len(t) else math.nan
    return {"sobrepaso": sob, "subida": sub, "establecimiento": est,
            "final": float(y[-1])}


def margenes(L, w=None):
    """Márgenes de un lazo abierto L(jω) dado como función de ω.

    Devuelve el margen de fase (grados) en el cruce de ganancia unidad,
    el margen de ganancia (dB) en el cruce de fase −180° y ambas ω.
    """
    if w is None:
        w = np.logspace(-3, 3, 20000)
    H = np.array([L(x) for x in w])
    mag = np.abs(H)
    fase = np.unwrap(np.angle(H))
    out = {"mf": math.nan, "wc": math.nan, "mg_db": math.inf,
           "w180": math.nan}
    i = np.nonzero((mag[:-1] >= 1) & (mag[1:] < 1))[0]
    if len(i):
        k = i[0]
        out["wc"] = float(w[k])
        out["mf"] = float(180 + math.degrees(fase[k]))
    j = np.nonzero((fase[:-1] > -math.pi) & (fase[1:] <= -math.pi))[0]
    if len(j):
        k = j[0]
        out["w180"] = float(w[k])
        out["mg_db"] = float(-20 * math.log10(mag[k]))
    return out

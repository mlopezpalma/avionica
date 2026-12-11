"""Sistema de datos de aire de un dron: el proyecto integrador.

Cada función dice en su documentación qué requisitos implementa
(«Implementa: ADC-A-01»); avionica/trazabilidad.py lee esas marcas.
Requisitos: datos/proyecto24/requisitos.json (inventados).

Física: atmósfera ISA (avionica.atmosfera) y flujo subsónico
compresible e isentrópico, con γ = 1,4:
  qc = p·[(1 + 0,2·M²)^3,5 − 1]    (presión de impacto)
  CAS = a0·√(5·[(qc/p0 + 1)^(2/7) − 1])
  M   = √(5·[(qc/p + 1)^(2/7) − 1]),  TAS = M·√(γ·R·T)
"""
import math

from avionica import atmosfera as ISA

P_MIN, P_MAX = 30_000.0, 110_000.0     # Pa, rango del sensor estático
QC_MAX = 4_000.0                       # Pa, rango del diferencial
VIENTO_MAX = 15.0                      # m/s, viento máximo admitido
T_CONFIRMA = 1.0                       # s, persistencia del monitor


def altitud(p):
    """Altitud de presión (m) a partir de la presión estática (Pa).

    Implementa: ADC-A-01
    """
    return ISA.altitud_presion(p)


def cas(qc):
    """Velocidad calibrada (m/s) a partir de la presión de impacto.

    Implementa: ADC-A-02
    """
    qc = max(qc, 0.0)
    return ISA.A0 * math.sqrt(5 * ((qc / ISA.P0 + 1) ** (2 / 7) - 1))


def mach(qc, p):
    """Número de Mach subsónico a partir de qc y p.

    Implementa: ADC-A-03
    """
    qc = max(qc, 0.0)
    return math.sqrt(5 * ((qc / p + 1) ** (2 / 7) - 1))


def tas(qc, p, t_k):
    """Velocidad verdadera (m/s) con la temperatura del aire (K).

    Implementa: ADC-A-03
    """
    return mach(qc, p) * math.sqrt(ISA.GAMMA * ISA.R * t_k)


def qc_de_mach(m, p):
    """Presión de impacto (Pa) para un Mach y una presión dados (la
    usan las pruebas y el simulador del registro)."""
    return p * ((1 + 0.2 * m * m) ** 3.5 - 1)


def valido(p, qc):
    """Marca de validez por rango de los sensores.

    Implementa: ADC-A-04
    """
    return P_MIN <= p <= P_MAX and -50.0 <= qc <= QC_MAX


class Monitor:
    """Coherencia de la TAS con la velocidad sobre el suelo del GNSS.

    Si |TAS − GS| supera el viento máximo durante T_CONFIRMA s, la
    velocidad se marca inválida y se queda inválida (enclavada).

    Implementa: ADC-A-05
    """

    def __init__(self, viento_max=VIENTO_MAX, t_confirma=T_CONFIRMA):
        self.viento_max, self.t_confirma = viento_max, t_confirma
        self.desde = None
        self.invalida = False

    def paso(self, t, v_tas, v_gs):
        if abs(v_tas - v_gs) > self.viento_max:
            self.desde = t if self.desde is None else self.desde
            if t - self.desde >= self.t_confirma - 1e-9:
                self.invalida = True
        else:
            self.desde = None
        return not self.invalida


def variometro(h_ant, h, dt, v_ant, tau=0.5):
    """Velocidad vertical (m/s): derivada de la altitud con un filtro
    de primer orden de constante tau (s).

    Implementa: ADC-A-06
    """
    a = dt / (tau + dt)
    return v_ant + a * ((h - h_ant) / dt - v_ant)


def numero_reynolds_tubo(v, d=0.004, h=0.0):
    """Número de Reynolds en la boca del tubo de pitot (no trazado:
    función de diagnóstico que nadie pidió)."""
    return ISA.densidad(h) * v * d / ISA.viscosidad(h)

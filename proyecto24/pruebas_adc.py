"""Pruebas basadas en requisitos del ADC del dron (capítulo 24).

Cada prueba dice qué requisito verifica («Verifica: ADC-A-02»). Las
ejecuta avionica/trazabilidad.py, que no necesita pytest. Una prueba
pasa si no lanza AssertionError.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import adc_dron as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402


def prueba_altitud_tabla():
    """Altitud en cinco puntos de la tabla ISA. Verifica: ADC-A-01"""
    for h in (-500, 0, 1000, 3000, 6000):
        assert abs(A.altitud(ISA.presion(h)) - h) < 0.5


def prueba_cas_rango():
    """CAS en todo el rango, con qc de la fórmula inversa a nivel del
    mar (allí CAS = TAS). Verifica: ADC-A-02"""
    for v in (0, 10, 25, 40, 60):
        qc = A.qc_de_mach(v / ISA.A0, ISA.P0)
        assert abs(A.cas(qc) - v) < 0.05


def prueba_tas_altura():
    """TAS a 3000 m ISA y a 1000 m con ISA+20. Verifica: ADC-A-03"""
    for h, dt, v in ((3000, 0, 35.0), (1000, 20, 50.0)):
        p, t = ISA.presion(h), ISA.temperatura(h, dt)
        qc = A.qc_de_mach(v / math.sqrt(ISA.GAMMA * ISA.R * t), p)
        assert abs(A.tas(qc, p, t) - v) < 0.05


def prueba_validez_limites():
    """Límites de rango, dentro y fuera. Verifica: ADC-A-04"""
    assert A.valido(30_000, 0) and A.valido(110_000, 4000)
    assert not A.valido(29_999, 0) and not A.valido(101_325, 4001)
    assert not A.valido(101_325, -51)


def prueba_monitor_bloqueo():
    """Bloqueo del pitot: la TAS cae a 0 con GS = 22 m/s; se invalida
    en menos de 2 s y no vuelve a ser válida. Verifica: ADC-A-05"""
    m = A.Monitor()
    dt, t, t0, t_inv = 0.02, 0.0, 10.0, None
    while t < 20:
        v = 22.0 if t < t0 else 0.0
        ok = m.paso(t, v, 22.0)
        if not ok and t_inv is None:
            t_inv = t
        t += dt
    assert t_inv is not None and t_inv - t0 < 2.0
    assert not m.paso(30.0, 22.0, 22.0)          # enclavada


def prueba_monitor_rafaga():
    """Una ráfaga de 0,5 s no invalida el dato. Verifica: ADC-A-05"""
    m = A.Monitor()
    for k in range(100):
        t = k * 0.02
        v = 0.0 if 0.5 <= t < 1.0 else 22.0
        assert m.paso(t, v, 22.0)


def prueba_mach_bajo():
    """Mach a 30 m/s al nivel del mar, sin requisito que la pida."""
    m = 30 / ISA.A0
    assert abs(A.mach(A.qc_de_mach(m, ISA.P0), ISA.P0) - m) < 1e-9


PRUEBAS = [prueba_altitud_tabla, prueba_cas_rango, prueba_tas_altura,
           prueba_validez_limites, prueba_monitor_bloqueo,
           prueba_monitor_rafaga, prueba_mach_bajo]

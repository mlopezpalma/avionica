"""Radionavegación: VOR, DME, ILS y alcance radioeléctrico.

Datos de señal (públicos; el detalle normativo está en el Anexo 10,
vol. I, de la OACI):
  VOR  108,0–117,95 MHz; referencia de 30 Hz en FM sobre una
       subportadora de 9960 Hz con ±480 Hz de desviación; variable
       de 30 Hz en AM. El azimut es el desfase entre las dos.
  DME  960–1215 MHz; retardo fijo del transpondedor de 50 µs (canal X)
  ILS  localizador 108,10–111,95 MHz, senda 329,15–335,00 MHz; tonos
       de 90 y 150 Hz; DDM de 0,155 en el borde del semisector del
       localizador y de 0,0875 a 0,12·θ de la senda.
Las señales del laboratorio son sintéticas.
"""
import math

import numpy as np
from scipy import signal

C = 299792458.0         # m/s
MILLA = 1852.0          # m
PIE = 0.3048            # m
R_T = 6371000.0         # m, radio medio de la Tierra
K_REFR = 4 / 3          # radio terrestre equivalente (refracción)

F_VOR = 30.0            # Hz
F_SUB = 9960.0          # Hz
DESV = 480.0            # Hz
RETARDO_DME = 50e-6     # s
DDM_LOC = 0.155         # en el borde del semisector
SEMI_LOC = 105.0        # m, semianchura en el umbral (unos 700 ft)
DDM_GP = 0.0875         # a 0,12·θ de la senda
FRAC_GP = 0.12


# --- alcance ----------------------------------------------------------
def horizonte(h1, h2=0.0, k=K_REFR):
    """Alcance de visión directa (m) entre dos alturas (m)."""
    re = k * R_T
    return math.sqrt(2 * re * h1) + math.sqrt(2 * re * h2)


# --- VOR --------------------------------------------------------------
def vor_senal(azimut, fs=48000.0, dur=0.5, snr_db=30.0, semilla=0,
              m_var=0.3, m_sub=0.3, reflejo=(0.0, 0.0)):
    """Envolvente AM de un VOR convencional en un receptor (sintética).

    azimut en grados desde el norte magnético. La variable de 30 Hz
    va retrasada el azimut respecto a la referencia en FM.
    reflejo = (amplitud relativa, azimut del reflector en grados):
    un obstáculo que reenvía la variable con la fase de su azimut.
    """
    t = np.arange(0, dur, 1 / fs)
    w = 2 * np.pi * F_VOR * t
    ref = np.cos(2 * np.pi * F_SUB * t + DESV / F_VOR * np.sin(w))
    var = np.cos(w - math.radians(azimut))
    var = var + reflejo[0] * np.cos(w - math.radians(reflejo[1]))
    x = 1 + m_var * var + m_sub * ref
    rng = np.random.default_rng(semilla)
    p = np.mean((m_var * var + m_sub * ref) ** 2)
    ruido = rng.standard_normal(t.size) * math.sqrt(p / 10 ** (snr_db
                                                               / 10))
    return t, x + ruido


def fase_30(t, x):
    """Fase (rad) de la componente de 30 Hz por correlación."""
    w = 2 * np.pi * F_VOR * t
    return math.atan2(np.sum(x * np.sin(w)), np.sum(x * np.cos(w)))


def vor_componentes(x, fs=48000.0):
    """Las dos señales de 30 Hz: variable (AM) y referencia (FM)."""
    # variable: paso bajo por debajo de la subportadora
    b, a = signal.butter(4, 200, fs=fs)
    var = signal.filtfilt(b, a, x - np.mean(x))
    # referencia: paso banda en la subportadora y demodulación FM
    b, a = signal.butter(4, [F_SUB - 1000, F_SUB + 1000],
                         btype="band", fs=fs)
    sub = signal.filtfilt(b, a, x)
    fase = np.unwrap(np.angle(signal.hilbert(sub)))
    finst = np.gradient(fase, 1 / fs) / (2 * np.pi) - F_SUB
    b, a = signal.butter(4, 200, fs=fs)
    return var, signal.filtfilt(b, a, finst)


def vor_demodular(t, x, fs=48000.0):
    """Azimut (grados): retraso de la variable respecto a la ref."""
    var, ref = vor_componentes(x, fs)
    # frecuencia instantánea = DESV·cos(w): fase 0 en el norte
    phi_ref = fase_30(t, ref)
    phi_var = fase_30(t, var)     # cos(w − az): retraso de az
    return math.degrees(phi_var - phi_ref) % 360


def error_angular(a, b):
    """Diferencia de ángulos (grados) en (−180, 180]."""
    return (a - b + 180) % 360 - 180


def desvio_lateral(dist, err_grados):
    """Desvío lateral (m) a una distancia (m) por un error angular."""
    return dist * math.sin(math.radians(err_grados))


# --- DME --------------------------------------------------------------
def dme_tiempo(oblicua):
    """Tiempo (s) de interrogación a respuesta para una oblicua (m)."""
    return 2 * oblicua / C + RETARDO_DME


def dme_distancia(tiempo):
    """Distancia oblicua (m) a partir del tiempo medido (s)."""
    return C * (tiempo - RETARDO_DME) / 2


def horizontal(oblicua, altura):
    """Distancia horizontal (m) a partir de la oblicua y la altura."""
    return math.sqrt(max(oblicua ** 2 - altura ** 2, 0.0))


# --- ILS --------------------------------------------------------------
def loc_ddm(y, x_ant, l_umbral, semi=SEMI_LOC):
    """DDM del localizador para un desvío lateral y (m).

    x_ant: distancia (m) del avión a la antena del localizador, que
    está tras el extremo opuesto de la pista; l_umbral: distancia (m)
    de la antena al umbral. La sensibilidad angular se fija con
    0,155 DDM a ±semi en el umbral.
    """
    theta_semi = math.atan2(semi, l_umbral)
    ang = math.atan2(y, x_ant)
    return float(np.clip(DDM_LOC * ang / theta_semi, -0.4, 0.4))


def gp_ddm(h, d, theta=3.0):
    """DDM de la senda para una altura h (m) a d (m) de la antena."""
    ang = math.degrees(math.atan2(h, d))
    return float(np.clip(DDM_GP * (theta - ang) / (FRAC_GP * theta),
                         -0.4, 0.4))


def gp_altura(d, theta=3.0):
    """Altura (m) de la senda a d (m) del punto de toma de la senda."""
    return d * math.tan(math.radians(theta))


def puntos(ddm, ddm_punto):
    """Desviación en puntos de la escala (dos puntos a fondo)."""
    return ddm / ddm_punto


def anchura_loc(x_ant, l_umbral, semi=SEMI_LOC):
    """Semianchura lineal (m) del sector del localizador a x_ant (m)."""
    return x_ant * semi / l_umbral

"""Comunicaciones aeronáuticas: canales, alcance, enlace y retardos.

Física de radio que usa el capítulo 10. Las constantes de la banda de
VHF (117,975–137 MHz, canales de 25 y 8,33 kHz) están verificadas en
investigacion/fuentes-verificadas.md; potencias, ganancias y figuras de
ruido de los ejemplos son hipotéticas.

API:
  n_canales(sep_khz)             canales de voz en 118,000–136,975 MHz
  horizonte_km(h1, h2, k)        alcance radioeléctrico (tierra 4/3)
  fspl_db(d_m, f_hz)             pérdida en espacio libre (dB)
  ruido_dbm(b_hz, nf_db)         potencia de ruido térmico (dBm)
  balance(...)                   potencia recibida y SNR (dict)
  altura_geo_km()                altura de la órbita geoestacionaria
  distancia_satelite_km(h, el)   distancia inclinada a un satélite
  retardo_ms(d_km)               retardo de propagación
  tiempo_mensaje_s(n, bit_s)     tiempo de un mensaje de n caracteres
  envolvente_dos_portadoras(...) dos emisoras AM a la vez: el latido
"""
import math

import numpy as np

C = 299_792_458.0            # m/s
K_BOLTZ = 1.380649e-23       # J/K
T0_RUIDO = 290.0             # K, temperatura de referencia del ruido
R_TIERRA_KM = 6371.0         # km, radio medio
R_ECUADOR_KM = 6378.137      # km (WGS-84)
GM = 3.986004418e14          # m³/s², constante gravitatoria terrestre
DIA_SIDEREO = 86_164.0905    # s

# Banda de VHF del servicio móvil aeronáutico (R): 117,975–137 MHz.
# Canales de voz de 25 kHz centrados de 118,000 a 136,975 MHz.
VHF_PRIMERO_MHZ = 118.000
VHF_ULTIMO_MHZ = 136.975
SEP_25 = 25.0
SEP_833 = 25.0 / 3           # 8,33 kHz: tres canales por cada 25 kHz


def n_canales(sep_khz=SEP_25):
    """Canales de voz que caben en la banda con una separación dada.

    Se cuentan los huecos de 25 kHz (760) y se multiplica por los
    canales que caben en cada uno (1 con 25 kHz, 3 con 8,33 kHz).
    """
    n25 = round((VHF_ULTIMO_MHZ - VHF_PRIMERO_MHZ) * 1000 / SEP_25) + 1
    return n25 * round(SEP_25 / sep_khz)


def horizonte_km(h1_m, h2_m=0.0, k=4 / 3):
    """Distancia máxima con visión directa entre dos antenas (km).

    d = √(2kRh₁) + √(2kRh₂). k = 4/3 modela la refracción normal de la
    atmósfera, que curva las ondas hacia abajo y «agranda» la Tierra.
    """
    r = k * R_TIERRA_KM * 1000
    return (math.sqrt(2 * r * h1_m) + math.sqrt(2 * r * h2_m)) / 1000


def fspl_db(d_m, f_hz):
    """Pérdida en espacio libre: 20·log₁₀(4πdf/c), en dB."""
    return 20 * math.log10(4 * math.pi * d_m * f_hz / C)


def ruido_dbm(b_hz, nf_db=0.0):
    """Ruido térmico kTB más la figura de ruido del receptor, en dBm."""
    return 10 * math.log10(K_BOLTZ * T0_RUIDO * b_hz * 1000) + nf_db


def balance(pt_w, d_m, f_hz, gt_dbi=0.0, gr_dbi=0.0, perdidas_db=0.0,
            b_hz=8333.0, nf_db=10.0):
    """Balance de enlace: potencia recibida y relación señal/ruido."""
    pt_dbm = 10 * math.log10(pt_w * 1000)
    pr = pt_dbm + gt_dbi + gr_dbi - fspl_db(d_m, f_hz) - perdidas_db
    n = ruido_dbm(b_hz, nf_db)
    return {"pt_dbm": pt_dbm, "fspl_db": fspl_db(d_m, f_hz),
            "pr_dbm": pr, "ruido_dbm": n, "snr_db": pr - n}


def altura_geo_km():
    """Altura de la órbita geoestacionaria, de la tercera ley de Kepler.

    Periodo = un día sidéreo: r³ = GM·T²/(4π²).
    """
    r = (GM * DIA_SIDEREO ** 2 / (4 * math.pi ** 2)) ** (1 / 3)
    return r / 1000 - R_ECUADOR_KM


def distancia_satelite_km(h_km, elev_grados):
    """Distancia inclinada de una estación en tierra a un satélite a
    altura h_km visto con una elevación dada (Tierra esférica)."""
    re = R_ECUADOR_KM
    e = math.radians(elev_grados)
    return (math.sqrt((re + h_km) ** 2 - (re * math.cos(e)) ** 2)
            - re * math.sin(e))


def retardo_ms(d_km):
    """Tiempo que tarda la onda en recorrer d_km, en ms."""
    return d_km * 1000 / C * 1000


def tiempo_mensaje_s(n_caracteres, bit_s, bits_caracter=8):
    """Tiempo de transmitir n caracteres a bit_s, sin cabeceras."""
    return n_caracteres * bits_caracter / bit_s


def envolvente_dos_portadoras(df_hz, tono1_hz=1000.0, tono2_hz=400.0,
                              a2=1.0, m=0.5, fs=48_000.0, dur_s=0.5):
    """Dos emisoras AM en el mismo canal, portadoras separadas df_hz.

    Se modela en banda base compleja respecto a la primera portadora.
    El detector de envolvente del receptor ve |s(t)|: además de los
    dos tonos aparece un término a la frecuencia df_hz, el latido
    (heterodino) que se oye como un pitido. Devuelve (t, envolvente).
    """
    t = np.arange(0, dur_s, 1 / fs)
    s1 = 1 + m * np.sin(2 * np.pi * tono1_hz * t)
    s2 = a2 * (1 + m * np.sin(2 * np.pi * tono2_hz * t))
    s = s1 + s2 * np.exp(2j * np.pi * df_hz * t)
    return t, np.abs(s)


def espectro_db(x, fs):
    """Espectro de amplitud (dB) de una señal real, sin la continua."""
    x = np.asarray(x) - np.mean(x)
    w = np.hanning(len(x))
    X = np.abs(np.fft.rfft(x * w)) / (np.sum(w) / 2)
    f = np.fft.rfftfreq(len(x), 1 / fs)
    return f, 20 * np.log10(np.maximum(X, 1e-12))

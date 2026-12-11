"""Datos de vuelo y mantenimiento: excedencias, muestreo y fiabilidad.

  excedencias(t, x, umbral, ...)   tramos por encima/debajo del umbral
                                    que duran al menos «persistencia»
  q_gauss(margen, sigma)            P(ruido > margen) por muestra
  falsas_alarmas_hora(...)          alarmas por hora con persistencia
  p_detectar(duracion, fs, k)       P(ver k muestras de un evento corto)
  pico_muestreado(...)              pico que ve un registro a fs
  capacidad_registro(...)           bits que guarda un registrador
  fiabilidad(horas, retiradas, confirmados)   MTBUR, MTBF y NFF
  tendencia(x, y, limite)           recta y ciclos hasta el límite
  registro_didactico(semilla)       aproximación INVENTADA a 8 Hz
  margen_egt_didactico(semilla)     tendencia de un motor INVENTADA

Hipótesis de ruido: muestras independientes y gaussianas. En un
registro real el ruido está correlacionado; la cuenta es optimista
en la persistencia y hay que validarla con datos.
"""
import math

import numpy as np


# --- excedencias ------------------------------------------------------
def excedencias(t, x, umbral, persistencia=0.0, sentido=">",
                mascara=None):
    """Tramos en que x cruza el umbral durante «persistencia» s o más.

    sentido: «>» (por encima) o «<» (por debajo). mascara: booleano
    de las muestras en que la regla se aplica (p. ej., bajo 1000 ft).
    La duración de un tramo de n muestras se cuenta como n/fs.
    Devuelve una lista de dict con inicio, fin, duracion y pico.
    """
    t, x = np.asarray(t, float), np.asarray(x, float)
    dt = float(np.median(np.diff(t)))
    fuera = x > umbral if sentido == ">" else x < umbral
    if mascara is not None:
        fuera &= np.asarray(mascara, bool)
    ev, i, n = [], 0, len(x)
    while i < n:
        if not fuera[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and fuera[j + 1]:
            j += 1
        dur = (j - i + 1) * dt
        if dur >= persistencia - 1e-9:
            tramo = x[i:j + 1]
            pico = tramo.max() if sentido == ">" else tramo.min()
            ev.append({"inicio": float(t[i]), "fin": float(t[j]),
                       "duracion": dur, "pico": float(pico),
                       "i": int(i), "j": int(j)})
        i = j + 1
    return ev


def q_gauss(margen, sigma):
    """P(N(0, σ) > margen): cola de la gaussiana."""
    return 0.5 * math.erfc(margen / (sigma * math.sqrt(2)))


def falsas_alarmas_hora(margen, sigma, fs, k):
    """Alarmas falsas por hora con persistencia de k muestras.

    Ruido independiente: cada muestra cruza con prob. q; una alarma
    empieza cuando una racha de k cruces sigue a un no cruce:
    tasa ≈ fs·3600·(1 − q)·q^k.
    """
    q = q_gauss(margen, sigma)
    return fs * 3600 * (1 - q) * q ** k


def p_detectar(duracion, fs, k):
    """P(un evento rectangular de esa duración deje k muestras o más).

    Con fase de muestreo uniforme, un intervalo de duración d contiene
    floor(d·fs) o floor(d·fs) + 1 muestras; lo segundo con
    probabilidad igual a la parte fraccionaria de d·fs.
    """
    n = duracion * fs
    base = math.floor(n + 1e-12)
    if base >= k:
        return 1.0
    if base == k - 1:
        return n - base
    return 0.0


def pico_muestreado(t_pico, ancho, amplitud, fs, fase=0.0):
    """Pico que registra un muestreo a fs de un pulso coseno alzado.

    El pulso vale amplitud·½(1 + cos(π(t − t_pico)/ancho)) en
    |t − t_pico| < ancho. Devuelve el máximo de las muestras.
    """
    t = np.arange(t_pico - 2 * ancho, t_pico + 2 * ancho, 1 / fs) + fase
    y = np.where(np.abs(t - t_pico) < ancho,
                 0.5 * (1 + np.cos(np.pi * (t - t_pico) / ancho)), 0.0)
    return float(amplitud * y.max())


def capacidad_registro(palabras_s, bits_palabra, horas):
    """Bits que guarda un registrador de palabras_s durante horas."""
    return palabras_s * bits_palabra * horas * 3600


# --- fiabilidad y salud ---------------------------------------------
def fiabilidad(horas, retiradas, confirmados):
    """MTBUR, MTBF y fracción «no fault found» de una flota de LRU."""
    return {"mtbur": horas / retiradas,
            "mtbf": horas / confirmados,
            "nff": 1 - confirmados / retiradas}


def tendencia(x, y, limite):
    """Recta por mínimos cuadrados y punto en que cruza el límite.

    Devuelve pendiente, ordenada, x de cruce y el error típico de los
    residuos (para no fiarse de una recta sobre ruido).
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    m, b = np.polyfit(x, y, 1)
    res = y - (m * x + b)
    s = float(np.sqrt(np.sum(res ** 2) / (len(x) - 2)))
    cruce = (limite - b) / m if m != 0 else math.inf
    return {"pendiente": float(m), "ordenada": float(b),
            "cruce": float(cruce), "s": s}


# --- un registro de vuelo didáctico ---------------------------------
VREF = 135.0       # kt, inventado
FS = 8.0           # Hz


def registro_didactico(semilla=2020):
    """Aproximación INVENTADA desde 3000 ft hasta la toma, a 8 Hz.


    Columnas: t (s), alt_ft (altura sobre la pista), ias_kt, vs_fpm
    (positiva hacia arriba), nz_g (aceleración vertical). Lleva
    cuatro sucesos sembrados a mano:
      A  velocidad > VREF + 20 kt durante 8 s hacia 900 ft;
      B  descenso de 1300 ft/min durante 6 s hacia 600 ft;
      C  un pico de descenso de 1 s (turbulencia) hacia 400 ft;
      D  toma dura: pulso de 0,12 s de semiancho hasta 1,9 g.
    El ruido es gaussiano con semilla fija.
    """
    rng = np.random.default_rng(semilla)
    t = np.arange(0.0, 260.0 + 1e-9, 1 / FS)
    vs = np.full_like(t, -760.0)                 # ft/min, senda de 3°
    ias = VREF + 8 + 25 * np.clip((90 - t) / 90, 0, 1)  # decelera

    def ventana(a, b):
        return (t >= a) & (t < b)

    # suceso E: descenso fuerte por encima de 1000 ft (fuera de regla)
    vs = vs + np.where(ventana(60, 66), -640, 0) \
        + np.where(ventana(70, 76), +640, 0)
    # suceso A: velocidad alta hacia 900 ft
    a = ventana(160, 168)
    ias = ias + np.where(a, 23 * np.abs(np.sin(np.pi * (t - 160) / 8))
                         ** 0.3, 0)
    # suceso B: descenso fuerte hacia 600 ft, luego se recupera la senda
    vs = vs + np.where(ventana(186, 192), -540, 0) \
        + np.where(ventana(196, 202), +540, 0)
    # suceso C: pico corto hacia 400 ft
    vs = vs + np.where(ventana(206, 207), -700, 0)
    alt = 3000 + np.cumsum(vs / 60) / FS
    # la toma: cuando la altura llega a 0, se queda en 0
    i0 = int(np.argmax(alt <= 0)) if np.any(alt <= 0) else len(t)
    alt[i0:] = 0.0
    vs[i0:] = 0.0
    ias[i0:] = ias[i0] - 4 * (t[i0:] - t[i0])
    nz = np.ones_like(t)
    td = t[i0] if i0 < len(t) else t[-1]
    u = (t - td - 0.06) / 0.12          # golpe de 0,24 s centrado
    nz += np.where(np.abs(u) < 1,
                   0.9 * 0.5 * (1 + np.cos(np.pi * u)), 0)
    ias = ias + rng.normal(0, 1.5, len(t))
    vs = vs + rng.normal(0, 60, len(t))
    nz = nz + rng.normal(0, 0.02, len(t))
    ruido_alt = rng.normal(0, 3, len(t))   # solo en el aire
    alt = np.where(alt > 0, np.maximum(alt + ruido_alt, 0.5), 0.0)
    return {"t": t, "alt_ft": alt, "ias_kt": ias, "vs_fpm": vs,
            "nz_g": nz, "t_toma": float(td)}


def margen_egt_didactico(semilla=20):
    """Margen de temperatura de gases de un motor (INVENTADO).

    Un punto cada 100 ciclos de 0 a 3000: 55 °C que bajan 9 °C cada
    1000 ciclos, con ruido gaussiano de 1,8 °C.
    """
    rng = np.random.default_rng(semilla)
    ciclos = np.arange(0, 3001, 100)
    return ciclos, 55 - 0.009 * ciclos + rng.normal(0, 1.8, len(ciclos))

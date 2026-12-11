"""Modo S y ADS-B (1090 MHz): paridad, campos, CPR y señal PPM.

Decodificador propio del libro, escrito para leerse, no para correr
rápido. Sigue la estructura pública que describe J. Sun, «The 1090
Megahertz Riddle» (2.ª ed., 2021, mode-s.org): mensaje largo de 112
bits = DF (5) + CA (3) + dirección OACI (24) + ME (56) + paridad (24).
pyModeS hace lo mismo y mejor; aquí se programa para entenderlo.

API:
  crc(hexmsg)                 resto de la paridad (0 si es válido)
  con_paridad(hex_sin_pi)     añade los 24 bits de paridad
  df(h), icao(h), tc(h)       campos de cabecera
  indicativo(h) / mensaje_identificacion(icao, texto)
  altitud_ft(h)               altitud barométrica (bit Q = 1)
  cpr_codificar(lat, lon, impar) / cpr_global(par, impar, ultimo_impar)
  mensaje_posicion(icao, lat, lon, alt_ft, impar)
  velocidad(h) / mensaje_velocidad(icao, ve_kt, vn_kt, vs_fpm)
  modular(hex, fs) / demodular(mag, fs)   señal PPM de 1 Mbit/s
  leer_mensajes(lineas)       «*8D...;» con o sin tiempo delante
  pistas(mensajes)            posiciones y velocidades por avión
"""
import math
import re

import numpy as np

GENERADOR = 0x1FFF409        # x²⁴ + … ; los 24 bits bajos son 0xFFF409
NZ = 15                      # zonas de latitud por cuadrante en CPR
BITS_CPR = 17
CARACTERES = ("#ABCDEFGHIJKLMNOPQRSTUVWXYZ##### ###############"
              "0123456789######")
PREAMBULO_US = (0.0, 1.0, 3.5, 4.5)   # comienzo de cada pulso de 0,5 µs
PREAMBULO_DUR_US = 8.0
BIT_US = 1.0                          # 1 Mbit/s


# --- paridad ----------------------------------------------------------
def crc(hexmsg):
    """Resto de dividir el mensaje entero por el polinomio generador.

    En un mensaje DF17/18 la paridad se eligió para que el resto sea 0:
    cualquier otro valor indica bits erróneos.
    """
    n = len(hexmsg) * 4
    x = int(hexmsg, 16)
    for i in range(n - 1, 23, -1):      # del bit más alto hacia abajo
        if x >> i & 1:
            x ^= GENERADOR << (i - 24)
    return x & 0xFFFFFF


def con_paridad(hex_sin_pi):
    """Mensaje completo: datos + 24 bits de paridad calculados."""
    datos = int(hex_sin_pi, 16) << 24
    n = len(hex_sin_pi) * 4 + 24
    pi = crc(f"{datos:0{n // 4}X}")
    return f"{datos | pi:0{n // 4}X}"


# --- campos -----------------------------------------------------------
def bits(h):
    return f"{int(h, 16):0{len(h) * 4}b}"


def df(h):
    return int(bits(h)[:5], 2)


def icao(h):
    return h[2:8].upper()


def me(h):
    return bits(h)[32:88]


def tc(h):
    return int(me(h)[:5], 2)


def indicativo(h):
    m = me(h)
    return "".join(CARACTERES[int(m[8 + 6 * i:14 + 6 * i], 2)]
                   for i in range(8)).replace("#", "").strip()


def _cabecera(icao_hex, ca=5):
    return (17 << 3 | ca) << 24 | int(icao_hex, 16)


def _mensaje(icao_hex, me_bits):
    datos = _cabecera(icao_hex) << 56 | int(me_bits, 2)
    return con_paridad(f"{datos:022X}")


def mensaje_identificacion(icao_hex, texto, categoria=3):
    t = texto.upper().ljust(8)[:8]
    me_bits = f"{4:05b}{categoria:03b}" + "".join(
        f"{CARACTERES.index(c):06b}" for c in t)
    return _mensaje(icao_hex, me_bits)


# --- altitud ----------------------------------------------------------
def altitud_ft(h):
    """Altitud barométrica de un mensaje de posición (TC 9–18).

    Con el bit Q (el 8.º de los 12) a 1, el resto es un entero N en
    pasos de 25 ft: h = 25·N − 1000 ft.
    """
    a = me(h)[8:20]
    if a[7] != "1":
        raise ValueError("altitud con Q = 0 (Gillham): no se trata")
    return 25 * int(a[:7] + a[8:], 2) - 1000


def _campo_altitud(alt_ft):
    n = int(round((alt_ft + 1000) / 25))
    return (n >> 4) << 5 | 1 << 4 | (n & 0xF)


# --- CPR (posición compacta) ------------------------------------------
def nl(lat):
    """Número de zonas de longitud para una latitud dada."""
    if abs(lat) >= 87:
        return 2 if abs(lat) == 87 else 1
    if lat == 0:
        return 59
    a = 1 - math.cos(math.pi / (2 * NZ))
    b = math.cos(math.pi / 180 * abs(lat)) ** 2
    return math.floor(2 * math.pi / math.acos(1 - a / b))


def cpr_codificar(lat, lon, impar):
    """Latitud y longitud CPR (enteros de 17 bits) de un mensaje."""
    i = 1 if impar else 0
    escala = 2 ** BITS_CPR
    dlat = 360 / (4 * NZ - i)
    yz = math.floor(escala * (lat % dlat) / dlat + 0.5)
    rlat = dlat * (yz / escala + math.floor(lat / dlat))
    dlon = 360 / max(nl(rlat) - i, 1)
    xz = math.floor(escala * (lon % dlon) / dlon + 0.5)
    return yz % escala, xz % escala


def cpr_campos(h):
    m = me(h)
    return int(m[21]), int(m[22:39], 2), int(m[39:56], 2)


def cpr_global(par, impar, ultimo_impar):
    """Posición a partir de un par de mensajes (lat_cpr, lon_cpr).

    par e impar son tuplas de enteros de 17 bits; ultimo_impar dice cuál
    llegó después (su posición es la que se devuelve). None si los dos
    mensajes caen en zonas de longitud distintas.
    """
    e = 2 ** BITS_CPR
    yp, xp = par[0] / e, par[1] / e
    yi, xi = impar[0] / e, impar[1] / e
    dlp, dli = 360 / 60, 360 / 59
    j = math.floor(59 * yp - 60 * yi + 0.5)
    lat_p = dlp * (j % 60 + yp)
    lat_i = dli * (j % 59 + yi)
    lat_p -= 360 if lat_p >= 270 else 0
    lat_i -= 360 if lat_i >= 270 else 0
    if nl(lat_p) != nl(lat_i):
        return None
    lat = lat_i if ultimo_impar else lat_p
    n_l = nl(lat)
    m = math.floor(xp * (n_l - 1) - xi * n_l + 0.5)
    if ultimo_impar:
        n = max(n_l - 1, 1)
        lon = 360 / n * (m % n + xi)
    else:
        n = max(n_l, 1)
        lon = 360 / n * (m % n + xp)
    lon -= 360 if lon >= 180 else 0
    return lat, lon


def mensaje_posicion(icao_hex, lat, lon, alt_ft, impar, tc_pos=11):
    yz, xz = cpr_codificar(lat, lon, impar)
    alt = _campo_altitud(alt_ft)
    me_bits = (f"{tc_pos:05b}" + "00" + "0" + f"{alt:012b}"
               + "0" + ("1" if impar else "0") + f"{yz:017b}{xz:017b}")
    return _mensaje(icao_hex, me_bits)


# --- velocidad (TC 19, subtipo 1: velocidad sobre el suelo) -----------
def velocidad(h):
    """(velocidad sobre el suelo kt, derrota °, vertical ft/min)."""
    m = me(h)
    if int(m[5:8], 2) != 1:
        raise ValueError("solo se trata el subtipo 1")
    vx = (1 - 2 * int(m[13])) * (int(m[14:24], 2) - 1)
    vy = (1 - 2 * int(m[24])) * (int(m[25:35], 2) - 1)
    vs = (1 - 2 * int(m[36])) * 64 * (int(m[37:46], 2) - 1)
    gs = math.hypot(vx, vy)
    trk = math.degrees(math.atan2(vx, vy)) % 360
    return gs, trk, vs


def mensaje_velocidad(icao_hex, ve_kt, vn_kt, vs_fpm):
    """ve, vn: componentes este y norte (kt); vs: vertical (ft/min)."""
    sew, vew = int(ve_kt < 0), round(abs(ve_kt)) + 1
    sns, vns = int(vn_kt < 0), round(abs(vn_kt)) + 1
    svr, vr = int(vs_fpm < 0), round(abs(vs_fpm) / 64) + 1
    me_bits = (f"{19:05b}{1:03b}" + "0" + "1" + "000"
               + f"{sew}{vew:010b}"
               + f"{sns}{vns:010b}" + "1" + f"{svr}{vr:09b}" + "00"
               + "0" + "0000000")
    return _mensaje(icao_hex, me_bits)


# --- capa física: modulación por posición de pulso (PPM) --------------
def modular(hexmsg, fs=2e6):
    """Envolvente ideal (0 o 1) de una respuesta: preámbulo + datos."""
    k = fs * 1e-6                                # muestras por µs
    n_bits = len(hexmsg) * 4
    x = np.zeros(int(round((PREAMBULO_DUR_US + n_bits * BIT_US) * k)))
    for t0 in PREAMBULO_US:
        x[int(round(t0 * k)):int(round((t0 + 0.5) * k))] = 1
    for i, b in enumerate(bits(hexmsg)):
        t0 = PREAMBULO_DUR_US + i + (0 if b == "1" else 0.5)
        x[int(round(t0 * k)):int(round((t0 + 0.5) * k))] = 1
    return x


def demodular(mag, fs=2e6, n_bits=112):
    """Busca preámbulos en la magnitud muestreada a 2 MS/s y decide
    cada bit comparando sus dos mitades. Devuelve [(muestra, hex)] de
    los mensajes con paridad correcta y cuántos candidatos se probaron.
    """
    if fs != 2e6:
        raise ValueError("el demodulador del libro trabaja a 2 MS/s")
    m = np.asarray(mag, dtype=float)
    largo = 16 + 2 * n_bits
    n = len(m) - largo
    if n <= 0:
        return [], 0
    alto = [m[i:i + n] for i in (0, 2, 7, 9)]
    bajo = [m[i:i + n] for i in (1, 3, 4, 5, 6, 8)]
    minimo_alto = np.minimum.reduce(alto)
    maximo_bajo = np.maximum.reduce(bajo)
    candidatos = np.nonzero(minimo_alto > maximo_bajo)[0]
    salida, siguiente, probados = [], 0, 0
    for c in candidatos:
        if c < siguiente:
            continue
        probados += 1
        a = m[c + 16:c + largo:2]
        b = m[c + 17:c + largo:2]
        cad = "".join("1" if p > q else "0" for p, q in zip(a, b))
        h = f"{int(cad, 2):0{n_bits // 4}X}"
        if df(h) in (17, 18) and crc(h) == 0:
            salida.append((int(c), h))
            siguiente = c + largo
    return salida, probados


# --- lectura y pistas -------------------------------------------------
RE_LINEA = re.compile(r"^\s*(?:(\d+(?:\.\d+)?)\s+)?\*?([0-9A-Fa-f]{28}|"
                      r"[0-9A-Fa-f]{14});?\s*$")


def leer_mensajes(lineas):
    """[(t, hex)] de líneas «t *HEX;», «*HEX;» o «HEX» (t opcional)."""
    out = []
    for ln in lineas:
        r = RE_LINEA.match(ln)
        if r and not ln.lstrip().startswith("#"):
            t = float(r.group(1)) if r.group(1) else float(len(out))
            out.append((t, r.group(2).upper()))
    return out


def pistas(mensajes, ventana_s=10.0):
    """Agrupa por dirección OACI y decodifica identificación, posición
    (CPR global con pares de menos de ventana_s) y velocidad.

    Descarta los mensajes con paridad incorrecta y los cuenta.
    """
    av, malos = {}, 0
    for t, h in mensajes:
        if len(h) != 28 or df(h) not in (17, 18):
            continue
        if crc(h) != 0:
            malos += 1
            continue
        a = av.setdefault(icao(h), {"indicativo": None, "pos": [],
                                    "vel": [], "cpr": {}})
        k = tc(h)
        if 1 <= k <= 4:
            a["indicativo"] = indicativo(h)
        elif 9 <= k <= 18:
            f, y, x = cpr_campos(h)
            a["cpr"][f] = (t, (y, x))
            otro = a["cpr"].get(1 - f)
            if otro and t - otro[0] <= ventana_s:
                par = a["cpr"][0][1]
                impar = a["cpr"][1][1]
                p = cpr_global(par, impar, ultimo_impar=bool(f))
                if p:
                    a["pos"].append((t, p[0], p[1], altitud_ft(h)))
        elif k == 19:
            a["vel"].append((t,) + velocidad(h))
    for a in av.values():
        a.pop("cpr")
    return av, malos


# --- utilidades geográficas (para comparar con la verdad) -------------
def distancia_m(lat1, lon1, lat2, lon2):
    """Distancia sobre una esfera de 6371 km (haversine), en m."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = (math.sin(dp / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)
    return 2 * 6_371_000 * math.asin(math.sqrt(a))

"""ARINC 429 bit a bit: campos, BNR, BCD, paridad y señal en la línea.

Formato de la palabra (bit 1 el primero que sale, bit 32 el último):
  1-8   etiqueta (octal; sale con su bit más significativo primero)
  9-10  SDI, identificador de origen o destino
  11-29 datos (BNR: 11-28 magnitud y 29 signo, en complemento a dos)
  30-31 SSM, estado del dato
  32    paridad impar
Las velocidades y el hueco son los de avionica/arquitectura.py. Los
campos y los códigos SSM están comprobados en fuentes públicas
secundarias (investigacion/fuentes-verificadas.md); las etiquetas y
escalas de los ejemplos del libro son didácticas.
"""
import numpy as np

from avionica import arquitectura as A

SSM_BNR = {0b00: "aviso de fallo", 0b01: "sin dato calculado",
           0b10: "prueba funcional", 0b11: "normal"}
SSM_BCD = {0b00: "positivo", 0b01: "sin dato calculado",
           0b10: "prueba funcional", 0b11: "negativo"}
V_DIF = 10.0        # tensión diferencial nominal de HI y LO, en voltios


def invertir8(x):
    """Invierte el orden de los 8 bits de la etiqueta."""
    return int(f"{x:08b}"[::-1], 2)


def etiqueta(octal):
    """'203' -> valor entero de la etiqueta (octal de tres cifras)."""
    return int(str(octal), 8)


def paridad(w31):
    """Bit 32 que deja un número impar de unos en la palabra."""
    return 0 if bin(w31 & 0x7FFF_FFFF).count("1") % 2 else 1


def montar(etq, datos19, sdi=0, ssm=0b11):
    """Palabra de 32 bits (bit 1 = bit menos significativo)."""
    w = invertir8(etiqueta(etq))
    w |= (sdi & 0b11) << 8
    w |= (datos19 & 0x7FFFF) << 10
    w |= (ssm & 0b11) << 29
    return w | (paridad(w) << 31)


def campos(w):
    """Separa una palabra en sus campos y comprueba la paridad."""
    return {"etiqueta": f"{invertir8(w & 0xFF):03o}",
            "sdi": (w >> 8) & 0b11,
            "datos": (w >> 10) & 0x7FFFF,
            "ssm": (w >> 29) & 0b11,
            "paridad_ok": bin(w).count("1") % 2 == 1}


def resolucion(rango, bits):
    """Peso del bit menos significativo de un dato BNR."""
    return rango / 2 ** bits


def codificar_bnr(valor, etq, rango, bits, sdi=0, ssm=0b11):
    """BNR: complemento a dos sobre bits 29..(29-bits), redondeando.

    rango: valor del fondo de escala (el bit 28 pesa rango/2).
    bits: bits significativos, sin contar el signo (como mucho 18).
    """
    lsb = resolucion(rango, bits)
    n = round(valor / lsb)
    n = max(-2 ** bits, min(2 ** bits - 1, n))   # satura
    campo = (n & (2 ** (bits + 1) - 1)) << (18 - bits)
    return montar(etq, campo, sdi, ssm)


def decodificar_bnr(w, rango, bits):
    """Valor de una palabra BNR (sin mirar el SSM ni la etiqueta)."""
    d = campos(w)["datos"] >> (18 - bits)
    if d >> bits:                       # bit de signo
        d -= 2 ** (bits + 1)
    return d * resolucion(rango, bits)


def codificar_bcd(valor, etq, resol, cifras=5, sdi=0):
    """BCD: cifras decimales en bits 11-29; el signo va en el SSM.

    La cifra más significativa tiene 3 bits (bits 27-29) si hay cinco
    cifras; las demás, 4. Bits que sobran por abajo quedan a cero.
    """
    n = round(abs(valor) / resol)
    txt = f"{n:0{cifras}d}"
    if len(txt) > cifras or (cifras == 5 and int(txt[0]) > 7):
        raise ValueError("el valor no cabe en el campo BCD")
    campo, pos = 0, 19
    for i, c in enumerate(txt):
        ancho = 3 if (cifras == 5 and i == 0) else 4
        pos -= ancho
        campo |= int(c) << pos
    ssm = 0b11 if valor < 0 else 0b00
    return montar(etq, campo, sdi, ssm)


def decodificar_bcd(w, resol, cifras=5):
    d = campos(w)
    pos, n = 19, 0
    for i in range(cifras):
        ancho = 3 if (cifras == 5 and i == 0) else 4
        pos -= ancho
        c = (d["datos"] >> pos) & (2 ** ancho - 1)
        if c > 9:
            raise ValueError("cifra BCD no válida")
        n = 10 * n + c
    return (-1 if d["ssm"] == 0b11 else 1) * n * resol


def bits_linea(w):
    """Bits en el orden en que salen por la línea (bit 1 primero)."""
    return [(w >> i) & 1 for i in range(32)]


def senal(palabras, velocidad=A.A429_ALTA, muestras_bit=10,
          hueco=A.HUECO):
    """Tensión diferencial muestreada: RZ bipolar con hueco nulo.

    Un 1 es +V_DIF la primera mitad del bit y 0 V la segunda; un 0,
    −V_DIF y 0 V. Devuelve (dt en segundos, lista de tensiones).
    """
    v = []
    m = muestras_bit // 2
    for w in palabras:
        for b in bits_linea(w):
            pulso = V_DIF if b else -V_DIF
            v += [pulso] * m + [0.0] * (muestras_bit - m)
        v += [0.0] * (hueco * muestras_bit)
    return 1 / (velocidad * muestras_bit), v


def demodular(v, muestras_bit=10, umbral=V_DIF / 2):
    """Recupera palabras de una señal muestreada, sin reloj.

    Filtra con una media de medio bit (el filtro adaptado a un pulso
    rectangular), detecta cada pulso al cruzar el umbral y salta casi
    un bit. Más de dos bits sin pulso cierran la palabra: el hueco de
    cuatro bits nulos hace de sincronismo. Devuelve [(palabra, bits)].
    """
    m = muestras_bit // 2
    f = np.convolve(np.asarray(v, float), np.ones(m) / m)[:len(v)]
    palabras, bits, ultimo, i = [], [], 0, 0

    def cerrar():
        palabras.append((sum(b << k for k, b in enumerate(bits)),
                         len(bits)))
        bits.clear()

    while i < len(f):
        if bits and i - ultimo > 2 * muestras_bit:
            cerrar()
        if abs(f[i]) > umbral:
            bits.append(1 if f[i] > 0 else 0)
            ultimo = i
            i += muestras_bit - 2
            continue
        i += 1
    if bits:
        cerrar()
    return palabras


def edad_max(hz, palabras_bus, velocidad=A.A429_ALTA):
    """Edad máxima de un dato que se refresca a hz, en segundos.

    Un periodo de refresco más el tiempo que tarda en salir todo lo
    que tiene delante en la cola del emisor (cota sencilla).
    """
    t_pal = (A.BITS_PALABRA + A.HUECO) / velocidad
    return 1 / hz + palabras_bus * t_pal

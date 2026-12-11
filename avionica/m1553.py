"""MIL-STD-1553: tiempos de los mensajes y carga de un bus de mando.

Datos de la norma (comprobados en la guía de interpretación de
MIL-STD-1553B de GE Intelligent Platforms; la revisión vigente es la
C, de 2018): 1 Mbit/s, palabras de 20 bits (3 de sincronismo, 16 de
datos y 1 de paridad), hasta 32 palabras de datos por mensaje,
respuesta del terminal remoto entre 4 y 12 µs y hueco mínimo de 4 µs
entre mensajes. Direcciones de 5 bits: 31 terminales y la 31 para
difusión.
"""
import math

VELOCIDAD = 1_000_000     # bit/s
BITS_PALABRA = 20
T_PALABRA = BITS_PALABRA / VELOCIDAD    # 20 µs
RESP_MIN, RESP_MAX = 4e-6, 12e-6         # s
HUECO_MIN = 4e-6                         # s
MAX_DATOS = 32
MAX_TERMINALES = 31


def mensaje(n_datos, tipo="BC-RT", resp=RESP_MAX, hueco=HUECO_MIN):
    """Duración en el bus de un mensaje, con el hueco que lo sigue.

    BC-RT: orden + datos, respuesta, estado.
    RT-BC: orden, respuesta, estado + datos.
    RT-RT: orden de recibir + orden de transmitir, respuesta, estado +
           datos del emisor, respuesta, estado del receptor.
    """
    if not 1 <= n_datos <= MAX_DATOS:
        raise ValueError("entre 1 y 32 palabras de datos")
    pal = {"BC-RT": 2 + n_datos, "RT-BC": 2 + n_datos,
           "RT-RT": 4 + n_datos}[tipo]
    respuestas = 2 if tipo == "RT-RT" else 1
    return pal * T_PALABRA + respuestas * resp + hueco


def eficiencia(n_datos, tipo="BC-RT", resp=RESP_MAX):
    """Fracción del tiempo de bus que son palabras de datos."""
    return n_datos * T_PALABRA / mensaje(n_datos, tipo, resp)


def palabras_mensaje(n_parametros, palabras_par=1):
    """Mensajes de 32 palabras como mucho para mover n parámetros."""
    total = n_parametros * palabras_par
    return [min(MAX_DATOS, total - i)
            for i in range(0, total, MAX_DATOS)]


def carga(mensajes, marco):
    """Ocupación: mensajes = [(n_datos, tipo, veces por marco)]."""
    t = sum(mensaje(n, tipo) * k for n, tipo, k in mensajes)
    return t / marco


def marco_menor(frecuencias_hz):
    """Marco menor (s) y mayor para un plan cíclico: el menor es el
    periodo de la frecuencia más alta; el mayor, el de la más baja."""
    return 1 / max(frecuencias_hz), 1 / min(frecuencias_hz)


def veces_por_marco(hz, marco_mayor):
    return math.ceil(hz * marco_mayor)

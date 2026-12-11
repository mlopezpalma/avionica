# MicroPython para Raspberry Pi Pico 2 (o Pico): emisor ARINC 429
# a niveles lógicos de 3,3 V, sin transceptor de línea.
#
# GP14 hace de «HI» (pulso de un 1) y GP15 de «LO» (pulso de un 0):
# un bit dura 10 ciclos de la máquina PIO (5 de pulso y 5 nulos) y
# entre palabras quedan al menos 4 bits nulos. Con freq = 1 MHz sale
# a 100 kbit/s; con 125 kHz, a 12,5 kbit/s.
#
# NO lo conectes a un bus de un avión ni a un equipo real: le faltan
# el transceptor (±10 V diferenciales) y todas las protecciones.
# Para recibir, usa otro Pico, un analizador lógico barato o el
# laboratorio de Python con datos/13_captura_429.csv.
# Los autores lo dan como punto de partida: compruébalo con el
# analizador antes de fiarte de los tiempos.
import rp2
from machine import Pin
import time


@rp2.asm_pio(sideset_init=(rp2.PIO.OUT_LOW, rp2.PIO.OUT_LOW),
             out_shiftdir=rp2.PIO.SHIFT_RIGHT)
def tx429():
    pull(block)            .side(0)
    set(y, 31)             .side(0)
    label("bit")
    out(x, 1)              .side(0)
    jmp(not_x, "cero")     .side(0)
    nop()                  .side(1) [4]     # HI: 5 ciclos
    jmp(y_dec, "bit")      .side(0) [2]
    jmp("hueco")           .side(0)
    label("cero")
    nop()                  .side(2) [4]     # LO: 5 ciclos
    jmp(y_dec, "bit")      .side(0) [2]
    label("hueco")
    nop()                  .side(0) [7]     # 4 bits = 40 ciclos
    nop()                  .side(0) [7]
    nop()                  .side(0) [7]
    nop()                  .side(0) [7]
    nop()                  .side(0) [7]


def paridad(w):
    n = bin(w & 0x7FFFFFFF).count("1")
    return w | ((0 if n % 2 else 1) << 31)


# Altitud de 12 000 ft (etiqueta 203) y 280,3 kt (etiqueta 206) de la
# tabla didáctica, sin el bit de paridad: lo pone paridad().
PALABRAS = [0x617700C1, 0x64614061]

sm = rp2.StateMachine(0, tx429, freq=1_000_000, sideset_base=Pin(14))
sm.active(1)
while True:
    for w in PALABRAS:
        sm.put(paridad(w))
    time.sleep_ms(62)          # unas 16 veces por segundo

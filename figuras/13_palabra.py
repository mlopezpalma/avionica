"""Figura 13.1: la palabra ARINC 429 de la altitud y su señal.

Arriba, los campos de la palabra E17700C1 (altitud de 12 000 ft con la
escala didáctica: etiqueta 203, rango 131 072 ft, 17 bits), en el orden
en que salen por la línea. Abajo, la tensión diferencial RZ bipolar.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import a429  # noqa: E402

w = a429.codificar_bnr(12000, "203", 131072, 17)
bits = a429.bits_linea(w)
dt, v = a429.senal([w], muestras_bit=20, hueco=2)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 2.9), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1.6]})
campos = [(1, 8, "etiqueta 203"), (9, 10, "SDI"),
          (11, 28, "datos: 12 000 × 1 ft"), (29, 29, "signo"),
          (30, 31, "SSM"), (32, 32, "P")]
for k, (i, j, txt) in enumerate(campos):
    a1.add_patch(plt.Rectangle((i - 1, 0), j - i + 1, 1,
                               fc="0.9" if k % 2 else "white",
                               ec="black", lw=0.6))
    a1.text((i + j - 1) / 2, 0.72, txt, ha="center", va="center",
            fontsize=7, rotation=0 if j - i > 3 else 90)
for k, b in enumerate(bits):
    a1.text(k + 0.5, 0.25, str(b), ha="center", va="center", fontsize=7)
a1.axvspan(32, 34, color="0.85")
a1.set_ylim(0, 1)
a1.set_yticks([])
a1.set_title("a) campos, en el orden de salida (bit 1 primero)",
             loc="left")
t = [k / 20 for k in range(len(v))]
a2.plot(t, v, color="black", lw=0.8)
a2.set_ylim(-13, 13)
a2.set_yticks([-10, 0, 10])
a2.set_ylabel("V diferencial")
a2.set_xlabel("tiempo de bit (10 µs a 100 kbit/s)")
a2.set_title("b) señal RZ bipolar: +10 V un 1, −10 V un 0, 0 V entre "
             "pulsos", loc="left")
a2.set_xlim(0, 34)
a2.axvspan(32, 34, color="0.85")
a2.text(33, -6, "hueco", ha="center", fontsize=7, rotation=90)
fig.tight_layout()
guardar(fig, "13-palabra.png")

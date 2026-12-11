"""Figura 11.1: una respuesta de modo S tal como la muestrea un SDR.

Primeros 24 µs de un mensaje (preámbulo de 8 µs y 16 bits de datos),
muestreados a 2 MS/s, sin ruido y con una relación señal/ruido de
10 dB (ruido gaussiano inventado, semilla fija).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import modos as M  # noqa: E402

h = "8D4840D6202CC371C32CE0576098"
x = M.modular(h)
rng = np.random.default_rng(1)
sig = np.sqrt(10 ** (-10 / 10) / 2)
ruido = rng.normal(0, sig, (2, len(x)))
mag = np.abs(x + ruido[0] + 1j * ruido[1])
n = 48
t = np.arange(n) / 2
fig, ax = plt.subplots(figsize=(ANCHO, 2.4))
ax.step(t, x[:n] + 1.6, where="post", color="black", lw=0.9)
ax.step(t, mag[:n], where="post", color="0.35", lw=0.8)
for i, b in enumerate(M.bits(h)[:16]):
    ax.text(8.5 + i, 2.75, b, ha="center", fontsize=7)
ax.axvspan(0, 8, color="0.9", lw=0)
ax.text(4, 2.75, "preámbulo", ha="center", fontsize=7)
ax.text(24.3, 2.1, "ideal", fontsize=7, va="center")
ax.text(24.3, 0.6, "SNR 10 dB", fontsize=7, va="center")
ax.set_xlim(0, 27.5)
ax.set_ylim(-0.1, 3.0)
ax.set_yticks([])
ax.set_xlabel("tiempo (µs)")
for s in ("left", "right", "top"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
guardar(fig, "11-ppm.png")

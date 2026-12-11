"""Figura 22.1: tiempo para detectar una suplantación de GNSS que
arrastra la posición con aceleración a, comparando con una inercial
que vuela sola, para tres clases de inercial (sesgos hipotéticos).
Líneas: fórmula de t_deteccion (sesgo típico); puntos: mediana de
2000 vuelos simulados (solo donde se detecta más de la mitad).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import ciber as C  # noqa: E402

SG, K = 3.0, 5.0
clases = (("navegación", 2.5e-4, "-", "o"), ("táctica", 2e-3, "--", "s"),
          ("MEMS", 1e-2, ":", "^"))
fig, ax = plt.subplots(figsize=(ANCHO, 2.8))
a = np.logspace(-4, -0.5, 200)
for nombre, sb, ls, mk in clases:
    t = [C.t_deteccion(x, sb, SG, K) for x in a]
    ax.loglog(a, t, color="black", ls=ls, label=f"inercial {nombre}")
    ax.axvline(K * sb, color="0.7", lw=0.6)
    for x in (5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 1e-1):
        mc = C.montecarlo_deteccion(x, sb, SG, K, n=500)
        if mc["fraccion"] > 0.5:
            ax.plot(x, mc["mediana_s"], mk, color="black", ms=3.5,
                    mfc="white")
ax.set_ylim(10, 1000)
ax.set_xlim(1e-4, 0.3)
ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1])
ax.set_xticklabels(["0,0001", "0,001", "0,01", "0,1"])
ax.set_yticks([10, 30, 100, 300, 1000])
ax.set_yticklabels(["10", "30", "100", "300", "1000"])
ax.minorticks_off()
ax.set_xlabel("aceleración de arrastre del suplantador (m/s²)")
ax.set_ylabel("tiempo hasta detectar (s)")
ax.text(1.3e-4, 600, "zona oculta: a ≤ k·σb, a la izquierda\nde cada "
        "línea vertical gris", fontsize=7, color="0.3", va="center")
ax.legend(frameon=False, loc="lower left", fontsize=7)
fig.tight_layout()
guardar(fig, "22-deteccion.png")

"""Figura 16.2: tensión a la entrada del convertidor durante un corte
de alimentación de 50 ms (supuesto), con el condensador calculado para
bajar de 22 V (límite inferior normal de MIL-STD-704F) a 16 V (mínimo
supuesto del convertidor) con 40 W de entrada y rendimiento 0,85.
Con el mismo condensador, empezar en 28 V da más margen.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import hardware as H  # noqa: E402

P, T, V2, ETA = 40.0, 0.05, 16.0, 0.85
C = H.condensador(P, T, H.V_MIN_704, V2, ETA)
t = np.linspace(0, 0.08, 400)
fig, ax = plt.subplots(figsize=(ANCHO, 2.4))
for v1, ls in ((H.V_NOM, "--"), (H.V_MIN_704, "-")):
    v2 = v1 ** 2 - 2 * P * t / (ETA * C)
    v = np.sqrt(np.clip(v2, 0, None))
    ax.plot(t * 1000, v, color="black", ls=ls,
            label=f"empieza en {v1:.0f} V")
ax.axhline(V2, color="0.5", lw=0.6, ls=":")
ax.text(62, V2 + 0.4, "mínimo del convertidor", fontsize=7)
ax.axvline(T * 1000, color="0.6", lw=0.6)
ax.text(T * 1000 + 1, 26, "fin del corte", fontsize=7)
ax.set_xlabel("tiempo desde el corte (ms)")
ax.set_ylabel("tensión (V)")
ax.set_ylim(10, 30)
ax.legend(frameon=False, loc="lower left")
coma(ax)
fig.tight_layout()
guardar(fig, "16-corte.png")

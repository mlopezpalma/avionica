"""Figura 12.3: una microrráfaga a lo largo de la aproximación.

Modelo didáctico INVENTADO (viento horizontal máximo 12 m/s, corriente
descendente máxima 5 m/s, radio 1500 m) a 75 m/s. a) Viento de cola
y vertical. b) Factor F y su media en 1 km frente al umbral de 0,1.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import anticolision as K  # noqa: E402

x = np.linspace(-6000, 6000, 2401)
wx, w = K.viento_microrrafaga(x, 12, 5, 1500)
f = K.factor_f_trayectoria(x, 75, 12, 5, 1500)
fm = K.media_movil(x, f, 1000)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.6), sharex=True)
a1.plot(x / 1000, wx, color="black", label="horizontal (+ de cola)")
a1.plot(x / 1000, w, color="black", ls="--", label="vertical (+ arriba)")
a1.axhline(0, color="0.6", lw=0.6)
a1.set_ylabel("viento (m/s)")
a1.set_title("a) viento que encuentra el avión", loc="left")
a1.legend(loc="upper left", frameon=False)
a2.plot(x / 1000, f, color="0.5", lw=0.8, label="F instantáneo")
a2.plot(x / 1000, fm, color="black", label="F medio en 1 km")
a2.axhline(0.1, color="black", lw=0.6, ls=":")
a2.text(-5.8, 0.11, "umbral 0,1", fontsize=7)
a2.set_xlabel("distancia al centro (km)")
a2.set_ylabel("factor F")
a2.set_title("b) factor de riesgo", loc="left")
a2.legend(loc="upper right", frameon=False)
for a in (a1, a2):
    coma(a)
    a.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "12-microrrafaga.png")

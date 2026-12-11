"""Figura 6.2: error de posición de una inercial libre durante 6 h.

a) Sesgo de acelerómetro de 100 µg: sin lazo de Schuler crece como
½·b·t²; con él, oscila con periodo de 84 min y queda acotado. b) Deriva
de giróscopo de 0,01 °/h: con Schuler crece como R·ε·t (unos 0,6 NM/h),
frente al requisito de 2 NM/h del 14 CFR 121 ap. G. Valores ilustrativos.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import inercial as I  # noqa: E402

t = np.linspace(0, 6 * 3600, 2000)
h = t / 3600
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.3))
b = 100e-6 * I.G
a1.plot(h, I.error_acel(b, t, False) / 1000, "k--", label="sin Schuler")
a1.plot(h, I.error_acel(b, t, True) / 1000, "k-", label="con Schuler")
a1.set_ylim(0, 5)
a1.set_xlabel("tiempo (h)")
a1.set_ylabel("error de posición (km)")
a1.set_title("a) acelerómetro, 100 µg")
a1.legend(frameon=False, loc="upper left")
eps = 0.01 * I.GRADO_H
a2.plot(h, I.error_giro(eps, t) / 1852, "k-", label="deriva 0,01 °/h")
a2.plot(h, 2 * h, color="0.55", ls=":", label="2 NM/h (ap. G)")
a2.set_xlabel("tiempo (h)")
a2.set_ylabel("error de posición (NM)")
a2.set_title("b) giróscopo, 0,01 °/h")
a2.legend(frameon=False, loc="upper left")
for a in (a1, a2):
    coma(a)
    a.set_xlim(0, 6)
fig.tight_layout()
guardar(fig, "06-schuler.png")

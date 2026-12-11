"""Figura 1 del capítulo 2: la atmósfera estándar hasta 20 km.

a) Temperatura; b) presión y densidad relativas al nivel del mar, en
escala logarítmica. Calculado con avionica/atmosfera.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import atmosfera as ISA  # noqa: E402

h = [100.0 * i for i in range(0, 201)]
km = [x / 1000 for x in h]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.7), sharey=True)
a1.plot([ISA.temperatura(x) - 273.15 for x in h], km, color="black")
a1.axhline(11, color="0.6", lw=0.6, ls="--")
a1.text(-50, 11.4, "tropopausa", fontsize=7, color="0.25")
a1.set_xlabel("temperatura (°C)")
a1.set_ylabel("altitud geopotencial (km)")
a1.set_title("a) temperatura", loc="left")
a2.semilogx([ISA.presion(x) / ISA.P0 for x in h], km, color="black",
            label="p/p₀")
a2.semilogx([ISA.densidad(x) / ISA.RHO0 for x in h], km, color="black",
            ls="--", label="ρ/ρ₀")
a2.axhline(11, color="0.6", lw=0.6, ls="--")
a2.set_xlabel("cociente con el nivel del mar")
a2.set_title("b) presión y densidad", loc="left")
a2.legend(frameon=False, loc="upper right")
for a in (a1, a2):
    a.grid(True, color="0.88", lw=0.5)
coma(a1)
a2.set_xticks([0.1, 0.2, 0.5, 1])
a2.set_xticklabels(["0,1", "0,2", "0,5", "1"])
fig.tight_layout()
guardar(fig, "02-isa.png")

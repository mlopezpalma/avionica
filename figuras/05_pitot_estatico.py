"""Figura 5.1: el sistema pitot-estático y el computador de datos de aire.

Esquema: la sonda pitot (presión total pt) con su drenaje, la toma
estática en el costado (ps), los dos tubos que llegan al ADC y lo que
este calcula. Un solo eje en décimas de pulgada.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import guardar, plt  # noqa: E402

from matplotlib.patches import FancyBboxPatch, Polygon  # noqa: E402

FS = 7
W, H = 45, 16.5
fig = plt.figure(figsize=(W / 10, H / 10))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_xlim(0, 46)
ax.set_aspect("equal")
ax.axis("off")

# fuselaje (trozo)
ax.plot([1, 23], [9, 9], color="black", lw=0.8)
ax.plot([1, 23], [2, 2], color="black", lw=0.8)
ax.text(12, 0.8, "fuselaje", ha="center", fontsize=FS)
# sonda pitot
ax.add_patch(Polygon([[4, 13.6], [12, 13.6], [12, 14.4], [4, 14.4]],
                     closed=True, fc="0.85", ec="black", lw=0.7))
ax.plot([10, 10], [13.6, 9], color="black", lw=0.7)
ax.annotate("", xy=(4, 14), xytext=(1, 14),
            arrowprops=dict(arrowstyle="-|>", lw=0.6))
ax.text(0.5, 15.2, "aire", fontsize=FS)
ax.text(6.5, 15.3, "pitot: pt = ps + qc", fontsize=FS, ha="left")
ax.plot([7.5], [13.6], "ko", ms=1.5)
ax.text(5.6, 12.2, "drenaje", fontsize=FS)
# toma estática
ax.plot([17, 17], [9, 8.4], color="black", lw=2)
ax.text(17, 10.0, "toma estática: ps", fontsize=FS, ha="center")
# tubos al ADC
ax.plot([10, 10, 26], [9, 6, 6], color="black", lw=0.7)
ax.plot([17, 17, 26], [8.4, 4, 4], color="black", lw=0.7, ls="--")
ax.text(21, 6.4, "pt", fontsize=FS)
ax.text(21, 4.4, "ps", fontsize=FS)
ax.add_patch(FancyBboxPatch((26, 2), 7, 6,
                            boxstyle="round,pad=0,rounding_size=0.6",
                            fc="0.85", ec="black", lw=0.7))
ax.text(29.5, 5, "ADC", ha="center", va="center", fontsize=FS + 1)
ax.text(30, 10.3, "sonda TAT", ha="center", fontsize=FS)
ax.plot([29.5, 29.5], [9.8, 8], color="0.4", lw=0.6)
salidas = ["altitud de presión (ps)", "CAS (qc)", "Mach (qc/ps)",
           "TAS (Mach, TAT)", "velocidad vertical (dps/dt)"]
for i, t in enumerate(salidas):
    y = 7.6 - 1.4 * i
    ax.annotate("", xy=(35.2, y), xytext=(33, 5),
                arrowprops=dict(arrowstyle="-|>,head_width=0.1",
                                lw=0.5))
    ax.text(35.5, y, t, fontsize=FS, va="center")
guardar(fig, "05-pitot-estatico.png")

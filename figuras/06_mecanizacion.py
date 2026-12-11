"""Figura 6.1: mecanización strapdown en el plano y el lazo de Schuler.

Diagrama de bloques: giróscopos -> actitud; acelerómetros -> giro a
ejes de navegación -> resta de la gravedad -> dos integraciones. La
línea de trazos es la realimentación por la que un error de posición
inclina la vertical calculada (lazo de Schuler). Un solo eje en
décimas de pulgada.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import guardar, plt  # noqa: E402

from matplotlib.patches import FancyBboxPatch  # noqa: E402

GRIS = "0.85"
FS = 7
W, H = 45, 16


def caja(ax, x, y, w, h, texto, fondo="white"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.6",
                                fc=fondo, ec="black", lw=0.7))
    ax.text(x, y, texto, ha="center", va="center", fontsize=FS)


def flecha(ax, a, b, ls="-", texto=None, dy=0.8):
    ax.annotate("", xy=b, xytext=a,
                arrowprops=dict(arrowstyle="-|>,head_width=0.15,"
                                "head_length=0.3", color="black", lw=0.6,
                                ls=ls, shrinkA=0, shrinkB=0))
    if texto:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, texto,
                ha="center", va="bottom", fontsize=FS)


fig = plt.figure(figsize=(W / 10, H / 10))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_ylim(-0.5, H)
ax.set_aspect("equal")
ax.axis("off")

caja(ax, 4.5, 13, 7.5, 3, "Giróscopos\nω (cuerpo)", GRIS)
caja(ax, 4.5, 5, 7.5, 3, "Acelerómetros\nf (cuerpo)", GRIS)
caja(ax, 15, 13, 8, 3, "Actitud\n∫ ω dt")
caja(ax, 15, 5, 8, 3, "Giro a ejes\nde navegación")
caja(ax, 25.3, 5, 7.4, 3, "+ gravedad\ng(posición)")
caja(ax, 33, 5, 4.6, 3, "∫ dt")
caja(ax, 40.5, 5, 5.6, 3, "∫ dt")
flecha(ax, (8.25, 13), (11, 13))
flecha(ax, (8.25, 5), (11, 5))
flecha(ax, (15, 11.5), (15, 6.5), texto=None)
ax.text(15.5, 9, "matriz de actitud", fontsize=FS, va="center")
flecha(ax, (19, 5), (21.6, 5))
flecha(ax, (29, 5), (30.7, 5))
flecha(ax, (35.3, 5), (37.7, 5), texto="v")
ax.text(40.5, 7.0, "posición", ha="center", fontsize=FS)
# lazo de Schuler: posición -> gravedad e inclinación de la vertical
ax.plot([43.3, 44.3, 44.3, 25.3, 25.3], [5, 5, 2.2, 2.2, 3.5],
        color="black", lw=0.6, ls="--")
flecha(ax, (25.3, 2.4), (25.3, 3.5), ls="--")
ax.text(34.8, 1.6, "lazo de Schuler: la posición fija la vertical",
        ha="center", va="top", fontsize=FS)
guardar(fig, "06-mecanizacion.png")

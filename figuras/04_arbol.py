"""Figura 1 del capítulo 4: árbol de fallos del laboratorio.

Suceso cumbre: velocidad errónea en los dos PFD sin aviso (sistema de
datos de aire inventado de datos/04_datos_aire.json).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Circle, Polygon  # noqa

fig, ax = plt.subplots(figsize=(ANCHO, 3.6))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")


def caja(x, y, texto, w=3.0, h=0.9):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.04", fc="white",
                                ec="black", lw=0.7))
    ax.text(x, y, texto, ha="center", va="center", fontsize=7)


def puerta(x, y, texto):
    ax.add_patch(Polygon([(x - 0.45, y - 0.35), (x + 0.45, y - 0.35),
                          (x + 0.45, y + 0.1), (x, y + 0.45),
                          (x - 0.45, y + 0.1)], closed=True, fc="0.85",
                         ec="black", lw=0.7))
    ax.text(x, y - 0.05, texto, ha="center", va="center", fontsize=7,
            weight="bold")


def basico(x, y, texto, latente=False):
    ax.add_patch(Circle((x, y), 0.42, fc="0.6" if latente else "white",
                        ec="black", lw=0.7))
    ax.text(x, y - 0.75, texto, ha="center", va="top", fontsize=7)


def linea(x1, y1, x2, y2):
    ax.plot([x1, x2], [y1, y2], color="black", lw=0.6)


caja(5, 9.4, "velocidad errónea en los dos PFD\nsin aviso", w=4.4)
linea(5, 8.95, 5, 8.5)
puerta(5, 8.1, "Y")
linea(5, 7.75, 2.8, 7.2)
linea(5, 7.75, 7.6, 7.2)
caja(2.8, 6.75, "datos erróneos\nen dos canales o más", w=3.4)
basico(7.6, 6.6, "monitor fallado\n(latente, τ)", latente=True)
linea(2.8, 6.3, 2.8, 5.85)
puerta(2.8, 5.45, "O")
linea(2.8, 5.1, 1.6, 4.5)
linea(2.8, 5.1, 5.2, 4.1)
caja(1.6, 4.05, "2 de 3 canales", w=2.4)
basico(5.2, 3.7, "hielo en las\ntres sondas")
linea(1.6, 3.6, 1.6, 3.15)
puerta(1.6, 2.75, "2/3")
for i, x in enumerate((0.5, 1.6, 2.7), 1):
    linea(1.6, 2.4, x, 1.55)
    basico(x, 1.15, f"canal {i}\nerróneo")
ax.text(9.9, 0.2, "gris: fallo latente", ha="right", fontsize=7,
        color="0.3")
fig.tight_layout()
guardar(fig, "04-arbol.png")

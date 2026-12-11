"""Figura 1: tres maneras de organizar la aviónica.

Analógica (cada sensor con su instrumento), federada (un equipo por
función unidos por buses ARINC 429) y modular integrada (funciones
como particiones en armarios comunes, unidos por una red AFDX doble).
Un solo eje en décimas de pulgada: lo que se dibuja mide lo que se
imprime, y los textos de 7 pt caben en sus cajas.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import guardar, plt  # noqa: E402

from matplotlib.patches import FancyBboxPatch  # noqa: E402

GRIS = "0.85"
OSCURO = "0.35"
FS = 7
W, H = 46, 30   # décimas de pulgada


def caja(ax, x, y, w, h, texto="", fondo="white", fs=FS):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.6",
                                fc=fondo, ec="black", lw=0.7))
    if texto:
        ax.text(x, y, texto, ha="center", va="center", fontsize=fs)


def flecha(ax, a, b, color="black", lw=0.6):
    ax.annotate("", xy=b, xytext=a,
                arrowprops=dict(arrowstyle="-|>,head_width=0.15,"
                                "head_length=0.3", color=color, lw=lw,
                                shrinkA=0, shrinkB=0))


fig = plt.figure(figsize=(W / 10, H / 10))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_aspect("equal")
ax.axis("off")

# separadores y títulos
for x in (15, 30.5):
    ax.plot([x, x], [1, 28], color="0.7", lw=0.5)
for x, t in ((0.5, "a) Analógica"), (15.8, "b) Federada"),
             (31.3, "c) Modular integrada")):
    ax.text(x, 28.6, t, fontsize=8, ha="left", va="center")

# a) analógica: cada toma o sensor con su instrumento
sens = ["Pitot", "Estática", "Giróscopo", "Brújula"]
inst = ["Anemómetro", "Altímetro", "Horizonte", "Rumbo"]
for i, (s, m) in enumerate(zip(sens, inst)):
    y = 24.5 - 5.5 * i
    caja(ax, 3.5, y, 5.8, 2.8, s, GRIS)
    caja(ax, 11.0, y, 6.8, 2.8, m)
    flecha(ax, (6.4, y), (7.6, y))
flecha(ax, (6.4, 19.4), (7.6, 23.6), color=OSCURO, lw=0.5)
ax.text(7.5, 3.0, "una magnitud,\nun instrumento", ha="center",
        fontsize=FS, color=OSCURO)

# b) federada: un equipo (LRU) por función, pares 429 punto a punto
lru = {"ADC": (18.0, 24), "IRS": (18.0, 17), "GNSS": (18.0, 10),
       "FMS": (23.2, 13.5), "FCC": (23.2, 6),
       "PFD": (28.2, 24), "ND": (28.2, 17), "EICAS": (28.2, 10)}
ANCH = {"FMS": 3.6, "FCC": 3.6}
for n, (x, y) in lru.items():
    caja(ax, x, y, ANCH.get(n, 4.0), 2.6, n,
         GRIS if x < 20 else "white")
pares = [("ADC", "PFD"), ("IRS", "ND"), ("ADC", "FMS"), ("IRS", "FMS"),
         ("GNSS", "FMS"), ("FMS", "ND"), ("FMS", "FCC"), ("IRS", "FCC"),
         ("FCC", "EICAS"), ("IRS", "PFD"), ("GNSS", "FCC")]
for a, b in pares:
    (xa, ya), (xb, yb) = lru[a], lru[b]
    if xa == xb:
        flecha(ax, (xa, ya - 1.3), (xb, yb + 1.3), lw=0.5)
    else:
        sa = ANCH.get(a, 4.0) / 2 * (1 if xb > xa else -1)
        sb = ANCH.get(b, 4.0) / 2 * (1 if xb > xa else -1)
        flecha(ax, (xa + sa, ya), (xb - sb, yb), lw=0.5)
ax.text(23.2, 2.2, "cada flecha: un par\nARINC 429", ha="center",
        fontsize=FS, color=OSCURO)

# c) IMA: armarios con particiones y red AFDX doble (A y B)
fun = (("FMS", "FCC", "Avisos"), ("Aire", "Comb.", "Mant."))
for i, y in enumerate((23.5, 16.5)):
    caja(ax, 38.2, y, 14.4, 5.6)
    ax.text(31.6, y + 1.8, f"Armario {i + 1}", fontsize=FS, va="center")
    for j, f in enumerate(fun[i]):
        caja(ax, 33.8 + 4.4 * j, y - 0.8, 4.1, 2.4, f, GRIS)
for k, (y, et) in enumerate(((11.2, "A"), (9.6, "B"))):
    ax.plot([31.4, 43.4], [y, y], color="black" if k == 0 else OSCURO,
            lw=1.6, ls="-" if k == 0 else "--")
    ax.text(43.9, y, et, fontsize=FS, va="center", ha="left")
for x in (34.0, 42.4):
    ax.plot([x, x], [9.6, 13.7], color="black", lw=0.5)
for x, n in zip((33.4, 38.2, 43.0), ("Sensor", "Pantalla", "Motor")):
    caja(ax, x, 5.6, 4.4, 2.6, n, fs=FS)
    ax.plot([x, x], [6.9, 9.6], color="black", lw=0.5)
ax.text(38.2, 2.2, "red AFDX doble; funciones\nen particiones (ARINC 653)",
        ha="center", fontsize=FS, color=OSCURO)

guardar(fig, "01-arquitecturas.png")

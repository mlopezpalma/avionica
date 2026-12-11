"""Estilo común de las figuras: grises, 300 ppp, letra de 7,5 pt o más."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PNG = Path(__file__).resolve().parent / "png"
ANCHO = 4.5   # pulgadas: cabe en la caja de 4,7 in con el recorte

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "axes.linewidth": 0.6,
    "lines.linewidth": 1.2,
    "axes.formatter.use_locale": False,
})


def guardar(fig, nombre):
    PNG.mkdir(exist_ok=True)
    fig.savefig(PNG / nombre, dpi=300, bbox_inches="tight", pad_inches=0.03,
                facecolor="white")
    plt.close(fig)
    from PIL import Image   # grises de verdad: el libro va en negro
    Image.open(PNG / nombre).convert("L").save(PNG / nombre, dpi=(300, 300))
    return PNG / nombre


def coma(ax, eje="both"):
    """Coma decimal en los ejes lineales."""
    from matplotlib.ticker import FuncFormatter
    f = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    if eje in ("x", "both"):
        ax.xaxis.set_major_formatter(f)
    if eje in ("y", "both"):
        ax.yaxis.set_major_formatter(f)

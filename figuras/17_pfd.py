"""Figura: dos cuadros del PFD del laboratorio 17.

Avión hipotético de avionica/dinamica.py; alabeo prescrito inventado.
a) a los 4 s, con el morro subiendo; b) a los 12 s, en giro de 20°.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab17", RAIZ / "laboratorios" / "17_pfd.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = lab.ejecutar()
fig, axs = plt.subplots(1, 2, figsize=(ANCHO, 1.75))
for ax, c, et in zip(axs, (r["cuadros"][1], r["cuadros"][2]),
                     ("a)", "b)")):
    lab.dibujar(ax, c)
    ax.set_title(f"{et} t = {c['t']:.0f} s", fontsize=8)
fig.tight_layout(w_pad=0.5)
guardar(fig, "17-pfd.png")

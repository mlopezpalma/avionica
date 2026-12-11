"""Figura 2 del capítulo 3: objetivos de DO-178C por nivel de software.

Cifras que se suelen citar en fuentes secundarias (la norma es de
pago): objetivos totales y los que exigen independencia.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import certificacion as C  # noqa: E402

niveles = list("ABCDE")
tot = [C.DO178C[n][0] for n in niveles]
ind = [C.DO178C[n][1] for n in niveles]
fig, ax = plt.subplots(figsize=(ANCHO, 2.5))
x = range(len(niveles))
ax.bar([i - 0.18 for i in x], tot, width=0.36, color="0.75",
       edgecolor="black", lw=0.6, label="objetivos")
ax.bar([i + 0.18 for i in x], ind, width=0.36, color="0.3",
       edgecolor="black", lw=0.6, label="con independencia")
for i, (t, d) in enumerate(zip(tot, ind)):
    ax.text(i - 0.18, t + 1.5, str(t), ha="center", fontsize=7)
    ax.text(i + 0.18, d + 1.5, str(d), ha="center", fontsize=7)
ax.set_xticks(list(x))
ax.set_xticklabels([f"nivel {n}" for n in niveles])
ax.set_ylim(0, 82)
ax.set_ylabel("objetivos de DO-178C")
ax.legend(frameon=False, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
guardar(fig, "03-objetivos.png")

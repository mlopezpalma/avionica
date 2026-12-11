"""Figura 2 del capítulo 2: potencia necesaria de la avioneta inventada.

Polar parabólica de datos/02_aviones_didacticos.json, a nivel del mar
y a 3000 m ISA, con la potencia útil (constante, hipótesis) y las
velocidades de mínima resistencia y de mínima potencia.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import atmosfera as ISA  # noqa: E402
from avionica import vuelo as V  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
A = json.loads((RAIZ / "datos" / "02_aviones_didacticos.json")
               .read_text(encoding="utf-8"))["avioneta"]
k = V.k_inducida(A["b_m"], A["S_m2"], A["e"])
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
for h, ls in ((0, "-"), (3000, "--")):
    rho = ISA.densidad(h)
    vs = V.v_perdida(A["masa_kg"], rho, A["S_m2"], A["CLmax"])
    v = [vs + 0.25 * i for i in range(int((75 - vs) / 0.25))]
    p = [V.potencia_necesaria(A["masa_kg"], rho, x, A["S_m2"], A["CD0"], k)
         / 1000 for x in v]
    ax.plot(v, p, color="black", ls=ls, label=f"necesaria, {h} m ISA")
    vmd = V.v_finesa_max(A["masa_kg"], rho, A["S_m2"], A["CD0"], k)
    pmd = V.potencia_necesaria(A["masa_kg"], rho, vmd, A["S_m2"], A["CD0"],
                               k) / 1000
    ax.plot([vmd], [pmd], "o", color="black", ms=3.5)
    ax.plot([vs], [p[0]], "|", color="black", ms=8)
ax.axhline(A["potencia_util_W"] / 1000, color="0.5", lw=0.9)
ax.text(31, A["potencia_util_W"] / 1000 + 2, "potencia útil (hipótesis)",
        fontsize=7, color="0.3")
ax.set_xlabel("velocidad verdadera (m/s)")
ax.set_ylabel("potencia (kW)")
ax.set_ylim(0, 110)
ax.legend(frameon=False, loc="upper left")
ax.grid(True, color="0.88", lw=0.5)
coma(ax)
fig.tight_layout()
guardar(fig, "02-potencia.png")

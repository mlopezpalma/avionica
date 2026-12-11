"""Figura 18-inestable: un avión con estabilidad relajada, libre y con
la ley de mando, frente al avión estable. Avión hipotético.

Perturbación: alfa 0,5° por encima del equilibrio en t = 0, mandos
fijos (libre) o con la ley de velocidad de cabeceo (orden cero).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import dinamica as D  # noqa: E402
from avionica import mandos as M  # noqa: E402

DT = 0.02
fig, ax = plt.subplots(figsize=(ANCHO, 2.6))
casos = [(-1.2, False, "estable (Cmα = −1,2), mandos fijos", "-"),
         (0.15, False, "inestable (Cmα = +0,15), mandos fijos", "--"),
         (0.15, True, "inestable con la ley de mando", "-.")]
for cma, ley_on, et, ls in casos:
    p = D.avion("crucero", Cma=cma)
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    x1 = x0.copy()
    x1[1] += math.radians(0.5)
    ley = M.LeyCabeceo(u0[0], x0[1], dt=DT)

    def mando(t, x, ley=ley, u0=u0, ley_on=ley_on):
        return (ley(0.0, x[1], x[2]) if ley_on else u0[0], u0[1])

    t, X, _ = D.simular(p, x1, mando, 20.0, DT)
    da = [math.degrees(a - x0[1]) for a in X[:, 1]]
    ax.plot(t, da, ls=ls, color="black", label=et)
ax.set_ylim(-0.5, 4)
ax.set_xlim(0, 20)
ax.set_xlabel("tiempo (s)")
ax.set_ylabel("alfa − alfa de equilibrio (°)")
ax.legend(loc="upper left", frameon=False)
coma(ax)
fig.tight_layout()
guardar(fig, "18-inestable.png")

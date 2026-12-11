"""Figura 19-altitud: cambio de 1000 ft con lógica de modos.

Arriba, la altitud con las fases V/S, ALT* y ALT; abajo, la velocidad
con y sin empuje automático. Avión hipotético de avionica/dinamica.py.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import dinamica as D  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab19", RAIZ / "laboratorios" / "19_altitud.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

p = D.avion("crucero")
x0, u0 = D.equilibrio(230.0, 10000.0, p)
con = lab.vuelo(p, x0, u0, 304.8, t_fin=120.0)
sin = lab.vuelo(p, x0, u0, 304.8, autoempuje=False, t_fin=120.0)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.6), sharex=True)
a1.plot(con["t"], con["X"][:, 4] - x0[4], color="black")
a1.axhline(304.8, color="0.6", lw=0.6)
tc = [0.0] + [t for _, t in con["metricas"]["modos"]] + [120.0]
for (t0, t1), nom, g in zip(zip(tc[:-1], tc[1:]), ("V/S", "ALT*", "ALT"),
                            ("1.0", "0.88", "0.95")):
    a1.axvspan(t0, t1, color=g, lw=0)
    a1.text(0.5 * (t0 + t1), 30, nom, ha="center", fontsize=7.5)
a1.set_ylabel("Δh (m)")
a2.plot(con["t"], con["X"][:, 0] - x0[0], color="black",
        label="con empuje automático")
a2.plot(sin["t"], sin["X"][:, 0] - x0[0], color="black", ls="--",
        label="gases fijos")
a2.set_ylabel("ΔV (m/s)")
a2.set_xlabel("tiempo (s)")
a2.legend(frameon=False, loc="lower left")
for a in (a1, a2):
    coma(a)
fig.tight_layout()
guardar(fig, "19-altitud.png")

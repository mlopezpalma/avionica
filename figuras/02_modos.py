"""Figura 3 del capítulo 2: los modos propios en el vuelo grabado.

Vuelo de la c172p de JSBSim 1.3.3 (datos/02_vuelo_*.csv). a) Pulso de
profundidad: velocidad verdadera, con la fugoide. b) Pulso de timón:
ángulo de resbalamiento, con el balanceo holandés.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab02", RAIZ / "laboratorios" / "02_primer_vuelo.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.6))
p = lab.leer("profundidad")["filas"]
a1.plot([f[0] for f in p if f[0] <= 160], [f[2] for f in p if f[0] <= 160],
        color="black", lw=0.9)
a1.set_ylabel("V (m/s)")
a1.set_xlabel("tiempo (s)")
a1.set_title("a) pulso de profundidad: fugoide", loc="left")
t = lab.leer("timon")["filas"]
a2.plot([f[0] for f in t if f[0] <= 20], [f[7] for f in t if f[0] <= 20],
        color="black", lw=0.9)
a2.axhline(0, color="0.7", lw=0.5)
a2.set_ylabel("β (°)")
a2.set_xlabel("tiempo (s)")
a2.set_title("b) pulso de timón: balanceo holandés", loc="left")
for a in (a1, a2):
    a.grid(True, color="0.88", lw=0.5)
    coma(a)
fig.tight_layout()
guardar(fig, "02-modos.png")

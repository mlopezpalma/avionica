"""Figura 18-voto: tres maneras de obtener alfa con un sensor que da
dos picos de 50,6° separados 1,2 s, y lo que hace la protección.

Laboratorio 18 (votacion): avión hipotético en crucero; el monitor
de dos sensores es un modelo simplificado, no el algoritmo real.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab18", RAIZ / "laboratorios" / "18_mandos.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

vo = lab.votacion()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.8), sharex=True)
estilos = {"promedio de tres": "--", "valor medio de tres": "-",
           "promedio de dos con monitor": ":"}
m = vo["valor medio de tres"]
a1.plot(m["t"], m["s1"], color="0.65", lw=0.8, label="sensor 1")
for k, ls in estilos.items():
    v = vo[k]
    a1.plot(v["t"], v["est"], ls=ls, color="black", label=k)
    a2.plot(v["t"], v["theta"], ls=ls, color="black", label=k)
a1.axhline(8, color="0.6", lw=0.6)
a1.text(16.2, 9, "alfa de protección", fontsize=7, color="0.3")
a1.set_ylabel("alfa estimada (°)")
a1.set_ylim(-2, 55)
a1.legend(loc="upper right", frameon=False, fontsize=7)
a2.set_ylabel("cabeceo respecto\nal inicial (°)")
a2.set_xlabel("tiempo (s)")
a2.set_xlim(8, 20)
coma(a1)
coma(a2)
fig.tight_layout()
guardar(fig, "18-voto.png")

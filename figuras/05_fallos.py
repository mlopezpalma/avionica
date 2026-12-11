"""Figura 5.3: lo que indica el ADC con tres fallos inventados.

a) Altitud indicada; b) CAS indicada, frente al tiempo, sin fallo, con
el pitot obstruido (toma y drenaje) desde 200 s, con las estáticas casi
tapadas (retraso de 120 s) y con hielo en el pitot entre 1500 y 1560 s.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import datos_aire as D  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab05", RAIZ / "laboratorios" / "05_datos_aire.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

estilos = {None: ("sin fallo", "k-", 1.4),
           "pitot": ("pitot obstruido", "k--", 1.0),
           "estatica": ("estáticas tapadas", "k:", 1.4),
           "hielo": ("hielo en el pitot", "0.55", 1.0)}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.9))
for f, (et, ls, lw) in estilos.items():
    d, s = lab.series(f)
    t = d["t"] / 60
    kw = dict(lw=lw, label=et)
    if ls.startswith("k"):
        a1.plot(t, s["h_presion"] / D.FT / 1000, ls, **kw)
        a2.plot(t, s["cas"] / D.KT, ls, **kw)
    else:
        a1.plot(t, s["h_presion"] / D.FT / 1000, color=ls, **kw)
        a2.plot(t, s["cas"] / D.KT, color=ls, **kw)
a1.set_xlabel("tiempo (min)")
a1.set_ylabel("altitud indicada (miles de ft)")
a1.set_title("a) altímetro")
a2.set_xlabel("tiempo (min)")
a2.set_ylabel("CAS indicada (kt)")
a2.set_title("b) anemómetro")
a2.set_ylim(0, 650)
for a in (a1, a2):
    coma(a)
fig.tight_layout(rect=(0, 0.13, 1, 1))
h, l = a2.get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="lower center", ncol=2, fontsize=7)
guardar(fig, "05-fallos.png")

"""Figura 16.1: temperatura del procesador y MTBF de la LRU frente al
caudal del ventilador, a nivel del mar y en un compartimento sin
presurizar a 12 km (ISA). LRU inventada de datos/16_lru.json, aire de
entrada a 40 °C; Arrhenius con las energías de activación supuestas.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab16", RAIZ / "laboratorios" / "16_lru.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

q = list(range(5, 121, 5))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.4))
for h, ls, et in ((0.0, "-", "nivel del mar"), (12000.0, "--", "12 km")):
    ter = [lab.ejecutar(caudal_m3_h=x, altitud_m=h)["termico"] for x in q]
    a1.plot(q, [t["filas"][0]["t"] for t in ter], color="black", ls=ls,
            label=et)
    a2.plot(q, [t["mtbf_h"] / 1000 for t in ter], color="black", ls=ls,
            label=et)
a1.set_xlabel("caudal (m³/h)")
a1.set_ylabel("procesador (°C)")
a2.set_xlabel("caudal (m³/h)")
a2.set_ylabel("MTBF (miles de h)")
a1.legend(frameon=False)
for ax in (a1, a2):
    ax.grid(True, color="0.88", lw=0.5)
    coma(ax)
a1.set_title("a) temperatura", loc="left")
a2.set_title("b) tiempo medio entre fallos", loc="left")
fig.tight_layout()
guardar(fig, "16-termico.png")

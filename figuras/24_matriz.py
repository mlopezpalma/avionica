"""Figura 24.2: matriz de trazabilidad del laboratorio 24. Filas:
requisitos; columnas: pruebas. Un cuadro negro es una prueba que
verifica ese requisito y pasa. Una fila vacía es un requisito sin
prueba; una columna vacía, una prueba sin requisito.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab24", RAIZ / "laboratorios" / "24_adc.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
m = lab.trazar()
pruebas = [f.__name__ for f in lab.cargar_pruebas()]
reqs = [f"{f['id']} ({f['metodo']})" for f in m["filas"]]
fig, ax = plt.subplots(figsize=(ANCHO, 2.9))
for i, f in enumerate(m["filas"]):
    for j, p in enumerate(pruebas):
        if p in f["pruebas"]:
            ax.add_patch(plt.Rectangle((j - 0.4, i - 0.4), 0.8, 0.8,
                                       color="black"))
for j, p in enumerate(pruebas):
    if p in m["pruebas_sin_req"]:
        ax.add_patch(plt.Rectangle((j - 0.5, -0.5), 1, len(reqs),
                                   color="0.85", zorder=0))
for i, f in enumerate(m["filas"]):
    if f["id"] in m["req_sin_prueba"]:
        ax.add_patch(plt.Rectangle((-0.5, i - 0.5), len(pruebas), 1,
                                   color="0.85", zorder=0))
ax.set_xlim(-0.5, len(pruebas) - 0.5)
ax.set_ylim(len(reqs) - 0.5, -0.5)
ax.set_xticks(range(len(pruebas)))
ax.set_xticklabels([p.replace("prueba_", "") for p in pruebas],
                   rotation=40, ha="right", fontsize=7)
ax.set_yticks(range(len(reqs)))
ax.set_yticklabels(reqs, fontsize=7)
ax.set_xticks([x - 0.5 for x in range(len(pruebas) + 1)], minor=True)
ax.set_yticks([y - 0.5 for y in range(len(reqs) + 1)], minor=True)
ax.grid(which="minor", color="0.6", lw=0.4)
ax.tick_params(which="minor", length=0)
fig.tight_layout()
guardar(fig, "24-matriz.png")

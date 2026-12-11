"""Figura 14.2: cota de cálculo de red frente a latencia simulada.

Para cada enlace virtual y destino de la red inventada del laboratorio
14, la cota de extremo a extremo (barra gris) y la mayor latencia
observada en la simulación con 50 fases al azar y con todas alineadas
(punto negro). Lee resultados/14_latencia_afdx.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402

R = Path(__file__).resolve().parents[1] / "resultados"
F = json.loads((R / "14_latencia_afdx.json").read_text("utf-8"))["filas"]
fig, ax = plt.subplots(figsize=(ANCHO, 4.6))
y = range(len(F))
ax.barh(list(y), [f["cota_us"] for f in F], color="0.8", ec="0.4",
        lw=0.4, label="cota (cálculo de red)")
ax.plot([f["obs_us"] for f in F], list(y), "o", color="black", ms=3,
        label="máximo simulado")
ax.set_yticks(list(y))
ax.set_yticklabels([f"{f['vl']} → {f['destino']} ({f['saltos']})"
                    for f in F], fontsize=7)
ax.invert_yaxis()
ax.set_xlabel("latencia de extremo a extremo (µs)")
ax.set_xlim(0, 820)
ax.legend(frameon=False, loc="upper right")
fig.tight_layout()
guardar(fig, "14-latencias.png")

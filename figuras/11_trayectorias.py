"""Figura 11.2: trayectorias decodificadas en el laboratorio 11.

Posiciones de los cuatro aviones INVENTADOS de
datos/adsb_11_sintetico.txt, decodificadas con CPR global, en km al
este y al norte del receptor imaginario.
"""
import importlib.util
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, guardar, plt  # noqa: E402
from avionica.formato import es  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab11", RAIZ / "laboratorios" / "11_adsb.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

res = lab.ejecutar(snrs=())
import json  # noqa: E402
v = json.loads(lab.VERDAD.read_text(encoding="utf-8"))
lat0, lon0 = v["receptor"]["lat"], v["receptor"]["lon"]
ind = {a["icao"]: a["indicativo"] for a in v["aviones"]}
k = math.pi / 180 * 6371
fig, ax = plt.subplots(figsize=(ANCHO, 3.3))
marcas = ["o", "s", "^", "D"]
for (ic, pos), mk in zip(sorted(res["tray"].items()), marcas):
    e = [(lon - lon0) * k * math.cos(math.radians(lat0))
         for _, _, lon, _ in pos]
    n = [(lat - lat0) * k for _, lat, _, _ in pos]
    ax.plot(e, n, color="black", lw=0.8)
    ax.plot(e[::40], n[::40], mk, color="black", ms=3, mfc="white")
    alt = f"{es(pos[0][3], 0)}→{es(pos[-1][3], 0)} ft"
    ax.annotate(f"{ind[ic]}\n{alt}",
                (e[-1], n[-1]), xytext=(6, -14), textcoords="offset points",
                fontsize=7)
ax.plot(0, 0, "x", color="black", ms=6)
ax.annotate("receptor", (0, 0), xytext=(4, -9), textcoords="offset points",
            fontsize=7)
ax.set_xlabel("este (km)")
ax.set_ylabel("norte (km)")
ax.set_aspect("equal")
ax.set_xlim(-45, 55)
ax.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "11-trayectorias.png")

"""Figura 1 del capítulo 3: el mapa de la certificación de la aviónica.

Del reglamento a las normas de proceso: quién exige qué y con qué
documento se demuestra. Solo títulos y versiones (fuentes verificadas).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

fig, ax = plt.subplots(figsize=(ANCHO, 4.1))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10.4)
ax.axis("off")


def caja(x, y, w, h, texto, gris="white", negrita=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=7, weight="bold" if negrita else "normal")


def flecha(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", lw=0.7, color="0.2"))


caja(2.5, 9.3, 5, 0.9, "OACI: Convenio de Chicago (1944)\n"
     "Anexo 8, aeronavegabilidad", "0.85", True)
caja(0.2, 7.7, 4.5, 1.0, "EASA: Reglamento 2018/1139\n"
     "Parte 21 (Reglamento 748/2012)", "0.92")
caja(5.3, 7.7, 4.5, 1.0, "FAA: 14 CFR parte 21\n"
     "certificado de tipo", "0.92")
caja(0.2, 6.1, 9.6, 1.0, "Especificaciones: CS-23, CS-25, "
     "CS-27, CS-29 (14 CFR 23, 25, 27, 29)\n"
     "requisito de sistemas: CS 25.1309 / § 25.1309", "white")
caja(0.2, 4.5, 9.6, 1.0, "Medios de cumplimiento: AMC 25.1309, "
     "AC 25.1309-1B\nsoftware: AMC y AC 20-115D; "
     "hardware: AMC y AC 20-152A", "white")
caja(0.2, 2.5, 4.6, 1.4, "Sistema y avión\nARP4754B (desarrollo)\n"
     "ARP4761A (seguridad)", "0.92", True)
caja(5.2, 2.5, 4.6, 1.4, "Elementos\nDO-178C (software)\n"
     "DO-254 (hardware)", "0.92", True)
caja(2.5, 0.4, 5, 1.2, "Equipo y entorno\nDO-160G (ensayos de entorno)\n"
     "ETSO / TSO (autorización del equipo)", "white")
flecha(5, 9.3, 2.45, 8.75)
flecha(5, 9.3, 7.55, 8.75)
flecha(2.45, 7.7, 2.45, 7.15)
flecha(7.55, 7.7, 7.55, 7.15)
flecha(5, 6.1, 5, 5.55)
flecha(2.5, 4.5, 2.5, 3.95)
flecha(7.5, 4.5, 7.5, 3.95)
ax.annotate("", xy=(5.15, 3.2), xytext=(4.85, 3.2),
            arrowprops=dict(arrowstyle="<->", lw=0.7))
ax.text(5, 3.45, "DAL", ha="center", fontsize=7)
flecha(5, 2.5, 5, 1.65)
fig.tight_layout()
guardar(fig, "03-mapa.png")

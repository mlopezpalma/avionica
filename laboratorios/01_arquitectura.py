"""Laboratorio 1: una cabina federada frente a una modular integrada.

Lee datos/cabina_didactica.json, decide la velocidad de cada bus
ARINC 429, mide su carga, cuenta pares y entradas de receptor, y lo
compara con una red AFDX doble. Después mide cuánto gana la función
de datos de aire con uno, dos o tres canales, con y sin causa común.

Uso: python laboratorios/01_arquitectura.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import arquitectura as A  # noqa: E402
from avionica import seguridad as S  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"


def federada(cabina, margen):
    """Buses 429: velocidad, carga y pares de cada emisor."""
    filas = A.analizar(cabina, margen)
    entradas = sum(f["receptores"] for f in filas)
    return {
        "filas": filas,
        "pares": sum(f["pares"] for f in filas),
        "entradas": entradas,
        "palabras_s": sum(f["palabras_s"] for f in filas),
        "carga_max": max(f["carga"] for f in filas),
        "todos_caben": all(f["cabe"] for f in filas),
    }


def modular(cabina):
    """Red AFDX doble: enlaces y ocupación de la carga útil."""
    n = len(cabina["equipos"])
    bits = sum(A.palabras_s(e["parametros"]) * A.BITS_PALABRA
               for e in cabina["emisores"])
    return {"equipos": n, "enlaces": A.enlaces_afdx(n),
            "bits_s": bits, "ocupacion": bits / A.AFDX}


def redundancia(lam, t, beta):
    """Pérdida de la función por hora de vuelo con 1, 2 y 3 canales."""
    out = {}
    for n in (1, 2, 3):
        sin = S.p_perdida(lam, t, n, 0.0)
        con = S.p_perdida(lam, t, n, beta)
        out[n] = {"sin_cc": S.por_hora(sin, t),
                  "con_cc": S.por_hora(con, t)}
    return out


def ejecutar(margen=0.5, lam=1e-4, t=2.0, beta=0.01,
             datos="cabina_didactica.json"):
    cab = A.cargar_cabina(datos)
    return {"margen": margen, "lam": lam, "t": t, "beta": beta,
            "federada": federada(cab, margen),
            "modular": modular(cab),
            "redundancia": redundancia(lam, t, beta)}


def informe(r):
    print(f"{'equipo':8}{'pal/s':>8}{'kbit/s':>8}{'carga':>8}"
          f"{'recept.':>9}{'pares':>7}")
    for f in r["federada"]["filas"]:
        print(f"{f['equipo']:8}{f['palabras_s']:8.0f}"
              f"{f['velocidad'] / 1000:8.1f}{f['carga']:8.1%}"
              f"{f['receptores']:9d}{f['pares']:7d}")
    fe, mo = r["federada"], r["modular"]
    print(f"429: {fe['pares']} pares, {fe['entradas']} entradas")
    print(f"AFDX: {mo['enlaces']} enlaces, "
          f"ocupación {mo['ocupacion']:.3%}")
    for n, v in r["redundancia"].items():
        print(f"{n} canal(es): {v['sin_cc']:.1e} /h sin causa común,"
              f" {v['con_cc']:.1e} /h con ella")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "01_arquitectura.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1),
        encoding="utf-8")

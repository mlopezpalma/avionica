"""Laboratorio 4: árbol de fallos de un sistema de datos de aire.

Lee datos/04_datos_aire.json (inventado). Con la FMEA de un canal
obtiene la tasa de «dato erróneo no detectado»; construye el árbol
del suceso cumbre «velocidad errónea en los dos PFD sin aviso»;
calcula sus cortes mínimos, su probabilidad exacta y aproximada por
hora de vuelo y la importancia de cada suceso; y la compara con el
objetivo de una condición catastrófica.

Uso: python laboratorios/04_arbol_datos_aire.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import arboles as F  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"


def cargar(datos="04_datos_aire.json"):
    """Nombre de archivo de datos/ o un diccionario ya cargado."""
    if isinstance(datos, dict):
        return datos
    ruta = RAIZ / "datos" / datos
    return json.loads(ruta.read_text(encoding="utf-8"))


def construir(d, lam_canal, tau, lam_cc, monitor=True, canales=3):
    """Árbol: (k de n canales erróneos O hielo común) Y monitor."""
    a = {f"C{i}": {"tipo": "BASICO", "lam": lam_canal}
         for i in range(1, canales + 1)}
    a["HIELO"] = {"tipo": "BASICO", "lam": lam_cc}
    a["MON"] = {"tipo": "BASICO", "lam": d["monitor"]["lam"],
                "tau": tau}
    a["DOS"] = {"tipo": "KDN", "k": 2, "hijos": sorted(
        n for n in a if n.startswith("C"))}
    a["DATOS"] = {"tipo": "O", "hijos": ["DOS", "HIELO"]}
    if monitor:
        a["CUMBRE"] = {"tipo": "Y", "hijos": ["DATOS", "MON"]}
    else:
        a["CUMBRE"] = {"tipo": "O", "hijos": ["DATOS"]}
        del a["MON"]
    return a


def ejecutar(tau=None, lam_cc=None, monitor=True, canales=3,
             datos="04_datos_aire.json"):
    d = cargar(datos)
    t = d["t_vuelo_h"]
    tau = d["monitor"]["tau_h"] if tau is None else tau
    lam_cc = d["causa_comun"]["lam"] if lam_cc is None else lam_cc
    filas, efectos = F.fmea(d["canal"])
    lam_canal = efectos[("dato erróneo", False)]
    a = construir(d, lam_canal, tau, lam_cc, monitor, canales)
    cortes = F.cortes_minimos(a, "CUMBRE")
    p_ex = F.p_exacta(a, "CUMBRE", t)
    p_ap = F.p_cortes(a, cortes, t)
    return {"fmea": filas, "lam_canal": lam_canal,
            "lam_perdida": efectos[("pérdida del dato", True)],
            "cortes": [sorted(c) for c in cortes],
            "p_cortes": {"+".join(sorted(c)): F.p_cortes(a, [c], t)
                         for c in cortes},
            "p_vuelo": p_ex, "p_vuelo_aprox": p_ap,
            "p_hora": p_ex / t, "objetivo": d["objetivo_h"],
            "cumple": p_ex / t <= d["objetivo_h"],
            "importancia": F.importancia(a, "CUMBRE", t),
            "q": {b: F.q_basico(a[b], t) for b in F.basicos(a)},
            "tau": tau, "t_vuelo": t}


def informe(r):
    print(f"tasa de dato erróneo no detectado por canal: "
          f"{r['lam_canal']:.2e} /h")
    for c, p in r["p_cortes"].items():
        print(f"  corte {c:10} {p:.2e} por vuelo")
    print(f"P(cumbre) = {r['p_hora']:.2e} por hora de vuelo "
          f"(aprox. {r['p_vuelo_aprox'] / r['t_vuelo']:.2e}); "
          f"objetivo {r['objetivo']:.0e}: "
          f"{'cumple' if r['cumple'] else 'NO cumple'}")
    for b, v in r["importancia"].items():
        print(f"  {b:6} Birnbaum {v['birnbaum']:.2e}  "
              f"FV {v['fussell_vesely']:.3f}")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "04_arbol_datos_aire.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1),
        encoding="utf-8")

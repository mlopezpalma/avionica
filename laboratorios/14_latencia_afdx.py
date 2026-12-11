"""Laboratorio 14: latencia del peor caso de una red AFDX pequeña.

Lee datos/14_red_afdx.json (red inventada: dos conmutadores, ocho
sistemas finales, trece enlaces virtuales), calcula con cálculo de red
una cota de la latencia de extremo a extremo de cada enlace virtual y
destino, y la compara con la latencia máxima que se observa simulando
la red con fases de emisión al azar y con todas las fases alineadas.

Uso: python laboratorios/14_latencia_afdx.py
"""
import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import afdx  # noqa: E402

RESULTADOS = RAIZ / "resultados"


def cargar(nombre="14_red_afdx.json"):
    red = json.loads((RAIZ / "datos" / nombre).read_text("utf-8"))
    red["sw_de"] = {es: sw for sw, ess in red["conmutadores"].items()
                    for es in ess}
    for v in red["enlaces_virtuales"]:
        v["lmax"] = afdx.trama(v["util"])
    return red


def ruta(red, v, dest):
    """Puertos de salida que cruza la trama de v hasta dest."""
    a, b = red["sw_de"][v["origen"]], red["sw_de"][dest]
    puertos = [("ES", v["origen"])]
    if a != b:
        puertos.append((a, b))
    return puertos + [(b, dest)]


def rutas_y_niveles(red):
    """Rutas de cada (vl, destino) y puertos agrupados en el orden en
    que los cruza el tráfico: sistemas finales, enlace entre
    conmutadores y salidas hacia los sistemas finales."""
    rutas = {(v["vl"], d): ruta(red, v, d)
             for v in red["enlaces_virtuales"] for d in v["destinos"]}
    niveles = [{r[0] for r in rutas.values()},
               {r[1] for r in rutas.values() if len(r) == 3},
               {r[-1] for r in rutas.values()}]
    return rutas, [sorted(n) for n in niveles]


def cotas(red, latencia=None):
    """Cálculo de red puerto a puerto, en orden de la red (sin ciclos).

    Devuelve {(vl, destino): cota en s} y el retardo de cada puerto.
    """
    t_sw = (latencia if latencia is not None
            else red["latencia_conmutador_us"] * 1e-6)
    rutas, niveles = rutas_y_niveles(red)
    vls = {v["vl"]: v for v in red["enlaces_virtuales"]}
    rafaga = {}                  # (vl, puerto) -> ráfaga a la entrada
    for v in vls.values():
        b = afdx.en_linea(v["lmax"]) * 8
        rafaga[(v["vl"], ("ES", v["origen"]))] = b
    retardo = {}
    for puertos in niveles:
        for p in sorted(puertos):
            pasan = sorted({vl for (vl, _), r in rutas.items()
                            if p in r})
            flujos = [(rafaga[(vl, p)], afdx.ancho_vl(
                vls[vl]["lmax"], vls[vl]["bag_ms"])) for vl in pasan]
            lat = 0.0 if p[0] == "ES" else t_sw
            retardo[p], salida = afdx.cota_puerto(flujos, lat)
            for vl, b in zip(pasan, salida):
                for (vl2, _), r in rutas.items():
                    if vl2 == vl and p in r and p != r[-1]:
                        rafaga[(vl, r[r.index(p) + 1])] = b
    return ({k: sum(retardo[p] for p in r) for k, r in rutas.items()},
            retardo)


def simular(red, semilla=None, duracion=0.128, latencia=None):
    """Simula la red: cada enlace virtual emite una trama de tamaño
    máximo cada BAG, con fase al azar (todas a cero si semilla es
    None). Colas FIFO en cada puerto; almacenar y reenviar.
    Devuelve {(vl, destino): latencia máxima observada en s}.
    """
    t_sw = (latencia if latencia is not None
            else red["latencia_conmutador_us"] * 1e-6)
    rng = random.Random(semilla)
    rutas, niveles = rutas_y_niveles(red)
    bits = {v["vl"]: afdx.en_linea(v["lmax"]) * 8
            for v in red["enlaces_virtuales"]}
    llegadas, emision, salida = {}, {}, {}
    for v in red["enlaces_virtuales"]:
        bag = v["bag_ms"] / 1000
        fase = 0.0 if semilla is None else rng.uniform(0, bag)
        for n in range(round(duracion / bag)):
            emision[(v["vl"], n)] = fase + n * bag
            llegadas.setdefault(("ES", v["origen"]), []).append(
                (fase + n * bag, v["vl"], n))
    for puertos in niveles:
        for p in puertos:
            libre = 0.0
            for t, vl, n in sorted(llegadas.get(p, [])):
                libre = max(t, libre) + bits[vl] / afdx.NBW
                salida[(p, vl, n)] = libre
            siguiente = {(vl, r[r.index(p) + 1])
                         for (vl, _), r in rutas.items()
                         if p in r and p != r[-1]}
            for vl, q in sorted(siguiente):
                llegadas.setdefault(q, []).extend(
                    (fin + t_sw, v2, n)
                    for (pp, v2, n), fin in salida.items()
                    if pp == p and v2 == vl)
    return {(vl, d): max(salida[(r[-1], vl, n)] - emision[(vl, n)]
                         for (pp, v2, n) in salida
                         if pp == r[-1] and v2 == vl)
            for (vl, d), r in rutas.items()}


def ejecutar(semillas=50, latencia=None, datos="14_red_afdx.json"):
    red = cargar(datos)
    cota, retardo = cotas(red, latencia)
    obs = simular(red, None, latencia=latencia)
    for s in range(semillas):
        for k, v in simular(red, s, latencia=latencia).items():
            obs[k] = max(obs[k], v)
    jit = {}
    for v in red["enlaces_virtuales"]:
        jit.setdefault(v["origen"], []).append(v["lmax"])
    carga = {}
    for v in red["enlaces_virtuales"]:
        for p in {q for d in v["destinos"] for q in ruta(red, v, d)}:
            carga[p] = carga.get(p, 0.0) + afdx.ancho_vl(
                v["lmax"], v["bag_ms"]) / afdx.NBW
    filas = [{"vl": vl, "destino": d, "saltos": len(ruta(
                 red, next(x for x in red["enlaces_virtuales"]
                           if x["vl"] == vl), d)),
              "cota_us": 1e6 * cota[(vl, d)],
              "obs_us": 1e6 * obs[(vl, d)]}
             for vl, d in sorted(cota)]
    return {"latencia_conmutador_us": 1e6 * (
                latencia if latencia is not None
                else red["latencia_conmutador_us"] * 1e-6),
            "semillas": semillas, "filas": filas,
            "jitter_es_us": {es: 1e6 * afdx.jitter_es(x)
                             for es, x in sorted(jit.items())},
            "carga_puertos": {"-".join(p): c
                              for p, c in sorted(carga.items())},
            "retardo_puertos_us": {"-".join(p): 1e6 * d
                                   for p, d in sorted(retardo.items())}}


def informe(r):
    print(f"{'VL':5}{'destino':8}{'saltos':>7}{'cota µs':>9}"
          f"{'simulado µs':>13}")
    for f in r["filas"]:
        print(f"{f['vl']:5}{f['destino']:8}{f['saltos']:7d}"
              f"{f['cota_us']:9.1f}{f['obs_us']:13.1f}")
    peor = max(r["jitter_es_us"].items(), key=lambda x: x[1])
    print(f"jitter máximo de salida: {peor[0]}, {peor[1]:.1f} µs")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "14_latencia_afdx.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

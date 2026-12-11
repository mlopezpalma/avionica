"""Laboratorio 11: recibir y decodificar ADS-B.

Dos caminos con el mismo programa:
  - Con un receptor SDR (RTL-SDR) y rtl_adsb o dump1090: guarda las
    líneas «*8D...;» en un archivo y pásalo con --archivo.
  - Sin equipo: datos/adsb_11_sintetico.txt, un registro INVENTADO de
    cuatro aviones ficticios (direcciones e indicativos inventados),
    generado con --regenerar a partir de datos/adsb_11_verdad.json.

Parte 1 (capa física): modula los mensajes en pulsos de 1 Mbit/s,
muestrea a 2 MS/s con ruido y mide qué fracción se recupera con la
paridad correcta según la relación señal/ruido.
Parte 2 (mensajes): comprueba la paridad, agrupa por avión, decodifica
indicativo, posición (CPR global) y velocidad, y compara con la verdad.

Uso: python laboratorios/11_adsb.py [--archivo captura.txt]
                                         [--regenerar]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import modos as M  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
DATOS = REPO / "datos" / "adsb_11_sintetico.txt"
VERDAD = REPO / "datos" / "adsb_11_verdad.json"
RESULTADOS = REPO / "resultados"
R_T = 6_371_000.0


def posicion_verdad(av, t):
    """Vuelo rectilíneo sobre una Tierra localmente plana."""
    kt = 1852 / 3600
    lat = av["lat0"] + math.degrees(av["vn_kt"] * kt * t / R_T)
    lon = av["lon0"] + math.degrees(
        av["ve_kt"] * kt * t
        / (R_T * math.cos(math.radians(av["lat0"]))))
    return lat, lon, av["alt0_ft"] + av["vs_fpm"] * t / 60


def sintetizar(verdad, semilla=11):
    """Mensajes de cada avión a las tasas nominales, con fluctuación
    aleatoria y algunos bits erróneos, como los de un receptor real."""
    rng = np.random.default_rng(semilla)
    lineas = []
    for av in verdad["aviones"]:
        t0 = rng.uniform(0, 0.5)
        tasas = (("id", 5.0), ("pos", 0.5), ("vel", 0.5))
        for tipo, periodo in tasas:
            impar = False
            t = t0 + rng.uniform(0, periodo)
            while t < verdad["duracion_s"]:
                if tipo == "id":
                    h = M.mensaje_identificacion(av["icao"],
                                                 av["indicativo"])
                elif tipo == "pos":
                    lat, lon, alt = posicion_verdad(av, t)
                    h = M.mensaje_posicion(av["icao"], lat, lon, alt,
                                           impar)
                    impar = not impar
                else:
                    h = M.mensaje_velocidad(av["icao"], av["ve_kt"],
                                            av["vn_kt"], av["vs_fpm"])
                if rng.random() < verdad["fraccion_erronea"]:
                    x = int(h, 16)
                    for b in rng.choice(112, rng.integers(1, 4),
                                        replace=False):
                        x ^= 1 << int(b)
                    h = f"{x:028X}"
                lineas.append((round(t, 3), h))
                t += periodo * rng.uniform(0.9, 1.1)
    lineas.sort()
    return lineas


def capa_fisica(mensajes, snr_db, semilla=11, fs=2e6):
    """Fracción de mensajes recuperados con ruido de SNR dado (pulso de
    amplitud 1; SNR = 1/σ² del ruido complejo)."""
    rng = np.random.default_rng(semilla)
    trozos, pos = [], 0
    for _, h in mensajes:
        hueco = int(rng.integers(60, 200))
        trozos += [np.zeros(hueco), M.modular(h, fs)]
        pos += hueco
    x = np.concatenate(trozos + [np.zeros(300)])
    sigma = math.sqrt(10 ** (-snr_db / 10) / 2)
    ruido = rng.normal(0, sigma, (2, len(x)))
    mag = np.abs(x + ruido[0] + 1j * ruido[1])
    ok, probados = M.demodular(mag, fs)
    return {"snr_db": snr_db, "enviados": len(mensajes),
            "recuperados": len(ok), "fraccion": len(ok) / len(mensajes),
            "candidatos": probados}


def comparar(av_dec, verdad):
    """Error de posición y de velocidad frente a la verdad."""
    filas = []
    por_icao = {a["icao"]: a for a in verdad["aviones"]}
    for ic, a in sorted(av_dec.items()):
        v = por_icao.get(ic)
        err = [M.distancia_m(lat, lon, *posicion_verdad(v, t)[:2])
               for t, lat, lon, _ in a["pos"]] if v else []
        err_alt = [abs(alt - posicion_verdad(v, t)[2])
                   for t, _, _, alt in a["pos"]] if v else []
        gs = [x[1] for x in a["vel"]]
        filas.append({
            "icao": ic, "indicativo": a["indicativo"],
            "posiciones": len(a["pos"]), "velocidades": len(a["vel"]),
            "err_max_m": max(err) if err else None,
            "err_alt_max_ft": max(err_alt) if err_alt else None,
            "gs_kt": float(np.mean(gs)) if gs else None,
            "gs_verdad_kt": (math.hypot(v["ve_kt"], v["vn_kt"])
                             if v else None),
            "alt_ini_ft": a["pos"][0][3] if a["pos"] else None,
            "alt_fin_ft": a["pos"][-1][3] if a["pos"] else None})
    return filas


def ejecutar(archivo=DATOS, snrs=(6, 8, 10, 12, 14, 16), n_fisica=400):
    verdad = json.loads(VERDAD.read_text(encoding="utf-8"))
    mensajes = M.leer_mensajes(Path(archivo).read_text().splitlines())
    av, malos = M.pistas(mensajes)
    largos = [m for m in mensajes
              if len(m[1]) == 28 and M.crc(m[1]) == 0]
    return {
        "archivo": Path(archivo).name,
        "mensajes": len(mensajes), "paridad_mala": malos,
        "aviones": comparar(av, verdad),
        "fisica": [capa_fisica(largos[:n_fisica], s) for s in snrs],
        "tray": {ic: a["pos"] for ic, a in av.items()},
    }


def informe(r):
    print(f"{r['mensajes']} mensajes; {r['paridad_mala']} con paridad "
          "incorrecta (descartados)")
    print(f"{'OACI':7}{'indic.':9}{'pos.':>5}{'vel.':>5}{'err m':>8}"
          f"{'GS kt':>7}{'alt ft':>14}")
    for f in r["aviones"]:
        ind = f['indicativo'] or '-'
        print(f"{f['icao']:7}{ind:9}{f['posiciones']:5d}"
              f"{f['velocidades']:5d}{f['err_max_m'] or 0:8.1f}"
              f"{f['gs_kt'] or 0:7.1f}"
              f"{f['alt_ini_ft'] or 0:7.0f}{f['alt_fin_ft'] or 0:7.0f}")
    for x in r["fisica"]:
        print(f"SNR {x['snr_db']:4.0f} dB: {x['recuperados']:4d} de "
              f"{x['enviados']} ({x['fraccion']:.1%})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archivo", default=str(DATOS))
    ap.add_argument("--regenerar", action="store_true")
    a = ap.parse_args()
    if a.regenerar:
        v = json.loads(VERDAD.read_text(encoding="utf-8"))
        cab = ["# Registro ADS-B INVENTADO (Libro-021, lab. 11).",
               "# Aviones, direcciones e indicativos ficticios.",
               "# Formato: tiempo en s y mensaje como en rtl_adsb."]
        DATOS.write_text("\n".join(cab + [f"{t:.3f} *{h};" for t, h
                                          in sintetizar(v)]) + "\n")
    res = ejecutar(a.archivo)
    informe(res)
    if a.archivo == str(DATOS):
        RESULTADOS.mkdir(exist_ok=True)
        (RESULTADOS / "11_adsb.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=1),
            encoding="utf-8")

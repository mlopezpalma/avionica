"""Laboratorio 8: posición, DOP, RAIM y error de un receptor GNSS.

Parte A. Constelación ideal de tipo GPS vista desde Barcelona: cuántos
satélites hay sobre la máscara, qué DOP dan y qué error de posición
sale de unas pseudodistancias con ruido hipotético.
Parte B. Un satélite empieza a derivar (fallo inventado): cuándo lo
detecta el RAIM, qué error horizontal había y qué nivel de protección.
Parte C. Un registro NMEA (GGA) de un receptor parado: se lee, se
descartan las frases malas y se miden los errores al 95 %. El archivo
datos/08_gga_didactico.nmea es inventado y lo genera este mismo
script (--regenerar); con un receptor real, cambia la ruta y la
posición de referencia.

Uso: python laboratorios/08_gnss.py [--regenerar]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import gnss as G  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
NMEA = RAIZ / "datos" / "08_gga_didactico.nmea"
REF = (41.389, 2.113, 150.0)         # punto de Barcelona, aproximado


def geometria(ref=REF, mascara=5.0, horas=12.0, paso=300.0):
    """Satélites visibles y DOP a lo largo de varias horas."""
    rx = G.lla2ecef(*ref)
    filas = []
    for t in np.arange(0.0, horas * 3600 + 1, paso):
        sats = G.constelacion(t)
        i, el, az = G.visibles(rx, sats, ref[0], ref[1], mascara)
        Gm = G.matriz_g(np.r_[rx, 0.0], sats[i])
        Ge = G.g_local(Gm, ref[0], ref[1])
        d = G.dop(Ge)
        filas.append({"t": float(t), "n": int(len(i)),
                      "HDOP": d["HDOP"], "VDOP": d["VDOP"],
                      "PDOP": d["PDOP"]})
    return filas


def errores_posicion(ref=REF, sigma=3.0, mascara=5.0, t=0.0, n=600,
                     semilla=8):
    """Error ENU de n soluciones con ruido blanco de σ por satélite."""
    rng = np.random.default_rng(semilla)
    rx = G.lla2ecef(*ref)
    sats = G.constelacion(t)
    i, el, az = G.visibles(rx, sats, ref[0], ref[1], mascara)
    s = sats[i]
    err = []
    for _ in range(n):
        rho = G.pseudodistancias(rx, s, 3000.0, sigma, rng)
        x, res, Gm = G.posicion(rho, s)
        err.append(G.enu(x[:3], ref))
    err = np.array(err)
    Ge = G.g_local(Gm, ref[0], ref[1])
    d = G.dop(Ge)
    h = np.hypot(err[:, 0], err[:, 1])
    return {"n_sat": int(len(i)), "dop": d, "sigma": sigma,
            "h_rms": float(np.sqrt(np.mean(h ** 2))),
            "h95": float(np.percentile(h, 95)),
            "v95": float(np.percentile(np.abs(err[:, 2]), 95)),
            "h_rms_teorico": sigma * d["HDOP"],
            "elev": [float(v) for v in el],
            "azim": [float(v) for v in az]}


def raim(ref=REF, sigma=3.0, mascara=5.0, t0=0.0, pfa=1e-5, pmd=1e-3,
         inicio=60, rampa=0.5, duracion=240, semilla=88):
    """Un satélite deriva «rampa» m/s desde «inicio»: ¿cuándo salta?"""
    rng = np.random.default_rng(semilla)
    rx = G.lla2ecef(*ref)
    sats = G.constelacion(t0)
    i, _, _ = G.visibles(rx, sats, ref[0], ref[1], mascara)
    s = sats[i]
    Ge = G.g_local(G.matriz_g(np.r_[rx, 0.0], s), ref[0], ref[1])
    pend = G.pendientes(Ge)
    peor = int(np.argmax(pend))       # el satélite más difícil de ver
    hpl = G.hpl_raim(Ge, sigma, pfa, pmd)
    filas, deteccion = [], None
    for k in range(duracion):
        sesgos = np.zeros(len(s))
        sesgos[peor] = max(0.0, (k - inicio) * rampa)
        rho = G.pseudodistancias(rx, s, 3000.0, sigma, rng, sesgos)
        x, res, _ = G.posicion(rho, s)
        pr = G.prueba_raim(res, sigma, pfa)
        e = G.enu(x[:3], ref)
        filas.append({"t": k, "sesgo": float(sesgos[peor]),
                      "estadistico": pr["estadistico"],
                      "umbral": pr["umbral"],
                      "error_h": float(math.hypot(e[0], e[1]))})
        if deteccion is None and pr["alarma"] and k >= inicio:
            deteccion = k
    d = filas[deteccion] if deteccion is not None else None
    return {"pfa": pfa, "pmd": pmd, "n_sat": int(len(s)),
            "umbral": filas[0]["umbral"], "hpl": hpl,
            "pendiente_max": float(pend.max()),
            "pendiente_min": float(pend.min()),
            "inicio": inicio, "rampa": rampa, "deteccion": deteccion,
            "sesgo_deteccion": d["sesgo"] if d else None,
            "error_h_deteccion": d["error_h"] if d else None,
            "falsas_alarmas": sum(1 for f in filas[:inicio]
                                  if f["estadistico"] > f["umbral"]),
            "serie": filas}


def generar_nmea(ruta=NMEA, ref=REF, n=900, sigma_h=1.2, sigma_v=2.5,
                 tau=120.0, semilla=2026):
    """Escribe un registro GGA inventado de un receptor parado.

    Errores de Gauss-Markov de primer orden (correlados, de constante
    de tiempo tau), dos frases con la suma de control rota y tres sin
    posición, como las que da un receptor que pierde la señal.
    """
    rng = np.random.default_rng(semilla)
    rx = G.lla2ecef(*ref)
    R = G.rot_enu(ref[0], ref[1])
    a = math.exp(-1 / tau)
    sig = np.array([sigma_h, sigma_h, sigma_v])
    e = sig * rng.standard_normal(3)
    lineas = []
    for k in range(n):
        e = a * e + math.sqrt(1 - a * a) * sig * rng.standard_normal(3)
        sats = G.constelacion(36000.0 + k)
        i, _, _ = G.visibles(rx, sats, ref[0], ref[1], 5.0)
        Gm = G.matriz_g(np.r_[rx, 0.0], sats[i])
        Ge = G.g_local(Gm, ref[0], ref[1])
        lat, lon, h = G.ecef2lla(rx + R.T @ e)
        lin = G.escribir_gga(36000.0 + k, lat, lon, h, calidad=1,
                             n_sat=len(i), hdop=G.dop(Ge)["HDOP"])
        if k in (100, 500):
            lin = lin[:-2] + ("00" if lin[-2:] != "00" else "FF")
        if k in (700, 701, 702):
            c = lin[1:lin.index("*")].split(",")
            c[2:6] = ["", "", "", ""]
            c[6], c[7], c[8], c[9], c[11] = "0", "00", "", "", ""
            cuerpo = ",".join(c)
            lin = f"${cuerpo}*{G.suma_nmea(cuerpo)}"
        lineas.append(lin)
    texto = "\n".join(lineas) + "\n"
    ruta.write_text(texto, encoding="ascii")
    return texto


def nmea(ruta=NMEA, ref=REF):
    """Lee el registro y mide los errores respecto a la referencia."""
    lineas = ruta.read_text(encoding="ascii").splitlines()
    fijos = [f for f in map(G.leer_gga, lineas) if f]
    e = G.errores_horizontales(fijos, ref)
    h = np.hypot(e[:, 0], e[:, 1])
    media = e.mean(axis=0)
    return {"lineas": len(lineas), "validas": len(fijos),
            "descartadas": len(lineas) - len(fijos),
            "hdop_medio": float(np.mean([f["hdop"] for f in fijos])),
            "h_rms": float(np.sqrt(np.mean(h ** 2))),
            "h95": float(np.percentile(h, 95)),
            "h_max": float(h.max()),
            "v95": float(np.percentile(np.abs(e[:, 2]), 95)),
            "media_e": float(media[0]), "media_n": float(media[1]),
            "sigma_e": float(e[:, 0].std()),
            "media_ingenua": float(e[:, 0].std() / math.sqrt(len(e)))}


def ejecutar(sigma=3.0, mascara=5.0, pfa=1e-5, pmd=1e-3, rampa=0.5):
    return {"ref": list(REF), "sigma": sigma, "mascara": mascara,
            "geometria": geometria(mascara=mascara),
            "posicion": errores_posicion(sigma=sigma, mascara=mascara),
            "raim": raim(sigma=sigma, mascara=mascara, pfa=pfa, pmd=pmd,
                         rampa=rampa),
            "nmea": nmea()}


def informe(r):
    g = r["geometria"]
    n = [f['n'] for f in g]
    hd = [f['HDOP'] for f in g]
    print(f"satélites visibles: {min(n)} a {max(n)}; "
          f"HDOP {min(hd):.2f}"
          f" a {max(hd):.2f}")
    p = r["posicion"]
    print(f"A) {p['n_sat']} sat., HDOP {p['dop']['HDOP']:.2f}: error H "
          f"rms {p['h_rms']:.2f} m (σ·HDOP {p['h_rms_teorico']:.2f} m)")
    print(f"   H95 {p['h95']:.2f} m, V95 {p['v95']:.2f} m")
    ra = r["raim"]
    print(f"B) umbral χ² {ra['umbral']:.1f}; HPL {ra['hpl']:.1f} m; "
          f"detección en t = {ra['deteccion']} s")
    print(f"   sesgo {ra['sesgo_deteccion']:.1f} m, error H "
          f"{ra['error_h_deteccion']:.1f} m")
    n = r["nmea"]
    print(f"C) {n['validas']} de {n['lineas']} frases válidas; H95 "
          f"{n['h95']:.2f} m, V95 {n['v95']:.2f} m")


if __name__ == "__main__":
    if "--regenerar" in sys.argv or not NMEA.exists():
        generar_nmea()
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "08_gnss.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

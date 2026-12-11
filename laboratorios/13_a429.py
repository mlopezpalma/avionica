"""Laboratorio 13: codificar, transmitir y decodificar ARINC 429.

Un computador de datos de aire didáctico (datos/13_parametros_429.json,
inventado) emite un segundo de tráfico. Se codifica cada palabra, se
genera la señal diferencial con ruido, se recupera sin reloj, se
comprueba la paridad y se vigila la coherencia de los datos. Se
inyectan dos fallos: un bit cambiado por ruido y una palabra con los
datos de la altitud y la etiqueta del ángulo de ataque (el modo de
fallo que describe el informe de la ATSB sobre el vuelo QF72).

Uso: python laboratorios/13_a429.py
"""
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import a429  # noqa: E402
from avionica import arquitectura as A  # noqa: E402

DATOS = RAIZ / "datos" / "13_parametros_429.json"
RESULTADOS = RAIZ / "resultados"
VALORES = {"altitud": 12000, "velocidad calibrada": 280.3,
           "mach": 0.523, "temperatura total": -5.2,
           "ángulo de ataque": 3.2, "velocidad vertical": 1800,
           "presión barométrica": 1013.2}      # vuelo inventado


def codificar(p, valor):
    if p["formato"] == "BNR":
        return a429.codificar_bnr(valor, p["etiqueta"], p["rango"],
                                  p["bits"])
    return a429.codificar_bcd(valor, p["etiqueta"], p["resolucion"],
                              p["cifras"])


def decodificar(p, w):
    if p["formato"] == "BNR":
        return a429.decodificar_bnr(w, p["rango"], p["bits"])
    return a429.decodificar_bcd(w, p["resolucion"], p["cifras"])


def trafico(cfg, segundos=1.0):
    """Palabras de un segundo, en orden de emisión: [(t, nombre, w)]."""
    sal = []
    for p in cfg["parametros"]:
        for k in range(int(p["hz"] * segundos)):
            t = k / p["hz"]
            v = VALORES[p["nombre"]]
            if p["nombre"] == "altitud":
                v += VALORES["velocidad vertical"] / 60 * t
            sal.append((t, p["nombre"], codificar(p, v)))
    return sorted(sal, key=lambda x: (x[0], x[1]))


def inyectar(sal, cfg, n_etiqueta=9, n_bit=20, bit=14):
    """Fallo 1: la palabra n_etiqueta-ésima de ángulo de ataque lleva
    los datos de la altitud. Fallo 2: la palabra n_bit cambia un bit."""
    sal = list(sal)
    aoa = [i for i, x in enumerate(sal) if x[1] == "ángulo de ataque"]
    alt = [x[2] for x in sal if x[1] == "altitud"]
    i = aoa[n_etiqueta]
    w_alt = alt[n_etiqueta]
    mezcla = (w_alt & ~0xFF & 0x7FFF_FFFF) | (sal[i][2] & 0xFF)
    mezcla |= a429.paridad(mezcla) << 31     # paridad correcta
    sal[i] = (sal[i][0], sal[i][1], mezcla)
    t, n, w = sal[n_bit]
    sal[n_bit] = (t, n, w ^ (1 << (bit - 1)))
    return sal, {"etiqueta": i, "bit": n_bit, "w_bnr_aoa": mezcla}


def recibir(palabras, ruido, semilla, muestras_bit=10):
    """Señal con ruido gaussiano -> palabras recuperadas sin reloj."""
    dt, v = a429.senal(palabras, muestras_bit=muestras_bit)
    rng = np.random.default_rng(semilla)
    v = np.array(v) + rng.normal(0.0, ruido, len(v))
    return a429.demodular(list(v), muestras_bit), dt * len(v)


def vigilar(rx, cfg, salto_aoa=2.0):
    """Paridad, etiqueta conocida y salto entre muestras seguidas."""
    por_etq = {p["etiqueta"]: p for p in cfg["parametros"]}
    filas, ultimo = [], {}
    for k, (w, n) in enumerate(rx):
        c = a429.campos(w)
        p = por_etq.get(c["etiqueta"])
        f = {"n": k, "bits": n, "paridad_ok": c["paridad_ok"],
             "etiqueta": c["etiqueta"], "valor": None, "alarma": ""}
        if n != 32 or not c["paridad_ok"]:
            f["alarma"] = "paridad"
        elif p is None:
            f["alarma"] = "etiqueta desconocida"
        else:
            f["valor"] = decodificar(p, w)
            previo = ultimo.get(p["nombre"])
            if (p["nombre"] == "ángulo de ataque" and previo is not None
                    and abs(f["valor"] - previo) > salto_aoa):
                f["alarma"] = "salto de ángulo de ataque"
            else:
                ultimo[p["nombre"]] = f["valor"]
        filas.append(f)
    return filas


def ejecutar(ruido=1.0, semilla=13, salto_aoa=2.0, fallos=True):
    cfg = json.loads(DATOS.read_text(encoding="utf-8"))
    sal = trafico(cfg)
    info = {}
    if fallos:
        sal, info = inyectar(sal, cfg)
    rx, dur = recibir([w for _, _, w in sal], ruido, semilla)
    filas = vigilar(rx, cfg, salto_aoa)
    pal_s = len(sal)
    return {"ruido": ruido, "semilla": semilla, "salto_aoa": salto_aoa,
            "palabras": pal_s, "recibidas": len(rx),
            "iguales": sum(a == b
                           for (a, _), (_, _, b) in zip(rx, sal)),
            "duracion_rafaga": dur,
            "carga_alta": pal_s / A.palabras_max(A.A429_ALTA),
            "carga_baja": pal_s / A.palabras_max(A.A429_BAJA),
            "alarmas": [f for f in filas if f["alarma"]],
            "fallos": info}


def grabar_captura(n=8, ruta=RAIZ / "datos" / "13_captura_429.csv"):
    """Escribe las n primeras palabras como lo vería un analizador
    lógico conectado a un emisor sin transceptor (líneas HI y LO a
    1 MHz). Es una captura SINTÉTICA, generada por este programa."""
    cfg = json.loads(DATOS.read_text(encoding="utf-8"))
    pal = [w for _, _, w in trafico(cfg)[:n]]
    dt, v = a429.senal(pal)
    filas = ["t_us;hi;lo"] + [f"{k * dt * 1e6:.1f};{int(x > 0)};"
                              f"{int(x < 0)}" for k, x in enumerate(v)]
    ruta.write_text("\n".join(filas) + "\n", encoding="utf-8")
    return pal


def leer_captura(ruta=RAIZ / "datos" / "13_captura_429.csv"):
    """Captura de analizador lógico -> palabras (HI − LO = ±1)."""
    lineas = ruta.read_text(encoding="utf-8").splitlines()[1:]
    v = [a429.V_DIF * (int(h) - int(lo))
         for _, h, lo in (x.split(";") for x in lineas)]
    return a429.demodular(v)


def informe(r):
    print(f"palabras emitidas {r['palabras']}, recibidas "
          f"{r['recibidas']}, idénticas {r['iguales']}")
    print(f"carga: {r['carga_alta']:.1%} a 100 kbit/s, "
          f"{r['carga_baja']:.1%} a 12,5 kbit/s")
    for f in r["alarmas"]:
        v = "" if f["valor"] is None else f"{f['valor']:.2f}"
        print(f"palabra {f['n']:3d} etiqueta {f['etiqueta']}: "
              f"{f['alarma']} {v}")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "13_a429.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

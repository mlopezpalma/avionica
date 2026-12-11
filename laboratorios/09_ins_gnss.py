"""Laboratorio 9: filtro de Kalman INS/GNSS con un hueco de GNSS.

Un avión vuela 400 s en el plano: recto al norte, un giro de régimen
estándar (3°/s) de 90° y recto al este. Los acelerómetros (ya en ejes
norte-este) tienen un sesgo y ruido; el GNSS da la posición cada
segundo con ruido blanco. Entre «hueco_ini» y «hueco_fin» no hay GNSS.

Se comparan tres navegadores: la inercial sola, el GNSS solo y el
filtro de Kalman que los combina (acoplamiento débil: el GNSS entra
como posición). Todos los valores del sensor son hipotéticos.

Uso: python laboratorios/09_ins_gnss.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import kalman as K  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"


def trayectoria(v=120.0, t_giro=150.0, regimen=3.0, giro=90.0,
                duracion=400.0, dt=0.02):
    """Posición, velocidad y aceleración verdaderas (N, E) cada dt."""
    t = np.arange(0.0, duracion + dt / 2, dt)
    w = math.radians(regimen)
    t_fin = t_giro + giro / regimen
    psi = np.clip(w * (t - t_giro), 0.0, math.radians(giro))
    vel = v * np.c_[np.cos(psi), np.sin(psi)]
    en_giro = (t >= t_giro) & (t < t_fin)
    acc = np.where(en_giro[:, None],
                   v * w * np.c_[-np.sin(psi), np.cos(psi)], 0.0)
    pos = np.zeros_like(vel)
    pos[1:] = np.cumsum((vel[1:] + vel[:-1]) / 2 * dt, axis=0)
    return t, pos, vel, acc


def ejecutar(sesgo=(0.02, -0.015), ruido_acc=0.05, sigma_gnss=3.0,
             hueco_ini=200.0, hueco_fin=260.0, q_b=1e-9, f_imu=50.0,
             semilla=9, P0_b=0.05, guardar_serie=True):
    """Simula y filtra. Devuelve errores, σ del filtro y resúmenes."""
    rng = np.random.default_rng(semilla)
    dt = 1 / f_imu
    t, pos, vel, acc = trayectoria(dt=dt)
    n = len(t)
    b = np.array(sesgo)
    a_med = acc + b + ruido_acc * rng.standard_normal((n, 2))
    q_a = ruido_acc ** 2 * dt                  # densidad espectral
    F, B, Q, H, R = K.modelo_2d(dt, q_a, q_b, sigma_gnss)
    paso_gnss = int(round(f_imu))

    # estado inicial: un fijo GNSS y la velocidad con 1 m/s de error
    z0 = pos[0] + sigma_gnss * rng.standard_normal(2)
    v0 = vel[0] + 1.0 * rng.standard_normal(2)
    x = np.array([z0[0], v0[0], 0.0, z0[1], v0[1], 0.0])
    P = np.diag([sigma_gnss ** 2, 1.0, P0_b ** 2] * 2)
    ins = x.copy()                     # inercial sola, sin ayudas
    F1 = F.copy()

    err_kf, err_ins, err_gnss = [], [], []
    sig_kf, bias_est, nis_v = [], [], []
    for k in range(1, n):
        u = a_med[k - 1]
        x, P = K.predecir(x, P, F, Q, u, B)
        ins = F1 @ ins + B @ u
        if k % paso_gnss == 0:
            z = pos[k] + sigma_gnss * rng.standard_normal(2)
            hay = not (hueco_ini <= t[k] < hueco_fin)
            if hay:
                x, P, nu, S, _ = K.actualizar(x, P, z, H, R)
                nis_v.append(K.nis(nu, S))
                err_gnss.append(float(np.hypot(*(z - pos[k]))))
            e = np.hypot(x[0] - pos[k, 0], x[3] - pos[k, 1])
            err_kf.append((float(t[k]), float(e)))
            ei = np.hypot(ins[0] - pos[k, 0], ins[3] - pos[k, 1])
            err_ins.append((float(t[k]), float(ei)))
            sig_kf.append(float(math.sqrt((P[0, 0] + P[3, 3]) / 2)))
            bias_est.append((float(x[2]), float(x[5])))

    tk = np.array([e[0] for e in err_kf])
    ek = np.array([e[1] for e in err_kf])
    ei = np.array([e[1] for e in err_ins])
    sg = np.array(sig_kf)
    fuera = (tk < hueco_ini) | (tk >= hueco_fin)
    fin = int(np.argmin(np.abs(tk - (hueco_fin - 1))))
    antes = int(np.argmin(np.abs(tk - (hueco_ini - 1))))
    r95 = np.array([K.radio_95_circular(s) for s in sg])
    est_b = np.array(bias_est[antes])
    res = {
        "sesgo": list(sesgo), "ruido_acc": ruido_acc,
        "sigma_gnss": sigma_gnss, "hueco": [hueco_ini, hueco_fin],
        "f_imu": f_imu, "q_a": q_a, "q_b": q_b,
        "kf_rms_con_gnss": float(np.sqrt(np.mean(
            ek[fuera & (tk > 30)] ** 2))),
        "gnss_rms": float(np.sqrt(np.mean(np.array(err_gnss) ** 2))),
        "ins_final": float(ei[-1]),
        "ins_en_hueco_fin": float(ei[fin]),
        "kf_antes_hueco": float(ek[antes]),
        "kf_fin_hueco": float(ek[fin]),
        "kf_sigma_fin_hueco": float(sg[fin]),
        "kf_r95_fin_hueco": float(r95[fin]),
        "sesgo_estimado": [float(v) for v in est_b],
        "sesgo_residual": float(np.hypot(*(est_b - b))),
        "kf_max_tras_hueco": float(ek[(tk >= hueco_fin)
                                      & (tk < hueco_fin + 10)].max()),
        "dentro_r95": float(np.mean(ek[tk > 30] <= r95[tk > 30])),
        "nis_medio": float(np.mean(nis_v[30:])),
    }
    if guardar_serie:
        res["serie"] = {"t": tk.tolist(), "kf": ek.tolist(),
                        "ins": ei.tolist(), "sigma": sg.tolist()}
    return res


def barrido_huecos(duraciones=(10, 30, 60, 120), **kw):
    """Error al final de huecos de varias duraciones (desde 200 s)."""
    out = {}
    for d in duraciones:
        r = ejecutar(hueco_ini=200.0, hueco_fin=200.0 + d,
                     guardar_serie=False, **kw)
        out[d] = {"error": r["kf_fin_hueco"],
                  "r95": r["kf_r95_fin_hueco"]}
    return out


def informe(r):
    print(f"GNSS solo, rms: {r['gnss_rms']:.2f} m; "
          f"filtro con GNSS, rms: {r['kf_rms_con_gnss']:.2f} m")
    print(f"inercial sola al final ({r['serie']['t'][-1]:.0f} s): "
          f"{r['ins_final']:.0f} m")
    print(f"hueco {r['hueco'][0]:.0f}-{r['hueco'][1]:.0f} s: filtro "
          f"{r['kf_antes_hueco']:.2f} m -> {r['kf_fin_hueco']:.2f} m "
          f"(R95 predicho {r['kf_r95_fin_hueco']:.2f} m)")
    b = r['sesgo_estimado']
    print(f"sesgo estimado antes del hueco: {b[0]:.4f}, "
          f"{b[1]:.4f} m/s² (real {r['sesgo'][0]}, "
          f"{r['sesgo'][1]})")
    print(f"tiempo dentro del R95 del filtro: {r['dentro_r95']:.1%}; "
          f"NIS medio {r['nis_medio']:.2f} (esperado 2)")


if __name__ == "__main__":
    res = ejecutar()
    res["barrido"] = barrido_huecos()
    informe(res)
    for d, v in res["barrido"].items():
        print(f"hueco de {d:3d} s: error {v['error']:6.2f} m, "
              f"R95 {v['r95']:6.2f} m")
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "09_ins_gnss.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

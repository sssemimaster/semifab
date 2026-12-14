"""H2 억제 상수 K_H 의 규모 보정(후보 모델 'K_H 규모 f'): A_H → f·A_H (ΔH_H·k13·그 밖의 모든 값은 그대로).
보정 자료: claassen1982_fig6 (spent_validation 이라 보정·원인 조사에만 쓸 수 있다). 손실 = Σ (ln R_model − ln R_data)², R = G(X)/G(X=0).
이 자료에서 f 를 정한 뒤, 같은 f 를 다른 자료에 대 보고(보정에 쓰지 않은 값은 아래 check_* 에서 보고만 한다).
실행: PYTHONPATH=src python3 tools/phase2_calibrate_kh_claassen.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab.data import load_datasets
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
NM = 1e9 * 60.0
BASE = gk.weerts_full()
FLOW = FlowReference.weerts_eq69()
T_K, P_TOT = 898.15, 70.0
XS = 0.41 / 70.0


def geom(alpha):
    return TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=0.010, n_wafers=11, boat_area_ratio=alpha, sources=("x",))


def first_wafer(f, p_sih4_pa, h2_frac, alpha=0.0, grid=(24, 8), p_tot=P_TOT, q=1000.0):
    prm = replace(BASE, AH=BASE.AH * f)
    xs = p_sih4_pa / p_tot
    h = min(h2_frac, 1 - xs)
    feed = {"SiH4": xs * q}
    if h > 0:
        feed["H2"] = h * q
    n = 1 - xs - h
    if n > 1e-9:
        feed["N2"] = n * q
    r = simulate_multi(temperature_K=T_K, pressure_Pa=p_tot, feed_sccm=feed, geometry=geom(alpha), flow_reference=FLOW, params=prm, nz=grid[0], nr=grid[1])
    return float(r.wafer_growth_m_s[0]) * NM


def loss(f, X, G):
    m = np.array([first_wafer(f, 0.41, x) for x in X])
    R_m, R_d = m / m[0], G / G[0]
    return float(np.sum((np.log(R_m[1:]) - np.log(R_d[1:])) ** 2)), R_m


def main():
    ds = {d.id: d for d in load_datasets()}["claassen1982_fig6"]
    X, G = np.array(ds.column("h2_fraction")), np.array(ds.column("growth_rate"))
    grid_f = np.exp(np.linspace(np.log(1 / 150), np.log(1 / 20), 13))
    table = []
    for f in grid_f:
        l, Rm = loss(float(f), X, G)
        table.append({"f": float(f), "loss": l, "R_model": Rm.tolist()})
        print(f"f = 1/{1 / f:6.1f}  loss {l:.4f}  R {np.round(Rm, 3).tolist()}", flush=True)
    best = min(table, key=lambda t: t["loss"])
    # 좁게 다시 찾기
    lo, hi = np.log(best["f"]) - 0.25, np.log(best["f"]) + 0.25
    fine = []
    for lf in np.linspace(lo, hi, 9):
        l, Rm = loss(float(np.exp(lf)), X, G)
        fine.append({"f": float(np.exp(lf)), "loss": l, "R_model": Rm.tolist()})
    best = min(fine + table, key=lambda t: t["loss"])
    # 읽기 불확실성(세로 ±0.05 nm/min, 독립 정규 1σ = 0.05/2)을 자료에 흩뿌려 f 의 분포를 본다(손실 곡선의 파라볼라 보간)
    rng = np.random.default_rng(20261218)
    lf_grid = np.log([t["f"] for t in fine])
    Rm_grid = np.array([t["R_model"] for t in fine])  # (nf, nx)
    fs = []
    for _ in range(400):
        Gs = G + rng.normal(0, 0.025, size=G.shape)
        Rd = Gs / Gs[0]
        ls = np.sum((np.log(Rm_grid[:, 1:]) - np.log(Rd[1:])) ** 2, axis=1)
        c = np.polyfit(lf_grid, ls, 2)
        fs.append(float(np.exp(-c[1] / (2 * c[0]))) if c[0] > 0 else np.nan)
    fs = np.array(fs)
    out = {"f_best": best["f"], "inv_f_best": 1 / best["f"], "loss_best": best["loss"], "R_model_best": best["R_model"],
           "R_data": (G / G[0]).tolist(), "f_boot_5_50_95": np.nanpercentile(fs, [5, 50, 95]).tolist(),
           "inv_f_boot_95_50_5": (1 / np.nanpercentile(fs, [5, 50, 95])).tolist(), "coarse": table, "fine": fine}
    (ROOT / "results" / "phase2").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "phase2" / "kh_calibration_claassen1982_fig6.json").write_text(json.dumps(out, indent=2))
    print("f_best = 1/%.1f (A_H' = %.3e), 부트스트랩 1/f 5–95%%: %s" % (1 / best["f"], BASE.AH * best["f"], np.round(out["inv_f_boot_95_50_5"], 1)))


if __name__ == "__main__":
    main()

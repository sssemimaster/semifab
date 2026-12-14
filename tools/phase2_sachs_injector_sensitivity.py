"""진단(판정 아님, 모델 변경 없음): 그림 5 가 장비 1개 계수에서 가장 어긋난 원인이 주입구 유입 해석인지 본다.

Sachs 본문(식 3): 가운데·배기 주입구 유량은 한 점이 아니라 '유량에 비례하는 전파 거리' 위에 경사(ramp) 분포로 들어간다. 비례 상수는 맞춤값이라 본문에 없다.
엔진은 한 점 주입이므로, 주입 위치에서 로드 쪽(z 작은 쪽)으로 길이 c·Q(cm, Q=sccm) 에 걸쳐 경사 분포(위치에서 1, 끝에서 0)로 나눠 넣는 변형을 c 별로 돌린다.
c=0 이 사전 등록 입력(한 점). 각 c 에서 실험마다 평균 맞춤 배율(표면 상수 전부)을 구해 실험 사이 배율 흩어짐을 본다.
c 는 맞춤 매개변수가 아니라 스캔 변수이며 어떤 값도 채택하지 않는다. 사용 자료는 spent_validation.
실행: PYTHONPATH=src:tools python3 tools/phase2_sachs_injector_sensitivity.py   출력: results/phase2/sachs1992_injector_sensitivity.json
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import phase2_loo_sachs1992 as L
import phase2_predict_sachs1992 as P
from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi
import phase2_sachs_rate_decomposition as D

ROOT = Path(__file__).resolve().parents[1]
C_SCAN = [0.0, 0.1, 0.2, 0.3, 0.5]  # cm / sccm
N_RAMP = 7
JUDGED = L.JUDGED


def ramp_injectors(z0, q, c_cm_per_sccm):
    if c_cm_per_sccm == 0.0:
        return [(z0, {"SiH4": q})]
    lp = c_cm_per_sccm * q / 100.0
    assert z0 - lp >= 0.0
    w = np.array([1.0 - j / N_RAMP for j in range(N_RAMP)])
    w = w / w.sum()
    return [(z0 - lp * j / N_RAMP, {"SiH4": q * float(w[j])}) for j in range(N_RAMP)]


def growth(run, s, c):
    cfg = P.RUNS[run]
    geom = TubeGeometry(tube_radius_m=P.LINER_ID_M / 2.0, wafer_radius_m=P.WAFER_R_M, wafer_pitch_m=P.PITCH_NOMINAL_M,
                        n_wafers=P.N_WAFERS, boat_area_ratio=0.0)
    first = P.TUBE_CENTER_M - geom.wafer_section_length_m / 2.0
    q_exh = P.Q_TOTAL_SCCM - cfg["q_load"] - cfg["q_center"]
    inj = tuple(ramp_injectors(P.TUBE_CENTER_M - first, cfg["q_center"], c) +
                ramp_injectors(P.TUBE_CENTER_M + cfg["x_exh_cm"] / 100.0 - first, q_exh, c))
    r = simulate_multi(temperature_K=P.T_K, pressure_Pa=cfg["P_mtorr"] / 1000.0 * P.TORR_PA, feed_sccm={"SiH4": cfg["q_load"]},
                       geometry=geom, flow_reference=FlowReference.from_conditions(273.15, 101325.0),
                       params=D.scaled(gk.weerts_full(), "surface_all", s), nz=P.GRID[0], nr=P.GRID[1], injectors=inj)
    zw = [(w - 1) * P.PITCH_NOMINAL_M for w in JUDGED]
    return np.interp(zw, r.z_cells_m, r.growth_cells_m_s) * 1e10 * 60.0


def one(args):
    run, c = args
    meas = L.load_meas()
    m = np.array([meas[(run, w)] for w in JUDGED])
    lo, hi = 0.05, 1.5
    for _ in range(12):
        mid = 0.5 * (lo + hi)
        if np.mean(growth(run, mid, c)) > np.mean(m):
            hi = mid
        else:
            lo = mid
    s = 0.5 * (lo + hi)
    g = growth(run, s, c)
    return dict(run=run, c=c, scale=round(float(s), 4), shape_max_abs=round(float(np.max(np.abs((g - m) / m))), 3),
                growth_at_scale1_over_meas=round(float(np.mean(growth(run, 1.0, c)) / np.mean(m)), 3))


def main():
    jobs = [(r, c) for c in C_SCAN for r in L.RUNS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(one, jobs))
    out = {}
    for c in C_SCAN:
        rows = [r for r in res if r["c"] == c]
        sc = np.array([r["scale"] for r in rows])
        out[str(c)] = dict(per_run=rows, scale_spread_max_over_min=round(float(sc.max() / sc.min()), 3), scale_mean=round(float(sc.mean()), 3))
        print("c", c, {r["run"]: (r["scale"], r["shape_max_abs"]) for r in rows}, "spread", out[str(c)]["scale_spread_max_over_min"])
    (ROOT / "results/phase2/sachs1992_injector_sensitivity.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

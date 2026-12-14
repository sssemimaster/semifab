"""진단(판정 아님, 모델 변경 없음): 일률 속도 배율 대신 웨이퍼 온도 차이(분할 파일이 허용한 유일한 장비별 보정값)로 같은 평균을 맞추려면 몇 K 가 필요한가.
Sachs 그림 4–7 (엔진 전체, 고갈 포함)과 Holleman 그림 5 영역 1 (비고갈 0 차원). 자료는 모두 spent_validation. 후보를 만들지 않는다.
실행: PYTHONPATH=src:tools python3 tools/phase2_temperature_offset_equivalent.py   출력: results/phase2/temperature_offset_equivalent.json
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

import phase2_loo_sachs1992 as L
import phase2_predict_sachs1992 as P
from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618


def sachs_growth(run, dT):
    cfg = P.RUNS[run]
    geom = TubeGeometry(tube_radius_m=P.LINER_ID_M / 2.0, wafer_radius_m=P.WAFER_R_M, wafer_pitch_m=P.PITCH_NOMINAL_M,
                        n_wafers=P.N_WAFERS, boat_area_ratio=0.0)
    first = P.TUBE_CENTER_M - geom.wafer_section_length_m / 2.0
    q_exh = P.Q_TOTAL_SCCM - cfg["q_load"] - cfg["q_center"]
    inj = ((P.TUBE_CENTER_M - first, {"SiH4": cfg["q_center"]}), (P.TUBE_CENTER_M + cfg["x_exh_cm"] / 100.0 - first, {"SiH4": q_exh}))
    r = simulate_multi(temperature_K=P.T_K + dT, pressure_Pa=cfg["P_mtorr"] / 1000.0 * P.TORR_PA, feed_sccm={"SiH4": cfg["q_load"]},
                       geometry=geom, flow_reference=FlowReference.from_conditions(273.15, 101325.0), params=gk.weerts_full(),
                       nz=P.GRID[0], nr=P.GRID[1], injectors=inj)
    zw = [(w - 1) * P.PITCH_NOMINAL_M for w in L.JUDGED]
    return np.interp(zw, r.z_cells_m, r.growth_cells_m_s) * 1e10 * 60.0


def sachs_one(run):
    meas = L.load_meas()
    m = np.array([meas[(run, w)] for w in L.JUDGED])
    lo, hi = -80.0, 10.0
    for _ in range(11):
        mid = 0.5 * (lo + hi)
        if np.mean(sachs_growth(run, mid)) > np.mean(m):
            hi = mid
        else:
            lo = mid
    dT = 0.5 * (lo + hi)
    g = sachs_growth(run, dT)
    return run, dict(dT_K=round(float(dT), 1), shape_max_abs=round(float(np.max(np.abs((g - m) / m))), 3),
                     shape_first_last=[round(float((g[0] - m[0]) / m[0]), 3), round(float((g[-1] - m[-1]) / m[-1]), 3)])


def holleman():
    d = yaml.safe_load((ROOT / "data/datasets/holleman1993_fig5_region1.yaml").read_text(encoding="utf-8"))["dataset"]
    T0 = 625.0 + 273.15
    base = gk.weerts_full()
    out = []
    for psi, ph2, v in [r for r in d["rows"] if float(r[1]) == 0.0]:
        def rate(dT):
            c = np.array([psi / (R * (T0 + dT)), 0, 0, 0, 0, ph2 / (R * (T0 + dT))])
            return float(gk.surface_rates(T0 + dT, c, base).growth_m_s(base)) * 1e9 * 60.0
        lo, hi = -80.0, 10.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if rate(mid) > float(v):
                hi = mid
            else:
                lo = mid
        out.append((float(psi), round(0.5 * (lo + hi), 1)))
    return out


def main():
    with ProcessPoolExecutor(max_workers=2) as ex:
        sachs = dict(ex.map(sachs_one, L.RUNS))
    h = holleman()
    dts = np.array([x[1] for x in h])
    res = dict(sachs1992=sachs, holleman1993_fig5_region1=dict(points_sih4_Pa_dT_K=h, dT_mean_K=round(float(dts.mean()), 1), dT_min_max_K=[float(dts.min()), float(dts.max())]))
    (ROOT / "results/phase2/temperature_offset_equivalent.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()

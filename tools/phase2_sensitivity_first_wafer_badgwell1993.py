"""사후 민감도 (시험 아님): 첫 웨이퍼 위치가 출처마다 다르다.

Badgwell 1993 (IEEE TSM 6(1) 표 I): 0.744 m (예측에 사용).  Badgwell 외 1992 (AIChE J. 38(6) 표 4, p.933): 0.786 m, 마지막 웨이퍼 1.50 m
(150장 × 피치 0.00479 m 와 일관). 주입구 위치(1.14, 1.36 m)는 같다. 웨이퍼 구간 좌표의 주입구가 0.396/0.616 → 0.354/0.574 m 로 옮겨간다.
그림 12 판정은 이미 끝났고 모델은 바꾸지 않는다. 이것은 고정 예측이 이 입력 불일치에 얼마나 민감한지 보는 관찰이다.
표본 격자(30×8)의 공칭만 비교한다 (기존 badgwell1993_nominal_coarse.csv 와 같은 격자).
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

from semifab import badgwell as bw
from semifab import uq_badgwell as uq
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
A_MIN_PER_NM_S = 600.0


def main():
    g = bw.geometry()
    z1, z2 = bw.injector_positions_m()
    shift = 0.786 - 0.744
    inj = ((z1 - shift, {"SiH4": bw.INJECTOR_SCCM[0]}), (z2 - shift, {"SiH4": bw.INJECTOR_SCCM[1]}))
    r = simulate_multi(temperature_K=bw.z_profile(g), pressure_Pa=bw.PRESSURE_PA, feed_sccm={"SiH4": bw.INLET_SCCM},
                       geometry=g, flow_reference=FlowReference.weerts_eq69(), nz=30, nr=8, injectors=inj)
    base = {int(float(x["wafer"])): float(x["growth_nominal_nm_s_grid30x8"]) for x in csv.DictReader(open(OUT / "badgwell1993_nominal_coarse.csv"))}
    w = np.arange(1, 151)
    b = np.array([base[k] for k in w])
    m = r.wafer_growth_m_s * 1e9
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1993_fig12.yaml"))["dataset"]
    pos = np.array([float(x[0]) for x in ds["rows"]])
    meas = np.array([float(x[1]) for x in ds["rows"]])
    wn = 1.0 + 149.0 * pos
    mb, m2 = np.interp(wn, w, b) * A_MIN_PER_NM_S, np.interp(wn, w, m) * A_MIN_PER_NM_S
    rel_b, rel_2 = (mb - meas) / meas, (m2 - meas) / meas
    interior = (wn > 6.0) & (wn < 144.0)
    out = {
        "injector_positions_model_coords_m": {"first_wafer_0.744": [z1, z2], "first_wafer_0.786": [z1 - shift, z2 - shift]},
        "injector_wafer_numbers": {"first_wafer_0.744": [1 + z1 / g.wafer_pitch_m, 1 + z2 / g.wafer_pitch_m],
                                   "first_wafer_0.786": [1 + (z1 - shift) / g.wafer_pitch_m, 1 + (z2 - shift) / g.wafer_pitch_m]},
        "grid": [30, 8],
        "model_change_rel_all_wafers": {"max_abs": float(np.abs(m / b - 1).max()), "mean": float((m / b - 1).mean())},
        "vs_measured_descriptive": {
            "first_wafer_0.744": {"n_within_15pct": int(np.sum(np.abs(rel_b) <= 0.15)), "max_abs_rel_interior": float(np.abs(rel_b[interior]).max()),
                                   "mean_rel": float(rel_b.mean())},
            "first_wafer_0.786": {"n_within_15pct": int(np.sum(np.abs(rel_2) <= 0.15)), "max_abs_rel_interior": float(np.abs(rel_2[interior]).max()),
                                   "mean_rel": float(rel_2.mean())}},
        "note": "사후 관찰, 시험 아님. 판정은 첫 웨이퍼 0.744 m 로 고정한 예측으로 끝났다.",
    }
    (OUT / "badgwell1993_first_wafer_sensitivity.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""사후 진단 (시험 아님): 그림 13 판정 실패 뒤, 중간부 모델 불균일이 실측의 약 3배인 원인을 가르는 계산.

판정은 이미 끝났다(badgwell1993_radial_verdict.json). 여기 값은 모델 변경의 근거가 아니라 원인 후보를 좁히는 관찰이며,
이 데이터로 모델을 바꾸면 그림 13 은 검증 자격을 잃는다(spent_validation).
계산: (a) 공칭, (b) 기상 반응 끔 (without_gas_phase) — 표면 반응과 입력은 같음. 표본 격자 30×8.
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import spearmanr

from semifab import badgwell as bw
from semifab import gas_kinetics as gk
from semifab import uq_badgwell_radial as uq
from semifab.reactor_multi import without_gas_phase

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1993_fig13.yaml"))["dataset"]
    meas = np.array([float(r[1]) for r in ds["rows"]])
    wn = uq.monitor_wafer_numbers()
    out = {}
    base = gk.weerts_full()
    for name, prm in (("nominal", base), ("gas_phase_off", without_gas_phase(base))):
        r = uq.run_case(params=prm, grid=(30, 8))
        n = uq.nonuniformity(uq.nine_point_growth(r, wn))
        r0 = uq.run_case(params=prm, grid=(30, 8), radial=False)
        n0 = uq.nonuniformity(uq.nine_point_growth(r0, wn))
        mid = slice(1, 28)  # 웨이퍼 6–141 번대 (양 끝 제외)
        path = r.growth_paths_cells_m_s
        out[name] = {
            "mean_growth_A_min_all_cells": float(r.growth_cells_m_s.mean() * 6e11),
            "gas_intermediate_growth_share_mean": float(1.0 - (path[:, 0] / path.sum(axis=1)).mean()),
            "N_pct_median_interior": float(np.median(n[mid])), "N_pct_wafer1": float(n[0]), "N_pct_last": float(n[-1]),
            "N_no_radial_T_pct_median_interior": float(np.median(n0[mid])),
            "ratio_median_interior_to_measured_median": float(np.median(n[mid]) / np.median(meas[mid])),
            "spearman_vs_measured_descriptive": float(spearmanr(n, meas).statistic),
        }
    out["measured_median_interior_pct"] = float(np.median(meas[1:28]))
    out["note"] = "사후 관찰이며 시험이 아니다. 기상 반응 끔은 모델 변경 후보의 진단일 뿐 채택이 아니다."
    (OUT / "badgwell1993_radial_diagnosis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""사후 기술 통계(판정 아님): SEMATECH 28런 판정 결과에서 오차가 조건 변수와 어떻게 같이 움직이는지.
고정 판정 결과(results/phase2/sematech28_verdict.json)만 읽는다. 모델을 바꾸거나 다시 돌리지 않는다.
출력: results/phase2/sematech28_diagnosis.json
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"


def main():
    v = json.loads((OUT / "sematech28_verdict.json").read_text())
    d = v["per_condition"]
    c = np.array([x["condition"] for x in d])  # T, x, F, P
    err = np.array([np.mean(x["rel_error_interior"]) for x in d])
    off = np.array([np.mean(x["gas_off_rel_error_interior"]) for x in d])
    t, x, f, p = c.T
    res = {"note": "판정이 아니다. 조건 변수와 내부 평균 상대 오차의 기술 통계. 가설 시험은 새 독립 자료가 필요하다.",
           "n_conditions": len(d), "mean_error_all": float(err.mean()), "range_error": [float(err.min()), float(err.max())]}
    by_x = {str(k): float(err[x == k].mean()) for k in (0.2, 0.6, 1.0)}
    by_t = {str(int(k)): float(err[t == k].mean()) for k in (600, 615, 630)}
    by_f = {str(int(k)): float(err[f == k].mean()) for k in (130, 230, 330)}
    by_p = {str(int(k)): float(err[p == k].mean()) for k in (150, 325, 500)}
    res.update({"mean_error_by_sih4_mole_fraction": by_x, "mean_error_by_temperature": by_t,
                "mean_error_by_flow": by_f, "mean_error_by_pressure": by_p})
    h2 = 1.0 - x
    res["pearson_error_vs_h2_feed_fraction"] = float(np.corrcoef(err, h2)[0, 1])
    pp = x * p  # 입구 실란 분압 [mTorr]
    res["pearson_error_vs_ln_inlet_sih4_partial_pressure"] = float(np.corrcoef(err, np.log(pp))[0, 1])
    res["gas_phase_off_mean_error"] = float(off.mean())
    res["gas_phase_off_worse_in_conditions"] = int(np.sum(off < err))
    res["pure_silane_conditions_mean_error"] = float(err[x == 1.0].mean())
    (OUT / "sematech28_diagnosis.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

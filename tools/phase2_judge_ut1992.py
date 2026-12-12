"""2단계 판정 (4): 고정 예측(results/phase2/ut1992_predictions.csv)과 U.T. 반응기 그림 9 실측 비교.

기준은 docs/phase2_preregistration_ut1992.md 3–4절 그대로. 모델은 다시 계산하지 않고 고정 예측 파일만 읽는다.
- 주 기준: 16점 모두 |모델 − 마커 평균| ≤ 0.15 × 마커 평균 + 1 Å/min (판독 허용)
- 내부: 위치 0.1–0.9 의 12점이 같은 조건
- 띠 겹침: 95 % 띠가 [마커 최소 − 1, 마커 최대 + 1] 와 겹치는 점이 16점 중 14점 이상
- 4절 해석 표 적용. 표에 없는 조합은 '해석 보류'
- 보고만: 수준 편향, 끝 4점 따로, 판독 허용 없이 본 ±15 % 통과 수, 격자 100×16·25×8 과의 차이, 기상 끈 변형
출력: results/phase2/ut1992_verdict.json, ut1992_verdict.csv
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
TOL = 0.15
READ_ALLOW = 1.0
BAND_MIN = 14


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/aiche1992_ut_fig9.yaml"))["dataset"]
    pred = list(csv.DictReader(open(OUT / "ut1992_predictions.csv")))
    assert len(pred) == len(ds["rows"]) == 16
    col = lambda k: np.array([float(x[k]) for x in pred])  # noqa: E731
    pos = np.array([float(r[0]) for r in ds["rows"]])
    mean = np.array([float(r[1]) for r in ds["rows"]])
    mn = np.array([float(r[2]) for r in ds["rows"]])
    mx = np.array([float(r[3]) for r in ds["rows"]])
    assert np.allclose(col("boat_position"), pos, rtol=0, atol=1e-9), "예측과 실측의 위치가 다르다"
    nom, lo, hi = col("growth_nominal_A_min"), col("growth_lo95_A_min"), col("growth_hi95_A_min")
    fine, coarse, off = col("growth_grid100x16_A_min"), col("growth_grid25x8_A_min"), col("growth_gas_phase_off_A_min")
    rel = (nom - mean) / mean
    ok = np.abs(nom - mean) <= TOL * mean + READ_ALLOW
    ok_strict = np.abs(rel) <= TOL
    interior = (pos >= 0.1) & (pos <= 0.9)
    ends = ~interior
    band = (hi >= mn - READ_ALLOW) & (lo <= mx + READ_ALLOW)
    main_pass = bool(np.all(ok))
    inner_pass = bool(np.all(ok[interior]))
    band_pass = bool(band.sum() >= BAND_MIN)
    if main_pass:
        interp = "주 기준 통과"
    elif inner_pass:
        interp = "내부 통과, 끝만 실패 (끝 해석 보류)"
    elif band_pass:
        interp = "내부 실패, 띠 겹침 ≥ 14/16 (온도 가정 불확도로 설명 가능)"
    else:
        interp = "내부 실패, 띠 겹침 < 14/16 (온도 가정 범위로 설명 안 됨)"
    bias = float(nom.mean() / mean.mean() - 1.0)
    summary = {
        "criterion": f"16점 모두 |모델−마커평균| ≤ {TOL}×평균+{READ_ALLOW} Å/min; 내부 12점 동일; 띠 겹침 ≥ {BAND_MIN}/16",
        "main_pass": main_pass, "interior_pass": inner_pass, "band_overlap_pass": band_pass,
        "interpretation_row": interp,
        "n_within_tolerance": int(ok.sum()), "n_within_tolerance_strict_no_read_allowance": int(ok_strict.sum()),
        "n_interior_within_tolerance": int(ok[interior].sum()), "n_interior": int(interior.sum()),
        "n_band_overlap": int(band.sum()),
        "failed_positions": [float(p) for p in pos[~ok]],
        "level_bias_model_mean_over_meas_minus_1": bias,
        "level_bias_interior": float(nom[interior].mean() / mean[interior].mean() - 1.0),
        "rel_error_interior_min_max": [float(rel[interior].min()), float(rel[interior].max())],
        "rel_error_ends": {str(float(p)): float(r) for p, r in zip(pos[ends], rel[ends])},
        "grid_fine_vs_nominal_max_rel_interior": float(np.max(np.abs(fine[interior] / nom[interior] - 1.0))),
        "grid_coarse_vs_nominal_max_rel_interior": float(np.max(np.abs(coarse[interior] / nom[interior] - 1.0))),
        "gas_phase_off_mean_over_nominal": float(off.mean() / nom.mean()),
        "gas_phase_off_level_bias_vs_meas": float(off.mean() / mean.mean() - 1.0),
    }
    (OUT / "ut1992_verdict.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    with open(OUT / "ut1992_verdict.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["boat_position", "measured_mean", "measured_min", "measured_max", "model_nominal", "lo95", "hi95",
                     "rel_error", "within_tolerance", "in_band", "interior"])
        for i in range(16):
            wr.writerow([repr(float(pos[i])), mean[i], mn[i], mx[i], f"{nom[i]:.3f}", f"{lo[i]:.3f}", f"{hi[i]:.3f}",
                         f"{rel[i]:.4f}", bool(ok[i]), bool(band[i]), bool(interior[i])])
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

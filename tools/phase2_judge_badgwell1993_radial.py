"""2단계 판정 (3): 고정 예측(results/phase2/badgwell1993_radial_predictions.csv)과 Badgwell 1993 그림 13 실측 비교.

기준은 docs/phase2_preregistration_badgwell1993_fig13.md 4–5절 그대로. 모델은 다시 계산하지 않고 고정 예측 파일만 읽는다.
- M1: 모니터 웨이퍼 30개의 모델 N(판정 격자, ddof=1) 과 실측 N 의 Spearman 순위 상관 ≥ 0.5
- M2: 모델 σ_T ≥ 0.6 K 인 웨이퍼 각각의 모델 N / 실측 N 이 모두 [0.5, 2] 안 (해당 없으면 평가 불가, 전체는 M1 만)
- 전체 통과 = M1 과 M2 둘 다 통과
- 5절 해석 표 적용: M2 가 실패하면 M1 결과와 상관없이 M2 행(모델이 낮음/높음)을 적용한다. 표에 없는 조합은 '해석 보류'
- 함께 보고: 잡음 구간(σ_T < 0.6 K)의 비 N 모델/실측 중앙값·사분위, ddof=0 비, 95 % 띠 안 비율, 신호 구간 겉보기 민감도
출력: results/phase2/badgwell1993_radial_verdict.json, ..._verdict.csv
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
RHO_MIN = 0.5
RATIO_RANGE = (0.5, 2.0)
SIGMA_T_SIGNAL_K = 0.6


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1993_fig13.yaml"))["dataset"]
    pred = list(csv.DictReader(open(OUT / "badgwell1993_radial_predictions.csv")))
    assert len(pred) == len(ds["rows"]) == 30
    col = lambda k: np.array([float(x[k]) for x in pred])  # noqa: E731
    wn_pred = col("wafer_number")
    pos = np.array([float(r[0]) for r in ds["rows"]])
    meas = np.array([float(r[1]) for r in ds["rows"]])
    assert np.allclose(1.0 + 149.0 * pos, wn_pred, rtol=0, atol=1e-9), "예측과 실측의 웨이퍼 위치가 다르다"
    n1, n0, lo, hi, sig = col("N_model_pct"), col("N_model_ddof0_pct"), col("N_lo95_pct"), col("N_hi95_pct"), col("sigma_T_model_K")
    coarse, noT = col("N_coarse_grid_pct"), col("N_without_radial_T_pct")
    ratio, ratio0 = n1 / meas, n0 / meas
    rho = spearmanr(n1, meas)
    m1 = bool(rho.statistic >= RHO_MIN)
    sig_idx = np.nonzero(sig >= SIGMA_T_SIGNAL_K)[0]
    noise_idx = np.nonzero(sig < SIGMA_T_SIGNAL_K)[0]
    if len(sig_idx):
        m2 = bool(np.all((ratio[sig_idx] >= RATIO_RANGE[0]) & (ratio[sig_idx] <= RATIO_RANGE[1])))
        m2_low = bool(np.any(ratio[sig_idx] < RATIO_RANGE[0]))
        m2_high = bool(np.any(ratio[sig_idx] > RATIO_RANGE[1]))
    else:
        m2 = m2_low = m2_high = None
    overall = bool(m1 and (m2 is None or m2))
    if overall:
        interp = "전체 통과"
    elif m2 is False and m2_low and not m2_high:
        interp = "M2 실패, 모델이 낮음"
    elif m2 is False and m2_high and not m2_low:
        interp = "M2 실패, 모델이 높음"
    elif m2 in (True, None) and not m1:
        interp = "M1 만 실패"
    else:
        interp = "해석 보류"
    q = lambda a: [float(np.percentile(a, p)) for p in (25, 50, 75)]  # noqa: E731
    sens_meas = (meas[sig_idx] / sig[sig_idx]).tolist()
    summary = {
        "criterion": f"M1 Spearman ρ ≥ {RHO_MIN}; M2 σ_T ≥ {SIGMA_T_SIGNAL_K} K 웨이퍼 N 비 ∈ {list(RATIO_RANGE)}",
        "n_points": len(meas), "overall_pass": overall, "interpretation_row": interp,
        "M1": {"spearman_rho": float(rho.statistic), "p_value": float(rho.pvalue), "pass": m1},
        "M2": {"signal_wafers": [float(wn_pred[i]) for i in sig_idx], "ratio_model_over_meas": [float(ratio[i]) for i in sig_idx],
               "measured_N_pct": [float(meas[i]) for i in sig_idx], "model_N_pct": [float(n1[i]) for i in sig_idx],
               "model_N_coarse_grid_pct": [float(coarse[i]) for i in sig_idx], "pass": m2},
        "noise_bin": {"n": len(noise_idx), "ratio_quartiles_25_50_75": q(ratio[noise_idx]),
                      "ratio_ddof0_quartiles_25_50_75": q(ratio0[noise_idx]),
                      "median_model_N_pct": float(np.median(n1[noise_idx])), "median_measured_N_pct": float(np.median(meas[noise_idx])),
                      "median_model_N_without_radial_T_pct": float(np.median(noT[noise_idx]))},
        "all_points": {"ratio_ddof0_quartiles_25_50_75": q(ratio0), "band_coverage_fraction": float(np.mean((meas >= lo) & (meas <= hi))),
                       "band_coverage_noise_bin": float(np.mean((meas[noise_idx] >= lo[noise_idx]) & (meas[noise_idx] <= hi[noise_idx])))},
        "signal_bin_apparent_sensitivity_pct_per_K": {"measured_N_over_sigmaT": sens_meas,
                                                       "model_N_over_sigmaT": (n1[sig_idx] / sig[sig_idx]).tolist()},
    }
    (OUT / "badgwell1993_radial_verdict.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    with open(OUT / "badgwell1993_radial_verdict.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["boat_position", "wafer_number", "measured_N_pct", "model_N_pct", "lo95_pct", "hi95_pct", "ratio_model_over_meas",
                     "sigma_T_model_K", "signal_wafer", "in_band"])
        for i in range(len(meas)):
            wr.writerow([repr(float(pos[i])), f"{wn_pred[i]:.2f}", repr(float(meas[i])), f"{n1[i]:.4f}", f"{lo[i]:.4f}", f"{hi[i]:.4f}",
                         f"{ratio[i]:.4f}", f"{sig[i]:.3f}", bool(sig[i] >= SIGMA_T_SIGNAL_K), bool(lo[i] <= meas[i] <= hi[i])])
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

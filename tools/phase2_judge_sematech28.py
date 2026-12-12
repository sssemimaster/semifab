"""2단계 판정 (5): 고정 예측(results/phase2/sematech28_predictions.csv)과 JES 1992 표 IV 실측 비교.

기준은 docs/phase2_preregistration_sematech28.md 4–5절 그대로. 모델은 다시 계산하지 않고 고정 예측 파일만 읽는다.
- 비교값: 실측(중심점 런 1·2·24 는 평균). 상대 오차 = (모델 − 실측)/실측. 내부 웨이퍼 13, 26, 51, 76, 101, 126, 138.
- M1: 중심점 내부 7장 모두 |오차| ≤ 15 %
- M2: 26개 조건 × 내부 7장 = 182점 중 90 % 이상(164점)이 |오차| ≤ 15 %
- M3: 조건별 ln(모델/실측) (웨이퍼 51·76 평균)을 코딩 인자 x_T, x_x, x_F, x_P 에 최소제곱(절편 포함)한 기울기 β_k, 네 인자 모두 |2 β_k| ≤ ln 1.15
- 전체 통과 = M1·M2·M3. 5절 해석 표 적용.
- 함께 보고: 조건별 오차, 끝 웨이퍼(1; 150 은 런 19·21·23·28 제외), 95 % 띠 포함 비율(10개 조건), 기상 끈 변형 오차, 런 7·27·28·26
출력: results/phase2/sematech28_verdict.json, sematech28_verdict.csv
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
WAFERS = (1, 13, 26, 51, 76, 101, 126, 138, 150)
INTERIOR = (13, 26, 51, 76, 101, 126, 138)
TOL = 0.15
M2_FRACTION = 0.90
M3_LIMIT = float(np.log(1.15))
UNRELIABLE_W150 = {19, 21, 23, 28}
LEVELS = {"temperature": {600.0: -1, 615.0: 0, 630.0: 1}, "composition": {0.2: -1, 0.6: 0, 1.0: 1},
          "flow": {130.0: -1, 230.0: 0, 330.0: 1}, "pressure": {150.0: -1, 325.0: 0, 500.0: 1}}


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1992_jes_table4.yaml"))["dataset"]
    meas_by_run = {int(r[0]): np.array(r[5:]) for r in ds["rows"]}
    cond_by_run = {int(r[0]): tuple(r[1:5]) for r in ds["rows"]}
    pred = list(csv.DictReader(open(OUT / "sematech28_predictions.csv")))
    assert len(pred) == 26
    pick = lambda row, tag: np.array([float(row[f"{tag}_w{n}_A_min"]) for n in WAFERS])  # noqa: E731
    rows, rel_int, mid, codes = [], [], [], []
    detail = []
    for row in pred:
        runs = [int(x) for x in row["runs"].split("+")]
        cond = (float(row["temperature_set_degC"]), float(row["sih4_mole_fraction"]), float(row["total_flow_sccm"]), float(row["pressure_mTorr"]))
        assert all(cond_by_run[r] == cond for r in runs), "조건 불일치"
        meas = np.mean([meas_by_run[r] for r in runs], axis=0)
        nom, off = pick(row, "nominal"), pick(row, "gas_off")
        rel = (nom - meas) / meas
        idx = [WAFERS.index(n) for n in INTERIOR]
        rel_int.append(rel[idx])
        m5176 = [WAFERS.index(51), WAFERS.index(76)]
        mid.append(float(np.log(nom[m5176].mean() / meas[m5176].mean())))
        codes.append([LEVELS["temperature"][cond[0]], LEVELS["composition"][cond[1]], LEVELS["flow"][cond[2]], LEVELS["pressure"][cond[3]]])
        has = row["has_uq"] == "True"
        inband = None
        if has:
            lo, hi = pick(row, "lo95"), pick(row, "hi95")
            inband = [bool(lo[i] <= meas[i] <= hi[i]) for i in idx]
        end1 = float(rel[0])
        end150 = None if set(runs) & UNRELIABLE_W150 else float(rel[-1])
        detail.append({"runs": runs, "condition": list(cond), "rel_error_interior": [float(x) for x in rel[idx]],
                       "rel_error_wafer1": end1, "rel_error_wafer150": end150,
                       "mid_ln_ratio": mid[-1], "gas_off_rel_error_interior": [float(x) for x in ((off - meas) / meas)[idx]],
                       "uq_band_contains_interior": inband})
    rel_int = np.array(rel_int)
    centre = [i for i, d in enumerate(detail) if d["runs"] == [1, 2, 24]][0]
    ok = np.abs(rel_int) <= TOL
    m1 = bool(np.all(ok[centre]))
    n_ok = int(ok.sum())
    m2 = bool(n_ok >= int(np.ceil(M2_FRACTION * ok.size)))
    X = np.column_stack([np.ones(len(codes)), np.array(codes, dtype=float)])
    beta, *_ = np.linalg.lstsq(X, np.array(mid), rcond=None)
    names = ["temperature", "composition", "flow", "pressure"]
    eff = {n: float(2 * b) for n, b in zip(names, beta[1:])}
    m3 = bool(all(abs(v) <= M3_LIMIT for v in eff.values()))
    overall = bool(m1 and m2 and m3)
    if overall:
        interp = "M1·M2·M3 모두 통과"
    elif (not m1) and m3:
        interp = "M1 실패, M3 통과: 인자와 무관한 수준 오프셋"
    elif not m3:
        interp = "M3 실패: " + ", ".join(n for n, v in eff.items() if abs(v) > M3_LIMIT) + " 인자에서 의존성이 어긋남"
    elif m1 and not m2:
        interp = "M1 통과, M2 실패: 조건에 따른 오차"
    else:
        interp = "해석 보류"
    flagged = {r: d for d in detail for r in d["runs"] if r in (7, 26, 27, 28)}
    summary = {
        "criterion": "M1 중심점 내부 7장 ±15 %; M2 182점 중 90 % 이상 ±15 %; M3 인자 효과 |2β| ≤ ln1.15",
        "overall_pass": overall, "interpretation_row": interp,
        "M1": {"pass": m1, "rel_error_centre_interior": [float(x) for x in rel_int[centre]], "mean_rel_error": float(rel_int[centre].mean())},
        "M2": {"pass": m2, "n_within": n_ok, "n_total": int(ok.size), "fraction": n_ok / ok.size},
        "M3": {"pass": m3, "factor_effect_ln_ratio_low_to_high": eff, "limit": M3_LIMIT, "intercept": float(beta[0])},
        "bias_all_interior_mean": float(rel_int.mean()), "bias_all_interior_median": float(np.median(rel_int)),
        "rel_error_interior_min_max": [float(rel_int.min()), float(rel_int.max())],
        "n_conditions_with_all_interior_within_tol": int(np.all(ok, axis=1).sum()),
        "uq_band_coverage": float(np.mean([v for d in detail if d["uq_band_contains_interior"] for v in d["uq_band_contains_interior"]])),
        "flagged_runs_interior_mean_rel_error": {str(r): float(np.mean(d["rel_error_interior"])) for r, d in flagged.items()},
        "per_condition": detail,
    }
    (OUT / "sematech28_verdict.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    with open(OUT / "sematech28_verdict.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["runs", "temperature_set_degC", "sih4_mole_fraction", "total_flow_sccm", "pressure_mTorr"] + [f"rel_error_w{n}" for n in INTERIOR]
                    + ["rel_error_w1", "rel_error_w150"])
        for d in detail:
            wr.writerow(["+".join(map(str, d["runs"])), *d["condition"], *[f"{x:.4f}" for x in d["rel_error_interior"]],
                         f"{d['rel_error_wafer1']:.4f}", "" if d["rel_error_wafer150"] is None else f"{d['rel_error_wafer150']:.4f}"])
    print(json.dumps({k: v for k, v in summary.items() if k != "per_condition"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

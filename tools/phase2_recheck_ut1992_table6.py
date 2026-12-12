"""사후 점검(판정 아님): 정확한 표 VI 값으로 U.T. 판정을 다시 계산하고, 디지타이징 값(그림 9)과 비교한다.

판정(docs/phase2_preregistration_ut1992.md 8절)은 디지타이징 값으로 이미 끝났다. 이 스크립트는 그 판정을 바꾸지 않고,
판정 뒤에 받은 JES 1992 표 VI 의 정확한 값이 같은 결론을 주는지만 본다. 모델은 다시 계산하지 않고 고정 예측 파일을 읽는다.
출력: results/phase2/ut1992_table6_recheck.json
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"


def main():
    fig9 = yaml.safe_load(open(ROOT / "data/datasets/aiche1992_ut_fig9.yaml"))["dataset"]["rows"]
    t6 = yaml.safe_load(open(ROOT / "data/datasets/badgwell1992_jes_table6.yaml"))["dataset"]["rows"]
    pred = list(csv.DictReader(open(OUT / "ut1992_predictions.csv")))
    assert len(fig9) == len(t6) == len(pred) == 16
    pos_fig = np.array([r[0] for r in fig9])
    mean_fig, mn_fig, mx_fig = (np.array([r[i] for r in fig9]) for i in (1, 2, 3))
    wafer = np.array([r[0] for r in t6])
    runs = np.array([r[1:] for r in t6])
    pos_tab = (wafer - 1.0) / 49.0
    mean, mn, mx = runs.mean(axis=1), runs.min(axis=1), runs.max(axis=1)
    nom = np.array([float(r["growth_nominal_A_min"]) for r in pred])
    lo = np.array([float(r["growth_lo95_A_min"]) for r in pred])
    hi = np.array([float(r["growth_hi95_A_min"]) for r in pred])
    ok = np.abs(nom - mean) <= 0.15 * mean + 1.0
    interior = (pos_tab >= 0.1) & (pos_tab <= 0.9)
    band = (hi >= mn - 1.0) & (lo <= mx + 1.0)
    rel = (nom - mean) / mean
    summary = {
        "note": "판정이 아니다. 표 VI 의 정확한 값(3회 평균)으로 같은 기준을 다시 계산한 사후 점검이다.",
        "max_position_difference_digitized_vs_table": float(np.abs(pos_fig - pos_tab).max()),
        "max_abs_difference_mean_digitized_vs_table_A_min": float(np.abs(mean_fig - mean).max()),
        "digitized_markers_inside_table_run_range_pm1p5": bool(np.all((mn_fig >= mn - 1.5) & (mx_fig <= mx + 1.5))),
        "main_pass": bool(np.all(ok)), "n_within_tolerance": int(ok.sum()),
        "interior_pass": bool(np.all(ok[interior])), "n_interior_within_tolerance": int(ok[interior].sum()),
        "n_band_overlap": int(band.sum()),
        "level_bias": float(nom.mean() / mean.mean() - 1.0),
        "level_bias_interior": float(nom[interior].mean() / mean[interior].mean() - 1.0),
        "rel_error_per_position": [float(x) for x in rel],
        "run_to_run_spread_over_mean_per_position": [float(x) for x in (mx - mn) / mean],
        "failed_positions": [float(p) for p in pos_tab[~ok]],
    }
    (OUT / "ut1992_table6_recheck.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("rel_error_per_position", "run_to_run_spread_over_mean_per_position")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

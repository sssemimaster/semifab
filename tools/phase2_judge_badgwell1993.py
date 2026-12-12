"""2단계 판정: 고정 예측(results/phase2/badgwell1993_predictions.csv)과 Badgwell 1993 그림 12 실측 비교.

기준은 docs/phase2_preregistration_badgwell1993.md 3절·7.1절 그대로. 모델은 다시 계산하지 않고 고정 예측 파일만 읽는다.
- 주 기준: 30점 모두 |모델 − 실측|/실측 ≤ 0.15 (모델은 웨이퍼 번호 1 + 149 × 위치에서 보간)
- 끝 웨이퍼(번호 ≤ 6 또는 ≥ 144)는 주 기준에서 빼지 않고 따로도 보고한다 (띠 없음)
- 함께 보고: 공칭 온도 863 K 이상 점만의 통과 여부, 띠 안 비율(7–143 번만, 디지타이징 ±0.2 Å/min 허용),
  주입구 쪽(위치 ≥ 0.55) 기울기 부호, 수준 편향(모델 평균/실측 평균 − 1)
출력: results/phase2/badgwell1993_verdict.json, results/phase2/badgwell1993_verdict.csv
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
TOL = 0.15
DIGITIZING_A_MIN = 0.2
A_MIN_PER_NM_S = 600.0


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1993_fig12.yaml"))["dataset"]
    pred = list(csv.DictReader(open(OUT / "badgwell1993_predictions.csv")))
    w = np.array([float(x["wafer"]) for x in pred])
    col = lambda k: np.array([float(x[k]) for x in pred])  # noqa: E731
    nom, lo, hi = (col(k) * A_MIN_PER_NM_S for k in ("growth_nominal_nm_s", "growth_lo95_nm_s", "growth_hi95_nm_s"))
    temp = col("temperature_nominal_K")
    rows = []
    for pos, g in ds["rows"]:
        wn = 1.0 + 149.0 * pos
        m, l, h, t = (float(np.interp(wn, w, a)) for a in (nom, lo, hi, temp))
        edge = wn <= 6.0 or wn >= 144.0
        overlap = None if edge else bool(g + DIGITIZING_A_MIN >= l and g - DIGITIZING_A_MIN <= h)
        rows.append(dict(pos=pos, wafer=wn, meas=g, model=m, lo95=None if edge else l, hi95=None if edge else h,
                         rel=(m - g) / g, edge=edge, temp_K=t, in_range=bool(t >= 863.0), overlap=overlap))
    rel = np.array([r["rel"] for r in rows])
    meas = np.array([r["meas"] for r in rows])
    model = np.array([r["model"] for r in rows])
    main_pass = bool(np.all(np.abs(rel) <= TOL))
    inr = [r for r in rows if r["in_range"] and not r["edge"]]
    interior = [r for r in rows if not r["edge"]]
    edge = [r for r in rows if r["edge"]]
    hi_pos = [r for r in rows if r["pos"] >= 0.55]
    hp = sorted(hi_pos, key=lambda r: r["pos"])
    slope_meas = float(np.polyfit([r["pos"] for r in hp], [r["meas"] for r in hp], 1)[0])
    slope_model = float(np.polyfit([r["pos"] for r in hp], [r["model"] for r in hp], 1)[0])
    summary = {
        "criterion": f"30점 모두 ±{TOL:.0%}", "n_points": len(rows), "main_pass": main_pass,
        "n_within_tol": int(np.sum(np.abs(rel) <= TOL)), "max_abs_rel": float(np.abs(rel).max()),
        "mean_rel_per_point": float(rel.mean()), "level_bias_mean_model_over_mean_meas": float(model.mean() / meas.mean() - 1),
        "interior_points": {"n": len(interior), "n_within_tol": int(sum(abs(r["rel"]) <= TOL for r in interior)),
                            "max_abs_rel": float(max(abs(r["rel"]) for r in interior)),
                            "band_overlap_fraction": float(np.mean([r["overlap"] for r in interior]))},
        "edge_points": {"n": len(edge), "n_within_tol": int(sum(abs(r["rel"]) <= TOL for r in edge)),
                        "max_abs_rel": float(max((abs(r["rel"]) for r in edge), default=0.0))},
        "in_range_points_ge_863K": {"n": len(inr), "n_within_tol": int(sum(abs(r["rel"]) <= TOL for r in inr)),
                                    "pass": bool(all(abs(r["rel"]) <= TOL for r in inr)),
                                    "max_abs_rel": float(max((abs(r["rel"]) for r in inr), default=0.0))},
        "injector_side_pos_ge_0.55": {"n": len(hp), "slope_meas_A_min_per_unit_pos": slope_meas,
                                      "slope_model_A_min_per_unit_pos": slope_model,
                                      "slope_sign_same": bool(np.sign(slope_meas) == np.sign(slope_model))},
        "digitizing_tolerance_A_min": DIGITIZING_A_MIN,
    }
    (OUT / "badgwell1993_verdict.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    with open(OUT / "badgwell1993_verdict.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["boat_position", "wafer_number", "measured_A_min", "model_A_min", "lo95_A_min", "hi95_A_min", "rel_dev",
                     "edge_wafer", "temperature_nominal_K", "T_ge_863K", "band_overlap"])
        for r in rows:
            wr.writerow([repr(r["pos"]), f"{r['wafer']:.2f}", repr(r["meas"]), f"{r['model']:.4f}",
                         "" if r["lo95"] is None else f"{r['lo95']:.4f}", "" if r["hi95"] is None else f"{r['hi95']:.4f}",
                         f"{r['rel']:.4f}", r["edge"], f"{r['temp_K']:.2f}", r["in_range"], "" if r["overlap"] is None else r["overlap"]])
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

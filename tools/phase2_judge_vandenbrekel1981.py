"""2단계 판정 (8): 고정 예측(results/phase2/vandenbrekel1981_predictions.csv)과 van den Brekel & Bollen 1981 그림 5 비교.
기준은 docs/phase2_preregistration_vandenbrekel1981.md A부 7항·B2 그대로.
- M1: H2 포화 영역(500·750·1000 sccm) 모든 점에서 |모델 − 실측| ≤ 0.15 × 실측 + 0.5 nm/min. α = 0 과 1.504 둘 다 통과해야 통과(더 불리한 쪽). 수렴 안 한 조건은 불통과.
- M2: R_data = 포화 영역 같은 유량 H2/N2 비의 평균. R_model(표면 속도식의 H2 억제 비)이 |R_model / R_data − 1| ≤ 0.25.
보고만: 95 % 띠, 기상 끈·H2 없는 대응·유량 감도, 그림 6 기준 차이.
출력: results/phase2/vandenbrekel1981_verdict.json
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"


def _rows(name):
    return yaml.safe_load(open(ROOT / f"data/datasets/{name}.yaml"))["dataset"]["rows"]


def main():
    h2 = {r[1]: r[2] for r in _rows("vandenbrekel1981_fig5_h2") if r[3] == 1}  # 유량 → 속도
    n2 = {r[1]: r[2] for r in _rows("vandenbrekel1981_fig5_n2") if r[3] == 1}
    pred = list(csv.DictReader(open(OUT / "vandenbrekel1981_predictions.csv")))
    meta = json.load(open(OUT / "vandenbrekel1981_predictions_meta.json"))
    pts = []
    for r in pred:
        q = float(r["flow_sccm"])
        if q not in h2:
            continue
        m = float(r["w0_h2"]) if r["ok"] == "True" and r["w0_h2"] != "" else float("nan")
        g = h2[q]
        lo = float(r["lo95_coarse"]) if r["lo95_coarse"] != "" else float("nan")
        hi = float(r["hi95_coarse"]) if r["hi95_coarse"] != "" else float("nan")
        pts.append({"alpha": r["alpha"], "flow_sccm": q, "data": g, "model": m, "rel": m / g - 1,
                    "tol": 0.15 * g + 0.5, "pass": bool(np.isfinite(m) and abs(m - g) <= 0.15 * g + 0.5),
                    "within15_strict": bool(abs(m / g - 1) <= 0.15), "band95": [lo, hi], "band_covers": bool(lo <= g <= hi),
                    "gas_off": float(r["w0_gasoff_coarse"]), "noh2_same_psih4": float(r["w0_noh2_samepsih4_coarse"])})
    m1 = all(p["pass"] for p in pts) and len(pts) == 6
    ratios = [h2[q] / n2[q] for q in sorted(h2)]
    r_data = float(np.mean(ratios))
    r_model = meta["M2"]["R_model_nominal"]
    m2_rel = r_model / r_data - 1
    m2 = bool(abs(m2_rel) <= 0.25)
    sens = {a: {str(r["flow_sccm"]): float(r["w0_h2"]) for r in pred if r["alpha"] == a and r["flow_sccm"] in ("3000.0", "10000.0")} for a in ("a0", "a1504")}
    fig6_x104 = 13.10  # 그림 6 (0.5 Torr, 1000 sccm, 몰분율 0.104, N2) 읽은 값, nm/min — 보고용
    out = {"M1": {"points": pts, "n_pass": sum(p["pass"] for p in pts), "n": len(pts), "pass": m1},
           "M2": {"R_data": r_data, "ratios": ratios, "R_model": r_model, "R_model_band95": [meta["M2"]["R_model_lo95"], meta["M2"]["R_model_hi95"]],
                  "rel": m2_rel, "window": [0.75 * r_data, 1.25 * r_data], "pass": m2},
           "report": {"mean_rel_model_vs_h2": float(np.mean([p["rel"] for p in pts])),
                      "n_within15_strict": sum(p["within15_strict"] for p in pts),
                      "n_band_covers": sum(p["band_covers"] for p in pts),
                      "flow_sensitivity_3000_10000": sens,
                      "fig6_reference_h2_equiv": fig6_x104 * r_data,
                      "model_h2_over_fig6_h2_equiv_1000sccm": [float(r["w0_h2"]) / (fig6_x104 * r_data) for r in pred if r["flow_sccm"] == "1000.0"],
                      "noh2_same_psih4_over_n2_data": {str(p["flow_sccm"]) + "_" + p["alpha"]: p["noh2_same_psih4"] / n2[p["flow_sccm"]] for p in pts}}}
    out["verdict"] = {"M1": m1, "M2": m2, "overall_pass": bool(m1 and m2)}
    json.dump(out, open(OUT / "vandenbrekel1981_verdict.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"M1": [(p["alpha"], p["flow_sccm"], p["data"], round(p["model"], 2), round(p["rel"], 2), p["pass"]) for p in pts],
                      "M2": out["M2"], "report": out["report"], "verdict": out["verdict"]}, indent=1))


if __name__ == "__main__":
    main()

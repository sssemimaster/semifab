"""2단계 판정 (7): 고정 예측(results/phase2/holleman1993_fig9_predictions.csv)과 Holleman 1993 그림 9 비교.
기준은 docs/phase2_preregistration_holleman1993_fig9.md 4절 그대로.
- M5: 17점 모두 |모델 − 실측| ≤ 0.15 × 실측 + 1 nm/min (모델 = 3000 sccm 값, 수렴 안 한 조건은 불통과)
- M6: 분압 그룹 82·92·103·108 Pa 의 r(15 mm)/r(5 mm), |모델 비/데이터 비 − 1| ≤ 0.25 인 그룹 4개 모두
출력: results/phase2/holleman1993_fig9_verdict.json
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
GROUPS = {82: (82.0, 83.0), 92: (91.5, 93.0), 103: (102.5, 103.5), 108: (108.0, 109.0)}


def main():
    rows = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig9.yaml"))["dataset"]["rows"]
    pred = list(csv.DictReader(open(OUT / "holleman1993_fig9_predictions.csv")))
    model = {(float(r["sih4_Pa"]), int(r["spacing_mm"])): (float(r["w0_flow3000"]) if r["ok_flow3000"] == "True" and r["w0_flow3000"] != "" else float("nan")) for r in pred}
    gasoff = {(float(r["sih4_Pa"]), int(r["spacing_mm"])): float(r["w0_gasoff_flow3000"]) for r in pred}
    pts = []
    for p, _ptot, sp, _a, g in rows:
        m = model[(float(p), int(sp))]
        ok = bool(np.isfinite(m) and abs(m - g) <= 0.15 * g + 1.0)
        pts.append({"sih4_Pa": p, "spacing_mm": sp, "data": g, "model": m, "rel": m / g - 1, "pass": ok,
                    "within15_strict": bool(abs(m / g - 1) <= 0.15)})
    m5 = all(x["pass"] for x in pts)
    m6 = {}
    for k, (lo, hi) in GROUPS.items():
        d = {s: np.mean([r[4] for r in rows if r[2] == s and lo <= r[0] <= hi]) for s in (5, 15)}
        mm = {s: np.mean([model[(float(r[0]), s)] for r in rows if r[2] == s and lo <= r[0] <= hi]) for s in (5, 15)}
        gg = {s: np.mean([gasoff[(float(r[0]), s)] for r in rows if r[2] == s and lo <= r[0] <= hi]) for s in (5, 15)}
        rd, rm = float(d[15] / d[5]), float(mm[15] / mm[5])
        m6[str(k)] = {"ratio_data": rd, "ratio_model": rm, "ratio_gas_off": float(gg[15] / gg[5]), "rel": rm / rd - 1, "pass": bool(abs(rm / rd - 1) <= 0.25)}
    out = {"M5": {"points": pts, "n_pass": sum(x["pass"] for x in pts), "n": len(pts), "pass": m5},
           "M6": {"groups": m6, "pass": all(v["pass"] for v in m6.values())},
           "report": {"n_within15_strict": sum(x["within15_strict"] for x in pts),
                      "mean_rel_all": float(np.mean([x["rel"] for x in pts])),
                      "mean_rel_5mm": float(np.mean([x["rel"] for x in pts if x["spacing_mm"] == 5])),
                      "mean_rel_15mm": float(np.mean([x["rel"] for x in pts if x["spacing_mm"] == 15])),
                      "flow88_over_3000": [float(r["w0_flow88"]) / float(r["w0_flow3000"]) for r in pred]}}
    out["verdict"] = {"M5": m5, "M6": out["M6"]["pass"], "overall_pass": bool(m5 and out["M6"]["pass"])}
    json.dump(out, open(OUT / "holleman1993_fig9_verdict.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"M5": [(x["sih4_Pa"], x["spacing_mm"], x["data"], round(x["model"], 1), round(x["rel"], 2), x["pass"]) for x in pts],
                      "n_pass": out["M5"]["n_pass"], "M6": m6, "report": out["report"], "verdict": out["verdict"]}, indent=1))


if __name__ == "__main__":
    main()

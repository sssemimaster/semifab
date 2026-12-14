"""2단계 판정 (10): 고정 예측(results/phase2/holleman1993_fig10_predictions.csv, 커밋 2818ff9)과 Holleman 1993 그림 10 비교.
기준은 docs/phase2_preregistration_holleman1993_fig10.md 3절 그대로.
- M7: 28점 모두 |모델 − 실측| ≤ 0.15 × 실측 + 1 nm/min (수렴 안 한 조건은 불통과)
- M8: 9개 묶음의 r(15 mm)/r(5 mm), |모델 비/데이터 비 − 1| ≤ 0.25 인 묶음 모두
출력: results/phase2/holleman1993_fig10_verdict.json
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
# (총압 Pa, 분압 하한, 분압 상한)
GROUPS = {"500_22": (500, 22.0, 23.1), "500_29": (500, 28.9, 29.1), "500_36": (500, 35.7, 37.8), "500_47": (500, 47.4, 47.6),
          "200_25": (200, 25.2, 25.4), "200_30": (200, 30.1, 30.5), "200_37": (200, 36.9, 37.3), "200_47": (200, 47.0, 47.3),
          "133_103": (133, 102.8, 103.2)}


def main():
    rows = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig10.yaml"))["dataset"]["rows"]
    pred = list(csv.DictReader(open(OUT / "holleman1993_fig10_predictions.csv")))
    key = lambda r: (float(r["sih4_Pa"]), float(r["total_Pa"]), int(r["spacing_mm"]))  # noqa: E731
    model = {key(r): (float(r["w0"]) if r["ok"] == "True" and r["w0"] != "" else float("nan")) for r in pred}
    P = {key(r): r for r in pred}
    pts = []
    for p, pt, sp, _a, g in rows:
        m = model[(float(p), float(pt), int(sp))]
        pts.append({"sih4_Pa": p, "total_Pa": pt, "spacing_mm": sp, "data": g, "model": m, "rel": m / g - 1,
                    "pass": bool(np.isfinite(m) and abs(m - g) <= 0.15 * g + 1.0), "within15_strict": bool(abs(m / g - 1) <= 0.15)})
    m7 = all(x["pass"] for x in pts)
    m8 = {}
    for name, (ptot, lo, hi) in GROUPS.items():
        sel = lambda s: [r for r in rows if r[1] == ptot and r[2] == s and lo <= r[0] <= hi]  # noqa: E731
        if not sel(5) or not sel(15):
            m8[name] = {"pass": False, "error": "묶음에 한 간격의 점이 없음"}
            continue
        rd = float(np.mean([r[4] for r in sel(15)]) / np.mean([r[4] for r in sel(5)]))
        rm = float(np.mean([model[(float(r[0]), float(ptot), 15)] for r in sel(15)]) / np.mean([model[(float(r[0]), float(ptot), 5)] for r in sel(5)]))
        m8[name] = {"ratio_data": rd, "ratio_model": rm, "rel": rm / rd - 1, "pass": bool(abs(rm / rd - 1) <= 0.25)}
    # 보고만
    slopes = {}
    for ptot in (133, 200, 500):
        for sp in (5, 15):
            sel = [(r[0], r[4], model[(float(r[0]), float(ptot), sp)]) for r in rows if r[1] == ptot and r[2] == sp]
            if len(sel) >= 3 and len({s[0] for s in sel}) >= 3:
                x = np.log([s[0] for s in sel])
                slopes[f"{ptot}_{sp}"] = {"data": float(np.polyfit(x, np.log([s[1] for s in sel]), 1)[0]), "model": float(np.polyfit(x, np.log([s[2] for s in sel]), 1)[0])}
    cover = sum(1 for x in pts if P[(float(x["sih4_Pa"]), float(x["total_Pa"]), int(x["spacing_mm"]))]["lo95_coarse"] != ""
                and float(P[(float(x["sih4_Pa"]), float(x["total_Pa"]), int(x["spacing_mm"]))]["lo95_coarse"]) <= x["data"] <= float(P[(float(x["sih4_Pa"]), float(x["total_Pa"]), int(x["spacing_mm"]))]["hi95_coarse"]))
    sens = {}
    for col in ("w0_sih4_300", "w0_coarse", "w0_lam0", "w0_lam1", "w0_gasoff"):
        q = [float(r[col]) / float(r["w0"]) for r in pred if r[col] != "" and r["w0"] != ""]
        sens[col] = {"min": float(min(q)), "max": float(max(q))}
    out = {"M7": {"points": pts, "n_pass": sum(x["pass"] for x in pts), "n": len(pts), "pass": m7}, "M8": {"groups": m8, "pass": all(v["pass"] for v in m8.values())},
           "report": {"n_within15_strict": sum(x["within15_strict"] for x in pts), "mean_rel_all": float(np.mean([x["rel"] for x in pts])),
                      "mean_rel_5mm": float(np.mean([x["rel"] for x in pts if x["spacing_mm"] == 5])),
                      "mean_rel_15mm": float(np.mean([x["rel"] for x in pts if x["spacing_mm"] == 15])),
                      "loglog_slopes_data_vs_model": slopes, "n_uq_band_covers_data": cover, "sensitivity_ratio_to_primary": sens}}
    out["verdict"] = {"M7": m7, "M8": out["M8"]["pass"], "overall_pass": bool(m7 and out["M8"]["pass"])}
    json.dump(out, open(OUT / "holleman1993_fig10_verdict.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"M7": [(x["sih4_Pa"], x["total_Pa"], x["spacing_mm"], x["data"], round(x["model"], 1), round(x["rel"], 2), x["pass"]) for x in pts],
                      "n_pass": out["M7"]["n_pass"], "M8": m8, "report": out["report"], "verdict": out["verdict"]}, indent=1))


if __name__ == "__main__":
    main()

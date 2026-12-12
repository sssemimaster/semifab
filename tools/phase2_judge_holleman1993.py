"""2단계 판정 (6): 고정 예측(results/phase2/holleman1993_predictions.csv)과 Holleman 1993 그림 7·5 비교.
기준은 docs/phase2_preregistration_holleman1993.md 4절 그대로(M1 수준, M2 기울기, M3 겉보기 에너지, M4 절대 속도).
모델은 다시 계산하지 않는다. 출력: results/phase2/holleman1993_verdict.json
"""
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
R = 8.314462618


def main():
    stats = json.load(open(OUT / "holleman1993_data_stats.json"))
    d7 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig7.yaml"))["dataset"]["rows"]
    d5 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig5_region1.yaml"))["dataset"]["rows"]
    pred = list(csv.DictReader(open(OUT / "holleman1993_predictions.csv")))
    p7 = [r for r in pred if r["figure"] == "fig7"]
    p5 = [r for r in pred if r["figure"] == "fig5"]
    assert len(p7) == len(d7) == 17 and len(p5) == len(d5) == 11
    for r, d in zip(p7, d7):
        assert float(r["temperature_degC"]) == d[0] and float(r["h2_Pa"]) == d[1]
    for r, d in zip(p5, d5):
        assert float(r["sih4_Pa"]) == d[0] and float(r["h2_Pa"]) == d[1]
    out = {"M1": {}, "M2": {}, "M3": {}, "M4": {}, "report": {}}
    m1_ok, m2_ok = [], []
    lnA, invT = [], []
    for T in (625, 650, 675, 700):
        idx = [i for i, d in enumerate(d7) if d[0] == T]
        mod = np.array([float(p7[i]["nominal"]) for i in idx])
        lo = np.array([float(p7[i]["lo95"]) for i in idx])
        hi = np.array([float(p7[i]["hi95"]) for i in idx])
        dat = np.array([d7[i][2] for i in idx])
        ph2 = np.array([d7[i][1] for i in idx])
        s = stats["fig7"][str(T)]
        rho = float(np.exp(np.mean(np.log(mod / dat))))
        lo_b, hi_b = s["level_band"]
        ok1 = lo_b <= rho <= hi_b
        x = np.log(ph2)
        slope = float(np.polyfit(x, np.log(mod), 1)[0])
        ok2 = abs(slope - s["slope"]) <= s["slope_tol"]
        a_m = float(np.exp(np.mean(np.log(mod / ph2))))
        lnA.append(np.log(a_m))
        invT.append(1.0 / (T + 273.15))
        m1_ok.append(ok1)
        m2_ok.append(ok2)
        out["M1"][str(T)] = {"rho": rho, "band": [lo_b, hi_b], "pass": bool(ok1)}
        out["M2"][str(T)] = {"slope_model": slope, "slope_data": s["slope"], "tol": s["slope_tol"], "pass": bool(ok2)}
        out["report"][str(T)] = {
            "point_ratio_model_over_data": [float(v) for v in mod / dat],
            "points_within_15pct": int(np.sum(np.abs(mod / dat - 1) <= 0.15)),
            "band95_covers_data": int(np.sum((lo <= dat) & (dat <= hi))),
        }
    E_m = float(np.polyfit(invT, lnA, 1)[0] * R / 1000.0)
    e = stats["fig7"]["E_app_kJ_mol"]
    ok3 = abs(E_m - e["value"]) <= e["tol"]
    out["M3"] = {"E_model_kJ_mol": E_m, "E_data_kJ_mol": e["value"], "tol": e["tol"], "pass": bool(ok3)}
    m4 = []
    for p, dat in stats["fig5"]["n2_region1_means_nm_min"].items():
        mods = [float(r["nominal"]) for r in p5 if float(r["h2_Pa"]) == 0 and float(r["sih4_Pa"]) == float(p)]
        mod = float(np.mean(mods))
        rel = mod / dat - 1
        m4.append({"sih4_Pa": float(p), "model": mod, "data": dat, "rel": rel, "pass": bool(abs(rel) <= 0.15)})
    out["M4"] = {"points": m4, "n_pass": sum(x["pass"] for x in m4), "n": len(m4), "pass": all(x["pass"] for x in m4)}
    out["report"]["fig5_h2_100Pa"] = [
        {"sih4_Pa": float(r["sih4_Pa"]), "model": float(r["nominal"]), "data": d[2], "rel": float(r["nominal"]) / d[2] - 1}
        for r, d in zip(p5, d5) if d[1] == 100]
    out["report"]["T_sensitivity_note"] = "T∓3 K 값은 predictions.csv 의 T_minus3K·T_plus3K 열"
    s_ratio = [float(r["T_plus3K"]) / float(r["T_minus3K"]) for r in p7]
    out["report"]["fig7_T_plus3_over_minus3_range"] = [min(s_ratio), max(s_ratio)]
    out["verdict"] = {"M1": all(m1_ok), "M2": all(m2_ok), "M3": bool(ok3), "M4": out["M4"]["pass"]}
    out["verdict"]["overall_pass"] = all(out["verdict"].values())
    json.dump(out, open(OUT / "holleman1993_verdict.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

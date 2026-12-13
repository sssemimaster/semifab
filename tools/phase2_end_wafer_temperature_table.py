"""끝 웨이퍼 모양 오차를 온도 입력 이동(K)으로 환산한 표 (설명용, 자료 spent). 입력: 기존 판정 CSV 와 end_wafer_convergence/tshift_*.json.
기울기 s = d ln R/dT 는 Badgwell 공칭의 ±5 K 이동에서 웨이퍼 1·146·150 값을 쓰고, U.T.·SEMATECH 에도 같은 값을 쓴다(근사)."""
import csv
import json
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1] / "results" / "phase2"
E = R / "end_wafer_convergence"


def slope(w):
    a, b = json.load(open(E / "tshift_-5K.json"))["wafer_A_min"], json.load(open(E / "tshift_+5K.json"))["wafer_A_min"]
    return float(np.log(b[str(w)] / a[str(w)]) / 10.0)


def inv(q_all, idx, s):
    q = np.asarray(q_all, float)
    g = float(np.exp(np.mean(np.log(q))))
    e = q[idx] / g - 1
    return float(e), float(-np.log1p(e) / s)


out = {"slope_per_K": {w: round(slope(w), 4) for w in (1, 5, 10, 75, 146, 150)}}
rows = list(csv.DictReader(open(R / "badgwell1993_verdict.csv")))
q = [float(r["model_A_min"]) / float(r["measured_A_min"]) for r in rows]
out["badgwell_w1.15"] = dict(zip(("shape_err", "dT_K"), inv(q, 0, slope(1))))
out["badgwell_w146"] = dict(zip(("shape_err", "dT_K"), inv(q, -1, slope(146))))
rows = list(csv.DictReader(open(R / "ut1992_verdict.csv")))
q = [float(r["model_nominal"]) / float(r["measured_mean"]) for r in rows]
out["ut_first"] = dict(zip(("shape_err", "dT_K"), inv(q, 0, slope(1))))
out["ut_last"] = dict(zip(("shape_err", "dT_K"), inv(q, -1, slope(150))))
rows = list(csv.DictReader(open(R / "sematech28_verdict.csv")))
d1, d150 = [], []
for r in rows:
    ks = [k for k in r if k.startswith("rel_error_w") and r[k] != ""]
    q = [1 + float(r[k]) for k in ks]
    d1.append(inv(q, ks.index("rel_error_w1"), slope(1))[1])
    if "rel_error_w150" in ks:
        d150.append(inv(q, ks.index("rel_error_w150"), slope(150))[1])
for name, v in (("sematech_w1", d1), ("sematech_w150", d150)):
    out[name] = {"n": len(v), "dT_K_median": float(np.median(v)), "dT_K_min": float(min(v)), "dT_K_max": float(max(v))}
(R / "end_wafer_temperature_inverse.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

"""경쟁 흡착형 H2 억제의 사후 점검 (소진 자료, 비블라인드, 판정 아님).

1) SEMATECH 28런(26조건): 엔진 오차(표면 H2 억제가 비율형)가 '엔진 비율형 억제 대 경쟁형 억제'의 차이로 설명되는 방향·크기인지.
   L_pred = ln(R_engine / R_comp), R_engine = 엔진 표면 속도식(H2 있음/없음, 입구 조성), R_comp = 1/(1 + c p_H2/(1 + b p_SiH4)).
   L_obs  = ln(1 + 평균 상대 오차(웨이퍼 13–138)).
2) Weerts 박사논문 3.6절 912 K 공급 H2 비 0.5 → 1.25: 엔진 표면식 대 경쟁형의 속도 감소 배수(실험 약 1.15–1.25).
c, b 는 results/phase2/h2_competitive_form_diagnostic.json (소진 자료 19점에 맞춘 값)을 그대로 쓴다.
실행: PYTHONPATH=src python3 tools/phase2_h2_competitive_posthoc.py
"""
import csv
import json
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
RGAS = 8.314462618
BASE = gk.weerts_full()
D = json.loads((ROOT / "results" / "phase2" / "h2_competitive_form_diagnostic.json").read_text(encoding="utf-8"))
C_, B_ = D["all_points"]["comp"]["params"]


def r_comp(pS, pH):
    return 1.0 / (1.0 + C_ * pH / (1.0 + B_ * pS))


def r_engine(T, pS, pH):
    def g(ph):
        C = np.array([pS, 0, 0, 0, 0, ph]) / (RGAS * T)
        return gk.surface_rates(T, C, BASE).si_growth
    return g(pH) / g(0.0)


rows = list(csv.DictReader(open(ROOT / "results" / "phase2" / "sematech28_verdict.csv", encoding="utf-8")))
cols = ["rel_error_w13", "rel_error_w26", "rel_error_w51", "rel_error_w76", "rel_error_w101", "rel_error_w126", "rel_error_w138"]
res = []
for r in rows:
    Tset = float(r["temperature_set_degC"]) + 273.15
    P = float(r["pressure_mTorr"]) * 133.322368 / 1000.0
    x = float(r["sih4_mole_fraction"])
    pS, pH = x * P, (1 - x) * P
    err = float(np.mean([float(r[c]) for c in cols]))
    L_obs = float(np.log(1 + err))
    L_pred = float(np.log(r_engine(Tset, pS, pH) / r_comp(pS, pH)))
    res.append({"runs": r["runs"], "x_sih4": x, "p_sih4_Pa": pS, "p_h2_Pa": pH, "T_K": Tset, "rel_error": err, "L_obs": L_obs, "L_pred": L_pred})
Lo = np.array([q["L_obs"] for q in res])
Lp = np.array([q["L_pred"] for q in res])
Hf = np.array([1 - q["x_sih4"] for q in res])
slope, icpt = np.polyfit(Lp, Lo, 1)
out = {
    "sematech": {
        "n_conditions": len(res),
        "pearson_Lobs_Lpred": float(np.corrcoef(Lo, Lp)[0, 1]),
        "pearson_Lobs_h2_fraction": float(np.corrcoef(Lo, Hf)[0, 1]),
        "slope_Lobs_on_Lpred": float(slope),
        "intercept": float(icpt),
        "pure_silane_mean_error": float(np.mean([q["rel_error"] for q in res if q["x_sih4"] == 1.0])),
        "conditions": res,
    }
}
# Weerts 3.6 절: 이전 점검(phase2_check_kh_candidate.py)과 같은 입력(ptot, p_SiH4)
T = 912.0
w = []
for ptot, psi in ((25.0, 25 * 2.6 / 6.3), (50.0, 50 * 2.6 / 6.3)):
    eng = r_engine(T, psi, 0.5 * psi) / r_engine(T, psi, 1.25 * psi)
    comp = r_comp(psi, 0.5 * psi) / r_comp(psi, 1.25 * psi)
    w.append({"p_tot_Pa": ptot, "p_sih4_Pa": psi, "factor_engine_surface": float(eng), "factor_competitive": float(comp)})
out["weerts_912K"] = {"experiment_factor_range": [1.15, 1.25], "cases": w}
(ROOT / "results" / "phase2" / "h2_competitive_posthoc.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: (v if k != "sematech" else {kk: vv for kk, vv in v.items() if kk != "conditions"}) for k, v in out.items()}, ensure_ascii=False))

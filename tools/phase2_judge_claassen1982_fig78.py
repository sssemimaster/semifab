"""2단계 판정 (10): Claassen 1982 그림 7·8 겉보기 활성화 에너지. 규칙: docs/phase2_preregistration_claassen1982_fig78.md B부 (바꾸지 않는다).
출력: results/phase2/claassen1982_fig78_verdict.json
"""
import csv
import json
from pathlib import Path

import numpy as np

from semifab.data import load_datasets
from semifab.splits import rows_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
R = 8.314462618e-3  # kJ/(mol K)
TOL = 20.0  # kJ/mol


def ea(t_c, g):
    x = 1.0 / (np.asarray(t_c, float) + 273.15)
    slope = np.polyfit(x, np.log(np.asarray(g, float)), 1)[0]
    return float(-slope * R)


def main():
    ds = {d.id: d for d in load_datasets()}
    pred = {(int(r["fig"]), int(r["point"])): r for r in csv.DictReader(open(OUT / "claassen1982_fig78_predictions.csv"))}
    curves = []
    for fig, name in ((7, "claassen1982_fig7_h2"), (8, "claassen1982_fig8_n2")):
        d = ds[name]
        pts, pr, tc, g = d.column("point"), d.column("sih4_pressure"), d.column("temperature"), d.column("growth_rate")
        hold = {int(r[0]) for r in rows_for(name, "validation_holdout")}
        by = {}
        for p, a, t, gg in zip(pts, pr, tc, g):
            by.setdefault(a, []).append((int(p), t, gg))
        for a, lst in sorted(by.items()):
            judged = all(p in hold for p, _, _ in lst) and len(lst) >= 3
            t = [x[1] for x in lst]
            data = [x[2] for x in lst]
            e_d = ea(t, data)
            res = {"fig": fig, "carrier": "H2" if fig == 7 else "N2", "sih4_pressure_Pa": a, "n_points": len(lst), "judged": judged, "Ea_data_kJ_mol": e_d}
            for m in ("base", "cand"):
                per_alpha = {}
                for ak in ("a0", "a1504"):
                    mod = [float(pred[(fig, p)][f"w0_{m}_{ak}"]) for p, _, _ in lst]
                    per_alpha[ak] = {"Ea_model": ea(t, mod), "level_ratio_625": next((mod[i] / data[i] for i, x in enumerate(t) if x == 625), None)}
                worst = max(abs(v["Ea_model"] - e_d) for v in per_alpha.values())
                res[m] = {"per_alpha": per_alpha, "worst_abs_diff_kJ_mol": worst, "pass": bool(worst <= TOL)}
            curves.append(res)
    judged = [c for c in curves if c["judged"]]
    h2 = [c for c in judged if c["carrier"] == "H2"]
    verdict = {"rule": f"|Ea_model − Ea_data| ≤ {TOL} kJ/mol, 두 α 중 나쁜 쪽", "curves": curves,
               "n_judged": len(judged), "base_pass": sum(c["base"]["pass"] for c in judged), "cand_pass": sum(c["cand"]["pass"] for c in judged),
               "h2_curves": len(h2), "h2_base_pass": sum(c["base"]["pass"] for c in h2), "h2_cand_pass": sum(c["cand"]["pass"] for c in h2)}
    lost = [c["sih4_pressure_Pa"] for c in judged if c["base"]["pass"] and not c["cand"]["pass"]]
    verdict["cand_lost_vs_base"] = lost
    verdict["cand_supported"] = bool(len(h2) > 0 and all(c["cand"]["pass"] for c in h2) and not lost)
    (OUT / "claassen1982_fig78_verdict.json").write_text(json.dumps(verdict, indent=2, ensure_ascii=False))
    for c in curves:
        print(f"{c['carrier']} {c['sih4_pressure_Pa']:5.2f} Pa 점 {c['n_points']} {'판정' if c['judged'] else '보고'}: Ea 자료 {c['Ea_data_kJ_mol']:.0f} | 기본 {c['base']['per_alpha']['a0']['Ea_model']:.0f}"
              f" ({'통과' if c['base']['pass'] else '실패'}) | 후보 {c['cand']['per_alpha']['a0']['Ea_model']:.0f} ({'통과' if c['cand']['pass'] else '실패'})"
              f" | 625 °C 수준비 기본 {c['base']['per_alpha']['a0']['level_ratio_625']:.2f} 후보 {c['cand']['per_alpha']['a0']['level_ratio_625']:.2f}")
    print(f"판정 곡선 {verdict['n_judged']}: 기본 {verdict['base_pass']} 통과, 후보 {verdict['cand_pass']} 통과; H2 곡선 {verdict['h2_curves']} 중 기본 {verdict['h2_base_pass']}, 후보 {verdict['h2_cand_pass']}; 후보 지지 {verdict['cand_supported']}")


if __name__ == "__main__":
    main()

"""S1·S2 판정(사전 등록 docs/phase2_preregistration_c1_surface_checks.md §B). 예측은 results/phase2/c1_surface_checks_predictions.json (커밋 후 계산).
S2 의 R 은 f 에 대해 단조 감소라 그림 3 의 점(f ≤ 0.54)에서 가장 불리한 값은 예측 파일의 f=0.55 값이다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
pred = json.loads((ROOT / "results/phase2/c1_surface_checks_predictions.json").read_text(encoding="utf-8"))
out = {"rules": {"S1": "R10_center >= 0.5", "S2": "R(f=0.55) >= 0.8 (단조 감소라 모든 점을 덮는다)"}, "verdict": {}}
for n in ("base", "claassen", "center", "c1"):
    s1 = pred[n]["S1_R10_center"]
    s2 = pred[n]["S2_R_by_f"]["0.55"]
    out["verdict"][n] = {"S1_R10": round(s1, 3), "S1_pass": s1 >= 0.5, "S2_R_f055": round(s2, 3), "S2_pass": s2 >= 0.8,
                         "S1_scan_min": round(min(pred[n]["S1_R10_scan"].values()), 3)}
out["S3_report_only"] = {n: {"Ea_600_625": round(pred[n]["S3_Ea_kJ_by_pair"]["600-625C"]), "Ea_775_800": round(pred[n]["S3_Ea_kJ_by_pair"]["775-800C"])} for n in ("base", "claassen", "center", "c1")}
out["S3_paper"] = {"high_T_kJ_mol": "42±8 (10±2 kcal/mol)", "low_T_kJ_mol": "약 167 (약 40 kcal/mol)"}
out["data_S2"] = {"R_data": [1.0, 1.05, 1.01, 1.01], "f": [0.0, 0.10, 0.19, 0.54], "reading_error": "세로 약 ±2 %"}
(ROOT / "results/phase2/c1_surface_checks_verdict.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

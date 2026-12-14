"""끝 웨이퍼 오차 점검(docs/phase2_consensus_reference.md 9절)의 저장된 결과가 문서의 수치와 맞는지 확인한다."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "phase2"


def _load(n):
    return json.loads((R / "end_wafer_convergence" / n).read_text())


def test_end_wafer_values_are_grid_converged_at_judge_grid():
    a, b, c = (_load(f"nz{n}_nr8.json")["wafer_A_min"] for n in (150, 300, 600))
    assert abs(a["1"] / c["1"] - 1) < 0.01
    assert abs(a["150"] / c["150"] - 1) < 0.02
    assert abs(b["1"] / c["1"] - 1) < 0.005


def test_temperature_slope_and_required_shift():
    t = json.loads((R / "end_wafer_temperature_inverse.json").read_text())
    assert all(0.024 <= v <= 0.030 for v in t["slope_per_K"].values())
    assert 12.0 < t["badgwell_w1.15"]["dT_K"] < 16.0
    assert 3.0 < t["badgwell_w146"]["dT_K"] < 6.0

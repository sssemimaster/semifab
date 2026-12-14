"""교차 출처 재적합 결과(소진 자료, 판정 아님)가 문서의 숫자와 같은지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/cross_source_refit.json").read_text())


def test_target_counts():
    assert R["n_targets"] == {"claassen": 19, "holleman": 12, "vdbrekel": 3, "weerts": 2}


def test_full_fit_m2_far_better_than_m1():
    assert R["full_fit"]["M2"]["cost"] < 0.05 < 1.0 < R["full_fit"]["M1"]["cost"]
    assert R["full_fit"]["M1"]["params"]["at_bound"]


def test_cross_source_pattern():
    c = R["cross"]
    for held in ("claassen", "vdbrekel"):
        assert c[held]["M2"]["held_out"]["median_abs_ln"] < 0.2 < 1.0 < c[held]["M0"]["median_abs_ln"]
    # Weerts 3.6 절 H2 효과는 M2 가 잃는다(기본이 더 좋다)
    assert c["weerts"]["M2"]["held_out"]["median_abs_ln"] > c["weerts"]["M0"]["median_abs_ln"]
    assert abs(R["full_fit"]["M2"]["params"]["E5_kJ"] - 159) < 3

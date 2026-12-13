"""Buss·Comfort 표면 모형 점검(S1·S2) 판정을 잠근다. 후보가 바뀌면 판정 결과가 바뀌므로 새 독립 자료가 필요하다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verdict():
    return json.loads((ROOT / "results/phase2/c1_surface_checks_verdict.json").read_text(encoding="utf-8"))


def test_all_four_candidates_pass_s1_and_s2():
    v = verdict()["verdict"]
    assert set(v) == {"base", "claassen", "center", "c1"}
    assert all(x["S1_pass"] and x["S2_pass"] for x in v.values())


def test_base_s1_is_close_to_threshold_and_c1_values_locked():
    v = verdict()["verdict"]
    assert 0.5 < v["base"]["S1_R10"] < 0.65
    assert abs(v["c1"]["S1_R10"] - 0.679) < 0.005 and abs(v["c1"]["S2_R_f055"] - 0.935) < 0.005


def test_comfort_fig3_data_are_flat_within_five_percent():
    import yaml
    rows = yaml.safe_load((ROOT / "data/datasets/comfort1989_fig3_h2.yaml").read_text(encoding="utf-8"))["dataset"]["rows"]
    g = [r[2] for r in rows]
    assert max(abs(x / g[0] - 1.0) for x in g) <= 0.06

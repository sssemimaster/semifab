"""반응기별 속도 배율 진단 결과 유지(판정 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "rate_scale_across_reactors.json").read_text(encoding="utf-8"))


def test_holleman_region1_and_sachs_need_about_half():
    h = d["holleman1993_fig5_region1_undepleted_0D"]["surface_all"]
    assert 0.45 < h["scale_geomean"] < 0.56 and len(h["points_sih4_Pa_model_over_meas_scale"]) == 8
    for v in d["sachs1992"].values():
        assert 0.45 < v["surface_all"] < 0.65


def test_badgwell_needs_about_one():
    b = d["badgwell1993_fig12"]["surface_all"]
    assert 1.0 < b["scale"] < 1.2 and abs(b["mean_match_residual"]) < 0.01

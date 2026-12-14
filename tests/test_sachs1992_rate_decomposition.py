"""Sachs 1992 속도 수준 진단 결과 유지(판정 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "sachs1992_rate_decomposition.json").read_text(encoding="utf-8"))


def test_four_runs_and_scale_range():
    assert len(d) == 4
    for name, v in d.items():
        s = v["scale_to_match_mean_diagnostic"]
        assert 0.3 < s["A13"]["scale"] < 0.45, name
        assert 0.45 < s["surface_all"]["scale"] < 0.65, name
        assert s["surface_all"]["shape_rel_err_max_abs"] < 0.09, name


def test_matched_depletion_consistent_with_data_mass_balance():
    for name, v in d.items():
        conv_data = v["wafer_si_consumption_sccm_from_data"] / v["feed_sccm"]
        out = v["scale_to_match_mean_diagnostic"]["surface_all"]["outlet_SiH4_sccm"]
        conv_model = 1.0 - out / v["feed_sccm"]
        assert conv_data < conv_model < conv_data + 0.12, name  # 벽 증착 몫까지 포함해 웨이퍼 소비보다 조금 크다

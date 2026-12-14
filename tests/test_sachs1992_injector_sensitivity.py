"""Sachs 주입구 해석 민감도 진단 결과 유지(판정 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "sachs1992_injector_sensitivity.json").read_text(encoding="utf-8"))


def test_scan_barely_changes_scale_spread():
    assert set(d) == {"0.0", "0.1", "0.2", "0.3", "0.5"}
    for v in d.values():
        assert 1.15 < v["scale_spread_max_over_min"] < 1.25
    assert d["0.0"]["scale_spread_max_over_min"] - d["0.5"]["scale_spread_max_over_min"] < 0.05

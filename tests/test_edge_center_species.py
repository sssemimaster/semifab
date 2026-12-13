"""가장자리·중심 종류별 분해 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results" / "phase2"


def test_engine_edge_and_center_composition_nearly_equal_at_300_sccm():
    d = json.loads((RES / "edge_center_species.json").read_text(encoding="utf-8"))["rows"]
    for k in ("기본 F300", "V1 F300"):
        assert 0.9 < d[k]["ratio"] < 1.2
    b = d["기본 F300"]
    assert b["growth_edge_nm_min"]["Si2H6"] > 3 * b["growth_edge_nm_min"]["SiH4"]
    assert abs(b["mole_fraction_edge"]["Si2H6"] / b["mole_fraction_center"]["Si2H6"] - 1) < 0.15

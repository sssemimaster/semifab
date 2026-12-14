"""ΔT 오프셋 결과(소진 자료 보고)가 문서와 같은지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/dT_offset_m0_m2.json").read_text())


def test_values_and_reading():
    assert 20 < R["M0"]["sematech"]["dT_star"] < 30 and R["M0"]["sematech"]["warn_gt20K"]
    assert -20 < R["M0"]["sachs"]["dT_star"] < -13 and not R["M0"]["sachs"]["warn_gt20K"]
    assert abs(R["M2"]["sematech"]["dT_star"] + 4.9) < 0.3 and R["M2"]["sematech"]["matches_measured_5K"]
    assert R["M2"]["sachs"]["dT_star"] < -30 and R["M2"]["sachs"]["warn_gt20K"]
    assert not R["M0"]["explained_together"] and not R["M2"]["explained_together"]

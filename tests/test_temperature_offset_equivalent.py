"""웨이퍼 온도 차이 환산 진단 결과 유지(판정 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "temperature_offset_equivalent.json").read_text(encoding="utf-8"))


def test_sachs_offsets_cluster():
    v = [x["dT_K"] for x in d["sachs1992"].values()]
    assert len(v) == 4 and all(-20 < t < -10 for t in v) and max(v) - min(v) < 6


def test_holleman_offset_larger():
    h = d["holleman1993_fig5_region1"]
    assert -40 < h["dT_mean_K"] < -25 and len(h["points_sih4_Pa_dT_K"]) == 8

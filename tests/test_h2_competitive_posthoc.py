"""경쟁형 H2 억제 사후 점검 결과(소진 자료, 비블라인드)가 문서 숫자와 맞는지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "h2_competitive_posthoc.json").read_text(encoding="utf-8"))


def test_sematech_pattern():
    s = R["sematech"]
    assert s["n_conditions"] == 26
    assert s["pearson_Lobs_Lpred"] > 0.9
    assert 0.4 < s["slope_Lobs_on_Lpred"] < 0.7
    assert abs(s["intercept"] - s["pure_silane_mean_error"]) < 0.05


def test_weerts_not_reproduced():
    for c in R["weerts_912K"]["cases"]:
        assert 1.2 < c["factor_engine_surface"] < 1.3
        assert c["factor_competitive"] < 1.06

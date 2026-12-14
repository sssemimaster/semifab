"""동결 후보 M2 의 반응기 일관성 결과(소진 자료 보고)가 문서의 숫자와 같은지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/reactor_consistency_m2.json").read_text())


def test_sematech_improves_sachs_worsens():
    s0, s2 = R["sematech"]["M0"], R["sematech"]["M2"]
    assert (s0["within_15pct"], s2["within_15pct"], s2["n_points"]) == (13, 83, 182)
    assert s0["median_signed"] < -0.25 and abs(s2["median_signed"]) < 0.15
    a0, a2 = R["sachs"]["M0"], R["sachs"]["M2"]
    assert a0["within_15pct"] == a2["within_15pct"] == 0
    assert a2["median_signed"] > a0["median_signed"] + 0.4
    assert all(v > 1.7 for v in a2["mean_ratio_by_run"].values())


def test_rule_label_is_artifact_of_tie():
    assert R["name"] == "반응기 일관성 지지"  # 사전 등록 규칙의 형식적 결과(문서 2절: Sachs 0/44 동률 때문)

"""M2 항 분해 결과(소진 자료 보고)가 문서와 같은지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/m2_ablation.json").read_text())


def test_counts_and_roles():
    s = {c: R["sematech"][c] for c in ("M0", "k5only", "H2only", "M2")}
    assert [s[c]["within_15pct"] for c in ("M0", "k5only", "H2only", "M2")] == [13, 0, 30, 83]
    assert abs(s["H2only"]["beta_T_x_F_P"][1] - s["M2"]["beta_T_x_F_P"][1]) < 0.02 < 0.2 < s["M0"]["beta_T_x_F_P"][1]
    k = R["sachs"]["k5only"]
    assert abs(k["median_signed"]) < 0.1 and all(0.9 < v < 1.1 for v in k["mean_ratio_by_run"].values())
    assert all(v > 1.7 for v in R["sachs"]["H2only"]["mean_ratio_by_run"].values())


def test_interaction_larger_than_sum():
    s = R["sematech"]
    gain = lambda c: s[c]["within_15pct"] - s["M0"]["within_15pct"]  # noqa: E731
    assert gain("M2") > gain("H2only") + gain("k5only") + 40

"""Holleman 1993 그림 11(He) 판정(docs/phase2_preregistration_holleman1993_fig11.md 5절) 결과 고정."""
import json
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results" / "phase2" / "holleman1993_fig11_verdict.json"


def _r():
    return json.loads(RES.read_text(encoding="utf-8"))


def test_verdict_is_fail_with_recorded_counts():
    r = _r()
    assert r["verdict"]["overall_pass"] is False
    assert r["M9"]["n"] == 13 and r["M9"]["n_pass"] == 5
    assert sum(g["pass"] for g in r["M10"]["groups"].values()) == 3


def test_data_rise_steeply_while_model_flat():
    sl = _r()["report"]["loglog_slopes_data_vs_model"]
    assert all(0.0 < v["model"] < 0.3 and v["data"] > 0.9 for v in sl.values())


def test_he_lowers_rate_vs_n2_in_data_but_barely_in_model():
    rows = _r()["report"]["he_vs_n2_at_500Pa"]
    assert all(x["ratio_he_over_n2_data"] < 0.8 for x in rows)
    assert all(0.9 < x["ratio_he_over_n2_model"] < 1.0 for x in rows)

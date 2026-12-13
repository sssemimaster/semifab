"""Holleman 1993 그림 10 판정(docs/phase2_preregistration_holleman1993_fig10.md 5절) 결과 고정."""
import json
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results" / "phase2" / "holleman1993_fig10_verdict.json"


def test_verdict_is_fail_with_recorded_counts():
    r = json.loads(RES.read_text(encoding="utf-8"))
    assert r["verdict"]["overall_pass"] is False
    assert r["M7"]["n"] == 28 and r["M7"]["n_pass"] == 11
    assert sum(g["pass"] for g in r["M8"]["groups"].values()) == 6


def test_model_is_flat_in_sih4_pressure_while_data_rise_steeply():
    sl = json.loads(RES.read_text(encoding="utf-8"))["report"]["loglog_slopes_data_vs_model"]
    assert all(0.0 < v["model"] < 0.3 for v in sl.values())
    assert all(v["data"] > 0.6 for v in sl.values())


def test_low_pressure_end_agrees():
    pts = json.loads(RES.read_text(encoding="utf-8"))["M7"]["points"]
    low = [p for p in pts if p["sih4_Pa"] < 24 and p["total_Pa"] == 500]
    assert low and all(abs(p["rel"]) <= 0.2 for p in low)

"""Sachs 1992 판정 결과 유지(규칙은 docs/phase2_preregistration_sachs1992.md 4절)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "sachs1992_verdict.json").read_text(encoding="utf-8"))


def test_decision_candidates_fail_zero_of_44():
    for c in ("base", "claassen", "center", "c1"):
        v = d["main"][c]
        assert v["n"] == 44 and v["need"] == 30 and v["passed"] == 0 and not v["verdict_pass"], c


def test_base_overpredicts_everywhere():
    assert 0.15 < d["main"]["base"]["min"] and d["main"]["base"]["max"] < 0.50

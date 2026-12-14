"""Sachs 1992 실험 하나 빼기(온도 차이 변형) 결과 유지."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "sachs1992_loo_temperature.json").read_text(encoding="utf-8"))


def test_pass_44_of_44_with_tight_dT():
    assert d["n"] == 44 and d["need"] == 30 and d["passed"] == 44 and d["verdict_pass"]
    assert d["generated_from_commit"].startswith("9edc40c")
    dts = [f["dT_K"] for f in d["folds"]]
    assert max(dts) - min(dts) < 2.5 and all(-19 < t < -14 for t in dts)


def test_fig5_marginal():
    f5 = [f for f in d["folds"] if f["held_out"] == "fig5_exp1"][0]
    assert -0.15 < min(f5["rel_errors"]) < -0.13

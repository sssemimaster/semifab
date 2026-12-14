"""Sachs 1992 실험 하나 빼기 시험 결과 유지(규칙은 docs/phase2_preregistration_sachs1992_loo.md)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "sachs1992_loo.json").read_text(encoding="utf-8"))


def test_primary_pass_43_of_44():
    p = d["primary"]
    assert p["n"] == 44 and p["need"] == 30 and p["passed"] == 43 and p["verdict_pass"]
    assert d["generated_from_commit"].startswith("f0b7c6b")


def test_worst_fold_is_fig5():
    worst = min(d["primary"]["folds"], key=lambda f: min(f["rel_errors"]))
    assert worst["held_out"] == "fig5_exp1"

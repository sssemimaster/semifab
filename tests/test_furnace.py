"""3단계 시험 A–D (docs/phase3_preregistration.md 6절). 시험 본문은 tools/phase3_judge.py."""

import importlib.util
import json
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phase3_judge", ROOT / "tools/phase3_judge.py")
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)

IDS = ["A1", "A2", "A3", "A4", "B1", "B2", "C1", "C2", "C3", "C4", "C5", "C6", "C7a", "C7b", "C7c", "D1", "D2"]


@lru_cache(maxsize=None)
def verdict():
    return judge.run_all()


@pytest.mark.parametrize("name", IDS)
def test_judgment(name):
    result = verdict()["tests"][name]
    assert result["passed"], result


def test_saved_verdict_matches():
    saved = json.loads((ROOT / "results/phase3/verdict.json").read_text(encoding="utf-8"))
    assert saved["notice"] == judge.NOTICE
    assert {k: v["passed"] for k, v in saved["tests"].items()} == {k: v["passed"] for k, v in verdict()["tests"].items()}

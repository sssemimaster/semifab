"""4A 시험 (docs/phase4a_preregistration.md 6절). 시험 본문은 tools/phase4a_judge.py.

R1 은 기존 3·3b 시험이 그대로 도는 것으로, R2 는 과거 커밋이 필요해 저장된 판정(verdict.json)으로 확인한다.
"""

import importlib.util
import json
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phase4a_judge", ROOT / "tools/phase4a_judge.py")
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)

IDS = ["A1", "A2", "A3", "A4", "B0", "B1", "B2", "T1", "D1", "D2"]


@lru_cache(maxsize=None)
def verdict():
    return judge.run_all(with_regression=False)


@pytest.mark.parametrize("name", IDS)
def test_judgment(name):
    result = verdict()["tests"][name]
    assert result["passed"], result


def test_saved_verdict_matches():
    saved = json.loads((ROOT / "results/phase4a/verdict.json").read_text(encoding="utf-8"))
    assert saved["passed"]
    assert set(saved["tests"]) == set(IDS) | {"R1", "R2"}
    assert {k: saved["tests"][k]["passed"] for k in IDS} == {k: verdict()["tests"][k]["passed"] for k in IDS}
    assert saved["notice"] == verdict()["notice"]

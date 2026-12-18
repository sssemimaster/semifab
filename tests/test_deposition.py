"""4B 시험 (docs/phase4b_preregistration.md 3절). 시험 본문은 tools/phase4b_judge.py.

A4 는 사전 등록 기준(1 %)에서 실패했고 기준을 바꾸지 않았으므로, 여기서도 실패로 확인한다(docs/phase4b_results.md).
R1 은 기존 3·3b·4A 시험이 그대로 도는 것으로 확인한다.
"""

import importlib.util
import json
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phase4b_judge", ROOT / "tools/phase4b_judge.py")
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)

RECORDED_FAILURES = {"A4"}


@lru_cache(maxsize=None)
def saved():
    return json.loads((ROOT / "results/phase4b/verdict.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def result(name):
    return judge.TESTS[name]()


@pytest.mark.parametrize("name", list(judge.TESTS))
def test_judgment(name):
    got = result(name)
    assert got["passed"] == (name not in RECORDED_FAILURES), got
    assert saved()["tests"][name]["passed"] == got["passed"]


def test_saved_verdict():
    assert set(saved()["tests"]) == set(judge.TESTS) | {"R1"}
    assert {k for k, v in saved()["tests"].items() if not v["passed"]} == RECORDED_FAILURES
    assert not saved()["passed"]

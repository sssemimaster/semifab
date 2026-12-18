"""4B 시험 (docs/phase4b_preregistration.md 3절). 시험 본문은 tools/phase4b_judge.py.

지금 코드는 "수정 후"(묶음 0.2 K · 0.2 Pa)라서 verdict_after_fix.json 과 맞춘다.
원 판정(verdict.json, A4 실패)은 기록으로 남아 있어야 한다(docs/phase4b_results.md).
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



def load(name):
    return json.loads((ROOT / "results/phase4b" / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def result(name):
    return judge.TESTS[name]()


@pytest.mark.parametrize("name", list(judge.TESTS))
def test_after_fix(name):
    got = result(name)
    assert got["passed"], got
    assert load("verdict_after_fix.json")["tests"][name]["passed"]


def test_original_failure_is_kept():
    original = load("verdict.json")
    assert not original["passed"]
    assert {k for k, v in original["tests"].items() if not v["passed"]} == {"A4"}

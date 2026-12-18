"""4C 화면(DOM) 시험 일부: 헤드리스 크롬 + 로컬 브리지. Playwright 나 크롬이 없으면 건너뛴다.
전체 판정(A1–A11, D1, R1)은 tools/phase4c_judge.py 로 돈다."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402


@pytest.fixture(scope="module")
def rig():
    try:
        r = J.Rig("bridge")
    except Exception as exc:  # 브라우저를 못 띄움
        pytest.skip(f"브라우저를 띄울 수 없음: {exc}")
    yield r
    r.close()


@pytest.mark.parametrize("name", ["a1", "a2", "a9", "a11"])
def test_dom_judgments(rig, name):
    r = getattr(J, name)(rig)
    assert r["passed"], r["failures"]

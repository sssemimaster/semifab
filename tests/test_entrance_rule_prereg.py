"""입구 규칙 사전 등록 문서가 규칙의 핵심 조건을 담고 있는지 확인."""
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "docs"


def test_rule_turns_off_without_reported_area():
    t = (D / "phase2_preregistration_entrance_rule.md").read_text(encoding="utf-8")
    assert "A_eff" in t and "L_up = 0" in t and "추정하거나 훑어서 고르지 않는다" in t
    assert "모든 후보" in t and "검증 자료가 아니다" in t


def test_lin_input_still_blocked():
    t = (D / "phase2_lin1990_input_check.md").read_text(encoding="utf-8")
    assert "사전 등록은 계속 막혀 있고" in t

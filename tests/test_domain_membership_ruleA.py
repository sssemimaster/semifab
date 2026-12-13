"""영역 한정 초안(규칙 A)의 소속 계산 결과 유지 확인(적용 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "domain_membership_ruleA.json").read_text(encoding="utf-8"))
m = d["membership"]


def test_rule_values_fixed():
    assert d["rule"]["pSiH4_max_Pa"] == 35.0 and d["rule"]["T_K"] == [863.15, 963.15] and d["rule"]["ptot_max_Pa"] == 133.3


def test_no_unspent_holdout_rows_inside_domain():
    for name, v in m.items():
        if "validation_holdout" in v["roles"] and v["n_in"] is not None:
            assert v["n_in"] == 0, name


def test_badgwell_1993_and_holleman_region1_inside():
    assert m["badgwell1993_fig12"]["n_in"] == m["badgwell1993_fig12"]["n"]
    assert m["holleman1993_fig5_region1"]["n_in"] == 11

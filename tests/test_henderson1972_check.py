"""Henderson·Helm 1972 표 1 점검(docs/phase2_preregistration_henderson1972.md)의 판정 결과를 고정한다."""
import json
from pathlib import Path

import pytest

RES = Path(__file__).resolve().parents[1] / "results" / "phase2" / "henderson1972_check.json"


@pytest.fixture(scope="module")
def res():
    return json.loads(RES.read_text(encoding="utf-8"))


def test_all_candidates_fail_preregistered_rule(res):
    for name, r in res["candidates"].items():
        assert r["verdict"] == "실패", name
        assert not r["R2_pass"], name  # 모형 겉보기 Ea 약 21 kJ/mol, 자료 82


def test_failure_comes_from_high_t_end_and_trend(res):
    base = res["candidates"]["base"]
    assert [row["R1_pass"] for row in base["rows"]] == [True, True, False]
    assert 1.8 < base["rows"][2]["ratio_data_over_model_mid"] < 2.6
    assert 15 < base["Ea_model_kJ"] < 30
    assert 75 < res["data_Ea_kJ"] < 90


def test_h2_is_irrelevant_here_so_candidates_not_separated(res):
    ea = [r["Ea_model_kJ"] for r in res["candidates"].values()]
    assert max(ea) - min(ea) < 0.5
    base_rows = res["candidates"]["base"]["rows"]
    for r in res["candidates"].values():
        assert [x["R1_pass"] for x in r["rows"]] == [x["R1_pass"] for x in base_rows]


def test_pressure_direction_matches_paper_note(res):
    assert res["candidates"]["base"]["report_only"]["k150_over_k20_at_823C"] < 1.0

"""docs/phase2_weerts1996_pdf_check.md 2절 수치가 저장된 결과와 맞는지 확인한다."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "phase2" / "tap_insertion_screen.json"


def test_checks_against_paper_values():
    d = json.loads(R.read_text())
    assert abs(d["check_k_ins_811K"]["computed"] / d["check_k_ins_811K"]["paper"] - 1) < 0.01
    k5 = d["check_k5_849K"]
    assert abs(k5["from_sticking_2p3e_minus3"] / k5["paper_ka_849K"] - 1) < 0.02
    assert abs(k5["engine_k5"] / k5["paper_ka_849K"] - 1) < 0.05


def test_insertion_added_at_tap_strength_overshoots():
    d = json.loads(R.read_text())
    rows = {r["case"]: r for r in d["rows"]}
    assert rows["TEMPRESS 850 K 50 Pa"]["model_plus_insertion"] > 2 * rows["TEMPRESS 850 K 50 Pa"]["meas"]
    assert rows["TEMPRESS 900 K 50 Pa"]["model_plus_insertion"] > 1.5 * rows["TEMPRESS 900 K 50 Pa"]["meas"]
    assert rows["Park 1991 500 mTorr 823 K"]["insertion_full"] > 8 * rows["Park 1991 500 mTorr 823 K"]["meas"]
    # 850 K 부족분만 메우는 배율도 Park 823 K 에서 합계 실측을 넘는다
    w = d["with_that_scale"]
    assert w["park_823K_500mTorr_extra"] > w["park_823K_500mTorr_total_measured"]

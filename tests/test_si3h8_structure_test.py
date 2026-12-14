"""Si3H8 7번째 종 복사본 시험 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

import numpy as np

from semifab import si3h8_extension as x

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "si3h8_structure_test.json").read_text(encoding="utf-8"))


def test_edge_ratio_stays_far_below_data():
    worst = max(v["ratio"] for f6 in d["fig6"].values() for v in f6.values())
    assert worst < 1.1 < d["data"]["fig6_ratio"]["49.4"]


def test_gap_excess_below_data_even_with_faster_si3h8():
    assert max(v["diff"] for v in d["gap"].values()) < 0.5 * d["data"]["gap_nm_min"]


def test_extension_rate_constants_same_order_as_holleman_table2():
    kd = float(x.si3h8_decomposition_k(898.15, 0.0, 0.0, 100.0 / (8.314462618 * 898.15) * 0 + 1.0))
    assert kd > 0
    K = x.si3h8_equilibrium(898.15)
    assert 1e5 < K < 1e6


def test_wall_loss_is_the_lever_but_not_enough():
    w = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "si3h8_wall_scan.json").read_text(encoding="utf-8"))
    for name in ("기본", "V1"):
        assert w[f"{name} f=0"]["ratio_131"] > w[f"{name} f=1"]["ratio_131"] + 0.5  # 관벽 소멸을 끄면 오른다
        assert w[f"{name} f=0"]["ratio_131"] < w["data"]["ratio_131"]  # 그래도 자료에 못 미친다
        assert w[f"{name} f=0"]["ratio_49.4"] < 1.1 < w["data"]["ratio_49"]
        assert abs(w[f"{name} f=0"]["diff"] - w[f"{name} f=1"]["diff"]) < 0.1  # 간격 초과분은 관벽과 무관

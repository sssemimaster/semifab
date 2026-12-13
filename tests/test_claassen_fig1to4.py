"""Claassen 1982 그림 1~4 자료 파일의 조건이 사전 등록 예측 스크립트(tools/phase2_predict_claassen1982_fig1to4.py)와 같은지 확인한다."""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import phase2_predict_claassen1982_fig1to4 as pred  # noqa: E402


def rows(name):
    return yaml.safe_load((ROOT / "data" / "datasets" / f"claassen1982_{name}.yaml").read_text(encoding="utf-8"))["dataset"]["rows"]


def test_fig1_conditions_are_all_predicted():
    got = {(r[0], r[1]) for r in rows("fig1_h2")}
    want = {(c[3], c[4]) for c in pred.CONDS if c[1] == 1}
    assert got == want and all(r[2] in (5, 15, 25, 35, 45) for r in rows("fig1_h2")) and len(rows("fig1_h2")) == 30


def test_fig2_and_fig4_conditions():
    assert {(r[0], r[1]) for r in rows("fig2_n2")} == {(c[3], c[4]) for c in pred.CONDS if c[1] == 2}
    want = {(c[3], c[4], c[5]) for c in pred.CONDS if c[1] == 4}
    assert {(r[0], r[1], r[2]) for r in rows("fig4_wafers")} == want


def test_fig3_x_values_are_inside_prediction_grid():
    xs = {r[0] for r in rows("fig3_mix")}
    lo, hi = min(c[6] for c in pred.CONDS if c[1] == 3), max(c[6] for c in pred.CONDS if c[1] == 3)
    assert xs == {0.0, 0.25, 0.5, 0.996} and all(lo <= x <= hi + 1e-3 for x in xs)


def test_growth_rates_are_positive_and_monotone_in_pressure_at_625C():
    g = {(r[0], r[1], r[2]): r[3] for r in rows("fig1_h2")}
    assert all(v > 0 for v in g.values())
    assert all(g[(1.64, 625, z)] > g[(0.82, 625, z)] for z in (5, 15, 25, 35, 45))

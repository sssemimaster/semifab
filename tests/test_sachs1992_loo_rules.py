"""Sachs 1992 실험 하나 빼기 시험의 고정 규칙(값 계산 전)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import phase2_loo_sachs1992 as L  # noqa: E402


def test_rules_fixed():
    assert L.TOL == 0.15 and L.WHICH == {"primary": "surface_all", "report_only": "A13"}
    assert len(L.RUNS) == 4 and len(L.JUDGED) == 11
    n = len(L.RUNS) * len(L.JUDGED)
    assert n == 44 and math.ceil(2 * n / 3) == 30


def test_measured_data_loads_for_all_runs():
    m = L.load_meas()
    assert all((r, w) in m for r in L.RUNS for w in L.JUDGED)

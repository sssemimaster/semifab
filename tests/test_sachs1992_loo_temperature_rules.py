"""Sachs 1992 실험 하나 빼기(온도 차이 변형) 고정 규칙."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import phase2_loo_sachs1992_temperature as M  # noqa: E402


def test_rules_fixed():
    assert M.TOL == 0.15 and (M.LO, M.HI, M.N_BISECT) == (-80.0, 10.0, 12)
    n = len(M.L.RUNS) * len(M.L.JUDGED)
    assert n == 44 and math.ceil(2 * n / 3) == 30

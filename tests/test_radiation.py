"""형태계수 해석식을 교과서 값과 독립적인 수치 적분으로 확인한다."""

import math

import numpy as np
import pytest

from semifab.data import load_parameters
from semifab.radiation import coaxial_disks, disk_to_gap_band, wafer_to_neighbor


def test_equal_disks_textbook_value():
    # r = gap 인 같은 원판 두 장: (3 - sqrt(5)) / 2 = 0.381966...
    assert coaxial_disks(1.0, 1.0, 1.0) == pytest.approx((3 - math.sqrt(5)) / 2, rel=1e-12)


def test_reciprocity():
    r1, r2, h = 0.075, 0.15, 0.3
    a1, a2 = math.pi * r1**2, math.pi * r2**2
    assert a1 * coaxial_disks(r1, r2, h) == pytest.approx(a2 * coaxial_disks(r2, r1, h), rel=1e-12)


def test_limits():
    assert coaxial_disks(1.0, 1.0, 1e-4) == pytest.approx(1.0, abs=1e-3)  # 맞붙은 원판
    assert coaxial_disks(1.0, 1.0, 1e3) < 1e-5  # 아주 먼 원판


def _mc_view_factor(r1, r2, h, n=400_000, seed=1):
    """독립 계산: 원판 1 위 균일한 점에서 코사인 분포로 쏜 광선이 원판 2 에 닿는 비율."""
    rng = np.random.default_rng(seed)
    rho = r1 * np.sqrt(rng.random(n))
    phi = 2 * np.pi * rng.random(n)
    x0, y0 = rho * np.cos(phi), rho * np.sin(phi)
    u = rng.random(n)
    sin_t = np.sqrt(u)  # Lambert 방향 분포
    cos_t = np.sqrt(1 - u)
    psi = 2 * np.pi * rng.random(n)
    t = h / cos_t
    x = x0 + t * sin_t * np.cos(psi)
    y = y0 + t * sin_t * np.sin(psi)
    return np.mean(x * x + y * y <= r2 * r2)


@pytest.mark.parametrize("r1,r2,h", [(1.0, 1.0, 1.0), (0.075, 0.075, 0.00479), (0.075, 0.15, 0.1)])
def test_against_monte_carlo(r1, r2, h):
    f = coaxial_disks(r1, r2, h)
    mc = _mc_view_factor(r1, r2, h)
    sigma = math.sqrt(f * (1 - f) / 400_000)
    assert abs(mc - f) < 5 * sigma + 1e-4


def test_badgwell_wafer_stack():
    """Badgwell 1993 반응기(150 mm, 간격 4.79 mm): 웨이퍼 한 면은 복사의 약 94% 를 이웃 웨이퍼와 주고받는다."""
    p = {x.id: x for x in load_parameters()}
    r = p["badgwell1993_wafer_radius"].value
    pitch = p["badgwell1993_wafer_spacing"].value
    f = wafer_to_neighbor(r, pitch)
    assert 0.93 < f < 0.95
    assert f + disk_to_gap_band(r, pitch) == pytest.approx(1.0)

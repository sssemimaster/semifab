"""웨이퍼 사이 반응-확산 모듈: 해석해, 질량 보존, 독립 수치해, 격자 수렴."""

import numpy as np
import pytest
from scipy.integrate import solve_bvp

from semifab.confidence import Confidence
from semifab.interwafer import (
    analytic_first_order_profile,
    effectiveness_factor,
    solve_interwafer,
    thiele_modulus,
)

# Weerts 1995 표 6.1 TEMPRESS 형상: 웨이퍼 반지름 0.05 m, 간격 0.01 m (data/parameters/reference_reactors.yaml)
R, GAP = 0.05, 0.01
C = 50.0 / (8.314462618 * 900.0)  # 50 Pa, 900 K 이상 기체 [mol/m^3]
D = 0.05  # m^2/s. 시험용 값(물성 아님)


def _first_order(k_s, nu=1.0, n=400, y_edge=1.0):
    return solve_interwafer(
        radius_m=R, gap_m=GAP, total_concentration_mol_m3=C, diffusivity_m2_s=D, y_edge=y_edge,
        rate=lambda y: k_s * C * y, rate_derivative=lambda y: np.full_like(y, k_s * C),
        nu_product=nu, n_cells=n,
    )


@pytest.mark.parametrize("phi_target", [0.3, 1.0, 3.0, 10.0])
def test_bessel_limit(phi_target):
    k_s = phi_target**2 * D * GAP / (2 * R**2)
    assert thiele_modulus(R, GAP, D, k_s) == pytest.approx(phi_target)
    sol = _first_order(k_s, n=800)
    exact = analytic_first_order_profile(sol.r_m / R, phi_target)
    assert np.max(np.abs(sol.y - exact)) < 2e-4
    # 평균 속도 / 가장자리 기준 속도 = 유효 인자
    assert sol.mean_rate_mol_m2_s / (k_s * C) == pytest.approx(effectiveness_factor(phi_target), rel=2e-4)


def test_mass_balance_nonlinear():
    # 비선형(랭뮤어 형) 속도식, ν = 2 에서도 가장자리 유입 = 소모
    sol = solve_interwafer(
        radius_m=R, gap_m=GAP, total_concentration_mol_m3=C, diffusivity_m2_s=D, y_edge=0.8,
        rate=lambda y: 2e-3 * C * y / (1 + 3 * y), nu_product=2.0, n_cells=120,
    )
    assert sol.mass_balance_rel_error < 1e-10


def test_second_order_convergence():
    phi = 3.0
    k_s = phi**2 * D * GAP / (2 * R**2)
    exact = effectiveness_factor(phi)
    errs = [abs(_first_order(k_s, n=n).mean_rate_mol_m2_s / (k_s * C) - exact) for n in (25, 50, 100)]
    ratios = [errs[0] / errs[1], errs[1] / errs[2]]
    assert all(3.5 < q < 4.5 for q in ratios), ratios


def test_matches_independent_bvp_with_net_mole_production():
    # ν = 2 (SiH4 → Si + 2 H2) 를 scipy solve_bvp 로 따로 풀어 비교. 변수: y, q = r N_A / (C) 형태
    k_s, nu, y_edge = 4e-3, 2.0, 1.0

    def f(r, u):
        y, w = u  # w = r · D_eff(y) · dy/dr
        deff = D / (1 + (nu - 1) * y)
        rr = np.maximum(r, 1e-12)
        return np.vstack([w / (rr * deff), 2 * k_s * y * rr / GAP])

    def bc(ua, ub):
        return np.array([ua[1], ub[0] - y_edge])

    rg = np.linspace(0, R, 400)
    ref = solve_bvp(f, bc, rg, np.vstack([np.ones_like(rg), np.zeros_like(rg)]), tol=1e-9, max_nodes=200000)
    assert ref.success
    sol = _first_order(k_s, nu=nu, n=800, y_edge=y_edge)
    assert np.max(np.abs(sol.y - ref.sol(sol.r_m)[0])) < 5e-4
    # ν = 2 는 같은 k_s 의 Fick(ν = 1) 보다 가운데가 더 고갈된다 (유효 확산 계수 D/(1+y) 감소)
    fick = _first_order(k_s, nu=1.0, n=800, y_edge=y_edge)
    assert sol.y[0] < fick.y[0]


def test_tag_is_weakest_of_model_and_inputs():
    sol = _first_order(1e-3, n=50)
    assert sol.tag == Confidence.LITERATURE_EXTRAPOLATION
    sol2 = solve_interwafer(
        radius_m=R, gap_m=GAP, total_concentration_mol_m3=C, diffusivity_m2_s=D, y_edge=1.0,
        rate=lambda y: 1e-3 * C * y, n_cells=50, input_tags=(Confidence.UNRESOLVED_HYPOTHESIS,),
    )
    assert sol2.tag == Confidence.UNRESOLVED_HYPOTHESIS
    assert "[미규명 가설]" in str(sol2.mean_rate())


def test_large_phi_no_overflow():
    prof = analytic_first_order_profile(np.array([0.0, 0.5, 1.0]), 800.0)
    assert np.all(np.isfinite(prof)) and prof[-1] == pytest.approx(1.0)

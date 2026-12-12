"""Weerts 6단계 표면 반응 모델: 해석 극한, 원문 두 회귀의 일관성, 반응기 모듈 결합."""

import numpy as np
import pytest

from semifab.confidence import Confidence
from semifab.interwafer import solve_interwafer
from semifab.kinetics import (
    R_GAS,
    growth_rate,
    interwafer_rate_function,
    rate_constants,
    sih4_consumption_rate,
    vacant_fraction,
    weerts_six_step,
)

PRM = weerts_six_step()


def test_hydrogen_only_is_dissociative_langmuir_isotherm():
    """SiH4 가 없으면 식 (4.10) 은 H2 해리 흡착 평형 (1-θ)²/θ² = K_H C_H2 가 된다."""
    T = 900.0
    _, _, kh = rate_constants(T, PRM)
    for p_h2 in (0.1, 5.0, 50.0):
        c = p_h2 / (R_GAS * T)
        th = vacant_fraction(T, 0.0, c, PRM)
        assert (1 - th) ** 2 / th**2 == pytest.approx(kh * c, rel=1e-8)


def test_no_hydrogen_quadratic_solution():
    """H2 가 없으면 2 k1 C θ² + k5 θ - k5 = 0 의 양의 근."""
    T, p = 900.0, 25.0
    k1, k5, _ = rate_constants(T, PRM)
    c = p / (R_GAS * T)
    a = 2 * k1 * c
    exact = (-k5 + np.sqrt(k5**2 + 4 * a * k5)) / (2 * a)
    assert vacant_fraction(T, c, 0.0, PRM) == pytest.approx(exact, rel=1e-10)


def test_hydrogen_inhibits_and_silane_order_below_one():
    T = 900.0
    g0 = growth_rate(T, 25.0, 0.0).value
    g1 = growth_rate(T, 25.0, 25.0).value
    assert g1 < g0
    # 겉보기 SiH4 차수: 0 < n < 1 (빈자리가 줄어 포화)
    g50 = growth_rate(T, 50.0, 0.0).value
    order = np.log(g50 / g0) / np.log(2.0)
    assert 0.0 < order < 1.0


def test_table44_and_table63_hydrogen_equilibrium_agree():
    """같은 저자의 두 회귀: 표 4.4 (ΔS_H, ΔH_H) 와 표 6.3 (K_H 앞 인자 8.99e-18 m³/mol, ΔH −360.6 kJ/mol).
    900 K 에서 K_H 가 10% 안으로 같다 (독립 확인은 아니고 옮겨 적기 점검)."""
    from semifab.data import load_parameters

    p = {q.id: float(q.value) for q in load_parameters() if q.id.startswith("weerts1995_surf14")}
    T = 900.0
    _, _, kh44 = rate_constants(T, PRM)
    kh63 = p["weerts1995_surf14_KH_prefactor"] * np.exp(-p["weerts1995_surf14_dH"] * 1e3 / (R_GAS * T))
    assert kh44 == pytest.approx(kh63, rel=0.10)


def test_tag_follows_fit_range():
    assert growth_rate(900.0, 25.0, 10.0, 40.0).tag == Confidence.LITERATURE_EXTRAPOLATION
    assert growth_rate(900.0, 25.0, 10.0, 66.0).tag == Confidence.UNRESOLVED_HYPOTHESIS  # 500 mTorr 급
    assert growth_rate(1000.0, 25.0, 10.0, 40.0).tag == Confidence.UNRESOLVED_HYPOTHESIS


def test_entropy_ci_equals_enthalpy_ci_over_tm():
    """불확도 표본의 근거 [추론]: 표 4.4 의 ΔS 구간 ≈ ΔH 구간 / T_m (재매개변수화 역변환). 7% 안."""
    from semifab.data import load_parameters

    p = {q.id: float(q.value) for q in load_parameters()
         if q.id.startswith("weerts1995_6step_") and not isinstance(q.value, (tuple, list))}
    tm = p["weerts1995_6step_Tm"]
    assert p["weerts1995_6step_dS5_ci95"] == pytest.approx(p["weerts1995_6step_dH5_ci95"] * 1e3 / tm, rel=0.07)
    assert p["weerts1995_6step_dSH_ci95"] == pytest.approx(p["weerts1995_6step_dHH_ci95"] * 1e3 / tm, rel=0.07)


def test_uncertainty_band_contains_nominal():
    g = growth_rate(900.0, 25.0, 10.0, 40.0, with_uncertainty=True, n_samples=400)
    lo, hi = g.ci95
    assert lo < g.value < hi
    # 상관을 반영하면 범위가 2배 안 (독립 표본이면 네 자릿수 넘게 벌어짐)
    assert 1.1 < hi / g.value < 2.0 and 1.1 < g.value / lo < 2.0


def test_growth_rate_order_of_magnitude():
    """회귀 범위 안 성장 속도가 원문 모델 적합 대상(1e-10–1.5e-9 m/s 범위, 기존 test_uploads3 과 같은 범위) 안."""
    g = growth_rate(900.0, 25.0, 5.0, 40.0).value
    assert 1e-10 < g < 1.5e-9


def test_coupling_with_interwafer_and_damkohler_statement():
    """Weerts 조건(900 K, 50 Pa, 순수 SiH4 가장자리)에서 웨이퍼 사이 모듈과 결합.
    원문 6.3.1.1(185쪽): SiH4 Damköhler-II ≪ 1 → 웨이퍼 안 농도 차이 작음. 질량 보존과 함께 확인."""
    T, P = 900.0, 50.0
    rate = interwafer_rate_function(T, P)
    sol = solve_interwafer(
        radius_m=0.05, gap_m=0.01, total_concentration_mol_m3=P / (R_GAS * T), diffusivity_m2_s=0.80,
        y_edge=1.0, rate=rate, nu_product=2.0, n_cells=60,
    )
    assert sol.mass_balance_rel_error < 1e-9
    c_s = P / (R_GAS * T)
    k_pseudo = float(rate(np.array([1.0]))[0]) / c_s  # m/s
    da = k_pseudo * 0.01 / 0.80
    assert da < 0.01
    assert sol.nonuniformity().value < 0.01


def test_array_input():
    T = 900.0
    c = np.array([1e-3, 3e-3])
    out = sih4_consumption_rate(T, c, 0.0)
    assert out.shape == (2,) and out[1] > out[0]

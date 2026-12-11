"""다성분 두 구역 반응기 (reactor_multi) 검증.

비교 대상은 모두 원저자 '모델 계산값'(literature_fit)이다. 실측(weerts1996_fig2, 검증 보류)은 여기서 쓰지 않는다.
허용 오차는 판독·반올림 불확도에서 정했고, 원문 곡선과의 차이 한계(평균 1.5 %, 최대 4 %)는 첫 계산 뒤에 정한 회귀 기준이다.
"""

from dataclasses import replace

import numpy as np
import pytest

from semifab import gas_kinetics as gk
from semifab import kinetics
from semifab.data import load_datasets, load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry, simulate_lpcvd_poly
from semifab.reactor_multi import (
    NS,
    diffusivity_matrix,
    simulate_multi,
    stefan_maxwell_fluxes,
    without_gas_phase,
)
from semifab.transport import sih4_h2_diffusivity

W = FlowReference.weerts_eq69()
TEMPRESS = TubeGeometry.weerts_tempress()
PRM = {p.id: p for p in load_parameters()}
DS = {d.id: d for d in load_datasets()}


def _v(pid):
    return float(PRM[pid].value)


def case65_geometry():
    return TubeGeometry(
        tube_radius_m=_v("weerts1995_case65_tube_radius"), wafer_radius_m=_v("weerts1995_case65_wafer_radius"),
        wafer_pitch_m=_v("weerts1995_case65_wafer_spacing"), n_wafers=int(_v("weerts1995_case65_n_wafers")),
        boat_area_ratio=0.0, sources=("weerts_thesis_1995",))


@pytest.fixture(scope="module")
def tempress_runs():
    out = {}
    for T, p in [(850, 50), (900, 50), (950, 50), (900, 25)]:
        out[(T, p)] = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": 90}, geometry=TEMPRESS,
                                     flow_reference=W, nz=60, nr=20)
    return out


@pytest.fixture(scope="module")
def case65():
    return simulate_multi(temperature_K=_v("weerts1995_case65_temperature"), pressure_Pa=_v("weerts1995_case65_pressure"),
                          feed_sccm={"SiH4": _v("weerts1995_case65_sih4_flow")}, geometry=case65_geometry(),
                          flow_reference=W, nz=75, nr=32)


# ------------------------------------------------------------------ 전송 물성
def test_chemkin_sigma_matches_weerts_rrkm_collision_diameters():
    """Weerts 부록 5B 의 SiH4 기준 충돌 지름은 (σ_SiH4 + σ_X)/2 와 같아야 한다 → 같은 계열의 LJ 값임을 확인."""
    s4 = _v("sih4_lj_sigma_chemkin")
    assert (s4 + _v("h3sisih_lj_sigma_chemkin")) / 2 == pytest.approx(_v("weerts1995_rrkm_collision_diameter_h3sisih_sih4"), abs=1e-3)
    assert (s4 + _v("si2h6_lj_sigma_chemkin")) / 2 == pytest.approx(_v("weerts1995_rrkm_collision_diameter_si2h6_sih4"), abs=1e-3)
    assert s4 == _v("sih4_lj_sigma_svehla") and _v("sih4_lj_epsilon_chemkin") == _v("sih4_lj_epsilon_svehla")


def test_diffusivity_matrix():
    D, _, _ = diffusivity_matrix(900.0, 50.0)
    assert np.allclose(D, D.T)
    assert D[gk.I["SiH4"], gk.I["H2"]] == pytest.approx(sih4_h2_diffusivity(900.0, 50.0).value, rel=1e-12)
    # 가벼운 H2 와의 쌍이 가장 빠르고, Si2 계열끼리가 가장 느리다
    off = D[~np.eye(NS, dtype=bool)]
    assert D[gk.I["SiH2"], gk.I["H2"]] > np.median(off) > D[gk.I["Si2H6"], gk.I["H3SiSiH"]]


def test_stefan_maxwell_binary_reduces_to_fick_with_bulk_flow():
    rng = np.random.default_rng(3)
    D = np.full((NS, NS), 0.7)
    C = 7e-3
    for _ in range(5):
        y = np.zeros(NS)
        y[0] = rng.uniform(0.1, 0.9)
        y[-1] = 1 - y[0]
        grad = np.zeros(NS)
        grad[0] = rng.normal()
        grad[-1] = -grad[0]
        nt = rng.normal() * 1e-3
        N = stefan_maxwell_fluxes(y, grad, nt, C, D)
        assert N.sum() == pytest.approx(nt, abs=1e-15)
        assert N[0] == pytest.approx(-C * 0.7 * grad[0] + y[0] * nt, rel=1e-12)


def test_stefan_maxwell_satisfies_all_component_equations():
    rng = np.random.default_rng(4)
    D, _, _ = diffusivity_matrix(900.0, 50.0)
    y = rng.dirichlet(np.ones(NS))
    grad = rng.normal(size=NS)
    grad -= grad.mean()  # Σ dy/dx = 0
    N = stefan_maxwell_fluxes(y, grad, 2e-3, 6e-3, D)
    lhs = np.array([sum((y[i] * N[j] - y[j] * N[i]) / D[i, j] for j in range(NS) if j != i) for i in range(NS)])
    assert np.allclose(lhs, 6e-3 * grad, rtol=1e-10, atol=1e-14)


# ------------------------------------------------------------------ 이산화 · 보존
def test_binary_limit_converges_second_order_to_reactor1d():
    """기상 반응을 끄고 6단계 상수를 넣으면 기존 2성분 모델(reactor1d, 독립 구현)과 같아야 한다."""
    T = 900.0
    k1, k5, kh = kinetics.rate_constants(T, kinetics.weerts_six_step())
    prm = replace(without_gas_phase(gk.weerts_full()), k5=k1, A13=k5, Ea13=0.0, AH=kh, dHH=0.0)
    ref = simulate_lpcvd_poly(temperature_K=T, pressure_Pa=50, sih4_sccm=90, h2_sccm=60, geometry=TEMPRESS, flow_reference=W)
    err = []
    for nz, nr in [(24, 8), (48, 16)]:
        r = simulate_multi(temperature_K=T, pressure_Pa=50, feed_sccm={"SiH4": 90, "H2": 60}, geometry=TEMPRESS,
                           flow_reference=W, nz=nz, nr=nr, params=prm)
        err.append(np.abs(r.wafer_growth_m_s / ref.wafer_growth_m_s - 1).max())
        assert np.abs(r.wafer_nonuniformity - ref.wafer_nonuniformity).max() < 1e-5
    assert err[1] < 5e-5
    assert 3.0 < err[0] / err[1] < 5.0  # 2차 수렴


def test_element_balances_and_newton(tempress_runs, case65):
    for r in list(tempress_runs.values()) + [case65]:
        assert r.si_balance_rel_error < 1e-10
        assert r.h_balance_rel_error < 1e-12
        assert r.newton_iterations <= 15
        assert np.all(r.y_annulus > -1e-12) and np.all(r.y_interwafer > -1e-12)
        assert np.allclose(r.y_annulus.sum(axis=1), 1.0, atol=1e-12)


def test_gas4_pressure_exponent_reading_does_not_matter():
    """표 5.4 반응 4 의 B2·B3 지수는 판독 불가 → 두 판독 사이 성장 속도 차이가 무시할 만한지 확인."""
    kw = dict(temperature_K=950, pressure_Pa=50, feed_sccm={"SiH4": 90}, geometry=TEMPRESS, flow_reference=W, nz=24, nr=8)
    a = simulate_multi(params=gk.weerts_full(0), **kw).wafer_growth_m_s
    b = simulate_multi(params=gk.weerts_full(1), **kw).wafer_growth_m_s
    assert np.abs(b / a - 1).max() < 1e-4


# ------------------------------------------------------------------ 원저자 모델 계산값과 비교
def test_digitized_model_curves_are_self_consistent():
    """900 K·50 Pa 곡선이 그림 6.6 과 6.7 에 따로 실려 있다 → 두 판독 차이가 판독 오차 추정치(0.006 nm/s) 안."""
    R = np.array(DS["weerts1995_fig6_6_7_model"].rows)
    a = R[(R[:, 0] == 6.6) & (R[:, 1] == 900)]
    b = R[(R[:, 0] == 6.7) & (R[:, 2] == 50)]
    common = np.intersect1d(a[:, 3], b[:, 3])
    assert len(common) >= 10
    d = [a[a[:, 3] == z, 4][0] - b[b[:, 3] == z, 4][0] for z in common]
    assert np.max(np.abs(d)) < 0.006


@pytest.mark.parametrize("T,p", [(850, 50), (900, 50), (950, 50), (900, 25)])
def test_reproduces_weerts_fig_6_6_6_7_model_curves(tempress_runs, T, p):
    R = np.array(DS["weerts1995_fig6_6_7_model"].rows)
    sel = R[(R[:, 1] == T) & (R[:, 2] == p)]
    r = tempress_runs[(T, p)]
    z0 = float(DS["weerts1995_fig6_6_7_model"].fixed_conditions["first_wafer_m"])
    ours = np.interp(sel[:, 3], z0 + r.wafer_z_m, r.wafer_growth_m_s * 1e9)
    rel = ours / sel[:, 4] - 1
    assert abs(rel.mean()) < 0.015
    assert np.abs(rel).max() < 0.04


def test_reproduces_weerts_table_6_4_conversion(tempress_runs):
    for T, x_in, x_out in DS["weerts1995_table6_4_model"].rows:
        r = tempress_runs[(int(T), 50)]
        assert 100 * (1 - r.y_inlet[gk.I["SiH4"]]) == pytest.approx(x_in, abs=0.5)
        assert 100 * (1 - r.y_annulus[-1, gk.I["SiH4"]]) == pytest.approx(x_out, abs=0.5)
        # 입구(z = 0+)에서는 식 (2.8) 몰 유량 정의와 1 − y 가 같다
        assert r.sih4_conversion()[0] == pytest.approx(1 - r.y_inlet[gk.I["SiH4"]], rel=1e-12)


def test_case65_geometry_matches_surface_to_volume():
    g = case65_geometry()
    L = _v("weerts1995_case65_wafer_section_length")
    sv = (2 * g.n_wafers * np.pi * g.wafer_radius_m**2 + 2 * np.pi * g.tube_radius_m * L) / (np.pi * g.tube_radius_m**2 * L)
    assert sv == pytest.approx(_v("weerts1995_case65_surface_to_volume"), abs=0.1)


def test_reproduces_weerts_industrial_case(case65):
    r = case65
    # 성장 속도 (유효 숫자 2개 → 반올림 구간)
    assert abs(r.wafer_growth_m_s[0] * 1e9 - _v("weerts1995_case65_growth_first_wafer")) <= 0.005
    assert abs(r.wafer_growth_m_s[-1] * 1e9 - _v("weerts1995_case65_growth_last_wafer")) <= 0.005
    i = gk.I["SiH4"]
    assert 100 * (1 - r.y_inlet[i]) == pytest.approx(_v("weerts1995_case65_sih4_conversion_entrance"), abs=0.5)
    assert 100 * (1 - r.y_annulus[-1, i]) == pytest.approx(_v("weerts1995_case65_sih4_conversion_exit"), abs=0.5)
    P = r.growth_paths_cells_m_s
    frac = 100 * (1 - P[:, 0] / P.sum(axis=1))
    assert np.all((frac > 2.0) & (frac < 4.0))  # 원문 "roughly 3%"
    assert np.all(100 * P[:, 3] / P.sum(axis=1) < _v("weerts1995_case65_isomer_growth_fraction_max"))
    # 출구 쪽 가장자리 불균일도는 원문 5.7 % 와 맞는다
    en = 100 * r.edge_nonuniformity_cells()
    assert en[-1] == pytest.approx(_v("weerts1995_case65_edge_nonuniformity_exit"), abs=0.3)


def test_equilibrium_constants_match_those_implied_by_weerts():
    """원문 2장(p.44)은 900 K·100 Pa 정·역 속도 상수를 함께 적는다. 역방향은 원저자가 Coltrin 열역학으로 계산한 값이므로
    K = k_정/k_역 이 원저자가 쓴 평형 상수다. 우리 Sandia 1994 값과 유효 숫자(2–3자리) 수준에서 맞아야 한다."""
    K = gk.equilibrium_constants(900.0)
    k1w = _v("weerts1995_ch2_k1_900K_100Pa") / _v("weerts1995_ch2_km1_900K_100Pa")
    k2w = _v("weerts1995_ch2_k2_900K_100Pa") / _v("weerts1995_ch2_km2_900K_100Pa")
    assert K[0] / k1w == pytest.approx(1.0, abs=0.03)  # 0.980
    assert K[1] / k2w == pytest.approx(1.0, abs=0.03)  # 1.013


@pytest.mark.xfail(strict=True, reason=(
    "알려진 불일치: 입구 쪽 가장자리 불균일도가 원문 7.5 % 보다 약 2 %p 낮다(우리 약 5.5 %). 원문은 입구→출구로 줄고 우리는 거의 일정. "
    "열역학 차이 가설은 900 K 에서 K1·K2 가 원저자 값과 2 % 안으로 맞아(위 테스트) 설명이 되지 않는다. "
    "Kleijn 1991 부록 C 의 LJ 값은 우리 값과 같고, 부록 D 충돌 적분으로 바꿔도 0.01 %p 안에서만 변한다(test_kleijn_transport). "
    "원문도 Stefan–Maxwell 식을 쓴다(Weerts 6.3절). 남은 후보: 원문 수치 방법(직교 콜로케이션의 가장자리 해상도)과 아직 대조하지 못한 "
    "모델 구성 세부 [미규명]. 맞추려고 매개변수를 고치지 않는다."))
def test_industrial_case_entrance_edge_nonuniformity(case65):
    en = 100 * case65.edge_nonuniformity_cells()
    assert en[0] == pytest.approx(_v("weerts1995_case65_edge_nonuniformity_entrance"), abs=0.5)


def test_edge_nonuniformity_grid_converged():
    g = case65_geometry()
    kw = dict(temperature_K=900, pressure_Pa=25, feed_sccm={"SiH4": 400}, geometry=g, flow_reference=W, nz=20)
    a = simulate_multi(nr=16, **kw).edge_nonuniformity_cells()
    b = simulate_multi(nr=64, **kw).edge_nonuniformity_cells()
    assert np.abs(a - b).max() < 1e-3


def test_rejects_unknown_species():
    with pytest.raises(ValueError):
        simulate_multi(temperature_K=900, pressure_Pa=50, feed_sccm={"N2": 90}, geometry=TEMPRESS, flow_reference=W, nz=4, nr=2)

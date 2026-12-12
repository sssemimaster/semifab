"""1차원 두 구역 반응기: 해석해 극한, 두 수치 방법 교차 확인, 질량 보존, 원문 진술과의 규모 일치.

여기서는 방정식을 맞게 풀었는지만 본다. 실측(홀드아웃) 비교는 하지 않는다 (data/splits.yaml).
"""

import numpy as np
import pytest

from semifab.confidence import Confidence
from semifab.data import load_parameters
from semifab.reactor1d import (
    R_GAS,
    ZERO_C_1ATM,
    FlowReference,
    TubeGeometry,
    build_edge_flux_table,
    danckwerts_first_order_outlet,
    plug_flow_sanity,
    simulate_lpcvd_poly,
    simulate_with_uncertainty,
    solve_annulus,
)
from semifab import kinetics
from semifab.interwafer import solve_interwafer
from semifab.transport import sih4_h2_diffusivity

P = {p.id: p for p in load_parameters()}
GEOM = TubeGeometry.weerts_tempress()
WEERTS = FlowReference.weerts_eq69()


def _run(T=900.0, p=50.0, **kw):
    return simulate_lpcvd_poly(temperature_K=T, pressure_Pa=p, sih4_sccm=90.0, geometry=GEOM,
                               flow_reference=kw.pop("flow_reference", WEERTS), **kw)


# ------------------------------------------------------------ 입력 자료 점검


def test_geometry_matches_table():
    assert GEOM.wafer_section_length_m == pytest.approx(float(P["weerts1996_tempress_wafer_section_length"].value))
    first, last = float(P["weerts1996_tempress_first_wafer"].value), float(P["weerts1996_tempress_last_wafer"].value)
    assert GEOM.wafer_section_length_m == pytest.approx(last - first)


def test_weerts_eq69_constant_corresponds_to_25C_reference():
    """식 (6.9) 상수 5.66e-6 = 1e-6/60 · 101325 / T_ref 를 풀면 T_ref ≈ 298 K (0 °C 면 6.18e-6)."""
    c = float(P["weerts1995_eq69_constant"].value)
    # 상수는 유효 숫자 3자리라 5.655e-6–5.665e-6 사이 값을 반올림한 것. 그 구간이 주는 T_ref 범위에 298.15 K 가 들어간다.
    t_lo, t_hi = 1e-6 / 60.0 * 101325.0 / (c + 0.005e-6), 1e-6 / 60.0 * 101325.0 / (c - 0.005e-6)
    assert t_lo < 298.15 < t_hi
    assert not t_lo < 273.15 < t_hi
    assert 1e-6 / 60.0 * 101325.0 / 273.15 == pytest.approx(6.182e-6, rel=1e-3)
    ratio = WEERTS.mol_per_s_per_sccm / ZERO_C_1ATM.mol_per_s_per_sccm
    assert ratio == pytest.approx(273.15 / 298.15, rel=2e-3)  # 약 9% 작은 몰 유량 (반올림 오차 안)


def test_flow_reference_numbers():
    assert ZERO_C_1ATM.mol_per_s_per_sccm == pytest.approx(101325e-6 / 60 / (R_GAS * 273.15), rel=1e-14)
    assert ZERO_C_1ATM.mol_per_s_per_sccm == pytest.approx(7.436e-7, rel=1e-3)


# ------------------------------------------------------------ 환형 구역 해석해 극한


def _danckwerts_profile(zeta, pe, da):
    """y'' /Pe − y' − Da y = 0, y(0) − y'(0)/Pe = 1, y'(1) = 0 를 2×2 선형계로 따로 푼 해 (ν = 1)."""
    q = np.sqrt(1 + 4 * da / pe)
    m1, m2 = pe * (1 + q) / 2, pe * (1 - q) / 2
    # y = A e^{m1(ζ−1)} + B e^{m2 ζ} (넘침 방지 형태)
    M = np.array([[np.exp(-m1) * (1 - m1 / pe), 1 - m2 / pe],
                  [m1, m2 * np.exp(m2)]])
    A, B = np.linalg.solve(M, [1.0, 0.0])
    return A * np.exp(m1 * (zeta - 1)) + B * np.exp(m2 * zeta)


@pytest.mark.parametrize("pe", [0.1, 0.5, 2.0, 10.0])
@pytest.mark.parametrize("da", [0.1, 1.0, 5.0])
@pytest.mark.parametrize("method", ["bvp", "shooting"])
def test_first_order_danckwerts_analytic(pe, da, method):
    if method == "shooting" and pe > 5:
        pytest.skip("사격법은 Pe 가 크면 불안정 (검증용 방법이라 작은 Pe 만)")
    s = solve_annulus(peclet=pe, damkohler_fn=lambda y: da * y, y_feed=1.0, nu=1.0, method=method)
    assert s.y[-1] == pytest.approx(danckwerts_first_order_outlet(pe, da), rel=1e-7)
    z = np.linspace(0, 1, 11)
    y, _ = s.at(z)
    np.testing.assert_allclose(y, _danckwerts_profile(z, pe, da), rtol=1e-6)


def test_no_reaction_is_uniform():
    s = solve_annulus(peclet=0.7, damkohler_fn=lambda y: 0.0 * y, y_feed=0.8)
    np.testing.assert_allclose(s.y, 0.8, atol=1e-12)
    np.testing.assert_allclose(s.n, 0.8, atol=1e-12)


def test_plug_flow_limit_converges_as_one_over_peclet():
    """ν = 2 비선형 반응: Pe → ∞ 에서 플러그 흐름 해로 가고, 차이가 1/Pe 로 줄어든다."""
    g = lambda y: 1.5 * y / (1 + 3 * y)  # noqa: E731
    plug = plug_flow_sanity(g, 1.0)(1.0)
    err = []
    for pe in (250.0, 1000.0):
        s = solve_annulus(peclet=pe, damkohler_fn=g, y_feed=1.0, tol=1e-9)
        err.append(abs(s.n[-1] - plug))
    assert err[1] < 2e-3 * plug
    assert err[0] / err[1] == pytest.approx(4.0, rel=0.1)


# ------------------------------------------------------------ 실제 반응기 문제


def test_edge_flux_table_interpolation_error():
    T, p = 900.0, 50.0
    C = p / (R_GAS * T)
    D = sih4_h2_diffusivity(T, p).value
    rate = kinetics.interwafer_rate_function(T, p)
    tab = build_edge_flux_table(geometry=GEOM, C=C, D=D, rate=rate)
    for y in (0.013, 0.31, 0.577, 0.86, 0.995):
        s = solve_interwafer(radius_m=GEOM.wafer_radius_m, gap_m=GEOM.wafer_pitch_m, total_concentration_mol_m3=C,
                             diffusivity_m2_s=D, y_edge=y, rate=rate, nu_product=2.0)
        direct = s.edge_inflow_mol_s / (GEOM.edge_perimeter_m * GEOM.wafer_pitch_m)
        assert float(tab(y)) == pytest.approx(direct, rel=1e-9)


def test_bvp_and_shooting_agree_on_reactor():
    a = _run(method="bvp")
    b = _run(method="shooting")
    np.testing.assert_allclose(a.wafer_growth_m_s, b.wafer_growth_m_s, rtol=1e-8)
    assert a.sih4_conversion == pytest.approx(b.sih4_conversion, rel=1e-8)


def test_mass_balance_and_resolution():
    r = _run()
    assert r.mass_balance_rel_error < 1e-9
    assert r.interwafer_mass_balance_max < 1e-9
    fine = _run(n_table=49, n_cells=400)
    np.testing.assert_allclose(r.wafer_growth_m_s, fine.wafer_growth_m_s, rtol=1e-6)


def test_hydrogen_dilution_lowers_growth_and_depletion_monotonic():
    base = _run()
    dil = simulate_lpcvd_poly(temperature_K=900.0, pressure_Pa=50.0, sih4_sccm=90.0, h2_sccm=90.0, geometry=GEOM,
                              flow_reference=WEERTS)
    assert np.all(dil.wafer_growth_m_s < base.wafer_growth_m_s)
    assert np.all(np.diff(base.wafer_growth_m_s) < 0)  # 하류로 갈수록 SiH4 고갈 + H2 증가


def test_flow_reference_changes_result():
    """같은 sccm 이라도 기준 조건이 다르면 결과가 달라진다 (기준을 반드시 고르게 한 이유)."""
    a = _run(flow_reference=WEERTS)
    b = _run(flow_reference=ZERO_C_1ATM)
    assert b.sih4_conversion < a.sih4_conversion  # 몰 유량이 9% 많아 전환율이 낮다
    assert b.inlet_velocity_m_s / a.inlet_velocity_m_s == pytest.approx(298.15 / 273.15, rel=2e-3)


def test_weerts_statements_scale():
    """원문 6.2.3: 실험 범위에서 웨이퍼 안 두께 차이가 측정 정확도(약 5%)보다 작음. 6.3.1.1: Damköhler-II ≪ 1.
    네 운전 조건(표 6.2) 모두에서 계산한 웨이퍼 안 불균일이 1% 아래인지 본다 (실측값 비교 아님)."""
    for T, p in [(900, 25), (850, 50), (900, 50), (950, 50)]:
        r = _run(T, p)
        assert r.wafer_nonuniformity.max() < 0.01


def test_tags():
    assert _run(900, 50).tag == Confidence.LITERATURE_EXTRAPOLATION
    assert _run(850, 50).tag == Confidence.UNRESOLVED_HYPOTHESIS  # 표 4.3 범위(863–963 K) 밖


def test_uncertainty_wraps_nominal():
    out = simulate_with_uncertainty(n_samples=4, temperature_K=900.0, pressure_Pa=50.0, sih4_sccm=90.0,
                                    geometry=GEOM, flow_reference=WEERTS)
    nom = out["nominal"].wafer_growth_m_s
    assert np.all(out["growth_lo"] <= nom) and np.all(nom <= out["growth_hi"])
    assert np.all(out["growth_hi"] > out["growth_lo"])

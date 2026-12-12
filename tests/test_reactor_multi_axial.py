"""reactor_multi 의 축 방향 온도 분포와 옆 주입 확장 시험 (Badgwell 1993 사전 등록용).

원칙: 온도가 같고 주입구가 없으면 기존 결과와 같아야 한다.
"""
import numpy as np
import pytest

from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

G = TubeGeometry.weerts_tempress()
REF = FlowReference.weerts_eq69()
KW = dict(pressure_Pa=50.0, feed_sccm={"SiH4": 90.0}, geometry=G, flow_reference=REF, nz=12, nr=6)


def test_constant_profile_equals_isothermal():
    a = simulate_multi(temperature_K=900.0, **KW)
    b = simulate_multi(temperature_K=lambda z: np.full_like(z, 900.0), **KW)
    assert np.allclose(a.growth_cells_m_s, b.growth_cells_m_s, rtol=1e-8)
    assert np.allclose(a.y_annulus, b.y_annulus, rtol=1e-8, atol=1e-12)
    assert np.allclose(a.wafer_nonuniformity, b.wafer_nonuniformity, rtol=1e-6, atol=1e-10)
    assert b.temperature_cells_K is not None and np.all(b.temperature_cells_K == 900.0)


def test_injector_in_first_cell_equals_extra_feed():
    ref = simulate_multi(temperature_K=900.0, **{**KW, "feed_sccm": {"SiH4": 120.0}})
    inj = simulate_multi(temperature_K=900.0, injectors=((0.0, {"SiH4": 30.0}),), **KW | {"feed_sccm": {"SiH4": 90.0}})
    assert np.allclose(ref.growth_cells_m_s, inj.growth_cells_m_s, rtol=1e-7)
    assert inj.injected_flux is not None and inj.injected_flux.sum() > 0


def test_injector_mass_balance_and_effect():
    base = simulate_multi(temperature_K=900.0, **KW)
    mid = simulate_multi(temperature_K=900.0, injectors=((0.5 * G.wafer_section_length_m, {"SiH4": 60.0}),), **KW)
    assert mid.si_balance_rel_error < 1e-10 and mid.h_balance_rel_error < 1e-10
    # 압력이 정해져 있으므로 SiH4 를 더 넣으면 H2(억제 성분)가 덜 쌓여 성장이 모두 빨라진다.
    # 효과는 주입구 하류에서 가장 크고 입구 쪽에서 가장 작다 (축 방향 확산으로 상류에도 번진다).
    rel = mid.growth_cells_m_s / base.growth_cells_m_s - 1.0
    assert np.all(rel > 0.0)
    assert rel[-1] > rel[0]


def test_axial_gradient_direction_and_balance():
    z_end = G.wafer_section_length_m
    hot_end = simulate_multi(temperature_K=lambda z: 880.0 + 40.0 * z / z_end, **KW)
    assert hot_end.si_balance_rel_error < 1e-10 and hot_end.h_balance_rel_error < 1e-10
    g = hot_end.growth_cells_m_s
    assert g[-1] > 2.0 * g[0]  # 3 %/K × 40 K 보다 기울기가 커야 하므로 (소모 효과 무시) 느슨한 경계
    cold_end = simulate_multi(temperature_K=lambda z: 920.0 - 40.0 * z / z_end, **KW)
    assert cold_end.growth_cells_m_s[-1] < cold_end.growth_cells_m_s[0]


def test_injector_outside_section_rejected():
    with pytest.raises(ValueError):
        simulate_multi(temperature_K=900.0, injectors=((10.0, {"SiH4": 1.0}),), **KW)
    with pytest.raises(ValueError):
        simulate_multi(temperature_K=900.0, injectors=((0.1, {"Xe": 1.0}),), **KW)


def test_bad_profile_rejected():
    with pytest.raises(ValueError):
        simulate_multi(temperature_K=lambda z: np.full_like(z, np.nan), **KW)

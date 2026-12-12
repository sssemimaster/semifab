"""reactor_multi 의 웨이퍼 안 반경 방향 온도장 확장 시험 (Badgwell 1993 그림 13 사전 등록용).

원칙: 반경 방향 온도 차이가 없으면 기존 경로와 같아야 한다.
"""
import numpy as np

from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import diffusivity_matrix, diffusivity_matrix_array, simulate_multi

G = TubeGeometry.weerts_tempress()
REF = FlowReference.weerts_eq69()
KW = dict(pressure_Pa=50.0, feed_sccm={"SiH4": 90.0}, geometry=G, flow_reference=REF, nz=12, nr=6)


def test_diffusivity_interpolation_matches_direct_call():
    T = np.array([755.3, 862.17, 871.9, 940.0])
    D, _, _ = diffusivity_matrix_array(T, 24.0)
    for t, d in zip(T, D):
        ref = diffusivity_matrix(float(t), 24.0)[0]
        off = ~np.eye(len(ref), dtype=bool)
        assert np.max(np.abs(d[off] / ref[off] - 1.0)) < 1e-5


def test_zero_radial_difference_equals_axial_path():
    tz = lambda z: 900.0 - 20.0 * z / G.wafer_section_length_m  # noqa: E731
    a = simulate_multi(temperature_K=tz, **KW)
    b = simulate_multi(temperature_K=tz, radial_dT_K=lambda z, r: 0.0 * z * r, **KW)
    assert b.temperature_field_K is not None and b.temperature_field_K.shape == (12, 7)
    assert np.allclose(a.growth_cells_m_s, b.growth_cells_m_s, rtol=2e-5)
    assert np.allclose(a.center_growth_cells_m_s, b.center_growth_cells_m_s, rtol=2e-5)
    assert np.allclose(a.edge_growth_cells_m_s, b.edge_growth_cells_m_s, rtol=2e-5)
    assert b.si_balance_rel_error < 1e-10 and b.h_balance_rel_error < 1e-10


def test_constant_radial_offset_equals_axial_shift():
    a = simulate_multi(temperature_K=905.0, **KW)
    b = simulate_multi(temperature_K=900.0, radial_dT_K=lambda z, r: 5.0 + 0.0 * z * r, **KW)
    assert np.allclose(a.growth_cells_m_s, b.growth_cells_m_s, rtol=2e-5)


def test_cold_edge_lowers_edge_growth_and_conserves_mass():
    b = simulate_multi(temperature_K=900.0, radial_dT_K=lambda z, r: -8.0 * (r / G.wafer_radius_m) ** 2 + 0.0 * z, **KW)
    assert np.all(b.edge_growth_cells_m_s < b.center_growth_cells_m_s)
    assert np.all(b.temperature_field_K[:, 0] < 900.0)
    assert b.si_balance_rel_error < 1e-10 and b.h_balance_rel_error < 1e-10
    assert (b.edge_growth_cells_m_s / b.center_growth_cells_m_s - 1.0).max() < -0.01

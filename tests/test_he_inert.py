"""He 불활성 종 추가 점검(N2 와 같은 방식). 반응 속도는 바뀌지 않는다."""
import numpy as np
import pytest

from semifab import gas_kinetics as gk
from semifab.data import load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import SPECIES_HE, diffusivity_matrix, simulate_multi, without_gas_phase
from semifab.transport import marrero_mason_diffusivity

G = TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=0.010, n_wafers=11, boat_area_ratio=0.0, sources=("t",))
KW = dict(temperature_K=898.15, geometry=G, flow_reference=FlowReference.weerts_eq69(), nz=12, nr=4)


def test_diffusivity_block_and_he_pairs_in_repo_model_range():
    d7, _, _ = diffusivity_matrix(898.15, 100.0, SPECIES_HE)
    d6, _, _ = diffusivity_matrix(898.15, 100.0)
    assert np.array_equal(d7[:6, :6], d6)  # 앞 6×6 은 He 없는 호출과 같다
    ratio = marrero_mason_diffusivity("he_h2", 898.15, 100.0) / d7[gk.I["H2"], 6]
    assert 1.04 <= ratio <= 1.18  # 저장소의 H2 포함 쌍 모형 오차 범위(실측/계산)
    assert d7[gk.I["SiH4"], 6] > d7[gk.I["SiH4"], gk.I["H2"]] * 0.3  # He–SiH4 는 He–H2 보다 느리지만 같은 자릿수


def test_trace_he_matches_six_species():
    a = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "H2": 900}, **KW)
    b = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "H2": 900, "He": 1e-6}, **KW)
    assert abs(b.wafer_growth_m_s[0] / a.wafer_growth_m_s[0] - 1) < 1e-6
    assert b.y_annulus.shape[-1] == 7 and a.y_annulus.shape[-1] == 6


def test_he_balances_and_inertness():
    r = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 900}, **KW)
    assert r.si_balance_rel_error < 1e-10 and r.h_balance_rel_error < 1e-10
    assert r.outlet_flux[6] == pytest.approx(r.inlet_flux[6], rel=1e-9)


def test_lambda_he_is_a_gas_phase_only_knob():
    prm = without_gas_phase(gk.weerts_full())
    a = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 900}, params=prm, lambda_he=0.0, **KW)
    b = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 900}, params=prm, lambda_he=1.0, **KW)
    assert a.wafer_growth_m_s[0] == pytest.approx(b.wafer_growth_m_s[0], rel=1e-9)


def test_lambda_n2_does_not_touch_he_runs():
    a = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 900}, lambda_n2=0.0, **KW)
    b = simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 900}, lambda_n2=1.0, **KW)
    assert a.wafer_growth_m_s[0] == b.wafer_growth_m_s[0]


def test_n2_and_he_together_rejected():
    with pytest.raises(ValueError):
        simulate_multi(pressure_Pa=100.0, feed_sccm={"SiH4": 100, "He": 450, "N2": 450}, **KW)


def test_he_atomic_weight_parameter_unchecked():
    p = {x.id: x for x in load_parameters()}["he_atomic_weight_ciaaw"]
    assert p.value == 4.002602 and p.checked is False

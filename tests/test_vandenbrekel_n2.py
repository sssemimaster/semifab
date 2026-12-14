"""N2 불활성 종 추가 점검 + 그림 6 예측 스크립트의 조건 상수가 자료 파일과 같은지."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from semifab import gas_kinetics as gk  # noqa: E402
from semifab.data import load_datasets  # noqa: E402
from semifab.splits import rows_for  # noqa: E402
from semifab.reactor1d import FlowReference, TubeGeometry  # noqa: E402
from semifab.reactor_multi import SPECIES_N2, diffusivity_matrix, simulate_multi  # noqa: E402
from semifab.transport import marrero_mason_diffusivity  # noqa: E402

G = TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=0.010, n_wafers=11, boat_area_ratio=0.0, sources=("t",))
KW = dict(temperature_K=898.15, geometry=G, flow_reference=FlowReference.weerts_eq69(), nz=12, nr=4)


def test_diffusivity_block_and_h2n2_range():
    d7, _, _ = diffusivity_matrix(898.15, 66.66, SPECIES_N2)
    d6, _, _ = diffusivity_matrix(898.15, 66.66)
    assert np.array_equal(d7[:6, :6], d6)
    ratio = marrero_mason_diffusivity("h2_n2", 898.15, 66.66) / d7[gk.I["H2"], 6]
    assert 1.04 <= ratio <= 1.18  # 저장소의 H2 포함 쌍 모형 오차 범위


def test_trace_n2_matches_six_species():
    a = simulate_multi(pressure_Pa=66.66, feed_sccm={"SiH4": 100, "H2": 900}, **KW)
    b = simulate_multi(pressure_Pa=66.66, feed_sccm={"SiH4": 100, "H2": 900, "N2": 1e-6}, **KW)
    assert abs(b.wafer_growth_m_s[0] / a.wafer_growth_m_s[0] - 1) < 1e-6
    assert b.y_annulus.shape[-1] == 7 and a.y_annulus.shape[-1] == 6


def test_n2_balances_and_inertness():
    r = simulate_multi(pressure_Pa=66.66, feed_sccm={"SiH4": 100, "N2": 900}, **KW)
    assert r.si_balance_rel_error < 1e-10 and r.h_balance_rel_error < 1e-10
    assert r.outlet_flux[6] == pytest.approx(r.inlet_flux[6], rel=1e-9)


def test_lambda_n2_is_a_gas_phase_only_knob():
    # λ_N2 는 기상 반응(제3체)에만 작용: 기상을 끄면 결과가 같다
    from semifab.reactor_multi import without_gas_phase
    prm = without_gas_phase(gk.weerts_full())
    a = simulate_multi(pressure_Pa=66.66, feed_sccm={"SiH4": 100, "N2": 900}, params=prm, lambda_n2=0.0, **KW)
    b = simulate_multi(pressure_Pa=66.66, feed_sccm={"SiH4": 100, "N2": 900}, params=prm, lambda_n2=1.0, **KW)
    assert a.wafer_growth_m_s[0] == pytest.approx(b.wafer_growth_m_s[0], rel=1e-9)


def test_n_atomic_weight_parameter_unchecked():
    from semifab.data import load_parameters
    p = {x.id: x for x in load_parameters()}["n_atomic_weight_ciaaw"]
    assert p.value == 14.007 and p.checked is False


def test_prediction_script_conditions_match_dataset():
    import phase2_predict_vandenbrekel1981_fig6 as sc
    ds = {d.id: d for d in load_datasets()}["vandenbrekel1981_fig6"]
    pts, flows, xs, pres = ds.column("point"), ds.column("total_flow"), ds.column("sih4_mole_fraction"), ds.column("total_pressure")
    by = {int(p): (pr, f, x) for p, pr, f, x in zip(pts, pres, flows, xs)}
    for point, pt, q, x, _ in sc.POINTS:
        assert by[point] == (pt, q, x)
    judged = {int(r[0]) for r in rows_for("vandenbrekel1981_fig6", "spent_validation")} - {8}  # 판정 뒤 spent
    assert judged == {p[0] for p in sc.POINTS}

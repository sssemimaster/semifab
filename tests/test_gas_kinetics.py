"""Weerts 1995 전체 반응망: 원문 수치 재계산, 열역학 교차 확인, 보존 법칙, 6단계 모형으로의 환원."""

import numpy as np
import pytest
from dataclasses import replace
from scipy.optimize import brentq

from semifab import gas_kinetics as gk
from semifab import kinetics, thermo_nasa
from semifab.confidence import Confidence
from semifab.data import load_datasets, load_parameters

P = {p.id: p for p in load_parameters()}
PRM = gk.weerts_full()
T = 900.0


def _v(k):
    return float(P[k].value)


def _random_conc(n, seed=0, scale=0.01):
    rng = np.random.default_rng(seed)
    return rng.uniform(0, scale, (6, n))


# ------------------------------------------------------------ 열역학


def test_nasa7_matches_cantera_and_kc():
    ct = pytest.importorskip("cantera")
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = ct.Solution(str(thermo_nasa.MECH), "gas")
    sp = thermo_nasa.sandia_species()
    for t in (500.0, 863.0, 900.0, 963.0):
        g.TP = t, thermo_nasa.P_STANDARD_ATM
        for name in gk.SANDIA_NAME.values():
            i = g.species_index(name)
            assert sp[name].h_RT(t) == pytest.approx(g.standard_enthalpies_RT[i], rel=1e-12)
            assert sp[name].s_R(t) == pytest.approx(g.standard_entropies_R[i], rel=1e-12)
            assert sp[name].cp_R(t) == pytest.approx(g.standard_cp_R[i], rel=1e-12)


def test_sih4_thermo_against_janaf():
    """Sandia SiH4 다항식 vs JANAF 표 (독립 자료). 실제 차이: cp 0.5–1.1% (350 K 최대, 900 K 0.55%), S 0.25% 안."""
    ds = {d.id: d for d in load_datasets()}["sih4_janaf_h093"]
    sih4 = thermo_nasa.sandia_species()["SIH4"]
    R = 8.314462618
    for t, cp, s, _ in ds.rows:
        if 300 <= t <= 1000:
            assert sih4.cp_R(t) * R == pytest.approx(cp, rel=0.012)
            assert sih4.s_R(t) * R == pytest.approx(s, rel=0.003)
            if 850 <= t <= 1000:
                assert sih4.cp_R(t) * R == pytest.approx(cp, rel=0.006)


def test_detailed_balance_at_equilibrium_composition():
    K = gk.equilibrium_constants(T)
    c4, ch2 = 5e-3, 2e-3
    c2 = K[0] * c4 / ch2
    c26 = K[1] * c4 * c2
    c31 = K[2] * c26 / ch2
    c22 = K[3] * c31
    C = np.array([c4, c2, c26, c31, c22, ch2])
    r = gk.gas_reaction_rates(T, C, PRM)
    kf, _ = gk.gas_rate_constants(T, gk.effective_pressure(T, C, PRM), PRM)
    fwd = np.array([kf[0] * c4, kf[1] * c4 * c2, kf[2] * c26, kf[3] * c31])
    np.testing.assert_allclose(r / fwd, 0.0, atol=1e-12)


# ------------------------------------------------------------ 원문 수치 재계산


def test_k1_values_stated_in_text():
    """p.146: p_eff = 100 Pa, 900 K 에서 표 5.4 앞 인자로 k1 = 1.0e-2, 표 5.6 회귀 앞 인자로 3.8e-1 s^-1."""
    rrkm = replace(PRM.r1, A=_v("weerts1995_rrkm_gas1_A"))
    assert rrkm.k(T, 100.0) == pytest.approx(_v("weerts1995_k1_rrkm_100Pa_900K"), rel=0.05)
    assert PRM.r1.k(T, 100.0) == pytest.approx(_v("weerts1995_k1_fit_100Pa_900K"), rel=0.015)


def test_k5_equals_chapter4_adsorption_constant_at_900K():
    """p.142: k5 = 표 4.4 ΔS1 을 식 (4.13)에 넣어 900 K 에서 얻은 값."""
    k1, _, _ = kinetics.rate_constants(T, kinetics.weerts_six_step())
    assert PRM.k5 == pytest.approx(k1, rel=0.005)


@pytest.mark.parametrize("key,mass_si,mass_h,s0", [
    ("weerts1995_surf6_A", 1, 2, "weerts1995_sticking_silylene_si2h4"),
    ("weerts1995_surf7_A", 2, 6, "weerts1995_sticking_si2h6"),
    ("weerts1995_surf8_A", 2, 4, "weerts1995_sticking_silylene_si2h4"),
    ("weerts1995_surf9_A", 2, 4, "weerts1995_sticking_silylene_si2h4"),
])
def test_adsorption_constants_from_kinetic_theory(key, mass_si, mass_h, s0):
    """식 (5.33) k = s0 (1/4) sqrt(8RT/(πM)) / L_t, 900 K. 표 6.3 값(유효 숫자 3자리)과 1% 안."""
    M = (mass_si * _v("si_atomic_weight_ciaaw") + mass_h * _v("h_atomic_weight_ciaaw")) * 1e-3
    k = _v(s0) * 0.25 * np.sqrt(8 * gk.R_GAS * T / (np.pi * M)) / _v("weerts1995_site_density")
    assert _v(key) == pytest.approx(k, rel=0.01)


def test_reparameterized_values_consistent():
    """표 6.3 (A13, Ea13; A_H, ΔH_H) 를 T_m 에서 계산하면 표 5.6 재매개변수화 값의 95% 구간 안."""
    tm = _v("weerts1995_6step_Tm")
    k13 = PRM.k13(tm)
    kh = PRM.KH(tm)
    assert abs(k13 - _v("weerts1995_tab56_A13_reparam")) <= _v("weerts1995_tab56_A13_reparam_ci95")
    assert abs(kh - _v("weerts1995_tab56_AH_reparam")) <= _v("weerts1995_tab56_AH_reparam_ci95")


# ------------------------------------------------------------ 보존 법칙과 표면 해


def test_element_conservation():
    C = _random_conc(50)
    w = gk.homogeneous_production(T, C, PRM)
    scale = np.abs(gk.gas_reaction_rates(T, C, PRM)).sum(axis=0) * 6  # 반올림 오차 기준
    assert np.all(np.abs(gk.SI_ATOMS @ w) <= 1e-14 * scale)
    assert np.all(np.abs(gk.H_ATOMS @ w) <= 1e-14 * scale)
    s = gk.surface_rates(T, C, PRM)
    np.testing.assert_allclose(gk.SI_ATOMS @ s.production, -s.si_growth, rtol=1e-12)
    np.testing.assert_allclose(gk.H_ATOMS @ s.production, 0.0, atol=1e-18)


def test_theta_solver_against_brentq():
    C = _random_conc(200, seed=3)
    th = gk.vacant_fraction(T, C, PRM)
    k13, kh = PRM.k13(T), PRM.KH(T)
    for j in range(0, 200, 7):
        s4, s2, s26, s31, s22, h2 = C[:, j]
        a = 4 * (PRM.k5 * s4 + PRM.k8 * s31 + PRM.k9 * s22)
        b = 2 * (PRM.k6 * s2 + PRM.k7 * s26)
        f = lambda x: a * x**2 + b * x - 2 * k13 * (1 - x) + 2 * k13 * kh * h2 * x**2 / (1 - x)  # noqa: E731
        assert th[j] == pytest.approx(brentq(f, 0, 1 - 1e-15, xtol=1e-16, rtol=1e-15), abs=2e-15)


def test_reduces_to_six_step_model_when_only_silane_and_hydrogen():
    """기상 중간체가 없으면 식 (5.26) 은 4장 식 (4.10) 과 같은 꼴: k5↔k1, k13↔k5(4장), K_H 공통.
    같은 상수를 넣으면 두 구현의 성장 속도가 기계 정밀도로 같아야 한다 (식 옮겨 적기 점검)."""
    six = kinetics.weerts_six_step()
    k1, k5, kh = kinetics.rate_constants(T, six)
    full = replace(PRM, k5=k1, A13=k5, Ea13=0.0, AH=kh, dHH=0.0)
    for cs, ch in [(5e-3, 0.0), (5e-3, 2e-3), (1e-4, 6e-3)]:
        C = np.array([cs, 0, 0, 0, 0, ch])
        g_full = gk.surface_rates(T, C, full).si_growth
        g_six = kinetics.sih4_consumption_rate(T, cs, ch, six)
        assert float(g_full) == pytest.approx(g_six, rel=1e-12)


def test_gas4_b_reading_changes_k4():
    """표 5.4 반응 4 의 B2·B3 지수를 −2 와 +2 로 읽었을 때 k4 차이 (반응기 영향은 test_reactor_multi 에서)."""
    a, b = gk.weerts_full(0), gk.weerts_full(1)
    ratio = b.r4.k(T, 50.0) / a.r4.k(T, 50.0)
    assert 0.0 < ratio < 1.0


def test_fit_range_tags():
    assert gk.fit_range_tag(900, 100) == Confidence.LITERATURE_EXTRAPOLATION
    assert gk.fit_range_tag(900, 130) == Confidence.UNRESOLVED_HYPOTHESIS
    assert gk.fit_range_tag(850, 50) == Confidence.UNRESOLVED_HYPOTHESIS


def test_parameter_sampling_matches_table_intervals():
    tm = _v("weerts1995_6step_Tm")
    s = gk.sample_full(4000, seed=1)
    k13 = np.array([q.k13(tm) for q in s])
    inside = np.mean(np.abs(k13 - PRM.k13(tm)) <= _v("weerts1995_tab56_A13_reparam_ci95") * PRM.k13(tm) / 7.8)
    assert 0.93 < inside < 0.97
    ea = np.array([q.Ea13 for q in s])
    assert np.std(ea) == pytest.approx(10e3 / 1.96, rel=0.05)

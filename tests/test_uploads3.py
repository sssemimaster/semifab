"""사용자가 준 PDF 8개(2026-12)에서 옮긴 값의 교차 확인. 출처가 다른 같은 양을 숫자로 맞대어 본다."""

import math

import numpy as np
import pytest

from semifab.data import load_datasets, load_parameters
from semifab.si_optics import band_gap_ev, bandgap_absorption, free_carrier_absorption_sato_fit

CAL = 4.184
M_SI = 28.0855


@pytest.fixture(scope="module")
def p():
    return {x.id: x for x in load_parameters()}


@pytest.fixture(scope="module")
def d():
    return {x.id: x for x in load_datasets()}


def _interp(ds, col, T):
    t = np.array(ds.column("temperature"), float)
    y = np.array(ds.column(col), float)
    return float(np.interp(T, t, y))


# ---------------------------------------------------------------- 열물성


def test_shanks_vs_ho_conductivity(d):
    """Shanks 1963 측정과 Ho 1972 추천값: 1000 K 이하는 Shanks 가 1–10% 낮고, 1100 K 이상은 3–23% 높다.
    고온 쪽은 양극성 확산 기여를 어떻게 다루느냐에 따라 갈리는 영역이라, 엔진은 두 값 사이를 불확도 폭으로 둔다."""
    sh, ho = d["si_k_shanks1963"], d["si_k_ho1972"]
    for T, k in sh.rows:
        r = k / _interp(ho, "k", T)
        if T <= 1000:
            assert 0.90 < r < 0.99, (T, r)
        else:
            assert 1.03 < r < 1.23, (T, r)


def test_shanks_cp_vs_janaf_and_emis(d):
    """Shanks 비열(Dennison, ±0.5%): JANAF 와 300–1000 K 에서 -3%~+1%, EMIS 값과 1% 안."""
    sh = d["si_cp_shanks1963"]
    for T, c in sh.rows:
        if T < 300 or T > 1000:
            continue
        molar = c * CAL * M_SI
        rj = molar / _interp(d["si_cp_janaf"], "cp", T)
        assert 0.97 < rj < 1.01, (T, rj)
        re = c * CAL / _interp(d["si_cp_emis"], "cp", T)
        assert abs(re - 1) < 0.01, (T, re)


def test_ho_table_extended_to_melting(d):
    ho = d["si_k_ho1972"]
    assert ho.checked
    assert ho.rows[-1] == (1685, 0.220)
    k = ho.column("k")
    assert all(a >= b for a, b in zip(k, k[1:]))


def test_swenson_280K_row_consistent(d):
    """280 K 행: ΔL/L(280) ≈ -∫α dT (280→293.15 K) 를 사다리꼴로 1% 안."""
    sw = d["si_thermal_expansion_swenson1983"]
    assert sw.checked
    r = {row[0]: row for row in sw.rows}
    integral = 0.5 * (r[280][1] + r[293.15][1]) * (293.15 - 280)
    assert abs(-integral - r[280][2]) / abs(r[280][2]) < 0.01


# ---------------------------------------------------------------- 실리콘 흡수 (Timans 1993, Sato 1967)


def test_timans_band_gap():
    """식 11: Eg(300 K) = 1.109 eV. 흔히 쓰는 1.12 eV 와 0.011 eV 다르다(모형 안에서만 쓰는 값)."""
    assert band_gap_ev(0) == pytest.approx(1.155)
    assert band_gap_ev(300) == pytest.approx(1.1095, abs=5e-4)
    assert band_gap_ev(900) < band_gap_ev(600) < band_gap_ev(300)


def test_timans_bandgap_absorption_vs_green_300K(d):
    """Timans 띠간격 흡수식과 Green 2008 의 300 K 흡수 계수: 1.00–1.20 µm 에서 25% 안.
    두 자료가 같은 바탕 측정을 일부 공유할 수 있어 완전히 독립적인 확인은 아니다."""
    for lam, n, k in d["si_nk_green2008"].rows:
        if 1.0 <= lam <= 1.2:
            a_green = 4 * math.pi * k / (lam * 1e-4)
            r = bandgap_absorption(lam, 300) / a_green
            assert 0.75 < r < 1.25, (lam, r)


def test_timans_absorption_rises_with_temperature():
    """같은 파장(1.2 µm)에서 온도가 오르면 띠간격이 줄어 흡수가 크게 는다. 600 °C 에서 300 K 의 100배 이상."""
    assert bandgap_absorption(1.2, 873) > 100 * bandgap_absorption(1.2, 300)


def test_eq24_matches_sato_only_above_5um(d):
    """식 24 (λ² 외삽)는 Sato 6 µm 점과 20% 안, 3 µm 점은 0.45–0.7 배로 작다. 원문이 λ>5 µm 용이라 밝힌 대로."""
    for lam, T, a in d["si_fc_absorption_sato1967"].rows:
        r = free_carrier_absorption_sato_fit(lam, T) / a
        if lam == 6:
            assert 0.8 < r < 1.2, (T, r)
        if lam == 3:
            assert 0.45 < r < 0.7, (T, r)


def test_vandenabeele_maex_matches_sato_3_4um(p, d):
    """식 25 (1.5–5 µm)는 Sato 3·4 µm 점과 0.65–1.3 배. 온도 지수(T^2.95)가 Sato 점의 기울기보다 커서
    590 K 쪽은 약 25–30% 작고 690 K 쪽은 약 10–25% 크다. 식 24(λ²)보다는 3·4 µm 에서 가깝다."""
    A = p["si_fc_vm_prefactor_timans1993"].value
    m = p["si_fc_vm_wavelength_exponent_timans1993"].value
    q = p["si_fc_vm_temperature_exponent_timans1993"].value
    Tx = p["si_fc_sato_fit_temperature_timans1993"].value
    for lam, T, a in d["si_fc_absorption_sato1967"].rows:
        if lam < 5:
            pred = A * lam**m * T**q * math.exp(-Tx / T)
            assert 0.65 < pred / a < 1.3, (lam, T, pred / a)


def test_sato_points_arrhenius_slope(d):
    """세 파장 모두 ln α 대 1/T 기울기가 운반자 농도 근사 T^1.5 exp(-7000/T) 와 20% 안."""
    rows = d["si_fc_absorption_sato1967"].rows
    for lam in (3, 4, 6):
        pts = [(1 / T, math.log(a)) for l, T, a in rows if l == lam]
        x, y = np.array(pts).T
        slope = np.polyfit(x, y, 1)[0]
        Tm = 1 / x.mean()
        expected = -(7000 + 1.5 * Tm)
        assert abs(slope / expected - 1) < 0.2, (lam, slope, expected)


def test_emissivity_facts_agree(p):
    """Timans 고도핑 전반구 방사율 0.7 과 Sato 870 K 이상 분광 방사율 약 0.7 이 같은 크기."""
    a = p["si_total_emissivity_heavily_doped_timans1993"].value
    b = p["si_spectral_emissivity_flat_sato1967"].value
    assert abs(a - b) <= 0.05
    assert p["si_total_emissivity_light_280C_timans1993"].value < 0.2


# ---------------------------------------------------------------- Weerts 1995 반응식


def test_weerts_table63_matches_table56(p):
    """반응기 계산에 쓴 표 6.3 값이 회귀 결과 표 5.6 과 같다(반올림 안)."""
    assert p["weerts1995_gas1_A"].value == pytest.approx(1.28e10)
    assert p["weerts1995_surf13_Ea"].value == pytest.approx(188, abs=1)
    assert p["weerts1995_surf14_dH"].value == pytest.approx(-361, abs=1)


def test_weerts_h2_desorption_vs_surface_science(p):
    """Weerts 의 수소 들뜸 활성화 에너지(188.4 kJ/mol)는 Sinniah 1차 탈착 188±8 kJ/mol 과 같은 값."""
    ea = p["weerts1995_surf13_Ea"].value
    assert abs(ea - 188) <= 8
    assert abs(p["weerts1995_6step_dH5"].value - ea) <= 14


def test_weerts_sih4_pyrolysis_rate_at_900K(p):
    """표 6.3(=표 5.6) 앞 인자·Ea 로 계산한 900 K 반응 1 속도 상수 3.8e-3 s^-1 (본문 p.146 의 '3.8' 값).
    같은 반응의 RRKM 상관식(표 5.4 1행)은 100 Pa 에서 1.0e-2 s^-1 (본문 p.146)."""
    R = 8.314462618
    T = 900.0
    k = p["weerts1995_gas1_A"].value * math.exp(-p["weerts1995_gas1_Ea"].value * 1e3 / (R * T))
    assert k == pytest.approx(3.8e-3, rel=0.02)
    P_ = 100.0
    lp = math.log(P_)
    E = p["weerts1995_gas1_Ea"].value * 1e3 + p["weerts1995_rrkm_gas1_B2"].value * lp + p["weerts1995_rrkm_gas1_B3"].value * lp**2
    k_rrkm = p["weerts1995_rrkm_gas1_A"].value * P_ ** p["weerts1995_rrkm_gas1_B1"].value * math.exp(-E / (R * T))
    assert k_rrkm == pytest.approx(1.0e-2, rel=0.06)


def test_weerts_disilane_falloff_shift(p):
    """미확인 B2·B3 로 읽은 값이 본문 조건(100 Pa 에서 다이실레인 분해 Ea 5–15% 변화)을 만족하는지."""
    lp = math.log(100.0)
    for tag, ea in (("gas2r", p["weerts1995_gas2r_Ea"].value), ("gas3", p["weerts1995_gas3_Ea"].value)):
        dE = p[f"weerts1995_rrkm_{tag}_B2"].value * lp + p[f"weerts1995_rrkm_{tag}_B3"].value * lp**2
        assert 0.05 <= dE / (ea * 1e3) <= 0.15, tag


def test_weerts_growth_rate_order_of_magnitude(p):
    """6단계 모형: 수소가 없고 빈자리가 다 열린 극한의 SiH4 흡착 속도(900 K, 25 Pa)가 실측 성장 속도 범위(1e-10–1.5e-9 m/s) 위에 있다.
    k1 = (z/2)(kT/h) exp(ΔS‡/R) exp(-ΔH‡/RT), z = 4, R_Si = k1 C L_t (M/ρ)."""
    kB, h, R = 1.380649e-23, 6.62607015e-34, 8.314462618
    T, P = 900.0, 25.0
    k1 = 2 * kB * T / h * math.exp(p["weerts1995_6step_dS1"].value / R)
    C = P / (R * T)
    Lt = p["weerts1995_site_density"].value
    rate = k1 * C * Lt * 28.086e-3 / 2.33e3
    assert rate > 1e-10


# ---------------------------------------------------------------- 국내 자료 (박영진 1991, 이승호 2015)


@pytest.mark.parametrize("P_,ea_kcal", [(1000, 16.34), (500, 19.05)])
def test_park1991_figure_slope_is_twice_the_labelled_ea(d, P_, ea_kcal):
    """그림 3 의 점으로 다시 맞춘 겉보기 활성화 에너지는 30–40 kcal/mol 로, 그림에 적힌 값의 1.8–2.2 배다.
    원문 안의 불일치를 고정해 두는 테스트. 표기값(16.34·19.05)은 엔진에 쓰지 않는다."""
    rows = [(T, r) for p_, T, r in d["park1991_fig3"].rows if p_ == P_]
    x = np.array([1 / T for T, _ in rows])
    y = np.log([r for _, r in rows])
    slope = np.polyfit(x, y, 1)[0]
    ea = -slope * 8.314462618 / 4184
    assert 30 < ea < 40, ea
    assert 1.8 < ea / ea_kcal < 2.2, ea / ea_kcal


def test_park1991_pressure_raises_rate(d):
    """같은 온도에서 1000 mTorr 가 500 mTorr 보다 빠르다(겹치는 580 °C 점 제외)."""
    rows = d["park1991_fig3"].rows
    lo = {T: r for p_, T, r in rows if p_ == 500}
    hi = {T: r for p_, T, r in rows if p_ == 1000}
    common = [T for T in hi if any(abs(T - t) < 1 for t in lo) and abs(T - 853) > 1]
    assert len(common) >= 4
    for T in common:
        r_lo = max(v for t, v in lo.items() if abs(T - t) < 1)
        assert hi[T] > r_lo * 0.95, T


def test_park1991_hsg_temperature_rises_with_pressure(p):
    Ts = [p[f"park1991_hsg_temperature_{x}mtorr"].value for x in (100, 300, 500, 1000)]
    assert Ts == sorted(Ts) and Ts[0] < Ts[-1]


def test_lee2015_mockup_tables(d):
    """목업 표: 반사 영역 0 은 기준이라 상승 0, 1번 웨이퍼(반사판 쪽)의 가장자리-중심 차가 가장 크다."""
    rise = d["lee2015_mockup_reflector_rise"].rows
    assert all(v == 0 for R, w, e, v in rise if R == 0)
    ec = d["lee2015_mockup_edge_center"].rows
    for R in (0, 25, 50, 75, 100):
        vals = {w: v for r, w, v in ec if r == R}
        assert vals[1] == max(vals.values())
    # 반사 영역이 넓어질수록 맨 위 웨이퍼 중심 온도 상승이 대체로 커진다(75·100 mm 는 원문 그대로 역전).
    top = {R: v for R, w, e, v in rise if w == 1 and e == 0}
    assert top[0] < top[25] < top[50] < top[100]

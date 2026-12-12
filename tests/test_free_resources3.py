"""셋째 무료 자료 묶음의 교차 확인: 서로 다른 출처가 같은 양을 얼마나 비슷하게 주는지 숫자로 고정한다."""

import math

import numpy as np
import pytest

from semifab.data import load_datasets, load_parameters
from semifab.radiation import wafer_to_neighbor

R = 8.314462618
CAL = 4.184


@pytest.fixture(scope="module")
def p():
    return {x.id: x for x in load_parameters()}


@pytest.fixture(scope="module")
def d():
    return {x.id: x for x in load_datasets()}


def _ppds(ds, code, T):
    row = next(r for r in ds.rows if r[0] == code)
    return sum(c * T**i for i, c in enumerate(row[1:]))


# ---------------------------------------------------------------- 열역학


def test_janaf_table_vs_nasa7(d):
    """JANAF H-093 표(검색 발췌)와 NASA 7계수식(Cantera 파일)이 300–1000 K 에서 Cp 0.5%, S 0.2%, H 1% 안."""
    a = next(r for r in d["nasa7_sih4_mcbride"].rows if r[0] == 300)[2:9]

    def cp(T):
        return R * (a[0] + a[1] * T + a[2] * T**2 + a[3] * T**3 + a[4] * T**4)

    def h(T):
        return R * T * (a[0] + a[1] * T / 2 + a[2] * T**2 / 3 + a[3] * T**3 / 4 + a[4] * T**4 / 5 + a[5] / T)

    def s(T):
        return R * (a[0] * math.log(T) + a[1] * T + a[2] * T**2 / 2 + a[3] * T**3 / 3 + a[4] * T**4 / 4 + a[6])

    for T, cpj, sj, dhj in d["sih4_janaf_h093"].rows:
        if T > 1000:
            continue
        assert cp(T) == pytest.approx(cpj, rel=5e-3)
        assert s(T) == pytest.approx(sj, rel=2e-3)
        if T > 350:
            assert (h(T) - h(298.15)) / 1000 == pytest.approx(dhj, rel=1e-2)


def test_mks_silane_factor_matches_patent(d, p):
    """MKS 표의 SiH4 보정 계수 0.60 = US4897360 특허의 0.6."""
    row = next(r for r in d["mks_mfc_gas_correction"].rows if r[0] == 1)
    assert row[3] == pytest.approx(p["us4897360_silane_mfc_correction_factor"].value)


@pytest.mark.parametrize("code,M", [(1, 32.117), (2, 2.016), (3, 28.014), (4, 4.0026), (5, 39.948)])
def test_mks_density_is_ideal_gas_at_0C(d, code, M):
    """MKS 표 밀도 = M / 22.414 L/mol (0 °C, 1 atm 이상기체) 0.5% 안 — 표 옮김에 오타가 없다는 확인."""
    row = next(r for r in d["mks_mfc_gas_correction"].rows if r[0] == code)
    assert row[2] == pytest.approx(M / 22.414, rel=5e-3)


def test_mks_silane_cp_is_janaf_298(d, p):
    """MKS 표의 SiH4 비열 0.3189 cal/(g K) 은 JANAF 298 K 값과 0.2% 안. 표 머리말의 0 °C 기준과는 맞지 않는다(0 °C 라면 약 5% 작다)."""
    row = next(r for r in d["mks_mfc_gas_correction"].rows if r[0] == 1)
    cp_molar = row[1] * CAL * 32.117
    assert cp_molar == pytest.approx(p["sih4_cp_298_janaf"].value, rel=2e-3)


# ---------------------------------------------------------------- 실레인 수송 물성


def test_silane_viscosity_vdi_vs_airliquide(d, p):
    mu = _ppds(d["vdi_ppds_gas_viscosity"], 1, 273.15)
    assert mu == pytest.approx(p["sih4_viscosity_0c_airliquide"].value, rel=0.02)


def test_silane_conductivity_vdi_vs_airliquide(d, p):
    k = _ppds(d["vdi_ppds_gas_thermal_conductivity"], 1, 273.15)
    assert k * 1000 == pytest.approx(p["sih4_thermal_conductivity_0c_airliquide"].value, rel=0.05)


def test_silane_critical_point_two_sources(p):
    assert p["sih4_critical_temperature_airliquide"].value + 273.15 == pytest.approx(
        p["sih4_critical_temperature_yaws"].value, abs=0.1
    )


# ---------------------------------------------------------------- 실리콘 열물성


def test_swenson_table_self_consistent(d):
    """선팽창 계수를 293.15 K 부터 적분한 값이 표의 ΔL/L 과 1% (또는 3 ppm) 안 — 옮겨 적은 두 열이 서로 맞는다."""
    ds = d["si_thermal_expansion_swenson1983"]
    T = np.array(ds.column("temperature"))
    a = np.array(ds.column("alpha"))
    dl = np.array(ds.column("dL_over_L20"))
    keep = T >= 293.15  # 280 K 행은 test_uploads3 에서 따로 확인
    T, a, dl = T[keep], a[keep], dl[keep]
    integ = np.concatenate([[0.0], np.cumsum(0.5 * (a[1:] + a[:-1]) * np.diff(T))])
    for x, y in zip(integ[1:], dl[1:]):
        assert abs(x - y) <= max(0.01 * y, 3.0)


def test_si_conductivity_table_smooth(d):
    """Ho 1972 Si 열전도: 온도에 따라 줄고(1673–1685 K 두 행은 같은 0.220), log k 가 log T 에 대해 매끄럽다(이웃 두 점 보간과 3% 안) — 옮김 오타 검출."""
    ds = d["si_k_ho1972"]
    T = np.log(ds.column("temperature"))
    k = np.log(ds.column("k"))
    assert np.all(np.diff(k) <= 0)
    for i in range(1, len(T) - 1):
        guess = k[i - 1] + (k[i + 1] - k[i - 1]) * (T[i] - T[i - 1]) / (T[i + 1] - T[i - 1])
        assert abs(math.exp(k[i] - guess) - 1) < 0.03


def test_si_vs_quartz_expansion_mismatch(d, p):
    """600 K 에서 Si 선팽창(약 3.8e-6 /K)은 석영 평균값(0.54e-6 /K)의 5배 이상 — 보트 슬롯과 웨이퍼의 열팽창 차이."""
    ds = d["si_thermal_expansion_swenson1983"]
    a_si = float(np.interp(600, ds.column("temperature"), ds.column("alpha")))
    assert a_si / p["fused_silica_mean_cte_0_600C_heraeus"].value > 5


# ---------------------------------------------------------------- 석영·단열재


def test_quartz_conductivity_two_sources(d):
    """Heraeus 데이터시트와 Carwile & Hoge 선정값: 20–387 °C 겹치는 구간에서 15% 안."""
    he = d["fused_silica_k_heraeus"]
    ch = d["fused_silica_k_carwile_hoge"]
    T_ch = np.array(ch.column("temperature"))
    k_ch = np.array(ch.column("k")) * CAL * 100  # cal/(cm s K) -> W/(m K)
    for Tc, k in zip(he.column("temperature"), he.column("k")):
        TK = Tc + 273.15
        if T_ch.min() <= TK <= T_ch.max():
            assert k == pytest.approx(float(np.interp(TK, T_ch, k_ch)), rel=0.15)


def test_opaque_quartz_conducts_less_at_room_temperature(d):
    assert d["opaque_quartz_om100"].rows[0][1] < d["fused_silica_k_heraeus"].rows[0][1]


def test_fiber_insulation_conductivity_rises_with_T(d):
    ds = d["fibrothal_fiber_k"]
    for code in {r[0] for r in ds.rows}:
        k = [r[2] for r in sorted((r for r in ds.rows if r[0] == code), key=lambda r: r[1])]
        assert all(b >= a for a, b in zip(k, k[1:]))
    # 600 °C 에서 단열재 열전도는 석영의 1/10 보다 작다
    k600 = [r[2] for r in ds.rows if r[1] == 600]
    assert max(k600) < 0.1 * 1.84


# ---------------------------------------------------------------- 광학 상수


def _sel(ds, T):
    r = np.array([x for x in ds.rows if abs(x[0] - T) < 1])
    return r[:, 1], r[:, 2], r[:, 3]


@pytest.mark.parametrize("wl", [0.4, 0.5, 0.6])
def test_si_n_three_tables_agree(d, wl):
    """실온 c-Si 굴절률 n: Vuye 1993, Šik 1998, Green 2008 이 1.5% 안."""
    wv, nv, _ = _sel(d["si_nk_vuye1993"], 293.15)
    ws, ns, _ = _sel(d["si_nk_sik1998"], 298.15)
    g = np.array(d["si_nk_green2008"].rows)
    vals = [np.interp(wl, wv, nv), np.interp(wl, ws, ns), np.interp(wl, g[:, 0], g[:, 1])]
    assert max(vals) / min(vals) < 1.015


def test_si_weak_absorption_k_spread(d):
    """실온 0.6 um 의 k: Šik/Green 약 4배, Green/Vuye 약 8배. 약한 흡수 구간의 타원계 k 는 그대로 쓰지 않는다."""
    wv, _, kv = _sel(d["si_nk_vuye1993"], 293.15)
    ws, _, ks = _sel(d["si_nk_sik1998"], 298.15)
    g = np.array(d["si_nk_green2008"].rows)
    k_green = np.interp(0.6, g[:, 0], g[:, 2])
    assert np.interp(0.6, ws, ks) / k_green > 3
    assert k_green / np.interp(0.6, wv, kv) > 5
    # Green 의 k 로 계산한 흡수 길이 lambda/(4 pi k) 는 약 2.4 um
    assert 0.6 / (4 * math.pi * k_green) == pytest.approx(2.4, rel=0.1)


def test_amorphous_si_absorbs_more_than_crystal(d):
    """같은 0.6 um 에서 a-Si 의 k 는 c-Si(Green) 의 10배 이상 — 비정질/결정 막을 광학적으로 구분할 근거."""
    a = np.array(d["asi_nk_pierce1972"].rows)
    g = np.array(d["si_nk_green2008"].rows)
    assert np.interp(0.6, a[:, 0], a[:, 2]) > 10 * np.interp(0.6, g[:, 0], g[:, 2])


# ---------------------------------------------------------------- 형상·막 구조


def test_vertical_300mm_stack_radiation(p):
    """300 mm 웨이퍼, 간격 6–10 mm: 웨이퍼 한 면이 이웃 웨이퍼를 보는 비율이 0.93 이상(150 mm·4.79 mm 수평로와 비슷한 수준)."""
    lo, hi = p["us11450542_wafer_pitch_vertical"].value
    for pitch_mm in (lo, hi):
        assert wafer_to_neighbor(0.15, pitch_mm / 1000) > 0.93


def test_two_labs_tensile_window(p):
    """Berkeley(Krulevitch)와 Ford(Hangas)가 보고한 인장 응력 증착 온도가 10 °C 안."""
    assert abs(p["poly_tensile_amorphous_crystallize_T_krulevitch"].value - p["poly_tensile_window_T_hangas"].value) <= 10

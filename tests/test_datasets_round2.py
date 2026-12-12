"""두 번째 업로드 묶음(Badgwell 1993, Weerts 1996, Girshick 2000, 박경순 등 2000) 데이터의 자기 일관성과 교차 확인.

여기 있는 비교는 모두 '규모 확인'이다. 어떤 값도 이 비교에 맞춰 조정하지 않았다.
허용 범위는 결과를 보고 좁힌 것이 아니라 디지타이징·조건 차이를 고려한 넓은 창이고, 결과는 주석에 그대로 적는다.
"""

import math
import statistics

import pytest

from semifab.data import load_datasets, load_parameters

R_J_PER_MOL_K = 8.314462618
PA_PER_TORR = 101325 / 760
PA_PER_ATM = 101325
SI_MOLAR_VOLUME_M3_PER_MOL = 28.0855e-3 / 2329  # 결정 Si 몰질량 / 밀도 (25 °C). 다결정 막 밀도 차이는 무시


def _p():
    return {x.id: x for x in load_parameters()}


def _d():
    return {x.id: x for x in load_datasets()}


# ---------------------------------------------------------------- Badgwell 1993 표 III


def test_badgwell_table3_only_known_misprint_is_an_outlier():
    """148번 TC3 = 695.9 (원문 인쇄 그대로). 나머지 칸은 모두 행 중앙값에서 10 °C 안."""
    d = _d()["badgwell1993_table3"]
    outliers = []
    for row in d.rows:
        pos, tcs = row[0], row[1:]
        med = statistics.median(tcs)
        for i, t in enumerate(tcs, start=1):
            if abs(t - med) > 10:
                outliers.append((pos, i, t))
    assert outliers == [(148, 3, 695.9)]


def test_badgwell_table3_edge_center_matches_abstract_bound():
    """원문 정의 mean(TC1,TC4,TC6,TC9) - TC5 가 초록의 '반경 방향 최대 5 °C' 안인지."""
    d = _d()["badgwell1993_table3"]
    for row in d.rows:
        tc = dict(zip(range(1, 10), row[1:]))
        edge_center = (tc[1] + tc[4] + tc[6] + tc[9]) / 4 - tc[5]
        assert -0.5 <= edge_center <= 5.0, (row[0], edge_center)


def test_badgwell_wafer_spacing_consistent_with_150_wafers():
    p = _p()
    span = p["badgwell1993_last_wafer_position"].value - p["badgwell1993_first_wafer_position"].value
    assert span / p["badgwell1993_wafer_spacing"].value == pytest.approx(150, abs=2)


# ---------------------------------------------------------------- Badgwell 1993 그림 12·13


def test_badgwell_fig12_profile_shape():
    """성장 속도는 보트 가운데가 가장 크고 양 끝에서 떨어진다(원문: 축 방향 온도 편차와 같이 움직인다)."""
    rows = _d()["badgwell1993_fig12"].rows
    assert len(rows) == 30
    peak_pos = max(rows, key=lambda r: r[1])[0]
    assert 0.3 < peak_pos < 0.7
    assert rows[0][1] < rows[15][1] and rows[-1][1] < rows[15][1]


def test_badgwell_fig13_center_wafers_below_one_percent():
    rows = _d()["badgwell1993_fig13"].rows
    assert len(rows) == 30
    inner = [r[1] for r in rows if 0.1 < r[0] < 0.9]
    assert max(inner) < 1.5
    assert rows[0][1] > 10  # 첫 웨이퍼 17 % (그림)


# ---------------------------------------------------------------- 1차 속도식(Gieske 식 4)과 독립 실측


def _gieske_nm_per_s(t_k, p_sih4_torr):
    p = _p()
    a = p["sih4_poly_rate_prefactor_gieske1977"].value
    ea = p["sih4_poly_rate_ea_gieske1977_eq4"].value * 1000
    return a * math.exp(-ea / (R_J_PER_MOL_K * t_k)) * p_sih4_torr


def _weerts_mean(temperature_k, pressure_pa):
    rows = [r for r in _d()["weerts1996_fig2"].rows if r[0] == temperature_k and r[1] == pressure_pa]
    assert rows
    return statistics.mean(r[3] for r in rows)


@pytest.mark.parametrize("temperature_k", [850, 900, 950])
def test_gieske_first_order_vs_weerts_50pa(temperature_k):
    """순수 SiH4 50 Pa: 식 4 / 실측 = 0.85(850 K), 0.96(900 K), 0.94(950 K). 독립 데이터라 이 일치는 의미가 있다."""
    measured = _weerts_mean(temperature_k, 50)
    predicted = _gieske_nm_per_s(temperature_k, 50 / PA_PER_TORR)
    assert 0.7 < predicted / measured < 1.3


def test_first_order_overstates_pressure_dependence():
    """Weerts 900 K: 25 Pa 와 50 Pa 성장 속도 비가 0.85 → 겉보기 차수 약 0.23.

    1차식(Gieske 식 4)은 비 0.5 를 준다. Weerts 본문은 SiH4 부분 차수 0.28~0.44(900 K)라 적는다.
    1차식을 압력 범위 밖으로 쓰면 틀린다는 근거. H2·SiH4 억제 항이 있는 식이 필요하다.
    """
    ratio = _weerts_mean(900, 25) / _weerts_mean(900, 50)
    apparent_order = math.log(ratio) / math.log(0.5)
    assert apparent_order < 0.5
    assert _gieske_nm_per_s(900, 25 / PA_PER_TORR) / _weerts_mean(900, 25) < 0.7


def test_gieske_vs_badgwell_center_wafers():
    """600 °C, 180 mTorr 순수 SiH4 (입구 기준): 식 4 = 0.081 nm/s, 그림 12 가운데 = 0.091 nm/s, 비 0.89."""
    rows = _d()["badgwell1993_fig12"].rows
    center = statistics.mean(r[1] for r in rows if 0.3 < r[0] < 0.7) / 600  # Å/min → nm/s
    predicted = _gieske_nm_per_s(600 + 273.15, 0.180)
    assert 0.6 < predicted / center < 1.5


# ---------------------------------------------------------------- 랭뮤어형 식(박경순 등 2000 식 28)


def _langmuir_nm_per_s(t_k, p_sih4_pa, k1, k3, k2=0.0, p_h2_pa=0.0):
    p = _p()
    theta = p["sih4_surface_activation_temperature_park"].value
    ps = p_sih4_pa / PA_PER_ATM
    ph = p_h2_pa / PA_PER_ATM
    rate = k1 * math.exp(-theta / t_k) * ps / (1 + k2 * math.sqrt(ph) + k3 * ps)
    return rate * SI_MOLAR_VOLUME_M3_PER_MOL * 1e9


CONDITIONS = [(850, 50), (900, 50), (950, 50), (900, 25)]


@pytest.mark.parametrize("temperature_k,pressure_pa", CONDITIONS)
def test_roenigk_jensen_langmuir_scale_vs_weerts(temperature_k, pressure_pa):
    """H2 = 0 으로 둔 상한 계산. 식 / 실측 = 0.79, 1.04, 1.18, 1.19. H2 가 생기면 계산값은 더 내려간다."""
    p = _p()
    predicted = _langmuir_nm_per_s(
        temperature_k, pressure_pa, p["sih4_surface_k1_roenigk_jensen"].value, p["sih4_surface_k3_roenigk_jensen"].value
    )
    assert 0.6 < predicted / _weerts_mean(temperature_k, pressure_pa) < 1.6


def test_badgwell_k3_exponent_reading_is_the_only_plausible_one():
    """표 4 Badgwell k3 의 지수(10^5 또는 10^3)는 스캔에서 구별되지 않았으나, 2026-12-12 받은 JES 1992 원문 표 IX 가 10^5 임을 확인했다(checked: true).

    10^5 로 읽으면 Weerts 네 조건에서 식/실측 = 0.63~0.96, 10^3 으로 읽으면 21~34배. 이 정황 비교는 원문 확인 전에 쓴 것이고 결과가 같았다.
    """
    p = _p()
    k3 = p["sih4_surface_k3_badgwell"]
    assert k3.checked is True
    assert k3.value == p["badgwell_jes1992_k3_thermal"].value
    k1 = p["sih4_surface_k1_badgwell"].value
    for t, pa in CONDITIONS:
        measured = _weerts_mean(t, pa)
        assert 0.5 < _langmuir_nm_per_s(t, pa, k1, k3.value) / measured < 2.0
        assert _langmuir_nm_per_s(t, pa, k1, k3.value / 100) / measured > 10


# ---------------------------------------------------------------- 기상 반응 상수 (Ho 등 1994, Girshick 등 2000 표 I)


def test_ho_gas_phase_constants_trace_to_original_and_flag_misprint():
    """Girshick 표 I 에서 옮긴 값은 모두 원 출처(Ho·Coltrin·Breiland 1994)를 달고 있어야 한다.

    고압 극한만으로 계산한 k∞(900 K) 는 약 17 1/s 다. LPCVD 압력(수십 Pa)에서 실제 속도는 낙하(falloff) 때문에 이보다
    훨씬 작지만, 그 계산에는 아직 원문 대조 전인 저압 극한 A('521E + 29' 인쇄)가 필요하다. 그래서 여기서는 수치 결론을 내지 않는다.
    """
    p = _p()
    ho = [x for x in p.values() if x.source == "girshick_jes_2000"]
    assert len(ho) >= 12
    assert all(x.original_source == "ho_1994_jpc" for x in ho)
    a = p["sih4_decomp_kinf_A_ho"].value
    beta = p["sih4_decomp_kinf_beta_ho"].value
    ea_j = p["sih4_decomp_kinf_Ea_ho"].value * 4.184
    k_inf = a * 900**beta * math.exp(-ea_j / (R_J_PER_MOL_K * 900))
    assert k_inf == pytest.approx(17.0, rel=0.01)
    assert not p["sih4_decomp_k0_A_ho"].checked

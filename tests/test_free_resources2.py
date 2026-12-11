"""둘째 무료 자료 묶음(공개 패키지·데이터베이스·Cantera 메커니즘)의 교차 확인.

각 테스트는 '서로 다른 출처가 같은 물리량을 얼마나 비슷하게 주는가' 를 숫자로 고정한다.
틀린 값을 맞는 것처럼 고치는 테스트가 아니라, 차이의 크기를 기록해 불확도 계산의 근거로 삼는 테스트다.
"""

import math
from pathlib import Path

import pytest

from semifab.data import load_datasets, load_parameters

R = 8.314462618  # J/(mol K)
CAL = 4.184
TORR = 133.322368
ROOT = Path(__file__).resolve().parents[1]
MECH = ROOT / "data" / "mechanisms" / "sandia_silane_ho1994.yaml"


@pytest.fixture(scope="module")
def p():
    return {x.id: x for x in load_parameters()}


@pytest.fixture(scope="module")
def d():
    return {x.id: x for x in load_datasets()}


def _ppds(ds, code, T):
    row = next(r for r in ds.rows if r[0] == code)
    return sum(c * T**i for i, c in enumerate(row[1:]))


def _omega_mu(t_star):
    # Neufeld, Janzen, Aziz (1972) 충돌 적분 근사, Poling 5판 식 (9-4.3)
    return 1.16145 * t_star**-0.14874 + 0.52487 * math.exp(-0.77320 * t_star) + 2.16178 * math.exp(-2.43787 * t_star)


def _chapman_enskog_mu(M_g_mol, T, sigma_A, eps_K):
    return 2.6693e-6 * math.sqrt(M_g_mol * T) / (sigma_A**2 * _omega_mu(T / eps_K))  # Pa s


# ---------------------------------------------------------------- 수송 물성


def test_lj_two_paths_agree(p):
    """Park 2000 이 쓴 SiH4 LJ 값과 Poling 표(chemicals 패키지) 값이 같다."""
    assert p["sih4_lj_sigma_poling"].value == pytest.approx(p["sih4_lj_sigma_park"].value)
    assert p["sih4_lj_epsilon_poling"].value == pytest.approx(p["sih4_lj_epsilon_park"].value)
    assert p["h2_lj_sigma_poling"].value == pytest.approx(p["h2_lj_sigma_park"].value)


@pytest.mark.parametrize(
    "code,sp,M,tol",
    [(1, "sih4", 32.117, 0.15), (2, "h2", 2.016, 0.05), (3, "n2", 28.014, 0.05), (4, "he", 4.0026, 0.05)],
)
def test_viscosity_vdi_vs_chapman_enskog(d, p, code, sp, M, tol):
    """VDI 다항식 점도와 LJ 상수로 계산한 Chapman–Enskog 점도.

    H2·N2·He 는 5% 안에서 맞는다. SiH4 는 VDI 가 1차식뿐이고 LJ 상수가 점도 실측에서 나온 것이 아니라 약 10% 차이가 난다.
    이 10% 가 실레인 점도의 현재 불확도 크기다.
    """
    T = 873.15
    mu_vdi = _ppds(d["vdi_ppds_gas_viscosity"], code, T)
    mu_ce = _chapman_enskog_mu(M, T, p[f"{sp}_lj_sigma_poling"].value, p[f"{sp}_lj_epsilon_poling"].value)
    assert abs(mu_vdi / mu_ce - 1) < tol


def test_vdi_silane_row_is_silane(d):
    """CAS 가 잘못 적힌 VDI 'Silane' 행이 실제로 실레인 값인지: 원소 규소 증기라면 점도 다항식이 있을 리 없고,
    600 °C 값이 다른 다원자 기체와 같은 크기(2–4e-5 Pa s)여야 한다."""
    mu = _ppds(d["vdi_ppds_gas_viscosity"], 1, 873.15)
    assert 2.5e-5 < mu < 3.5e-5


def test_sih4_thermal_conductivity_vdi_vs_badgwell(d, p):
    """VDI SiH4 열전도(615 °C)와 Badgwell 1993 의 Svehla 기반 추정값: 약 10% 차이."""
    k_vdi = _ppds(d["vdi_ppds_gas_thermal_conductivity"], 1, 888.15)
    k_bw = p["sih4_thermal_conductivity_badgwell"].value * CAL * 100  # cal/(cm s K) -> W/(m K)
    assert 0.0 < k_vdi / k_bw - 1 < 0.15


# ---------------------------------------------------------------- 열물성


def test_si_cp_emis_vs_janaf(d):
    """결정 Si 비열: EMIS 추천값과 JANAF 는 300–1200 K 에서 3% 안."""
    janaf = d["si_cp_janaf"]
    emis = d["si_cp_emis"]
    Tj, cj = janaf.column("temperature"), janaf.column("cp")
    for T, c in zip(emis.column("temperature"), emis.column("cp")):
        cj_T = float(__import__("numpy").interp(T, Tj, cj))
        assert abs(c * 28.0855 / cj_T - 1) < 0.03


def test_sih4_entropy_nasa_vs_janaf(d, p):
    a = d["nasa7_sih4_mcbride"]
    row = next(r for r in a.rows if r[0] == 300)  # 300–1000 K 계수
    a1, a2, a3, a4, a5, _a6, a7 = row[2:9]  # 표 하한 300 K 바로 아래(298.15 K)는 같은 다항식을 쓴다
    T = 298.15
    s_R = a1 * math.log(T) + a2 * T + a3 * T**2 / 2 + a4 * T**3 / 3 + a5 * T**4 / 4 + a7
    assert s_R * R == pytest.approx(p["sih4_S0_298_janaf"].value, rel=2e-3)


def test_ideal_gas_is_fine(p):
    """공정 온도는 SiH4·Si2H6 임계 온도의 2배 이상, 압력(1 Torr 이하)은 임계 압력의 1e-4 미만: 이상기체 가정의 오차는 무시할 만하다."""
    T, P = 873.15, 1.0 * TORR
    for sp in ("sih4", "si2h6"):
        assert T / p[f"{sp}_critical_temperature_yaws"].value > 2
        assert P / (p[f"{sp}_critical_pressure_yaws"].value * 1e6) < 1e-4


def test_fused_silica_k_two_sources_differ(d, p):
    """실온 석영 열전도: Carwile & Hoge 선정값과 Wray & Connolly 측정의 차이(약 15%)를 기록한다."""
    ch = d["fused_silica_k_carwile_hoge"]
    k_ch_300 = float(__import__("numpy").interp(300, ch.column("temperature"), ch.column("k")))
    lo, hi = p["fused_silica_k_rt_wray"].value
    assert k_ch_300 > hi
    assert k_ch_300 / ((lo + hi) / 2) < 1.3


# ---------------------------------------------------------------- 표면: H2 탈착 문헌값의 폭


def test_h2_desorption_literature_spread(p):
    """900 K 에서 수소 탈착 1차 속도상수: Sandia 파일·Höfer·Greenlief 가 10배 넘게 갈린다.

    이 반응이 표면 수소 덮임을 정하고, 덮임이 실레인 흡착 자리를 정한다. 엔진은 하나를 고르지 않고 이 폭을 UQ 입력으로 쓴다.
    """
    T = 900.0
    sden = p["si_surface_site_density_sandia"].value
    k_sandia = p["h2_desorption_A_sandia"].value * 2 * sden * math.exp(-p["h2_desorption_Ea_sandia"].value * CAL / (R * T))
    k_hofer = p["h2_desorption_A_hofer"].value * math.exp(-p["h2_desorption_Ea_hofer"].value * 96485.33212 / (R * T))
    k_greenlief = p["h2_desorption_A_greenlief"].value * math.exp(
        -p["h2_desorption_Ea_greenlief"].value * CAL / (R * T)
    )
    ks = [k_sandia, k_hofer, k_greenlief]
    assert max(ks) / min(ks) > 10
    assert k_sandia == pytest.approx(3.05, rel=0.05)


# ---------------------------------------------------------------- 형상: Ansys 공개 예제 = Badgwell 1993 반응기


def test_chemkin_sample_geometry_is_badgwell(p):
    assert p["chemkin_sample_reactor_length"].value / 100 == pytest.approx(p["badgwell1993_reactor_length"].value, rel=0.01)
    assert p["chemkin_sample_wafer_spacing"].value / 100 == pytest.approx(p["badgwell1993_wafer_spacing"].value, rel=0.01)


# ---------------------------------------------------------------- Cantera 메커니즘 (cantera 가 있을 때만)


@pytest.fixture(scope="module")
def mech():
    ct = pytest.importorskip("cantera")
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # NASA 다항식 불연속 경고(문서화됨)
        g = ct.Solution(str(MECH), "gas")
        b = ct.Solution(str(MECH), "SI_bulk")
        s = ct.Interface(str(MECH), "SILICON", [g, b])
    return ct, g, b, s


def test_mechanism_size(mech):
    _ct, g, _b, s = mech
    assert (g.n_species, g.n_reactions) == (9, 12)
    assert s.n_reactions == 8


def test_sih4_falloff_matches_hand_troe(mech, p):
    """Cantera 가 계산한 SiH4 → SiH2 + H2 속도상수와 parameters 의 숫자로 직접 계산한 Troe 식이 같다."""
    _ct, g, _b, _s = mech
    T, P = 873.15, 0.2 * TORR
    g.TPX = T, P, "SIH4:1"
    i = next(j for j, r in enumerate(g.reactions()) if r.equation.startswith("SIH4 (+M)"))
    kf = g.forward_rate_constants[i]

    def arr(pre):
        A = p[f"sih4_decomp_{pre}_A_sandia"].value
        b = p[f"sih4_decomp_{pre}_beta_sandia"].value
        Ea = p[f"sih4_decomp_{pre}_Ea_sandia"].value * CAL
        return A * T**b * math.exp(-Ea / (R * T))

    kinf, k0 = arr("kinf"), arr("k0")  # 1/s, cm^3/(mol s)
    M = p["sih4_decomp_eff_sih4_sandia"].value * P / (R * T) * 1e-6  # mol/cm^3
    Pr = k0 * M / kinf
    a = p["sih4_decomp_troe_a_sandia"].value
    T3, T1, T2 = (p[f"sih4_decomp_troe_{k}_sandia"].value for k in ("T3", "T1", "T2"))
    Fc = (1 - a) * math.exp(-T / T3) + a * math.exp(-T / T1) + math.exp(-T2 / T)
    c, n = -0.4 - 0.67 * math.log10(Fc), 0.75 - 1.27 * math.log10(Fc)
    f1 = (math.log10(Pr) + c) / (n - 0.14 * (math.log10(Pr) + c))
    F = 10 ** (math.log10(Fc) / (1 + f1 * f1))
    k_hand = kinf * Pr / (1 + Pr) * F
    assert kf == pytest.approx(k_hand, rel=1e-6)


def test_growth_rate_scale_vs_recipe(mech, p):
    """메커니즘만으로 계산한 무고갈 성장 속도(620 °C, 250 mTorr 순수 SiH4)와 Berkeley Tystar15 레시피 목표 속도.

    레시피는 실제 공정 목표값(3300 Å / 30 min = 11 nm/min)이다. 고갈·온도 분포가 없는 0차원 계산이라 2배 안이면 통과로 둔다.
    """
    _ct, g, _b, s = mech
    T, P = 893.15, 0.250 * TORR
    g.TPX = T, P, "SIH4:1"
    s.TP = T, P
    s.advance_coverages(100.0)
    rate = -s.net_production_rates[s.kinetics_species_index("SIH4")]  # kmol/(m^2 s)
    growth_nm_min = rate * 28.0855 / 2330 * 1e9 * 60
    rec = p["berkeley_tystar15_target_thickness"]
    target = rec.value * 0.1 / (rec.conditions["deposition_time_s"] / 60)
    assert 0.5 < growth_nm_min / target < 2.0

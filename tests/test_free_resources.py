"""무료 공개 자료(전자 메커니즘 파일, NASA/JANAF 열역학, 클린룸 레시피)에서 옮긴 값의 일관성 검사."""

import math

import pytest

from semifab.data import load_datasets, load_parameters, load_sources

R = 8.314462618  # J/(mol K)


@pytest.fixture(scope="module")
def P():
    return {p.id: p for p in load_parameters()}


def _nasa(row, T):
    _, _, a1, a2, a3, a4, a5, a6, _ = row
    cp = R * (a1 + a2 * T + a3 * T**2 + a4 * T**3 + a5 * T**4)
    h = R * T * (a1 + a2 * T / 2 + a3 * T**2 / 3 + a4 * T**3 / 4 + a5 * T**4 / 5 + a6 / T)
    return cp, h


def test_nasa_sih4_matches_janaf(P):
    ds = {d.id: d for d in load_datasets()}["nasa7_sih4_mcbride"]
    cp, h = _nasa(ds.rows[0], 298.15)
    assert cp == pytest.approx(P["sih4_cp_298_janaf"].value, rel=1e-3)
    assert h / 1000 == pytest.approx(P["sih4_dHf_298_janaf"].value, abs=0.05)


def test_nasa_sih4_continuous_at_1000K():
    ds = {d.id: d for d in load_datasets()}["nasa7_sih4_mcbride"]
    lo, hi = (_nasa(r, 1000.0) for r in ds.rows)
    assert lo[0] == pytest.approx(hi[0], rel=2e-3)
    assert lo[1] == pytest.approx(hi[1], rel=2e-3)


def test_sandia_file_confirms_girshick_reading(P):
    """Girshick 표 I 의 '521E + 29' 를 5.21E+29 로 읽은 것이 전자 파일 0.5214E30 과 맞는지."""
    printed = P["sih4_decomp_k0_A_ho"]
    file_value = P["sih4_decomp_k0_A_sandia"]
    assert file_value.checked and not printed.checked
    assert printed.value == pytest.approx(file_value.value, rel=1e-3)
    # 반올림 인쇄된 나머지 값도 파일 값과 맞는다.
    assert P["sih4_decomp_kinf_A_ho"].value == pytest.approx(P["sih4_decomp_kinf_A_sandia"].value, rel=1e-3)
    assert P["sih4_decomp_kinf_beta_ho"].value == pytest.approx(P["sih4_decomp_kinf_beta_sandia"].value, abs=0.05)
    for t in ("a", "T3", "T1", "T2"):
        assert P[f"sih4_decomp_troe_{t}_ho"].value == P[f"sih4_decomp_troe_{t}_sandia"].value


def test_sandia_desorption_comment_arithmetic(P):
    """파일 주석 '1.754E20 = 7.9e11/(2 * SDEN)' 이 실제 SDEN 값으로 성립하는지."""
    sden = P["si_surface_site_density_sandia"].value
    assert P["h2_desorption_A_sandia"].value == pytest.approx(7.9e11 / (2 * sden), rel=1e-3)


def test_sandia_kinf_at_900K_consistent_with_girshick(P):
    def k(A, b, Ea_cal, T):
        return A * T**b * math.exp(-Ea_cal * 4.184 / (R * T))

    T = 900.0
    k_file = k(P["sih4_decomp_kinf_A_sandia"].value, P["sih4_decomp_kinf_beta_sandia"].value,
               P["sih4_decomp_kinf_Ea_sandia"].value, T)
    k_print = k(P["sih4_decomp_kinf_A_ho"].value, P["sih4_decomp_kinf_beta_ho"].value,
                P["sih4_decomp_kinf_Ea_ho"].value, T)
    # Girshick 의 beta 반올림(1.669 → 1.7)만으로 900 K 에서 약 23% 차이가 난다. 파일 값을 써야 하는 이유.
    assert k_print / k_file == pytest.approx(T ** (1.7 - 1.669), rel=1e-2)
    assert 1.15 < k_print / k_file < 1.30


def test_sandia_surface_rsc_vs_buss_order_of_magnitude(P):
    """빈 표면(모든 자리 비어 있음)에서 Sandia 표면식이 주는 SiH4 반응 흡착 확률.

    898 K 에서 약 1.7e-4. Buss 등 분자선 실측(약 5e-5)보다 3배 남짓 크다. 수소 덮임을 무시한 상한이라 더 크게 나오는 것이
    맞는 방향이다. 같은 차수(10배 이내)인지만 확인한다.
    """
    T = 898.15
    A = P["sih4_dissociative_adsorption_A_sandia"].value
    Ea = P["sih4_dissociative_adsorption_Ea_sandia"].value * 4.184
    sden = P["si_surface_site_density_sandia"].value
    k = A * math.exp(-Ea / (R * T))  # cm^5/(mol^2 s)
    v_flux = math.sqrt(8 * R * 1e7 * T / (math.pi * 32.117)) / 4  # cm/s, 충돌 플럭스/농도
    gamma = k * sden**2 / v_flux
    assert 1e-4 < gamma < 3e-4


def test_recipe_targets_are_targets_not_measurements(P):
    for pid in ("berkeley_tystar15_target_thickness", "berkeley_tystar10_target_thickness"):
        p = P[pid]
        assert p.use == "scale_check" and p.quantity == "target_thickness"
        rate = p.value / (p.conditions["deposition_time_s"] / 60)
        assert rate == pytest.approx(110, rel=1e-6)


def test_free_sources_have_access_route():
    src = load_sources()
    for key in (
        "sandia_silane_mechanism_pychemkin",
        "mcbride_nasa_tm4513",
        "nist_janaf_sih4",
        "berkeley_nanolab_process_specs",
        "mit_mtl_tubeb4_fom",
        "howell_view_factor_catalog",
    ):
        assert src[key]["access"] == "open"
        assert "무료" in src[key]["how_to_get"]


def test_unknown_origin_file_not_used(P):
    assert not [p for p in P.values() if p.source == "cantera_silane_yaml"]


@pytest.mark.parametrize(
    "pid",
    ["berkeley_tystar15_target_thickness", "berkeley_tystar10_target_thickness", "mit_mtl_poly_deposition_rate"],
)
def test_gieske_first_order_vs_cleanroom_recipes(P, pid):
    """규모 확인: 1차 속도식(Gieske 식 4)에 전압을 SiH4 분압으로 넣은 값이 공개 레시피와 2배 안에 드는지.

    레시피는 튜브 형상·측정 위치가 달라 검증이 아니다. 차수(order of magnitude)가 맞는지만 본다.
    """
    p = P[pid]
    T = p.conditions["temperature_degC"] + 273.15
    torr = p.conditions["pressure_mTorr"] / 1000
    a = P["sih4_poly_rate_prefactor_gieske1977"].value
    ea = P["sih4_poly_rate_ea_gieske1977_eq4"].value * 1000
    model_angstrom_per_min = a * math.exp(-ea / (R * T)) * torr * 600
    if p.quantity == "target_thickness":
        recipe = p.value / (p.conditions["deposition_time_s"] / 60)
    else:
        assert p.unit == "angstrom/min"
        recipe = p.value
    assert 0.5 < model_angstrom_per_min / recipe < 2.0

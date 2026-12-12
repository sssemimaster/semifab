"""충돌 적분과 확산 계수."""

import numpy as np
import pytest

from semifab.confidence import Confidence
from semifab.transport import (
    binary_diffusivity,
    collision_integral_quadrature,
    omega11,
    omega22,
    MODEL_FORM_RANGE_900K,
    marrero_mason_diffusivity,
    sih4_h2_diffusivity,
    viscosity,
)


@pytest.mark.parametrize("t_star", [1.0, 5.0])
def test_neufeld_omega11_matches_first_principles_quadrature(t_star):
    # 원문 계수를 옮겨 적은 값이 맞는지, 물리식에서 직접 계산한 값과 비교.
    # Neufeld 표 II: 식 자체가 표 대비 최대 0.11%. 우리 적분 오차를 더해 0.3% 로 둔다.
    ref = collision_integral_quadrature(1, 1, t_star)
    assert float(omega11(t_star)) == pytest.approx(ref, rel=3e-3)


def test_neufeld_omega22_matches_first_principles_quadrature():
    ref = collision_integral_quadrature(2, 2, 2.0)
    assert float(omega22(2.0)) == pytest.approx(ref, rel=3e-3)


def test_hard_sphere_limit_shape():
    # T* 가 커지면 Ω* 는 줄어들고(반발 벽이 부드러움), 범위 밖은 거부
    t = np.array([0.3, 1, 3, 10, 100])
    assert np.all(np.diff(omega11(t)) < 0)
    with pytest.raises(ValueError):
        omega11(0.2)


def test_diffusivity_scaling():
    kw = dict(molar_mass_a_g_mol=32.0, molar_mass_b_g_mol=2.0, sigma_a_angstrom=4.0, sigma_b_angstrom=3.0,
              epsilon_a_K=200.0, epsilon_b_K=60.0)
    d1 = binary_diffusivity(temperature_K=900.0, pressure_Pa=50.0, **kw).value
    d2 = binary_diffusivity(temperature_K=900.0, pressure_Pa=100.0, **kw).value
    assert d1 / d2 == pytest.approx(2.0)  # 압력에 반비례
    # 대칭: A, B 를 바꿔도 같다
    kw_sw = dict(molar_mass_a_g_mol=2.0, molar_mass_b_g_mol=32.0, sigma_a_angstrom=3.0, sigma_b_angstrom=4.0,
                 epsilon_a_K=60.0, epsilon_b_K=200.0)
    assert binary_diffusivity(temperature_K=900.0, pressure_Pa=50.0, **kw_sw).value == pytest.approx(d1)


def test_unit_consistency_against_cgs_form():
    # 같은 식을 cgs 단위(cm, g, dyn)로 따로 계산해 SI 구현의 단위 실수를 잡는다.
    T, p_pa = 900.0, 50.0
    ma, mb, sa, sb, ea, eb = 32.117, 2.016, 4.084, 2.827, 207.6, 59.7
    d_si = binary_diffusivity(temperature_K=T, pressure_Pa=p_pa, molar_mass_a_g_mol=ma, molar_mass_b_g_mol=mb,
                              sigma_a_angstrom=sa, sigma_b_angstrom=sb, epsilon_a_K=ea, epsilon_b_K=eb).value
    k_cgs = 1.380649e-16  # erg/K
    mu_g = ma * mb / (ma + mb) / 6.02214076e23
    p_cgs = p_pa * 10.0  # dyn/cm^2
    sigma_cm = 0.5 * (sa + sb) * 1e-8
    om = float(omega11(T / np.sqrt(ea * eb)))
    d_cgs = 3 / 16 * np.sqrt(2 * np.pi * (k_cgs * T) ** 3 / mu_g) / (p_cgs * np.pi * sigma_cm**2 * om)
    assert d_si == pytest.approx(d_cgs * 1e-4, rel=1e-12)


def test_sih4_h2_at_weerts_condition():
    d = sih4_h2_diffusivity(900.0, 50.0)
    assert d.tag == Confidence.LITERATURE_EXTRAPOLATION
    assert "svehla_nasa_tr_r132" in d.sources and "neufeld_jcp_1972" in d.sources
    # 크기 확인: 저압이라 0.01–1 m^2/s 범위 (Weerts 축 방향 Pe≈1 진술과 같은 규모인지는 환형 모듈에서 확인)
    assert 0.01 < d.value < 1.0


def test_weerts_dimensionless_statements():
    """Weerts 1995 박사논문 6.3.1.1(184–185쪽) 의 크기 진술과 규모가 맞는지 확인 (판정이 아니라 단위·규모 점검).

    - 환형 구역 축 방향 Pe = u L / D 가 '대략 1'
    - 평균 자유 행로가 '최대 7e-4 m'
    형상·유량은 Weerts 1996 표 1 (data/parameters/reference_reactors.yaml). Nml/min 은 0 °C, 1 atm 기준으로 환산(가정).
    D 는 SiH4–H2 쌍 값이라 순수 SiH4 조건과 다를 수 있어 범위를 3배로 넓게 둔다.
    """
    from semifab.data import load_parameters

    p = {q.id: float(q.value) for q in load_parameters() if q.id.startswith("weerts1996_tempress_")}
    T, P = 900.0, 50.0
    q_m3_s = p["weerts1996_tempress_sih4_flow"] * 1e-6 / 60 * (101325 / P) * (T / 273.15)
    area = np.pi * (p["weerts1996_tempress_tube_radius"] ** 2 - p["weerts1996_tempress_wafer_radius"] ** 2)
    u = q_m3_s / area
    pe = u * p["weerts1996_tempress_wafer_section_length"] / sih4_h2_diffusivity(T, P).value
    assert 1 / 3 < pe < 3, pe
    # 평균 자유 행로 kT/(sqrt2 π σ² p), SiH4 σ, 가장 낮은 압력 25 Pa·가장 높은 온도 950 K
    sigma = 4.084e-10
    lam = 1.380649e-23 * 950 / (np.sqrt(2) * np.pi * sigma**2 * 25.0)
    assert 3.5e-4 < lam < 1.4e-3, lam


def test_viscosity_reproduces_svehla_table():
    """같은 LJ 값으로 Svehla 표 III 의 SiH4 점성을 다시 계산.

    Svehla 는 Hirschfelder–Curtiss–Bird 표의 Ω(2,2)* 를 썼고 Neufeld 는 그 표가 낮은·높은 T* 에서 틀렸다고 본다
    (Neufeld 1972 서론: Ω(2,2)* 평균 0.38%, 최대 2.1% at T*=0.3). 그래서 T* >= 1 에서는 1%, 그 아래는 2.5% 안 일치를 요구한다.
    실제 차이: 100 K(T*=0.48) -1.2%, 300 K -0.1%, 900 K -0.5%, 1500 K -0.6%.
    점성 식·분자량·Ω(2,2)* 사용이 맞는지 확인하는 용도이며 실측 검증은 아니다.
    """
    from semifab.data import load_datasets

    ds = next(d for d in load_datasets() if d.id == "svehla1962_sih4_transport")
    for row in ds.rows:
        T, eta_uP = row[0], row[2]
        if T / 207.6 < 0.3:
            continue
        ours = viscosity(temperature_K=T, molar_mass_g_mol=32.12, sigma_angstrom=4.084, epsilon_K=207.6)
        tol = 1e-2 if T / 207.6 >= 1.0 else 2.5e-2
        assert ours == pytest.approx(eta_uP * 1e-7, rel=tol), (T, ours, eta_uP)


# 검증용 분자량(g/mol). 확산 계수는 sqrt(환산 질량)에 반비례하므로 0.1% 오차는 결과에 0.05% 미만.
_M = {"h2": 2.016, "n2": 28.014, "ar": 39.948, "he": 4.0026}


def _ce(pair, T):
    from semifab.data import load_parameters

    p = {q.id: float(q.value) for q in load_parameters() if q.id.endswith("_svehla") and "_lj_" in q.id}
    a, b = pair.split("_")
    return binary_diffusivity(
        temperature_K=T, pressure_Pa=101325.0, molar_mass_a_g_mol=_M[a], molar_mass_b_g_mol=_M[b],
        sigma_a_angstrom=p[f"{a}_lj_sigma_svehla"], sigma_b_angstrom=p[f"{b}_lj_sigma_svehla"],
        epsilon_a_K=p[f"{a}_lj_epsilon_svehla"], epsilon_b_K=p[f"{b}_lj_epsilon_svehla"],
    ).value


PAIRS = ["h2_n2", "ar_h2", "he_h2", "he_ar", "he_n2"]


def test_chapman_enskog_vs_measured_room_temperature():
    """300 K (실측이 가장 많은 온도, 불확도 ±1–2%): 계산이 실측 추천값과 7% 안."""
    for pair in PAIRS:
        ratio = _ce(pair, 300.0) / marrero_mason_diffusivity(pair, 300.0)
        assert abs(ratio - 1) < 0.07, (pair, ratio)


def test_chapman_enskog_underpredicts_at_deposition_temperature():
    """850–950 K: 계산이 실측보다 체계적으로 작다(실측/계산 1.04–1.18). 이 사실을 고정하고,
    SiH4–H2 모형 오차 범위(MODEL_FORM_RANGE_900K)가 이 비를 모두 포함하는지 확인한다.
    실측 불확도는 이 온도에서 ±5–7% (Marrero & Mason 그림 4)."""
    lo, hi = MODEL_FORM_RANGE_900K
    ratios = [marrero_mason_diffusivity(pair, T) / _ce(pair, T) for pair in PAIRS for T in (850.0, 900.0, 950.0)]
    assert min(ratios) > 1.0 and max(ratios) < 1.2, ratios
    assert lo <= min(ratios) and max(ratios) <= hi


def test_sih4_h2_has_model_form_ci_at_900K():
    d = sih4_h2_diffusivity(900.0, 50.0)
    assert d.ci95 is not None and d.ci95[1] / d.value == pytest.approx(1.20)
    assert "marrero_mason_jpcrd_1972" in d.sources
    assert sih4_h2_diffusivity(300.0, 50.0).ci95 is None

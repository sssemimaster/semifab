"""기체 수송 물성: 레너드-존스 충돌 적분과 채프먼-엔스코그 2성분 확산 계수.

- 충돌 적분 Ω(1,1)*, Ω(2,2)*: Neufeld, Janzen, Aziz 1972 표 I 경험식 (data/parameters/transport.yaml).
- 독립 확인용으로 고전 산란 이론에서 바로 계산하는 수치 적분(collision_integral_quadrature)을 함께 둔다.
  느리므로 엔진에서는 쓰지 않고 테스트에서만 쓴다.
- 2성분 확산 계수 (채프먼-엔스코그 1차 근사):
      D_AB = (3/16) · (k T / p) · sqrt(2 k T / (π μ)) / (σ_AB² Ω(1,1)*(T*))
  μ 는 분자 하나의 환산 질량, T* = k T / ε_AB.
  혼합 규칙은 σ_AB = (σ_A + σ_B)/2, ε_AB = sqrt(ε_A ε_B) (Lorentz–Berthelot, 경험 규칙; Svehla 1962 표 I(b) 방법 15·16 과 같은 형태).
- 순수 기체 점성 (1차 근사): η = (5/16) sqrt(π m k T) / (π σ² Ω(2,2)*(T*)).
  1차 근사를 넘는 고차 보정은 넣지 않았다(불확도에 반영할 항목, docs/phase1.md).
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from semifab.confidence import Confidence, Tagged
from semifab.data import load_parameters

K_B = 1.380649e-23  # J/K (SI 정의값)
N_A = 6.02214076e23  # 1/mol (SI 정의값)
T_STAR_RANGE = (0.3, 100.0)  # Neufeld 1972 적용 범위


@lru_cache(maxsize=None)
def _all_params() -> dict:
    """매개변수 파일은 한 번만 읽는다 (부를 때마다 읽으면 확산 계수 한 번에 1초 넘게 걸린다). 읽기 전용."""
    return {p.id: p for p in load_parameters()}


@lru_cache(maxsize=None)
def _coefficients(kind: str) -> dict[str, float]:
    prefix = f"neufeld1972_{kind}_"
    out = {p.id[len(prefix):]: float(p.value) for p in load_parameters() if p.id.startswith(prefix)}
    if not out:
        raise KeyError(f"{prefix}* 계수가 data/parameters 에 없습니다")
    return out


def _check_range(t_star) -> None:
    t = np.asarray(t_star, dtype=float)
    if np.any(t < T_STAR_RANGE[0]) or np.any(t > T_STAR_RANGE[1]):
        raise ValueError(f"T* 가 Neufeld 식 범위 {T_STAR_RANGE} 밖입니다: {t}")


def omega11(t_star):
    """Ω(1,1)* (확산). Neufeld 1972 표 I."""
    _check_range(t_star)
    c = _coefficients("omega11")
    t = np.asarray(t_star, dtype=float)
    return (c["A"] / t ** c["B"] + c["C"] * np.exp(-c["D"] * t) + c["E"] * np.exp(-c["F"] * t)
            + c["G"] * np.exp(-c["H"] * t))


def omega22(t_star):
    """Ω(2,2)* (점성·열전도). Neufeld 1972 표 I, 사인 항 포함."""
    _check_range(t_star)
    c = _coefficients("omega22")
    t = np.asarray(t_star, dtype=float)
    return (c["A"] / t ** c["B"] + c["C"] * np.exp(-c["D"] * t) + c["E"] * np.exp(-c["F"] * t)
            + c["R"] * t ** c["B"] * np.sin(c["S"] * t ** c["W"] - c["P"]))


# ------------------------------------------------------------------ 독립 확인용 수치 적분
def _lj(r):
    return 4.0 * (r ** -12 - r ** -6)


def _transport_cross_section(l: int, energy: float, n_b: int = 2000, n_quad: int = 160) -> float:
    """Q(l)*(E): 강체구 값으로 나눈 수송 단면적. 환산 단위 σ = ε = 1.

    편향각 χ(b, E) = π - 2 (b/r0) ∫0^1 du / sqrt(1 - (b u / r0)² - V(r0/u)/E),
    u = 1 - w² 로 바꿔 r0 근처 특이점을 없애고 가우스-르장드르로 적분한다.
    r0 는 가장 바깥 전향점(궤도 운동 영역에서 바깥 근을 고름).
    """
    b_max = max(4.0, 1.8 * energy ** (-1.0 / 6.0) + 1.5)
    bs = np.linspace(0.0, b_max, n_b + 1)[1:]
    rg = np.linspace(b_max + 6.0, 0.4, 8000)
    f_grid = 1.0 - (bs[:, None] / rg[None, :]) ** 2 - _lj(rg)[None, :] / energy
    j = np.argmax(f_grid < 0.0, axis=1)
    hi, lo = rg[j - 1], rg[j]

    def f(r):
        return 1.0 - (bs / r) ** 2 - _lj(r) / energy

    for _ in range(60):
        m = 0.5 * (hi + lo)
        pos = f(m) > 0.0
        hi = np.where(pos, m, hi)
        lo = np.where(pos, lo, m)
    r0 = 0.5 * (hi + lo)
    x, wq = np.polynomial.legendre.leggauss(n_quad)
    w = 0.5 * (x + 1.0)
    wq = 0.5 * wq
    u = 1.0 - w * w
    r = r0[:, None] / u[None, :]
    g = 1.0 - (bs[:, None] / r) ** 2 - _lj(r) / energy
    integral = np.sum(wq * 2.0 * w / np.sqrt(np.maximum(g, 1e-300)), axis=1)
    chi = np.pi - 2.0 * (bs / r0) * integral
    weight = 1.0 - np.cos(chi) ** l
    q = 2.0 * np.trapezoid(np.concatenate([[0.0], weight * bs]), np.concatenate([[0.0], bs]))
    hard_sphere = 1.0 - (1.0 + (-1.0) ** l) / (2.0 * (l + 1.0))
    return q / hard_sphere


def collision_integral_quadrature(l: int, s: int, t_star: float, n_energy: int = 48) -> float:
    """Ω(l,s)*(T*) = [1/((s+1)! T*^(s+2))] ∫ e^(-E/T*) E^(s+1) Q(l)*(E) dE 를 직접 계산 (고전 역학).

    일반화 가우스-라게르 적분(가중 x^(s+1) e^-x). 테스트에서 Neufeld 식을 확인하는 데만 쓴다.
    """
    from math import factorial

    from scipy.special import roots_genlaguerre

    x, w = roots_genlaguerre(n_energy, s + 1)
    q = np.array([_transport_cross_section(l, t_star * xi) for xi in x])
    return float(np.sum(w * q) / factorial(s + 1))


# ------------------------------------------------------------------ 확산 계수
def binary_diffusivity(
    *,
    temperature_K: float,
    pressure_Pa: float,
    molar_mass_a_g_mol: float,
    molar_mass_b_g_mol: float,
    sigma_a_angstrom: float,
    sigma_b_angstrom: float,
    epsilon_a_K: float,
    epsilon_b_K: float,
    input_tags: tuple[Confidence, ...] = (),
    sources: tuple[str, ...] = (),
) -> Tagged:
    """채프먼-엔스코그 1차 근사 2성분 확산 계수 [m²/s].

    태그: 식 자체는 무극성 기체에서 확립된 운동론이지만, 실레인 계열 쌍은 우리가 실측 확산 계수와 비교하지 않았으므로
    [문헌 외삽] 을 상한으로 두고, 입력 태그 중 더 약한 것이 있으면 그것을 따른다.
    """
    sigma = 0.5 * (sigma_a_angstrom + sigma_b_angstrom) * 1e-10
    eps = np.sqrt(epsilon_a_K * epsilon_b_K)
    t_star = temperature_K / eps
    mu = (molar_mass_a_g_mol * molar_mass_b_g_mol / (molar_mass_a_g_mol + molar_mass_b_g_mol)) * 1e-3 / N_A
    kt = K_B * temperature_K
    d = 3.0 / 16.0 * (kt / pressure_Pa) * np.sqrt(2.0 * kt / (np.pi * mu)) / (sigma**2 * float(omega11(t_star)))
    tag = Confidence.weakest(Confidence.LITERATURE_EXTRAPOLATION, *input_tags)
    return Tagged(float(d), "m^2/s", tag, sources=("neufeld_jcp_1972", *sources),
                  note=f"채프먼-엔스코그 1차 근사, T*={t_star:.3g}")


def viscosity(*, temperature_K: float, molar_mass_g_mol: float, sigma_angstrom: float, epsilon_K: float) -> float:
    """순수 기체 점성 [Pa s], 채프먼-엔스코그 1차 근사."""
    m = molar_mass_g_mol * 1e-3 / N_A
    sigma = sigma_angstrom * 1e-10
    t_star = temperature_K / epsilon_K
    return float(5.0 / 16.0 * np.sqrt(np.pi * m * K_B * temperature_K) / (np.pi * sigma**2 * float(omega22(t_star))))


def marrero_mason_diffusivity(pair: str, temperature_K: float, pressure_Pa: float = 101325.0) -> float:
    """Marrero & Mason 1972 식 (4.3-1)·표 12 추천값 [m²/s]. 실측을 평가해 만든 상관식이라 검증 비교에만 쓴다.

    pair 는 매개변수 id 의 쌍 이름(h2_n2, ar_h2, he_h2, he_ar, he_n2). 압력에는 반비례로 환산한다(1 atm 기준 값).
    """
    params = _all_params()
    get = lambda q: float(params[f"mm1972_{pair}_{q}"].value)  # noqa: E731
    lo, hi = params[f"mm1972_{pair}_A"].conditions["temperature_K"]
    if not lo <= temperature_K <= hi:
        raise ValueError(f"{pair}: {temperature_K} K 는 상관식 범위 {lo}–{hi} K 밖")
    t = temperature_K
    ln_pd = (np.log(get("A")) + get("s") * np.log(t) - np.log(np.log(get("phi0_over_k") / t) ** 2)
             - get("S") / t - get("Sprime") / t**2)
    return float(np.exp(ln_pd) * 1e-4 * 101325.0 / pressure_Pa)


# 채프먼-엔스코그(1차 근사) + 점성에서 얻은 LJ 값이 실측 추천값과 얼마나 다른가 (tests/test_transport.py 가 고정).
# Marrero & Mason 5개 쌍(H2-N2, Ar-H2, He-H2, He-Ar, He-N2), 850–950 K: 실측/계산 = 1.04–1.18.
# 이 비를 계산값에 곱하지 않는다(맞추기 금지). 대신 SiH4–H2 값의 95% 범위로 쓴다. 분포 가정 없는 경험 범위.
MODEL_FORM_RANGE_900K = (0.97, 1.20)


def sih4_h2_diffusivity(temperature_K: float, pressure_Pa: float) -> Tagged:
    """SiH4–H2 확산 계수. LJ 값은 Svehla 1962 표 I(a) (점성 실측 최소제곱), 원자량은 CIAAW.

    95% 범위는 다른 기체 쌍의 실측 비교에서 정한 모형 오차(MODEL_FORM_RANGE_900K). 800–1000 K 에서만 붙인다.
    """
    params = _all_params()
    m_si = float(params["si_atomic_weight_ciaaw"].value)
    m_h = float(params["h_atomic_weight_ciaaw"].value)
    d = binary_diffusivity(
        temperature_K=temperature_K,
        pressure_Pa=pressure_Pa,
        molar_mass_a_g_mol=m_si + 4 * m_h,
        molar_mass_b_g_mol=2 * m_h,
        sigma_a_angstrom=float(params["sih4_lj_sigma_svehla"].value),
        sigma_b_angstrom=float(params["h2_lj_sigma_svehla"].value),
        epsilon_a_K=float(params["sih4_lj_epsilon_svehla"].value),
        epsilon_b_K=float(params["h2_lj_epsilon_svehla"].value),
        sources=("svehla_nasa_tr_r132", "ciaaw_abridged_atomic_weights"),
    )
    if 800.0 <= temperature_K <= 1000.0:
        lo, hi = MODEL_FORM_RANGE_900K
        return Tagged(d.value, d.unit, d.tag, ci95=(lo * d.value, hi * d.value),
                      sources=d.sources + ("marrero_mason_jpcrd_1972",),
                      note=d.note + "; 95% 범위는 H2 포함 쌍 실측 대비 모형 오차 (실측/계산 1.04–1.18 at 850–950 K)")
    return d

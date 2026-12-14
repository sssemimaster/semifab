"""SiH4 열분해 전체 반응망: 기상 4단계 + 표면 반응 (Weerts 1995 5장, 표 5.1·5.2·5.4·5.6·6.3).

기체 성분 (순서 고정): SiH4, SiH2, Si2H6, H3SiSiH, H2SiSiH2, H2.  (Ar 은 충돌 상대로만, 선택)

기상 반응 (표 5.1)
    (1) SiH4 ⇌ SiH2 + H2          k1  단분자, 역반응 k−1 = k1/K1
    (2) SiH4 + SiH2 ⇌ Si2H6       k−2 단분자(Si2H6 분해), 정반응 k2 = k−2·K2
    (3) Si2H6 ⇌ H3SiSiH + H2      k3  단분자, k−3 = k3/K3
    (4) H3SiSiH ⇌ H2SiSiH2        k4  단분자, k−4 = k4/K4
  단분자 속도 상수, 식 (5.30): k = A p_eff^B1 exp(−(Ea + B2 ln p_eff + B3 (ln p_eff)²)/RT), p_eff = Σ λ_i p_i (식 5.20, Pa).
  A, Ea 는 표 6.3, B 는 표 5.4. 역반응은 식 (5.31) k−k = k_k/K_k.
  K_k 는 원문이 Coltrin 등 1986·1989 열역학 자료를 썼으나 우리는 Ho·Coltrin·Breiland 1994 Sandia 메커니즘의 NASA 다항식을 쓴다
  (같은 연구 그룹의 후속 자료지만 같은 값이라는 보장은 없다 → 태그 [문헌 외삽], 민감도는 테스트에서 확인).

표면 반응 (표 5.2, 식 5.22–5.28). 운동론적으로 의미 있는 표면종은 H* 와 빈자리뿐 (L* + L_H = L_t).
  전체 흡착 반응 속도 [mol/(m² s)]:
    r_α = k5 C_SiH4 L*²/L_t,  r_β = k6 C_SiH2 L*,  r_γ = k7 C_Si2H6 L*,
    r_δ = k8 C_H3SiSiH L*²/L_t,  r_ε = k9 C_H2SiSiH2 L*²/L_t
  H* 정상 상태, 식 (5.26) 을 L_t 로 나눈 꼴 (θ = L*/L_t):
    4(k5 C_SiH4 + k8 C_H3SiSiH + k9 C_H2SiSiH2) θ² + 2(k6 C_SiH2 + k7 C_Si2H6) θ − 2 k13 (1−θ) + 2 k13 K_H C_H2 θ²/(1−θ) = 0
  좌변은 θ 에 대해 단조 증가, θ = 0 에서 −2 k13 < 0 → (0, 1] 에 근 하나.
  성장 속도 식 (5.28): R_Si = r_α + r_β + r_γ + 2 r_δ + 2 r_ε (mol Si/(m² s)).
  H2 생성 (전체 증착 경로 αα–εε): 2 r_α + r_β + r_γ + 2 r_δ + 2 r_ε. Si2H6 흡착(γ)은 SiH4 하나를 돌려준다.
  k5 = 3.89e4 (상수, Ea = 0), k6–k9 = 식 (5.33) 을 900 K 에서 계산해 고정한 값(원문 그대로 온도 무관 상수),
  k13 = A13 exp(−Ea13/RT), K_H = A_H exp(−ΔH_H/RT).

적용 범위(표 4.3 + 5.5): 25–125 Pa, 863–963 K. 밖이면 [미규명 가설].
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from semifab.confidence import Confidence
from semifab.data import load_parameters
from semifab import thermo_nasa

R_GAS = 8.314462618
SOURCE = "weerts_thesis_1995"
SPECIES = ("SiH4", "SiH2", "Si2H6", "H3SiSiH", "H2SiSiH2", "H2")
I = {s: i for i, s in enumerate(SPECIES)}
SANDIA_NAME = {"SiH4": "SIH4", "SiH2": "SIH2", "Si2H6": "SI2H6", "H3SiSiH": "H3SISIH", "H2SiSiH2": "H2SISIH2",
               "H2": "H2"}
SI_ATOMS = np.array([1, 1, 2, 2, 2, 0])
H_ATOMS = np.array([4, 2, 6, 4, 4, 2])

# 기상 반응 화학량 (열: 성분, 행: 반응 1–4, 정방향 기준)
NU_GAS = np.array([
    [-1, 1, 0, 0, 0, 1],   # SiH4 → SiH2 + H2
    [-1, -1, 1, 0, 0, 0],  # SiH4 + SiH2 → Si2H6
    [0, 0, -1, 1, 0, 1],   # Si2H6 → H3SiSiH + H2
    [0, 0, 0, -1, 1, 0],   # H3SiSiH → H2SiSiH2
], dtype=float)


@lru_cache(maxsize=None)
def _p() -> dict:
    return {p.id: p for p in load_parameters()}


def _v(key):
    return _p()[key].value


@dataclass(frozen=True)
class Falloff:
    A: float  # 1/s (p in Pa)
    Ea: float  # J/mol
    B1: float
    B2: float  # J/mol
    B3: float  # J/mol

    def k(self, T: float, p_eff):
        lp = np.log(p_eff)
        return self.A * p_eff**self.B1 * np.exp(-(self.Ea + self.B2 * lp + self.B3 * lp**2) / (R_GAS * T))


@dataclass(frozen=True)
class FullParams:
    r1: Falloff
    r2r: Falloff  # Si2H6 → SiH4 + SiH2
    r3: Falloff
    r4: Falloff
    k5: float
    k6: float
    k7: float
    k8: float
    k9: float
    A13: float
    Ea13: float  # J/mol
    AH: float  # m³/mol
    dHH: float  # J/mol
    site_density: float
    m_si: float  # kg/mol
    rho_si: float
    lambda_h2: float
    lambda_ar: float
    lambda_other: float
    thermo_scale: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)  # K_k 배율 (민감도 확인용)
    # 후보 구조(기본 아님): 반응성 중간체(SiH2, H3SiSiH, H2SiSiH2)의 표면 흡착이 빈 자리 θ 를 요구하지 않는다(Sandia: 부착계수 1, 덮임률과 무관).
    # True 이면 이 셋의 속도는 k·농도·Γ 이고 빈 자리 식(vacant_fraction)에서 이 셋의 항이 빠진다. 새 매개변수 없음(k6, k8, k9 그대로).
    vacancy_free_intermediates: bool = False
    vacancy_free_disilane: bool = False  # 탐색용: Si2H6 + * → SiH4 + SiH2* 도 빈 자리 불요(k7 그대로)
    # 후보 구조(기본 아님): 흡착 단계 k5 에 활성화 에너지. k5(T) = k5 exp(−Ea5/R (1/T − 1/T_ref5)). 기본 0 이면 k5 는 원문대로 상수(비트 동일).
    Ea5: float = 0.0  # J/mol
    T_ref5: float = 898.15  # K

    def k5_at(self, T):
        if self.Ea5 == 0.0:
            return self.k5
        return self.k5 * np.exp(-self.Ea5 / R_GAS * (1.0 / np.asarray(T, dtype=float) - 1.0 / self.T_ref5))

    def k13(self, T):
        return self.A13 * np.exp(-self.Ea13 / (R_GAS * T))

    def KH(self, T):
        return self.AH * np.exp(-self.dHH / (R_GAS * T))


def gas4_b_readings() -> tuple[tuple[float, float], tuple[float, float]]:
    """표 5.4 반응 4 의 B2, B3 두 읽기 (지수 −2 와 +2). 원문 지수가 읽히지 않는다."""
    b2 = tuple(float(x) for x in _v("weerts1995_rrkm_gas4_B2"))
    b3 = tuple(float(x) for x in _v("weerts1995_rrkm_gas4_B3"))
    return b2, b3


KH_CLAASSEN_SCALE = 1.0 / 54.77225575051659  # tools/phase2_calibrate_kh_claassen.py 결과(Claassen 1982 그림 6 의 H2 분율 곡선에 맞춤)


# 연구실 사이 K 의 기하 평균(van den Brekel 0.006, Claassen 0.0085, Jensen·Graves 0.03, Holleman 0.04, Weerts 0.35 → 0.0293)을
# 모델 K(약 0.46, docs/phase2_h2_inhibition_investigation.md 표)로 나눈 값. Weerts 를 0.3~0.4 로 바꿔도 0.0284~0.0300.
KH_CENTER_SCALE = 0.029252560976484404 / 0.46


def weerts_full_kh_center(gas4_reading: int = 0) -> FullParams:
    """후보 매개변수 집합(기본 모델이 아님, 사전 등록 docs/phase2_consensus_reference.md 7절): A_H 에 KH_CENTER_SCALE(약 1/15.7)을 곱한다.

    K_H 를 연구실 값 하나가 아니라 문헌 연구실 값의 기하 평균에 두는 절충이다. 이 후보를 보정할 때 쓴 자료는 없다(문헌 값만 사용).
    지금 가진 자료는 모두 spent 라 판정하지 않고, 새 독립 자료에서 절충 기준으로 판정한다. 기본값으로 쓰려면 사용자 결정이 필요하다.
    """
    base = weerts_full(gas4_reading)
    return replace(base, AH=base.AH * KH_CENTER_SCALE)


# 후보 C1: H2 해리 흡착 평형을 문헌 열역학으로 다시 세운 쌍. tools/phase2_c_thermo_kh.py 의 c1_pair() 가 계산한 값을 그대로 고정했다
# (테스트 tests/test_c1_thermo_candidate.py 가 다시 계산해 일치를 확인한다). 보정에 쓴 자료는 없다.
#  - 흡착 에너지 E = 1.9 eV [문헌: Raschke·Höfer, PRB 63, 201303 (2001), Si(001) 1.9±0.3 eV, 760–970 K 평형 실험. DOI 확인 전 요약 페이지 값, checked: false]
#  - 기체 H2 엔트로피: Sandia 기구의 NASA 다항식 [계산 유도], 흡착 상태 진동 엔트로피 37 J/mol/K(898 K) [문헌 외삽, 주파수는 Si(111):H 값]
#  - 798–973 K 에서 ln K_c 를 1/T 에 대해 직선으로 맞춘 국소 아레니우스 쌍이다(식 형태를 A·exp(−ΔH/RT) 로 유지하려는 변환, 맞춤 자료 아님).
C1_AH = 1.5834277371500808e-09
C1_DHH = -202191.1115827526


def weerts_full_c1_thermo(gas4_reading: int = 0) -> FullParams:
    """후보 매개변수 집합(기본 모델이 아님, 사전 등록 docs/phase2_preregistration_c1_thermo.md): H2 흡착 평형 상수의 (A_H, dHH) 만
    문헌 열역학 쌍(C1_AH, C1_DHH)으로 바꾼다. k13 과 다른 모든 값은 weerts_full() 과 같다.
    불확실성: E ±0.3 eV 만으로 K 가 약 ×48 안팎, 진동 엔트로피 ±15 J/mol/K 가 약 ×6 이다(docs 의 민감도 표).
    기본값으로 쓰려면 새 독립 자료에서의 판정과 사용자 결정이 필요하다."""
    return replace(weerts_full(gas4_reading), AH=C1_AH, dHH=C1_DHH)


# 후보 M2(기본 아님): 소진 자료 전체 재적합 값. tools/phase2_cross_source_refit.py 가 results/phase2/cross_source_refit.json 에 쓴 full_fit.M2
# (테스트 tests/test_m2_refit_candidate.py 가 json 과 일치를 확인). 소진 자료에 맞춘 값이라 검증이 아니다.
#  k5 → f·k5·exp(−E5/R(1/T − 1/898.15)), K_H(T) = s·K_H,기본(898.15)·exp(−ΔH_H/R(1/T − 1/898.15)).
M2_F = 0.37982229567354914
M2_E5 = 159.0165296234083e3
M2_S = 0.0092959669966919
M2_DHH = -52.37768099735714e3


def weerts_full_m2_refit(gas4_reading: int = 0) -> FullParams:
    """후보 매개변수 집합(기본 모델이 아님, 사전 등록 docs/phase2_preregistration_cross_source_refit.md 와 반응기 일관성 사전 등록):
    k5 규모·활성화 에너지와 K_H 의 규모·엔탈피를 소진 자료 36개 목표량에 맞춘 값으로 바꾼다. 기본값으로 쓰려면 새 독립 자료와 사용자 결정이 필요하다."""
    base = weerts_full(gas4_reading)
    t0 = 898.15
    kh0 = float(base.KH(t0))
    return replace(base, k5=base.k5 * M2_F, Ea5=M2_E5, T_ref5=t0, AH=kh0 * M2_S * float(np.exp(M2_DHH / (R_GAS * t0))), dHH=M2_DHH)


def weerts_full_vacancy_free(gas4_reading: int = 0) -> FullParams:
    """후보 구조(기본 모델이 아님): 반응성 중간체의 흡착이 빈 자리를 요구하지 않는다(`vacancy_free_intermediates`). 새 매개변수 없음.
    근거와 한계는 docs/phase2_vacancy_free_candidate.md. 기본값으로 쓰려면 새 독립 자료에서의 판정과 사용자 결정이 필요하다."""
    return replace(weerts_full(gas4_reading), vacancy_free_intermediates=True)


def weerts_full_kh_claassen(gas4_reading: int = 0) -> FullParams:
    """후보 매개변수 집합(기본 모델이 아님): weerts_full() 에서 H2 흡착 평형 상수의 앞 인자 A_H 에만 1/54.8 을 곱한다.

    근거·한계 (docs/phase2_h2_inhibition_investigation.md, docs/phase2_preregistration_claassen1982_fig78.md):
    - 보정 자료: Claassen 1982 그림 6 (625 °C, p_H2/p_SiH4 14–171), 읽기 오차 수준(rms 4.5 %)으로 맞음.
    - 보정에 쓰지 않은 Claassen 그림 7 의 H2 캐리어 겉보기 활성화 에너지 3곡선을 모두 통과(기본 모델은 0/3).
    - 이미 판정이 끝난 van den Brekel 그림 5 H2 캐리어를 −77 % → +3.5 % 로 바꾼다(사후 점검).
    - **Weerts 자신의 H2 공급 실험(912 K, H2:SiH4 0.5–1.25, 속도 15–20 % 감소)을 재현하지 못한다(표면 속도식 기준 1.006배).**
    - 낮은 분압 표면 속도 수준(결함 2)은 해결하지 못한다. 문헌 K 가 약 70배 흩어져 있어 이 값은 한 연구실 계열의 선택이다.
    기본값으로 쓰려면 사용자 결정이 필요하다. 그 전에는 비교·원인 조사용으로만 쓴다.
    """
    base = weerts_full(gas4_reading)
    return replace(base, AH=base.AH * KH_CLAASSEN_SCALE)


def weerts_full(gas4_reading: int = 0) -> FullParams:
    """표 6.3 값. gas4_reading = 0 이면 표 5.4 반응 4 의 B2·B3 를 작은 지수(10^-2)로, 1 이면 10^2 로 읽는다."""
    p = lambda k: float(_v(k))  # noqa: E731
    b2, b3 = gas4_b_readings()
    return FullParams(
        r1=Falloff(p("weerts1995_gas1_A"), p("weerts1995_gas1_Ea") * 1e3, p("weerts1995_rrkm_gas1_B1"),
                   p("weerts1995_rrkm_gas1_B2"), p("weerts1995_rrkm_gas1_B3")),
        r2r=Falloff(p("weerts1995_gas2r_A"), p("weerts1995_gas2r_Ea") * 1e3, p("weerts1995_rrkm_gas2r_B1"),
                    p("weerts1995_rrkm_gas2r_B2"), p("weerts1995_rrkm_gas2r_B3")),
        r3=Falloff(p("weerts1995_gas3_A"), p("weerts1995_gas3_Ea") * 1e3, p("weerts1995_rrkm_gas3_B1"),
                   p("weerts1995_rrkm_gas3_B2"), p("weerts1995_rrkm_gas3_B3")),
        r4=Falloff(p("weerts1995_gas4_A"), p("weerts1995_gas4_Ea") * 1e3, p("weerts1995_rrkm_gas4_B1"),
                   b2[gas4_reading], b3[gas4_reading]),
        k5=p("weerts1995_surf5_A"), k6=p("weerts1995_surf6_A"), k7=p("weerts1995_surf7_A"),
        k8=p("weerts1995_surf8_A"), k9=p("weerts1995_surf9_A"),
        A13=p("weerts1995_surf13_A"), Ea13=p("weerts1995_surf13_Ea") * 1e3,
        AH=p("weerts1995_surf14_KH_prefactor"), dHH=p("weerts1995_surf14_dH") * 1e3,
        site_density=p("weerts1995_site_density"),
        m_si=p("weerts1995_si_molar_mass") * 1e-3, rho_si=p("weerts1995_si_density"),
        lambda_h2=p("weerts1995_collision_efficiency_h2"), lambda_ar=p("weerts1995_collision_efficiency_ar"),
        lambda_other=p("weerts1995_collision_efficiency_other"),
    )


def equilibrium_constants(T: float, prm: FullParams | None = None) -> np.ndarray:
    """K1 [mol/m³], K2 [m³/mol], K3 [mol/m³], K4 [-], Sandia NASA 다항식.

    T 가 배열이면 모양 (4, *T.shape). 각 원소를 스칼라 T 로 같은 식에 넣어 쌓는다(다항식 구간 판정이 스칼라용)."""
    if np.ndim(T) > 0:
        Ta = np.asarray(T, dtype=float)
        uniq, inv = np.unique(Ta.ravel(), return_inverse=True)  # 셀 온도는 열(반경 방향)마다 되풀이되므로 서로 다른 값만 계산
        Ku = np.array([equilibrium_constants(float(t), prm) for t in uniq])  # (n_uniq, 4)
        return Ku[inv].T.reshape((4,) + Ta.shape)
    s = lambda n: SANDIA_NAME[n]  # noqa: E731
    K = np.array([
        thermo_nasa.kc(T, {s("SiH4"): 1}, {s("SiH2"): 1, s("H2"): 1}),
        thermo_nasa.kc(T, {s("SiH4"): 1, s("SiH2"): 1}, {s("Si2H6"): 1}),
        thermo_nasa.kc(T, {s("Si2H6"): 1}, {s("H3SiSiH"): 1, s("H2"): 1}),
        thermo_nasa.kc(T, {s("H3SiSiH"): 1}, {s("H2SiSiH2"): 1}),
    ])
    if prm is not None:
        K = K * np.array(prm.thermo_scale)
    return K


def effective_pressure(T: float, C: np.ndarray, prm: FullParams, c_ar=0.0, c_inert=0.0, lambda_inert=0.0) -> np.ndarray:
    """p_eff = Σ λ_i p_i (식 5.20). c_inert·lambda_inert: 반응 목록에 없는 불활성 제3체(예: N2)의 농도와 충돌 효율.
    기본값 0 이면 기존 식과 완전히 같다."""
    C = np.asarray(C, dtype=float)
    lam = np.full(len(SPECIES), prm.lambda_other)
    lam[I["H2"]] = prm.lambda_h2
    return R_GAS * T * (np.tensordot(lam, C, axes=(0, 0)) + prm.lambda_ar * np.asarray(c_ar)
                        + lambda_inert * np.asarray(c_inert))


def gas_rate_constants(T: float, p_eff, prm: FullParams):
    """(정방향 kf[4], 역방향 kr[4]) — 반응 k 의 정방향은 NU_GAS 행 방향."""
    K = equilibrium_constants(T, prm)
    k1 = prm.r1.k(T, p_eff)
    km2 = prm.r2r.k(T, p_eff)  # Si2H6 → SiH4 + SiH2
    k3 = prm.r3.k(T, p_eff)
    k4 = prm.r4.k(T, p_eff)
    kf = np.array([k1, km2 * K[1], k3, k4])
    kr = np.array([k1 / K[0], km2, k3 / K[2], k4 / K[3]])
    return kf, kr


def gas_reaction_rates(T: float, C, prm: FullParams, c_ar=0.0, c_inert=0.0, lambda_inert=0.0) -> np.ndarray:
    """반응 1–4 의 순 속도 [mol/(m³ s)], 모양 (4, ...)."""
    C = np.asarray(C, dtype=float)
    kf, kr = gas_rate_constants(T, effective_pressure(T, C, prm, c_ar, c_inert, lambda_inert), prm)
    s4, s2, s26, s31, s22, h2 = C
    fwd = np.array([kf[0] * s4, kf[1] * s4 * s2, kf[2] * s26, kf[3] * s31])
    rev = np.array([kr[0] * s2 * h2, kr[1] * s26, kr[2] * s31 * h2, kr[3] * s22])
    return fwd - rev


def homogeneous_production(T: float, C, prm: FullParams, c_ar=0.0, c_inert=0.0, lambda_inert=0.0) -> np.ndarray:
    """성분별 기상 순 생성 속도 [mol/(m³ s)], 모양 (6, ...)."""
    r = gas_reaction_rates(T, C, prm, c_ar, c_inert, lambda_inert)
    return np.tensordot(NU_GAS.T, r, axes=(1, 0))


def vacant_fraction(T: float, C, prm: FullParams) -> np.ndarray:
    C = np.asarray(C, dtype=float)
    if np.any(C < 0):
        raise ValueError("농도는 0 이상이어야 합니다")
    s4, s2, s26, s31, s22, h2 = C
    vf = prm.vacancy_free_intermediates
    a = 4.0 * (prm.k5_at(T) * s4 + (0.0 if vf else prm.k8 * s31 + prm.k9 * s22))
    b = 2.0 * ((0.0 if vf else prm.k6 * s2) + (0.0 if prm.vacancy_free_disilane else prm.k7 * s26))
    k13 = prm.k13(T)
    c = 2.0 * k13 * prm.KH(T) * h2
    shape = np.shape(s4)
    a, b, c = (np.broadcast_to(x, shape).astype(float) for x in (a, b, c))
    lo, hi = np.zeros(shape), np.ones(shape)
    th = np.full(shape, 0.5)
    for _ in range(200):
        om = 1.0 - th
        f = a * th**2 + b * th - 2.0 * k13 * om + c * th**2 / om
        df = 2.0 * a * th + b + 2.0 * k13 + c * (2.0 * th * om + th**2) / om**2
        lo = np.where(f < 0, th, lo)
        hi = np.where(f >= 0, th, hi)
        step = th - f / df
        bad = (step <= lo) | (step >= hi) | ~np.isfinite(step)
        new = np.where(bad, 0.5 * (lo + hi), step)
        if np.all(np.abs(new - th) <= 1e-15):
            th = new
            break
        th = new
    else:
        raise RuntimeError("θ 반복이 수렴하지 않았습니다")
    return np.where((a == 0) & (b == 0) & (c == 0), 1.0, th)


@dataclass(frozen=True)
class SurfaceRates:
    theta: np.ndarray
    global_rates: np.ndarray  # (5, ...) r_α … r_ε [mol/(m² s)]
    production: np.ndarray  # (6, ...) 기체 성분 순 생성 [mol/(m² s)]
    si_growth: np.ndarray  # mol Si/(m² s)

    def growth_m_s(self, prm: FullParams):
        return self.si_growth * prm.m_si / prm.rho_si


def surface_rates(T: float, C, prm: FullParams, theta=None) -> SurfaceRates:
    """theta 를 주면 그 값을 쓴다(반응기 뉴턴 반복에서 음수로 잠깐 넘어간 농도에도 식을 매끄럽게 이어 쓰려는 용도).
    속도는 θ 가 정해지면 각 농도에 1차라서 이렇게 해도 수렴한 해(농도 ≥ 0)에서는 원래 식과 같다."""
    C = np.asarray(C, dtype=float)
    th = vacant_fraction(T, C, prm) if theta is None else np.asarray(theta, dtype=float)
    Lt = prm.site_density
    s4, s2, s26, s31, s22, h2 = C
    ra = prm.k5_at(T) * s4 * th**2 * Lt
    free = prm.vacancy_free_intermediates
    rb = prm.k6 * s2 * (1.0 if free else th) * Lt
    rg = prm.k7 * s26 * (1.0 if prm.vacancy_free_disilane else th) * Lt
    rd = prm.k8 * s31 * (1.0 if free else th**2) * Lt
    re = prm.k9 * s22 * (1.0 if free else th**2) * Lt
    prod = np.array([-ra + rg, -rb, -rg, -rd, -re, 2 * ra + rb + rg + 2 * rd + 2 * re])
    return SurfaceRates(th, np.array([ra, rb, rg, rd, re]), prod, ra + rb + rg + 2 * rd + 2 * re)


def fit_range_tag(T: float, p_total_Pa: float) -> Confidence:
    lo_p, hi_p = (float(x) for x in _p()["weerts1995_gas1_A"].conditions["pressure_Pa"])
    lo_t, hi_t = (float(x) for x in _p()["weerts1995_gas1_A"].conditions["temperature_K"])
    inside = lo_p <= p_total_Pa <= hi_p and lo_t <= T <= hi_t
    return Confidence.LITERATURE_EXTRAPOLATION if inside else Confidence.UNRESOLVED_HYPOTHESIS


def sample_full(n: int, seed: int = 0, base: FullParams | None = None) -> list[FullParams]:
    """표 5.6 의 95% 구간에서 표본. 회귀된 다섯 값(A1, A13', Ea13, A_H', ΔH_H)만 흔든다.

    A13·A_H 는 T_m = 915.5 K 재매개변수화 값으로 회귀되어 앞 인자와 에너지 사이 상관이 줄어 있으므로
    재매개변수화 공간(k(T_m), E)에서 서로 독립 정규로 뽑는다(원문은 상관 행렬을 주지 않는다 → 근사).
    나머지(k2–k9, B 값, 열역학)는 원문에서 고정값이라 구간이 없다.
    """
    base = base or weerts_full()
    p = {k: float(_v(k)) for k in ("weerts1995_gas1_A_ci95", "weerts1995_tab56_A13_reparam",
                                   "weerts1995_tab56_A13_reparam_ci95", "weerts1995_tab56_Ea13_ci95",
                                   "weerts1995_tab56_AH_reparam", "weerts1995_tab56_AH_reparam_ci95",
                                   "weerts1995_tab56_dHH_ci95", "weerts1995_6step_Tm")}
    tm = p["weerts1995_6step_Tm"]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a1 = base.r1.A + rng.normal(0, p["weerts1995_gas1_A_ci95"] / 1.96)
        f13 = 1 + rng.normal(0, p["weerts1995_tab56_A13_reparam_ci95"] / p["weerts1995_tab56_A13_reparam"] / 1.96)
        de13 = rng.normal(0, p["weerts1995_tab56_Ea13_ci95"] * 1e3 / 1.96)
        fh = 1 + rng.normal(0, p["weerts1995_tab56_AH_reparam_ci95"] / p["weerts1995_tab56_AH_reparam"] / 1.96)
        dhh = rng.normal(0, p["weerts1995_tab56_dHH_ci95"] * 1e3 / 1.96)
        # k13(T) = k13_nom(T_m) f13 exp(−(Ea13 + de13)/R (1/T − 1/T_m)) → A13' = A13 f13 exp(de13/(R T_m))
        out.append(replace(
            base,
            r1=replace(base.r1, A=a1),
            A13=base.A13 * f13 * np.exp(de13 / (R_GAS * tm)), Ea13=base.Ea13 + de13,
            AH=base.AH * fh * np.exp(dhh / (R_GAS * tm)), dHH=base.dHH + dhh,
        ))
    return out

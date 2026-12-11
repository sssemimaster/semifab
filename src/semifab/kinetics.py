"""SiH4 → 다결정 Si 표면 반응 속도 (1단계 2번 모듈).

Weerts 1995 박사논문 4.3절 6단계 모델 (기상 반응을 무시할 수 있는 영역)
-------------------------------------------------------------------
반응망 (표 4.1): SiH4 + 4* → Si(s) + 4H* (흡착 (1) 이 속도를 정함), H* ⇌ H^e + * (5), H^e + H* ⇌ H2 + 2* (6).
가정(4.3.2절): 랭뮤어 표면, 단층, 자리 균일, 흡착종 사이 상호작용 없음. 운동론적으로 의미 있는 표면종은 H* 뿐.

수소 원자 정상 상태 수지, 식 (4.10):
    4 k1 C_SiH4 L*²/L_t - 2 k5 L_H + 2 k5 K_H C_H2 L*²/L_H = 0,     L_t = L* + L_H   (4.7)
θ = L*/L_t (빈자리 비율) 로 나누면 L_t 가 약분된다:
    2 k1 C_SiH4 θ² - k5 (1-θ) + k5 K_H C_H2 θ²/(1-θ) = 0
좌변은 θ 에 대해 단조 증가하고 θ=0 에서 -k5 < 0 이므로 (0, 1] 에 근이 하나다.

속도 상수 (식 4.13–4.15, 표 4.4, 표준 상태 1 mol/m³, θ = 0.5):
    k1  = (z/2)(kT/h) exp(Δ‡S1/R) exp(-Δ‡H1/RT)      [m³/(mol s)]
    k5  = (kT/h) exp(Δ‡S5/R) exp(-Δ‡H5/RT)          [1/s]
    K_H = exp(ΔaS_H/R) exp(-ΔaH_H/RT)                [m³/mol]
성장 속도 (식 4.12): R_Si = k1 C_SiH4 θ² L_t · M_Si/ρ_Si.

신뢰도 태그
- 회귀 범위(표 4.3: 25–50 Pa, 863–963 K, 입구 H2/SiH4 ≤ 2) 안: [문헌 외삽] (다른 연구자의 회귀이고 우리 실측 검증 전).
- 범위 밖: [미규명 가설] (회귀 범위 밖으로 반응 기구를 넓히는 가정).
불확도 (몬테카를로)
- 원문은 k5, K_H 를 평균 온도 T_m = 915.5 K 기준으로 재매개변수화해 회귀했다(식 4.20, 4.21). 회귀 변수는
  (ΔS/R − ΔH/(R T_m)) 와 ΔH 이다.
- 표 4.4 의 엔트로피 구간은 엔탈피 구간을 T_m 으로 나눈 값과 거의 같다: ΔS5 ±16 vs ±14e3/915.5 = ±15.3,
  ΔS_H ±55 vs ±50e3/915.5 = ±54.6 J/(mol K). 그래서 [추론] 표의 ΔS 구간은 대부분 ΔH 오차가 역변환으로 옮겨 온 것이고
  두 값은 거의 완전히 상관되어 있다고 본다.
- 표본: ΔH ~ 정규(표 구간), ΔS = ΔS_표 + (ΔH − ΔH_표)/T_m + 독립 잔여분(표 구간² − (ΔH 구간/T_m)² 의 제곱근).
  ΔS1 은 ΔH1 이 0 으로 고정이라 독립으로 뽑는다.
- 독립 표본(상관 무시)은 900 K 범위를 네 자릿수 넘게 부풀려 쓰지 않는다. 이 추론은 원문에 명시되지 않았으므로
  범위 자체를 [미규명 가설] 수준의 근거로 본다(값의 태그와 별개, note 에 적는다).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq

from semifab.confidence import Confidence, Tagged
from semifab.data import load_parameters

R_GAS = 8.314462618  # J/(mol K)
K_B = 1.380649e-23
H_PLANCK = 6.62607015e-34
SOURCE = "weerts_thesis_1995"


@dataclass(frozen=True)
class SixStepParams:
    dS1: float  # J/(mol K)
    dH1: float  # J/mol
    dS5: float
    dH5: float
    dSH: float
    dHH: float
    site_density: float  # mol/m²
    z: float
    m_si: float  # kg/mol
    rho_si: float  # kg/m³


@lru_cache(maxsize=None)
def _params() -> dict:
    return {p.id: p for p in load_parameters() if p.source == SOURCE}


def weerts_six_step() -> SixStepParams:
    p = _params()
    v = lambda k: float(p[k].value)  # noqa: E731
    return SixStepParams(
        dS1=v("weerts1995_6step_dS1"), dH1=v("weerts1995_6step_dH1") * 1e3,
        dS5=v("weerts1995_6step_dS5"), dH5=v("weerts1995_6step_dH5") * 1e3,
        dSH=v("weerts1995_6step_dSH"), dHH=v("weerts1995_6step_dHH") * 1e3,
        site_density=v("weerts1995_site_density"), z=v("weerts1995_6step_z"),
        m_si=v("weerts1995_si_molar_mass") * 1e-3, rho_si=v("weerts1995_si_density"),
    )


def rate_constants(T: float, prm: SixStepParams) -> tuple[float, float, float]:
    """(k1 [m³/(mol s)], k5 [1/s], K_H [m³/mol])."""
    kt_h = K_B * T / H_PLANCK
    k1 = prm.z / 2.0 * kt_h * np.exp(prm.dS1 / R_GAS) * np.exp(-prm.dH1 / (R_GAS * T))
    k5 = kt_h * np.exp(prm.dS5 / R_GAS) * np.exp(-prm.dH5 / (R_GAS * T))
    kh = np.exp(prm.dSH / R_GAS) * np.exp(-prm.dHH / (R_GAS * T))
    return float(k1), float(k5), float(kh)


def vacant_fraction(T: float, c_sih4, c_h2, prm: SixStepParams):
    """빈자리 비율 θ = L*/L_t. 식 (4.7), (4.10). 배열 입력 가능.

    f(θ) = 2 k1 C_S θ² − k5 (1 − θ) + k5 K_H C_H2 θ²/(1 − θ) 는 (0, 1) 에서 단조 증가이고 f(0) = −k5 < 0.
    괄호 구간을 유지하는 뉴턴법(구간 밖으로 나가면 이분)으로 θ 의 절대 오차 1e-15 까지 푼다.
    """
    k1, k5, kh = rate_constants(T, prm)
    cs = np.asarray(c_sih4, dtype=float)
    ch = np.asarray(c_h2, dtype=float)
    cs, ch = np.broadcast_arrays(cs, ch)
    if np.any(cs < 0) or np.any(ch < 0):
        raise ValueError("농도는 0 이상이어야 합니다")
    a = 2.0 * k1 * cs
    b = k5 * kh * ch
    lo = np.zeros(cs.shape)
    hi = np.ones(cs.shape)
    # H2 가 없으면 θ → 1 근처 근이 있을 수 있으므로 (1 − θ) 를 직접 다루지 않고 구간 [0, 1] 에서 시작
    th = np.full(cs.shape, 0.5)
    for _ in range(200):
        one_m = 1.0 - th
        f = a * th**2 - k5 * one_m + b * th**2 / one_m
        df = 2.0 * a * th + k5 + b * (2.0 * th * one_m + th**2) / one_m**2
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
    # a = b = 0 (기체 없음) 이면 f = −k5(1−θ) 라 θ → 1
    th = np.where((a == 0) & (b == 0), 1.0, th)
    return float(th) if th.ndim == 0 else th


def vacant_fraction_brentq(T: float, c_sih4: float, c_h2: float, prm: SixStepParams) -> float:
    """검증용 스칼라 기준 구현 (scipy brentq)."""
    k1, k5, kh = rate_constants(T, prm)
    a = 2.0 * k1 * c_sih4
    b = k5 * kh * c_h2

    def f(th):
        return a * th**2 - k5 * (1.0 - th) + b * th**2 / (1.0 - th)

    hi = 1.0 - 1e-15
    if f(hi) <= 0.0:
        return 1.0
    return float(brentq(f, 0.0, hi, xtol=1e-15, rtol=1e-15))


def sih4_consumption_rate(T: float, c_sih4, c_h2, prm: SixStepParams | None = None):
    """표면 SiH4 소모 속도 [mol/(m² s)] = k1 C_SiH4 θ² L_t. 배열 입력 가능."""
    prm = prm or weerts_six_step()
    k1, _, _ = rate_constants(T, prm)
    cs = np.asarray(c_sih4, dtype=float)
    th = vacant_fraction(T, cs, c_h2, prm)
    out = k1 * cs * np.asarray(th) ** 2 * prm.site_density
    return float(out) if np.ndim(out) == 0 else out


def in_fit_range(T: float, p_total_Pa: float) -> bool:
    p = _params()
    plo, phi = p["weerts1995_6step_range_pressure"].value
    tlo, thi = p["weerts1995_6step_range_temperature"].value
    return plo <= p_total_Pa <= phi and tlo <= T <= thi


def growth_rate(
    T: float,
    p_sih4_Pa: float,
    p_h2_Pa: float,
    p_total_Pa: float | None = None,
    *,
    with_uncertainty: bool = False,
    n_samples: int = 2000,
    seed: int = 0,
) -> Tagged:
    """다결정 Si 성장 속도 [m/s] (식 4.12). p_total 은 회귀 범위 판정에만 쓴다(없으면 SiH4+H2)."""
    prm = weerts_six_step()
    c_s = p_sih4_Pa / (R_GAS * T)
    c_h = p_h2_Pa / (R_GAS * T)
    g = sih4_consumption_rate(T, c_s, c_h, prm) * prm.m_si / prm.rho_si
    p_tot = p_total_Pa if p_total_Pa is not None else p_sih4_Pa + p_h2_Pa
    tag = Confidence.LITERATURE_EXTRAPOLATION if in_fit_range(T, p_tot) else Confidence.UNRESOLVED_HYPOTHESIS
    ci = None
    note = "Weerts 1995 6단계 모델"
    if with_uncertainty:
        samples = _sample_growth(T, c_s, c_h, prm, n_samples, seed)
        lo, hi = np.percentile(samples, [2.5, 97.5])
        ci = (float(min(lo, g)), float(max(hi, g)))
        note += f"; 95% 범위는 표 4.4 구간을 T_m 재매개변수화 상관 [추론] 으로 표본 {n_samples}개"
    if tag == Confidence.UNRESOLVED_HYPOTHESIS:
        note += "; 회귀 범위(표 4.3) 밖"
    return Tagged(float(g), "m/s", tag, ci95=ci, sources=(SOURCE,), note=note)


def sample_six_step(n: int, seed: int = 0) -> list[SixStepParams]:
    """표 4.4 구간에서 매개변수 표본 (상관 처리는 모듈 설명 참고)."""
    prm = weerts_six_step()
    p = _params()
    half = {k: float(p[f"weerts1995_6step_{k}_ci95"].value) for k in ("dS1", "dS5", "dH5", "dSH", "dHH")}
    tm = float(p["weerts1995_6step_Tm"].value)
    rng = np.random.default_rng(seed)

    def resid(s_half, h_half_kj):
        return np.sqrt(max(s_half**2 - (h_half_kj * 1e3 / tm) ** 2, 0.0)) / 1.96

    out = []
    for _ in range(n):
        d_h5 = rng.normal(0, half["dH5"] * 1e3 / 1.96)
        d_hh = rng.normal(0, half["dHH"] * 1e3 / 1.96)
        out.append(SixStepParams(
            dS1=prm.dS1 + rng.normal(0, half["dS1"] / 1.96),
            dH1=prm.dH1,  # 원문에서 0 으로 고정
            dS5=prm.dS5 + d_h5 / tm + rng.normal(0, resid(half["dS5"], half["dH5"])),
            dH5=prm.dH5 + d_h5,
            dSH=prm.dSH + d_hh / tm + rng.normal(0, resid(half["dSH"], half["dHH"])),
            dHH=prm.dHH + d_hh,
            site_density=prm.site_density, z=prm.z, m_si=prm.m_si, rho_si=prm.rho_si,
        ))
    return out


def _sample_growth(T, c_s, c_h, prm: SixStepParams, n: int, seed: int) -> np.ndarray:
    return np.array([sih4_consumption_rate(T, c_s, c_h, q) * q.m_si / q.rho_si for q in sample_six_step(n, seed)])


def interwafer_rate_function(T: float, p_total_Pa: float, inert_fraction: float = 0.0,
                              prm: SixStepParams | None = None):
    """웨이퍼 사이 모듈(semifab.interwafer)에 넣을 R_s(y) [mol/(m² s)].

    기체가 SiH4(몰분율 y), H2, 불활성(고정 몰분율) 셋이라고 보고 y_H2 = 1 - inert - y.
    """
    prm = prm or weerts_six_step()
    c_tot = p_total_Pa / (R_GAS * T)

    def rate(y):
        y = np.asarray(y, dtype=float)
        return sih4_consumption_rate(T, c_tot * y, c_tot * np.clip(1.0 - inert_fraction - y, 0.0, None), prm)

    return rate

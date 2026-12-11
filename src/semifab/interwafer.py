"""웨이퍼 사이 공간의 반경 방향 반응-확산 (1단계 1번 모듈).

물리 모델 (docs/phase1.md §2)
- 간격 Δ 인 두 웨이퍼 사이를 높이 방향으로 평균한 1차원 원통 좌표 문제. 축 방향(웨이퍼 법선 방향) 농도 차이는 무시한다
  (Weerts 1995 박사논문 6.3.1.1, Damköhler-II ≪ 1 근거).
- 정상 상태, 등온, 등압. 기상 반응 없음(이 모듈 범위).
- 기체는 SiH4(A)와 생성물 H2(B) 두 성분. 표면 반응 A → Si(s) + ν B.
  1차원 정상 상태이고 r = 0 대칭이므로 몰 플럭스는 어디서나 N_B = -ν N_A.
  이 경우 2성분 확산(Stefan–Maxwell 과 같다)은 정확히
      N_A = -C D_AB / (1 + (ν - 1) y) · dy/dr
  가 된다 (Bird–Stewart–Lightfoot 의 2성분 확산식에 N_B = -ν N_A 를 넣은 결과).
  ν = 1 이면 등몰 역확산이라 Fick 식으로 돌아가고, SiH4 → Si + 2 H2 는 ν = 2.
- 보존식 (간격 Δ, 양쪽 웨이퍼 면 두 개):
      Δ · (1/r) d/dr (r N_A) = -2 R_s(y)
  R_s 는 웨이퍼 한 면의 SiH4 소모 속도 [mol/(m^2 s)].
- 경계 조건: r = 0 에서 dy/dr = 0, r = R 에서 y = y_edge (환형 구역 값).

검증 (tests/test_interwafer.py)
- ν = 1, R_s = k_s C y 일 때 해석해 y/y_edge = I0(φ r/R)/I0(φ), φ² = 2 k_s R² / (D Δ).
- 가장자리로 들어오는 몰 유량 = 웨이퍼 두 면 소모 총량 (질량 보존).
- scipy.integrate.solve_bvp 로 따로 푼 결과와 일치 (코드 실수 확인용).
- 격자를 줄일 때 2차 수렴.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.linalg import solve_banded
from scipy.special import i0e, i1e

from semifab.confidence import Confidence, Tagged

# 이 모듈의 모델(높이 평균 1차원, 2성분 확산)은 문헌 모델이며 우리 실측 비교(2단계) 전이다.
MODEL_TAG = Confidence.LITERATURE_EXTRAPOLATION

RateFn = Callable[[np.ndarray], np.ndarray]


def thiele_modulus(radius_m: float, gap_m: float, diffusivity_m2_s: float, k_s_m_s: float) -> float:
    """φ = R sqrt(2 k_s / (D Δ)). k_s 는 1차 표면 반응 속도 상수 [m/s] (R_s = k_s C y)."""
    return radius_m * np.sqrt(2.0 * k_s_m_s / (diffusivity_m2_s * gap_m))


def analytic_first_order_profile(r_over_R: np.ndarray, phi: float) -> np.ndarray:
    """y(r)/y_edge = I0(φ r/R)/I0(φ). 지수 스케일 함수로 큰 φ 에서도 넘치지 않게 계산."""
    x = np.asarray(r_over_R, dtype=float)
    return i0e(phi * x) / i0e(phi) * np.exp(phi * (x - 1.0))


def effectiveness_factor(phi: float) -> float:
    """웨이퍼 평균 증착 속도 / 가장자리 농도 기준 속도 = 2 I1(φ) / (φ I0(φ))."""
    if phi == 0.0:
        return 1.0
    return float(2.0 * i1e(phi) / (phi * i0e(phi)))


@dataclass(frozen=True)
class InterwaferSolution:
    r_m: np.ndarray  # 셀 중심
    y: np.ndarray  # SiH4 몰분율
    rate_mol_m2_s: np.ndarray  # 웨이퍼 한 면 소모 속도
    edge_inflow_mol_s: float  # r = R 로 들어오는 SiH4 몰 유량
    consumption_mol_s: float  # 두 면 소모 총량
    mean_rate_mol_m2_s: float  # 면적 평균
    tag: Confidence
    sources: tuple[str, ...]

    @property
    def mass_balance_rel_error(self) -> float:
        return abs(self.edge_inflow_mol_s - self.consumption_mol_s) / max(abs(self.consumption_mol_s), 1e-300)

    def mean_rate(self) -> Tagged:
        return Tagged(self.mean_rate_mol_m2_s, "mol/(m^2*s)", self.tag, sources=self.sources,
                      note="웨이퍼 한 면, 면적 평균 SiH4 소모 속도")

    def nonuniformity(self) -> Tagged:
        """(최대 - 최소) / (최대 + 최소), 증착 속도 기준."""
        hi, lo = float(self.rate_mol_m2_s.max()), float(self.rate_mol_m2_s.min())
        return Tagged((hi - lo) / (hi + lo), "1", self.tag, sources=self.sources,
                      note="웨이퍼 안 증착 속도 (max-min)/(max+min)")


def solve_interwafer(
    *,
    radius_m: float,
    gap_m: float,
    total_concentration_mol_m3: float,
    diffusivity_m2_s: float,
    y_edge: float,
    rate: RateFn,
    rate_derivative: RateFn | None = None,
    nu_product: float = 1.0,
    n_cells: int = 200,
    input_tags: tuple[Confidence, ...] = (),
    sources: tuple[str, ...] = (),
    tol: float = 1e-12,
    max_iter: int = 50,
) -> InterwaferSolution:
    """유한 체적법 + 뉴턴 반복으로 푼다.

    rate(y) 는 웨이퍼 한 면의 SiH4 소모 속도 [mol/(m^2 s)], y 는 SiH4 몰분율 배열.
    rate_derivative 가 없으면 수치 미분을 쓴다.
    결과 태그는 이 모델의 태그와 input_tags 중 가장 약한 것.
    """
    if not (radius_m > 0 and gap_m > 0 and diffusivity_m2_s > 0 and total_concentration_mol_m3 > 0):
        raise ValueError("반지름, 간격, 확산 계수, 전체 농도는 양수여야 합니다")
    if not 0.0 < y_edge <= 1.0:
        raise ValueError("y_edge 는 0 초과 1 이하")
    if nu_product < 0:
        raise ValueError("nu_product 는 0 이상")

    n = n_cells
    dr = radius_m / n
    faces = np.linspace(0.0, radius_m, n + 1)
    rc = 0.5 * (faces[:-1] + faces[1:])
    area = 0.5 * (faces[1:] ** 2 - faces[:-1] ** 2)  # ∫ r dr, 각도 2π 는 양변에서 약분
    C, D = total_concentration_mol_m3, diffusivity_m2_s

    def deff(y):
        return D / (1.0 + (nu_product - 1.0) * y)

    def d_deff(y):
        return -D * (nu_product - 1.0) / (1.0 + (nu_product - 1.0) * y) ** 2

    def rate_and_slope(y):
        r = np.asarray(rate(y), dtype=float)
        if rate_derivative is not None:
            s = np.asarray(rate_derivative(y), dtype=float)
        else:
            h = 1e-7 * np.maximum(np.abs(y), 1e-6)
            s = (np.asarray(rate(y + h), dtype=float) - r) / h
        return r, s

    def residual_and_jacobian(y):
        # 면 i+1/2 (i = 0..n-2) 의 플럭스: 산술 평균 D_eff 사용
        ym = 0.5 * (y[:-1] + y[1:])
        dm = deff(ym)
        g = (y[1:] - y[:-1]) / dr
        flux_in = faces[1:-1] * C * dm * g  # r · C D dy/dr (안쪽에서 바깥 방향 기울기 × 확산)
        # 가장자리 면: 셀 중심 ~ r=R 반 칸
        ye = y_edge
        yb = 0.5 * (y[-1] + ye)
        ge = (ye - y[-1]) / (0.5 * dr)
        flux_edge = radius_m * C * deff(yb) * ge
        r, s = rate_and_slope(y)
        F = np.zeros(n)
        # 셀 i: Δ [ (r C D_eff dy/dr)_{i+1/2} - (...)_{i-1/2} ] = 2 R_s(y_i) · area_i
        F[:-1] += gap_m * flux_in
        F[1:] -= gap_m * flux_in
        F[-1] += gap_m * flux_edge
        F -= 2.0 * r * area
        # 야코비안 (삼중 대각)
        lo = np.zeros(n)  # dF_i/dy_{i-1}
        di = np.zeros(n)
        up = np.zeros(n)  # dF_i/dy_{i+1}
        dflux_dyl = faces[1:-1] * C * (0.5 * d_deff(ym) * g - dm / dr)
        dflux_dyr = faces[1:-1] * C * (0.5 * d_deff(ym) * g + dm / dr)
        di[:-1] += gap_m * dflux_dyl
        up[:-1] += gap_m * dflux_dyr
        di[1:] -= gap_m * dflux_dyr
        lo[1:] -= gap_m * dflux_dyl
        di[-1] += gap_m * radius_m * C * (0.5 * d_deff(yb) * ge - deff(yb) / (0.5 * dr))
        di -= 2.0 * s * area
        return F, lo, di, up, flux_edge, r

    y = np.full(n, y_edge)
    for _ in range(max_iter):
        F, lo, di, up, flux_edge, r = residual_and_jacobian(y)
        ab = np.zeros((3, n))
        ab[0, 1:] = up[:-1]
        ab[1] = di
        ab[2, :-1] = lo[1:]
        dy = solve_banded((1, 1), ab, -F)
        y_new = np.clip(y + dy, 0.0, 1.0)
        if np.max(np.abs(y_new - y)) < tol * max(y_edge, 1e-30):
            y = y_new
            break
        y = y_new
    else:
        raise RuntimeError("뉴턴 반복이 수렴하지 않았습니다")

    F, lo, di, up, flux_edge, r = residual_and_jacobian(y)
    two_pi = 2.0 * np.pi
    inflow = two_pi * gap_m * flux_edge
    consumption = two_pi * 2.0 * float(np.sum(r * area))
    mean_rate = float(np.sum(r * area) / (0.5 * radius_m**2))
    return InterwaferSolution(
        r_m=rc,
        y=y,
        rate_mol_m2_s=r,
        edge_inflow_mol_s=float(inflow),
        consumption_mol_s=consumption,
        mean_rate_mol_m2_s=mean_rate,
        tag=Confidence.weakest(MODEL_TAG, *input_tags),
        sources=tuple(sources),
    )

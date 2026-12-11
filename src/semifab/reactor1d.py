"""튜브 축 방향 1차원 두 구역 반응기 모델 (1단계 3번 모듈).

모델: Weerts 1995 박사논문 6.3.1 (182–189쪽). 식은 원문 쪽 이미지에서 읽었다.
- 환형 구역(웨이퍼 묶음 바깥과 튜브 벽 사이): 축 방향 대류 + 확산, 평평한 속도 분포.
      dN_i^a/dz = 2/(Rt² − Rw²) · [ Rt (1 + α) Σ ν r_s  +  Rw N_i^w|_{r=Rw} ] + Σ ν r_v          (6.6)
  N_i^w|_{Rw} 는 웨이퍼 사이 구역에서 가장자리로 나오는 플럭스(간격 Δ 에 대해 높이 평균), 식 (6.7).
- 경계 조건 (Danckwerts 닫힌 용기): z = 0 에서 N_i^a = u0 C y_i,0 (6.8), z = L 에서 dy_i/dz = 0 (6.10).
- 다성분 확산은 Stefan–Maxwell (6.11). 원문 (6.11) 좌변은 dy/dr 로 인쇄되어 있으나 환형 구역 식이라 dz 로 읽는다(오식 판단).

이 구현의 범위
- 기체는 SiH4 + H2 두 성분. 반응은 Weerts 6단계 표면 반응(semifab.kinetics) 하나, 기상 반응 없음(r_v = 0).
  두 성분이므로 Stefan–Maxwell 은 dy/dz = (y N − N_S)/(C D), N = N_S + N_H.
- 표면 반응 SiH4 → Si(s) + 2 H2 라서 SiH4 한 몰이 사라질 때 기체 몰수가 1 늘어난다. N(z) = F0 + (ν − 1)(F0 y0 − N_S(z)).
- 같은 반응 속도식을 튜브 벽과 보트(면적비 α)에도 쓴다(원문 식 6.6 과 같다). 웨이퍼 구간 밖(예열·하류) 증착은 무시(원문 가정).
- 등온, 등압. 웨이퍼 두께 무시. 웨이퍼 사이 구역은 semifab.interwafer.

수치 방법
- 웨이퍼 사이 가장자리 플럭스 J(y)(간격 평균, 안쪽 방향)는 가장자리 몰분율 y 하나의 함수다(등온·등압, 두 성분).
  체비셰프–로바토 점에서 웨이퍼 사이 문제를 정확히 풀고 무게 중심 보간으로 J(y) 를 만든다. 보간 오차는 테스트에서 직접 해와 비교.
- 환형 구역은 무차원 (y, n = N_S/F0) 2변수 경계값 문제. 기본은 scipy solve_bvp(콜로케이션), 검증용으로 사격법(DOP853 + brentq)을 따로 둔다.
- 웨이퍼별 결과는 웨이퍼 위치의 y 에서 웨이퍼 사이 문제를 다시 직접 풀어 낸다(보간 아님).

유량 기준 조건
- sccm 을 몰 유량으로 바꾸는 기준 온도·압력은 출처마다 다르다(0 °C 101.325 kPa, 0 °C 100 kPa 등, data/parameters/reactor_model.yaml).
  호출하는 쪽이 FlowReference 로 반드시 고른다. 기본값을 두지 않는다.
- Weerts 식 (6.9) 상수 5.66e-6 은 기준 25 °C, 101.325 kPa 와 같다(0 °C 대비 몰 유량 약 9% 작다). Weerts 모델 재현에만 쓴다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable

import numpy as np
from scipy.integrate import quad, solve_bvp, solve_ivp
from scipy.interpolate import BarycentricInterpolator
from scipy.optimize import brentq

from semifab import kinetics
from semifab.confidence import Confidence, Tagged
from semifab.data import load_parameters
from semifab.interwafer import solve_interwafer
from semifab.transport import sih4_h2_diffusivity

R_GAS = 8.314462618
NU_SIH4 = 2.0  # SiH4 → Si(s) + 2 H2
MODEL_TAG = Confidence.LITERATURE_EXTRAPOLATION
MODEL_SOURCES = ("weerts_thesis_1995",)


@lru_cache(maxsize=None)
def _params() -> dict:
    return {p.id: p for p in load_parameters()}


# ---------------------------------------------------------------- 유량 기준


@dataclass(frozen=True)
class FlowReference:
    """sccm → mol/s 변환 기준."""

    label: str
    mol_per_s_per_sccm: float
    sources: tuple[str, ...] = ()

    @classmethod
    def from_conditions(cls, temperature_K: float, pressure_Pa: float, label: str | None = None,
                        sources: tuple[str, ...] = ()) -> "FlowReference":
        k = 1e-6 / 60.0 * pressure_Pa / (R_GAS * temperature_K)
        return cls(label or f"{temperature_K:g} K, {pressure_Pa:g} Pa", k, sources)

    @classmethod
    def weerts_eq69(cls) -> "FlowReference":
        """Weerts 식 (6.9): u0 = c T ΣQ / (A p) → 몰 플럭스 u0 C = c ΣQ /(A R). 즉 sccm 당 c/R mol/s."""
        c = float(_params()["weerts1995_eq69_constant"].value)
        return cls("Weerts 1995 식 (6.9) 상수", c / R_GAS, ("weerts_thesis_1995",))


ZERO_C_1ATM = FlowReference.from_conditions(273.15, 101325.0, "0 °C, 101.325 kPa")
ZERO_C_100KPA = FlowReference.from_conditions(273.15, 1.0e5, "0 °C, 100 kPa (MKS 기술 문서)", ("mks_mass_flow_technote",))


def sccm_to_mol_s(q_sccm: float, reference: FlowReference) -> float:
    return q_sccm * reference.mol_per_s_per_sccm


# ---------------------------------------------------------------- 형상


@dataclass(frozen=True)
class TubeGeometry:
    tube_radius_m: float
    wafer_radius_m: float
    wafer_pitch_m: float
    n_wafers: int
    boat_area_ratio: float
    sources: tuple[str, ...] = ()

    def __post_init__(self):
        if not (self.tube_radius_m > self.wafer_radius_m > 0 and self.wafer_pitch_m > 0 and self.n_wafers >= 2):
            raise ValueError("Rt > Rw > 0, 간격 > 0, 웨이퍼 2장 이상이어야 합니다")
        if self.boat_area_ratio < 0:
            raise ValueError("보트 면적비는 0 이상")

    @property
    def wafer_section_length_m(self) -> float:
        return (self.n_wafers - 1) * self.wafer_pitch_m

    @property
    def annulus_area_m2(self) -> float:
        return np.pi * (self.tube_radius_m**2 - self.wafer_radius_m**2)

    @property
    def wall_perimeter_m(self) -> float:
        """반응하는 벽 둘레 (튜브 + 보트), 2π Rt (1 + α)."""
        return 2.0 * np.pi * self.tube_radius_m * (1.0 + self.boat_area_ratio)

    @property
    def edge_perimeter_m(self) -> float:
        return 2.0 * np.pi * self.wafer_radius_m

    @classmethod
    def weerts_tempress(cls) -> "TubeGeometry":
        """Weerts 1995 표 6.1 / Weerts 1996 CES 표 1 의 TEMPRESS 반응기."""
        p = _params()
        return cls(
            tube_radius_m=float(p["weerts1996_tempress_tube_radius"].value),
            wafer_radius_m=float(p["weerts1996_tempress_wafer_radius"].value),
            wafer_pitch_m=float(p["weerts1996_tempress_wafer_spacing"].value),
            n_wafers=int(p["weerts1996_tempress_wafer_count"].value),
            boat_area_ratio=float(p["weerts1995_boat_tube_area_ratio"].value),
            sources=("weerts_ces_1996", "weerts_thesis_1995"),
        )


# ---------------------------------------------------------------- 환형 구역 경계값 문제 (반응식과 무관한 핵심)


@dataclass(frozen=True)
class AnnulusSolution:
    zeta: np.ndarray  # z/L
    y: np.ndarray  # SiH4 몰분율
    n: np.ndarray  # N_S / F0
    peclet: float
    y_feed: float
    nu: float
    sol: Callable[[np.ndarray], np.ndarray] = field(repr=False, default=None)
    method: str = "bvp"

    def at(self, zeta) -> tuple[np.ndarray, np.ndarray]:
        out = self.sol(np.asarray(zeta, dtype=float))
        return out[0], out[1]

    @property
    def outlet_sih4_fraction_of_feed(self) -> float:
        return float(self.n[-1] / self.y_feed)


def solve_annulus(
    *,
    peclet: float,
    damkohler_fn: Callable[[np.ndarray], np.ndarray],
    y_feed: float,
    nu: float = NU_SIH4,
    method: str = "bvp",
    tol: float = 1e-10,
    n_initial: int = 41,
) -> AnnulusSolution:
    """무차원 환형 구역 문제.

        dy/dζ = Pe (y n_tot − n),     n_tot = 1 + (ν − 1)(y_feed − n)
        dn/dζ = −g(y)                 g = L S(y) / F0   (S: 부피당 SiH4 소모 [mol/(m³ s)])
        n(0) = y_feed,                 y(1) n_tot(1) − n(1) = 0   (dy/dζ = 0)
    """
    if peclet <= 0:
        raise ValueError("Pe > 0")
    if not 0 < y_feed <= 1:
        raise ValueError("y_feed 는 0 초과 1 이하")

    def ntot(n):
        return 1.0 + (nu - 1.0) * (y_feed - n)

    def rhs(z, u):
        y, n = u
        return np.vstack([peclet * (y * ntot(n) - n), -np.asarray(damkohler_fn(np.clip(y, 0.0, 1.0)))])

    if method == "bvp":
        def bc(ua, ub):
            return np.array([ua[1] - y_feed, ub[0] * ntot(ub[1]) - ub[1]])

        z0 = np.linspace(0.0, 1.0, n_initial)
        u0 = np.vstack([np.full_like(z0, y_feed), np.full_like(z0, y_feed)])
        res = solve_bvp(rhs, bc, z0, u0, tol=tol, max_nodes=200000, bc_tol=tol)
        if not res.success:
            raise RuntimeError(f"solve_bvp 실패: {res.message}")
        return AnnulusSolution(res.x, res.y[0], res.y[1], peclet, y_feed, nu, res.sol, "bvp")

    if method == "shooting":
        def integrate(y0):
            return solve_ivp(lambda z, u: rhs(z, u[:, None])[:, 0], (0.0, 1.0), [y0, y_feed],
                             method="DOP853", rtol=1e-12, atol=1e-14, dense_output=True)

        def resid(y0):
            r = integrate(y0)
            y1, n1 = r.y[:, -1]
            return y1 * ntot(n1) - n1

        y0 = brentq(resid, 1e-12, y_feed, xtol=1e-14, rtol=1e-13)
        r = integrate(y0)
        return AnnulusSolution(r.t, r.y[0], r.y[1], peclet, y_feed, nu, r.sol, "shooting")

    raise ValueError("method 는 'bvp' 또는 'shooting'")


def plug_flow_sanity(damkohler_fn, y_feed: float, nu: float = NU_SIH4) -> Callable[[np.ndarray], np.ndarray]:
    """확산이 없는 극한(Pe → ∞): y = n/n_tot 로 dn/dζ = −g(y) 를 초기값 문제로 푼 해. 검증용."""
    def f(z, u):
        n = u[0]
        y = n / (1.0 + (nu - 1.0) * (y_feed - n))
        return [-float(np.asarray(damkohler_fn(np.array([y])))[0])]

    r = solve_ivp(f, (0.0, 1.0), [y_feed], method="DOP853", rtol=1e-12, atol=1e-14, dense_output=True)
    return lambda z: r.sol(z)[0]


def danckwerts_first_order_outlet(peclet: float, damkohler: float) -> float:
    """ν = 1, g = Da·y 일 때 출구 y(1)/y_feed (Danckwerts 닫힌 용기 해석해, Wehner–Wilhelm 1956)."""
    q = np.sqrt(1.0 + 4.0 * damkohler / peclet)
    a = peclet / 2.0
    # 4q e^{a} / [(1+q)² e^{aq} − (1−q)² e^{−aq}], 지수 넘침 방지 위해 e^{aq} 로 나눔
    return float(4.0 * q * np.exp(a - a * q) / ((1 + q) ** 2 - (1 - q) ** 2 * np.exp(-2.0 * a * q)))


# ---------------------------------------------------------------- 웨이퍼 사이 플럭스 표


@dataclass(frozen=True)
class EdgeFluxTable:
    """J(y): 웨이퍼 사이 구역으로 들어가는 SiH4 플럭스 [mol/(m² s)], 가장자리 원통면(높이 = 간격) 기준."""

    y_nodes: np.ndarray
    j_nodes: np.ndarray
    interp: BarycentricInterpolator = field(repr=False)

    def __call__(self, y):
        return self.interp(np.asarray(y, dtype=float))


def build_edge_flux_table(*, geometry: TubeGeometry, C: float, D: float, rate, n_nodes: int = 33,
                          n_cells: int = 200) -> EdgeFluxTable:
    k = np.arange(n_nodes)
    y_nodes = 0.5 * (1.0 - np.cos(np.pi * k / (n_nodes - 1)))  # 체비셰프–로바토, [0, 1]
    j = np.zeros(n_nodes)
    for i, ye in enumerate(y_nodes):
        if ye == 0.0:
            continue
        s = solve_interwafer(radius_m=geometry.wafer_radius_m, gap_m=geometry.wafer_pitch_m,
                             total_concentration_mol_m3=C, diffusivity_m2_s=D, y_edge=float(ye),
                             rate=rate, nu_product=NU_SIH4, n_cells=n_cells)
        j[i] = s.edge_inflow_mol_s / (geometry.edge_perimeter_m * geometry.wafer_pitch_m)
    return EdgeFluxTable(y_nodes, j, BarycentricInterpolator(y_nodes, j))


# ---------------------------------------------------------------- 전체 반응기


@dataclass(frozen=True)
class ReactorResult:
    geometry: TubeGeometry
    temperature_K: float
    pressure_Pa: float
    flow_reference: FlowReference
    diffusivity_m2_s: float
    inlet_velocity_m_s: float
    peclet: float
    annulus: AnnulusSolution
    wafer_z_m: np.ndarray
    wafer_y_edge: np.ndarray
    wafer_growth_m_s: np.ndarray  # 면적 평균, 웨이퍼 한 면
    wafer_nonuniformity: np.ndarray  # (max−min)/(max+min)
    wall_growth_m_s: np.ndarray  # 웨이퍼 위치에서 튜브 벽
    sih4_conversion: float
    mass_balance_rel_error: float
    interwafer_mass_balance_max: float
    tag: Confidence
    sources: tuple[str, ...]
    notes: tuple[str, ...]

    def mean_growth(self) -> Tagged:
        return Tagged(float(self.wafer_growth_m_s.mean()), "m/s", self.tag, sources=self.sources,
                      note="웨이퍼 전체 평균 성장 속도")

    def wafer_to_wafer_nonuniformity(self) -> Tagged:
        g = self.wafer_growth_m_s
        return Tagged(float((g.max() - g.min()) / (g.max() + g.min())), "1", self.tag, sources=self.sources,
                      note="웨이퍼 사이 평균 성장 속도 (max−min)/(max+min)")


def simulate_lpcvd_poly(
    *,
    temperature_K: float,
    pressure_Pa: float,
    sih4_sccm: float,
    h2_sccm: float = 0.0,
    geometry: TubeGeometry,
    flow_reference: FlowReference,
    kinetic_params: kinetics.SixStepParams | None = None,
    diffusivity_factor: float = 1.0,
    n_table: int = 33,
    n_cells: int = 200,
    method: str = "bvp",
) -> ReactorResult:
    """등온 1차원 두 구역 모델로 웨이퍼별 다결정 Si 성장 속도를 계산한다 (SiH4/H2 공급)."""
    if sih4_sccm <= 0 or h2_sccm < 0:
        raise ValueError("SiH4 유량 > 0, H2 유량 ≥ 0")
    T, P, g = temperature_K, pressure_Pa, geometry
    prm = kinetic_params or kinetics.weerts_six_step()
    C = P / (R_GAS * T)
    d_tag = sih4_h2_diffusivity(T, P)
    D = d_tag.value * diffusivity_factor

    f_total = sccm_to_mol_s(sih4_sccm + h2_sccm, flow_reference)  # mol/s
    y_feed = sih4_sccm / (sih4_sccm + h2_sccm)
    F0 = f_total / g.annulus_area_m2  # 입구 전체 몰 플럭스
    u0 = F0 / C
    L = g.wafer_section_length_m
    pe = u0 * L / D

    rate = kinetics.interwafer_rate_function(T, P, prm=prm)  # y → mol/(m² s)
    table = build_edge_flux_table(geometry=g, C=C, D=D, rate=rate, n_nodes=n_table, n_cells=n_cells)

    def source(y):  # 부피당 SiH4 소모 [mol/(m³ s)]
        return (g.wall_perimeter_m * rate(y) + g.edge_perimeter_m * table(y)) / g.annulus_area_m2

    def g_fn(y):
        return L * source(y) / F0

    ann = solve_annulus(peclet=pe, damkohler_fn=g_fn, y_feed=y_feed, method=method)

    # 질량 수지: 입구 − 출구 = ∫ 소모 (해의 연속 함수를 직접 적분)
    consumed, _ = quad(lambda z: float(g_fn(np.atleast_1d(ann.at(z)[0]))[0]), 0.0, 1.0, epsabs=1e-14, epsrel=1e-12,
                       limit=200)
    lost = y_feed - ann.n[-1]
    mb = abs(consumed - lost) / max(lost, 1e-300)

    zw = np.arange(g.n_wafers) * g.wafer_pitch_m
    yw, _ = ann.at(zw / L)
    growth = np.empty(g.n_wafers)
    nonu = np.empty(g.n_wafers)
    iw_mb = 0.0
    for i, ye in enumerate(yw):
        s = solve_interwafer(radius_m=g.wafer_radius_m, gap_m=g.wafer_pitch_m, total_concentration_mol_m3=C,
                             diffusivity_m2_s=D, y_edge=float(ye), rate=rate, nu_product=NU_SIH4, n_cells=n_cells)
        growth[i] = s.mean_rate_mol_m2_s * prm.m_si / prm.rho_si
        nonu[i] = s.nonuniformity().value
        iw_mb = max(iw_mb, s.mass_balance_rel_error)
    wall = np.asarray(rate(yw)) * prm.m_si / prm.rho_si

    k_tag = Confidence.LITERATURE_EXTRAPOLATION if kinetics.in_fit_range(T, P) else Confidence.UNRESOLVED_HYPOTHESIS
    tag = Confidence.weakest(MODEL_TAG, k_tag, d_tag.tag)
    notes = [
        f"유량 기준: {flow_reference.label}",
        "기상 반응 없음, 등온, 웨이퍼 구간 밖 증착 무시 (Weerts 6.3.1 가정)",
        "튜브 벽·보트에 웨이퍼와 같은 표면 반응 속도식 적용",
    ]
    if k_tag == Confidence.UNRESOLVED_HYPOTHESIS:
        notes.append("반응 속도식 회귀 범위(표 4.3) 밖")
    if diffusivity_factor != 1.0:
        notes.append(f"확산 계수 배율 {diffusivity_factor:g}")
    sources = tuple(dict.fromkeys(MODEL_SOURCES + g.sources + (kinetics.SOURCE,) + d_tag.sources + flow_reference.sources))
    return ReactorResult(
        geometry=g, temperature_K=T, pressure_Pa=P, flow_reference=flow_reference, diffusivity_m2_s=D,
        inlet_velocity_m_s=u0, peclet=pe, annulus=ann, wafer_z_m=zw, wafer_y_edge=np.asarray(yw),
        wafer_growth_m_s=growth, wafer_nonuniformity=nonu, wall_growth_m_s=wall,
        sih4_conversion=float(lost / y_feed), mass_balance_rel_error=float(mb), interwafer_mass_balance_max=iw_mb,
        tag=tag, sources=sources, notes=tuple(notes),
    )


def simulate_with_uncertainty(*, n_samples: int = 64, seed: int = 0, **kwargs) -> dict:
    """반응 속도(표 4.4, 상관 반영) 와 확산 계수(모형 오차 95% 범위, 구간 안 균등 분포로 가정)를 함께 뽑아 전파.

    반환: 공칭 결과와 웨이퍼별 성장 속도 2.5/97.5 백분위.
    확산 계수 분포를 균등으로 둔 것은 가정이다(근거가 된 실측 비교가 범위만 준다).
    """
    nominal = simulate_lpcvd_poly(**kwargs)
    d = sih4_h2_diffusivity(kwargs["temperature_K"], kwargs["pressure_Pa"])
    rng = np.random.default_rng(seed + 1)
    if d.ci95 is not None:
        factors = rng.uniform(d.ci95[0] / d.value, d.ci95[1] / d.value, n_samples)
    else:
        factors = np.ones(n_samples)
    samples = kinetics.sample_six_step(n_samples, seed)
    growth = np.empty((n_samples, nominal.geometry.n_wafers))
    for i, (q, f) in enumerate(zip(samples, factors)):
        kw = dict(kwargs, kinetic_params=q, diffusivity_factor=f, n_table=min(kwargs.get("n_table", 33), 17))
        growth[i] = simulate_lpcvd_poly(**kw).wafer_growth_m_s
    lo, hi = np.percentile(growth, [2.5, 97.5], axis=0)
    return {
        "nominal": nominal,
        "growth_lo": np.minimum(lo, nominal.wafer_growth_m_s),
        "growth_hi": np.maximum(hi, nominal.wafer_growth_m_s),
        "n_samples": n_samples,
        "note": "반응 속도 표 4.4 구간(T_m 재매개변수화 상관 [추론]) + 확산 계수 모형 오차 범위(균등 가정)",
    }

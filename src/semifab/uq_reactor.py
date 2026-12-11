"""다성분 반응기(reactor_multi)의 불확도 전파: 반응 속도·확산 계수 + 실험 조건(온도·압력·유량·형상).

2단계 판정(docs/phase2_preregistration.md)에 쓰는 예측 띠를 만든다. 실측은 여기서 읽지 않는다.

입력 불확도(모두 data/parameters 에 출처와 함께 있음):
  - 반응 속도: Weerts 표 5.6 의 95 % 구간(gas_kinetics.sample_full)                         [검증된 물리식의 회귀 구간]
  - 확산 계수: Chapman–Enskog 모형 오차 95 % 범위(transport.sih4_h2_diffusivity), 구간 안 균등  [문헌 외삽]
  - 온도: 공간 균일도 ±1 K(Weerts 원문) + K형 열전대 허용차(IEC 60584-1 등급, 원문에 등급 없음) [문헌 외삽]
  - 압력: Baratron 범용 계열 ±0.5 % of reading(222 사양서 없음)                              [문헌 외삽]
  - 유량: Brooks 5850E ±1 % of full scale, 최대 눈금은 가정                                  [미규명 가설]
  - 관 반경: 원문 안 불일치(본문 0.066 m, 표 0.067 m)와 표 값의 반올림 폭 → [0.066, 0.0675] m
사양 한계(±)는 GUM 관례대로 구간 안 균등 분포로 본다(가정). 입력끼리는 독립으로 둔다(가정).
반영하지 않은 것: 웨이퍼 반지름·간격의 공차(원문에 없음), 축 방향 온도 분포의 모양(균일도 한계만 있음).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import gas_kinetics as gk
from .data import load_parameters
from .reactor1d import FlowReference, TubeGeometry
from .reactor_multi import simulate_multi
from .transport import sih4_h2_diffusivity

INPUT_NAMES = ("temperature", "pressure", "flow", "tube_radius", "diffusivity", "kinetics")


def _p():
    return {p.id: p for p in load_parameters()}


@dataclass(frozen=True)
class TempressInputUncertainty:
    """TEMPRESS 실험 조건의 반폭(균등 분포 한계)."""

    temperature_uniformity_K: float
    thermocouple_K: float
    pressure_rel: float
    flow_rel: float
    tube_radius_range_m: tuple[float, float]
    thermocouple_class: int

    @property
    def temperature_halfwidth_K(self) -> float:
        """두 균등 성분 합의 최대 폭(띠 계산은 표본으로 하고, 이 값은 한 번에 하나씩 민감도용)."""
        return self.temperature_uniformity_K + self.thermocouple_K


def tempress_input_uncertainty(temperature_K: float, sih4_sccm: float, thermocouple_class: int = 1) -> TempressInputUncertainty:
    p = _p()
    t_c = temperature_K - 273.15
    rel = {1: "iec60584_type_k_class1_relative", 2: "iec60584_type_k_class2_relative"}[thermocouple_class]
    fs = float(p["tempress_mfc_full_scale_assumed"].value)
    acc_fs = float(p["brooks5850e_accuracy_full_scale"].value) / 100
    d_text = float(p["weerts1995_tempress_tube_inner_diameter_text"].value)
    r_table = float(p["weerts1996_tempress_tube_radius"].value)
    return TempressInputUncertainty(
        temperature_uniformity_K=float(p["weerts1996_tempress_temperature_uniformity"].value),
        thermocouple_K=float(p[rel].value) / 100 * abs(t_c),
        pressure_rel=float(p["mks_baratron_general_accuracy_reading"].value) / 100,
        flow_rel=acc_fs * fs / sih4_sccm,
        tube_radius_range_m=(min(d_text / 2, r_table), r_table + 0.0005),  # 표 값 0.067 의 반올림 폭 ±0.0005
        thermocouple_class=thermocouple_class,
    )


@dataclass(frozen=True)
class UQResult:
    nominal_wafer_z_m: np.ndarray
    nominal_growth_m_s: np.ndarray  # 공칭 입력, 판정 격자
    samples_growth_m_s: np.ndarray  # (n, 웨이퍼) 표본 격자
    lo95_m_s: np.ndarray
    hi95_m_s: np.ndarray
    sensitivity_rel: dict  # 입력 이름 → (아래 끝, 위 끝) 에서 웨이퍼 평균 성장 속도의 상대 변화
    inputs: TempressInputUncertainty
    grid_nominal: tuple[int, int]
    grid_samples: tuple[int, int]
    grid_rel_diff_max: float  # 공칭 입력에서 두 격자의 최대 상대 차


def _run(T, p, q, geometry, fref, params, dfac, grid):
    return simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": q}, geometry=geometry,
                          flow_reference=fref, params=params, nz=grid[0], nr=grid[1], diffusivity_factor=dfac)


def propagate_tempress(*, temperature_K: float, pressure_Pa: float, sih4_sccm: float, n_samples: int = 64, seed: int = 0,
                       thermocouple_class: int = 1, grid_nominal=(60, 20), grid_samples=(30, 12),
                       geometry: TubeGeometry | None = None, flow_reference: FlowReference | None = None) -> UQResult:
    g0 = geometry or TubeGeometry.weerts_tempress()
    fref = flow_reference or FlowReference.weerts_eq69()
    u = tempress_input_uncertainty(temperature_K, sih4_sccm, thermocouple_class)
    base = gk.weerts_full()
    d = sih4_h2_diffusivity(temperature_K, pressure_Pa)
    dlo, dhi = (d.ci95[0] / d.value, d.ci95[1] / d.value) if d.ci95 is not None else (1.0, 1.0)

    nominal = _run(temperature_K, pressure_Pa, sih4_sccm, g0, fref, base, 1.0, grid_nominal)
    nominal_coarse = _run(temperature_K, pressure_Pa, sih4_sccm, g0, fref, base, 1.0, grid_samples)
    grid_diff = float(np.max(np.abs(nominal_coarse.wafer_growth_m_s / nominal.wafer_growth_m_s - 1)))

    rng = np.random.default_rng(seed + 7)
    kin = gk.sample_full(n_samples, seed, base=base)
    out = np.empty((n_samples, g0.n_wafers))
    for i in range(n_samples):
        T = temperature_K + rng.uniform(-1, 1) * u.temperature_uniformity_K + rng.uniform(-1, 1) * u.thermocouple_K
        p = pressure_Pa * (1 + rng.uniform(-1, 1) * u.pressure_rel)
        q = sih4_sccm * (1 + rng.uniform(-1, 1) * u.flow_rel)
        g = replace(g0, tube_radius_m=rng.uniform(*u.tube_radius_range_m))
        f = rng.uniform(dlo, dhi)
        out[i] = _run(T, p, q, g, fref, kin[i], f, grid_samples).wafer_growth_m_s
    lo, hi = np.percentile(out, [2.5, 97.5], axis=0)

    # 한 번에 하나씩: 각 입력을 균등 구간 끝으로 옮겼을 때 웨이퍼 평균 성장 속도의 상대 변화 (표본 격자)
    m0 = nominal_coarse.wafer_growth_m_s.mean()
    dT = u.temperature_halfwidth_K
    cases = {
        "temperature": [(temperature_K - dT, pressure_Pa, sih4_sccm, g0, 1.0), (temperature_K + dT, pressure_Pa, sih4_sccm, g0, 1.0)],
        "pressure": [(temperature_K, pressure_Pa * (1 - u.pressure_rel), sih4_sccm, g0, 1.0),
                     (temperature_K, pressure_Pa * (1 + u.pressure_rel), sih4_sccm, g0, 1.0)],
        "flow": [(temperature_K, pressure_Pa, sih4_sccm * (1 - u.flow_rel), g0, 1.0),
                 (temperature_K, pressure_Pa, sih4_sccm * (1 + u.flow_rel), g0, 1.0)],
        "tube_radius": [(temperature_K, pressure_Pa, sih4_sccm, replace(g0, tube_radius_m=r), 1.0) for r in u.tube_radius_range_m],
        "diffusivity": [(temperature_K, pressure_Pa, sih4_sccm, g0, f) for f in (dlo, dhi)],
    }
    sens = {}
    for name, ends in cases.items():
        sens[name] = tuple(float(_run(T, p, q, g, fref, base, f, grid_samples).wafer_growth_m_s.mean() / m0 - 1)
                           for T, p, q, g, f in ends)
    kin_means = np.array([_run(temperature_K, pressure_Pa, sih4_sccm, g0, fref, k, 1.0, grid_samples).wafer_growth_m_s.mean()
                          for k in kin[: min(16, n_samples)]])
    sens["kinetics"] = (float(np.percentile(kin_means, 2.5) / m0 - 1), float(np.percentile(kin_means, 97.5) / m0 - 1))

    return UQResult(
        nominal_wafer_z_m=nominal.wafer_z_m, nominal_growth_m_s=nominal.wafer_growth_m_s, samples_growth_m_s=out,
        lo95_m_s=np.minimum(lo, nominal.wafer_growth_m_s), hi95_m_s=np.maximum(hi, nominal.wafer_growth_m_s),
        sensitivity_rel=sens, inputs=u, grid_nominal=tuple(grid_nominal), grid_samples=tuple(grid_samples),
        grid_rel_diff_max=grid_diff)

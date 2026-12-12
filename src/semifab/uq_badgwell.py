"""Badgwell 1993 예측의 불확도 전파 (사전 등록 docs/phase2_preregistration_badgwell1993.md 2.4 절).

입력 불확도(균등 분포 한계, 입력끼리 독립 — 가정):
  - 웨이퍼 온도 이동: −15 K 에 U(−5, +5) K  [미규명 가설]  +  계측 웨이퍼 열전대 절대 정확도 U(−1.5, +1.5) K [원문 p.68]
  - 상류 소모: 입구 SiH4 유량 × U(0.90, 1.00) (주입구 유량은 그대로)  [미규명 가설]
  - 반응 속도: Weerts 표 5.6 의 95 % 구간 (gas_kinetics.sample_full)
  - 확산 계수: SiH4–H2 Chapman–Enskog 모형 오차 95 % 범위 (대표 온도 867 K 에서 구한 비율을 모든 쌍에 적용)  [문헌 외삽]
이 모듈은 성장 속도 실측을 읽지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np

from . import badgwell as bw
from . import gas_kinetics as gk
from .reactor1d import FlowReference
from .reactor_multi import simulate_multi
from .transport import sih4_h2_diffusivity

T_REF_FOR_D_K = 867.0


def run_case(*, shift_K: float = bw.T_SHIFT_NOMINAL_K, extra_K: float = 0.0, upstream: float = 1.0, wall: str = "liner",
             params: gk.FullParams | None = None, dfac: float = 1.0, grid=(150, 16)):
    g = bw.geometry(wall)
    return simulate_multi(
        temperature_K=bw.z_profile(g, shift_K, extra_K), pressure_Pa=bw.PRESSURE_PA,
        feed_sccm={"SiH4": bw.INLET_SCCM * upstream}, geometry=g, flow_reference=FlowReference.weerts_eq69(),
        params=params, nz=grid[0], nr=grid[1], diffusivity_factor=dfac, injectors=bw.injectors())


def _worker(args):
    kw = args
    r = run_case(**kw)
    return r.wafer_growth_m_s


@dataclass(frozen=True)
class BadgwellUQ:
    wafer_number: np.ndarray
    wafer_z_m: np.ndarray
    nominal: np.ndarray  # 판정 격자
    nominal_coarse: np.ndarray  # 표본 격자
    samples: np.ndarray  # (n, 150)
    lo95: np.ndarray
    hi95: np.ndarray
    sensitivity_rel: dict  # 이름 → (낮은 쪽, 높은 쪽) 웨이퍼 평균 상대 변화 (표본 격자)
    grid_nominal: tuple
    grid_samples: tuple
    interior_grid_diff_max: float  # 웨이퍼 6–145 번에서 두 격자 공칭의 최대 상대 차
    edge_grid_diff_max: float  # 웨이퍼 1–5, 146–150 번


def propagate(n_samples: int = 64, seed: int = 0, grid_nominal=(150, 16), grid_samples=(30, 8), workers: int = 2) -> BadgwellUQ:
    base = gk.weerts_full()
    d = sih4_h2_diffusivity(T_REF_FOR_D_K, bw.PRESSURE_PA)
    dlo, dhi = (d.ci95[0] / d.value, d.ci95[1] / d.value) if d.ci95 is not None else (1.0, 1.0)
    rng = np.random.default_rng(seed + 11)
    kin = gk.sample_full(n_samples, seed, base=base)
    sample_kw = []
    for i in range(n_samples):
        sample_kw.append(dict(
            extra_K=rng.uniform(-bw.SHIFT_UNCERTAINTY_K, bw.SHIFT_UNCERTAINTY_K) + rng.uniform(-bw.TC_ABS_ACCURACY_K, bw.TC_ABS_ACCURACY_K),
            upstream=rng.uniform(*bw.UPSTREAM_FRACTION), params=kin[i], dfac=rng.uniform(dlo, dhi), grid=grid_samples))
    half = bw.SHIFT_UNCERTAINTY_K + bw.TC_ABS_ACCURACY_K
    sens_cases = {
        "temperature_shift": [dict(extra_K=-half, grid=grid_samples), dict(extra_K=+half, grid=grid_samples)],
        "upstream_consumption": [dict(upstream=bw.UPSTREAM_FRACTION[0], grid=grid_samples), dict(upstream=1.0, grid=grid_samples)],
        "diffusivity": [dict(dfac=dlo, grid=grid_samples), dict(dfac=dhi, grid=grid_samples)],
        "wall_radius_tube_instead_of_liner": [dict(wall="tube", grid=grid_samples)],
    }
    jobs = [dict(grid=grid_nominal), dict(grid=grid_samples)] + sample_kw + [c for v in sens_cases.values() for c in v]
    with get_context("fork").Pool(workers) as pool:
        results = pool.map(_worker, jobs, chunksize=1)
    nominal, coarse = results[0], results[1]
    samples = np.array(results[2:2 + n_samples])
    rest = results[2 + n_samples:]
    m0 = coarse.mean()
    sens, k = {}, 0
    for name, cs in sens_cases.items():
        sens[name] = tuple(float(rest[k + j].mean() / m0 - 1) for j in range(len(cs)))
        k += len(cs)
    kin_means = samples.mean(axis=1)
    sens["all_inputs_95_band_of_mean"] = (float(np.percentile(kin_means, 2.5) / m0 - 1), float(np.percentile(kin_means, 97.5) / m0 - 1))
    lo, hi = np.percentile(samples, [2.5, 97.5], axis=0)
    ratio = np.abs(coarse / nominal - 1)
    g = bw.geometry()
    return BadgwellUQ(
        wafer_number=np.arange(1, 151), wafer_z_m=np.arange(150) * g.wafer_pitch_m, nominal=nominal, nominal_coarse=coarse,
        samples=samples, lo95=np.minimum(lo, nominal), hi95=np.maximum(hi, nominal), sensitivity_rel=sens,
        grid_nominal=tuple(grid_nominal), grid_samples=tuple(grid_samples),
        interior_grid_diff_max=float(ratio[5:145].max()), edge_grid_diff_max=float(max(ratio[:5].max(), ratio[145:].max())))

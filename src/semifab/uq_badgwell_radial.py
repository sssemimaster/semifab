"""Badgwell 1993 웨이퍼 안 두께 불균일 예측과 불확도 전파 (사전 등록 docs/phase2_preregistration_badgwell1993_fig13.md).

입력 불확도(균등 분포 한계, 독립 — 가정): 그림 12 예측과 같은 것(온도 이동, 상류 소모, 반응 속도, 확산 계수)에 더해
  - 웨이퍼 안 온도 차이 배율 k: U(0.80, 1.10) (공칭 0.95)  [문헌 외삽]
  - 열전대 상대 오차: 표의 열전대마다 U(−0.2, +0.2) K  [원문 p.68]
이 모듈은 두께 불균일 실측을 읽지 않는다. 읽는 것은 표 III 와, 모니터 웨이퍼 위치(보트 위치 열)뿐이다.
"""

from __future__ import annotations

from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np
from scipy.interpolate import CubicSpline

from . import badgwell as bw
from . import gas_kinetics as gk
from .reactor1d import FlowReference
from .reactor_multi import simulate_multi
from .transport import sih4_h2_diffusivity
from .uq_badgwell import T_REF_FOR_D_K


def run_case(*, shift_K: float = bw.T_SHIFT_NOMINAL_K, extra_K: float = 0.0, upstream: float = 1.0, wall: str = "liner",
             params: gk.FullParams | None = None, dfac: float = 1.0, grid=(30, 8), dT_scale: float = bw.DT_SCALE_NOMINAL,
             tc_rel_error: np.ndarray | None = None, radial: bool = True):
    g = bw.geometry(wall)
    t_ax, dt = bw.radial_inputs(g, shift_K=shift_K, extra_K=extra_K, dT_scale=dT_scale, tc_rel_error=tc_rel_error)
    return simulate_multi(
        temperature_K=t_ax, radial_dT_K=(dt if radial else None), pressure_Pa=bw.PRESSURE_PA,
        feed_sccm={"SiH4": bw.INLET_SCCM * upstream}, geometry=g, flow_reference=FlowReference.weerts_eq69(),
        params=params, nz=grid[0], nr=grid[1], diffusivity_factor=dfac, injectors=bw.injectors())


def nine_point_growth(res, wafer_numbers: np.ndarray) -> np.ndarray:
    """모니터 웨이퍼마다 9점 성장 속도 (nw, 9) [m/s]. z 방향은 셀 중심 값에 자연 3차 스플라인, 반경은 r_profile 위 3차 스플라인."""
    g = res.geometry
    z = (np.asarray(wafer_numbers, dtype=float) - 1.0) * g.wafer_pitch_m
    prof = res.growth_profile_cells_m_s
    atz = CubicSpline(res.z_cells_m, prof, axis=0, bc_type="natural", extrapolate=True)(z)  # (nw, nr+2)
    atr = CubicSpline(res.r_profile_m, atz, axis=1)(bw.nine_point_radii_m())  # (nw, 9)
    return atr


def nonuniformity(growth9: np.ndarray, ddof: int = 1) -> np.ndarray:
    """% 단위 표준편차/평균."""
    return 100.0 * growth9.std(axis=1, ddof=ddof) / growth9.mean(axis=1)


def temperature_nine_point(wafer_numbers: np.ndarray, **kw) -> np.ndarray:
    """입력 온도장의 9점 값 (nw, 9) [K] — 솔버 없이 입력만으로."""
    g = bw.geometry()
    t_ax, dt = bw.radial_inputs(g, **kw)
    z = (np.asarray(wafer_numbers, dtype=float) - 1.0) * g.wafer_pitch_m
    return t_ax(z)[:, None] + dt(z[:, None], bw.nine_point_radii_m()[None, :])


def monitor_wafer_numbers() -> np.ndarray:
    """모니터 웨이퍼 번호 1 + 149 × 보트 위치. 데이터 파일의 위치 열만 읽는다 (두께 불균일 열은 읽지 않는다)."""
    from .data import load_datasets
    ds = {d.id: d for d in load_datasets()}["badgwell1993_fig13"]
    pos = np.array([float(row[0]) for row in ds.rows])
    return 1.0 + 149.0 * pos


def _job(args):
    kw, wn = args
    r = run_case(**kw)
    return nine_point_growth(r, wn)


@dataclass(frozen=True)
class RadialUQ:
    wafer_number: np.ndarray
    t9_nominal_K: np.ndarray  # (nw, 9)
    sigma_T_nominal_K: np.ndarray  # (nw,)
    n_nominal: np.ndarray  # 판정 격자, ddof=1
    n_nominal_ddof0: np.ndarray
    n_coarse: np.ndarray  # 표본 격자 공칭
    n_samples: np.ndarray  # (n, nw) 표본 격자
    lo95: np.ndarray
    hi95: np.ndarray
    n_nominal_no_radial_T: np.ndarray  # 반경 방향 온도 차이 0 (기체 농도만)
    growth9_nominal: np.ndarray
    sensitivity: dict
    grid_nominal: tuple
    grid_samples: tuple


def propagate(n_samples: int = 64, seed: int = 0, grid_nominal=(150, 16), grid_samples=(30, 8), workers: int = 2) -> RadialUQ:
    wn = monitor_wafer_numbers()
    base = gk.weerts_full()
    d = sih4_h2_diffusivity(T_REF_FOR_D_K, bw.PRESSURE_PA)
    dlo, dhi = (d.ci95[0] / d.value, d.ci95[1] / d.value) if d.ci95 is not None else (1.0, 1.0)
    rng = np.random.default_rng(seed + 23)
    kin = gk.sample_full(n_samples, seed, base=base)
    n_tc = len(bw.radial_temperatures().wafer_number)
    kws = []
    for i in range(n_samples):
        kws.append(dict(
            extra_K=rng.uniform(-bw.SHIFT_UNCERTAINTY_K, bw.SHIFT_UNCERTAINTY_K) + rng.uniform(-bw.TC_ABS_ACCURACY_K, bw.TC_ABS_ACCURACY_K),
            upstream=rng.uniform(*bw.UPSTREAM_FRACTION), params=kin[i], dfac=rng.uniform(dlo, dhi), grid=grid_samples,
            dT_scale=rng.uniform(*bw.DT_SCALE_RANGE),
            tc_rel_error=rng.uniform(-bw.TC_RELATIVE_ACCURACY_K, bw.TC_RELATIVE_ACCURACY_K, size=(n_tc, 9))))
    half = bw.SHIFT_UNCERTAINTY_K + bw.TC_ABS_ACCURACY_K
    sens = {
        "temperature_shift": [dict(extra_K=-half), dict(extra_K=+half)],
        "dT_scale": [dict(dT_scale=bw.DT_SCALE_RANGE[0]), dict(dT_scale=bw.DT_SCALE_RANGE[1])],
        "upstream_consumption": [dict(upstream=bw.UPSTREAM_FRACTION[0]), dict(upstream=1.0)],
        "diffusivity": [dict(dfac=dlo), dict(dfac=dhi)],
        "wall_radius_tube_instead_of_liner": [dict(wall="tube")],
    }
    sens_jobs = [({**c, "grid": grid_samples}, wn) for v in sens.values() for c in v]
    jobs = ([(dict(grid=grid_nominal), wn), (dict(grid=grid_samples), wn), (dict(grid=grid_samples, radial=False), wn)]
            + [(k, wn) for k in kws] + sens_jobs)
    with get_context("fork").Pool(workers) as pool:
        out = pool.map(_job, jobs, chunksize=1)
    g_nom, g_coarse, g_noT = out[0], out[1], out[2]
    samples = np.array([nonuniformity(o) for o in out[3:3 + n_samples]])
    n_nom, n_coarse = nonuniformity(g_nom), nonuniformity(g_coarse)
    lo, hi = np.percentile(samples, 2.5, axis=0), np.percentile(samples, 97.5, axis=0)
    lo, hi = np.minimum(lo, n_nom), np.maximum(hi, n_nom)
    t9 = temperature_nine_point(wn)
    sres, i = {}, 3 + n_samples
    for name, v in sens.items():
        sres[name] = [(nonuniformity(out[i + j]) / n_coarse - 1.0).tolist() for j in range(len(v))]
        i += len(v)
    return RadialUQ(wn, t9, t9.std(axis=1, ddof=1), n_nom, nonuniformity(g_nom, 0), n_coarse, samples, lo, hi,
                    nonuniformity(g_noT), g_nom, sres, tuple(grid_nominal), tuple(grid_samples))

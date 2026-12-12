"""U.T. 반응기 예측과 불확도 전파 (사전 등록 docs/phase2_preregistration_ut1992.md 2–3절). 성장 속도 실측은 읽지 않는다
(읽는 것은 위치 열뿐)."""

from __future__ import annotations

from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np

from . import badgwell as bw
from . import gas_kinetics as gk
from . import ut1992 as ut
from .reactor1d import FlowReference
from .reactor_multi import simulate_multi, without_gas_phase
from .transport import sih4_h2_diffusivity
from .uq_badgwell import T_REF_FOR_D_K

A_MIN_PER_M_S = 6e11  # m/s → Å/min


def run_case(*, shift_K: float = ut.T_SHIFT_NOMINAL_K, extra_K: float = 0.0, shape_scale: float = 1.0, upstream: float = 1.0,
             params: gk.FullParams | None = None, dfac: float = 1.0, grid=(50, 16)):
    g = ut.geometry()
    return simulate_multi(
        temperature_K=ut.z_profile(g, shift_K, extra_K, shape_scale), pressure_Pa=ut.PRESSURE_PA,
        feed_sccm={"SiH4": ut.INLET_SCCM * upstream}, geometry=g, flow_reference=FlowReference.weerts_eq69(),
        params=params, nz=grid[0], nr=grid[1], diffusivity_factor=dfac)


def positions() -> np.ndarray:
    """측정 위치만 읽는다 (성장 속도 열은 읽지 않음)."""
    from .data import load_datasets
    ds = {d.id: d for d in load_datasets()}["aiche1992_ut_fig9"]
    return np.array([float(r[0]) for r in ds.rows])


def growth_at(res, pos: np.ndarray) -> np.ndarray:
    wn = ut.wafer_number_from_position(pos)
    return np.interp(wn, np.arange(1, ut.n_wafers() + 1), res.wafer_growth_m_s) * A_MIN_PER_M_S


def _job(kw):
    r = run_case(**kw)
    return growth_at(r, positions()), r.wafer_nonuniformity


@dataclass(frozen=True)
class UTUQ:
    pos: np.ndarray
    nominal: np.ndarray
    nominal_fine_grid: np.ndarray  # 100×16, 참고
    coarse: np.ndarray  # 25×8
    samples: np.ndarray
    lo95: np.ndarray
    hi95: np.ndarray
    gas_off: np.ndarray
    nonuniformity_nominal: np.ndarray  # (nwafer,) (max−min)/(max+min)
    nonuniformity_gas_off: np.ndarray
    sensitivity: dict


def propagate(n_samples: int = 64, seed: int = 0, grid_nominal=(50, 16), grid_samples=(25, 8), workers: int = 2) -> UTUQ:
    pos = positions()
    base = gk.weerts_full()
    d = sih4_h2_diffusivity(T_REF_FOR_D_K, ut.PRESSURE_PA)
    dlo, dhi = (d.ci95[0] / d.value, d.ci95[1] / d.value) if d.ci95 is not None else (1.0, 1.0)
    rng = np.random.default_rng(seed + 31)
    kin = gk.sample_full(n_samples, seed, base=base)
    kws = []
    for i in range(n_samples):
        kws.append(dict(
            extra_K=rng.uniform(-bw.SHIFT_UNCERTAINTY_K, bw.SHIFT_UNCERTAINTY_K) + rng.uniform(-bw.TC_ABS_ACCURACY_K, bw.TC_ABS_ACCURACY_K),
            shape_scale=rng.uniform(*ut.SHAPE_SCALE_RANGE), upstream=rng.uniform(*bw.UPSTREAM_FRACTION), params=kin[i],
            dfac=rng.uniform(dlo, dhi), grid=grid_samples))
    half = bw.SHIFT_UNCERTAINTY_K + bw.TC_ABS_ACCURACY_K
    sens = {
        "temperature_shift": [dict(extra_K=-half), dict(extra_K=+half)],
        "shape_scale": [dict(shape_scale=ut.SHAPE_SCALE_RANGE[0]), dict(shape_scale=ut.SHAPE_SCALE_RANGE[1])],
        "upstream_consumption": [dict(upstream=bw.UPSTREAM_FRACTION[0]), dict(upstream=1.0)],
        "diffusivity": [dict(dfac=dlo), dict(dfac=dhi)],
    }
    sens_jobs = [{**c, "grid": grid_samples} for v in sens.values() for c in v]
    jobs = ([dict(grid=grid_nominal), dict(grid=(100, 16)), dict(grid=grid_samples),
             dict(grid=grid_nominal, params=without_gas_phase(base))] + kws + sens_jobs)
    with get_context("fork").Pool(workers) as pool:
        out = pool.map(_job, jobs, chunksize=1)
    nom, fine, coarse, goff = out[0], out[1], out[2], out[3]
    samples = np.array([o[0] for o in out[4:4 + n_samples]])
    lo, hi = np.percentile(samples, 2.5, axis=0), np.percentile(samples, 97.5, axis=0)
    lo, hi = np.minimum(lo, nom[0]), np.maximum(hi, nom[0])
    sres, i = {}, 4 + n_samples
    for name, v in sens.items():
        sres[name] = [(out[i + j][0] / coarse[0] - 1.0).tolist() for j in range(len(v))]
        i += len(v)
    return UTUQ(pos, nom[0], fine[0], coarse[0], samples, lo, hi, goff[0], nom[1], goff[1], sres)

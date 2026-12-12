"""SEMATECH 28런 예측과 불확도 전파 (사전 등록 docs/phase2_preregistration_sematech28.md 3절). 성장 속도 실측은 읽지 않는다."""

from __future__ import annotations

import hashlib
import json
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from . import badgwell as bw
from . import gas_kinetics as gk
from . import sematech28 as sm
from .reactor1d import FlowReference
from .reactor_multi import simulate_multi, without_gas_phase
from .transport import sih4_h2_diffusivity
from .uq_badgwell import T_REF_FOR_D_K

A_MIN_PER_M_S = 6e11
GRID_NOMINAL = (150, 16)
GRID_SAMPLES = (24, 8)
N_SAMPLES = 16
UQ_RUNS = (1, 3, 11, 12, 23, 27, 13, 14, 20, 21)  # 중심점, 온도만, 온도×조성 모서리 4, 유량×압력 모서리 4


def run_case(cond: sm.Condition, *, extra_K: float = 0.0, shape_scale: float = 1.0, upstream: float = 1.0,
             params: gk.FullParams | None = None, dfac: float = 1.0, grid=GRID_NOMINAL):
    g = sm.geometry()
    feed = {k: v * (upstream if k == "SiH4" else 1.0) for k, v in cond.feed_sccm.items()}
    return simulate_multi(
        temperature_K=sm.z_profile(g, cond.shift_nominal_K, extra_K, shape_scale), pressure_Pa=cond.pressure_Pa, feed_sccm=feed,
        geometry=g, flow_reference=FlowReference.weerts_eq69(), params=params, nz=grid[0], nr=grid[1], diffusivity_factor=dfac)


def growth_at_monitors(res) -> np.ndarray:
    g = np.asarray(res.wafer_growth_m_s) * A_MIN_PER_M_S
    return np.array([g[n - 1] for n in sm.MONITOR_WAFERS])


def _cache_path(cache: Path | None, tag: str, payload) -> Path | None:
    if cache is None:
        return None
    h = hashlib.sha1(json.dumps([tag, payload], sort_keys=True, default=str).encode()).hexdigest()[:16]
    return cache / f"{h}.npy"


def _job(args):
    idx, kw, cache_file = args
    if cache_file is not None and Path(cache_file).exists():
        return idx, np.load(cache_file)
    cond = sm.conditions()[idx]
    out = growth_at_monitors(run_case(cond, **kw))
    if cache_file is not None:
        np.save(cache_file, out)
    return idx, out


def predict_all(workers: int = 2, seed: int = 0, cache: Path | None = None):
    """반환: dict(conditions, nominal[26,9], gas_off[26,9], uq_index[list], lo95/hi95[len(uq),9], samples[len(uq),n,9])."""
    conds = sm.conditions()
    base = gk.weerts_full()
    d = sih4_h2_diffusivity(T_REF_FOR_D_K, conds[0].pressure_Pa)
    dlo, dhi = (d.ci95[0] / d.value, d.ci95[1] / d.value) if d.ci95 is not None else (1.0, 1.0)
    rng = np.random.default_rng(seed + 31)
    kin = gk.sample_full(N_SAMPLES, seed, base=base)
    draws = []
    for i in range(N_SAMPLES):
        draws.append(dict(
            extra_K=float(rng.uniform(-bw.SHIFT_UNCERTAINTY_K, bw.SHIFT_UNCERTAINTY_K) + rng.uniform(-bw.TC_ABS_ACCURACY_K, bw.TC_ABS_ACCURACY_K)),
            shape_scale=float(rng.uniform(*sm.SHAPE_SCALE_RANGE)), upstream=float(rng.uniform(*bw.UPSTREAM_FRACTION)),
            dfac=float(rng.uniform(dlo, dhi)), grid=GRID_SAMPLES))
    uq_idx = [i for i, c in enumerate(conds) if c.runs[0] in UQ_RUNS]
    assert len(uq_idx) == len(UQ_RUNS)
    jobs = []
    for i, c in enumerate(conds):
        key = [c.runs[0]]
        jobs.append((("nom", i), dict(grid=GRID_NOMINAL), _cache_path(cache, "nom", key)))
        jobs.append((("off", i), dict(grid=GRID_NOMINAL, params=without_gas_phase(base)), _cache_path(cache, "off", key)))
    for i in uq_idx:
        for j, dr in enumerate(draws):
            jobs.append((("uq", i, j), dict(dr, params=kin[j]), _cache_path(cache, "uq", [conds[i].runs[0], j, N_SAMPLES, seed])))
    # idx 는 조건 번호이므로 job 안에서 조건을 찾는다: (종류, 조건, ...) → 조건 번호만 넘긴다
    work = [((j[0][1]), j[1], j[2], j[0]) for j in jobs]
    with get_context("fork").Pool(workers) as pool:
        res = pool.map(_job_tagged, work, chunksize=1)
    nominal = np.zeros((len(conds), len(sm.MONITOR_WAFERS)))
    gas_off = np.zeros_like(nominal)
    samples = np.zeros((len(uq_idx), N_SAMPLES, len(sm.MONITOR_WAFERS)))
    for tag, out in res:
        if tag[0] == "nom":
            nominal[tag[1]] = out
        elif tag[0] == "off":
            gas_off[tag[1]] = out
        else:
            samples[uq_idx.index(tag[1]), tag[2]] = out
    lo = np.percentile(samples, 2.5, axis=1)
    hi = np.percentile(samples, 97.5, axis=1)
    lo = np.minimum(lo, nominal[uq_idx])
    hi = np.maximum(hi, nominal[uq_idx])
    return dict(conditions=conds, nominal=nominal, gas_off=gas_off, uq_index=uq_idx, lo95=lo, hi95=hi, samples=samples)


def _job_tagged(args):
    cond_idx, kw, cache_file, tag = args
    _, out = _job((cond_idx, kw, cache_file))
    return tag, out

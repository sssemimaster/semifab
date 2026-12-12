"""SEMATECH Box-Behnken 28런 입력 (사전 등록 docs/phase2_preregistration_sematech28.md 2절).

조건(온도·실란 몰분율·총 유량·압력)만 읽는다. 표 IV·V 의 웨이퍼별 값 열은 읽지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import badgwell as bw
from .data import load_datasets
from .reactor1d import TubeGeometry

MONITOR_WAFERS = (1, 13, 26, 51, 76, 101, 126, 138, 150)
INTERIOR_WAFERS = (13, 26, 51, 76, 101, 126, 138)
T_SET_REFERENCE_DEGC = 615.0  # 표 III 프로파일의 설정 온도
SHAPE_SCALE_RANGE = (0.5, 1.5)
T_REF_POSITION = 0.5
DATASET = "badgwell1992_jes_table4"
N_CONDITION_COLUMNS = 5  # run, 온도, 실란 몰분율, 총 유량, 압력


@dataclass(frozen=True)
class Condition:
    runs: tuple  # 같은 조건의 런 번호들 (중심점은 1, 2, 24)
    temperature_set_degC: float
    sih4_mole_fraction: float
    total_flow_sccm: float
    pressure_mTorr: float

    @property
    def pressure_Pa(self) -> float:
        return self.pressure_mTorr * 133.322368 / 1000.0

    @property
    def feed_sccm(self) -> dict:
        x, f = self.sih4_mole_fraction, self.total_flow_sccm
        out = {"SiH4": x * f}
        if x < 1.0:
            out["H2"] = (1.0 - x) * f
        return out

    @property
    def shift_nominal_K(self) -> float:
        return self.temperature_set_degC - T_SET_REFERENCE_DEGC

    @property
    def is_centre(self) -> bool:
        return (self.temperature_set_degC, self.sih4_mole_fraction, self.total_flow_sccm, self.pressure_mTorr) == (615.0, 0.6, 230.0, 325.0)


def conditions() -> list[Condition]:
    """독립 조건 26개 (런 순서대로, 같은 조건의 런은 묶음)."""
    ds = {d.id: d for d in load_datasets()}[DATASET]
    groups: dict = {}
    for row in ds.rows:
        key = tuple(float(v) for v in row[1:N_CONDITION_COLUMNS])
        groups.setdefault(key, []).append(int(row[0]))
    return [Condition(tuple(runs), *key) for key, runs in groups.items()]


def geometry() -> TubeGeometry:
    """라이너 없음 (원문: 이 실험에서는 라이너를 뺐다)."""
    return bw.geometry("tube")


def z_profile(geom: TubeGeometry, shift_K: float, extra_K: float = 0.0, shape_scale: float = 1.0):
    """모델 좌표 z[m] (첫 웨이퍼 = 0) → T[K]. 표 III 프로파일을 shift 만큼 옮기고, 중앙값 대비 편차에 shape_scale 을 곱한다."""
    wt = bw.wafer_temperatures().profile_K(shift_K, extra_K)
    ref = float(wt(1.0 + (geom.n_wafers - 1.0) * T_REF_POSITION))
    pitch = geom.wafer_pitch_m

    def fn(z):
        t = wt(1.0 + np.asarray(z, dtype=float) / pitch)
        return ref + shape_scale * (t - ref)

    return fn

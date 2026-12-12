"""Badgwell 1993 (IEEE TSM 6(1)) SEMATECH 수평 퍼니스의 모델 입력: 형상, 웨이퍼 온도 분포, 주입구.

2단계 사전 등록 docs/phase2_preregistration_badgwell1993.md 의 2절을 코드로 옮긴 것이다.
이 모듈은 성장 속도·웨이퍼 안 불균일 실측 데이터셋을 읽지 않는다. 읽는 것은 웨이퍼 온도(표 III)와 형상 매개변수뿐이다.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.interpolate import PchipInterpolator

from .data import load_datasets, load_parameters
from .reactor1d import TubeGeometry

TABLE3 = "badgwell1993_table3"
T_SHIFT_NOMINAL_K = -15.0  # 설정 600 − 615 °C (사전 등록 2.3, [미규명 가설])
TC_ABS_ACCURACY_K = 1.5  # 원문 p.68 절대 정확도
SHIFT_UNCERTAINTY_K = 5.0  # 사전 등록 2.3, [미규명 가설]
UPSTREAM_FRACTION = (0.90, 1.00)  # 사전 등록 2.3, [미규명 가설]
PRESSURE_PA = 180.0 * 133.322368 / 1000.0  # 180 mTorr
INLET_SCCM = 146.0
INJECTOR_SCCM = (20.0, 121.0)
BAD_TC_VALUE = 695.9  # 위치 148 TC3, 원문 오식으로 보이는 값 (제외)


def _p() -> dict:
    return {p.id: p for p in load_parameters()}


def geometry(wall: str = "liner") -> TubeGeometry:
    """wall = 'liner' (기본, 라이너 안반지름) 또는 'tube' (관 안반지름, 민감도용). 웨이퍼 150장."""
    p = _p()
    r = {"liner": "badgwell1993_liner_inner_radius", "tube": "badgwell1993_tube_inner_radius"}[wall]
    return TubeGeometry(
        tube_radius_m=float(p[r].value), wafer_radius_m=float(p["badgwell1993_wafer_radius"].value),
        wafer_pitch_m=float(p["badgwell1993_wafer_spacing"].value), n_wafers=150,
        boat_area_ratio=float(p["badgwell1993_boat_to_tube_area_ratio"].value), sources=("badgwell_ieee_tsm_1993",))


def injector_positions_m() -> tuple[float, float]:
    """웨이퍼 구간 좌표(첫 웨이퍼 = 0)의 옆 주입구 위치."""
    p = _p()
    z0 = float(p["badgwell1993_first_wafer_position"].value)
    return (float(p["badgwell1993_injector1_position"].value) - z0, float(p["badgwell1993_injector2_position"].value) - z0)


def injectors() -> tuple:
    z1, z2 = injector_positions_m()
    return ((z1, {"SiH4": INJECTOR_SCCM[0]}), (z2, {"SiH4": INJECTOR_SCCM[1]}))


@dataclass(frozen=True)
class WaferTemperatures:
    wafer_number: np.ndarray  # 표의 웨이퍼 번호
    mean_degC: np.ndarray  # 웨이퍼별 열전대 평균 (위치 148 의 TC3 제외)
    n_tc: np.ndarray

    def profile_K(self, shift_K: float = T_SHIFT_NOMINAL_K, extra_K: float = 0.0):
        """웨이퍼 번호(1..150, 실수 가능) → 온도 [K]. PCHIP, 표 범위 밖은 오류."""
        f = PchipInterpolator(self.wafer_number, self.mean_degC + 273.15 + shift_K + extra_K, extrapolate=False)

        def fn(k):
            out = f(np.asarray(k, dtype=float))
            if np.any(~np.isfinite(out)):
                raise ValueError("웨이퍼 번호가 표 III 범위(1–150) 밖")
            return out

        return fn


def wafer_temperatures() -> WaferTemperatures:
    ds = {d.id: d for d in load_datasets()}[TABLE3]
    nums, means, counts = [], [], []
    for row in ds.rows:
        tc = [float(x) for x in row[1:]]
        if int(row[0]) == 148:
            tc = [x for x in tc if x != BAD_TC_VALUE]
        nums.append(float(row[0]))
        means.append(float(np.mean(tc)))
        counts.append(len(tc))
    return WaferTemperatures(np.array(nums), np.array(means), np.array(counts))


def z_profile(geom: TubeGeometry, shift_K: float = T_SHIFT_NOMINAL_K, extra_K: float = 0.0):
    """모델 좌표 z[m] (첫 웨이퍼 = 0) → T[K]."""
    wt = wafer_temperatures().profile_K(shift_K, extra_K)
    pitch = geom.wafer_pitch_m
    return lambda z: wt(1.0 + np.asarray(z, dtype=float) / pitch)

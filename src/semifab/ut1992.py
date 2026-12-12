"""Badgwell 외 AIChE J. 38(6) 1992 의 U.T. 소형 수평 반응기 입력 (두 번째 사전 등록 docs/phase2_preregistration_ut1992.md).

형상과 조건은 원문 표 4·표 2, 온도는 가정이다(원문이 SEMATECH FN2D 프로파일을 썼다). 이 모듈은 성장 속도 실측을 읽지 않는다.
"""

from __future__ import annotations

import numpy as np

from . import badgwell as bw
from .data import load_parameters
from .reactor1d import TubeGeometry

PRESSURE_PA = 322.0 * 133.322368 / 1000.0  # 322 mTorr
INLET_SCCM = 102.0  # 순수 SiH4
T_SHIFT_NOMINAL_K = 0.0  # 표 III 는 615 °C 설정, U.T. 도 615 °C
SHAPE_SCALE_NOMINAL = 1.0
SHAPE_SCALE_RANGE = (0.5, 1.5)
T_REF_POSITION = 0.5  # 모양 배율의 기준(중앙)
SOURCES = ("badgwell_edgar_trachtenberg_aiche",)


def _p() -> dict:
    return {p.id: p for p in load_parameters()}


def n_wafers() -> int:
    """(마지막 − 첫 웨이퍼 위치)/간격 = 49.07 → 간격 49개 = 50장 (유도값)."""
    p = _p()
    z = float(p["aiche1992_ut_last_wafer_position"].value) - float(p["aiche1992_ut_first_wafer_position"].value)
    return int(round(z / float(p["aiche1992_ut_wafer_spacing"].value))) + 1


def geometry() -> TubeGeometry:
    p = _p()
    return TubeGeometry(
        tube_radius_m=float(p["aiche1992_ut_tube_inner_radius"].value), wafer_radius_m=float(p["aiche1992_ut_wafer_radius"].value),
        wafer_pitch_m=float(p["aiche1992_ut_wafer_spacing"].value), n_wafers=n_wafers(),
        boat_area_ratio=float(p["aiche1992_ut_boat_to_tube_area_ratio"].value), sources=SOURCES)


def z_profile(geom: TubeGeometry, shift_K: float = T_SHIFT_NOMINAL_K, extra_K: float = 0.0, shape_scale: float = SHAPE_SCALE_NOMINAL):
    """모델 좌표 z[m] (첫 웨이퍼 = 0) → T[K]. 표 III 프로파일을 보트 위치 0–1 에 대응시키고 중앙값 대비 편차에 shape_scale 을 곱한다."""
    wt = bw.wafer_temperatures().profile_K(shift_K, extra_K)
    ref = float(wt(1.0 + 149.0 * T_REF_POSITION))
    length = geom.wafer_section_length_m

    def fn(z):
        pos = np.clip(np.asarray(z, dtype=float) / length, 0.0, 1.0)
        t = wt(1.0 + 149.0 * pos)
        return ref + shape_scale * (t - ref)

    return fn


def wafer_number_from_position(pos: np.ndarray) -> np.ndarray:
    return 1.0 + (n_wafers() - 1.0) * np.asarray(pos, dtype=float)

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


# ---------------------------------------------------------------- 웨이퍼 안 반경 방향 온도 (두 번째 사전 등록 문서 2절: 웨이퍼 안 두께 불균일)
TC_RING_70MM = (0, 3, 5, 8)  # TC1, TC4, TC6, TC9 (원문이 가장자리라 부르는 것)
TC_CENTER = 4  # TC5
TC_RING_35MM = (1, 2, 6, 7)  # TC2, TC3, TC7, TC8: 개수 세기에서 나온 추론이며 원문 그림으로 확인하지 못함
R_RING_M = (0.035, 0.070)
DT_SCALE_NOMINAL = 0.95  # 설정 온도 600 → 615 °C 변환 (복사 전열 T³ 비율, 가정)
DT_SCALE_RANGE = (0.80, 1.10)
TC_RELATIVE_ACCURACY_K = 0.2  # 원문 p.68


@dataclass(frozen=True)
class RadialTemperatures:
    wafer_number: np.ndarray  # (11,)
    tc: np.ndarray  # (11, 9) 오식 값 자리는 NaN

    def tc_with_error(self, tc_rel_error: np.ndarray | None = None) -> np.ndarray:
        return self.tc if tc_rel_error is None else self.tc + tc_rel_error

    def components(self, tc_rel_error: np.ndarray | None = None):
        """웨이퍼마다 (T_c, ΔT35, ΔT70) [K, 섭씨 → 켈빈 차이는 같음]. T_c 는 섭씨."""
        tc = self.tc_with_error(tc_rel_error)
        c = tc[:, TC_CENTER]
        d35 = np.nanmean(tc[:, TC_RING_35MM], axis=1) - c
        d70 = np.nanmean(tc[:, TC_RING_70MM], axis=1) - c
        return c, d35, d70


def radial_temperatures() -> RadialTemperatures:
    ds = {d.id: d for d in load_datasets()}[TABLE3]
    nums, rows = [], []
    for row in ds.rows:
        tc = np.array([float(x) for x in row[1:]])
        tc[tc == BAD_TC_VALUE] = np.nan
        nums.append(float(row[0]))
        rows.append(tc)
    return RadialTemperatures(np.array(nums), np.array(rows))


def radial_inputs(geom: TubeGeometry, *, shift_K: float = T_SHIFT_NOMINAL_K, extra_K: float = 0.0,
                  dT_scale: float = DT_SCALE_NOMINAL, tc_rel_error: np.ndarray | None = None):
    """(T_axial(z), dT(z, r)): T_axial = 중심 열전대(TC5) + 이동, dT = k (a r² + b r⁴), 세 점 (0, 35, 70 mm) 을 정확히 지남."""
    rt = radial_temperatures()
    c, d35, d70 = rt.components(tc_rel_error)
    pitch = geom.wafer_pitch_m
    r1, r2 = R_RING_M
    det = r1**2 * r2**4 - r2**2 * r1**4
    a = (d35 * r2**4 - d70 * r1**4) / det
    b = (d70 * r1**2 - d35 * r2**2) / det
    fc = PchipInterpolator(rt.wafer_number, c + 273.15 + shift_K + extra_K)
    fa, fb = PchipInterpolator(rt.wafer_number, a), PchipInterpolator(rt.wafer_number, b)

    def wafer_no(z):
        return np.clip(1.0 + np.asarray(z, dtype=float) / pitch, rt.wafer_number[0], rt.wafer_number[-1])

    def t_axial(z):
        return fc(wafer_no(z))

    def dt(z, r):
        w = wafer_no(z)
        r = np.asarray(r, dtype=float)
        return dT_scale * (fa(w) * r**2 + fb(w) * r**4)

    return t_axial, dt


def nine_point_radii_m() -> np.ndarray:
    """계측 웨이퍼 9점의 반지름: 중심 1 + 35 mm 4 + 70 mm 4."""
    return np.array([0.0] + [R_RING_M[0]] * 4 + [R_RING_M[1]] * 4)

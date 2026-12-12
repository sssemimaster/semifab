"""Holleman & Verweij 1993 (U. Twente 평탄 온도 관) 순수 실란 비고갈 성장 속도 입력
(사전 등록 docs/phase2_preregistration_holleman1993_fig9.md 2절).

조건(실란 분압, 웨이퍼 간격)만 읽는다. 성장 속도 열은 읽지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import load_datasets
from .reactor1d import TubeGeometry

DATASET = "holleman1993_fig9"
TUBE_RADIUS_M = 0.060  # 안지름 12 cm (본문)
WAFER_RADIUS_M = 0.0381  # 3인치 웨이퍼 (지름 76.2 mm)
T_K = 625.0 + 273.15
N_WAFERS = 11  # 비고갈 극한이라 값은 결과에 영향이 없다(사전 등록 3절 감도로 확인)
# 캡션의 단위 부피당 면적(15 mm 138, 5 mm 244 1/m)에서 웨이퍼 면적(2 Rw²/(Rt² 간격))을 뺀 나머지(벽·보트)로 역산한다 [유도값]
AREA_PER_VOLUME = {15: 138.0, 5: 244.0}
FLOWS_SCCM = (88.0, 1000.0, 3000.0, 10000.0)
FLOW_CRITERION_SCCM = 3000.0


def boat_area_ratio() -> float:
    """보트·벽 면적비 α: 단위 부피당 벽·보트 면적 = 2(1+α)/Rt 를 두 간격의 평균으로 맞춘다 [유도값, 원문 값 아님]."""
    rest = [AREA_PER_VOLUME[s] - 2.0 * WAFER_RADIUS_M**2 / (TUBE_RADIUS_M**2 * s * 1e-3) for s in (15, 5)]
    return float(np.mean(rest)) * TUBE_RADIUS_M / 2.0 - 1.0


def geometry(spacing_mm: int, alpha: float | None = None) -> TubeGeometry:
    return TubeGeometry(
        tube_radius_m=TUBE_RADIUS_M, wafer_radius_m=WAFER_RADIUS_M, wafer_pitch_m=spacing_mm * 1e-3, n_wafers=N_WAFERS,
        boat_area_ratio=boat_area_ratio() if alpha is None else alpha, sources=("holleman_verweij_jes_1993",))


@dataclass(frozen=True)
class Condition:
    sih4_Pa: float
    spacing_mm: int

    @property
    def pressure_Pa(self) -> float:  # 희석 없음: 총압 = 실란 분압
        return self.sih4_Pa


def conditions() -> list[Condition]:
    """데이터셋의 (실란 분압, 간격) 조건, 열 4(성장 속도)는 읽지 않는다. 같은 조건의 반복은 한 번만."""
    ds = {d.id: d for d in load_datasets()}[DATASET]
    seen: dict = {}
    for row in ds.rows:
        seen.setdefault((float(row[0]), int(row[2])), None)
    return [Condition(p, s) for p, s in seen]

"""복사 형태계수(view factor) 해석식.

웨이퍼를 촘촘히 쌓은 배치 퍼니스에서 웨이퍼는 이웃 웨이퍼와 대부분의 복사를 주고받고, 가장자리 틈으로만 석영관·히터를 본다.
그 비율을 정하는 것이 형태계수다. 여기 식은 모두 확산(diffuse) 면 가정의 정확한 해석해이며 [검증된 물리식] 이다.

출처: J. R. Howell, A Catalog of Radiation Heat Transfer Configuration Factors (thermalradiation.net, 무료 웹판) 의
'평행한 두 동축 원판' 식. Siegel & Howell 교과서와 같은 식이다. tests/test_radiation.py 에서 독립적인 수치 적분과 대조한다.
"""

from __future__ import annotations

import math


def coaxial_disks(r1: float, r2: float, gap: float) -> float:
    """반지름 r1 원판에서 같은 축 위 거리 gap 만큼 떨어진 반지름 r2 원판으로 가는 형태계수 F(1→2).

    F12 = (X - sqrt(X^2 - 4 (R2/R1)^2)) / 2,  R1 = r1/gap, R2 = r2/gap,  X = 1 + (1 + R2^2) / R1^2
    """
    if r1 <= 0 or r2 <= 0 or gap <= 0:
        raise ValueError("r1, r2, gap 은 양수여야 합니다")
    R1 = r1 / gap
    R2 = r2 / gap
    X = 1.0 + (1.0 + R2 * R2) / (R1 * R1)
    return 0.5 * (X - math.sqrt(X * X - 4.0 * (R2 / R1) ** 2))


def wafer_to_neighbor(wafer_radius: float, pitch: float) -> float:
    """웨이퍼 한 면이 바로 옆 웨이퍼(같은 지름)를 보는 형태계수. 나머지 1 - F 는 웨이퍼 사이 틈(고리 영역)으로 나간다."""
    return coaxial_disks(wafer_radius, wafer_radius, pitch)


def disk_to_gap_band(wafer_radius: float, pitch: float) -> float:
    """두 웨이퍼 사이 원통형 틈(반지름 = 웨이퍼 반지름, 높이 = pitch)으로 웨이퍼 한 면이 보내는 형태계수.

    닫힌 공간(원판 두 장 + 원통 띠)의 합 규칙 F_disk→disk + F_disk→band = 1 에서 나온다.
    """
    return 1.0 - wafer_to_neighbor(wafer_radius, pitch)

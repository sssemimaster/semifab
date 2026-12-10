"""신뢰도 태그와 태그가 붙은 계산 결과.

모든 엔진 출력은 Tagged 로 나간다. 태그는 사람이 붙이지 않고 계산 경로에서 정해진다.
여러 값을 조합한 결과의 태그는 입력 중 가장 약한 태그를 따른다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class Confidence(IntEnum):
    """값이 클수록 신뢰도가 높다."""

    UNRESOLVED_HYPOTHESIS = 0  # [미규명 가설]
    LITERATURE_EXTRAPOLATION = 1  # [문헌 외삽]
    VERIFIED_PHYSICS = 2  # [검증된 물리식]

    @property
    def label(self) -> str:
        return _LABELS[self]

    @staticmethod
    def weakest(*tags: "Confidence") -> "Confidence":
        if not tags:
            raise ValueError("태그가 하나 이상 필요합니다")
        return min(tags)


_LABELS = {
    Confidence.UNRESOLVED_HYPOTHESIS: "[미규명 가설]",
    Confidence.LITERATURE_EXTRAPOLATION: "[문헌 외삽]",
    Confidence.VERIFIED_PHYSICS: "[검증된 물리식]",
}


@dataclass(frozen=True)
class Tagged:
    """단위, 95% 구간, 신뢰도 태그, 근거 출처가 붙은 계산 결과."""

    value: float
    unit: str
    tag: Confidence
    ci95: tuple[float, float] | None = None
    sources: tuple[str, ...] = field(default_factory=tuple)
    note: str = ""

    def __post_init__(self) -> None:
        if self.ci95 is not None:
            lo, hi = self.ci95
            if not lo <= self.value <= hi:
                raise ValueError(
                    f"95% 구간 {self.ci95} 이 값 {self.value} 를 포함하지 않습니다"
                )

    def __str__(self) -> str:
        ci = f" (95%: {self.ci95[0]:.4g}–{self.ci95[1]:.4g})" if self.ci95 else ""
        return f"{self.value:.4g} {self.unit}{ci} {self.tag.label}"

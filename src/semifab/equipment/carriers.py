"""FOUP. 상태 전이는 docs/phase4a_preregistration.md 2.3절."""

from __future__ import annotations

from dataclasses import dataclass, field

CARRIER_STATES = ("AWAY", "PORT", "STOCK", "DOCKED", "OPEN")  # 반입 전, 로드포트, 선반, 오프너(닫힘), 열림
CARRIER_EVENTS = ("place", "load", "dock", "open", "close", "undock", "eject", "take")
CARRIER_TABLE = {
    ("AWAY", "place"): "PORT",
    ("PORT", "load"): "STOCK",
    ("PORT", "take"): "AWAY",
    ("STOCK", "dock"): "DOCKED",
    ("STOCK", "eject"): "PORT",
    ("DOCKED", "open"): "OPEN",
    ("DOCKED", "undock"): "STOCK",
    ("OPEN", "close"): "DOCKED",
}
KINDS = ("product", "dummy", "monitor")
SLOT_STATES = ("ok", "empty", "double", "cross")


@dataclass
class Carrier:
    id: str
    kind: str
    slots: list  # 슬롯 1(맨 아래)부터. 웨이퍼 id 또는 None
    defects: dict = field(default_factory=dict)  # 슬롯 번호 → "double" | "cross"
    state: str = "AWAY"
    rejected: bool = False  # 슬롯 맵 부적합
    finished: bool = False  # 회수가 끝났거나 반환 대상: 다시 반입하지 않는다
    eject_requested: bool = False
    order: int = 0  # 반입 순서

    @classmethod
    def full(cls, cid: str, kind: str, count: int = 25, slots: int = 25) -> "Carrier":
        wafers = [f"{cid}-{i:02d}" if i <= count else None for i in range(1, slots + 1)]
        return cls(cid, kind, wafers)

    def fire(self, event: str) -> bool:
        new = CARRIER_TABLE.get((self.state, event))
        if new is None or (event == "load" and self.rejected):
            return False
        self.state = new
        return True

    def slot_map(self) -> list[str]:
        return [self.defects.get(i, "empty" if w is None else "ok") for i, w in enumerate(self.slots, 1)]

    def count(self) -> int:
        return sum(w is not None for w in self.slots)

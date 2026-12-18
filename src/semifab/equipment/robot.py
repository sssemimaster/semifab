"""웨이퍼 이송기. 상태 전이는 docs/phase4a_preregistration.md 2.3절."""

from __future__ import annotations

ROBOT_STATES = ("IDLE", "CHARGING", "DISCHARGING", "PAUSED", "FAULT")
ROBOT_EVENTS = ("charge", "discharge", "stop", "resume", "cancel", "done", "fault", "recover")


class Robot:
    def __init__(self) -> None:
        self.state = "IDLE"
        self.prior: str | None = None  # 일시 정지 전에 하던 작업
        self.move: dict | None = None  # 진행 중인 이동. None 이면 원점
        self.moving_time = 0.0
        self.moves_started = 0

    def fire(self, event: str, boat_down: bool = True, boat_empty: bool = True) -> bool:
        s = self.state
        if s == "IDLE" and event == "charge" and boat_down and boat_empty:
            self.state = "CHARGING"
        elif s == "IDLE" and event == "discharge" and boat_down and not boat_empty:
            self.state = "DISCHARGING"
        elif s in ("CHARGING", "DISCHARGING") and event == "stop":
            self.state, self.prior = "PAUSED", s
        elif s in ("CHARGING", "DISCHARGING") and event in ("cancel", "done"):
            self.state, self.prior = "IDLE", None
        elif s == "PAUSED" and event == "resume" and self.prior:
            self.state = self.prior
        elif s == "PAUSED" and event == "cancel":
            self.state, self.prior = "IDLE", None
        elif s != "FAULT" and event == "fault":
            if s in ("CHARGING", "DISCHARGING"):
                self.prior = s
            self.state = "FAULT"
        elif s == "FAULT" and event == "recover":
            self.state = "PAUSED"
            if self.move:
                self.move["elapsed"] = 0.0  # 하던 이동을 처음부터
        else:
            return False
        return True

    @property
    def home(self) -> bool:
        return self.move is None

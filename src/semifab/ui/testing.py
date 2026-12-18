"""시험용: 장비를 정해진 상태로 데려다 놓는다(판정 스크립트 전용, 화면에는 나오지 않는다).

화면 조작과 같은 Session.act 만 쓰므로 장비 쪽 규칙은 그대로 적용된다.
"""

from __future__ import annotations

from semifab.ui.session import Session

STANDARD = (("product", 4), ("dummy", 1), ("monitor", 1))


def load_standard(s: Session, counts=STANDARD) -> None:
    queue = [kind for kind, n in counts for _ in range(n)]
    for _ in range(20000):
        while queue and s.act("foup.place", {"kind": queue[0]}).get("ok"):
            queue.pop(0)
        if not queue and s.tool.foup_job is None and all(c.state == "STOCK" for c in s.tool.carriers.values()):
            return
        s.advance(1)
    raise RuntimeError("FOUP 적재가 끝나지 않음")


def ready(s: Session, counts=STANDARD) -> None:
    load_standard(s, counts)
    assert s.act("cab.open_cylinder")["ok"] and s.act("cab.open_av")["ok"]
    assert s.act("cmd.select_recipe")["ok"]
    s.advance(2)


def goto(s: Session, state: str) -> str:
    """state: INIT, IDLE, SETUP, READY, EXECUTING, PAUSE, ALARM_HOLD, ABORTING. 도착한 상태를 돌려준다."""
    f = s.furnace
    if state == "IDLE":
        pass
    elif state == "INIT":
        s.act("emo.press")
        s.advance(4)
    elif state == "SETUP":
        s.act("cmd.select_recipe")
    elif state == "READY":
        s.act("cmd.select_recipe")
        s.advance(2)
    elif state == "READY_LOADED":
        ready(s)
    elif state in ("EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING"):
        ready(s)
        assert s.act("cmd.start")["ok"], s.act("cmd.start")
        s.advance(10)
        if state == "PAUSE":
            assert s.act("cmd.hold")["ok"]
        elif state == "ALARM_HOLD":
            s.tool.inject("cooling", 5.0)
            for _ in range(40):
                s.advance(1)
                if f.state == "ALARM_HOLD":
                    break
        elif state == "ABORTING":
            assert s.act("cmd.abort")["ok"]
    else:
        raise KeyError(state)
    return f.state


# 시작 조건 위반 14가지(+ 적재 4가지): (이름, 바꾸는 방법, 사유 창에 들어가야 할 말) — 4A 의 B0 와 같은 목록
VIOLATIONS = (
    ("캐비닛 문", lambda s: s.act("cab.open_door"), "캐비닛 문"),
    ("용기 밸브", lambda s: s.act("cab.close_cylinder"), "용기 밸브"),
    ("공압 밸브", lambda s: s.act("cab.close_av"), "공압 밸브"),
    ("과류 차단", lambda s: setattr(s.tool.cabinet, "efs_tripped", True), "과류 차단"),
    ("검지", lambda s: s.tool.inject("gas_ppm", 3.0), "SiH4 검지"),
    ("냉각수", lambda s: s.tool.inject("cooling", 9.0), "냉각수"),
    ("장비 배기", lambda s: s.tool.inject("tool_exhaust", 100.0), "장비 배기"),
    ("N2", lambda s: s.tool.inject("n2_psig", 15.0), "N2"),
    ("압축공기", lambda s: s.tool.inject("cda_psig", 50.0), "압축공기"),
    ("펌프", lambda s: s.tool.inject("pump_stop", True), "펌프"),
    ("배기 처리", lambda s: s.tool.inject("exhaust_fail", True), "배기 처리"),
    ("보트", lambda s: setattr(s.tool, "boat_count", 1), "보트"),
    ("이송기", lambda s: setattr(s.tool.robot, "move", {"carrier": "제품1"}), "이송기"),
    ("EMO", lambda s: setattr(s.tool.cabinet, "emo", True), "EMO"),
)
LOADS = (("제품", (("dummy", 5),), "제품"), ("모니터", (("product", 4), ("dummy", 1)), "모니터"),
         ("더미", (("product", 4), ("monitor", 1)), "더미"), ("더미(제품 부족)", (("product", 3), ("dummy", 1), ("monitor", 1)), "더미"))


def violate(s: Session, index: int) -> str:
    """index 0–13: 표준 적재 뒤 위반 하나, 14–17: 적재 위반. 이름을 돌려준다."""
    if index < len(VIOLATIONS):
        name, fn, _ = VIOLATIONS[index]
        ready(s)
        fn(s)
        return name
    name, counts, _ = LOADS[index - len(VIOLATIONS)]
    ready(s, counts)
    return name

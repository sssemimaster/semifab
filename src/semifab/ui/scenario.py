"""4D 하루 시나리오와 고장 회복 순서: 작업자가 화면에서 하는 조작을 순서대로 적은 것.

드라이버(직접 `Session` 을 부르는 것, 브라우저 화면을 누르는 것)가 같은 함수를 실행해야 하므로
이 파일은 드라이버가 주는 다섯 가지 손잡이만 쓴다. 기준은 docs/phase4d_preregistration.md 7절.

드라이버 손잡이
    login(level)                       권한 선택
    edit(field, value)                 레시피 값 입력
    press(control, arg=None) -> bool   버튼 누르기(받아들여졌으면 True, 비활성이거나 사유 창이 뜨면 False)
    step(n)                            n 틱 진행
    until_ack(n) -> int                확인을 기다리게 되면 멈춰서 최대 n 틱 진행, 돈 틱 수를 돌려줌
    info() -> dict                     `Session.internals(lite=True)`
"""

from __future__ import annotations

STANDARD = (("product", 4), ("dummy", 1), ("monitor", 1))
RECIPE_EDITS = (("temperature_C", 615.0), ("dep_time_s", 1500.0))
CHUNK = 400  # until_ack 한 번에 돌리는 최대 틱
EJECTABLE = ("STOCK", "DOCKED", "OPEN")
WAFERS_TOTAL = 150  # 제품 4×25 + 더미 25 + 모니터 25


class ScenarioError(Exception):
    pass


def need(ok: bool, what: str) -> None:
    if not ok:
        raise ScenarioError(what)


def wafer_total(info: dict) -> int:
    return sum(c["count"] for c in info["carriers"].values()) + info["boat_count"]


def load_foups(d, counts=STANDARD, limit: int = 20000) -> int:
    queue = [kind for kind, n in counts for _ in range(n)]
    for i in range(limit):
        while queue and d.press("foup.place", {"kind": queue[0]}):
            queue.pop(0)
        info = d.info()
        if not queue and not info["foup_job"] and all(c["state"] == "STOCK" for c in info["carriers"].values()):
            return i
        d.step(1)
    raise ScenarioError("FOUP 적재가 끝나지 않음")


def run_to_idle(d, limit_ticks: int = 40000, abort_on_hold: bool = False) -> dict:
    """확인을 기다리는 단계마다 확인 버튼을 누르며 IDLE 로 돌아올 때까지.
    abort_on_hold 는 "수정 후" 변형 전용: 도중에 다시 정지하면 중단한다."""
    done = 0
    while done < limit_ticks:
        done += d.until_ack(CHUNK)
        info = d.info()
        if abort_on_hold and info["state"] in ("ALARM_HOLD", "PAUSE"):
            need(d.press("cmd.abort"), "다시 정지해 중단")
        elif info["ack_pending"]:
            need(d.press("cmd.ack"), f"확인 버튼이 안 받아들여짐({info['step']})")
        elif info["state"] == "IDLE":
            return info
    raise ScenarioError(f"시간 제한 안에 IDLE 이 안 됨({d.info()['state']}, {d.info()['step']})")


def eject_all(d, limit: int = 20000) -> int:
    for i in range(limit):
        carriers = d.info()["carriers"]
        if all(c["state"] == "AWAY" for c in carriers.values()):
            return i
        for cid, c in sorted(carriers.items()):
            if c["state"] == "PORT":
                d.press("foup.take", cid)
            elif c["state"] in EJECTABLE:
                d.press("foup.eject", cid)
        d.step(1)
    raise ScenarioError("FOUP 반출이 끝나지 않음")


def run_day(d) -> dict:
    """prereg 7절: 로그인 → 밸브 → 레시피 → FOUP → 시작 → IDLE → 반출."""
    d.login(2)
    need(d.press("cab.open_cylinder"), "용기 밸브 열기")
    need(d.press("cab.open_av"), "공압 밸브 열기")
    for field, value in RECIPE_EDITS:
        d.edit(field, value)
    need(d.press("cmd.select_recipe"), "레시피 선택")
    loaded_after = load_foups(d)
    need(d.press("cmd.start"), "시작")
    run_to_idle(d)
    ejected_after = eject_all(d)
    return {"load_iterations": loaded_after, "eject_iterations": ejected_after}


def recover_fault(d, name: str, limit_ticks: int = 20000, fixed: bool = False) -> dict:
    """prereg 7절 E4: ① 경보 확인 ② 원인 해제 ③ 재개 또는 중단 ④ 확인 ⑤ IDLE ⑥ 웨이퍼 회수 ⑦ IDLE.

    fixed=True 는 "수정 후" 변형이다(판정에 세지 않음): 공급 차단 복귀(cab.reset 과 밸브 다시 열기), 재개 뒤 경보가 다시 걸리면 중단,
    시간 제한 두 배, 다시 정지하면 중단, 끝에 래치된 경보가 남으면 리셋. 기준 순서(fixed=False)는 사전 등록 그대로다.

    돌려주는 값: 어느 길로 갔는지(보고용)와 끝 상태."""
    path = []
    d.step(4)
    d.press("alarm.ack")
    # ② 원인 해제
    if name == "emo":
        need(d.press("emo.release"), "EMO 풀기")
    elif name.startswith("defect:"):
        path.append("결함 FOUP 은 시뮬레이터로 되돌릴 수 없음")
    else:
        d.sim("clear", name)
    d.step(8)
    if d.info()["robot_state"] == "FAULT":
        path.append("이송기 복구" if d.press("robot.recover") else "이송기 복구 거부")
    if fixed:
        if d.press("cab.reset"):
            path.append("공급 차단 복귀")
        d.press("cab.open_cylinder")
        d.press("cab.open_av")
        limit_ticks *= 2
    if d.info()["state"] == "INIT":
        need(d.press("cmd.initialize"), "초기화")
        path.append("초기화")
    # ③ 재개가 가능하면 재개, 아니면 중단. 이미 돌고 있거나(경보가 저절로 풀림) 중단 중이면 그대로 둔다.
    state = d.info()["state"]
    if state == "EXECUTING":
        path.append("경보가 저절로 풀려 계속")
    elif state == "ABORTING":
        path.append("중단 중")
    elif d.press("cmd.resume"):
        path.append("재개")
    else:
        need(d.press("cmd.abort"), "중단")
        path.append("중단")
    # ④ ⑤
    info = run_to_idle(d, limit_ticks, abort_on_hold=fixed)
    # ⑥ ⑦
    if info["boat_count"] > 0:
        need(d.press("wafers.recover"), "웨이퍼 회수")
        path.append("웨이퍼 회수")
        info = run_to_idle(d, limit_ticks, abort_on_hold=fixed)
    if fixed and info["alarms"] and d.press("cmd.reset"):  # 래치된 경보(정전·EMO)는 리셋으로 지운다
        d.step(8)
        path.append("리셋")
        info = d.info()
    return {"path": path, "end": info}


def recover_fault_v2(d, name: str, limit_ticks: int = 40000, cab_always: bool = False) -> dict:
    """docs/phase4d_e4b_preregistration.md 2절(고정). 시간 제한은 시뮬레이션 20000 s(틱 0.5 s 기준 40000 틱).

    ① 확인 ② 원인 해제(+이송기 복구, 초기화) ③ SUPPLY_LOST 가 있으면 공급 차단 복귀 ④ 재개/중단
    ⑤ IDLE 까지(다시 정지하면 중단) ⑥ 웨이퍼 회수 ⑦ 래치 경보가 남으면 리셋 한 번."""
    path = []
    d.step(4)
    d.press("alarm.ack")
    if name == "emo":
        need(d.press("emo.release"), "EMO 풀기")
    elif name.startswith("defect:"):
        path.append("결함 FOUP 은 시뮬레이터로 되돌릴 수 없음")
    else:
        d.sim("clear", name)
    d.step(8)
    if d.info()["robot_state"] == "FAULT":
        path.append("이송기 복구" if d.press("robot.recover") else "이송기 복구 거부")
    if d.info()["state"] == "INIT":
        need(d.press("cmd.initialize"), "초기화")
        path.append("초기화")
    if cab_always:  # "수정 후" 변형(판정에 세지 않음): 조건 없이 캐비닛을 리셋하고 밸브를 다시 연다
        d.press("cab.reset")
        d.press("cab.open_cylinder")
        d.press("cab.open_av")
        path.append("캐비닛 리셋(무조건)")
    elif "SUPPLY_LOST" in d.info()["alarms"]:
        need(d.press("cab.reset"), "공급 차단 복귀")
        d.press("cab.open_cylinder")
        d.press("cab.open_av")
        path.append("공급 차단 복귀")
    state = d.info()["state"]
    if state == "EXECUTING":
        path.append("경보가 저절로 풀려 계속")
    elif state == "ABORTING":
        path.append("중단 중")
    elif d.press("cmd.resume"):
        path.append("재개")
    else:
        need(d.press("cmd.abort"), "중단")
        path.append("중단")
    info = run_to_idle(d, limit_ticks, abort_on_hold=True)
    if info["boat_count"] > 0:
        need(d.press("wafers.recover"), "웨이퍼 회수")
        path.append("웨이퍼 회수")
        info = run_to_idle(d, limit_ticks, abort_on_hold=True)
    if info["alarms"]:
        path.append("리셋" if d.press("cmd.reset") else "리셋 거부")
        d.step(8)
        info = d.info()
    return {"path": path, "end": info, "sim_t": info.get("t")}


class SessionDriver:
    """`Session` 을 직접 부르는 드라이버(CPython 쪽 기준)."""

    def __init__(self, session=None):
        from semifab.ui.session import Session

        self.s = session or Session()

    def login(self, level):
        return self.s.act("auth.login", level).get("ok", False)

    def edit(self, field, value):
        need(self.s.act("recipe.edit", {"field": field, "value": value}).get("ok", False), f"레시피 입력 {field}")

    def press(self, control, arg=None):
        return bool(self.s.act(control, arg).get("ok", False))

    def sim(self, name, arg=None):
        return self.s.act(f"sim.{name}", arg)

    def step(self, n):
        self.s.advance(n)

    def until_ack(self, n):
        return self.s.advance(n, stop="ack")["ticks"]

    def info(self):
        return self.s.internals(lite=True)

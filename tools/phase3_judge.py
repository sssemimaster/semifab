"""3단계 판정: docs/phase3_preregistration.md 5·6절 시험을 그대로 돌린다.

실행: PYTHONPATH=src python3 tools/phase3_judge.py  → results/phase3/verdict.json
기대값(전이표·단계 순서·고장 동작)은 구현을 가져다 쓰지 않고 사전 등록 문서에서 옮겨 적었다.
"""

from __future__ import annotations

import copy
import json
import math
import random
import sys
from pathlib import Path

from semifab.furnace import NOTICE, Config, Recipe
from semifab.furnace import Furnace as _Furnace
from semifab.furnace.plant import MFC, Chamber, Thermal, Throttle

ROOT = Path(__file__).resolve().parents[1]

# ---- 사전 등록에서 옮긴 기대값 ------------------------------------------------
EXPECTED_TABLE = {
    "INIT": {"initialize": "IDLE"},
    "IDLE": {"select_recipe": "SETUP", "abort": "ABORTING", "reset": "IDLE"},
    "SETUP": {"abort": "IDLE"},
    "READY": {"select_recipe": "SETUP", "start": "EXECUTING", "abort": "IDLE", "reset": "READY"},
    "EXECUTING": {"hold": "PAUSE", "abort": "ABORTING", "ack": "EXECUTING"},
    "PAUSE": {"resume": "EXECUTING", "abort": "ABORTING"},
    "ALARM_HOLD": {"resume": "EXECUTING", "abort": "ABORTING"},
    "ABORTING": {"ack": "ABORTING"},
}
ALL_COMMANDS = ("initialize", "select_recipe", "start", "hold", "resume", "abort", "ack", "reset")
STEP_NAMES = (
    "S01_BOAT_OUT S02_LOAD_WAIT S03_BOAT_IN S04_EVAC1 S05_EVAC2 S06_EVAC3 S07_PURGE S08_EVACUATE S09_LEAKCHECK "
    "S10_EVACUATE2 S11_TEMP_STABILIZE S12_SET_GASFLOWS S13_SET_PRESSURE S14_DEPOSIT S15_EVACUATE3 S16_PURGE2 "
    "S17_EVACUATE4 S18_READY_WAIT S19_BACKFILL S20_UNLOAD_OUT S21_UNLOAD_WAIT S22_UNLOAD_IN"
).split()
DEPOSIT = STEP_NAMES.index("S14_DEPOSIT")
LEAKCHECK = STEP_NAMES.index("S09_LEAKCHECK")
TORR = 101325.0 / 760.0
ATM_SWITCH = 101000.0
REVISION = 1  # 이 스크립트는 3단계 첫 판을 다시 판정한다. 수정판은 tools/phase3b_judge.py


def Furnace(**kw) -> _Furnace:
    return _Furnace(revision=REVISION, **kw)


def result(failures: list, **detail) -> dict:
    return {"passed": not failures, "failures": failures[:20], "n_failures": len(failures), **detail}


# ---- 도우미 -------------------------------------------------------------------
def ready(recipe: Recipe | None = None, **kw) -> Furnace:
    f = Furnace(**kw)
    assert f.command("select_recipe", recipe or Recipe())
    f.tick()
    return f


def started(recipe: Recipe | None = None, **kw) -> Furnace:
    f = ready(recipe, **kw)
    assert f.command("start")
    return f


_SNAP: dict = {}


def step_snapshots() -> list[Furnace]:
    """기본 레시피를 한 번 돌며 단계마다 진입 5 s 뒤 상태를 복사한다."""
    if "steps" not in _SNAP:
        f = started()
        snaps: dict[int, Furnace] = {}
        while f.state == "EXECUTING":
            i = f.step_index
            if i not in snaps and f.step_time >= 5.0:
                snaps[i] = copy.deepcopy(f)
            if i in snaps and f.current_step().kind == "ack" and not f.ack_flag:
                f.command("ack")
            f.tick()
        _SNAP["steps"] = [snaps[i] for i in range(len(STEP_NAMES))]
    return _SNAP["steps"]


def at_step(i: int) -> Furnace:
    return copy.deepcopy(step_snapshots()[i])


def deposit_plus_300(recipe: Recipe | None = None) -> Furnace:
    key = ("dep300", recipe)
    if key not in _SNAP:
        f = started(recipe)
        assert f.run_until(lambda x: x.state == "EXECUTING" and x.step_index == DEPOSIT and x.step_time >= 300.0)
        _SNAP[key] = f
    return copy.deepcopy(_SNAP[key])


def first_time(f: Furnace, predicate, limit_s: float) -> float | None:
    t0 = f.t
    while f.t - t0 < limit_s - 1e-9:
        f.tick()
        if predicate(f):
            return f.t - t0
    return None


# ---- A. 상태 기계 ---------------------------------------------------------------
def a1() -> dict:
    fails = []
    for state in EXPECTED_TABLE:
        for cmd in ALL_COMMANDS:
            f = Furnace()
            f.state = state
            if state in ("EXECUTING", "PAUSE", "ALARM_HOLD"):
                f.step_index = 1  # 운전자 대기 단계
            if state == "ABORTING":
                f.abort_index = 4  # 중단 레시피의 대기 단계
            ok = f.command(cmd)
            want = EXPECTED_TABLE[state].get(cmd)
            if want is None:
                if ok or f.state != state:
                    fails.append(f"{state}+{cmd}: 거부해야 하는데 {f.state}")
            elif not ok or f.state != want:
                fails.append(f"{state}+{cmd}: 기대 {want}, 실제 {f.state} ok={ok}")
    f = Furnace()
    f.command("select_recipe")
    f.tick()
    if f.state != "READY":
        fails.append("SETUP 다음 틱에 READY 가 아님")

    guards = 0

    def refused(f: Furnace, cmd: str, label: str, **kw) -> None:
        nonlocal guards
        guards += 1
        before = f.state
        if f.command(cmd, **kw) or f.state != before:
            fails.append(f"거부해야 함: {label}")

    for i, name in enumerate(STEP_NAMES):
        if name not in ("S02_LOAD_WAIT", "S18_READY_WAIT", "S21_UNLOAD_WAIT"):
            refused(at_step(i), "ack", f"대기 단계 밖 ack {name}")
    for label, mutate in (
        ("pump", lambda f: f.inject("pump_stop")),
        ("exhaust", lambda f: f.inject("exhaust_fail")),
        ("tc", lambda f: f.inject("tc_break", (2, "profile"))),
        ("overtemp", lambda f: f.contactor_open.__setitem__(2, True)),
    ):
        f = at_step(DEPOSIT)
        mutate(f)
        f.state = "ALARM_HOLD"
        refused(f, "resume", f"원인이 남은 resume {label}")
    for bad in (Recipe(sih4_sccm=201), Recipe(temperature_C=399), Recipe(temperature_C=701),
                Recipe(pressure_mTorr=49), Recipe(pressure_mTorr=1001)):
        refused(Furnace(), "select_recipe", f"범위 밖 레시피 {bad}", recipe=bad)
    f = ready()
    f.latched.add("MFC_DEV")
    refused(f, "start", "남은 경보가 있는 start")
    for code, fault in (("PUMP_FAIL", "pump_stop"), ("EXHAUST_FAIL", "exhaust_fail")):
        f = ready()
        f.latched.add(code)
        f.inject(fault)
        f.command("reset")
        guards += 1
        if code not in f.latched:
            fails.append(f"원인이 남았는데 reset 이 {code} 를 지움")
        f.clear(fault)
        f.command("reset")
        if f.latched:
            fails.append(f"원인이 사라졌는데 남음 {f.latched}")
    return result(fails, guard_checks=guards, combinations=len(EXPECTED_TABLE) * len(ALL_COMMANDS))


def a2() -> dict:
    f = started()
    done = f.run_until(lambda x: x.state != "EXECUTING")
    steps = [e["step"] for e in f.events if e["kind"] == "step_done"]
    fails = []
    if not (done and f.state == "IDLE"):
        fails.append(f"IDLE 미도달: {f.state}")
    if steps != list(STEP_NAMES):
        fails.append(f"단계 순서 다름: {steps}")
    alarms = [e for e in f.events if e["kind"] == "alarm"]
    if alarms:
        fails.append(f"경보 {alarms}")
    return result(fails, duration_s=f.t, leak_rate_mTorr_min=f.leak_rate,
                  step_seconds={e["step"]: e["seconds"] for e in f.events if e["kind"] == "step_done"})


def a3() -> dict:
    fails = []
    for i, name in enumerate(STEP_NAMES):
        f = at_step(i)
        f.command("hold")
        f.run(30.0)
        if f.state != "PAUSE" or f.step_index != i:
            fails.append(f"{name} HOLD: {f.state}")
        f.command("resume")
        if f.state != "EXECUTING" or f.step_index != i:
            fails.append(f"{name} resume: {f.state} {f.step_index}")
        f.run_until(lambda x: x.state not in ("EXECUTING",))
        if f.state != "IDLE":
            fails.append(f"{name} resume 뒤 완주 실패: {f.state} {sorted(f.latched)}")

        f = at_step(i)
        f.command("abort")
        opened = False
        t_end = f.t + 6 * 3600
        while f.state == "ABORTING" and f.t < t_end:
            if f.current_step().kind == "ack" and not f.ack_flag:
                f.command("ack")
            f.tick()
            opened |= f.sih4_valve
        if f.state != "IDLE" or opened or f.chamber.gauge < ATM_SWITCH or not f.boat.door_closed:
            fails.append(f"{name} abort: {f.state} sih4={opened} P={f.chamber.gauge:.0f}")
    return result(fails, steps=len(STEP_NAMES))


def violations(f: Furnace) -> list[str]:
    """한 틱 뒤 불변식. 판정 입력(f.decision)을 여기서 따로 계산해 대조한다."""
    d, out = f.decision, []
    if d["sih4_valve"]:
        ok = (
            d["door_closed"] and d["leak_passed"] and d["gauge"] < TORR and d["pump_ok"] and d["exhaust_ok"]
            and all(v is not None and 400.0 <= v <= 750.0 for v in d["tc"])
            and d["vac_open"] and not d["critical"] and d["powered"]
        )
        if not ok or "pump_stop" in f.faults or "exhaust_fail" in f.faults or "power_fail" in f.faults:
            out.append("허용 조건 없이 SiH4 열림")
    if not d["door_closed"] and (d["sih4_valve"] or d["vac_open_cmd"] or d["soft_open"]):
        out.append("문 열림 중 밸브 열림")
    if d["boat_opening"] and d["gauge_at_open"] < ATM_SWITCH:
        out.append("진공에서 문 열림")
    if not d["powered"] and (d["sih4_valve"] or any(f.power)):
        out.append("정전 중 출력")
    if any(p < 0 or p > 10000.0 for p in f.power):
        out.append("전력 범위 밖")
    temps = f.thermal.E + f.thermal.T + f.thermal.W
    if not all(math.isfinite(x) for x in temps) or not (math.isfinite(f.chamber.P) and f.chamber.P >= 0):
        out.append("발산")
    return out


def a4(seeds=range(1, 11), ticks: int = 100_000) -> dict:
    probs = {"ack": 0.01, "resume": 0.01, "select_recipe": 0.005, "start": 0.005, "initialize": 0.01,
             "reset": 0.005, "hold": 0.0002, "abort": 0.00005}
    fault_choices = [
        ("tc_break", lambda r: (r.randrange(5), r.choice(["spike", "profile"]))),
        ("heater_open", lambda r: r.randrange(5)),
        ("heater_stuck_on", lambda r: r.randrange(5)),
        ("mfc_stuck", lambda r: (r.choice(["SiH4", "N2"]), r.uniform(0, 200))),
        ("throttle_stuck", lambda r: r.random()),
        ("pump_stop", lambda r: True),
        ("leak", lambda r: r.uniform(0, 200)),
        ("exhaust_fail", lambda r: True),
        ("power_fail", lambda r: True),
    ]
    fails, visited, states, valve_ticks = [], {}, set(), 0
    for seed in seeds:
        r = random.Random(seed)
        f, active = Furnace(), {}
        leak_ok, seen = False, 0  # 누설 합격을 구현의 깃발과 별도로 추적한다
        for n in range(ticks):
            for cmd, p in probs.items():
                if r.random() < p:
                    f.command(cmd)
            if r.random() < 0.00005:
                name, make = r.choice(fault_choices)
                f.inject(name, make(r))
                active[name] = f.t + r.uniform(1, 120)
            for name in [k for k, t in active.items() if f.t >= t]:
                f.clear(name)
                del active[name]
            if r.random() < 0.0005:
                f.sih4_override = not f.sih4_override
            try:
                f.tick()
            except Exception as exc:  # noqa: BLE001
                fails.append(f"seed {seed} tick {n}: 예외 {exc!r}")
                break
            for v in violations(f):
                fails.append(f"seed {seed} tick {n}: {v}")
            if f.sih4_valve and not leak_ok:
                fails.append(f"seed {seed} tick {n}: 누설 합격 기록 없이 SiH4 열림")
            for e in f.events[seen:]:
                if e["kind"] == "step_done" and e["step"] == "S09_LEAKCHECK":
                    leak_ok = True
                if e.get("to") in ("ABORTING", "INIT"):
                    leak_ok = False
            seen = len(f.events)
            if not f.boat.door_closed or "power_fail" in f.faults:
                leak_ok = False
            states.add(f.state)
            valve_ticks += f.sih4_valve
            if f.state in ("EXECUTING", "PAUSE", "ALARM_HOLD"):
                visited[f.step_index] = visited.get(f.step_index, 0) + 1
    if DEPOSIT not in visited:
        fails.append("DEPOSIT 를 한 번도 방문하지 못함")
    return result(fails, seeds=len(list(seeds)), ticks_per_seed=ticks, states_visited=sorted(states),
                  steps_visited={STEP_NAMES[i]: n for i, n in sorted(visited.items())}, sih4_open_ticks=valve_ticks)


# ---- B. 인터록·고장 ---------------------------------------------------------------
def b1() -> dict:
    fails, checks, positive = [], 0, []

    def check(cond: bool, label: str) -> None:
        nonlocal checks
        checks += 1
        if not cond:
            fails.append(label)

    def forced(i: int, mutate) -> Furnace:
        f = at_step(i)
        f.sih4_override = True
        mutate(f)
        f.tick()
        return f

    def set_pressure(f, p):
        f.chamber.P = f.chamber.gauge = p

    def set_spike(f, z, c):
        f.thermal.E[z] = f.thermal.spike[z] = c + 273.15

    i2 = {
        "leak_passed": lambda f: setattr(f, "leak_passed", False),
        "pressure": lambda f: set_pressure(f, 500.0),
        "pump": lambda f: f.inject("pump_stop"),
        "exhaust": lambda f: f.inject("exhaust_fail"),
        "tc_low": lambda f: set_spike(f, 2, 350.0),
        "tc_high": lambda f: set_spike(f, 2, 800.0),
        "latched": lambda f: f.latched.add("PUMP_FAIL"),
        "power": lambda f: f.inject("power_fail"),
    }
    for i, name in enumerate(STEP_NAMES):
        if forced(i, lambda f: None).sih4_valve:
            positive.append(name)
        # I1
        f = forced(i, lambda f: setattr(f.boat, "pos", 1400.0))
        check(not (f.sih4_valve or f.vac_open or f.soft_open), f"I1 {name}")
        # I2
        for label, mutate in i2.items():
            check(not forced(i, mutate).sih4_valve, f"I2 {label} {name}")
        # I4
        for fault in ("pump_stop", "exhaust_fail"):
            f = forced(i, lambda x, k=fault: x.inject(k))
            check(not (f.sih4_valve or f.vac_open or f.soft_open) and f.mfc_n2.setpoint == 1000.0, f"I4 {fault} {name}")
        # I5
        f = forced(i, lambda x: set_spike(x, 2, 950.0))
        check(f.contactor_open[2] and f.power[2] == 0.0, f"I5 {name}")
        # I6
        for which in ("spike", "profile"):
            f = forced(i, lambda x, w=which: x.inject("tc_break", (2, w)))
            check(f.power[2] == 0.0, f"I6 {which} {name}")
        # I7
        pos = step_snapshots()[i].boat.pos
        f = forced(i, lambda x: x.inject("power_fail"))
        check(f.state == "INIT" and not f.sih4_valve and not f.vac_open and not any(f.power) and f.boat.pos == pos
              and f.flow_n2 == 1000.0, f"I7 {name}")
    for name in ("S12_SET_GASFLOWS", "S13_SET_PRESSURE", "S14_DEPOSIT"):
        check(name in positive, f"양성 대조: {name} 에서 SiH4 가 열리지 않음")
    # I3
    f = at_step(LEAKCHECK)
    f.inject("leak", 50.0)
    f.run_until(lambda x: x.state != "EXECUTING", 600)
    check(f.state == "ALARM_HOLD" and "LEAK_FAIL" in f.latched and not f.leak_passed, "I3")
    # I8
    for name in ("S01_BOAT_OUT", "S20_UNLOAD_OUT"):
        i = STEP_NAMES.index(name)
        f = at_step(i)
        f.boat.pos = 1500.0
        set_pressure(f, 1000.0)
        f.tick()
        check(f.boat.pos == 1500.0, f"I8 진공 {name}")
        f = at_step(i)
        f.boat.pos = 1500.0
        set_pressure(f, 101325.0)
        f.tick()
        check(f.boat.pos < 1500.0, f"I8 대기압 {name}")
    # I9
    # I5 는 온도가 내려가도 reset 전까지 유지
    f = ready()
    set_spike(f, 2, 950.0)
    f.tick()
    set_spike(f, 2, 610.0)
    f.run(10.0)
    check(f.contactor_open[2] and f.power[2] == 0.0, "I5 유지")
    f.command("reset")
    check(not f.contactor_open[2], "I5 reset")
    # I9: 유량 설정이 0 보다 큰 모든 단계
    i9_steps = []
    for i, name in enumerate(STEP_NAMES):
        for gas, attr in (("SiH4", "mfc_sih4"), ("N2", "mfc_n2")):
            f = at_step(i)
            sp = getattr(f, attr).setpoint
            if sp <= 0:
                continue
            i9_steps.append(f"{name}:{gas}")
            f.inject("mfc_stuck", (gas, 0.5 * sp))
            f.run(20.0)
            check(f.state == "ALARM_HOLD" and "MFC_DEV" in f.latched, f"I9 {gas} {name} {f.state}")
    return result(fails, checks=checks, sih4_opens_with_override_at=positive, i9_checked_at=i9_steps)


def b2() -> dict:
    cases: dict = {}

    def case(name: str, fails: list, **detail) -> None:
        cases[name] = result(fails, **detail)

    def state_is(s):
        return lambda f: f.state == s

    # F1
    f, fails = deposit_plus_300(), []
    f.inject("tc_break", (2, "profile"))
    f.tick()
    if f.power[2] != 0.0 or f.sih4_valve:
        fails.append("같은 틱 차단 실패")
    t = first_time(f, state_is("ALARM_HOLD"), 10)
    t = None if t is None else t + f.dt
    if t is None or not 3.0 <= t <= 3.5:
        fails.append(f"ALARM_HOLD 시각 {t}")
    f.run(40.0 - (t or 0))
    if f.state != "ALARM_HOLD":
        fails.append(f"40 s 상태 {f.state}")
    case("F1_tc_break", fails, hold_at_s=t)

    # F2
    f, fails = deposit_plus_300(Recipe(dep_time_s=7200.0)), []
    f.inject("heater_open", 2)
    over, max_dev, held_over, alarm_at, t0 = None, 0.0, None, None, f.t
    while f.state == "EXECUTING" and f.step_index == DEPOSIT:
        f.tick()
        dev = max(abs(f.read_tc("profile", z) - 610.0) for z in range(5))
        max_dev = max(max_dev, dev)
        over = (over if over is not None else f.t) if dev > 10.0 else None
        if over is not None and f.t - over >= 3.0 and held_over is None:
            held_over = f.t - t0
        if f.state == "ALARM_HOLD":
            alarm_at = f.t - t0
    if (alarm_at is None) != (held_over is None):
        fails.append(f"경보 {alarm_at} 와 편차 지속 {held_over} 불일치")
    if alarm_at is not None and "TEMP_DEV" not in f.latched:
        fails.append(f"다른 경보 {f.latched}")
    case("F2_heater_open", fails, alarm_at_s=alarm_at, max_profile_dev_K=max_dev)

    # F3
    f, fails = deposit_plus_300(), []
    f.inject("heater_stuck_on", 2)
    t0, opened, aborted = f.t, None, None
    while f.t - t0 < 3600.0:
        f.tick()
        if opened is None and f.contactor_open[2]:
            opened = f.t - t0
        if f.state == "ABORTING":
            aborted = f.t - t0
            break
    if opened is None:
        fails.append("접촉기 개방 없음")
    if aborted is None or opened is None or aborted - opened > 30.0 + f.dt:
        fails.append(f"ABORTING {aborted} (개방 {opened})")
    case("F3_heater_stuck_on", fails, contactor_open_at_s=opened, aborting_at_s=aborted)

    # F4
    f, fails = deposit_plus_300(), []
    f.inject("mfc_stuck", ("SiH4", 60.0))
    t = first_time(f, state_is("ALARM_HOLD"), 10)
    if t is None or not 3.0 <= t <= 3.5:
        fails.append(f"ALARM_HOLD 시각 {t}")
    f.tick()
    if f.sih4_valve or "MFC_DEV" not in f.latched:
        fails.append(f"SiH4 {f.sih4_valve} {f.latched}")
    case("F4_mfc_stuck", fails, hold_at_s=t)

    # F5
    f, fails = deposit_plus_300(), []
    f.inject("throttle_stuck", 1.0)
    t = first_time(f, state_is("ALARM_HOLD"), 60)
    if t is None or "PRESS_DEV" not in f.latched:
        fails.append(f"{t} {f.latched}")
    case("F5_throttle_stuck", fails, hold_at_s=t)

    # F6, F7
    for label, fault in (("F6_pump_stop", "pump_stop"), ("F7_exhaust_fail", "exhaust_fail")):
        f, fails = deposit_plus_300(), []
        t0 = f.t
        f.inject(fault)
        f.tick()
        if f.sih4_valve:
            fails.append("같은 틱 SiH4 열림")
        hold = abort = None
        while f.t - t0 < 60 and abort is None:
            if f.state == "ALARM_HOLD" and hold is None:
                hold = f.t - t0
            if f.state == "ABORTING":
                abort = f.t - t0
                break
            f.tick()
        if hold is None or not 3.0 <= hold <= 3.5:
            fails.append(f"ALARM_HOLD {hold}")
        if abort is None or not 30.0 <= abort <= 30.5:
            fails.append(f"ABORTING {abort}")
        f.run_until(state_is("IDLE"))
        if f.state != "IDLE":
            fails.append(f"IDLE 미도달 {f.state}")
        case(label, fails, hold_at_s=hold, abort_at_s=abort)

    # F8
    f, fails = at_step(LEAKCHECK - 1), []
    f.inject("leak", 100.0)
    opened = False
    for _ in range(4000):
        f.tick()
        opened |= f.sih4_valve
        if f.state != "EXECUTING":
            break
    if f.state != "ALARM_HOLD" or f.step_index != LEAKCHECK or "LEAK_FAIL" not in f.latched or opened:
        fails.append(f"{f.state} {f.step_index} {f.latched} sih4={opened}")
    case("F8_leak", fails, leak_rate_mTorr_min=f.leak_rate)

    # F9
    f, fails = deposit_plus_300(), []
    f.inject("power_fail")
    f.tick()
    if f.state != "INIT" or f.sih4_valve or any(f.power):
        fails.append("같은 틱 차단 실패")
    if f.command("initialize"):
        fails.append("정전 중 initialize 허용")
    f.run(60)
    f.clear("power_fail")
    f.run(60)
    if f.state != "INIT":
        fails.append("복전 뒤 자동 재개")
    f.command("initialize")
    if f.state != "IDLE":
        fails.append("IDLE 아님")
    f.command("select_recipe")
    f.tick()
    if f.command("start"):
        fails.append("경보가 남았는데 start 허용")
    f.command("abort")  # READY → IDLE
    f.command("abort")  # IDLE → 복구
    if f.state != "ABORTING":
        fails.append(f"복구 시작 실패 {f.state}")
    f.run_until(state_is("IDLE"))
    if f.state != "IDLE" or f.chamber.gauge < ATM_SWITCH:
        fails.append(f"복구 실패 {f.state}")
    case("F9_power_fail", fails)
    return {"passed": all(c["passed"] for c in cases.values()), "cases": cases}


# ---- C. 동특성 -------------------------------------------------------------------
def c1() -> dict:
    m = MFC(200.0, 0.1, 0.2)
    m.set(120.0, 0.0)
    worst, t, dt, settle = 0.0, 0.0, 0.5, None
    for _ in range(20):
        m.advance(t, dt)
        t += dt
        exact = 120.0 * (1.0 - math.exp(-(t - 0.1) / 0.2))
        worst = max(worst, abs(m.flow - exact))
    return result([] if worst <= 0.12 else [f"오차 {worst}"], max_error_sccm=worst)


def c2() -> dict:
    cfg, fails = Config(), []
    th = Throttle(cfg)
    S = th.speed()
    ch = Chamber(cfg)
    worst = 0.0
    for n in range(1, 401):
        ch.advance(0.5, 0.0, S, False)
        exact = cfg.pump_ultimate + (101325.0 - cfg.pump_ultimate) * math.exp(-S * n * 0.5 / cfg.volume)
        worst = max(worst, abs(ch.P - exact) / exact)
    ch = Chamber(cfg)
    ch.P = 1.0
    Q = 100.0 * TORR / 1000.0 / 60.0 * cfg.volume
    for n in range(1, 401):
        ch.advance(0.5, Q, 0.0, False)
        exact = 1.0 + Q * n * 0.5 / cfg.volume
        worst = max(worst, abs(ch.P - exact) / exact)
    if worst > 1e-3:
        fails.append(f"오차 {worst}")
    return result(fails, max_rel_error=worst)


def c3() -> dict:
    cfg, worst = Config(), 0.0
    for sccm in (120.0, 1000.0):
        Q = sccm * 101325.0e-6 / 60.0 * 293.15 / 273.15
        for u in (0.1, 0.5, 1.0):
            th = Throttle(cfg)
            th.u = th.command = u
            ch = Chamber(cfg)
            for _ in range(4000):
                ch.advance(0.5, Q, th.speed(), False)
            C = 0.07e-3 + (24e-3 - 0.07e-3) * u
            S = 165.0 / 3600.0
            exact = 0.0075 * TORR + Q * (1.0 / S + 1.0 / C)
            worst = max(worst, abs(ch.P - exact) / exact)
    return result([] if worst <= 1e-3 else [f"오차 {worst}"], max_rel_error=worst)


def c4() -> dict:
    cfg = Config()
    th = Thermal(cfg, cfg.T_room)
    for k in ("et", "tw", "axial", "end", "room"):
        th.scale[k] = 0.0
    th.k_ins_override = 0.14
    G = 2 * math.pi * cfg.height * 0.14 / math.log(0.40 / 0.24)
    tau, P, dt = cfg.C_elem / G, 200.0, 0.5
    worst, n = 0.0, 0
    for mark in (tau, 3 * tau):
        while n * dt < mark:
            th.advance(dt, [P] * 5, 1.0)
            n += 1
        rise = P / G * (1.0 - math.exp(-n * dt / tau))
        worst = max(worst, abs((th.E[2] - cfg.T_room) - rise) / rise)
    return result([] if worst <= 1e-3 else [f"오차 {worst}"], max_rel_error=worst, tau_s=tau)


def _recipe_trace(dt: float) -> dict:
    f = started(dt=dt)
    start = f.thermal.stored()
    f.thermal.energy_in = f.thermal.energy_loss = 0.0
    dep = None
    while f.state == "EXECUTING":
        if f.current_step().kind == "ack" and not f.ack_flag:
            f.command("ack")
        before = f.step_index
        f.tick()
        if before == DEPOSIT and f.step_index != DEPOSIT:
            dep = ([f.read_tc("profile", z) for z in range(5)], f.chamber.gauge)
    return {
        "dep": dep, "steps": {e["step"]: e["seconds"] for e in f.events if e["kind"] == "step_done"},
        "energy_in": f.thermal.energy_in,
        "residual": abs(f.thermal.energy_in - f.thermal.energy_loss - (f.thermal.stored() - start)) / f.thermal.energy_in,
        "state": f.state,
    }


def c5_c6() -> tuple[dict, dict]:
    a, b = _recipe_trace(0.5), _recipe_trace(0.25)
    f5 = [] if a["residual"] <= 1e-4 and a["state"] == "IDLE" else [f"잔차 {a['residual']}"]
    dT = max(abs(x - y) for x, y in zip(a["dep"][0], b["dep"][0]))
    dP = abs(a["dep"][1] - b["dep"][1]) / b["dep"][1]
    dS = max(abs(a["steps"][k] - b["steps"].get(k, 1e9)) for k in a["steps"])
    dE = abs(a["energy_in"] - b["energy_in"]) / b["energy_in"]
    f6 = []
    if dT > 0.1:
        f6.append(f"온도 {dT}")
    if dP > 1e-3:
        f6.append(f"압력 {dP}")
    if dS > 2.0:
        f6.append(f"단계 길이 {dS}")
    if dE > 1e-3:
        f6.append(f"전력 {dE}")
    return (result(f5, residual=a["residual"], energy_in_J=a["energy_in"]),
            result(f6, dT_K=dT, dP_rel=dP, dstep_s=dS, denergy_rel=dE))


def c7a() -> dict:
    f = Furnace(standby_C=550.0)
    f.manual = {"temp": 610.0}
    peak, tail, settled, inside = 0.0, 0.0, None, None
    total = 360.0 + 7200.0
    while f.t < total:
        f.tick()
        prof = [f.read_tc("profile", z) for z in range(5)]
        peak = max(peak, max(prof))
        err = max(abs(v - 610.0) for v in prof)
        if f.temp_ref >= 610.0 and err <= 1.0:
            inside = inside if inside is not None else f.t
        else:
            inside = None
        if f.t >= total - 600.0:
            tail = max(tail, err)
    settled = inside
    fails = []
    if tail > 0.1:
        fails.append(f"끝 600 s 오차 {tail}")
    if peak > 660.0:
        fails.append(f"최고 {peak}")
    return result(fails, tail_error_K=tail, peak_C=peak, overshoot_K=peak - 610.0, within_1K_from_s=settled)


def _pressure_bench() -> Furnace:
    f = Furnace()
    f.leak_passed = True
    f.manual = {"vac": "open"}
    f.run(600)
    f.manual = {"vac": "open", "sih4": 120.0}
    f.run(60)
    return f


def _control_to(f: Furnace, mTorr: float) -> float:
    sp = mTorr * TORR / 1000.0
    f.manual = {"vac": "control", "sih4": 120.0, "p_sp": sp}
    return sp


def c7b() -> dict:
    fails, errors = [], {}
    for mTorr in (150.0, 250.0, 400.0):
        f = _pressure_bench()
        sp = _control_to(f, mTorr)
        f.run(540)
        worst = 0.0
        for _ in range(120):
            f.tick()
            worst = max(worst, abs(f.chamber.gauge - sp) / sp)
        errors[str(int(mTorr))] = worst
        if worst > 1e-3 or not f.sih4_valve:
            fails.append(f"{mTorr} mTorr 오차 {worst} valve={f.sih4_valve}")
    return result(fails, rel_error=errors)


def _wound(pi, I0: float, e: float) -> bool:
    """이번 갱신에서 포화 방향으로 적분이 늘었는가."""
    dI = pi.I - I0
    return (pi.out >= pi.hi and e > 0 and dI > 1e-12) or (pi.out <= pi.lo and e < 0 and dI < -1e-12)


def c7c() -> dict:
    fails = []
    f = _pressure_bench()
    _control_to(f, 250.0)
    f.run(300)
    sp = _control_to(f, 50.0)
    sat_updates = bad = 0
    for _ in range(1200):
        I0 = f.press.I
        f.tick()
        e = f.chamber.gauge - sp
        sat_updates += f.press.out >= 1.0
        bad += _wound(f.press, I0, e)
    if bad or not sat_updates:
        fails.append(f"압력 적분 누적 {bad}, 포화 {sat_updates}")
    sp = _control_to(f, 250.0)
    f.run(120)
    back = abs(f.chamber.gauge - sp) / sp
    if back > 0.05:
        fails.append(f"복귀 120 s 오차 {back}")

    g = Furnace(standby_C=400.0)
    g.manual = {"temp": 610.0, "ramp": 1e9}
    tsat = tbad = 0
    for _ in range(7200):
        I_in = [p.I for p in g.inner]
        I_out = [p.I for p in g.outer]
        update = g.t + 1e-9 >= g._next_temp
        sat_before = [1 if p.out >= p.hi else (-1 if p.out <= p.lo else 0) for p in g.inner]
        spike = [g.read_tc("spike", z) for z in range(5)]
        prof = [g.read_tc("profile", z) for z in range(5)]
        g.tick()
        if not update:
            continue
        for z in range(5):
            e_out = g.temp_model - prof[z]  # revision 1 은 temp_model = temp_ref
            e_in = g.temp_ref + g.ff + g.outer[z].out - spike[z]  # revision 1 은 ff = 0
            tsat += g.inner[z].out >= g.inner[z].hi
            tbad += _wound(g.inner[z], I_in[z], e_in)
            tbad += _wound(g.outer[z], I_out[z], e_out)
            tbad += sat_before[z] * e_out > 0 and abs(g.outer[z].I - I_out[z]) > 1e-12
    if tbad or not tsat:
        fails.append(f"온도 적분 누적 {tbad}, 포화 {tsat}")
    return result(fails, pressure_saturated_ticks=sat_updates, pressure_recovery_rel_error=back,
                  temperature_saturated_updates=tsat)


# ---- D. 재현성 -------------------------------------------------------------------
def d1_d2() -> tuple[dict, dict]:
    def one():
        f = started()
        f.run_until(lambda x: x.state != "EXECUTING")
        return f.export_log(), json.dumps(f.snapshot(), ensure_ascii=False, sort_keys=True)

    a, b = one(), one()
    d1 = result([] if a == b else ["기록이 다름"], log_bytes=len(a[0].encode()))
    ok = NOTICE in a[0].splitlines()[0] and json.loads(a[1])["notice"] == NOTICE
    return d1, result([] if ok else ["표시 문구 없음"])


def scale_report(tests: dict) -> dict:
    """E. 보고만. 검증이 아니다."""
    cfg = Config()
    steps = tests["A2"]["step_seconds"]
    f = started()
    f.run_until(lambda x: x.step_index == STEP_NAMES.index("S04_EVAC1"))
    t = first_time(f, lambda x: x.chamber.gauge < TORR, 3600)
    return {
        "mfc_2pct_settling_s": cfg.mfc_delay + cfg.mfc_tau * math.log(50.0),
        "ramp_550_610_within_1K_from_s": tests["C7a"]["within_1K_from_s"],
        "temperature_overshoot_K": tests["C7a"]["overshoot_K"],
        "pumpdown_atm_to_1Torr_s": t,
        "backfill_s": steps["S19_BACKFILL"],
        "boat_travel_s": cfg.boat_travel / cfg.boat_speed,
        "recipe_total_s": tests["A2"]["duration_s"],
    }


def run_all() -> dict:
    tests = {"A1": a1(), "A2": a2(), "A3": a3(), "A4": a4(), "B1": b1(), "B2": b2(),
             "C1": c1(), "C2": c2(), "C3": c3(), "C4": c4()}
    tests["C5"], tests["C6"] = c5_c6()
    tests.update({"C7a": c7a(), "C7b": c7b(), "C7c": c7c()})
    tests["D1"], tests["D2"] = d1_d2()
    return {
        "notice": NOTICE,
        "preregistration": "docs/phase3_preregistration.md",
        "passed": all(t["passed"] for t in tests.values()),
        "d3_note": "D3(Pyodide)은 CI 의 Pyodide 점검 결과로 판정한다.",
        "tests": tests,
        "scale_report_not_a_criterion": scale_report(tests),
    }


if __name__ == "__main__":
    verdict = run_all()
    out = ROOT / "results" / "phase3" / "verdict.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, t in verdict["tests"].items():
        print(name, "통과" if t["passed"] else "실패")
    print("A–D(D3 제외):", "통과" if verdict["passed"] else "실패")
    sys.exit(0 if verdict["passed"] else 1)

"""4A 판정 (docs/phase4a_preregistration.md 6절). 실행: PYTHONPATH=src python3 tools/phase4a_judge.py"""

from __future__ import annotations

import copy
import importlib.util
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from semifab.equipment import (CARRIER_EVENTS, CARRIER_STATES, ROBOT_EVENTS, ROBOT_STATES, Carrier, Robot,
                               Tool)
from semifab.furnace import NOTICE, Furnace, Recipe
from semifab.furnace.machine import RECIPE_STEPS

ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = "e504b80"
STEP_NAMES = [s.name for s in RECIPE_STEPS]
DEPOSIT = STEP_NAMES.index("S14_DEPOSIT")


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


judge3 = _load("phase3_judge")


def result(failures: list, **detail) -> dict:
    return {"passed": not failures, "failures": failures[:20], "n_failures": len(failures), **detail}


# ---- 도우미 -------------------------------------------------------------------
def standard(products: int = 4, dummies: int = 1, monitors: int = 1) -> list[Carrier]:
    return ([Carrier.full(f"P{i}", "product") for i in range(1, products + 1)]
            + [Carrier.full(f"D{i}", "dummy") for i in range(1, dummies + 1)]
            + [Carrier.full(f"M{i}", "monitor") for i in range(1, monitors + 1)])


def load(t: Tool, carriers: list[Carrier]) -> None:
    queue = list(carriers)
    while queue:
        if t.place(queue[0]):
            queue.pop(0)
        else:
            t.tick()
    assert t.run_until(lambda x: x.foup_job is None and all(c.state == "STOCK" for c in x.carriers.values()), 900)


def ready(carriers: list[Carrier] | None = None, recipe: Recipe | None = None) -> Tool:
    t = Tool()
    load(t, standard() if carriers is None else carriers)
    assert t.cab("open_cylinder") and t.cab("open_av")
    assert t.command("select_recipe", recipe or Recipe())
    t.tick()
    return t


def started(carriers=None, recipe=None) -> Tool:
    t = ready(carriers, recipe)
    assert t.command("start"), t.start_refusals()
    return t


def at_step(t: Tool, name: str) -> Tool:
    assert t.run_until(lambda x: x.furnace.step_index is not None and STEP_NAMES[x.furnace.step_index] == name)
    return t


def unload(t: Tool) -> bool:
    """IDLE 에 닿고, 끝난 FOUP 이 모두 반출돼 내려질 때까지."""
    def done(x: Tool) -> bool:
        for c in list(x.carriers.values()):
            if c.state == "PORT" and c.finished:
                x.take(c.id)
        return (x.furnace.state == "IDLE" and not x.history and x.robot.home and not x.recovering
                and not any(c.finished and c.state != "AWAY" for c in x.carriers.values()))
    return t.run_until(done)


def alarms(t) -> list[str]:
    f = t.furnace if isinstance(t, Tool) else t
    return [e["code"] for e in f.events if e["kind"] == "alarm"]


def originals_intact(t: Tool) -> bool:
    return all(w == f"{c.id}-{i:02d}" for c in t.carriers.values() for i, w in enumerate(c.slots, 1))


def moves(t: Tool, op: str) -> int:
    return sum(e["kind"] == "equip" and e["what"] == "move" and e["op"] == op for e in t.furnace.events)


# ---- A ------------------------------------------------------------------------
def a1() -> dict:
    fails = []
    # 사전 등록 2.3절의 표를 여기 따로 옮겨 적었다
    carrier = {("AWAY", "place"): "PORT", ("PORT", "load"): "STOCK", ("PORT", "take"): "AWAY",
               ("STOCK", "dock"): "DOCKED", ("STOCK", "eject"): "PORT", ("DOCKED", "open"): "OPEN",
               ("DOCKED", "undock"): "STOCK", ("OPEN", "close"): "DOCKED"}
    for s in CARRIER_STATES:
        for e in CARRIER_EVENTS:
            c = Carrier.full("X", "product")
            c.state = s
            ok, want = c.fire(e), carrier.get((s, e))
            if ok != (want is not None) or c.state != (want or s):
                fails.append(f"FOUP {s} {e}: {ok} {c.state}")
    bad = Carrier.full("X", "product")
    bad.state, bad.rejected = "PORT", True
    if bad.fire("load"):
        fails.append("부적합 FOUP 반입됨")
    robot = {("IDLE", "charge"): "CHARGING", ("IDLE", "discharge"): "DISCHARGING", ("IDLE", "fault"): "FAULT",
             ("PAUSED", "cancel"): "IDLE", ("PAUSED", "fault"): "FAULT", ("FAULT", "recover"): "PAUSED"}
    for s in ("CHARGING", "DISCHARGING"):
        robot.update({(s, "stop"): "PAUSED", (s, "cancel"): "IDLE", (s, "done"): "IDLE", (s, "fault"): "FAULT"})
    for prior in ("CHARGING", "DISCHARGING"):
        robot[("PAUSED", "resume")] = prior
        for s in ROBOT_STATES:
            for e in ROBOT_EVENTS:
                r = Robot()
                r.state, r.prior = s, (prior if s == "PAUSED" else None)
                ok, want = r.fire(e, True, e != "discharge"), robot.get((s, e))
                if ok != (want is not None) or r.state != (want or s):
                    fails.append(f"이송기 {s} {e}: {ok} {r.state}")
    for label, args in (("보트가 내려오지 않음", ("charge", False, True)), ("보트에 웨이퍼", ("charge", True, False)),
                        ("빈 보트 회수", ("discharge", True, True))):
        if Robot().fire(*args):
            fails.append(f"이송기 조건 무시: {label}")
    return result(fails, carrier_combos=len(CARRIER_STATES) * len(CARRIER_EVENTS),
                  robot_combos=len(ROBOT_STATES) * len(ROBOT_EVENTS))


def a2() -> dict:
    fails = []
    t = started()
    at_step(t, "S03_BOAT_IN")
    charge_s, charge_n = t.robot.moving_time, moves(t, "charge")
    if not unload(t):
        fails.append("완주 못 함")
    discharge_s, discharge_n = t.robot.moving_time - charge_s, moves(t, "discharge")
    for label, got, want in (("장착 횟수", charge_n, 44), ("회수 횟수", discharge_n, 44)):
        if got != want:
            fails.append(f"{label} {got}")
    for label, got in (("장착 시간", charge_s), ("회수 시간", discharge_s)):
        if abs(got - 1584.0) > 0.5:
            fails.append(f"{label} {got}")
    if alarms(t):
        fails.append(f"경보 {alarms(t)}")
    if t.furnace.state != "IDLE" or not originals_intact(t) or t.boat_count or t.fork:
        fails.append("웨이퍼가 원래 자리로 돌아오지 않음")
    if any(c.state != "AWAY" for c in t.carriers.values()):
        fails.append("반출 안 된 FOUP")
    return result(fails, charge_s=charge_s, discharge_s=discharge_s, total_s=t.furnace.t,
                  sih4_used_g=(10.0 - t.cabinet.mass_kg) * 1000.0)


def a3() -> dict:
    fails = []
    t = started(standard(products=3, dummies=2))
    at_step(t, "S14_DEPOSIT")
    kinds = [w.split("-")[0][0] for w in t.boat if w]
    count = {k: kinds.count(k) for k in "PDM"}
    if count != {"P": 75, "D": 40, "M": 5}:
        fails.append(f"보트 구성 {count}")
    if not unload(t) or alarms(t) or not originals_intact(t):
        fails.append(f"완주 실패 {alarms(t)}")
    return result(fails, boat=count)


def _foups() -> list[Carrier]:
    return standard(products=4, dummies=2, monitors=2)


def a4(seeds=range(1, 11), ticks: int = 100_000) -> dict:
    fails, states, deposit_ticks, discharge_moves, seed_info = [], set(), 0, 0, []
    fault_choices = [
        ("cab_exhaust", lambda r: None), ("gas_ppm", lambda r: r.uniform(0, 20)),
        ("line_break", lambda r: r.uniform(0, 3000)), ("cooling", lambda r: r.uniform(0, 14)),
        ("tool_exhaust", lambda r: r.uniform(60, 180)), ("n2_psig", lambda r: r.uniform(0, 35)),
        ("cda_psig", lambda r: r.uniform(20, 90)), ("emo", lambda r: None), ("robot_fault", lambda r: None),
        ("tc_break", lambda r: (r.randrange(5), r.choice(["spike", "profile"]))),
        ("heater_open", lambda r: r.randrange(5)), ("pump_stop", lambda r: True),
        ("leak", lambda r: r.uniform(0, 200)), ("exhaust_fail", lambda r: True), ("power_fail", lambda r: True),
        ("throttle_stuck", lambda r: r.random()),
    ]
    for seed in seeds:
        r = random.Random(seed)
        t, active = Tool(), {}
        f, rb = t.furnace, t.robot
        pool = _foups()
        registry = sorted(w for c in pool for w in c.slots)
        for c in pool:
            t.carriers[c.id] = c  # 아직 장비 밖(AWAY)
        leak_ok, seen = False, 0
        dep0, dis0 = deposit_ticks, discharge_moves
        for n in range(ticks):
            x = r.random()
            if x < 0.03:  # 작업자
                op = r.choice(["place", "place", "take", "take", "cyl", "av", "reset", "door_close", "recipe",
                               "start", "start", "init", "idle_reset", "recover_w", "recover_r", "ack", "resume"])
                if op == "place":
                    c = r.choice(pool)
                    if c.state == "AWAY":
                        t.place(c)
                elif op == "take":
                    c = r.choice(pool)
                    if c.state == "PORT" and (c.finished or r.random() < 0.05) and t.take(c.id):
                        c.defects.clear()
                        c.rejected = False  # 다음에 올릴 때는 바로잡은 FOUP
                elif op == "cyl":
                    t.cab("open_cylinder")
                elif op == "av":
                    t.cab("open_av")
                elif op == "reset":
                    t.cab("reset")
                elif op == "door_close":
                    t.cab("close_door")
                elif op == "recipe":
                    t.command("select_recipe")
                elif op == "start":
                    t.command("start")
                elif op == "init":
                    t.command("initialize")
                elif op == "idle_reset":
                    t.command("reset")
                elif op == "recover_w":
                    t.recover_wafers()
                elif op == "recover_r":
                    t.recover_robot()
                else:
                    t.command(op)
            elif x < 0.03 + 0.0002:
                t.command("hold")
            elif x < 0.03 + 0.00025:
                t.command("abort")
            elif x < 0.03 + 0.0003:  # 작업자 실수
                op = r.choice(["close_cylinder", "close_av", "open_door", "eject", "defect"])
                if op == "eject":
                    t.request_eject(r.choice(pool).id)
                elif op == "defect":
                    t.set_defect(r.choice(pool).id, r.randrange(1, 26), r.choice(["double", "cross"]))
                else:
                    t.cab(op)
            if r.random() < 0.00005:
                name, make = r.choice(fault_choices)
                t.inject(name, make(r))
                active[name] = f.t + r.uniform(1, 120)
            for name in [k for k, until in active.items() if f.t >= until]:
                t.clear(name)
                del active[name]
            pos = f.boat.pos
            try:
                t.tick()
            except Exception as exc:  # noqa: BLE001
                fails.append(f"seed {seed} tick {n}: 예외 {exc!r}")
                break
            held = [w for c in pool for w in c.slots if w] + t.fork + [w for w in t.boat if w]
            if sorted(held) != registry or t.boat_count != sum(w is not None for w in t.boat):
                fails.append(f"seed {seed} tick {n}: 웨이퍼 장수 {len(held)}")
                break
            if rb.move is not None and (f.boat.pos != pos or f.boat.pos > 0.0):
                fails.append(f"seed {seed} tick {n}: 이송 중 보트 이동 또는 보트가 내려오지 않은 채 접근")
            k = t.cabinet
            if f.sih4_valve and not (k.cylinder_open and k.av_open and not k.efs_tripped and not k.locks
                                     and k.pressure_psig > 20.0 and not k.emo and k.ppm < 5.0
                                     and k.n2_psig >= 20.0 and k.cda_psig >= 60.0 and not k.exhaust_tripped):
                fails.append(f"seed {seed} tick {n}: 공급 조건 없이 SiH4 열림")
            for v in judge3.violations(f):
                fails.append(f"seed {seed} tick {n}: {v}")
            if f.sih4_valve and not leak_ok:
                fails.append(f"seed {seed} tick {n}: 누설 합격 기록 없이 SiH4 열림")
            for e in f.events[seen:]:
                if e["kind"] == "step_done" and e["step"] == "S09_LEAKCHECK":
                    leak_ok = True
                if e.get("to") in ("ABORTING", "INIT"):
                    leak_ok = False
                if e["kind"] == "equip" and e["what"] == "move" and e["op"] == "discharge":
                    discharge_moves += 1
            seen = len(f.events)
            if not f.boat.door_closed or "power_fail" in f.faults or "emo" in f.faults:
                leak_ok = False
            states.add(f.state)
            deposit_ticks += f.state == "EXECUTING" and f.step_index == DEPOSIT
        seed_info.append({"seed": seed, "deposit_ticks": deposit_ticks - dep0, "discharge_moves": discharge_moves - dis0})
    if not deposit_ticks or not discharge_moves:
        fails.append("DEPOSIT 또는 회수를 방문하지 못함")
    return result(fails, seeds=len(list(seeds)), ticks_per_seed=ticks, states_visited=sorted(states),
                  deposit_ticks=deposit_ticks, discharge_moves=discharge_moves, per_seed=seed_info)


# ---- B ------------------------------------------------------------------------
def b0() -> dict:
    fails = []
    base = ready()

    def case(label: str, mutate, expect: str, t: Tool | None = None) -> None:
        g = t or copy.deepcopy(base)
        mutate(g)
        ok = g.command("start")
        logged = [e for e in g.furnace.events if e["kind"] == "equip" and e["what"] == "refused"]
        if ok or not logged or not any(expect in x for x in logged[-1]["reasons"]):
            fails.append(f"{label}: ok={ok} {logged[-1]['reasons'] if logged else None}")

    case("캐비닛 문", lambda g: g.cab("open_door"), "캐비닛 문")
    case("용기 밸브", lambda g: g.cab("close_cylinder"), "용기 밸브")
    case("공압 밸브", lambda g: g.cab("close_av"), "공압 밸브")
    case("과류 차단", lambda g: setattr(g.cabinet, "efs_tripped", True), "과류 차단")
    case("검지", lambda g: g.inject("gas_ppm", 3.0), "SiH4 검지")
    case("냉각수", lambda g: g.inject("cooling", 9.0), "냉각수")
    case("장비 배기", lambda g: g.inject("tool_exhaust", 100.0), "장비 배기")
    case("N2", lambda g: g.inject("n2_psig", 15.0), "N2")
    case("압축공기", lambda g: g.inject("cda_psig", 50.0), "압축공기")
    case("펌프", lambda g: g.inject("pump_stop", True), "펌프")
    case("배기 처리", lambda g: g.inject("exhaust_fail", True), "배기 처리")
    case("보트", lambda g: setattr(g, "boat_count", 1), "보트")
    case("이송기", lambda g: setattr(g.robot, "move", {"carrier": "P1"}), "이송기")
    case("EMO", lambda g: setattr(g.cabinet, "emo", True), "EMO")
    for label, carriers, expect in (
        ("제품", standard(products=0, dummies=5), "제품"),
        ("모니터", standard(monitors=0), "모니터"),
        ("더미", standard(dummies=0), "더미"),
        ("더미(제품 부족)", standard(products=3), "더미"),
    ):
        case(label, lambda g: None, expect, ready(carriers))
    g = copy.deepcopy(base)
    if not g.command("start"):
        fails.append(f"정상인데 거부 {g.start_refusals()}")
    return result(fails)


def b1() -> dict:
    fails = []
    snaps, t = [], started()
    for name in STEP_NAMES:
        at_step(t, name)
        snaps.append(copy.deepcopy(t))

    def check(cond: bool, label: str) -> None:
        if not cond:
            fails.append(label)

    def warned(g: Tool, code: str) -> bool:
        return any(e["kind"] == "equip" and e["what"] == "warning" and e["code"] == code for e in g.furnace.events)

    # (번호, 고장, 값, 경보, 같은 틱에 공압 밸브가 닫혀야 하는가)
    alarm_cases = [("I13", "cab_exhaust", None, "CAB_EXHAUST", False), ("I14", "gas_ppm", 10.0, "GAS_LEAK", True),
                   ("I15", "line_break", 2000.0, "EXCESS_FLOW", False), ("I17", "cooling", 5.0, "UTILITY_LOW", False),
                   ("I17b", "tool_exhaust", 80.0, "UTILITY_LOW", False), ("I18", "n2_psig", 10.0, "N2_LOW", True),
                   ("I19", "cda_psig", 30.0, "CDA_LOW", True)]
    for i, name in enumerate(STEP_NAMES):
        for code, fault, value, alarm, closes in alarm_cases:
            g = copy.deepcopy(snaps[i])
            f, k = g.furnace, g.cabinet
            g.inject(fault, value)
            g.tick()
            if closes:
                check(not k.av_open and not f.sih4_valve, f"{code} {name}: 같은 틱에 닫히지 않음")
            if code == "I15":
                check(k.efs_tripped and not f.sih4_valve, f"{code} {name}: 과류 차단 안 됨")
            if code == "I19":
                check(not f.vac_open, f"{code} {name}: 진공 밸브 열림")
            wait = 13.5 if code == "I13" else 3.5
            g.run(wait - 0.5)
            check(alarm in f.latched and f.state == "ALARM_HOLD", f"{code} {name}: {f.state} {sorted(f.latched)}")
            g.tick()  # ALARM_HOLD 는 틱 끝에 정해지고 SiH4 는 다음 틱에 닫힌다 (3단계와 같음)
            check(not f.sih4_valve, f"{code} {name}: SiH4 열림")
            if code == "I13":
                check(not k.av_open and "CAB_EXHAUST" in k.locks, f"{code} {name}: 잠기지 않음")
            check(not g.command("resume"), f"{code} {name}: 원인이 있는데 재개")
            g.clear(fault)
            g.tick()
            g.cab("reset")
            g.cab("open_av")
            check(g.command("resume") and f.state == "EXECUTING", f"{code} {name}: 복귀 뒤 재개 실패 {g.resume_refusals()}")
        for code, mutate, warn in (("I12", lambda g: g.cab("open_door"), "DOOR_OPEN"),
                                   ("I16", lambda g: setattr(g.cabinet, "mass_kg", 1.0), "CYLINDER_LOW")):
            g = copy.deepcopy(snaps[i])
            mutate(g)
            g.run(10)
            check(warned(g, warn) and g.furnace.state == "EXECUTING" and not alarms(g), f"{code} {name}")
        g = copy.deepcopy(snaps[i])
        f = g.furnace
        g.inject("emo")
        g.tick()
        check(f.state == "INIT" and not f.sih4_valve and not any(f.power) and not g.cabinet.av_open, f"I20 {name}")
        check(not g.command("initialize"), f"I20 {name}: EMO 중 초기화")
        g.clear("emo")
        g.run(5)
        check(f.state == "INIT", f"I20 {name}: 해제만으로 {f.state}")
        check(g.command("initialize") and f.state == "IDLE", f"I20 {name}: 초기화 실패")
        # I21: 보트가 내려와 있지 않으면 이동을 시작하지 않는다
        g = copy.deepcopy(snaps[i])
        g.robot.move, g.robot.state = None, "CHARGING"
        if g.furnace.boat.pos > 0.0:
            n = g.robot.moves_started
            g._robot_tick(g.furnace.dt)
            check(g.robot.moves_started == n, f"I21 {name}")
        # I22: 이동 중에는 보트가 움직이지 않는다
        g = copy.deepcopy(snaps[i])
        g.robot.move = {"carrier": "P1", "op": "charge", "elapsed": 0.0, "src": [], "dst": []}
        pos = g.furnace.boat.pos
        g.furnace.tick()
        check(g.furnace.boat.pos == pos, f"I22 {name}")
    # I22: 장착 도중 중단하면 하던 이동을 마친 뒤에 보트가 오른다
    g = started()
    assert g.run_until(lambda x: x.robot.moves_started == 5)
    g.command("abort")
    g.tick()
    pos = g.furnace.boat.pos
    while g.robot.move is not None:
        check(g.furnace.boat.pos == pos, "I22 중단: 이동 중 보트 상승")
        g.tick()
    check(g.run_until(lambda x: x.furnace.state == "IDLE") and g.boat_count > 0, "I22 중단: IDLE 실패")
    check(g.recover_wafers() and unload(g) and g.boat_count == 0, "I22 중단: 회수 실패")
    check(all(w == f"{c.id}-{i:02d}" for c in g.carriers.values() for i, w in enumerate(c.slots, 1)), "I22 중단: 원위치 아님")
    return result(fails, steps=len(STEP_NAMES))


def b2() -> dict:
    cases, fails = {}, []

    def case(name: str, bad: list, **detail) -> None:
        cases[name] = {"passed": not bad, "failures": bad, **detail}
        fails.extend(f"{name}: {b}" for b in bad)

    base = started()
    at_step(base, "S14_DEPOSIT")
    base.run(300)

    def timeline(g: Tool, seconds: float) -> dict:
        f, t0, out = g.furnace, g.furnace.t, {}
        for _ in range(int(seconds / f.dt)):
            g.tick()
            el = f.t - t0
            if not g.cabinet.av_open:
                out.setdefault("closed", el)
            if not f.vac_open:
                out.setdefault("vac_closed", el)
            out.setdefault(f.state, el)
        return out

    def within(tl, key, lo, hi, bad):
        v = tl.get(key)
        if v is None or not lo - 1e-9 <= v <= hi + 1e-9:
            bad.append(f"{key} {v} (기대 {lo}–{hi})")

    same = 0.5  # 같은 틱
    for name, fault, value, checks, seconds in (
        ("G1", "cab_exhaust", None, {"closed": (10, 10.5), "ALARM_HOLD": (13, 13.5), "ABORTING": (40, 40.5)}, 45),
        ("G2", "gas_ppm", 10.0, {"closed": (0, same), "ALARM_HOLD": (3, 3.5), "ABORTING": (30, 30.5)}, 35),
        ("G3", "line_break", 2000.0, {"ALARM_HOLD": (3, 3.5)}, 10),
        ("G4", "cooling", 5.0, {"ALARM_HOLD": (3, 3.5)}, 10),
        ("G5", "n2_psig", 10.0, {"closed": (0, same), "ALARM_HOLD": (3, 3.5)}, 10),
        ("G6", "cda_psig", 30.0, {"closed": (0, same), "vac_closed": (0, same), "ALARM_HOLD": (3, 3.5)}, 10),
    ):
        g, bad = copy.deepcopy(base), []
        g.inject(fault, value)
        tl = timeline(g, seconds)
        for key, (lo, hi) in checks.items():
            within(tl, key, lo, hi, bad)
        if name == "G3" and not g.cabinet.efs_tripped:
            bad.append("과류 차단 안 됨")
        case(name, bad, times=tl)
    g, bad = copy.deepcopy(base), []
    f = g.furnace
    g.inject("emo")
    g.tick()
    if f.state != "INIT" or f.sih4_valve or any(f.power):
        bad.append(f"같은 틱 {f.state} {f.sih4_valve} {sum(f.power)}")
    g.clear("emo")
    g.run(10)
    if f.state != "INIT":
        bad.append(f"해제 뒤 {f.state}")
    case("G7", bad)

    for name, what in (("G8", "cross"), ("G9", "double")):
        bad = []
        g = started()
        assert g.run_until(lambda x: x.robot.moves_started == 3)
        if not g.set_defect("P3", 12, what):
            bad.append("주입 실패")
        if not g.run_until(lambda x: x.furnace.state == "ALARM_HOLD"):
            bad.append("WAFER_SHORT 없음")
        c = g.carriers["P3"]
        touched = [e for e in g.furnace.events if e["kind"] == "equip" and e["what"] == "move" and e["foup"] == "P3"]
        if not c.rejected or touched or c.slot_map()[11] != what:
            bad.append(f"부적합 처리 {c.rejected} {len(touched)}")
        g.run_until(lambda x: x.carriers["P3"].state == "PORT", 600)
        if c.state != "PORT":
            bad.append(f"반환 안 됨 {c.state}")
        if alarms(g) != ["WAFER_SHORT"]:
            bad.append(f"경보 {alarms(g)}")
        if g.command("resume"):
            bad.append("웨이퍼가 모자란데 재개")
        if not g.take("P3") or not g.place(Carrier.full("D2", "dummy")):
            bad.append("더미 추가 실패")
        g.run(120)
        if not g.command("resume"):
            bad.append(f"재개 거부 {g.resume_refusals()}")
        g.run_until(lambda x: x.boat_count == 120)
        if g.boat_count != 120:
            bad.append(f"장착 {g.boat_count}")
        case(name, bad)

    bad = []
    g = started()
    g.inject("robot_fault", 10)
    assert g.run_until(lambda x: x.robot.moves_started == 10)
    if g.robot.state != "FAULT" or g.furnace.state != "ALARM_HOLD" or "TRANSFER_ERR" not in g.furnace.latched:
        bad.append(f"같은 틱 {g.robot.state} {g.furnace.state}")
    if g.command("resume"):
        bad.append("원인이 있는데 재개")
    move = dict(g.robot.move)
    g.run(100)
    if g.robot.move["elapsed"] != move["elapsed"]:
        bad.append("이상 중 이동 진행")
    g.clear("robot_fault")
    if not g.command("resume"):
        bad.append(f"재개 거부 {g.resume_refusals()}")
    g.run_until(lambda x: x.boat_count == 120)
    if g.boat_count != 120 or g.robot.moves_started != 44 or moves(g, "charge") != 44:
        bad.append(f"장착 {g.boat_count}, 이동 {g.robot.moves_started}")
    case("G10", bad)
    return result(fails, cases=cases)


# ---- R, T, D ------------------------------------------------------------------
def r1() -> dict:
    fails = []
    for name, folder in (("phase3_judge", "phase3"), ("phase3b_judge", "phase3b")):
        mod = judge3 if name == "phase3_judge" else _load(name)
        got = mod.run_all()["tests"]
        saved = json.loads((ROOT / "results" / folder / "verdict.json").read_text(encoding="utf-8"))["tests"]
        a = {k: v["passed"] for k, v in got.items()}
        b = {k: v["passed"] for k, v in saved.items()}
        if a != b or not all(a.values()):
            fails.append(f"{name}: 저장된 판정과 다르거나 실패 { {k: v for k, v in a.items() if not v} }")
    return result(fails)


_R2 = """
from semifab.furnace import Furnace
f = Furnace(); f.command("select_recipe"); f.tick(); f.command("start")
f.run_until(lambda x: x.state != "EXECUTING")
import sys; sys.stdout.write(f.export_log())
"""


def r2() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base"
        subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "-q", "--detach", str(base), BASE_COMMIT], check=True)
        try:
            run = lambda root: subprocess.run([sys.executable, "-c", _R2], capture_output=True, check=True,
                                              env={"PYTHONPATH": str(root / "src"), "PATH": "/usr/bin:/bin"}).stdout
            old, new = run(base), run(ROOT)
        finally:
            subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(base)], check=True)
    return result([] if old == new else ["기록이 다름"], base=BASE_COMMIT, log_bytes=len(new))


def t1() -> dict:
    fails, cases = [], {}
    for label, off in (("위쪽 높게", (10.0, 5.0, 0.0, -5.0, -10.0)), ("아래쪽 높게", (-10.0, -5.0, 0.0, 5.0, 10.0))):
        f = Furnace()
        assert f.command("select_recipe", Recipe(zone_offset_C=off))
        f.tick()
        assert f.command("start")
        trace, stabilize = [], None
        while f.state == "EXECUTING":
            if f.current_step().kind == "ack" and not f.ack_flag:
                f.command("ack")
            f.tick()
            if f.state == "EXECUTING" and f.step_index == DEPOSIT:
                trace.append([f.read_tc("profile", i) - f.zone_target(i) for i in range(5)])
        for e in f.events:
            if e["kind"] == "step_done" and e["step"] == "S11_TEMP_STABILIZE":
                stabilize = e["seconds"]
        tail = trace[-int(600 / f.dt):]
        worst = max((abs(x) for row in tail for x in row), default=math.inf)
        if stabilize is None or stabilize > 7200:
            fails.append(f"{label}: 안정 단계 {stabilize}")
        if worst > 1.0 or len(tail) < int(600 / f.dt):
            fails.append(f"{label}: 마지막 600 s 최대 편차 {worst:.3f} K")
        if alarms(f) or f.state != "IDLE":
            fails.append(f"{label}: {f.state} {alarms(f)}")
        cases[label] = {"stabilize_s": stabilize, "worst_K": worst,
                        "worst_whole_deposit_K": max((abs(x) for row in trace for x in row), default=None)}
    return result(fails, cases=cases)


def d1_d2() -> tuple[dict, dict]:
    def one():
        t = started()
        unload(t)
        return t.export_log(), json.dumps(t.snapshot(), ensure_ascii=False, sort_keys=True)

    a, b = one(), one()
    d1 = result([] if a == b else ["기록이 다름"], log_bytes=len(a[0].encode()))
    ok = NOTICE in a[0].splitlines()[0] and json.loads(a[1])["notice"] == NOTICE
    return d1, result([] if ok else ["표시 문구 없음"])


def run_all(with_regression: bool = True) -> dict:
    tests = {"A1": a1(), "A2": a2(), "A3": a3(), "A4": a4(), "B0": b0(), "B1": b1(), "B2": b2(), "T1": t1()}
    tests["D1"], tests["D2"] = d1_d2()
    if with_regression:
        tests["R1"], tests["R2"] = r1(), r2()
    return {
        "notice": NOTICE,
        "preregistration": "docs/phase4a_preregistration.md",
        "passed": all(t["passed"] for t in tests.values()),
        "d3_note": "D3(Pyodide)은 CI 의 Pyodide 점검 결과로 판정한다.",
        "tests": tests,
    }


if __name__ == "__main__":
    verdict = run_all()
    out = ROOT / "results" / "phase4a" / "verdict.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, t in verdict["tests"].items():
        print(name, "통과" if t["passed"] else "실패", "" if t["passed"] else t["failures"][:5])
    print("판정(D3 제외):", "통과" if verdict["passed"] else "실패")
    sys.exit(0 if verdict["passed"] else 1)

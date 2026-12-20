#!/usr/bin/env python3
"""5G-2 판정: docs/phase5g2_preregistration.md 3절의 N1–N8, NO_ENGINE_EFFECT, ERRORS (해석은 6절 보정 포함).

    python tools/phase5g2_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
브리지 방식에서는 판정 프로그램의 엔진이 페이지가 읽는 엔진 그 자체이므로, 엔진 값은 속성에서 직접 읽어 규칙대로 계산한다.
규칙의 사본(2.1·2.3·2.4 표)은 이 파일이 따로 가진 것이며 guide.py 를 가져다 쓰지 않는다.
"""

from __future__ import annotations

import argparse
import copy
import inspect
import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402
import phase5d1_judge as P1  # noqa: E402
import phase5f_judge as F  # noqa: E402
from semifab.equipment import tool as tool_mod  # noqa: E402
from semifab.furnace.machine import RECIPE_STEPS  # noqa: E402
from semifab.ui import api, guide, scenespec as sp, testing, texts as T  # noqa: E402
from semifab.ui.session import Session  # noqa: E402

BANNER = P1.BANNER
DESKTOP = (1600, 900)
PHONE = (390, 844)
LAPTOP = (1366, 768)
guard = F.guard
jd = F.jd

# ---------------------------------------------------------------- 판정 도구가 따로 가진 규칙 사본
SEV = {"중대": 0, "정지": 1, "판정": 2, "주의": 3}
ALARM_PART = {}
for _p, _cs in {
    "pump": "PUMP_FAIL VAC_FAIL", "trap": "EXHAUST_FAIL", "heater.power": "OVERTEMP HEATER_SHORT HEATER_BREAK",
    "heater.z3": "TEMP_DEV TEMP_TIMEOUT", "heater.cooling": "UTILITY_LOW", "tc.sheath": "TC_BREAK",
    "cabinet": "GAS_LEAK CAB_EXHAUST GAS_WARN", "cabinet.panel": "MFC_DEV EXCESS_FLOW N2_LOW CDA_LOW SUPPLY_LOST CYLINDER_LOW",
    "cabinet.door": "DOOR_OPEN", "throttle": "PRESS_DEV PRESS_TIMEOUT", "manifold": "LEAK_FAIL BACKFILL_TIMEOUT",
    "console": "POWER_FAIL", "emo": "EMO", "robot": "TRANSFER_ERR", "loadport.1": "WAFER_SHORT",
}.items():
    for _c in _cs.split():
        ALARM_PART[_c] = _p
STEP_PART = {}
for _p, _ss in {
    "elevator": "S01 S03 S20 S22", "handler": "S02 S21", "pump": "S04 S05 S06 S07 S08 S10 S15 S16 S17 S19",
    "manifold": "S09", "heater.z3": "S11", "cabinet.panel": "S12 S13", "injector": "S14",
}.items():
    for _s in _ss.split():
        STEP_PART[_s] = _p


def alarm_sort(codes):
    return sorted(codes, key=lambda c: (SEV.get(T.alarm_info(c)[3], 9), list(T.ALARMS).index(c)))


def tap(pg, sel):
    """실제 마우스 클릭. 느린 컴퓨터에서는 클릭 하나가 30초를 넘기도 해서(보정 8) 기다림 한도만 120초로 늘렸다."""
    pg.click(sel, timeout=120_000)


def eng():
    return api._engine()


def sync(pg):
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.sceneSync()")
    pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0); S.render();})()")


def step_code(f) -> str | None:
    if f.state not in ("EXECUTING", "PAUSE", "ABORTING", "ALARM_HOLD"):
        return None
    try:
        return f.current_step().name
    except Exception:  # noqa: BLE001
        return None


def expect_guide(s) -> tuple:
    """2.1 표를 판정 도구가 따로 구현한 것. (kind 묶음, 조작 id, 부품) — 거부 이유 규칙은 ('refusal', None, None)."""
    f, tool = s.furnace, s.tool
    if tool.cabinet.emo:
        return ("do", "emo.release", "emo")
    codes = s.active_codes()
    if codes and s.buzzer:
        top = alarm_sort(codes)[0]
        return ("alarm", "alarm.ack", ALARM_PART[top])
    st = f.state
    if st == "INIT":
        return ("do", "cmd.initialize", "console")
    if st in ("ALARM_HOLD", "PAUSE"):
        return ("refusal", None, None) if tool.resume_refusals() else ("do", "cmd.resume", "console")
    sc = step_code(f)
    if st == "ABORTING":
        return ("do", "cmd.ack", "console") if sc and sc.startswith("AB4") else ("wait", None, "console")
    if st == "EXECUTING":
        if sc and sc.startswith("S18"):
            return ("do", "cmd.ack", "console")
        return ("wait", None, STEP_PART.get(sc[:3] if sc else "", "console"))
    if st == "IDLE":
        done = [c for c in tool.carriers.values() if c.state == "PORT" and c.finished]
        if done:
            return ("do", "foup.take", None)
        return ("do", "cmd.select_recipe", "console")
    if st in ("SETUP", "READY"):
        if tool.start_refusals():
            return ("refusal", None, None)
        return ("do", "cmd.start", "console") if st == "READY" else ("wait", None, "console")
    return ("?", None, None)


# ====================================================================== N1 / N2
@guard
def n1n2() -> tuple[dict, dict]:
    f1, f2 = [], []
    s = Session()
    ids = {p[0] for p in sp.PARTS}
    seen_exec, actions, ticks = False, 0, 0
    prev, rep, mism, states = None, 0, 0, {}
    log = []
    end = None
    for _ in range(100_000):
        idx = sp._ctl_index(s)
        g = guide.next_step(s, idx)
        f = s.furnace
        states[f.state] = states.get(f.state, 0) + 1
        # N2
        if not str(g.get("text", "")).strip():
            f2.append(f"빈 문장 {f.state}/{step_code(f)}")
        if g.get("part") not in ids:
            f2.append(f"부품 {g.get('part')!r} 가 PARTS 에 없음")
        if g["kind"] != "wait":
            key = (g["control"], f.state, step_code(f))
            rep = rep + 1 if key == prev else 1
            prev = key
            if rep > 5:
                f2.append(f"같은 조합이 {rep}번 연속: {key}")
                break
        else:
            prev, rep = None, 0
        # N1: 규칙 대조
        ek, ec, ep = expect_guide(s)
        ok = True
        if ek == "refusal":
            ok = g["kind"] in ("fix", "cause", "wait")
            first = tool_first_refusal(s)
            cl = guide.checklist(s, idx)
            ok = ok and bool(cl) and not cl[0]["ok"] and cl[0]["reason"] == first
        else:
            kind_ok = g["kind"] == ek or (g["kind"] == "wait" and ek in ("do", "alarm") and g["text"].startswith("자리가 날 때까지"))
            ctl_ok = g["control"] == ec or (g["kind"] == "wait" and g["control"] is None) or (ek == "alarm" and ec == "alarm.ack" and g["control"] in (None, "alarm.ack"))
            part_ok = ep is None or g["part"] == ep or g["kind"] == "wait" and ek != "wait"
            ok = kind_ok and ctl_ok and part_ok
        if not ok:
            mism += 1
            if mism <= 5:
                f1.append(f"안내가 2.1 표와 다름: 상태 {f.state}/{step_code(f)} 기대 {ek, ec, ep} 실제 {g['kind'], g['control'], g['part']}")
        if g["control"]:
            c = idx.get((g["control"], guide._key(g.get("arg"))))
            if not c or not c.get("enabled"):
                f1.append(f"안내가 가리킨 조작이 없거나 꺼져 있음: {g['control']} {g.get('arg')}")
                break
        elif g["kind"] in ("do", "fix", "alarm"):
            f1.append(f"조작이 있어야 하는 안내인데 조작이 없음: {g}")
            break
        if f.state == "EXECUTING":
            seen_exec = True
        if seen_exec and f.state == "IDLE" and g["control"] == "cmd.select_recipe":
            end = "레시피 한 번 끝, 안내가 cmd.select_recipe 로 돌아옴"
            break
        if g["control"]:
            r = s.act(g["control"], g.get("arg"))
            actions += 1
            log.append(g["control"])
            s.advance(1)
            ticks += 1
            if not r.get("ok"):
                f1.append(f"안내가 시킨 조작이 거절됨: {g['control']} {g.get('arg')} → {r}")
                break
        else:
            s.advance(10)
            ticks += 10
        if actions > 200 or ticks > 200_000:
            f1.append(f"한도 넘음: 조작 {actions}, 틱 {ticks}")
            break
    if end is None and not f1:
        f1.append("끝나지 않음")
    if mism > 5:
        f1.append(f"규칙 불일치 총 {mism}번")
    # 대표 상황 8(+1)가지
    reps = {}
    for name in ("INIT", "IDLE", "SETUP", "READY", "READY_LOADED", "EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING"):
        s2 = Session()
        testing.goto(s2, name)
        idx = sp._ctl_index(s2)
        g = guide.next_step(s2, idx)
        ek, ec, ep = expect_guide(s2)
        reps[name] = {"state": s2.furnace.state, "guide": [g["kind"], g["control"], g["part"]], "expect": [ek, ec, ep]}
        if ek == "refusal":
            if g["kind"] not in ("fix", "cause", "wait"):
                f1.append(f"{name}: 거부 이유가 있는데 안내 kind {g['kind']}")
        elif (g["kind"], g["control"]) != (ek, ec) or (ep and g["part"] != ep):
            f1.append(f"{name}: 안내 {g['kind'], g['control'], g['part']} ≠ 기대 {ek, ec, ep}")
        if name == "ALARM_HOLD":   # 부저를 끄면 아래 규칙으로 내려가 재개 거부 이유(냉각수)를 안내해야 함
            s2.act("alarm.ack")
            s2.advance(1)
            g2 = guide.next_step(s2, sp._ctl_index(s2))
            ek2 = expect_guide(s2)
            reps["ALARM_HOLD_after_ack"] = {"guide": [g2["kind"], g2["control"], g2["part"]], "expect": list(ek2)}
            if ek2[0] == "refusal" and g2["kind"] not in ("fix", "cause", "wait"):
                f1.append("ALARM_HOLD(부저 끈 뒤): 재개 거부 이유가 있는데 안내가 그렇지 않음")
            if ek2[0] != "refusal" and (g2["kind"], g2["control"]) != (ek2[0], ek2[1]):
                f1.append(f"ALARM_HOLD(부저 끈 뒤): {g2['kind'], g2['control']} ≠ {ek2[:2]}")
    n1 = {"pass": not f1, "fail": f1, "actions": actions, "ticks": ticks, "end": end, "states": states, "representative": reps, "controls_used": sorted(set(log))}
    n2 = {"pass": not f2, "fail": f2[:10]}
    return n1, n2


def tool_first_refusal(s) -> str | None:
    f = s.furnace
    r = s.tool.resume_refusals() if f.state in ("ALARM_HOLD", "PAUSE") else s.tool.start_refusals()
    return r[0] if r else None


# ====================================================================== N3
def boat_left(s):
    """실제로 생기는 상황: 적재 중에 중단해서 IDLE 로 돌아왔는데 보트에 웨이퍼가 남음(보정 4)."""
    testing.ready(s)
    s.act("cmd.start")
    s.advance(1)
    n = 0
    while s.tool.boat_count == 0 and n < 5000:
        s.advance(5)
        n += 5
    s.advance(30)
    s.act("cmd.abort")
    for _ in range(30_000):
        s.advance(1)
        if s.furnace.state == "ABORTING" and s.furnace.current_step().name.startswith("AB4"):
            s.act("cmd.ack")
        if s.furnace.state == "IDLE":
            break


def situation(s, name):
    if name == "용기 밸브":
        testing.violate(s, 1)
    elif name == "공압 밸브":
        testing.violate(s, 2)
    elif name == "캐비닛 문":
        testing.violate(s, 0)
    elif name == "EMO":
        testing.violate(s, 13)
    elif name == "제품 없음":
        testing.violate(s, 14)
    elif name == "모니터 부족":
        testing.violate(s, 15)
    elif name == "더미 부족":
        testing.violate(s, 16)
    elif name == "보트 웨이퍼":
        boat_left(s)
    else:
        testing.ready(s)
        {"냉각수 5": lambda: s.tool.inject("cooling", 5.0), "N2 10": lambda: s.tool.inject("n2_psig", 10.0),
         "압축공기 30": lambda: s.tool.inject("cda_psig", 30.0), "SiH4 검지 10 ppm": lambda: s.tool.inject("gas_ppm", 10.0)}[name]()


N3_CASES = ["용기 밸브", "공압 밸브", "캐비닛 문", "EMO", "제품 없음", "모니터 부족", "더미 부족", "보트 웨이퍼", "냉각수 5", "N2 10", "압축공기 30", "SiH4 검지 10 ppm"]
N3_FIX = {"용기 밸브": {"cab.open_cylinder"}, "공압 밸브": {"cab.open_av"}, "캐비닛 문": {"cab.close_door"}, "EMO": {"emo.release"},
          "제품 없음": {"foup.place"}, "모니터 부족": {"foup.place"}, "더미 부족": {"foup.place"}, "보트 웨이퍼": {"wafers.recover"}}


@guard
def n3() -> dict:
    f, rows = [], {}
    for name in N3_CASES:
        s = Session()
        situation(s, name)
        idx = sp._ctl_index(s)
        cl = guide.checklist(s, idx)
        shown = {c["reason"] for c in cl if not c["ok"]}
        eng_set = set(s.tool.start_refusals())
        rows[name] = sorted(eng_set)
        if shown != eng_set:
            f.append(f"{name}: 점검표 {sorted(shown)} ≠ 엔진 {sorted(eng_set)}")
        if not eng_set:
            f.append(f"{name}: 거부 이유가 하나도 없어 상황이 안 만들어짐")
    # 거부 이유가 없을 때 시작이 됨
    s = Session()
    testing.ready(s)
    if s.tool.start_refusals() or [c for c in guide.checklist(s, sp._ctl_index(s)) if not c["ok"]]:
        f.append("표준 적재에서 거부 이유가 남아 있음")
    r = s.act("cmd.start")
    if not r.get("ok"):
        f.append(f"거부 이유가 없는데 cmd.start 가 거절됨 {r}")
    # 조작 8가지: 눌렀을 때 그 문구만 사라짐
    for name, ctls in N3_FIX.items():
        s = Session()
        situation(s, name)
        idx = sp._ctl_index(s)
        before = list(s.tool.start_refusals())
        cl = [c for c in guide.checklist(s, idx) if not c["ok"] and c["control"] in ctls]
        if not cl:
            f.append(f"{name}: 점검표에 해결 조작({sorted(ctls)})이 없음")
            continue
        c = cl[0]
        r = s.act(c["control"], c["arg"])
        if not r.get("ok"):
            f.append(f"{name}: 조작 {c['control']} 이 거절됨 {r}")
            continue
        s.advance(5)
        if c["control"] == "wafers.recover":   # 회수는 이송기가 다 끝낼 때까지 걸린다
            for _ in range(6000):
                if not s.tool.recovering and s.tool.robot.state == "IDLE" and s.tool.robot.home:
                    break
                s.advance(1)
        after = list(s.tool.start_refusals())
        gone = [x for x in before if x not in after]
        added = [x for x in after if x not in before]
        rows[name + " 조작 뒤"] = {"전": before, "후": after}
        if c["reason"] not in gone:
            f.append(f"{name}: {c['control']} 을 눌렀는데 '{c['reason']}' 이 안 사라짐 (후 {after})")
        wafer_phr = {"제품 웨이퍼 없음", "모니터 웨이퍼 부족", "더미 웨이퍼 부족"}
        if name == "보트 웨이퍼":   # 보정 4: 웨이퍼가 FOUP 으로 돌아가면서 웨이퍼 수 문구가 새로 생기는 것은 기록만 하고 허용
            bad_added = [x for x in added if x not in wafer_phr]
            rows[name + " 새로 생긴 문구(허용·기록)"] = [x for x in added if x in wafer_phr]
        else:
            bad_added = added
        if bad_added or any(x != c["reason"] for x in gone):
            f.append(f"{name}: 다른 문구가 바뀜 사라짐 {gone} 새로 생김 {added}")
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== N4
def refusal_literals() -> set:
    out = set()
    for fn in (tool_mod.Tool._common_refusals, tool_mod.Tool.start_refusals, tool_mod.Tool.resume_refusals):
        src = inspect.getsource(fn)
        # out.append("…") 와 out += [f"…" for …] 에 들어간 문구만(한글이 없는 'EMO' 도 포함)
        for m in re.finditer(r'out\.append\(f?"([^"]+)"\)|out \+= \[f"([^"]+)"', src):
            lit = m.group(1) or m.group(2)
            out.add(lit.split("{")[0].rstrip())
    return out


@guard
def n4() -> dict:
    f = []
    lits = refusal_literals()
    if len(lits) < 20:
        f.append(f"소스에서 뽑은 거부 문구가 너무 적음 {len(lits)}")
    prefixes = [r[0] for r in guide.REFUSALS]
    for lit in sorted(lits):
        if not any(lit.startswith(p) for p in prefixes):
            f.append(f"2.2 표가 덮지 못한 거부 문구: {lit!r}")
    for p in prefixes:
        if not any(l.startswith(p) for l in lits):
            f.append(f"2.2 표의 문구가 소스에 없음: {p!r}")
    if set(guide.ALARM_PART) != set(T.ALARMS):
        f.append(f"2.3 표 코드가 texts.ALARMS 와 다름: 빠짐 {sorted(set(T.ALARMS) - set(guide.ALARM_PART))} 남음 {sorted(set(guide.ALARM_PART) - set(T.ALARMS))}")
    if len(T.ALARMS) != 28:
        f.append(f"경보 코드 수 {len(T.ALARMS)} ≠ 28")
    ids = {p[0] for p in sp.PARTS}
    for r in guide.REFUSALS:
        if r[4] not in ids:
            f.append(f"2.2 표 부품 {r[4]} 가 PARTS 에 없음")
    for c, p in guide.ALARM_PART.items():
        if p not in ids:
            f.append(f"2.3 표 부품 {p} ({c}) 가 PARTS 에 없음")
    for p in guide._STEP_PART.values():
        if p not in ids:
            f.append(f"R7 부품 {p} 가 PARTS 에 없음")
    s = Session()
    testing.ready(s)
    idx = sp._ctl_index(s)
    have = {k[0] for k in idx}
    want = {r[2] for r in guide.REFUSALS if r[2]} | {"emo.release", "alarm.ack", "cmd.initialize", "cmd.resume", "cmd.ack", "foup.take", "cmd.select_recipe", "cmd.start"}
    for c in sorted(want - have):
        f.append(f"조작 id {c} 가 _ctl_index 에 없음")
    for r in guide.REFUSALS:
        if r[2] == "foup.place" and (r[2], guide._key(r[3])) not in idx:
            f.append(f"foup.place {r[3]} 가 _ctl_index 에 없음")
    return {"pass": not f, "fail": f, "source_phrases": sorted(lits)}


# ====================================================================== N5
class _Patch:
    def __init__(self, s, codes):
        self.s, self.codes = s, codes

    def __enter__(self):
        self.old = self.s.active_codes
        self.s.active_codes = lambda: list(self.codes)

    def __exit__(self, *a):
        self.s.active_codes = self.old


FAULTS6 = [("냉각수 5", lambda s: s.tool.inject("cooling", 5.0)), ("N2 10", lambda s: s.tool.inject("n2_psig", 10.0)),
           ("SiH4 10 ppm", lambda s: s.tool.inject("gas_ppm", 10.0)), ("EMO", lambda s: s.tool.inject("emo")),
           ("펌프 정지", lambda s: s.tool.inject("pump_stop", True)), ("정전", lambda s: s.tool.inject("power_fail", True))]


def run_fault(s, fn):
    testing.ready(s)
    s.act("cmd.start")
    s.advance(10)
    fn(s)
    for _ in range(120):
        s.advance(1)
        if s.active_codes():
            break
    s.advance(2)


@guard
def n5_py() -> dict:
    f = []
    s = Session()
    all_codes = list(T.ALARMS)
    with _Patch(s, all_codes):
        cards = guide.alarm_cards(s)
    if [c["code"] for c in cards] != alarm_sort(all_codes):
        f.append("28개 정렬 순서가 2.3 규칙과 다름")
    if len(cards) != 28:
        f.append(f"카드 {len(cards)}개 ≠ 28")
    for c in cards:
        for k in ("name", "cause", "action", "severity", "part"):
            if not str(c.get(k, "")).strip():
                f.append(f"{c['code']}: {k} 가 비어 있음")
        if c["part"] != ALARM_PART[c["code"]]:
            f.append(f"{c['code']}: 부품 {c['part']} ≠ 표 {ALARM_PART[c['code']]}")
    rnd = random.Random(5)
    for k in range(6):
        sub = rnd.sample(all_codes, rnd.randint(2, 12))
        with _Patch(s, sub):
            got = [c["code"] for c in guide.alarm_cards(s)]
        if got != alarm_sort(sub):
            f.append(f"합성 목록 {k}: 순서가 다름 {got} ≠ {alarm_sort(sub)}")
    res = {}
    for name, fn in FAULTS6:
        s = Session()
        run_fault(s, fn)
        eng_codes = set(s.active_codes())
        card_codes = {c["code"] for c in guide.alarm_cards(s)}
        st_codes = {c["code"] for c in sp.state(s)["alarms"]}
        res[name] = sorted(eng_codes)
        if not eng_codes:
            f.append(f"{name}: 고장을 넣었는데 엔진 경보가 없음")
        if not eng_codes <= card_codes or not eng_codes <= st_codes:
            f.append(f"{name}: 엔진 코드 {sorted(eng_codes)} 가 alarms 에 다 안 나옴 {sorted(card_codes)}")
    return {"pass": not f, "fail": f, "faults": res}


@guard
def n5_ui(pg) -> dict:
    f = []
    api.call("engine", "reset")
    s = eng()
    run_fault(s, FAULTS6[0][1])
    sync(pg)
    pg.evaluate("document.querySelector('#alarm-box .al-head') && document.querySelector('#alarm-box .al-head').click()")
    pg.wait_for_timeout(150)
    n_cards = pg.evaluate("document.querySelectorAll('#alarm-box .al').length")
    want = [c["code"] for c in sp.state(s)["alarms"]]
    shown = pg.evaluate("[...document.querySelectorAll('#alarm-box .al')].map(e=>e.dataset.code)")
    if shown != want or not want:
        f.append(f"경보 상자 항목 {shown} ≠ 엔진 순서 {want}")
    if shown:
        part = sp.state(s)["alarms"][0]["part"]
        pg.evaluate("document.querySelector('#alarm-box .al button').click()")
        try:
            pg.wait_for_function("!document.getElementById('scene3d-panel').hidden", timeout=15_000)
        except Exception:  # noqa: BLE001
            pass
        sel = pg.evaluate("__test.scene3d().selected")
        open_ = pg.evaluate("!document.getElementById('scene3d-panel').hidden")
        if sel != part or not open_:
            f.append(f"경보 항목을 눌렀더니 선택 {sel!r} (기대 {part!r}), 카드 열림 {open_}")
    return {"pass": not f, "fail": f, "cards": n_cards}


# ====================================================================== N6
def fmt_pa(x):
    return f"{x:.0f} Pa" if x >= 100.0 else f"{x:.2f} Pa"


def exp_text(bid, v):
    return {"T": f"{v:.1f} °C", "P": f"{v:.0f} psig", "G": f"{v:.1f} ppm", "U1": f"{v:.1f} L/min", "U2": f"{v:.0f} m³/h",
            "M": f"{v:.1f} sccm", "V": fmt_pa(v), "B": f"{v:.0f} mm"}[bid[0] if bid not in ("U1", "U2") else bid]


def band(x, lo, nm):
    return "bad" if x < lo else ("warn" if x < nm else "ok")


def engine_values(s) -> dict:
    f, c = s.furnace, s.tool.cfg
    k = s.tool.cabinet
    v = {f"T{i + 1}": f.thermal.T[i] - 273.15 for i in range(5)}
    v.update({"P1": k.pressure_psig, "P2": k.n2_psig, "P3": k.cda_psig, "G1": k.ppm, "U1": k.cooling, "U2": k.tool_exhaust, "B1": f.boat.pos})
    return v


def exp_status(bid, v, s, extra=None):
    c, f = s.tool.cfg, s.furnace
    if bid[0] == "T":
        i = int(bid[1]) - 1
        st = step_code(f)
        dep = f.state in ("EXECUTING", "PAUSE") and RECIPE_STEPS[f.step_index].kind == "deposit"
        return None if not dep else ("bad" if abs(v - f.zone_target(i)) > 10 else "ok")
    return {"P1": lambda: "bad" if v <= c.delivery_psig else ("warn" if v <= c.cylinder_change_psig else "ok"),
            "P2": lambda: band(v, c.n2_low_psig, c.n2_normal_psig), "P3": lambda: band(v, c.cda_low_psig, c.cda_normal_psig),
            "G1": lambda: "bad" if v >= c.gas_trip_ppm else ("warn" if v >= c.gas_warn_ppm else "ok"),
            "U1": lambda: band(v, c.cooling_low, c.cooling_normal), "U2": lambda: band(v, c.tool_exhaust_low, c.tool_exhaust_normal),
            "V1": lambda: None, "B1": lambda: None}.get(bid, lambda: None)()


def advance_until(s, pred, limit=100_000, step=10):
    n = 0
    while not pred() and n < limit:
        s.advance(step)
        n += step
    return pred()


SITU6 = ["대기", "시작 직후", "온도 안정", "증착", "경보 정지", "고장 주입"]


def make_situation(name):
    api.call("engine", "reset")
    s = eng()
    if name == "대기":
        return s
    testing.ready(s)
    if name == "고장 주입":
        s.tool.inject("gas_ppm", 10.0)
        s.tool.inject("n2_psig", 10.0)
        s.advance(1)
        return s
    s.act("cmd.start")
    s.advance(10)
    if name == "시작 직후":
        return s
    if name == "온도 안정":
        advance_until(s, lambda: (step_code(s.furnace) or "").startswith("S11"))
        return s
    advance_until(s, lambda: s.furnace.state == "EXECUTING" and RECIPE_STEPS[s.furnace.step_index].kind == "deposit")
    s.advance(20)
    if name == "경보 정지":
        s.tool.inject("cooling", 5.0)
        for _ in range(60):
            s.advance(1)
            if s.furnace.state == "ALARM_HOLD":
                break
    return s


@guard
def n6(pg) -> dict:
    f, rows, texts = [], {}, []
    if not pg.evaluate("document.getElementById('badge-toggle').getAttribute('aria-pressed')") == "true":
        tap(pg, "#badge-toggle")
    for name in SITU6:
        s = make_situation(name)
        sync(pg)
        pg.wait_for_timeout(150)
        st = sp.state(s)
        bs = {b["id"]: b for b in st["badges"]}
        vis = pg.evaluate("[...document.querySelectorAll('.vbadge')].filter(e=>!e.hidden).map(e=>({id:e.dataset.id,text:e.textContent,status:e.dataset.status||''}))")
        vm = {v["id"]: v for v in vis}
        vals = engine_values(s)
        if set(vm) != set(bs) or len(bs) != 14:
            f.append(f"{name}: 화면 값 표시 {sorted(vm)} ≠ badges {sorted(bs)}")
        plant = st["plant"]
        extra = {"M1": plant["mfc"]["sih4"][0], "V1": plant["chamber_Pa"]}
        for bid, b in bs.items():
            texts.append(vm.get(bid, {}).get("text", ""))
            want_v = vals.get(bid, extra.get(bid))
            if want_v is not None and b["value"] != want_v and abs(b["value"] - want_v) > 0:
                f.append(f"{name}/{bid}: value {b['value']} ≠ 엔진 {want_v}")
            if b["text"] != exp_text(bid, b["value"]):
                f.append(f"{name}/{bid}: text {b['text']!r} ≠ value 에서 만든 {exp_text(bid, b['value'])!r}")
            if bid in vm and vm[bid]["text"] != f"{b['label']} {b['text']}":
                f.append(f"{name}/{bid}: 화면 {vm[bid]['text']!r} ≠ {b['label']} {b['text']}")
            if bid in vm and vm[bid]["status"] != (b["status"] or ""):
                f.append(f"{name}/{bid}: 화면 색 {vm[bid]['status']!r} ≠ {b['status']!r}")
            es = exp_status(bid, b["value"], s)
            if bid != "M1" and es != b["status"]:
                f.append(f"{name}/{bid}: 색 {b['status']!r} ≠ 규칙 {es!r}")
        # M1 규칙
        k, fu = s.tool.cabinet, s.furnace
        m_exp = None
        if fu.sih4_valve and fu.mfc_sih4.setpoint > 0 and fu.t - fu.mfc_sih4.changed_at >= 10:
            m_exp = "bad" if abs(bs["M1"]["value"] - fu.mfc_sih4.setpoint) > 0.1 * fu.mfc_sih4.setpoint else "ok"
        if bs["M1"]["status"] != m_exp:
            f.append(f"{name}/M1: 색 {bs['M1']['status']!r} ≠ 규칙 {m_exp!r}")
        rows[name] = {"state": s.furnace.state, "step": step_code(s.furnace), "texts": {b: bs[b]["text"] for b in ("T3", "P1", "P2", "G1", "U1", "M1", "V1")},
                      "status": {b: bs[b]["status"] for b in ("T3", "P2", "G1", "U1", "M1")}}
    # 경계 ±0.001 (합성 값)
    s = make_situation("증착")
    pl = sp.plant(s)
    temps = [t - 273.15 for t in s.furnace.thermal.T]
    c = s.tool.cfg

    def stat(bid, plant=None, temps_=None):
        out = guide.badges(s, plant or pl, temps_ or temps)
        return {b["id"]: b["status"] for b in out}[bid]
    cases = []

    def chk(label, got, want):
        cases.append(label)
        if got != want:
            f.append(f"경계 {label}: {got!r} ≠ {want!r}")
    for bid, key, lo, nm, kind in (("P2", "n2", c.n2_low_psig, c.n2_normal_psig, "band"), ("P3", "cda", c.cda_low_psig, c.cda_normal_psig, "band")):
        for dv, want in ((-0.001, "bad"), (0, "warn"), (nm - lo - 0.001, "warn"), (nm - lo, "ok")):
            p2 = copy.deepcopy(pl)
            p2["psig"][key] = lo + dv
            chk(f"{bid} {lo + dv}", stat(bid, p2), want)
    for bid, key, lo, nm in (("U1", "cooling", c.cooling_low, c.cooling_normal), ("U2", "tool_exhaust", c.tool_exhaust_low, c.tool_exhaust_normal)):
        for dv, want in ((-0.001, "bad"), (0, "warn"), (nm - lo - 0.001, "warn"), (nm - lo, "ok")):
            p2 = copy.deepcopy(pl)
            p2[key] = lo + dv
            chk(f"{bid} {lo + dv}", stat(bid, p2), want)
    for dv, want in ((-0.001, "bad"), (0.0, "bad"), (0.001, "warn"), (c.cylinder_change_psig - c.delivery_psig, "warn"), (c.cylinder_change_psig - c.delivery_psig + 0.001, "ok")):
        p2 = copy.deepcopy(pl)
        p2["psig"]["sih4"] = c.delivery_psig + dv
        chk(f"P1 {c.delivery_psig + dv}", stat("P1", p2), want)
    for v, want in ((c.gas_warn_ppm - 0.001, "ok"), (c.gas_warn_ppm, "warn"), (c.gas_trip_ppm - 0.001, "warn"), (c.gas_trip_ppm, "bad")):
        p2 = copy.deepcopy(pl)
        p2["ppm"] = v
        chk(f"G1 {v}", stat("G1", p2), want)
    for i in (0, 4):
        tg = s.furnace.zone_target(i)
        for dv, want in ((9.999, "ok"), (10.0, "ok"), (10.001, "bad"), (-10.001, "bad"), (-9.999, "ok")):
            t2 = list(temps)
            t2[i] = tg + dv
            chk(f"T{i + 1} {dv:+}", stat(f"T{i + 1}", None, t2), want)
    for flow, valve, sp_, age, want in ((1099.999, True, 1000.0, 20.0, "ok"), (1100.001, True, 1000.0, 20.0, "bad"), (900.0, True, 1000.0, 9.999, None),
                                        (899.999, True, 1000.0, 10.0, "bad"), (900.0, True, 1000.0, 10.0, "ok"), (900.0, False, 1000.0, 20.0, None), (0.0, True, 0.0, 20.0, None)):
        p2 = copy.deepcopy(pl)
        p2["mfc"]["sih4"][0] = flow
        p2["sih4_valve"], p2["mfc_set"], p2["mfc_age"] = valve, sp_, age
        chk(f"M1 flow {flow} valve {valve} set {sp_} age {age}", stat("M1", p2), want)
    # 증착 밖에서는 온도 색 없음
    s2 = Session()
    testing.ready(s2)
    out = guide.badges(s2, sp.plant(s2), [t - 273.15 for t in s2.furnace.thermal.T])
    if any(b["status"] is not None for b in out if b["id"][0] == "T"):
        f.append("증착 단계가 아닌데 온도 색이 있음")
    return {"pass": not f, "fail": f[:15], "rows": rows, "boundary_cases": len(cases)}, texts


# ====================================================================== NO_ENGINE_EFFECT
@guard
def no_engine_effect(pg) -> dict:
    f = []
    s = make_situation("경보 정지")
    sync(pg)
    snap = lambda: jd({"i": s.internals(False), "v": s.version, "h": s.header()})  # noqa: E731
    before = snap()
    pg.evaluate("""() => {
      const b = document.getElementById('badge-toggle'); b.click(); b.click(); b.click();
      document.getElementById('check-btn').click();
      const r = document.querySelector('#check-panel button.row'); if (r) r.click();
      document.getElementById('check-btn').click();
      document.getElementById('guide-part').click();
      const h = document.querySelector('#alarm-box .al-head'); if (h) h.click();
      const a = document.querySelector('#alarm-box .al button'); if (a) a.click();
      const S = __test.scene3d(); S.select('pump'); S.select(null); }""")
    pg.wait_for_timeout(400)
    after = snap()
    if before != after:
        f.append("값 표시·점검표·경보 목록·부품 선택을 눌렀더니 엔진 값이 달라짐")
    return {"pass": not f, "fail": f}


# ====================================================================== N7
LAYOUT_JS = """() => {
  const sel = ['#guide-bar', '#guide-do', '#guide-part', '#check-btn', '#badge-toggle', '#check-panel', '#alarm-box', '#scene3d-hud', '#sc-drawer-toggle',
               '#scene3d-note', '#scene3d-panel', '#menu-toggle'];
  const out = [];
  const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 1 && r.height > 1 && cs.display !== 'none' && cs.visibility !== 'hidden' && !e.hidden; };
  for (const q of sel) { const e = document.querySelector(q); if (e && vis(e)) { const r = e.getBoundingClientRect(); out.push({ id: q, x: r.left, y: r.top, w: r.width, h: r.height }); } }
  document.querySelectorAll('.vbadge').forEach((e, i) => { if (vis(e) && e.style.visibility !== 'hidden') { const r = e.getBoundingClientRect(); out.push({ id: '.vbadge#' + e.dataset.id, x: r.left, y: r.top, w: r.width, h: r.height }); } });
  const de = document.documentElement;
  return { boxes: out, overflow: de.scrollWidth - de.clientWidth, innerW: innerWidth, innerH: innerHeight };
}"""
# 부모와 자식 관계(안내 줄 안의 단추 등)는 겹침으로 세지 않는다
NESTED = {("#guide-bar", "#guide-do"), ("#guide-bar", "#guide-part"), ("#scene3d-note", "#scene3d-panel")}   # 마지막은 5G-1 이전부터 있던 설계(보정 5)


def overlaps(boxes):
    out = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if (a["id"], b["id"]) in NESTED or (b["id"], a["id"]) in NESTED:
                continue
            w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if w > 0 and h > 0 and w * h > 4.0:
                out.append((a["id"], b["id"], round(w * h, 1)))
    return out


@guard
def n7(rig, size) -> dict:
    f, info = [], {}
    pg = F.new_page(rig, size, "")
    F.wait_scene(pg)
    pg.wait_for_function("__test.T.sceneAt > 0", timeout=60_000)
    F.stop_scene(pg)
    s = make_situation("경보 정지")
    sync(pg)
    pg.evaluate("document.getElementById('scene3d-panel').hidden || document.getElementById('scene3d-panel-close').click()")
    # A) 점검표 펼침 + 값 표시 켬
    if pg.evaluate("document.getElementById('badge-toggle').getAttribute('aria-pressed')") != "true":
        tap(pg, "#badge-toggle")
    tap(pg, "#check-btn")
    pg.wait_for_timeout(300)
    sync(pg)
    a = pg.evaluate(LAYOUT_JS)
    info["A"] = {"n": len(a["boxes"]), "overflow": a["overflow"]}
    for o in overlaps(a["boxes"]):
        f.append(f"A 겹침 {o}")
    if a["overflow"] > 0:
        f.append(f"A 가로 넘침 {a['overflow']}")
    for b in a["boxes"]:
        if b["id"] in ("#guide-do", "#check-btn", "#badge-toggle") and b["h"] < 39.5:
            f.append(f"{b['id']} 높이 {b['h']:.1f} < 40")
    need = {"#guide-bar", "#guide-do", "#check-btn", "#badge-toggle", "#check-panel", "#alarm-box"}
    if not need <= {b["id"] for b in a["boxes"]}:
        f.append(f"A 에서 안 보이는 요소 {sorted(need - {b['id'] for b in a['boxes']})}")
    # 점검표 항목을 누르면 그 부품이 선택됨
    part = pg.evaluate("document.querySelector('#check-panel button.row').dataset.part")
    tap(pg, "#check-panel button.row")
    try:
        pg.wait_for_function("!document.getElementById('scene3d-panel').hidden", timeout=15_000)
    except Exception:  # noqa: BLE001
        f.append("점검표 항목을 눌렀는데 부품 카드가 안 열림")
    pg.wait_for_timeout(300)
    sel = pg.evaluate("__test.scene3d().selected")
    if sel != part:
        f.append(f"점검표 항목을 눌렀더니 선택 {sel!r} (기대 {part!r})")
    c = pg.evaluate(LAYOUT_JS)       # C) 부품 선택 뒤
    info["C"] = {"n": len(c["boxes"]), "selected": sel}
    for o in overlaps(c["boxes"]):
        f.append(f"C 겹침 {o}")
    if c["overflow"] > 0:
        f.append(f"C 가로 넘침 {c['overflow']}")
    # B) 경보 상자 펼침(점검표 닫힘, 카드 닫음)
    pg.evaluate("__test.scene3d().select(null)")
    try:
        pg.wait_for_function("document.getElementById('scene3d-panel').hidden", timeout=15_000)
    except Exception:  # noqa: BLE001
        f.append("부품 선택을 풀었는데 카드가 안 닫힘")
    tap(pg, "#alarm-box .al-head")
    pg.wait_for_timeout(300)
    sync(pg)
    b_ = pg.evaluate(LAYOUT_JS)
    info["B"] = {"n": len(b_["boxes"])}
    for o in overlaps(b_["boxes"]):
        f.append(f"B 겹침 {o}")
    if b_["overflow"] > 0:
        f.append(f"B 가로 넘침 {b_['overflow']}")
    # D) 아무것도 안 펼침 + 값 표시 켬: 겹침 없음, 보이는 값 표시가 충분히 많음(보정 5)
    tap(pg, "#alarm-box .al-head")
    pg.wait_for_timeout(300)
    sync(pg)
    d = pg.evaluate(LAYOUT_JS)
    nb = len([b for b in d["boxes"] if b["id"].startswith(".vbadge")])
    info["D"] = {"n": len(d["boxes"]), "visible_badges": nb}
    for o in overlaps(d["boxes"]):
        f.append(f"D 겹침 {o}")
    if nb < (10 if size[0] >= 1000 else 5):
        f.append(f"D 보이는 값 표시 {nb}개 < {10 if size[0] >= 1000 else 5}")
    rig.close_page(pg)
    return {"pass": not f, "fail": f[:12], "info": info}


# ====================================================================== N8
BUDGET_JS = """() => { const S = __test.scene3d(); S.resetAll(); S.goView('all', true); S.frame(0); S.render();
  let n = 0, tri = 0;
  S.rig.traverse((o) => { if (!(o.isMesh || o.isInstancedMesh)) return; for (let p = o; p; p = p.parent) if (!p.visible) return;
    n++; const g = o.geometry; const idx = g.index ? g.index.count : g.attributes.position.count; tri += (idx / 3) * (o.isInstancedMesh ? o.count : 1); });
  return { objects: n, triangles: Math.round(tri) }; }"""
TEXT_JS = "() => ['#guide-bar', '#check-panel', '#alarm-box', '#badge-layer'].map((q) => { const e = document.querySelector(q); return e ? [...e.querySelectorAll('*')].filter((x) => !x.children.length).map((x) => x.textContent).join(' ') : ''; }).join(' ')"


@guard
def n8(pg, h1_s: float, badge_texts: list) -> dict:
    f = []
    sync(pg)
    b = pg.evaluate(BUDGET_JS)
    if b["objects"] > 400:
        f.append(f"보이는 메시 객체 {b['objects']} > 400")
    if b["triangles"] > 400_000:
        f.append(f"보이는 삼각형 {b['triangles']} > 400000")
    if h1_s > 3.0:
        f.append(f"엔진 준비 → 장면 {h1_s:.2f} s > 3 s")
    bag = {}
    texts = list(badge_texts)
    for name in ("대기", "고장 주입", "경보 정지"):
        make_situation(name)
        sync(pg)
        pg.evaluate("(()=>{const c=document.getElementById('check-panel'); if (c.hidden) document.getElementById('check-btn').click(); const h=document.querySelector('#alarm-box .al-head'); if (h && !document.querySelector('#alarm-box .al')) h.click();})()")
        pg.wait_for_timeout(200)
        texts.append(pg.evaluate(TEXT_JS))
    # 안내 문장·점검표·경보 전부(파이썬 쪽 표 전체)도 같은 검사
    texts += [r[5] for r in guide.REFUSALS]
    s = Session()
    with _Patch(s, list(T.ALARMS)):
        for c in guide.alarm_cards(s):
            texts.append(" ".join([c["name"], c["cause"], c["action"]]))
    for t in texts:
        for w in J.latin_words(t):
            if not J.allowed(w):
                bag[w] = bag.get(w, 0) + 1
    if bag:
        f.append(f"허용 목록 밖 라틴 단어: {bag}")
    return {"pass": not f, "fail": f, "objects": b["objects"], "triangles": b["triangles"], "ready_to_scene_s": round(h1_s, 2), "texts_checked": len(texts)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5G-2", "items": {}}
    it = res["items"]
    t0 = time.time()
    r12 = n1n2()
    it["N1"], it["N2"] = r12 if isinstance(r12, tuple) else (r12, r12)
    it["N3"] = n3()
    it["N4"] = n4()
    it["N5"] = n5_py()
    rig = J.Rig(args.engine)
    errs: list = []
    try:
        pg = F.new_page(rig, DESKTOP, "")
        F.wait_scene(pg)
        pg.wait_for_function("__test.T.sceneAt > 0", timeout=60_000)
        o = pg.evaluate("({r: __test.T.readyAt, s: __test.T.sceneAt})")
        h1_s = (o["s"] - o["r"]) / 1000.0
        F.stop_scene(pg)
        ui5 = n5_ui(pg)
        it["N5"]["ui"] = ui5
        it["N5"]["pass"] = it["N5"]["pass"] and ui5["pass"]
        it["N5"]["fail"] = it["N5"]["fail"] + ui5["fail"]
        r6 = n6(pg)
        if isinstance(r6, tuple):
            it["N6"], texts6 = r6
        else:
            it["N6"], texts6 = r6, []
        it["NO_ENGINE_EFFECT"] = no_engine_effect(pg)
        it["N8"] = n8(pg, h1_s, texts6)
        errs += list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        rig.close_page(pg)
        res7 = {}
        for nm, size in (("phone", PHONE), ("laptop", LAPTOP)):
            res7[nm] = n7(rig, size)
        it["N7"] = {"pass": all(v["pass"] for v in res7.values()), "fail": [f"{k}: {x}" for k, v in res7.items() for x in v["fail"]], "sizes": res7}
    finally:
        rig.close()
    it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = out / f"verdict_5g2_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:1500]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    print(BANNER)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""5G-2: 다음에 할 일 · 시작 점검표 · 경보 안내 · 장면 위 값 표시. 규칙은 docs/phase5g2_preregistration.md 2절.

모두 읽기 전용이다(엔진 상태를 바꾸지 않는다). 엔진의 명령 허용표·거부 이유·경보 조건·설정값을 읽어 만들 뿐이며,
부품 연결과 안내 문장은 이 프로젝트가 정한 대응이다 [가정].
"""

from __future__ import annotations

import json

from semifab.ui import texts as T

# ---------------------------------------------------------------------- 2.2 거부 이유 → 해결 (엔진 문구, 접두 일치)
# (엔진 문구 앞부분, kind, 조작 id, 조작 인자, 부품, 안내 문장)
REFUSALS: list[tuple[str, str, str | None, object, str, str]] = [
    ("용기 밸브 닫힘", "fix", "cab.open_cylinder", None, "cabinet.panel", "가스통 밸브를 여세요."),
    ("공압 밸브 닫힘", "fix", "cab.open_av", None, "cabinet.panel", "공압 밸브를 여세요."),
    ("과류 차단 작동", "fix", "cab.reset", None, "cabinet.panel", "과류 차단을 풀어 주세요."),
    ("차단 잠김", "fix", "cab.reset", None, "cabinet.panel", "잠긴 차단을 풀어 주세요."),
    ("실린더 압력 부족", "cause", None, None, "cabinet.panel", "가스통 압력이 낮습니다. 가스통을 바꿔야 합니다."),
    ("냉각수 부족", "cause", None, None, "heater.cooling", "냉각수가 부족합니다. 설비를 확인하세요."),
    ("장비 배기 부족", "cause", None, None, "cabinet", "장비 배기가 부족합니다. 설비를 확인하세요."),
    ("N2 공급압 부족", "cause", None, None, "cabinet.panel", "질소 공급압이 낮습니다. 공급을 확인하세요."),
    ("압축공기 부족", "cause", None, None, "cabinet.panel", "압축공기가 부족합니다. 공급을 확인하세요."),
    ("EMO", "fix", "emo.release", None, "emo", "비상 정지 버튼을 푸세요."),
    ("캐비닛 문 열림", "fix", "cab.close_door", None, "cabinet.door", "캐비닛 문을 닫으세요."),
    ("SiH4 검지", "cause", None, None, "cabinet", "SiH4 가 검지됩니다. 환기하고 누출을 확인하세요."),
    ("펌프 정지", "cause", None, None, "pump", "진공 펌프가 멈췄습니다. 펌프를 확인하세요."),
    ("배기 처리 이상", "cause", None, None, "trap", "배기 처리 장치가 준비되지 않았습니다. 확인하세요."),
    ("보트에 웨이퍼 있음", "fix", "wafers.recover", None, "boat", "보트의 웨이퍼를 회수하세요."),
    ("이송기가 원점 대기가 아님", "fix", "robot.recover", None, "robot", "이송기를 복구하세요."),
    ("제품 웨이퍼 없음", "fix", "foup.place", {"kind": "product"}, "loadport.1", "제품 FOUP 을 올리세요."),
    ("모니터 웨이퍼 부족", "fix", "foup.place", {"kind": "monitor"}, "loadport.1", "모니터 FOUP 을 올리세요."),
    ("더미 웨이퍼 부족", "fix", "foup.place", {"kind": "dummy"}, "loadport.1", "더미 FOUP 을 올리세요."),
    ("캐비닛 배기 상실", "cause", None, None, "cabinet", "캐비닛 배기가 끊겼습니다. 배기를 복구하세요."),
    ("이송기 이상", "fix", "robot.recover", None, "robot", "이송기를 복구하세요."),
    ("웨이퍼 부족", "cause", None, None, "loadport.1", "웨이퍼가 모자랍니다. FOUP 을 더 올리세요."),
]

# ---------------------------------------------------------------------- 2.3 경보 → 부품
ALARM_PART: dict[str, str] = {}
for _part, _codes in {
    "pump": ("PUMP_FAIL", "VAC_FAIL"),
    "trap": ("EXHAUST_FAIL",),
    "heater.power": ("OVERTEMP", "HEATER_SHORT", "HEATER_BREAK"),
    "heater.z3": ("TEMP_DEV", "TEMP_TIMEOUT"),
    "heater.cooling": ("UTILITY_LOW",),
    "tc.sheath": ("TC_BREAK",),
    "cabinet": ("GAS_LEAK", "CAB_EXHAUST", "GAS_WARN"),
    "cabinet.panel": ("MFC_DEV", "EXCESS_FLOW", "N2_LOW", "CDA_LOW", "SUPPLY_LOST", "CYLINDER_LOW"),
    "cabinet.door": ("DOOR_OPEN",),
    "throttle": ("PRESS_DEV", "PRESS_TIMEOUT"),
    "manifold": ("LEAK_FAIL", "BACKFILL_TIMEOUT"),
    "console": ("POWER_FAIL",),
    "emo": ("EMO",),
    "robot": ("TRANSFER_ERR",),
    "loadport.1": ("WAFER_SHORT",),
}.items():
    for _c in _codes:
        ALARM_PART[_c] = _part

_SEVERITY_RANK = {"중대": 0, "정지": 1, "판정": 2, "주의": 3}
_ALARM_ORDER = {c: i for i, c in enumerate(T.ALARMS)}

# R7: 자동 진행 중 단계 → 보여 줄 부품
_STEP_PART: dict[str, str] = {}
for _part, _steps in {
    "elevator": ("S01_BOAT_OUT", "S03_BOAT_IN", "S20_UNLOAD_OUT", "S22_UNLOAD_IN"),
    "handler": ("S02_LOAD_WAIT", "S21_UNLOAD_WAIT"),
    "pump": ("S04_EVAC1", "S05_EVAC2", "S06_EVAC3", "S07_PURGE", "S08_EVACUATE", "S10_EVACUATE2",
             "S15_EVACUATE3", "S16_PURGE2", "S17_EVACUATE4", "S19_BACKFILL"),
    "manifold": ("S09_LEAKCHECK",),
    "heater.z3": ("S11_TEMP_STABILIZE",),
    "cabinet.panel": ("S12_SET_GASFLOWS", "S13_SET_PRESSURE"),
    "injector": ("S14_DEPOSIT",),
}.items():
    for _s in _steps:
        _STEP_PART[_s] = _part


def _key(arg) -> str:
    return json.dumps(arg, sort_keys=True, ensure_ascii=False)


def _ctl(idx: dict, cid: str | None, arg=None):
    return idx.get((cid, _key(arg))) if cid else None


def _match(reason: str):
    for row in REFUSALS:
        if reason.startswith(row[0]):
            return row
    return None


def _item(kind: str, text: str, ctl_id: str | None, arg, part: str, idx: dict) -> dict:
    """조작이 있는데 켜져 있지 않으면 wait 로 바꾼다(2.1 끝 규칙)."""
    c = _ctl(idx, ctl_id, arg)
    if ctl_id and kind in ("do", "fix", "alarm") and not (c and c.get("enabled")):
        return {"kind": "wait", "text": f"자리가 날 때까지 기다리세요: {text}", "control": None, "arg": None, "part": part}
    return {"kind": kind, "text": text, "control": ctl_id, "arg": arg, "part": part}


def _refusal_item(reason: str, idx: dict) -> dict:
    row = _match(reason)
    if row is None:
        return {"kind": "cause", "text": f"{reason}.", "control": None, "arg": None, "part": "console"}
    _, kind, cid, arg, part, text = row
    return _item(kind, text, cid, arg, part, idx)


def next_step(session, idx: dict) -> dict:
    """2.1: 위에서부터 처음 맞는 규칙."""
    f, tool = session.furnace, session.tool
    cab, state = tool.cabinet, f.state
    step = f.current_step().name
    # R1
    if cab.emo:
        return _item("do", "비상 정지 버튼을 푸세요.", "emo.release", None, "emo", idx)
    # R2 (보정 1)
    active = session.active_codes()
    if active and session.buzzer:
        code = sorted(active, key=lambda c: (_SEVERITY_RANK.get(T.alarm_info(c)[3], 9), _ALARM_ORDER.get(c, 99)))[0]
        name, _cause, action, _sev = T.alarm_info(code)
        return _item("alarm", f"경보: {name}. {action}", "alarm.ack", None, ALARM_PART.get(code, "console"), idx)
    # R3
    if state == "INIT":
        return _item("do", "초기화하세요.", "cmd.initialize", None, "console", idx)
    # R4
    if state in ("ALARM_HOLD", "PAUSE"):
        reasons = tool.resume_refusals()
        if reasons:
            return _refusal_item(reasons[0], idx)
        return _item("do", "재개하세요.", "cmd.resume", None, "console", idx)
    # R5
    if state == "ABORTING":
        if step == "AB4_READY":
            return _item("do", "정리 끝을 확인하세요.", "cmd.ack", None, "console", idx)
        return {"kind": "wait", "text": "중단 정리 중입니다.", "control": None, "arg": None, "part": "console"}
    # R6 / R7
    if state == "EXECUTING":
        if step == "S18_READY_WAIT":
            return _item("do", "반출을 확인하세요.", "cmd.ack", None, "console", idx)
        label = T.STEP_KO.get(step, step)
        return {"kind": "wait", "text": f"자동 진행 중입니다: {label}.", "control": None, "arg": None,
                "part": _STEP_PART.get(step, "console")}
    # R8
    if state == "IDLE":
        done = sorted((c for c in tool.carriers.values() if c.state == "PORT" and c.finished), key=lambda c: (c.order, c.id))
        if done:
            return _item("do", "끝난 FOUP 을 내리세요.", "foup.take", done[0].id, _port_part(tool, done[0]), idx)
        # R9
        return _item("do", "레시피를 선택하세요.", "cmd.select_recipe", None, "console", idx)
    # R10 / R11 / R12
    if state in ("SETUP", "READY"):
        reasons = tool.start_refusals()
        if reasons:
            return _refusal_item(reasons[0], idx)
        if state == "READY":
            return _item("do", "시작하세요.", "cmd.start", None, "console", idx)
        return {"kind": "wait", "text": "레시피를 읽는 중입니다.", "control": None, "arg": None, "part": "console"}
    return {"kind": "wait", "text": "상태를 확인하는 중입니다.", "control": None, "arg": None, "part": "console"}


def _port_part(tool, carrier) -> str:
    ports = sorted((c for c in tool.carriers.values() if c.state == "PORT"), key=lambda c: (c.order, c.id))
    return "loadport.2" if len(ports) > 1 and ports[1].id == carrier.id else "loadport.1"


def checklist(session, idx: dict) -> list[dict]:
    """2.2: 시작(재개 상황이면 재개) 거부 이유 목록 + 지금 해당 없는 항목(ok)."""
    tool = session.tool
    resume = session.furnace.state in ("ALARM_HOLD", "PAUSE")
    now = list(tool.resume_refusals() if resume else tool.start_refusals())
    out: list[dict] = []
    for r in now:
        it = _refusal_item(r, idx)
        row = _match(r)
        out.append({"reason": r, "ok": False, "kind": row[1] if row else "cause", "control": it["control"],
                    "arg": it["arg"], "part": it["part"], "text": it["text"]})
    shown = {_match(r)[0] for r in now if _match(r)}
    scope = REFUSALS[-3:] if resume else REFUSALS[:-3]
    for row in scope:
        if row[0] in shown:
            continue
        out.append({"reason": row[0], "ok": True, "kind": row[1], "control": None, "arg": None, "part": row[4], "text": row[5]})
    return out


def alarm_cards(session) -> list[dict]:
    """2.3: 활성 경보를 심각도 순으로, 이름·원인·조치와 연결 부품과 함께."""
    cards = []
    for code in session.active_codes():
        name, cause, action, sev = T.alarm_info(code)
        cards.append({"code": code, "name": name, "cause": cause, "action": action, "severity": sev,
                      "part": ALARM_PART.get(code, "console")})
    cards.sort(key=lambda c: (_SEVERITY_RANK.get(c["severity"], 9), _ALARM_ORDER.get(c["code"], 99)))
    return cards


def sort_alarm_codes(codes) -> list[str]:
    """판정용: 경보 코드 목록을 2.3 순서로(합성 목록 시험)."""
    return sorted(codes, key=lambda c: (_SEVERITY_RANK.get(T.alarm_info(c)[3], 9), _ALARM_ORDER.get(c, 99)))


# ---------------------------------------------------------------------- 2.4 값 표시
def _fmt_pa(x: float) -> str:
    return f"{x:.0f} Pa" if x >= 100.0 else f"{x:.2f} Pa"


def _band(x: float, low: float, normal: float):
    return "bad" if x < low else ("warn" if x < normal else "ok")


def badges(session, plant: dict, heater_C: list[float]) -> list[dict]:
    """2.4: 부품 위에 놓을 값. value 는 엔진 값 그대로, text 는 형식대로, status 는 엔진 기준만 쓴다."""
    f, tool = session.furnace, session.tool
    c = tool.cfg
    out: list[dict] = []
    step_kind = None
    if f.state in ("EXECUTING", "PAUSE"):
        from semifab.furnace.machine import RECIPE_STEPS
        step_kind = RECIPE_STEPS[f.step_index].kind
    dep = step_kind == "deposit"
    for i, v in enumerate(heater_C):
        st = None
        if dep:
            st = "bad" if abs(v - f.zone_target(i)) > 10.0 else "ok"
        out.append({"id": f"T{i + 1}", "part": f"heater.z{i + 1}", "label": f"{i + 1}구역", "value": v,
                    "text": f"{v:.1f} °C", "status": st})
    ps = plant["psig"]
    sih4 = ps["sih4"]
    out.append({"id": "P1", "part": "cabinet.panel", "label": "SiH4 용기압", "value": sih4, "text": f"{sih4:.0f} psig",
                "status": "bad" if sih4 <= c.delivery_psig else ("warn" if sih4 <= c.cylinder_change_psig else "ok")})
    out.append({"id": "P2", "part": "cabinet.panel", "label": "N2 공급압", "value": ps["n2"], "text": f"{ps['n2']:.0f} psig",
                "status": _band(ps["n2"], c.n2_low_psig, c.n2_normal_psig)})
    out.append({"id": "P3", "part": "cabinet.panel", "label": "압축공기압", "value": ps["cda"], "text": f"{ps['cda']:.0f} psig",
                "status": _band(ps["cda"], c.cda_low_psig, c.cda_normal_psig)})
    ppm = plant["ppm"]
    out.append({"id": "G1", "part": "cabinet", "label": "SiH4 검지", "value": ppm, "text": f"{ppm:.1f} ppm",
                "status": "bad" if ppm >= c.gas_trip_ppm else ("warn" if ppm >= c.gas_warn_ppm else "ok")})
    out.append({"id": "U1", "part": "heater.cooling", "label": "냉각수", "value": plant["cooling"],
                "text": f"{plant['cooling']:.1f} L/min", "status": _band(plant["cooling"], c.cooling_low, c.cooling_normal)})
    out.append({"id": "U2", "part": "cabinet", "label": "장비 배기", "value": plant["tool_exhaust"],
                "text": f"{plant['tool_exhaust']:.0f} m³/h",
                "status": _band(plant["tool_exhaust"], c.tool_exhaust_low, c.tool_exhaust_normal)})
    flow, sp = plant["mfc"]["sih4"][0], plant["mfc_set"]
    st = None
    if plant["sih4_valve"] and sp > 0 and plant["mfc_age"] >= 10.0:
        st = "bad" if abs(flow - sp) > 0.1 * sp else "ok"
    out.append({"id": "M1", "part": "injector", "label": "SiH4 유량", "value": flow, "text": f"{flow:.1f} sccm", "status": st})
    out.append({"id": "V1", "part": "vacgauge", "label": "반응관 압력", "value": plant["chamber_Pa"],
                "text": _fmt_pa(plant["chamber_Pa"]), "status": None})
    out.append({"id": "B1", "part": "elevator", "label": "보트 위치", "value": f.boat.pos, "text": f"{f.boat.pos:.0f} mm",
                "status": None})
    return out

#!/usr/bin/env python3
"""4C 판정: docs/phase4c_preregistration.md 4절의 A1–A11, D1, R1 을 그대로 돌린다.

    python tools/phase4c_judge.py --engine bridge            # 로컬 브리지(같은 파이썬을 컴퓨터에서 직접 돌림)
    python tools/phase4c_judge.py --engine pyodide           # 브라우저 안 Pyodide (CDN 이 필요 → CI)
    python tools/phase4c_judge.py --only A1,A2 --engine bridge

판정은 CI 의 Pyodide 결과를 따른다. 브리지 결과는 참고이며, A8(화면 멈춤)과 A11(통신 끊김)은 Pyodide 에서만 뜻이 있다.
실패해도 기준을 바꾸지 않는다. 구현이나 이 스크립트의 버그는 고치고 기록한다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from playwright.sync_api import sync_playwright  # noqa: E402

from semifab.furnace.config import NOTICE  # noqa: E402
from semifab.furnace.machine import RECIPE_STEPS, TABLE  # noqa: E402
from semifab.ui import api, server  # noqa: E402

OUT = Path(os.environ["SEMIFAB_JUDGE_OUT"]).resolve() if os.environ.get("SEMIFAB_JUDGE_OUT") else ROOT / "results" / "phase4c"  # 4D 가 4C 판정을 다시 돌릴 때 4C 기록을 덮지 않게
STATES = ("INIT", "IDLE", "SETUP", "READY", "EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING")
CMDS = ("initialize", "select_recipe", "start", "hold", "resume", "abort", "ack", "reset")
SCREENS = ("main", "transport", "temp", "gas", "cabinet", "utility", "recipe", "alarm", "trend", "result", "monitor", "auth", "analysis")
SIZES = ((1920, 1200), (1366, 768))
ZONES = ("U", "CU", "C", "CL", "L")
MTORR = 101325.0 / 760.0 / 1000.0  # Pa
RUNNING = ("EXECUTING", "PAUSE", "ALARM_HOLD")


def result(failures: list, **detail) -> dict:
    return {"passed": not failures, "failures": failures[:30], "n_failures": len(failures), **detail}


# ====================================================================== 브라우저 도구
class Rig:
    def __init__(self, engine: str):
        self.engine = engine
        self.srv = server.serve(0)
        self.base = f"http://127.0.0.1:{self.srv.server_port}"
        self.pw = sync_playwright().start()
        exe = os.environ.get("SEMIFAB_CHROME") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
        kw = {"args": ["--no-sandbox"]}
        if exe:
            kw["executable_path"] = exe
        self.browser = self.pw.chromium.launch(**kw)
        self.pages = []

    def page(self, size=SIZES[0], query: str = "scene=0"):
        """query: 5F 부터 기본 화면이 입체 장면이라, 표 화면에서 시작하는 시험들은 scene=0 을 쓴다(열기 부분만의 변경, 기준 불변).
        기본 화면을 보는 5F 판정은 query="" 로 연다."""
        if self.engine == "bridge":
            api.call("engine", "reset")
            api.call("deposit", "reset")
        ctx = self.browser.new_context(viewport={"width": size[0], "height": size[1]}, accept_downloads=True)
        pg = ctx.new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.console_log = []
        pg.on("console", lambda m: pg.console_log.append(f"{m.type}: {m.text}"[:900]))
        pg.on("requestfailed", lambda r: pg.console_log.append(f"요청 실패: {r.url} {r.failure}"[:300]))
        # 5K 부터 앱의 기본이 정밀 엔진이라, 기본 장비 모형을 판정한 앞 단계 시험들은 plant=lumped 로 연다(여는 방법만의 변경, 기준 불변)
        plant = "" if "plant=" in query else "plant=lumped"
        qs = [q for q in (("engine=bridge" if self.engine == "bridge" else ""), query, plant) if q]
        pg.goto(f"{self.base}/web/index.html" + ("?" + "&".join(qs) if qs else ""))
        # 시작하지 못했다는 화면이 뜨면 10분을 기다리지 않고 바로 원인을 적는다
        try:
            pg.wait_for_function("window.__test && (window.__test.ready || (document.querySelector('h1') && document.querySelector('h1').textContent.includes('시작하지')))", timeout=300_000)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("5분 안에 화면이 준비되지 않음: " + pg.inner_text("#screen")[:300] + " | 콘솔 " + " / ".join(pg.console_log[-8:]) + " | 오류 " + " / ".join(pg.errors[-3:])) from exc
        if not pg.evaluate("window.__test.ready"):
            raise RuntimeError("화면이 시작하지 못함: " + pg.inner_text("#screen")[:1500] + " | 콘솔 " + " / ".join(pg.console_log[-8:]) + " | 오류 " + " / ".join(pg.errors[-3:]))
        pg.evaluate("__test.setManual(true)")
        self.pages.append(pg)
        return pg

    def close_page(self, pg):
        try:
            pg.context.close()
        except Exception:
            pass

    def close(self):
        self.browser.close()
        self.pw.stop()
        self.srv.shutdown()


def test_op(pg, op, **kw):
    return pg.evaluate("a => __test.call('engine','test',a)", {"op": op, **kw})


def refresh(pg):
    pg.evaluate("__test.refresh()")


def goto_state(pg, state, screen="main"):
    test_op(pg, "goto", state=state)
    pg.evaluate(f"__test.go('{screen}')")
    return pg.evaluate("__test.state().header.state_code")


def act(pg, control, arg=None):
    return pg.evaluate("([c, a]) => __test.act(c, a)", [control, arg])


def internals(pg):
    return pg.evaluate("__test.internals()")


def st(pg):
    return pg.evaluate("__test.state()")


def advance(pg, n=1, stop_at=None):
    return pg.evaluate("([n, s]) => __test.advance(n, s)", [n, stop_at])


def run_until(pg, pred, limit_ticks=40000, chunk=40):
    """파이썬 조건(internals 를 받음)이 참이 될 때까지 진행."""
    done = 0
    while done < limit_ticks:
        if pred(internals(pg)):
            return True
        advance(pg, chunk)
        done += chunk
    return pred(internals(pg))


def click(pg, control, arg=None):
    """화면의 실제 버튼을 누른다(권한이 없거나 비활성이면 False)."""
    sel = f'button[data-control="{control}"]'
    if arg is not None:
        sel += "[data-arg='" + json.dumps(arg, ensure_ascii=False, separators=(',', ':')) + "']"
    loc = pg.locator(sel)
    ok = loc.count() > 0 and loc.first.is_enabled()
    if ok:
        loc.first.click()
        pg.evaluate("__test.refresh()")
    return ok


def dialog_lines(pg):
    if pg.locator("#dialog").is_hidden():
        return None
    return pg.locator("#dialog .li").all_inner_texts()


def close_dialog(pg):
    if pg.locator("#dialog").is_visible():
        pg.click("#dlg-ok")


def dom_values(pg):
    return dict(pg.evaluate("() => [...document.querySelectorAll('span[data-id], td[data-id]')].map(e => [e.dataset.id, e.textContent.trim()])"))


def dom_inputs(pg):
    return dict(pg.evaluate("() => [...document.querySelectorAll('input[data-id]')].map(e => [e.dataset.id, e.value])"))


# ====================================================================== A1 버튼 64조합
def a1(rig) -> dict:
    fails, checks, clicks = [], 0, 0
    pg = rig.page()
    for state in STATES:
        got = goto_state(pg, "READY_LOADED" if state == "READY" else state)
        if got != state:
            fails.append(f"{state}: 상태에 못 닿음({got})")
            continue
        for cmd in CMDS:
            btn = pg.locator(f'#cmdbar button[data-control="cmd.{cmd}"]')
            expect = (state, cmd) in TABLE
            checks += 1
            if btn.count() != 1 or btn.is_enabled() != expect:
                fails.append(f"{state}/{cmd}: 활성 {btn.is_enabled() if btn.count() else None} (기대 {expect})")
        # 비활성 버튼을 눌러도 장비 로그에 변화 0
        before = internals(pg)["log_len"]
        for cmd in CMDS:
            if (state, cmd) not in TABLE:
                pg.locator(f'#cmdbar button[data-control="cmd.{cmd}"]').click(force=True, timeout=2000)
                clicks += 1
        pg.evaluate("__test.refresh()")
        if internals(pg)["log_len"] != before or dialog_lines(pg) is not None:
            fails.append(f"{state}: 비활성 버튼을 눌렀는데 장비 로그가 바뀜")
    # 활성 버튼: 명령이 장비에 닿는다(로그가 늘거나 사유 창)
    for state in STATES:
        for cmd in CMDS:
            if (state, cmd) not in TABLE:
                continue
            goto_state(pg, "READY_LOADED" if state == "READY" else state)
            before = internals(pg)["log_len"]
            pg.locator(f'#cmdbar button[data-control="cmd.{cmd}"]').click()
            pg.evaluate("__test.refresh()")
            reached = internals(pg)["log_len"] > before or dialog_lines(pg) is not None
            clicks += 1
            if not reached:
                fails.append(f"{state}/{cmd}: 활성 버튼을 눌렀는데 장비에 닿지 않음")
            close_dialog(pg)
    rig.close_page(pg)
    return result(fails, combinations=checks, clicks=clicks)


# ====================================================================== A2 사유 창
def a2(rig) -> dict:
    fails, n = [], 0
    pg = rig.page()
    for i in range(18):
        test_op(pg, "violate", index=i)
        pg.evaluate("__test.go('main')")
        expect = internals(pg)["start_refusals"]
        btn = pg.locator('#cmdbar button[data-control="cmd.start"]')
        if not btn.is_enabled():
            fails.append(f"#{i}: 시작 버튼이 비활성")
            continue
        btn.click()
        pg.evaluate("__test.refresh()")
        lines = dialog_lines(pg)
        n += 1
        if not expect:
            fails.append(f"#{i}: 장비가 거부 사유를 안 냄")
        elif lines is None:
            fails.append(f"#{i}: 사유 창이 안 뜸")
        elif sorted(lines) != sorted(expect):
            fails.append(f"#{i}: 사유 창 {lines} ≠ 장비 {expect}")
        close_dialog(pg)
    rig.close_page(pg)
    return result(fails, cases=n)


# ====================================================================== A3 화면 숫자 = 내부 값
def hms(t):
    s = int(t + 1e-9)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def expected_values(I: dict) -> dict:
    """내부 값 → 화면 글자. 화면 코드와 따로 쓴 서식표."""
    e = {}
    run = I["state"] in RUNNING
    sp = I["setpoints"]
    p_mt = I["pressure_Pa"] / MTORR
    e["main.clock"] = hms(I["t"])
    e["main.step.index"] = f"{I['step_index'] + 1}/{len(RECIPE_STEPS)}" if run and I["step_index"] is not None else "—"
    e["main.step.elapsed"] = f"{I['step_time']:.0f}" if run else "—"
    step = next((s for s in RECIPE_STEPS if s.name == I["step"]), None)
    if run and step is not None:
        lim = I["recipe"]["dep_time_s"] if step.kind == "deposit" else step.seconds
        e["main.step.limit"] = f"{lim:.0f}" if (step.kind == "deposit" or step.seconds) else "—"
    elif not run and I["state"] != "ABORTING":
        e["main.step.limit"] = "—"
    else:
        e["main.step.limit"] = None  # 중단 단계(AB0–AB5)는 서식표에 따로 안 적음 → 비교하지 않고 건수만 센다
    for i, z in enumerate(ZONES):
        pv = I["profile"][i]
        e[f"main.zone.{z}.temp"] = "—" if pv is None else f"{pv:.1f}"
        e[f"main.zone.{z}.set"] = f"{sp['zones'][i]:.1f}"
        sv = I["spike"][i]
        e[f"temp.{z}.spike"] = "—" if sv is None else f"{sv:.1f}"
        e[f"temp.{z}.profile"] = "—" if pv is None else f"{pv:.1f}"
        e[f"temp.{z}.set"] = f"{sp['zones'][i]:.1f}"
        e[f"temp.{z}.power"] = f"{I['power'][i]:.0f}"
        K = 273.15
        e[f"analysis.{z}.element"] = f"{I['thermal']['E'][i] - K:.1f}"
        e[f"analysis.{z}.tube"] = f"{I['thermal']['T'][i] - K:.1f}"
        e[f"analysis.{z}.wafer"] = f"{I['thermal']['W'][i] - K:.1f}"
    e["main.sih4.flow"] = f"{I['flow_sih4']:.1f}"
    e["main.sih4.set"] = f"{sp['sih4']:.1f}"
    e["main.n2.flow"] = f"{I['flow_n2']:.0f}"
    e["main.n2.set"] = f"{sp['n2']:.0f}"
    e["main.pressure"] = f"{p_mt:.1f}"
    e["main.pressure.set"] = "—" if sp["pressure"] is None else f"{sp['pressure']:.1f}"
    e["main.boat.pos"] = f"{I['boat_pos']:.0f}"
    e["gas.pressure"] = f"{p_mt:.1f}"
    e["gas.throttle"] = f"{I['throttle'] * 100:.0f}"
    e["gas.sih4.flow"] = f"{I['flow_sih4']:.1f}"
    e["gas.n2.flow"] = f"{I['flow_n2']:.0f}"
    e["gas.leak"] = "—" if I["leak_rate"] is None else f"{I['leak_rate']:.1f}"
    c = I["cabinet"]
    e["cabinet.mass"] = f"{c['mass']:.3f}"
    e["cabinet.pressure"] = f"{c['psig']:.0f}"
    e["cabinet.ppm"] = f"{c['ppm']:.1f}"
    e["utility.cooling"] = f"{c['cooling']:.1f}"
    e["utility.exhaust"] = f"{c['exhaust']:.0f}"
    e["utility.n2"] = f"{c['n2']:.1f}"
    e["utility.cda"] = f"{c['cda']:.1f}"
    e["utility.ppm"] = f"{c['ppm']:.1f}"
    e["transport.robot.moves"] = str(I["robot"]["moves"])
    e["transport.robot.time"] = f"{I['robot']['time']:.0f}"
    e["transport.boat.count"] = str(I["boat_count"])
    for cid, car in I["carriers"].items():
        e[f"transport.carrier.{cid}.count"] = str(car["count"])
    r = I["recipe"]
    e["recipe.applied.sih4"] = f"{r['sih4_sccm']:g}"
    e["recipe.applied.temp"] = f"{r['temperature_C']:g}"
    e["recipe.applied.pressure"] = f"{r['pressure_mTorr']:g}"
    e["recipe.applied.time"] = f"{r['dep_time_s']:g}"
    e["trend.points"] = str(I["history_len"])
    return e


TEXT_IDS = {"main.step", "transport.robot.move", "cabinet.locks", "main.recipe"}


def check_screens(pg, screens, where, fails, counters, skip_prefix=("result.", "analysis.dep.")):
    I = internals(pg)
    exp = expected_values(I)
    for sc in screens:
        pg.evaluate(f"__test.go('{sc}')")
        I = internals(pg)  # go() 가 장비를 진행시키지 않으므로 같은 값이지만 안전하게 다시 읽는다
        exp = expected_values(I)
        for k, v in dom_values(pg).items():
            if k.startswith(skip_prefix):
                continue
            if not re.search(r"\d", v) or k in TEXT_IDS:  # 숫자가 아닌 글자 값(열림·닫힘, 이름 등)
                counters["text_values"] = counters.get("text_values", 0) + 1
                continue
            counters["seen"] += 1
            if k not in exp:
                if not re.fullmatch(r"(alarm\.snap\..*)", k):
                    fails.append(f"{where} {sc}: 서식표에 없는 숫자 {k}={v}")
                continue
            if exp[k] is None:
                counters["skipped"] = counters.get("skipped", 0) + 1
                continue
            counters["compared"] += 1
            if v != exp[k]:
                counters["mismatch"] += 1
                fails.append(f"{where} {sc} {k}: 화면 {v!r} ≠ 내부 {exp[k]!r}")
        if sc == "recipe":
            d = I["draft"]
            for key in ("sih4_sccm", "temperature_C", "pressure_mTorr", "dep_time_s"):
                got = dom_inputs(pg).get(f"recipe.{key}")
                counters["compared"] += 1
                if got != f"{d[key]:g}":
                    counters["mismatch"] += 1
                    fails.append(f"{where} recipe.{key}: {got} ≠ {d[key]:g}")


def a3(rig) -> dict:
    fails, counters = [], {"seen": 0, "compared": 0, "mismatch": 0}
    pg = rig.page()
    test_op(pg, "set_level", level=3)
    test_op(pg, "goto", state="READY_LOADED")
    pg.evaluate("__test.go('main')")
    act(pg, "analysis.toggle")
    act(pg, "sim.autoack")
    pg.evaluate("__test.setSpeed(60)")
    check_screens(pg, [s for s in SCREENS if s not in ("result", "monitor")], "t=0", fails, counters)
    assert click_cmd(pg, "start")
    t0 = internals(pg)["t"]
    stops = 0
    t = t0
    while stops < 120:
        t = (int(t // 300) + 1) * 300.0
        pg.evaluate("t => __test.runTo(t)", t)
        check_screens(pg, [s for s in SCREENS if s not in ("result", "monitor")], f"t={t:.0f}", fails, counters)
        stops += 1
        if internals(pg)["state"] == "IDLE":
            break
    rig.close_page(pg)
    return result(fails, stops=stops, **counters)


def click_cmd(pg, cmd):
    loc = pg.locator(f'#cmdbar button[data-control="cmd.{cmd}"]')
    if loc.count() and loc.is_enabled():
        loc.click()
        pg.evaluate("__test.refresh()")
        return True
    return False


# ====================================================================== A4 고장 표시
# (이름, 주입 방법, 어디서 주입하나)  4A 의 G1–G10 과 3단계 F1–F9
FAULTS = (
    ("G1", "cab_exhaust", "exec"), ("G2", "gas_ppm", "exec"), ("G3", "line_break", "exec"), ("G4", "cooling", "exec"),
    ("G5", "n2_psig", "exec"), ("G6", "cda_psig", "exec"), ("G7", "emo", "exec"), ("G8", "defect:cross", "moves3"),
    ("G9", "defect:double", "moves3"), ("G10", "robot_fault", "moves3"),
    ("F1", "tc_break", "dep"), ("F2", "heater_open", "dep"), ("F3", "heater_stuck_on", "dep"), ("F4", "mfc_stuck", "dep"),
    ("F5", "throttle_stuck", "dep"), ("F6", "pump_stop", "dep"), ("F7", "exhaust_fail", "dep"), ("F8", "leak", "exec"),
    ("F9", "power_fail", "dep"),
)
REAL_LIMIT_S = 1.0


def reach(pg, where):
    test_op(pg, "goto", state="EXECUTING")
    pg.evaluate("__test.go('alarm')")
    if where == "moves3":
        assert run_until(pg, lambda i: i["robot"]["moves"] >= 3, 4000, 2)
    elif where == "dep":
        assert run_until(pg, lambda i: i["step"] == "S14_DEPOSIT" and i["step_time"] >= 300.0, 40000, 200)


def inject(pg, how):
    if how.startswith("defect:"):
        return act(pg, "sim.defect", {"id": "제품3", "slot": 12, "what": how.split(":")[1]})
    return act(pg, "sim.inject", how)


def a4(rig, run_1x=True) -> dict:
    fails, cases = [], {}
    pg = rig.page()
    for name, how, where in FAULTS:
        row = {}
        for speed in (60, 1):
            reach(pg, where)
            pg.evaluate("__test.refresh()")
            pg.evaluate(f"__test.setSpeed({speed})")
            if speed == 1:
                if "alarm_sim_t" not in row:
                    continue
                # 1배: 60배에서 본 경보 시각 직전까지 빠르게 가서 거기서부터 실제 속도로
                inject(pg, how)
                pg.evaluate("t => __test.runTo(t)", row["alarm_sim_t"] - 3.0)
            pg.evaluate("__test.clearAlarmRecs()")
            if speed == 60:
                inject(pg, how)
            pg.evaluate("__test.setManual(false)")
            deadline = time.time() + (90 if speed == 60 else 40)
            rec = None
            while time.time() < deadline:
                recs = pg.evaluate("__test.T.alarmRecs")
                red = [r for r in recs if r["lamp"] == "red"]
                if red:
                    rec = red[0]
                    break
                time.sleep(0.05)
            pg.evaluate("__test.setManual(true)")
            if rec is None:
                row[f"{speed}x"] = "경보 없음"
                fails.append(f"{name} {speed}배: 신호등 빨강과 경보 목록 항목이 안 나옴")
                continue
            lat = (rec["shown"] - rec["start"]) / 1000.0
            if speed == 60:
                row["alarm_sim_t"] = rec["simT"]
            # 한국어 원인과 조치
            codes = pg.evaluate("[...document.querySelectorAll('section[data-id=\"alarm.active\"] tbody tr')].map(tr => [...tr.children].map(td => td.textContent))")
            mine = [c for c in codes if c[0] == rec["code"]]
            ko = bool(mine) and bool(re.search(r"[가-힣]", mine[0][3])) and bool(re.search(r"[가-힣]", mine[0][4]))
            row[f"{speed}x"] = {"code": rec["code"], "latency_s": round(lat, 3), "cause_action_ko": ko}
            if lat > REAL_LIMIT_S:
                fails.append(f"{name} {speed}배: 표시까지 {lat:.2f} s > {REAL_LIMIT_S} s")
            if not ko:
                fails.append(f"{name} {speed}배: 한국어 원인·조치 없음 {mine}")
        cases[name] = row
    rig.close_page(pg)
    return result(fails, cases=cases)


# ====================================================================== A5 항상 보임
CONF_RE = re.compile(r"\[(검증된 물리식|문헌 외삽|미규명 가설)\]")


def conf_gaps(pg, screen):
    """결과·분석 창에서 확신도가 없는 값."""
    return pg.evaluate(
        """(screen) => {
          const gaps = [];
          document.querySelectorAll('#screen .kv .l').forEach((l) => {
            const v = l.nextElementSibling;
            if (!v.querySelector('[data-conf]')) gaps.push(l.textContent);
          });
          document.querySelectorAll('#screen section[data-id]').forEach((s) => {
            if (s.querySelector('svg') && !s.querySelector('h3 [data-conf]')) gaps.push('그래프 ' + s.dataset.id);
          });
          document.querySelectorAll('#screen table').forEach((t) => {
            const heads = [...t.querySelectorAll('th')].map((h) => h.textContent);
            if (!heads.includes('확신도')) gaps.push('표 ' + (t.closest('section').dataset.id || ''));
          });
          return gaps;
        }""", screen)


def a5_hold(rig) -> tuple[list, dict]:
    fails, detail = [], {}
    pg = rig.page()
    # 증착 중 일시 정지: SiH4 흐름 → 켜짐
    test_op(pg, "goto", state="EXECUTING")
    run_until(pg, lambda i: i["step"] == "S14_DEPOSIT" and i["step_time"] >= 30.0, 40000, 200)
    pg.evaluate("__test.go('main')")
    click_cmd(pg, "hold")
    advance(pg, 4)
    h = st(pg)["header"]
    I = internals(pg)
    on = pg.locator("#holdflow").is_visible() and "일시 정지 중에도 증착 계속" in pg.locator("#holdflow").inner_text()
    banner = pg.locator('[data-id="main.hold_flow"]').count() == 1
    detail["pause_in_deposit"] = {"state": I["state"], "sih4_sccm": I["flow_sih4"], "top_flag": on, "main_banner": banner}
    if I["state"] != "PAUSE" or I["flow_sih4"] <= 0.0:
        fails.append(f"증착 중 일시 정지 조건이 안 만들어짐 {I['state']} {I['flow_sih4']}")
    elif not (on and banner and h["hold_flow"]):
        fails.append(f"SiH4 가 흐르는데 표시 꺼짐 (위 띠 {on}, 메인 {banner})")
    # 같은 PAUSE 에서 SiH4 가 닫힌 단계 → 꺼짐: 증착 전 단계에서 일시 정지
    test_op(pg, "goto", state="EXECUTING")
    pg.evaluate("__test.go('main')")
    click_cmd(pg, "hold")
    advance(pg, 4)
    I = internals(pg)
    h = st(pg)["header"]
    off = pg.locator("#holdflow").is_hidden() and pg.locator('[data-id="main.hold_flow"]').count() == 0
    detail["pause_before_deposit"] = {"state": I["state"], "sih4_sccm": I["flow_sih4"], "flag_hidden": off}
    if I["state"] != "PAUSE" or I["flow_sih4"] != 0.0:
        fails.append(f"증착 전 일시 정지 조건이 안 만들어짐 {I['state']} {I['flow_sih4']}")
    elif not off or h["hold_flow"]:
        fails.append("SiH4 가 닫혔는데 표시가 남음")
    rig.close_page(pg)
    return fails, detail


# ====================================================================== A6 한국어
UNITS = {"sccm", "mTorr", "Pa", "psig", "ppm", "nm", "mm", "kg", "W", "K", "C", "L", "min", "m", "h", "s"}
CHEM = {"SiH4", "N2", "H2", "Si"}
ABBR = {"FOUP", "EMO", "MFC", "ID", "PID", "SCR", "CSV", "SEMI"}


def latin_words(text):
    text = text.replace("°C", "°")
    return re.findall(r"[A-Za-z][A-Za-z0-9_]*", text)


def allowed(w):
    """허용 목록(prereg 3.5절): 단위, 화학식, 약어, 단계 코드(S01–S22, AB0–AB5), 대문자와 밑줄로 된 경보 코드."""
    return (w in UNITS or w in CHEM or w in ABBR or re.fullmatch(r"S\d\d|AB\d", w) is not None
            or re.fullmatch(r"[A-Z][A-Z0-9]*(_[A-Z0-9]+)+", w) is not None)


def visible_text(pg):
    return pg.evaluate("() => document.body.innerText")


def a6_collect(pg, bag, tag):
    for sc in SCREENS:
        pg.evaluate(f"__test.go('{sc}')")
        for w in latin_words(visible_text(pg)):
            bag.setdefault(w, []).append(f"{tag}/{sc}")


# ====================================================================== A7 레이아웃
LAYOUT_JS = """() => {
  const out = {overflow: [], outside: [], overlap: [], clipped: []};
  const de = document.documentElement;
  if (de.scrollWidth > innerWidth + 1) out.overflow.push('문서 ' + de.scrollWidth + '>' + innerWidth);
  const sc = document.getElementById('screen');
  if (sc.scrollWidth > sc.clientWidth + 1) out.overflow.push('화면 영역 ' + sc.scrollWidth + '>' + sc.clientWidth);
  // 5F 보정 1: 아래 막대(#cmdbar, #nav)가 왼쪽 메뉴(#menu) 안으로 옮겨 감. 좁은 화면에서는 메뉴가 닫힌 서랍이므로 열기 단추(#menu-toggle)를 대신 본다.
  const narrow = innerWidth < 760;
  for (const id of ['top', narrow ? 'menu-toggle' : 'menu']) {
    const r = document.getElementById(id).getBoundingClientRect();
    if (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1) out.outside.push(id + ' ' + [r.left, r.top, r.right, r.bottom].map(Math.round));
  }
  document.querySelectorAll('button').forEach((b) => {
    if (b.offsetParent === null) return;
    if (b.scrollWidth > b.clientWidth + 1) out.clipped.push('버튼 ' + b.textContent);
  });
  // 글자 사각형 겹침: 서로 다른 요소의 글자가 겹치는지
  const rects = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const scr = sc.getBoundingClientRect();
  while (walker.nextNode()) {
    const n = walker.currentNode;
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (el.closest('#dialog[hidden]') || el.closest('[hidden]') || el.closest('svg') || el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    for (const r of range.getClientRects()) {
      if (r.width < 1 || r.height < 1) continue;
      // 화면 영역이 스크롤되어 가려진 부분은 제외
      if (sc.contains(el) && (r.bottom < scr.top || r.top > scr.bottom)) continue;
      rects.push({el, r});
    }
  }
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i], b = rects[j];
    if (a.el === b.el) continue;
    const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
    const h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (w > 1.5 && h > 3) out.overlap.push((a.el.textContent.trim().slice(0, 18)) + ' × ' + (b.el.textContent.trim().slice(0, 18)));
  }
  out.overlap = out.overlap.slice(0, 5);
  return out;
}"""


def shots_dir(size):
    d = OUT / "screens" / f"{size[0]}x{size[1]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ====================================================================== A8 + A10 + A5/A6/A7 (한 번의 긴 런)
def full_run(rig, speed=60, limit_real_s=1500) -> dict:
    """기본 레시피를 배속으로 끝까지 돌린다(자동 진행). A8(멈춤), A10(두께), 속도 보고, 이어서 A5·A6·A7 의 화면 검사를 한다."""
    out = {"a8": None, "a10": None, "report": {}, "pg": None}
    pg = rig.page(SIZES[0])
    test_op(pg, "set_level", level=3)
    test_op(pg, "goto", state="READY_LOADED")
    pg.evaluate("__test.go('main')")
    act(pg, "analysis.toggle")
    act(pg, "sim.autoack")
    pg.evaluate(f"__test.setSpeed({speed})")
    assert click_cmd(pg, "start")
    pg.evaluate("__test.resetBlock()")
    pg.evaluate("__test.setManual(false)")
    t_start = time.time()
    t_sim0 = st(pg)["header"]["sim_t"]
    progress_samples = []
    done = False
    while time.time() - t_start < limit_real_s:
        time.sleep(1.0)
        h = st(pg)["header"]
        if h["state_code"] == "IDLE" and h["sim_t"] - t_sim0 > 100:
            done = True
            break
    real = time.time() - t_start
    sim = st(pg)["header"]["sim_t"] - t_sim0
    block = pg.evaluate("[__test.T.maxBlock, Math.max(0, ...__test.T.longTasks, 0)]")
    stats = pg.evaluate("__test.stats")
    out["report"] = {"run_finished": done, "real_s": round(real, 1), "sim_s": round(sim, 1), "ticks_per_real_s": round(sim / 0.5 / max(real, 1e-9), 1),
                     "max_block_ms": round(block[0], 1), "max_longtask_ms": round(block[1], 1), "py_init_s": stats["pyInit"],
                     "advance_latency_max_ms": round(stats["maxLatency"], 1), "page_errors": pg.errors[:3]}
    out["a8"] = result([] if done and block[0] <= 200.0 else [f"{'런 미완료 ' if not done else ''}최대 막힘 {block[0]:.0f} ms (기준 ≤ 200)"],
                       max_block_ms=round(block[0], 1), longtask_ms=round(block[1], 1), real_s=round(real, 1), sim_s=round(sim, 1))
    # ---- A10: 두께 연결
    fails = []
    pg.evaluate("__test.go('result')")
    mid = pg.evaluate("__test.depStatus()")
    t0 = time.time()
    seen_progress = []
    while time.time() - t0 < limit_real_s:
        s = pg.evaluate("__test.depStatus()")
        txt = dom_values(pg).get("result.progress", "")
        if txt.startswith("계산 중"):
            seen_progress.append(txt)
        if s["total"] > 0 and s["done"] >= s["total"]:
            break
        time.sleep(1.0)
    pg.evaluate("__test.go('result')")
    time.sleep(1.5)
    vals = dom_values(pg)
    out["report"]["deposit_total_s_after_run"] = round(time.time() - t0, 1)
    out["report"]["deposit_total_s_worker"] = round(pg.evaluate("__test.stats.depSeconds"), 1)
    stored = json.loads((ROOT / "results" / "phase4b" / "default_run.json").read_text(encoding="utf-8"))
    ref = stored["thickness_nm"]
    worst = 0.0
    for i, r in enumerate(ref, 1):
        got = vals.get(f"result.slot.{i}")
        if got is None:
            fails.append(f"슬롯 {i}: 화면에 값 없음")
            continue
        worst = max(worst, abs(float(got) - r) / abs(r))
    if worst > 1e-6:
        fails.append(f"슬롯별 두께 상대 차 최대 {worst:.3e} > 1e-6")
    if vals.get("result.progress") != "완료":
        fails.append(f"끝난 뒤 상태 {vals.get('result.progress')!r}")
    if vals.get("result.confidence") != stored["confidence"]:
        fails.append(f"확신도 {vals.get('result.confidence')!r} ≠ 저장값 {stored['confidence']!r}")
    if not seen_progress and mid["total"] > 0 and mid["done"] < mid["total"]:
        fails.append("계산 중 표시가 한 번도 안 보임")
    bad_fmt = [t for t in seen_progress if not re.fullmatch(r"계산 중 \d+/\d+", t)]
    if bad_fmt:
        fails.append(f"계산 중 표시 형식 {bad_fmt[:2]}")
    # ---- 참고(판정 아님): 같은 런을 CPython 으로 직접 계산한 값과 화면 값 비교 (원래 기준은 위 결과 그대로)
    ref_same, native_vs_stored = native_reference(stored)
    worst_same = 0.0
    for i, r in enumerate(ref_same, 1):
        got = vals.get(f"result.slot.{i}")
        worst_same = max(worst_same, abs(float(got) - r) / abs(r)) if got is not None else 1.0
    out["a10"] = result(fails, worst_rel_diff=worst, progress_samples=seen_progress[:3] + seen_progress[-2:],
                        confidence_shown=vals.get("result.confidence"), mean_nm=vals.get("result.mean"),
                        after_fix_not_counted={"설명": "같은 런(장비 반송 포함)을 CPython 으로 직접 계산한 두께와 화면 값의 최대 상대 차", "worst_rel_diff_vs_same_run_cpython": worst_same,
                                               "same_run_vs_4B_stored_worst_rel_diff": native_vs_stored})
    out["pg"] = pg
    return out


def native_reference(stored: dict) -> tuple[list, float]:
    """브라우저 없이 같은 조작(표준 적재, 확인 자동, 시작)으로 런을 돌려 4B 계산기로 직접 두께를 계산한다."""
    from semifab import deposition as dp
    from semifab.ui import testing
    from semifab.ui.session import Session

    s = Session()
    testing.goto(s, "READY_LOADED")
    s.act("sim.autoack")
    assert s.act("cmd.start")["ok"]
    while s.furnace.state != "IDLE":
        s.advance(200)
    thick = s.recorder.result(dp.Calculator())["thickness_nm"]
    diff = max(abs(a - b) / abs(b) for a, b in zip(thick, stored["thickness_nm"]))
    return thick, diff


def screens_pass(rig, pg, a8_info) -> tuple[dict, dict, dict, dict]:
    """끝난 런의 화면에서 A5(확신도·문구)·A6·A7 을 두 해상도로 검사하고 스크린샷을 저장."""
    f5, f6, f7 = [], [], []
    bag: dict = {}
    notes7 = {}
    for size in SIZES:
        pg.set_viewport_size({"width": size[0], "height": size[1]})
        shots = shots_dir(size)
        for sc in SCREENS:
            pg.evaluate(f"__test.go('{sc}')")
            time.sleep(0.5 if sc in ("result", "monitor", "analysis") else 0.2)
            notice = pg.locator("#notice")
            # A5: 조건부 완료 문구 전문이 보임
            if not (notice.is_visible() and notice.inner_text().strip() == NOTICE):
                f5.append(f"{size[0]}x{size[1]} {sc}: 문구가 없거나 다름")
            else:
                box = notice.bounding_box()
                if box["y"] < 0 or box["x"] < 0 or box["x"] + box["width"] > size[0] + 1 or notice.evaluate("e => e.scrollWidth > e.clientWidth + 1"):
                    f5.append(f"{size[0]}x{size[1]} {sc}: 문구가 잘림")
            if sc in ("result", "monitor", "analysis"):
                gaps = conf_gaps(pg, sc)
                if gaps:
                    f5.append(f"{size[0]}x{size[1]} {sc}: 확신도 없는 값 {gaps[:4]}")
                if not CONF_RE.search(visible_text(pg)):
                    f5.append(f"{sc}: 확신도 라벨 자체가 없음")
            # A7
            lay = pg.evaluate(LAYOUT_JS)
            for kind, items in lay.items():
                if items:
                    f7.append(f"{size[0]}x{size[1]} {sc}: {kind} {items[:3]}")
            # A6
            for w in latin_words(visible_text(pg)):
                bag.setdefault(w, []).append(f"{size[0]}x{size[1]}/{sc}")
            pg.screenshot(path=str(shots / f"{sc}.jpg"), type="jpeg", quality=80)
        # 시뮬레이터 조작 열기(글자 검사)
        pg.click("#sim-toggle")
        for w in latin_words(visible_text(pg)):
            bag.setdefault(w, []).append(f"{size[0]}x{size[1]}/시뮬레이터 조작")
        pg.click("#sim-toggle")
    bad = {w: v[:2] for w, v in bag.items() if not allowed(w)}
    if bad:
        f6.append(f"허용 목록 밖 라틴 단어: {bad}")
    return result(f5), result(f6, words_seen=sorted(bag)), result(f7), {}


def speed_report(rig, seconds=6.0) -> dict:
    """보고만: 배속별 실제 틱 속도(초당 틱, 목표는 배속 × 2)."""
    out = {}
    pg = rig.page()
    test_op(pg, "goto", state="READY_LOADED")
    act(pg, "sim.autoack")
    click_cmd(pg, "start")
    for sp in (1, 10, 60, 600):
        pg.evaluate(f"__test.setSpeed({sp})")
        t0 = st(pg)["header"]["sim_t"]
        w0 = time.time()
        pg.evaluate("__test.setManual(false)")
        time.sleep(seconds)
        pg.evaluate("__test.setManual(true)")
        pg.evaluate("__test.refresh()")
        t1 = st(pg)["header"]["sim_t"]
        out[f"{sp}x"] = {"ticks_per_real_s": round((t1 - t0) / 0.5 / (time.time() - w0), 1), "target": sp * 2}
    rig.close_page(pg)
    return out


# ====================================================================== A9 조작 → 내부
LEVEL_NEEDED = {"cmd": 1, "foup": 1, "robot": 1, "wafers": 1, "cab": 1, "emo": 1}


def needed(control):
    if control == "recipe.edit":
        return 2
    if control == "analysis.toggle":
        return 3
    return LEVEL_NEEDED.get(control.split(".")[0], 0)


def a9(rig) -> dict:
    fails, checked = [], []
    pg = rig.page()

    def expect(label, cond):
        checked.append(label)
        if not cond:
            fails.append(label)

    # ---- 가스 캐비닛
    pg.evaluate("__test.go('cabinet')")
    click(pg, "cab.open_door"); expect("문 열기", internals(pg)["cab"]["door"] is True)
    click(pg, "cab.close_door"); expect("문 닫기", internals(pg)["cab"]["door"] is False)
    click(pg, "cab.open_cylinder"); expect("용기 밸브 열기", internals(pg)["cab"]["cyl"] is True)
    click(pg, "cab.open_av"); expect("공압 밸브 열기", internals(pg)["cab"]["av"] is True)
    click(pg, "cab.close_av"); expect("공압 밸브 닫기", internals(pg)["cab"]["av"] is False)
    click(pg, "cab.close_cylinder"); expect("용기 밸브 닫기", internals(pg)["cab"]["cyl"] is False)
    # 차단 복귀: 검지 이상으로 잠금 → 원인 제거 → 복귀
    click(pg, "cab.open_cylinder"); click(pg, "cab.open_av")
    act(pg, "sim.inject", "gas_ppm"); advance(pg, 8)
    expect("검지 이상으로 차단됨", internals(pg)["cab"]["av"] is False and bool(internals(pg)["cab"]["locks"]))
    act(pg, "sim.clear", "gas_ppm"); advance(pg, 4)
    click(pg, "cab.reset"); expect("차단 복귀", internals(pg)["cab"]["locks"] == [])
    # ---- EMO
    pg.evaluate("__test.go('utility')")
    click(pg, "emo.press"); expect("EMO 누르기", internals(pg)["emo"] is True)
    click(pg, "emo.release"); expect("EMO 풀기", internals(pg)["emo"] is False)
    # ---- FOUP
    pg.evaluate("__test.go('transport')")
    before = set(internals(pg)["foup_ids"])
    click(pg, "foup.place", {"kind": "product"})
    ids = set(internals(pg)["foup_ids"]) - before
    expect("FOUP 올리기", len(ids) == 1)
    cid = next(iter(ids), None)
    advance(pg, 1)
    pg.evaluate("__test.refresh()")
    if cid:
        run_until(pg, lambda i: i["carriers"][cid]["state"] in ("STOCK", "DOCKED", "OPEN"), 3000, 20)
        pg.evaluate("__test.refresh()")
        expect("FOUP 반출 요청 버튼", click(pg, "foup.eject", cid))
        run_until(pg, lambda i: i["carriers"][cid]["state"] == "PORT", 6000, 20)
        pg.evaluate("__test.refresh()")
        expect("반출 뒤 포트에 도착", internals(pg)["carriers"][cid]["state"] == "PORT")
        click(pg, "foup.take", cid); expect("FOUP 내리기", internals(pg)["carriers"][cid]["state"] == "AWAY")
    # ---- 이송기 복구 / 웨이퍼 회수
    test_op(pg, "goto", state="EXECUTING")
    pg.evaluate("__test.go('transport')")
    run_until(pg, lambda i: i["robot"]["moves"] >= 2, 4000, 2)
    act(pg, "sim.inject", "robot_fault")
    advance(pg, 2)
    expect("이송기 이상이 만들어짐", internals(pg)["robot"]["state"] == "FAULT")
    act(pg, "sim.clear", "robot_fault")
    pg.evaluate("__test.refresh()")
    click(pg, "robot.recover"); expect("이송기 복구", internals(pg)["robot"]["state"] != "FAULT")
    test_op(pg, "goto", state="EXECUTING")
    pg.evaluate("__test.go('transport')")
    run_until(pg, lambda i: i["boat_count"] >= 120, 40000, 20)
    click_cmd(pg, "abort")
    run_until(pg, lambda i: i["step"] == "AB4_READY", 40000, 20)
    click_cmd(pg, "ack")
    run_until(pg, lambda i: i["state"] == "IDLE", 40000, 20)
    pg.evaluate("__test.refresh()")
    I = internals(pg)
    expect("웨이퍼 회수 조건(중단 뒤 대기, 보트에 웨이퍼)이 만들어짐", I["state"] == "IDLE" and I["boat_count"] > 0)
    ok = click(pg, "wafers.recover")
    expect("웨이퍼 회수 버튼 활성", ok)
    advance(pg, 4)
    expect("웨이퍼 회수 시작", internals(pg)["recovering"] is True)
    # ---- 레시피 편집·확인 (편집자)
    test_op(pg, "set_level", level=2)
    test_op(pg, "goto", state="IDLE", screen="recipe")
    test_op(pg, "set_level", level=2)
    pg.evaluate("__test.go('recipe')")
    inp = pg.locator('input[data-id="recipe.sih4_sccm"]')
    expect("편집자는 입력칸 활성", inp.is_enabled())
    inp.fill("130")
    inp.press("Tab")
    pg.evaluate("__test.refresh()")
    expect("레시피 편집이 내부에 들어감", internals(pg)["draft"]["sih4_sccm"] == 130.0)
    click_cmd(pg, "select_recipe")
    advance(pg, 2)
    expect("레시피 확인(선택) 뒤 장비 레시피 반영", internals(pg)["recipe"]["sih4_sccm"] == 130.0)
    # 범위 밖 → 적용 거부 + 사유
    test_op(pg, "goto", state="IDLE")
    test_op(pg, "set_level", level=2)
    pg.evaluate("__test.go('recipe')")
    pg.locator('input[data-id="recipe.temperature_C"]').fill("900")
    pg.locator('input[data-id="recipe.temperature_C"]').press("Tab")
    pg.evaluate("__test.refresh()")
    before = internals(pg)["recipe"]["temperature_C"]
    click_cmd(pg, "select_recipe")
    expect("범위 밖 레시피 적용 거부(사유 창)", dialog_lines(pg) is not None and internals(pg)["recipe"]["temperature_C"] == before)
    close_dialog(pg)
    # ---- 권한 3단계 × 컨트롤
    controls = [("cmd.reset", None), ("foup.place", {"kind": "dummy"}), ("robot.recover", None), ("wafers.recover", None),
                ("cab.open_door", None), ("emo.press", None), ("recipe.edit", {"field": "sih4_sccm", "value": 120}),
                ("analysis.toggle", None), ("alarm.ack", None), ("trend.var", "pressure"), ("auth.login", 1)]
    n_perm = 0
    for level in (1, 2, 3):
        for control, arg in controls:
            test_op(pg, "goto", state="IDLE")
            test_op(pg, "set_level", level=level)
            if control == "auth.login":
                continue
            r = act(pg, control, arg)
            denied = bool(r.get("dialog")) and r["dialog"]["title"] == "권한 없음"
            n_perm += 1
            if denied != (level < needed(control)):
                fails.append(f"권한 {level}단계 {control}: 거부 {denied} (기대 {level < needed(control)})")
            close_dialog(pg)
    # DOM: 단계별로 입력칸·분석 켜기 버튼 활성 여부
    for level in (1, 2, 3):
        test_op(pg, "goto", state="IDLE")
        test_op(pg, "set_level", level=level)
        pg.evaluate("__test.go('recipe')")
        en = pg.locator('input[data-id="recipe.sih4_sccm"]').is_enabled()
        pg.evaluate("__test.go('analysis')")
        btn = pg.locator('button[data-control="analysis.toggle"]')
        en2 = btn.count() == 1 and btn.is_enabled()
        n_perm += 2
        if en != (level >= 2) or en2 != (level >= 3):
            fails.append(f"권한 {level}단계 화면: 레시피 입력 {en}, 분석 켜기 {en2}")
    # 권한 화면에서 계정 선택이 내부 권한을 바꾼다
    test_op(pg, "set_level", level=1)
    pg.evaluate("__test.go('auth')")
    click(pg, "auth.login", 3); expect("계정 선택(엔지니어)", internals(pg)["level"] == 3)
    # 추이 CSV
    pg.evaluate("__test.go('trend')")
    advance(pg, 60)
    pg.evaluate("__test.refresh()")
    click(pg, "trend.csv")
    dl = pg.evaluate("__test.lastDownload()")
    expect("추이 CSV 내려받기", bool(dl) and dl["text"].count("\n") > 1)
    rig.close_page(pg)
    return result(fails, controls_checked=len(checked), permission_checks=n_perm)


# ====================================================================== A11 통신 끊김
def a11(rig) -> dict:
    fails = []
    pg = rig.page()
    test_op(pg, "goto", state="EXECUTING")
    pg.evaluate("__test.go('main')")
    pg.evaluate("__test.setSpeed(10)")
    pg.evaluate("__test.setManual(false)")
    time.sleep(1.5)
    if pg.locator("#commlost").is_visible():
        fails.append("정상인데 통신 끊김 표시")
    pg.evaluate("__test.stopEngine()")
    t0 = time.time()
    seen_at = None
    while time.time() - t0 < 4.0:
        if pg.locator("#commlost").is_visible():
            seen_at = time.time() - t0
            break
        time.sleep(0.02)
    last = dom_values(pg)
    time.sleep(1.0)
    after = dom_values(pg)
    pg.evaluate("__test.setManual(true)")
    if seen_at is None:
        fails.append("통신을 끊었는데 띠에 안 나옴")
    elif seen_at < 0.9 or seen_at > 1.8:
        fails.append(f"표시 시각 {seen_at:.2f} s (1 s 넘어 나와야 함)")
    if "끊김" not in pg.locator("#st-online").inner_text() or pg.locator("#commlost").inner_text() != "통신 끊김":
        fails.append("띠 글자가 '통신 끊김' 이 아님")
    if last != after:
        fails.append("끊긴 뒤 숫자가 마지막 값에서 바뀜")
    if not last:
        fails.append("마지막 값이 화면에 없음")
    rig.close_page(pg)
    return result(fails, shown_after_s=None if seen_at is None else round(seen_at, 2))


# ====================================================================== D1 결정성
def d1_once(rig) -> str:
    pg = rig.page()
    test_op(pg, "set_level", level=3)
    h = hashlib.sha256()

    def snap():
        for sc in ("main", "transport", "gas", "alarm", "temp", "trend", "cabinet", "utility"):
            pg.evaluate(f"__test.go('{sc}')")
            h.update(pg.evaluate("JSON.stringify([__test.state().header, __test.state().commands, __test.state().view])").encode("utf-8"))

    for kind in ("product", "product", "product", "product", "dummy", "monitor"):
        for _ in range(600):
            r = act(pg, "foup.place", {"kind": kind})
            if r.get("ok"):
                break
            advance(pg, 4)
        advance(pg, 2)
    snap()
    run_until(pg, lambda i: all(c["state"] == "STOCK" for c in i["carriers"].values()), 20000, 20)
    act(pg, "cab.open_cylinder"); act(pg, "cab.open_av")
    act(pg, "cmd.select_recipe"); advance(pg, 2)
    act(pg, "cmd.start")
    for t in (300.0, 900.0, 1500.0):
        pg.evaluate("t => __test.runTo(t)", t)
        snap()
    act(pg, "cmd.hold"); advance(pg, 10); snap()
    act(pg, "cmd.resume"); advance(pg, 10); snap()
    act(pg, "sim.inject", "cooling"); advance(pg, 20); snap()
    act(pg, "alarm.ack"); snap()
    act(pg, "sim.clear", "cooling"); advance(pg, 10); snap()
    act(pg, "cmd.abort"); pg.evaluate("t => __test.runTo(t)", 2400.0); snap()
    rig.close_page(pg)
    return h.hexdigest()


def d1(rig) -> dict:
    a, b = d1_once(rig), d1_once(rig)
    return result([] if a == b else [f"두 번의 화면 모델 열이 다름 {a[:12]} ≠ {b[:12]}"], digest=a[:16])


# ====================================================================== R1 회귀
def r1(rig=None) -> dict:
    fails = []
    files = ["tests/test_furnace.py", "tests/test_furnace_rev2.py", "tests/test_equipment.py", "tests/test_deposition.py"]  # 3, 3b, 4A, 4B
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""))
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *files], cwd=ROOT, capture_output=True, text=True, env=env)
    tail = proc.stdout.strip().splitlines()[-3:]
    if proc.returncode != 0:
        fails.append("pytest 실패: " + " | ".join(tail))
    git = subprocess.run(["git", "status", "--porcelain", "results/phase3", "results/phase3b", "results/phase4a", "results/phase4b"], cwd=ROOT, capture_output=True, text=True)
    changed = [ln for ln in git.stdout.splitlines() if ln.strip()]
    if changed:
        fails.append(f"저장된 판정이 바뀜: {changed[:3]}")
    return result(fails, pytest_tail=tail)


# ====================================================================== 실행
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=("bridge", "pyodide"), default="bridge")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--known-fail", default="", help="이미 기록된 실패(쉼표로 구분). 이것만 실패하면 종료 코드 0(CI 가 빨개지지 않게). 판정 파일의 all_passed 는 그대로 false")
    args = ap.parse_args()
    only = {x.strip().upper() for x in args.only.split(",") if x.strip()}
    want = lambda k: not only or k in only  # noqa: E731
    OUT.mkdir(parents=True, exist_ok=True)
    rig = Rig(args.engine)
    verdict: dict = {"engine": args.engine, "notice": NOTICE, "tests": {}, "report": {}}
    t_all = time.time()

    def run(name, fn):
        if not want(name):
            return
        t0 = time.time()
        print(f"[{name}] ...", flush=True)
        try:
            r = fn()
        except Exception as exc:  # noqa: BLE001
            r = result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"])
        r["seconds"] = round(time.time() - t0, 1)
        verdict["tests"][name] = r
        print(f"[{name}] {'합격' if r['passed'] else '실패'} ({r['seconds']} s) {r['failures'][:3]}", flush=True)

    try:
        run("A1", lambda: a1(rig))
        run("A2", lambda: a2(rig))
        run("A9", lambda: a9(rig))
        run("A11", lambda: a11(rig))
        run("A4", lambda: a4(rig))
        run("A3", lambda: a3(rig))
        run("D1", lambda: d1(rig))
        a5h = {}
        if want("A5"):
            f, d = a5_hold(rig)
            a5h = {"fails": f, "detail": d}
        if any(want(k) for k in ("A8", "A10", "A5", "A6", "A7")):
            t0 = time.time()
            print("[긴 런] 기본 레시피를 60배로 끝까지 ...", flush=True)
            try:
                fr = full_run(rig)
                verdict["report"]["full_run"] = fr["report"]
                for k in ("A8", "A10"):
                    if want(k):
                        verdict["tests"][k] = fr[k.lower()] | {"seconds": round(time.time() - t0, 1)}
                        print(f"[{k}] {'합격' if fr[k.lower()]['passed'] else '실패'} {fr[k.lower()]['failures'][:3]}", flush=True)
                if any(want(k) for k in ("A5", "A6", "A7")):
                    r5, r6, r7, _ = screens_pass(rig, fr["pg"], None)
                    r5["failures"] = a5h.get("fails", []) + r5["failures"]
                    r5["passed"] = not r5["failures"]
                    r5["hold_flow"] = a5h.get("detail")
                    for k, r in (("A5", r5), ("A6", r6), ("A7", r7)):
                        if want(k):
                            verdict["tests"][k] = r
                            print(f"[{k}] {'합격' if r['passed'] else '실패'} {r['failures'][:3]}", flush=True)
                rig.close_page(fr["pg"])
            except Exception as exc:  # noqa: BLE001
                for k in ("A8", "A10", "A5", "A6", "A7"):
                    if want(k) and k not in verdict["tests"]:
                        verdict["tests"][k] = result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"])
        if want("A8"):
            try:
                verdict["report"]["speeds"] = speed_report(rig)
                print("[속도]", verdict["report"]["speeds"], flush=True)
            except Exception as exc:  # noqa: BLE001
                verdict["report"]["speeds"] = f"오류 {exc}"
        run("R1", lambda: r1())
    finally:
        rig.close()
    verdict["seconds"] = round(time.time() - t_all, 1)
    verdict["all_passed"] = all(v["passed"] for v in verdict["tests"].values())
    path = Path(args.out) if args.out else OUT / f"verdict_{args.engine}.json"
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{'전부 합격' if verdict['all_passed'] else '실패 있음'} → {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    known = {x.strip().upper() for x in args.known_fail.split(",") if x.strip()}
    failed = {k.upper() for k, v in verdict["tests"].items() if not v["passed"]}
    verdict["only_known_failures"] = bool(failed) and failed <= known
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if failed and failed <= known:
        print(f"기록된 실패만 있음({', '.join(sorted(failed))}) — 종료 코드 0. 이 실패는 문서에 그대로 남아 있다.")
        return 0
    return 0 if verdict["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

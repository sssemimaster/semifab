"""4C 화면 모델(파이썬 쪽) 시험. 브라우저 없이 돈다. 판정은 tools/phase4c_judge.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from semifab.furnace.machine import ABORT_STEPS, RECIPE_STEPS, STATES, TABLE
from semifab.ui import texts as T
from semifab.ui.session import Session
from semifab.ui import testing

ROOT = Path(__file__).resolve().parents[1]


def test_web_manifest_is_current():
    r = subprocess.run([sys.executable, "tools/make_web_manifest.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_korean_tables_cover_the_engine():
    assert set(T.STATE_KO) == set(STATES)
    assert set(T.CMDS) == {c for _, c in TABLE}
    names = {s.name for s in RECIPE_STEPS} | {s.name for s in ABORT_STEPS}
    assert names <= set(T.STEP_KO), names - set(T.STEP_KO)
    for code, (name, cause, action, sev) in T.ALARMS.items():
        assert all(any("\uac00" <= ch <= "\ud7a3" for ch in text) for text in (name, cause, action)), code


@pytest.mark.parametrize("state", ["INIT", "IDLE", "SETUP", "READY", "EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING"])
def test_every_screen_builds_in_every_state(state):
    s = Session()
    s.level = 3
    assert testing.goto(s, state) == state
    s.act("analysis.toggle")
    for screen, _ in (*T.NAV, ("analysis", "")):
        if screen == "result":
            continue
        v = s.view(screen)
        json.dumps(v)
        assert v["header"]["notice"].startswith("2단계 조건부 완료")


def test_buttons_follow_the_state_table():
    s = Session()
    for state in ("IDLE", "READY", "EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING"):
        s = Session()
        testing.goto(s, state)
        enabled = {c["id"][4:] for c in s.commands() if c["enabled"]}
        assert enabled == {c for (st, c) in TABLE if st == state}, state


def test_permissions():
    s = Session()
    assert s.act("recipe.edit", {"field": "sih4_sccm", "value": 100})["dialog"]["title"] == "권한 없음"
    assert s.act("analysis.toggle")["dialog"]["title"] == "권한 없음"
    s.level = 2
    assert s.act("recipe.edit", {"field": "sih4_sccm", "value": 100})["ok"]
    assert s.act("analysis.toggle")["dialog"]["title"] == "권한 없음"
    s.level = 3
    assert s.act("analysis.toggle")["ok"]


def test_start_refusal_reasons_reach_the_dialog():
    for i in range(len(testing.VIOLATIONS) + len(testing.LOADS)):
        s = Session()
        testing.violate(s, i)
        out = s.act("cmd.start")
        assert not out["ok"] and sorted(out["dialog"]["lines"]) == sorted(s.tool.start_refusals()), i


def test_transport_view_survives_a_robot_fault():
    """판정 중 찾은 버그: 이송기가 이동 중 고장 나면 반송 화면 만들기가 KeyError 로 멈췄다."""
    s = Session()
    testing.goto(s, "EXECUTING")
    while s.tool.robot.moves_started < 2:
        s.advance(2)
    s.act("sim.inject", "robot_fault")
    s.advance(2)
    json.dumps(s.view("transport"))


def test_session_is_deterministic():
    def run():
        s = Session()
        testing.goto(s, "EXECUTING")
        out = []
        for _ in range(5):
            s.advance(200)
            out.append(json.dumps([s.view("main"), s.view("temp")], ensure_ascii=False, sort_keys=True))
        return out

    assert run() == run()


# ------------------------------------------------------------------ 4D
def test_nine_points_axisymmetric_and_interpolated():
    import numpy as np

    from semifab.ui.depositview import NINE_POINTS, nine_points

    r = np.linspace(0.0, 150.0, 31)
    prof = 100.0 - 0.001 * r**2
    v = nine_points(r, prof)
    assert len(v) == len(NINE_POINTS) == 9
    assert v[0] == prof[0]
    assert len({v[1], v[2], v[3], v[4]}) == 1 and len({v[5], v[6], v[7], v[8]}) == 1
    assert abs(v[1] - (100.0 - 0.001 * 75.0**2)) < 1e-2 and v[0] > v[1] > v[5]


def test_monitor_view_without_record_has_conf_and_no_points():
    from semifab.ui.depositview import DepositSession

    blocks = DepositSession().view("monitor")["blocks"]
    assert any(b.get("id") == "monitor.none" for b in blocks)
    assert not any(b.get("type") == "table" for b in blocks)


def test_advance_stops_at_ack_and_trace_is_deterministic():
    from semifab.ui import scenario as SC

    digests = []
    for _ in range(2):
        d = SC.SessionDriver()
        d.login(2)
        assert d.press("cab.open_cylinder") and d.press("cab.open_av") and d.press("cmd.select_recipe")
        SC.load_foups(d)
        assert d.press("cmd.start")
        n = d.until_ack(20000)
        info = d.info()
        assert n < 20000 and info["ack_pending"] and info["state"] == "EXECUTING"
        assert d.press("cmd.ack")
        digests.append((info["trace"], info["t"]))
    assert digests[0] == digests[1]

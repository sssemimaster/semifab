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

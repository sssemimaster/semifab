"""5G-2 안내 규칙(guide.py)의 단위 시험 — 판정 도구와 별개로 CI 의 pytest 에서 돈다."""

from semifab.ui import guide, scenespec as sp, testing, texts as T
from semifab.ui.session import Session


def test_fresh_session_guides_to_recipe():
    s = Session()
    g = guide.next_step(s, sp._ctl_index(s))
    assert (g["kind"], g["control"], g["part"]) == ("do", "cmd.select_recipe", "console")


def test_every_alarm_has_part_and_card():
    assert set(guide.ALARM_PART) == set(T.ALARMS) and len(T.ALARMS) == 28
    ids = {p[0] for p in sp.PARTS}
    assert set(guide.ALARM_PART.values()) <= ids


def test_checklist_matches_start_refusals():
    s = Session()
    testing.ready(s)
    s.tool.inject("cooling", 5.0)
    shown = {c["reason"] for c in guide.checklist(s, sp._ctl_index(s)) if not c["ok"]}
    assert shown == set(s.tool.start_refusals()) and shown


def test_ready_loaded_says_start():
    s = Session()
    testing.ready(s)
    g = guide.next_step(s, sp._ctl_index(s))
    assert (g["kind"], g["control"]) == ("do", "cmd.start")


def test_badges_text_from_value_and_cooling_bands():
    s = Session()
    pl = sp.plant(s)
    temps = [t - 273.15 for t in s.furnace.thermal.T]
    out = {b["id"]: b for b in guide.badges(s, pl, temps)}
    assert out["T1"]["text"] == f"{out['T1']['value']:.1f} °C" and out["T1"]["status"] is None
    lo, nm = s.tool.cfg.cooling_low, s.tool.cfg.cooling_normal
    for v, want in ((lo - 0.001, "bad"), (lo, "warn"), (nm - 0.001, "warn"), (nm, "ok")):
        p2 = dict(pl, cooling=v)
        assert {b["id"]: b["status"] for b in guide.badges(s, p2, temps)}["U1"] == want

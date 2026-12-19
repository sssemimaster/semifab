"""5단계 3D 장면 사양(scenespec) 시험. docs/phase5_preregistration.md F7·F4(수치 쪽)."""
import re

from semifab.ui import api, scenespec

HANGUL = re.compile(r"[가-힣]")


def test_every_dim_has_confidence_and_note():
    for k, v in scenespec.dims().items():
        assert v["conf"] in ("[자료]", "[가정]"), k
        assert v["note"], k
        assert isinstance(v["value"], (int, float)), k


def test_assumed_dims_say_assumed_and_engine_dims_come_from_engine():
    d = scenespec.dims()
    assert d["boat_slots"]["value"] == 120 and d["boat_slots"]["conf"] == "[자료]"
    assert abs(d["wafer_pitch"]["value"] - 6.86) < 1e-9
    assert d["heater_zones"]["value"] == 5
    assert d["frame_h"]["conf"] == "[가정]"


def test_parts_are_korean_and_unique():
    ids = [p[0] for p in scenespec.PARTS]
    assert len(ids) == len(set(ids))
    for i, name, desc, group in scenespec.PARTS:
        for t in (name, desc, group):
            assert HANGUL.search(t), (i, t)


def test_geometry_inequalities():
    d = {k: v["value"] for k, v in scenespec.dims().items()}
    # 웨이퍼 가장자리와 보트 기둥 표면 사이 ≥ 5 mm, 기둥과 내관 안벽 사이 ≥ 5 mm (F4 의 수치 쪽)
    assert d["boat_rod_center_radius"] - d["boat_rod_radius"] - d["wafer_radius"] >= 5.0
    assert d["liner_inner_radius"] - (d["boat_rod_center_radius"] + d["boat_rod_radius"]) >= 5.0
    assert d["tube_inner_radius"] - d["liner_inner_radius"] - d["liner_wall"] >= 1.0
    assert d["heater_inner_radius"] > d["tube_inner_radius"] + d["tube_wall"]
    boat_h = d["boat_slots"] * d["wafer_pitch"]
    # 보트를 올렸을 때 받침과 보트가 외관 높이 안에 들어간다
    assert d["flange_y"] + d["manifold_height"] + d["tube_height"] > d["flange_y"] + d["pedestal_height"] + boat_h + 50.0
    assert d["frame_h"] > d["flange_y"] + d["manifold_height"] + d["tube_height"]
    # 보트를 올렸을 때 맨 위 웨이퍼가 반응관 곧은 부분 안에 5 mm 이상 여유(5B F4 첫 실행 실패 뒤 추가)
    top_wafer = d["flange_y"] + d["pedestal_height"] + 8 + 16 + boat_h
    straight_top = d["flange_y"] + d["manifold_height"] + d["tube_height"] - d["tube_inner_radius"]
    assert straight_top - top_wafer >= 5.0


def test_heater_bucket_monotonic_and_bounded():
    xs = [scenespec.heater_bucket(t) for t in (0, 25, 150, 450, 615, 700, 900)]
    assert xs == sorted(xs) and xs[0] == 0 and xs[-1] == 9


def test_api_scene_spec_matches():
    out = api.call("engine", "scene_spec")
    assert out["banner"] == scenespec.BANNER and out["note"]
    assert len(out["slot_kinds"]) == 120 and out["preview"] is True


def test_scene_state_is_read_only_and_maps_rules():
    from semifab.ui.session import Session

    s = Session()
    before = s.trace.hexdigest()
    a = scenespec.state(s)
    b = scenespec.state(s)
    assert a == b and s.trace.hexdigest() == before  # 읽기만 함
    assert a["boat_pos"] == a["boat_travel"] and a["shutter_closed"] is False  # 처음엔 보트가 올라가 있고 셔터는 열림
    assert a["heater_bucket"] == [scenespec.heater_bucket(t) for t in a["heater_C"]]
    assert a["lamp"] in ("red", "yellow", "green", "blue")
    assert a["limits"]["move_s"] == 36.0 and a["limits"]["stocker"] == 16


def test_part_info_rows_match_4c_view_and_are_read_only():
    """5D-1: 정보 패널 행은 4C 화면 행과 같은 문자열이고, 부르는 것으로 엔진이 바뀌지 않는다."""
    import json
    from semifab.ui import scenespec as sp
    from semifab.ui.session import Session

    s = Session()
    s.act("foup.place", {"kind": "product"})
    before = json.dumps(s.view("main"), sort_keys=True, default=str) + json.dumps(sp.state(s), sort_keys=True)
    seen = {}
    for scr in ("main", "transport", "gas", "cabinet", "utility"):
        for b in s.view(scr)["screen"]["blocks"]:
            for r in b.get("rows", []) if b.get("type") == "kv" else []:
                seen[r["id"]] = r
    for pid in sp.selectable_ids(s):
        info = sp.part_info(s, pid)
        assert info["name"] and info["desc"] and info["banner"] == sp.BANNER
        for r in info["rows"]:
            assert not r.get("missing"), (pid, r["id"])
            if r["id"] in seen:
                assert r["value"] == seen[r["id"]]["value"] and r["unit"] == seen[r["id"]]["unit"], (pid, r["id"])
        for d in info["dims"]:
            assert d["conf"] in ("[자료]", "[가정]"), (pid, d["key"])
    after = json.dumps(s.view("main"), sort_keys=True, default=str) + json.dumps(sp.state(s), sort_keys=True)
    assert before == after


def test_part_ops_cards_use_only_engine_controls_and_korean():
    """5F S1: 부품 조작 카드의 단추는 엔진이 내는 조작과 같은 것만 쓰고 한국어 이름을 가진다."""
    eng = api._engine()
    sess = eng.session if hasattr(eng, "session") else eng
    ids = scenespec.ops_part_ids(sess)
    assert "console" in ids and "emo" in ids
    for pid in ids:
        card = scenespec.part_ops(sess, pid)
        assert card["id"] == pid
        for g in card["groups"]:
            assert HANGUL.search(g["title"]), (pid, g["title"])
            for c in g["items"]:
                assert HANGUL.search(c["label"]), (pid, c["id"])
                assert "enabled" in c


# ---------------------------------------------------------------- 5G-1 (docs/phase5g_preregistration.md)
NEW_5G1 = ["injector", "tc.sheath", "tc.box", "heater.power", "heater.cooling", "pedestal.motor",
           "cabinet.door", "cabinet.panel", "trap", "throttle", "vacgauge", "opener.door"]


def test_5g1_new_parts_have_dims_rows_and_basis():
    import yaml
    from pathlib import Path
    ids = {p[0] for p in scenespec.PARTS}
    d = scenespec.dims()
    src = yaml.safe_load((Path(__file__).resolve().parents[1] / "data" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    for pid in NEW_5G1:
        assert pid in ids, pid
        assert scenespec.PART_DIMS.get(pid), pid
        assert all(d[k]["conf"] == "[가정]" for k in scenespec.PART_DIMS[pid]), pid
        assert scenespec.BASIS.get(pid), pid
        assert all(k in src for k in scenespec.BASIS[pid]), pid


def test_5g1_ports_match_prereg_table():
    import math
    p = scenespec.ports()
    R, man_y = 260.0, 1800.0
    assert len(p) == 10
    assert p["inject"] == [-R, man_y + 70, -120.0] and p["exhaust"] == [R, man_y + 62, -60.0]
    assert abs(p["pressure"][0] - R * math.sin(math.radians(60))) < 1e-9 and p["pressure"][1] == man_y + 100
    for k in range(1, 6):
        q = p[f"tc.spike.{k}"]
        assert abs(q[1] - (1960 + 250 * (k - 1) + 125)) < 1e-9
        assert abs(math.hypot(q[0], q[2]) - 205) < 1e-9


def test_5g1_plant_state_is_read_only_and_reads_engine():
    from semifab.ui.session import Session
    s = Session()
    before = repr(s.internals(False))
    st = scenespec.state(s)
    assert repr(s.internals(False)) == before
    pl = st["plant"]
    assert pl["throttle_u"] == s.furnace.throttle.u and pl["chamber_Pa"] == s.furnace.chamber.P
    assert pl["psig"]["sih4"] == s.tool.cabinet.pressure_psig and len(pl["power"]) == 5
    s.act("cab.open_door")
    assert scenespec.state(s)["plant"]["cab_door"] is True

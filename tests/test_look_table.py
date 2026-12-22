"""5H: web/scene3dlook.js 의 고정 표가 사전 등록(docs/phase5h_preregistration.md)과 같은지 본다."""
import json
import re
from pathlib import Path

from semifab.ui import scenespec as sp

SRC = (Path(__file__).resolve().parents[1] / "web" / "scene3dlook.js").read_text(encoding="utf-8")


def _block(name: str) -> str:
    m = re.search(rf"export const {name} = (.*?)\n\}};|export const {name} = (\[.*?\n\]);", SRC, re.S)
    assert m, name
    return m.group(0)


def test_group_offsets_strictly_increasing():
    offs = [int(x) for x in re.findall(r'off: (\d+) \}', _block("GROUPS"))]
    assert offs == [0, 250, 600, 950, 1300]


def test_every_spec_part_has_one_group():
    body = _block("PART_GROUP")
    pairs = re.findall(r'"?([A-Za-z0-9_.]+)"?: ([0-4])', body)
    table = dict(pairs)
    assert len(table) == len(pairs), "같은 부품이 두 번 적힘"
    ids = [p[0] for p in sp.PARTS]
    assert set(ids) <= set(table), sorted(set(ids) - set(table))


def test_tier_table_matches_prereg():
    t = _block("TIERS")
    assert "shadowMap: 2048" in t and "shadowMap: 1024" in t and "shadowMap: 0" in t
    assert re.findall(r"pixelRatioCap: ([\d.]+)", t) == ["2.0", "1.5", "1.0"]
    assert re.findall(r"ao: (true|false)", t) == ["true", "false", "false"]
    assert re.findall(r"outline: (true|false)", t) == ["true", "true", "false"]
    assert "AUTO_MS = { high: 18, normal: 33 }" in SRC


def test_heat_stops_match_prereg():
    stops = re.findall(r'\[(\d+), "(#[0-9a-f]{6})"\]', _block("HEAT_STOPS"))
    assert [(int(a), b) for a, b in stops] == [
        (20, "#2b3a8f"), (150, "#1f78d1"), (300, "#27b5c4"), (450, "#4fbf6a"), (550, "#f2d03b"), (650, "#f08a2c"), (750, "#d7263d")]

"""삽입 속도·격자 수렴 조사 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "insertion_and_grid_check.json").read_text(encoding="utf-8"))


def test_insertion_rate_does_not_create_edge_enhancement():
    assert max(v["edge_131"] for v in d["insertion"].values()) < 1.1 < d["data"]["edge_131"]


def test_radial_grid_converged():
    g = d["grid"]
    for name in ("기본", "V1"):
        vals = [g[f"{name} nr{n}"]["edge_131"] for n in (8, 16, 24)]
        assert max(vals) - min(vals) < 0.005

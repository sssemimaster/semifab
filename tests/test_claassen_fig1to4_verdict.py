"""Claassen 그림 1~4 판정 기록(results/phase2/claassen1982_fig1to4_verdict.json)이 문서 표와 같은지 고정한다."""
import json
from pathlib import Path

V = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "claassen1982_fig1to4_verdict.json").read_text())["summary"]


def test_pass_counts_match_preregistration_table():
    got = {c: (V[c]["worse_alpha"]["P1_pass"], V[c]["worse_alpha"]["D_pass"], V[c]["n_curves"]) for c in V}
    assert got == {"base": (9, 9, 15), "claassen": (12, 6, 15), "center": (12, 8, 15)}


def test_no_candidate_passes_and_center_x_passes():
    assert not any(v["verdict_pass"] for v in V.values())
    assert V["center"]["worse_alpha"]["X_pass"] and not V["base"]["worse_alpha"]["X_pass"]

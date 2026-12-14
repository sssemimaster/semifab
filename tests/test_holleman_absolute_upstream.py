"""Holleman 절대 성장 속도 입구 일관성 점검 결과(판정 아님)의 구조 유지 확인."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def test_holleman_absolute_upstream_structure_and_bias():
    d = json.loads((ROOT / "results/phase2/holleman_absolute_upstream.json").read_text())
    assert {k: len(v) for k, v in d["datasets"].items()} == {"fig9": 17, "fig10": 28, "fig11": 13}
    names = {"기본", "Claassen", "중심", "C1", "V1", "V2"}
    for ds in d["datasets"].values():
        for e in ds:
            assert set(e["model"]) == names
    # 입구가 없으면 기본 후보는 순수 실란에서 크게 낮다, 입구를 넣으면 평균 편향이 ±10 % 안으로 들어온다
    E = d["datasets"]["fig9"]
    b0 = np.mean([e["model"]["기본"]["without"] / e["measured"] - 1 for e in E])
    b1 = np.mean([e["model"]["기본"]["with"] / e["measured"] - 1 for e in E])
    assert b0 < -0.2 and abs(b1) < 0.1
    # K_H 후보는 수소를 넣지 않은 이 자료에서 기본과 0.3 % 이내로 같다
    for e in E:
        assert abs(e["model"]["중심"]["with"] / e["model"]["기본"]["with"] - 1.0) < 1e-2


def test_flow_sensitivity_changes_sign():
    s = json.loads((ROOT / "results/phase2/holleman_absolute_flow_sens.json").read_text())
    assert s["fig9 1000sccm"]["with"]["mean"] > 0 > s["fig9 10000sccm"]["with"]["mean"]

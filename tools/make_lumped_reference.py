#!/usr/bin/env python3
"""5K 이전 장비 모형(5구역 뭉친 모형)의 기준 기록을 뜬다. 5K 코드를 쓰기 전에 한 번 돌려 tools/reference/lumped_before_5k.json 에 얼려 두었다.
판정 P13 은 같은 절차를 지금 코드로 돌려 해시·값이 비트 단위로 같은지 본다(파일을 다시 만들지 않는다).

    PYTHONPATH=src python3 tools/make_lumped_reference.py --write   # 5K 이전 커밋에서만
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
REF = ROOT / "tools" / "reference" / "lumped_before_5k.json"
FAULT_AT = {"정상": None, "펌프 정지": ("pump_stop", None), "누설": ("leak", 60.0), "SiH4 MFC 고착": ("mfc_stuck", ("SiH4", 200.0)), "열전대 단선": ("tc_break", (2, "profile"))}


def scenario(fault):
    from semifab.ui import testing
    from semifab.ui.session import Session

    s = Session()
    s.auto_ack = True
    testing.ready(s)
    assert s.act("cmd.start")["ok"]
    h = hashlib.sha256()
    for k in range(260):
        s.advance(100)
        if k == 100 and fault:
            s.tool.inject(*fault)
        f = s.furnace
        h.update(repr((f.t, f.state, f.step_index, f.chamber.P, f.chamber.gauge, f.throttle.u, f.boat.pos, f.thermal.E, f.thermal.T, f.thermal.W,
                       f.thermal.spike, f.thermal.profile, f.power, f.flow_sih4, f.flow_n2, sorted(f.latched))).encode())
    p = s.deposit_payload()
    h.update(json.dumps(p, sort_keys=True, ensure_ascii=False).encode())
    return {"state_sha256": h.hexdigest(), "trace_sha256": s.trace.hexdigest(), "t": f.t, "state": f.state, "buckets": len(p["seconds"])}


def collect():
    return {name: scenario(v) for name, v in FAULT_AT.items()}


if __name__ == "__main__":
    out = collect()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if "--write" in sys.argv:
        REF.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

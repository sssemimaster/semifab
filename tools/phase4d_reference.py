#!/usr/bin/env python3
"""4D E2·E3 의 CPython 쪽 기준: 하루 시나리오(src/semifab/ui/scenario.py)를 `Session` 으로 직접 돌려
틱 열 지문(trace), 단계 기록, 슬롯별 두께를 results/phase4d/reference_ui_run.json 에 저장한다.
판정 전에 한 번 만들어 커밋한다(prereg 7절). 두께 계산에 약 3분."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from semifab import deposition as dp  # noqa: E402
from semifab.furnace.config import NOTICE  # noqa: E402
from semifab.ui import scenario as SC  # noqa: E402


def run() -> dict:
    d = SC.SessionDriver()
    t0 = time.time()
    meta = SC.run_day(d)
    t1 = time.time()
    s = d.s
    info = s.internals(lite=True)
    full = s.internals()
    steps = [e["step"] for e in s.furnace.events if e["kind"] == "step_done"]
    res = s.recorder.result(dp.Calculator())
    t2 = time.time()
    return {
        "notice": NOTICE,
        "설명": "4D 하루 시나리오를 CPython Session 으로 직접 돌린 기준(E2·E3). 슬롯별 두께는 4B 계산기 결과 전체 정밀도.",
        "trace": info["trace"], "sim_t_end": info["t"], "state_end": info["state"], "alarm_log_len": info["alarm_log_len"],
        "wafer_total": SC.wafer_total(info), "steps_done": steps, "draft": full["draft"], "meta": meta,
        "thickness_nm": [float(x) for x in res["thickness_nm"]], "confidence": res.get("confidence"),
        "seconds": {"scenario": round(t1 - t0, 1), "thickness": round(t2 - t1, 1)},
    }


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "phase4d" / "reference_ui_run.json"
    data = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("저장", out, "trace", data["trace"][:16], "단계", len(data["steps_done"]), "경보", data["alarm_log_len"],
          "장수", data["wafer_total"], data["seconds"])

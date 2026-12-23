#!/usr/bin/env python3
"""5K 를 브라우저 안(Pyodide)에서 돌려 같은 파이썬 엔진의 값과 견주고 속도를 잰다. 판정이 아니라 실행 환경 확인이다(CI 에서 돌림).

    python tools/phase5k_pyodide.py [--out results/phase5]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import phase4c_judge as J  # noqa: E402

from semifab.ui import testing  # noqa: E402
from semifab.ui.session import Session  # noqa: E402

TICKS = 12000  # 적재 뒤 6000초: 장입·승온·증착 앞부분까지


def values(rows) -> dict:
    return {r["id"]: r["value"] for b in rows if b["type"] == "kv" for r in b["rows"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/phase5")
    a = ap.parse_args()
    s = Session("field")
    s.act("sim.autoack")
    testing.ready(s)
    s.act("cmd.start")
    t = time.time()
    s.advance(TICKS)
    native = TICKS / (time.time() - t)
    want = values(s.view("physics")["screen"]["blocks"])
    rig = J.Rig("pyodide")
    pg = rig.page((1366, 768), query="scene=0&plant=field")
    pg.set_default_timeout(1_200_000)
    pg.evaluate("a => __test.call('engine','test',a)", {"op": "goto", "state": "READY_LOADED"})
    pg.evaluate("__test.act('sim.autoack')")
    pg.evaluate("__test.act('cmd.start')")
    t = time.time()
    for _ in range(TICKS // 200):
        pg.evaluate("__test.advance(200)")
    browser = TICKS / (time.time() - t)
    pg.evaluate("__test.go('physics')")
    got = values(pg.evaluate("__test.state().view.blocks"))
    skip = ("physics.rate", "physics.bal")
    bad = {k: (want[k], got.get(k)) for k in want if not k.startswith(skip) and want[k] != got.get(k)}
    out = {"native_ticks_per_s": native, "browser_ticks_per_s": browser, "browser_realtime_factor": browser * 0.5, "different": bad, "errors": pg.errors}
    rig.close()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "pyodide_5k.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return int(bool(bad or pg.errors))


if __name__ == "__main__":
    raise SystemExit(main())

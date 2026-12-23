#!/usr/bin/env python3
"""정밀 엔진의 대기 정상 상태(610 °C, 4시간)를 계산해 src/semifab/field/warm_state.json 에 저장한다. 물성·형상 상수를 바꾸면 다시 만든다.

    PYTHONPATH=src python3 tools/make_field_warm_state.py [--check]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from semifab.equipment.tool import Tool  # noqa: E402
from semifab.field import plant  # noqa: E402
from semifab.furnace.machine import Furnace  # noqa: E402


def rounded(o):
    return json.loads(json.dumps(o), parse_float=lambda s: float(f"{float(s):.10g}"))


def main() -> int:
    if "--check" in sys.argv:  # 저장된 상태에서 10분 돌려도 그대로인가
        bad = 0
        for name, f in (("가득", Furnace(plant="field")), ("빈 보트", Tool(Furnace(plant="field")).furnace)):
            a = f.thermal.Tw.copy(), f.thermal.D[f.thermal.idx].copy()
            f.run(600.0)
            d = max(float(np.abs(f.thermal.Tw - a[0]).max()), float(np.abs(f.thermal.D[f.thermal.idx] - a[1]).max()))
            print(name, "10분 변화 최대", d, "K")
            bad |= d > 1e-3
        return int(bad)
    plant._FILE_CACHE.clear()
    plant.WARM_FILE.unlink(missing_ok=True)
    full = Furnace(plant="field")
    print("가득 찬 보트 끝", flush=True)
    empty = Tool(Furnace(plant="field", warmup_s=1.0)).furnace
    out = {"610": full.warm_snapshot(), "610-empty": empty.warm_snapshot()}
    plant.WARM_FILE.write_text(json.dumps(rounded(out)) + "\n", encoding="utf-8")
    print(plant.WARM_FILE, plant.WARM_FILE.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

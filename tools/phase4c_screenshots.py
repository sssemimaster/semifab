#!/usr/bin/env python3
"""보고용 스크린샷(판정 아님): 증착 중과 경보 중 화면을 두 해상도로 저장한다. results/phase4c/screens_running/"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import phase4c_judge as J  # noqa: E402


def main() -> None:
    rig = J.Rig(sys.argv[1] if len(sys.argv) > 1 else "bridge")
    try:
        for size in J.SIZES:
            pg = rig.page(size)
            d = J.OUT / "screens_running" / f"{size[0]}x{size[1]}"
            d.mkdir(parents=True, exist_ok=True)
            J.test_op(pg, "set_level", level=3)
            J.test_op(pg, "goto", state="EXECUTING")
            pg.evaluate("__test.go('main')")
            J.act(pg, "analysis.toggle")
            J.run_until(pg, lambda i: i["step"] == "S14_DEPOSIT" and i["step_time"] >= 600.0, 40000, 200)
            for sc in ("main", "transport", "temp", "gas", "cabinet", "utility", "trend", "analysis"):
                pg.evaluate(f"__test.go('{sc}')")
                time.sleep(0.4)
                pg.screenshot(path=str(d / f"{sc}_deposit.jpg"), type="jpeg", quality=80)
            J.act(pg, "sim.inject", "tc_break")
            J.advance(pg, 12)
            for sc in ("main", "alarm"):
                pg.evaluate(f"__test.go('{sc}')")
                time.sleep(0.4)
                pg.screenshot(path=str(d / f"{sc}_alarm.jpg"), type="jpeg", quality=80)
            J.click_cmd(pg, "start")  # 비활성이라 아무 일 없음
            rig.close_page(pg)
    finally:
        rig.close()


if __name__ == "__main__":
    main()

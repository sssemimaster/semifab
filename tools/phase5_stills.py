"""5단계: 3D 장면의 정지 화면을 뽑는다(헤드리스 크롬, 소프트웨어 렌더링). 저장소에는 넣지 않는다(기본 /tmp).

    python tools/phase5_stills.py [출력 폴더]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import phase4c_judge as J  # noqa: E402

VIEWS = {
    "overview": ([5.2, 3.3, 6.4], [0, 1.55, 0.2]),
    "boat_down": ([1.6, 1.2, 2.4], [0, 0.9, 0.2]),
    "front": ([0.0, 1.7, 7.2], [0, 1.6, 0.0]),
    "furnace": ([1.8, 2.6, 2.6], [0, 2.4, 0]),
    "boat": ([0.9, 1.9, 1.6], [0, 1.9, 0]),
    "lower": ([2.6, 1.5, 3.6], [0, 0.9, 0.5]),
    "cabinet": ([4.5, 1.6, 2.6], [2.0, 1.2, -0.3]),
}


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/stills")
    out.mkdir(parents=True, exist_ok=True)
    rig = J.Rig("bridge")
    try:
        pg = rig.page((1600, 900))
        pg.evaluate("__test.openScene3d()")
        pg.wait_for_function("window.__test.scene3d() !== null", timeout=120_000)
        time.sleep(1.0)
        pg.evaluate("(()=>{const S=__test.scene3d(); S.apply(S.previewState()); S.settle(); S.render();})()")
        msg = pg.inner_text("#scene3d-msg")
        print("메시지:", msg or "(없음)", "오류:", pg.errors[:2], "콘솔:", pg.console_log[-3:])
        for name, (cam, tgt) in VIEWS.items():
            pg.evaluate("([c,t]) => { const S=__test.scene3d(); S.camera.position.set(...c); S.controls.target.set(...t); S.controls.update(); S.render(); }", [cam, tgt])
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(out / f"{name}.png"))
        print(pg.evaluate("JSON.stringify(__test.scene3d().info())"))
    finally:
        rig.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

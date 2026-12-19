#!/usr/bin/env python3
"""5B 판정: docs/phase5_preregistration.md 의 G1–G4, G9, F4(정지 자세 2가지), 렌더 이미지 점검, G13 개수.

    python tools/phase5_judge.py --engine bridge [--out results/phase5]

5B 에서 아직 판정하지 않는 항목(F1–F3, F5–F7, G5–G8, G10–G14 의 기능, R1, U1, F4 의 나머지 4자세)은
"해당 단계 아님"으로 남기며, 통과로 세지 않는다. 기준은 사전 등록 문서 그대로이고, 값을 본 뒤 바꾸지 않는다.
렌더 이미지는 저장소에 넣지 않는다(결과 JSON 에 수치만 기록).
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import phase4c_judge as J  # noqa: E402

BANNER = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."
STILLS = {  # 렌더 이미지 점검에 쓰는 3장
    "전체": ([5.2, 3.3, 6.4], [0, 1.55, 0.2]),
    "정면": ([0.0, 1.7, 7.2], [0, 1.6, 0.0]),
    "반응로": ([1.8, 2.6, 2.6], [0, 2.4, 0]),
}
MIN_CLEAR_MM = 5.0


def image_stats(png: bytes) -> dict:
    a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), dtype=np.float64) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return {
        "black_frac": float((lum < 0.03).mean()),
        "lum_std": float(lum.std()),
        "clipped_frac": float((a.min(axis=2) > 0.98).mean()),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    res: dict = {"banner": BANNER, "stage": "5B", "items": {}}
    it = res["items"]
    rig = J.Rig(args.engine)
    try:
        pg = rig.page((1600, 900))
        pg.evaluate("__test.openScene3d()")
        pg.wait_for_function("window.__test.scene3d() !== null", timeout=180_000)
        pg.wait_for_timeout(800)
        pg.evaluate("(()=>{const S=__test.scene3d(); S.apply(S.previewState()); S.settle(); S.render();})()")  # 5C 이후: 엔진 상태 대신 고정 미리 보기 상태로 판정
        info = pg.evaluate("__test.scene3d().info()")
        res["info"] = info

        # G1 재질 계열 4종 이상(물리 기반 재질)
        fams = [f for f in info["families"] if f not in ("발광", "글자 판")]
        need = {"석영", "스테인리스", "세라믹", "실리콘 웨이퍼", "고분자"}
        it["G1"] = {"pass": len(fams) >= 4 and need <= set(fams), "families": fams}
        # G2 환경 반사
        it["G2"] = {"pass": bool(info["environment"]), "environment": info["environment"]}
        # G3 그림자
        it["G3"] = {"pass": bool(info["shadowsEnabled"] and info["keyCastsShadow"]), "shadow_map": info["shadowMap"]}
        # G4 톤 매핑 + sRGB
        it["G4"] = {"pass": info["toneMapping"] in ("ACES", "AgX") and info["outputColorSpace"] == "srgb", "tone": info["toneMapping"], "space": info["outputColorSpace"]}

        # G9 안티앨리어싱 + 프리셋 3단계: 프리셋을 바꾸면 그림자 크기·픽셀 비율이 바뀐다
        seen = {}
        for name in ("high", "standard", "low"):
            pg.evaluate(f"__test.scene3d().setPreset('{name}'); __test.scene3d().render()")
            i2 = pg.evaluate("__test.scene3d().info()")
            seen[name] = {"shadow_map": i2["shadowMap"], "pixel_ratio": i2["pixelRatio"], "preset": i2["preset"]}
        pg.evaluate("__test.scene3d().setPreset('standard')")
        distinct = len({(v["shadow_map"], v["pixel_ratio"]) for v in seen.values()}) == 3
        it["G9"] = {"pass": bool(info["antialias"]) and distinct and set(info["presets"]) == {"high", "standard", "low"}, "antialias": info["antialias"], "presets": seen,
                    "note": "후처리(bloom·피사계 심도)는 5D 에서 붙이므로 프리셋이 바꾸는 값은 그림자 크기·픽셀 비율뿐(사전 등록의 '후처리'는 G5, 5D)."}

        # F4(정지 자세): 대기(보트 내림), 증착(보트 올림)
        f4 = {}
        for name, key in (("대기(보트 내림)", "low"), ("증착(보트 올림)", "high")):
            pg.evaluate(f"(()=>{{const S=__test.scene3d(); S.setLift(S.liftRange.{key});}})()")
            c = pg.evaluate("__test.scene3d().clearances()")
            ok = c["rodToWafer"] >= MIN_CLEAR_MM and c["rodToLiner"] >= MIN_CLEAR_MM and c["waferToLiner"] >= MIN_CLEAR_MM and c["waferTopToTube"] >= MIN_CLEAR_MM and not c["bad"]
            f4[name] = {**c, "pass": ok}
        pg.evaluate("(()=>{const S=__test.scene3d(); S.setLift(S.liftRange.low);})()")
        it["F4"] = {"pass": all(v["pass"] for v in f4.values()), "poses": f4, "min_mm": MIN_CLEAR_MM,
                    "note": "5B 에서는 정지 자세 2가지(대기·증착)만. 로딩 중·보트 인·언로딩·이송 중과 포크 간격은 5C(상태 연결 뒤)에서 판정 — 아직 통과로 세지 않음."}

        # G13 세부 묘사 수준(개수)
        st = info["stats"]
        it["G13"] = {"pass": (st["meshes"] + st["instances"]) >= 300 and st["bolts"] >= 500 and st["nameplates"] >= 10 and st["gauges"] >= 1 and st["pipes"] >= 1,
                     "meshes": st["meshes"], "instances": st["instances"], "meshes_plus_instances": st["meshes"] + st["instances"], "bolts": st["bolts"],
                     "nameplates": st["nameplates"], "gauges": st["gauges"], "pipes": st["pipes"],
                     "note": "금속 마감 거칠기·반사 차이는 재질 정의에서 확인(스테인리스 0.32, 알루미늄 0.42, 도장 0.5 등). 모양의 좋고 나쁨은 U1."}

        # 렌더 이미지 점검(3장)
        stills = {}
        for name, (cam, tgt) in STILLS.items():
            pg.evaluate("([c,t]) => { const S=__test.scene3d(); S.camera.position.set(...c); S.controls.target.set(...t); S.controls.update(); S.render(); }", [cam, tgt])
            pg.wait_for_timeout(250)
            import base64
            png = base64.b64decode(pg.evaluate("document.querySelector('.scene-canvas').toDataURL('image/png')").split(",", 1)[1])
            s = image_stats(png)
            s["pass"] = s["black_frac"] < 0.40 and s["lum_std"] >= 0.08 and s["clipped_frac"] < 0.02
            stills[name] = s
        it["STILL"] = {"pass": all(v["pass"] for v in stills.values()), "stills": stills, "rule": "검은 픽셀 <40 %, 밝기 표준편차 ≥0.08, 흰색 날림 <2 %"}

        it["errors"] = {"pass": not pg.errors, "page_errors": pg.errors[:5]}
    finally:
        rig.close()

    judged = ["G1", "G2", "G3", "G4", "G9", "F4", "G13", "STILL", "errors"]
    res["judged"] = judged
    res["failed"] = [k for k in judged if not it[k]["pass"]]
    res["all_passed"] = not res["failed"]
    res["not_judged_in_5B"] = ["F1", "F2", "F3", "F5", "F6", "F7", "G5", "G6", "G7", "G8", "G10", "G11", "G12", "G14", "R1", "U1", "F4 나머지 4자세"]
    res["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / f"verdict_5b_{args.engine}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k in judged:
        print(f"{k:6s} {'통과' if it[k]['pass'] else '실패'}")
    print("실패:", res["failed"] or "없음")
    print(BANNER)
    return 0 if res["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

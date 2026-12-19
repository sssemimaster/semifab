#!/usr/bin/env python3
"""5D-2 판정: docs/phase5d_preregistration.md 4-1절의 G5(발광·초점), G7(사진 모드), F6 의 자동 낮춤 규칙과 프레임 시간 기록.

    python tools/phase5d2_judge.py --engine bridge [--out results/phase5]

F6 의 30 fps 기준은 비보북 16 에서 사용자가 확인한다(CI 는 소프트웨어 렌더링이라 프레임 시간을 기록만 한다).
기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
"""

from __future__ import annotations

import argparse
import base64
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
import phase5d1_judge as P1  # noqa: E402

BANNER = P1.BANNER
SHOT_JS = "(() => { const S = __test.scene3d(); S.frame(0); S.render(); return S.renderer.domElement.toDataURL('image/png'); })()"


def lum(url: str) -> np.ndarray:
    a = np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB"), dtype=np.float64) / 255.0
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def window_mean(img: np.ndarray, cx: float, cy: float, frac: float, vw: float, vh: float) -> float:
    h, w = img.shape
    x0, x1 = int(max(0, (cx - frac * vw / 2) / vw * w)), int(min(w, (cx + frac * vw / 2) / vw * w))
    y0, y1 = int(max(0, (cy - frac * vh / 2) / vh * h)), int(min(h, (cy + frac * vh / 2) / vh * h))
    return float(img[y0:y1, x0:x1].mean())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5D-2", "items": {}}
    it = res["items"]
    rig = J.Rig(args.engine)
    t0 = time.time()
    try:
        pg = rig.page((1600, 900))
        pg.evaluate("__test.openScene3d()")
        pg.wait_for_function("window.__test.scene3d() !== null", timeout=180_000)
        pg.wait_for_timeout(800)
        pg.evaluate("__test.scene3d().stop()")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.apply(S.previewState()); S.settle(); S.goView('all', true);})()")
        eng0 = pg.evaluate("({int: __test.internals({}), ss: __test.call('engine','scene_state')})")
        vw, vh = pg.evaluate("(()=>{const r=__test.scene3d().renderer.domElement.getBoundingClientRect(); return [r.width, r.height];})()")

        # ------------------------------------------------------------ G5 발광
        g5: list = []
        det: dict = {}
        S_SET = "(b) => { const S = __test.scene3d(); for (let z = 0; z < 5; z++) S.setHeaterBucket(z, b); return S.bloomStrength(); }"
        prev = -1.0
        for b in (0, 1, 5, 9):
            got = pg.evaluate(S_SET, b)
            want = 0.0 if b == 0 else 0.08 + 0.05 * b
            if abs(got - want) > 1e-12:
                g5.append(f"단계 {b}: 발광 세기 {got} ≠ 식 {want}")
            if got < prev:
                g5.append(f"단계 {b}: 세기가 줄어듦")
            prev = got
        # 단계 0: 켠 그림 = 끈 그림
        pg.evaluate(S_SET, 0)
        # 판정 도구 보강(5G-1 의 CI 실패 기록): 화면 크기가 늦게 바뀌면(글꼴 로딩 등) 두 장의 크기가 달라 비교가 안 된다.
        # 크기가 안정될 때까지 기다린 뒤 찍고, 크기가 다르면 다시 찍는다(기준 값은 그대로, 세 번 다 다르면 실패).
        for _try in range(3):
            pg.wait_for_timeout(600)
            pg.evaluate("__test.scene3d().setBloom(true)")
            a_on = lum(pg.evaluate(SHOT_JS))
            pg.evaluate("__test.scene3d().setBloom(false)")
            a_off = lum(pg.evaluate(SHOT_JS))
            if a_on.shape == a_off.shape:
                break
        if a_on.shape != a_off.shape:
            g5.append(f"단계 0 에서 두 그림 크기가 계속 다름 {a_on.shape} {a_off.shape}")
            a_off = a_on
        d0 = float(np.abs(a_on - a_off).mean())
        if d0 > 1e-3:
            g5.append(f"단계 0 에서 켠 그림과 끈 그림 차이 {d0:.5f} > 1e-3")
        # 단계 9: 히터 둘레 창 평균 밝기가 켠 쪽이 큼
        pg.evaluate(S_SET, 9)
        c = pg.evaluate("(()=>{const S=__test.scene3d(); const p=S.partScreen('heater.z3'); const r=S.renderer.domElement.getBoundingClientRect(); return {x:p.x-r.left, y:p.y-r.top};})()")
        pg.evaluate("__test.scene3d().setBloom(false)")
        b_off = lum(pg.evaluate(SHOT_JS))
        pg.evaluate("__test.scene3d().setBloom(true)")
        b_on = lum(pg.evaluate(SHOT_JS))
        w_on, w_off = window_mean(b_on, c["x"], c["y"], 0.2, vw, vh), window_mean(b_off, c["x"], c["y"], 0.2, vw, vh)
        if not w_on > w_off:
            g5.append(f"단계 9 에서 히터 둘레 평균 밝기 켠 {w_on:.5f} ≤ 끈 {w_off:.5f}")
        det["bloom"] = {"step0_diff": d0, "step9_window_on": w_on, "step9_window_off": w_off}
        # 초점 흐림: B 키, Shift+클릭
        pg.evaluate("__test.scene3d().setBloom(false)")
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        d_before = pg.evaluate("__test.scene3d().fx.dof")
        pg.keyboard.press("b")
        d_on = pg.evaluate("__test.scene3d().fx.dof")
        pg.keyboard.press("b")
        d_off = pg.evaluate("__test.scene3d().fx.dof")
        if d_before or not d_on or d_off:
            g5.append(f"B 키: 처음 {d_before}, 누르면 {d_on}, 다시 누르면 {d_off}")
        focus_ok = []
        for pid in ("cabinet", "boat"):
            pg.evaluate("__test.scene3d().resetAll()")
            pg.evaluate("(()=>{const S=__test.scene3d(); S.goView('all', true);})()")
            f = pg.evaluate(P1.FIND_JS, pid)
            if not f:
                g5.append(f"{pid}: Shift+클릭할 점을 못 찾음")
                continue
            pg.keyboard.down("Shift")
            pg.mouse.click(f["x"], f["y"])
            pg.keyboard.up("Shift")
            chk = pg.evaluate("""([id, x, y]) => { const S = __test.scene3d(); const T = S.THREE; const r = S.renderer.domElement.getBoundingClientRect();
              const ndc = new T.Vector2(((x - r.left) / r.width) * 2 - 1, -(((y - r.top) / r.height) * 2 - 1));
              const rc = new T.Raycaster(); S.camera.updateMatrixWorld(); rc.setFromCamera(ndc, S.camera);
              const p = rc.ray.origin.clone().addScaledVector(rc.ray.direction, S.focus);
              const b = S.partBox(id).expandByScalar(0.001);
              return { focus: S.focus, inside: b.containsPoint(p), part: S.focusPart }; }""", [pid, f["x"], f["y"]])
            if not chk["inside"] or chk["part"] != pid:
                g5.append(f"{pid}: Shift+클릭 뒤 초점 거리 {chk['focus']:.4f} m 가 부품 안에 없음(초점 부품 {chk['part']})")
            focus_ok.append((pid, chk["focus"]))
        if len(focus_ok) == 2 and abs(focus_ok[0][1] - focus_ok[1][1]) < 1e-3:
            g5.append("두 부품의 초점 거리가 같음")
        pg.evaluate("__test.scene3d().setFocus(0.9)")
        pg.evaluate("__test.scene3d().setDof(false)")
        i_off = lum(pg.evaluate(SHOT_JS))
        pg.evaluate("__test.scene3d().setDof(true)")
        i_on = lum(pg.evaluate(SHOT_JS))
        dd = float(np.abs(i_on - i_off).mean())
        if not dd > 0:
            g5.append("초점 흐림을 켠 그림과 끈 그림이 같음")
        pg.evaluate("__test.scene3d().setDof(false)")
        det["dof"] = {"focus": focus_ok, "image_diff": dd}
        it["G5"] = {"pass": not g5, "fail": g5, "detail": det}

        # ------------------------------------------------------------ G7 사진 모드
        g7: list = []
        pg.evaluate("__test.scene3d().setBloom(true)")
        pg.evaluate("""() => { const S = __test.scene3d(); window.__photoRec = []; const orig = S.onPhotoUi; S.onPhotoUi = (h) => { if (orig) orig(h); if (h) { const ids = ['scene3d-tools', 'scene3d-panel', 'scene3d-note']; window.__photoRec.push(ids.map((i) => getComputedStyle(document.getElementById(i)).visibility)); } }; }""")
        ph = pg.evaluate("""async () => { const S = __test.scene3d(); S.select('boat'); const r = await S.photo(2);
          const bmp = await createImageBitmap(r.blob); const c = document.createElement('canvas'); c.width = 160; c.height = 90; const g = c.getContext('2d'); g.drawImage(bmp, 0, 0, 160, 90);
          const d = g.getImageData(0, 0, 160, 90).data; let s = 0, s2 = 0, n = 0; for (let i = 0; i < d.length; i += 4) { const l = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255; s += l; s2 += l * l; n++; }
          const m = s / n;
          return { width: r.width, height: r.height, hostW: r.hostW, hostH: r.hostH, bytes: r.bytes, uiDuring: r.uiHiddenDuring, uiAfter: S.photoState.uiHidden, cls: document.getElementById('scene3d').classList.contains('photo'), std: Math.sqrt(Math.max(0, s2 / n - m * m)), vis: window.__photoRec, hlAfter: S.hl.visible, sizeAfter: [S.renderer.domElement.width, S.renderer.domElement.height] }; }""")
        if ph["width"] < 2 * ph["hostW"] or ph["height"] < 2 * ph["hostH"]:
            g7.append(f"이미지 {ph['width']}×{ph['height']} < 2 × 장면 {ph['hostW']}×{ph['hostH']}")
        if not ph["uiDuring"] or ph["uiAfter"] or ph["cls"]:
            g7.append(f"UI 숨김 상태: 그리는 동안 {ph['uiDuring']}, 끝난 뒤 {ph['uiAfter']}, 겉 클래스 {ph['cls']}")
        if not ph["vis"] or any(v != "hidden" for row in ph["vis"] for v in row):
            g7.append(f"그리는 동안 UI 요소 보임 상태 {ph['vis']}")
        if not ph["std"] > 0.02:
            g7.append(f"이미지 밝기 표준편차 {ph['std']:.4f} ≤ 0.02")
        if not ph["hlAfter"]:
            g7.append("사진 뒤 선택 표시가 돌아오지 않음")
        it["G7"] = {"pass": not g7, "fail": g7, "detail": ph}
        pg.evaluate("__test.scene3d().resetAll()")

        # ------------------------------------------------------------ F6: 자동 낮춤 규칙(가짜 프레임 시간)과 프레임 시간 기록
        f6: list = []
        FEED = "([n, dt]) => { const S = __test.scene3d(); for (let i = 0; i < n; i++) S.perfFeed(dt); return S.preset; }"
        pg.evaluate("(()=>{const S=__test.scene3d(); S.perfReset(); S.setPreset('high');})()")
        p1 = pg.evaluate(FEED, [41, 0.05])
        if p1 != "standard":
            f6.append(f"50 ms 프레임 2 s: 화질 {p1} (기대 standard)")
        p2 = pg.evaluate(FEED, [41, 0.05])
        if p2 != "standard":
            f6.append(f"낮춘 직후 2 s 는 보지 않아야 함: 화질 {p2}")
        p3 = pg.evaluate(FEED, [41, 0.05])
        if p3 != "low":
            f6.append(f"그다음 2 s: 화질 {p3} (기대 low)")
        p4 = pg.evaluate(FEED, [400, 0.05])
        n_low = pg.evaluate("__test.scene3d().perf.lowered.length")
        if p4 != "low" or n_low != 2:
            f6.append(f"낮음에서 더 낮추거나 올림: 화질 {p4}, 낮춘 횟수 {n_low}")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.perfReset(); S.setPreset('high');})()")
        p5 = pg.evaluate(FEED, [625, 0.016])
        if p5 != "high":
            f6.append(f"16 ms 프레임 10 s 인데 화질이 바뀜: {p5}")
        # 기록 버튼 계산
        rec = pg.evaluate("""() => { const S = __test.scene3d(); S.recStart(); for (let i = 0; i < 180; i++) S.perfFeed(1 / 60); return S.recStop(); }""")
        if abs(rec["avgFps"] - 60.0) > 1e-6 or abs(rec["seconds"] - 3.0) > 1e-9:
            f6.append(f"속도 기록 계산 {rec}")
        # 화면 표시: 낮추면 화질 선택 상자가 따라감
        sel = pg.evaluate("(()=>{const S=__test.scene3d(); S.perfReset(); S.setPreset('high'); for (let i=0;i<41;i++) S.perfFeed(0.05); return document.getElementById('sc-preset').value;})()")
        if sel != "standard":
            f6.append(f"화질 선택 상자가 따라가지 않음: {sel}")
        # 프레임 시간 기록(소프트웨어 렌더링; 기준 없음)
        frame_ms = {}
        for name in ("high", "standard", "low"):
            frame_ms[name] = pg.evaluate("""(name) => { const S = __test.scene3d(); S.setPreset(name); S.frame(0); S.render(); const t = performance.now(); const N = 3; for (let i = 0; i < N; i++) { S.frame(0); S.render(); } S.renderer.getContext().finish(); return (performance.now() - t) / N; }""", name)
        it["F6"] = {"pass": not f6, "fail": f6, "frame_ms_software_gl_recorded_only": frame_ms, "note": "30 fps 기준은 비보북 16 에서 사용자가 확인(U1)"}

        # ------------------------------------------------------------ 엔진 무영향, 화면 오류
        eng1 = pg.evaluate("({int: __test.internals({}), ss: __test.call('engine','scene_state')})")
        same = json.dumps(eng0, sort_keys=True, default=str) == json.dumps(eng1, sort_keys=True, default=str)
        it["NO_ENGINE_EFFECT"] = {"pass": same}
        errs = list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
        # 표시 규칙(F7)을 5D-2 의 새 글자에도: 겹침 화면의 영문
        pg.evaluate("__test.scene3d().resetAll()")
        txt = pg.evaluate("document.getElementById('scene3d').innerText")
        bad = {w: 1 for w in J.latin_words(txt) if not J.allowed(w)}
        it["F7_5D2"] = {"pass": not bad, "bad": list(bad)}
    finally:
        rig.close()

    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = Path(args.out) / f"verdict_5d2_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:600]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

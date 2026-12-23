"""화면과 파이썬 사이의 호출 하나: call(worker, method, args). Pyodide 워커와 로컬 브리지가 똑같이 쓴다."""

from __future__ import annotations

import json
import threading

from semifab.ui.depositview import DepositSession
from semifab.ui.session import Session

_state: dict = {"engine": None, "deposit": None}
PLANT = {"name": "lumped"}  # 5K: 화면이 configure 로 고른다. 새 세션을 만들 때마다 쓴다
_locks = {"engine": threading.Lock(), "deposit": threading.Lock()}


def _engine() -> Session:
    if _state["engine"] is None:
        _state["engine"] = Session(PLANT["name"])
    return _state["engine"]


def _deposit() -> DepositSession:
    if _state["deposit"] is None:
        _state["deposit"] = DepositSession()
    return _state["deposit"]


def _view(s: Session, screen: str) -> dict:
    return s.view(screen) if screen != "analysis" else s.view("analysis")


def call(worker: str, method: str, args: dict | None = None):
    args = args or {}
    with _locks[worker]:
        if worker == "engine":
            if method == "reset":
                PLANT["name"] = "lumped"
                _state["engine"] = Session()
                return {"ok": True}
            if method == "configure":  # 5K: 장비 모형 고르기. 이미 그 모형이면 아무것도 하지 않는다
                want = args.get("plant", "field")
                if want not in ("lumped", "field"):
                    raise ValueError(want)
                PLANT["name"] = want
                if _state["engine"] is None or _state["engine"].plant != want:
                    _state["engine"] = Session(want)
                return {"plant": want}
            s = _engine()
            if method == "advance":
                adv = s.advance(args.get("n", 0), args.get("stop_at"), args.get("stop"))
                return {"adv": adv, "view": s.view(args.get("screen", "main")), "version": s.version}
            if method == "view":
                return {"view": s.view(args.get("screen", "main")), "version": s.version}
            if method == "act":
                out = s.act(args["control"], args.get("arg"))
                return {**out, "view": s.view(args.get("screen", "main")), "version": s.version}
            if method == "scene_spec":  # 5단계 3D 장면의 치수·부품 사양(정적)
                from semifab.ui import scenespec
                return scenespec.spec()
            if method == "scene_state":  # 5C: 장면이 읽는 상태(엔진을 바꾸지 않음)
                from semifab.ui import scenespec
                return scenespec.state(s)
            if method == "part_info":  # 5D-1: 부품 정보 패널(4C 화면 행과 같은 문자열, 읽기 전용)
                from semifab.ui import scenespec
                return scenespec.part_info(s, args["part"])
            if method == "part_ops":  # 5F: 부품을 눌렀을 때의 조작(4C 제어 항목 그대로, 읽기 전용)
                from semifab.ui import scenespec
                return scenespec.part_ops(s, args["part"])
            if method == "ops_parts":  # 5F: 지금 조작할 수 있는 부품 목록(포인터 표시용)
                from semifab.ui import scenespec
                return {"ids": scenespec.ops_part_ids(s)}
            if method == "draft":  # 5K: 공정 실험실이 쓸 편집 중인 레시피
                return s.draft
            if method == "library_export":
                return s.library.export()
            if method == "library_restore":
                return {"ok": s.library.restore(args["data"])}
            if method == "payload":
                return s.deposit_payload()
            if method == "internals":
                return s.internals(bool(args.get("lite")))
            if method == "test":  # 시험용(판정 스크립트): 장비를 정해진 상태로 놓기
                from semifab.ui import testing
                op = args["op"]
                if op == "goto":
                    level = s.level
                    _state["engine"] = s = Session(PLANT["name"])
                    s.level = level
                    return {"state": testing.goto(s, args["state"]), "view": s.view(args.get("screen", "main"))}
                if op == "violate":
                    level = s.level
                    _state["engine"] = s = Session(PLANT["name"])
                    s.level = level
                    return {"name": testing.violate(s, int(args["index"])), "view": s.view(args.get("screen", "main"))}
                if op == "set_level":
                    s.level = int(args["level"])
                    return {"ok": True}
                if op == "tool":  # 장비 안을 직접 만지는 단순 호출 (이름: inject/clear, 값)
                    getattr(s.tool, args["name"])(*args.get("args", []))
                    return {"ok": True}
        elif worker == "deposit":
            if method == "reset":
                _state["deposit"] = DepositSession()
                return {"ok": True}
            d = _deposit()
            if method == "update":
                return d.update(args)
            if method == "work":
                return d.work()
            if method == "act":  # 5K: 공정 실험실·공정 관리 조작
                return {**d.lab.act(args["control"], args.get("arg"), args["draft"]), **d.progress()}
            if method == "progress":
                return d.progress()
            if method == "view":
                return d.view(args["screen"], args.get("slot"))
            if method == "status":
                kind, text = d.status()
                return {"kind": kind, "text": text, **d.progress()}
    raise KeyError(f"{worker}.{method}")


def call_json(worker: str, method: str, args_json: str = "{}") -> str:
    return json.dumps(call(worker, method, json.loads(args_json or "{}")), ensure_ascii=False)

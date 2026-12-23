"""5K 레시피 버전·승인·감사 기록·런 이력.

진짜 계정 인증이 아니라 역할 연습이다(화면에 적음). 감사 기록은 앞 줄의 해시를 다음 줄에 넣어 한 줄이라도 바꾸면 검증이 깨진다.
"""

from __future__ import annotations

import copy
import hashlib
import json

from semifab.confidence import Confidence
from semifab.ui.blocks import controls, ctl, kv, row, table

CONF = Confidence.VERIFIED_PHYSICS.label  # 기록한 설정값 자체(계산 없음)
LIVE = Confidence.UNRESOLVED_HYPOTHESIS.label
STATUS_KO = {"draft": "작성됨", "review": "검토 요청", "approved": "승인됨", "retired": "폐기"}
# 역할(1 작업자, 2 편집자, 3 엔지니어)이 할 수 있는 일
ALLOW = {"load": (1, 2, 3), "save": (2, 3), "submit": (2, 3), "approve": (3,), "retire": (3,)}
NEXT = {"submit": ("draft", "review"), "approve": ("review", "approved"), "retire": ("approved", "retired")}
FIELDS = ("sih4_sccm", "temperature_C", "pressure_mTorr", "dep_time_s", "zone_offset_C")


def _hash(prev: str, entry: dict) -> str:
    return hashlib.sha256((prev + json.dumps(entry, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()


class Library:
    def __init__(self) -> None:
        self._versions: list[dict] = []
        self.audit: list[dict] = []
        self.runs: list[dict] = []

    # ---- 읽기는 복사본만 준다: 바깥에서 고쳐도 저장된 버전은 그대로다
    def versions(self) -> list[dict]:
        return copy.deepcopy(self._versions)

    def _find(self, no: int) -> dict | None:
        return next((v for v in self._versions if v["no"] == no), None)

    def _log(self, t: float, level: int, what: str, **kw) -> None:
        prev = self.audit[-1]["hash"] if self.audit else ""
        e = {"n": len(self.audit) + 1, "t": round(float(t), 1), "level": level, "what": what, **kw}
        self.audit.append({**e, "hash": _hash(prev, e)})

    def verify(self) -> int | None:
        """처음 깨진 줄 번호. 멀쩡하면 None. 버전 내용도 저장 때의 해시와 견준다."""
        prev = ""
        for e in self.audit:
            body = {k: v for k, v in e.items() if k != "hash"}
            if _hash(prev, body) != e["hash"]:
                return e["n"]
            prev = e["hash"]
        for v in self._versions:
            saved = next((e for e in self.audit if e["what"] == "save" and e["no"] == v["no"]), None)
            if saved is None or saved["recipe_sha"] != self.recipe_sha(v["recipe"]):
                return -v["no"]
        return None

    @staticmethod
    def recipe_sha(r: dict) -> str:
        return hashlib.sha256(json.dumps({k: r[k] for k in FIELDS}, sort_keys=True).encode()).hexdigest()

    def do(self, action: str, level: int, t: float, no: int | None = None, recipe: dict | None = None) -> tuple[bool, str]:
        if action not in ALLOW:
            return False, "알 수 없는 조작입니다."
        if level not in ALLOW[action]:
            return False, "이 조작에는 더 높은 권한이 필요합니다."
        if action == "save":
            r = {k: copy.deepcopy(recipe[k]) for k in FIELDS}
            sha = self.recipe_sha(r)
            same = next((v for v in self._versions if self.recipe_sha(v["recipe"]) == sha and v["status"] != "retired"), None)
            if same:
                return False, f"같은 내용의 버전 {same['no']} 이 이미 있습니다."
            v = {"no": len(self._versions) + 1, "status": "draft", "recipe": r, "t": round(float(t), 1)}
            self._versions.append(v)
            self._log(t, level, "save", no=v["no"], recipe_sha=sha)
            return True, f"버전 {v['no']} 로 저장했습니다."
        v = self._find(int(no))
        if v is None:
            return False, "그 버전이 없습니다."
        if action == "load":
            if v["status"] != "approved":
                return False, "승인된 버전만 불러올 수 있습니다."
            self._log(t, level, "load", no=v["no"])
            return True, ""
        need, new = NEXT[action]
        if v["status"] != need:
            return False, f"'{STATUS_KO[need]}' 상태에서만 할 수 있습니다."
        v["status"] = new
        self._log(t, level, action, no=v["no"])
        return True, ""

    def match(self, recipe: dict) -> int | None:
        """적용된 레시피와 같은 승인 버전 번호."""
        sha = self.recipe_sha(recipe)
        return next((v["no"] for v in self._versions if v["status"] == "approved" and self.recipe_sha(v["recipe"]) == sha), None)

    def add_run(self, run: dict) -> None:
        self.runs.append(run)
        self._log(run["t1"], 0, "run", run=len(self.runs), run_sha=hashlib.sha256(json.dumps(run, ensure_ascii=False, sort_keys=True).encode()).hexdigest())

    def export(self) -> dict:
        return {"versions": self.versions(), "audit": copy.deepcopy(self.audit), "runs": copy.deepcopy(self.runs)}

    def restore(self, d: dict) -> bool:
        other = Library()
        other._versions, other.audit, other.runs = copy.deepcopy(d["versions"]), copy.deepcopy(d["audit"]), copy.deepcopy(d["runs"])
        if other.verify() is not None:
            return False
        self._versions, self.audit, self.runs = other._versions, other.audit, other.runs
        return True

    def view(self, level: int) -> dict:
        bad = self.verify()
        ok = lambda a: level in ALLOW[a]  # noqa: E731
        rows = []
        for v in reversed(self._versions):
            r = v["recipe"]
            st = v["status"]
            rows.append([f"{v['no']}", STATUS_KO[st], f"{r['temperature_C']:g}", f"{r['pressure_mTorr']:g}", f"{r['sih4_sccm']:g}", f"{r['dep_time_s']:g}",
                         " / ".join(f"{o:g}" for o in r["zone_offset_C"]),
                         {"control": ctl("library.load", "불러오기", ok("load") and st == "approved", v["no"])},
                         {"control": ctl("library.submit", "검토 요청", ok("submit") and st == "draft", v["no"])},
                         {"control": ctl("library.approve", "승인", ok("approve") and st == "review", v["no"])},
                         {"control": ctl("library.retire", "폐기", ok("retire") and st == "approved", v["no"])}, CONF])
        runs = [[f"{i + 1}", f"{r['t0']:.0f}", f"{r['t1']:.0f}", f"{r['version']}" if r["version"] else "승인 없는 초안", r["end"],
                 f"{r['film_nm']:.2f}" if r["film_nm"] is not None else "—", f"{r['span_pct']:.2f}" if r["span_pct"] is not None else "—",
                 ", ".join(r["alarms"]) or "없음", LIVE] for i, r in reversed(list(enumerate(self.runs)))]
        audit = [[f"{e['n']}", f"{e['t']:.0f}", {0: "장비", 1: "작업자", 2: "편집자", 3: "엔지니어"}[e["level"]],
                  {"save": "저장", "submit": "검토 요청", "approve": "승인", "retire": "폐기", "load": "불러오기", "run": "런 기록"}[e["what"]],
                  f"{e.get('no', e.get('run'))}", e["hash"][:12], CONF] for e in reversed(self.audit[-40:])]
        return {"id": "library", "title": "레시피 버전", "blocks": [
            {"type": "text", "id": "library.note", "lines": ["저장한 버전은 고칠 수 없습니다. 바꾸려면 새 버전으로 저장합니다. 승인된 버전만 불러올 수 있습니다.",
                                                                "계정 인증이 아니라 역할 연습입니다. 기록은 이 브라우저에만 남습니다."]},
            controls("library.controls", "저장·내보내기", [ctl("library.save", "편집 중인 값을 새 버전으로 저장", ok("save")), ctl("library.export", "전체 기록 내려받기", True)]),
            kv("감사 기록 검증", [row("library.verify", "해시 연결", "정상" if bad is None else f"{abs(bad)}번에서 깨짐", state=None if bad is None else "alarm", conf=CONF),
                               row("library.count", "버전 / 런 / 기록 줄", f"{len(self._versions)} / {len(self.runs)} / {len(self.audit)}", conf=CONF)]),
            table("library.table", "버전", ["번호", "상태", "온도(°C)", "압력(mTorr)", "SiH4(sccm)", "시간(s)", "구역 보정(K, 위→아래)", "", "", "", "", "확신도"], rows),
            table("library.runs", "런 이력 (두께는 물리엔진 실시간 값, 제품 슬롯)", ["런", "시작(s)", "끝(s)", "레시피 버전", "끝난 모양", "평균 두께(nm)", "웨이퍼 사이 (최대−최소)/(최대+최소)(%)", "경보", "확신도"], runs),
            table("library.audit", "감사 기록 (최근 40줄)", ["번호", "시각(s)", "누가", "무엇", "대상", "해시 앞 12자", "확신도"], audit),
        ]}

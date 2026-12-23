"""5K 고장 진단 연습: 숨은 원인을 넣고, 표시값의 변화만 보고 원인을 고른다.

- 지금 돌고 있는 장비의 증착 단계에 넣는다. 넣기 직전 값을 기준으로 저장해 "넣기 전 → 지금"을 보여 준다.
- 답하기 전에는 어떤 화면 자료에도 정답이 나오지 않는다. 연습 중에는 실제 값 보기(물리엔진·분석 창)를 잠근다.
"""

from __future__ import annotations

import random

from semifab.confidence import Confidence
from semifab.furnace.config import MTORR
from semifab.ui.blocks import controls, ctl, kv, row, table

CONF = Confidence.UNRESOLVED_HYPOTHESIS.label
CAUSES = {
    "mfc_low": ("SiH4 유량계가 실제보다 많게 표시(실제는 25 % 적음)", ("mfc_drift", -0.25),
                "실제 유량이 줄면 같은 압력을 지키려고 스로틀이 닫힙니다. 유량 표시는 그대로이고, 배기 가스의 H2 비율(소모율)은 올라갑니다."),
    "mfc_high": ("SiH4 유량계가 실제보다 적게 표시(실제는 25 % 많음)", ("mfc_drift", 0.25),
                 "실제 유량이 늘면 같은 압력을 지키려고 스로틀이 더 열립니다. 압력 표시는 계단처럼 뛰지 않고, 배기 가스에 N2 는 늘지 않습니다."),
    "tc_high": ("가운데 구역 열전대가 10 K 높게 읽음", ("tc_drift", (2, 10.0)),
                "열전대가 높게 읽으니 제어기가 가운데 히터 출력을 줄입니다. 온도 표시는 잠깐 뛰었다가 설정으로 돌아오지만 실제로는 차갑습니다. 이웃 구역 출력은 올라갑니다."),
    "gauge_high": ("압력계가 20 % 높게 읽음", ("gauge_drift", 0.20),
                   "압력 표시가 계단처럼 올랐다가 설정으로 돌아오고, 스로틀은 더 열린 채로 남습니다. 실제 압력은 낮아집니다."),
    "gauge_low": ("압력계가 20 % 낮게 읽음", ("gauge_drift", -0.20),
                  "압력 표시가 계단처럼 떨어졌다가 돌아오고, 스로틀은 더 닫힌 채로 남습니다. 실제 압력은 높아집니다."),
    "throttle": ("스로틀 밸브가 덜 닫힌 자리에서 움직이지 않음", ("throttle_stuck", 0.9),
                 "밸브 열림이 한 값에 멈춰 있고 압력이 설정에서 벗어나 돌아오지 않습니다."),
    "leak": ("배관으로 공기가 새어 들어옴", ("leak", 300.0),
             "배기 가스 분석에서 N2 비율이 올라가고, 늘어난 기체만큼 스로틀이 더 열립니다."),
}
ORDER = tuple(CAUSES)


class Training:
    def __init__(self) -> None:
        self.state = "off"  # off → armed → live → done
        self.seed = 1
        self.cause: str | None = None
        self.base: dict | None = None
        self.peak = {"P": 0.0, "T": 0.0}
        self.at: float | None = None
        self.answer: str | None = None
        self.score = {"right": 0, "wrong": 0}

    @property
    def locked(self) -> bool:
        return self.state in ("armed", "live")

    def start(self, seed: int) -> None:
        self.seed = int(seed)
        rng = random.Random(self.seed)
        self.cause = rng.choice(ORDER)
        self.delay = rng.randint(60, 240)
        self.state, self.answer, self.base, self.at = "armed", None, None, None
        self.peak = {"P": 0.0, "T": 0.0}

    def stop(self, session) -> None:
        if self.state == "live":
            session.tool.clear(CAUSES[self.cause][1][0])
        self.state = "off"

    @staticmethod
    def read(session) -> dict:
        """조작 화면에 나오는 표시값 + 배기 가스 분석(실제 장비의 잔류 가스 분석기 자리)."""
        f = session.furnace
        n = f.field.gas.n_tank
        tot = max(float(n.sum()), 1e-300)
        return {"P": f.chamber.gauge / MTORR, "u": f.throttle.u * 100.0, "sih4": f.flow_sih4,
                "power": [float(x) for x in f.power], "T": [f.read_tc("profile", i) for i in range(5)],
                "rga": [float(n[i]) / tot * 100.0 for i in range(3)]}

    def tick(self, session) -> None:
        f = session.furnace
        if self.state == "armed" and f.state == "EXECUTING" and f.current_step().name == "S14_DEPOSIT" and f.step_time >= self.delay:
            self.base = self.read(session)
            name, value = CAUSES[self.cause][1]
            session.tool.inject(name, value)  # 조작 화면의 고장 목록(sim_faults)에는 적지 않는다
            self.state, self.at = "live", f.t
        elif self.state == "live":
            self.peak["P"] = max(self.peak["P"], abs(f.chamber.gauge / MTORR - self.base["P"]))
            t = f.read_tc("profile", 2)
            if t is not None:
                self.peak["T"] = max(self.peak["T"], abs(t - self.base["T"][2]))

    def guess(self, session, key: str) -> bool:
        if self.state != "live" or key not in CAUSES:
            return False
        self.answer = key
        self.score["right" if key == self.cause else "wrong"] += 1
        session.tool.clear(CAUSES[self.cause][1][0])
        self.state = "done"
        return True

    def view(self, session) -> dict:
        f = session.furnace
        blocks = [{"type": "text", "id": "train.note", "lines": [
            "돌고 있는 장비에 숨은 원인 하나를 넣습니다. 표시값의 변화만 보고 원인을 고르세요.",
            "연습 중에는 실제 장비에 없는 정보(물리엔진 화면, 입체 장면의 실제 값)를 잠급니다."]}]
        st = {"off": "쉬는 중", "armed": "준비됨: 증착 단계가 시작되고 1~4분 안에 원인이 들어갑니다", "live": "원인이 들어갔습니다. 원인을 고르세요", "done": "끝"}[self.state]
        blocks.append(kv("연습 상태", [
            row("train.state", "상태", st, conf=CONF), row("train.seed", "문제 번호", f"{self.seed}", conf=CONF),
            row("train.score", "맞음 / 틀림", f"{self.score['right']} / {self.score['wrong']}", conf=CONF)]))
        blocks.append(controls("train.controls", "연습", [
            ctl("train.start", "새 문제 시작", self.state in ("off", "done")), ctl("train.stop", "그만두기", self.state in ("armed", "live"))]))
        if self.state in ("live", "done") and self.base is not None:
            now, b = self.read(session), self.base
            rows = [["압력 표시", f"{b['P']:.1f}", f"{now['P']:.1f}", f"가장 크게 벗어난 값 {self.peak['P']:.1f}", "mTorr", CONF],
                    ["스로틀 열림", f"{b['u']:.1f}", f"{now['u']:.1f}", "", "%", CONF],
                    ["SiH4 유량 표시", f"{b['sih4']:.1f}", f"{now['sih4']:.1f}", "", "sccm", CONF],
                    ["가운데 온도 표시", f"{b['T'][2]:.1f}", "—" if now["T"][2] is None else f"{now['T'][2]:.1f}", f"가장 크게 벗어난 값 {self.peak['T']:.1f}", "°C", CONF]]
            for i, z in enumerate(("위", "중상", "가운데", "중하", "아래")):
                rows.append([f"히터 출력 {z}", f"{b['power'][i]:.0f}", f"{now['power'][i]:.0f}", "", "W", CONF])
            for i, g in enumerate(("SiH4", "H2", "N2")):
                rows.append([f"배기 가스 분석 {g}", f"{b['rga'][i]:.2f}", f"{now['rga'][i]:.2f}", "", "%", CONF])
            blocks.append(table("train.table", f"넣기 전과 지금 (넣은 지 {f.t - self.at:.0f} s)", ["항목", "넣기 전", "지금", "비고", "단위", "확신도"], rows))
        if self.state == "live":
            blocks.append(controls("train.answers", "원인은 무엇입니까", [ctl("train.answer", CAUSES[k][0], True, k) for k in ORDER]))
        if self.state == "done":
            ok = self.answer == self.cause
            blocks.append({"type": "banner", "state": "ok" if ok else "alarm", "id": "train.result",
                           "text": ("맞았습니다. " if ok else f"틀렸습니다. 고른 답: {CAUSES[self.answer][0]}. ") + f"정답: {CAUSES[self.cause][0]}"})
            blocks.append({"type": "text", "id": "train.explain", "lines": [CAUSES[self.cause][2], "넣었던 원인은 풀었습니다."]})
        return {"id": "train", "title": "고장 진단", "blocks": blocks}

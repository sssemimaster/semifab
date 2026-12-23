"""5K 고장 진단 연습: 숨은 원인을 넣고, 표시값의 변화만 보고 원인을 고른다.

- 지금 돌고 있는 장비의 증착 단계에 넣는다. 넣기 직전 값을 기준으로 저장해 "넣기 전 → 지금"을 보여 준다.
- 답하기 전에는 어떤 화면 자료에도 정답이 나오지 않는다. 연습 중에는 실제 값 보기(물리엔진·분석 창)를 잠근다.
"""

from __future__ import annotations

import random

from semifab.confidence import Confidence
from semifab.equipment.config import EquipmentConfig
from semifab.furnace.config import MTORR
from semifab.ui.blocks import controls, ctl, kv, row, table

CONF = Confidence.UNRESOLVED_HYPOTHESIS.label
KG_PER_S_SCCM = EquipmentConfig().sih4_mg_per_sccm_min * 1e-6 / 60.0
RAMP_S = 120.0  # 온도는 느려서 따로 600 s. 원인이 서서히 커지는 시간. 갑자기 넣으면 편차 경보로 가스가 끊겨 단서가 사라진다
CAUSES = {
    "mfc_low": ("SiH4 유량계가 실제보다 많게 표시(실제는 25 % 적음)", ("mfc_drift", -0.25),
                "실린더 무게로 환산한 유량이 표시보다 적습니다. 실제 유량이 줄어 같은 압력을 지키려고 스로틀이 닫혔습니다."),
    "mfc_high": ("SiH4 유량계가 실제보다 적게 표시(실제는 25 % 많음)", ("mfc_drift", 0.25),
                 "실린더 무게로 환산한 유량이 표시보다 많습니다. 실제 유량이 늘어 같은 압력을 지키려고 스로틀이 더 열렸습니다."),
    "tc_high": ("가운데 구역 열전대가 8 K 높게 읽음", ("tc_drift", (2, 8.0)),
                "열전대가 높게 읽으니 제어기가 가운데 히터 출력을 줄였습니다. 온도 표시는 설정 근처지만 실제로는 차갑고, 이웃 구역 출력이 올라갔습니다."),
    "gauge_high": ("압력계가 20 % 높게 읽음", ("gauge_drift", 0.20),
                   "실린더로 환산한 유량과 배기 가스의 N2 는 그대로인데 스로틀만 더 열렸습니다. 제어기가 높게 읽힌 압력을 내리려고 연 것이라 실제 압력은 낮습니다."),
    "gauge_low": ("압력계가 20 % 낮게 읽음", ("gauge_drift", -0.20),
                  "실린더로 환산한 유량과 배기 가스의 N2 는 그대로인데 스로틀만 더 닫혔습니다. 실제 압력은 표시보다 높습니다."),
    "throttle": ("스로틀 밸브가 덜 닫힌 자리에서 움직이지 않음", ("throttle_stuck", 1.03),
                 "압력 표시가 설정에서 벗어난 채 돌아오지 않는데 스로틀 열림이 한 값에 멈춰 있습니다. 정상이라면 제어기가 밸브를 움직여 압력을 맞춥니다."),
    "leak": ("배관으로 공기가 새어 들어옴", ("leak", 300.0),
             "배기 가스 분석에서 N2 비율이 올라갔습니다. 늘어난 기체만큼 스로틀이 더 열렸습니다."),
}
ORDER = tuple(CAUSES)


class Training:
    def __init__(self) -> None:
        self.state = "off"  # off → armed → live → done
        self.seed = 1
        self.cause: str | None = None
        self.base: dict | None = None
        self.mass: list = []  # (시각, 실린더 무게) 최근 2분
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
        self.mass = []

    def stop(self, session) -> None:
        if self.state == "live":
            session.tool.clear(CAUSES[self.cause][1][0])
        self.state = "off"

    def cylinder_sccm(self) -> float | None:
        """실린더 무게 감소로 환산한 유량. 저울은 유량계와 따로라 유량계 오차를 드러낸다."""
        if len(self.mass) < 2 or self.mass[-1][0] - self.mass[0][0] < 30.0:
            return None
        (t0, m0), (t1, m1) = self.mass[0], self.mass[-1]
        return (m0 - m1) / (t1 - t0) / KG_PER_S_SCCM

    def read(self, session) -> dict:
        """조작 화면에 나오는 표시값 + 배기 가스 분석(실제 장비의 잔류 가스 분석기 자리)."""
        f = session.furnace
        n = f.field.gas.n_tank
        tot = max(float(n.sum()), 1e-300)
        return {"P": f.chamber.gauge / MTORR, "cyl": self.cylinder_sccm(), "u": f.throttle.u * 100.0, "sih4": f.flow_sih4,
                "power": [float(x) for x in f.power], "T": [f.read_tc("profile", i) for i in range(5)],
                "rga": [float(n[i]) / tot * 100.0 for i in range(3)]}

    def tick(self, session) -> None:
        f = session.furnace
        if f.current_step().name == "S14_DEPOSIT" and f.state == "EXECUTING":
            self.mass.append((f.t, session.tool.cabinet.mass_kg))
            while self.mass[-1][0] - self.mass[0][0] > 120.0:
                self.mass.pop(0)
        if self.state == "armed" and f.state == "EXECUTING" and f.current_step().name == "S14_DEPOSIT" and f.step_time >= self.delay and len(self.mass) > 60:
            self.base = self.read(session)
            self.state, self.at = "live", f.t
        if self.state == "live":
            self._apply(session, min(1.0, (f.t - self.at) / (600.0 if self.cause == "tc_high" else RAMP_S)))

    def _apply(self, session, x: float) -> None:
        """원인을 x(0~1)만큼 넣는다. 조작 화면의 고장 목록(sim_faults)에는 적지 않는다."""
        name, v = CAUSES[self.cause][1]
        f = session.furnace
        if name == "throttle_stuck":
            v = min(1.0, self.base["u"] / 100.0 * (1.0 + (v - 1.0) * x))
        elif name == "tc_drift":
            v = (v[0], v[1] * x)
        elif name == "leak":
            v = f.cfg.leak_normal_mTorr_min + (v - f.cfg.leak_normal_mTorr_min) * x
        else:
            v = v * x
        session.tool.inject(name, v)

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
        st = {"off": "쉬는 중", "armed": "준비됨: 증착 단계가 시작되고 1~4분 안에 원인이 들어갑니다", "live": "원인이 들어갔습니다. 2~10분에 걸쳐 커집니다. 원인을 고르세요", "done": "끝"}[self.state]
        blocks.append(kv("연습 상태", [
            row("train.state", "상태", st, conf=CONF), row("train.seed", "문제 번호", f"{self.seed}", conf=CONF),
            row("train.score", "맞음 / 틀림", f"{self.score['right']} / {self.score['wrong']}", conf=CONF)]))
        blocks.append(controls("train.controls", "연습", [
            ctl("train.start", "새 문제 시작", self.state in ("off", "done")), ctl("train.stop", "그만두기", self.state in ("armed", "live"))]))
        if self.state in ("live", "done") and self.base is not None:
            now, b = self.read(session), self.base
            cyl = lambda v: "—" if v is None else f"{v:.1f}"  # noqa: E731
            rows = [["압력 표시", f"{b['P']:.1f}", f"{now['P']:.1f}", f"설정 {f.recipe.pressure_mTorr:g}", "mTorr", CONF],
                    ["스로틀 열림", f"{b['u']:.1f}", f"{now['u']:.1f}", "", "%", CONF],
                    ["SiH4 유량 표시", f"{b['sih4']:.1f}", f"{now['sih4']:.1f}", "", "sccm", CONF],
                    ["실린더 무게로 환산한 유량", cyl(b["cyl"]), cyl(now["cyl"]), "최근 2분 평균", "sccm", CONF],
                    ["가운데 온도 표시", f"{b['T'][2]:.1f}", "—" if now["T"][2] is None else f"{now['T'][2]:.1f}", f"설정 {f.zone_target(2):g}", "°C", CONF]]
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

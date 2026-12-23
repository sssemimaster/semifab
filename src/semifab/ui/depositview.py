"""두께 워커 쪽 세션: 장비가 보낸 기록을 받아 4B 계산기로 두께를 계산하고 결과 화면을 만든다."""

from __future__ import annotations

import numpy as np

from semifab import deposition as dp
from semifab import wafer_temperature as wt
from semifab.confidence import Confidence
from semifab.equipment.config import BOAT_SLOTS, MONITOR_SLOTS, slot_kind
from semifab.furnace.config import NOTICE
from semifab.ui import texts as T
from semifab.ui.labview import Lab
from semifab.ui.session import controls, ctl, kv, row, table

# 모니터 웨이퍼 9점 배치 [가정]: 중심 1점, 반지름 절반 4점, 가장자리(끝에서 3 mm 안) 4점. 반지름 mm, 각도 도.
NINE_POINTS = ((0.0, 0), (75.0, 0), (75.0, 90), (75.0, 180), (75.0, 270), (147.0, 45), (147.0, 135), (147.0, 225), (147.0, 315))


def nine_points(r_mm, profile) -> list[float]:
    """반지름 분포를 선형 보간해 9점 값. 엔진이 축대칭이라 같은 반지름의 점은 값이 같다."""
    return [float(np.interp(r, r_mm, profile)) for r, _ in NINE_POINTS]


def point_label(i: int) -> str:
    r, ang = NINE_POINTS[i]
    return "중심" if i == 0 else (f"중간 {ang}°" if r < 100 else f"가장자리 {ang}°")


SLOT_BUTTONS = ((1, "1번"), (13, "13번"), (37, "37번"), (61, "61번"), (85, "85번"), (108, "108번"), (120, "120번"))


class DepositSession:
    SCALE_BAND = "반응기 간 규모 띠 −33 %…+38 %"

    def __init__(self) -> None:
        # 5J-1: 웨이퍼 온도 반영 스위치(엔진 세션이 정하고 payload 로 알려 준다). 켜짐/꺼짐은 계산기가 따로라 서로 섞이지 않는다
        self.calcs = {False: dp.Calculator(), True: dp.Calculator(dp.solve_layer)}
        self.layer = False
        self._ranges: dict = {}
        self.rec = dp.Recorder()
        self.version = -1
        self.slot = 61
        self.mslot = MONITOR_SLOTS[len(MONITOR_SLOTS) // 2]
        self.lab = Lab(self.calcs[False])  # 5K: 공정 실험실·공정 관리(같은 계산기를 써서 같은 조건은 한 번만)

    @property
    def calc(self):
        return self.calcs[self.layer]

    def update(self, payload: dict) -> dict:
        self.layer = bool(payload.get("layer", False))
        self.rec = dp.Recorder()
        self.rec.out_of_scope = bool(payload["out_of_scope"])
        for step, temps, pa, sih4, n2, sec in payload["seconds"]:
            self.rec.seconds[(step, dp.Condition(tuple(temps), pa, sih4, n2))] = sec
        self.version = payload["version"]
        return self.progress()

    def keys(self) -> list:
        """시간 몫이 큰 순서."""
        share: dict = {}
        for (_, c), sec in self.rec.seconds.items():
            if c.deposits:
                share[c] = share.get(c, 0.0) + sec
        return sorted(share, key=lambda c: -share[c])

    def progress(self) -> dict:
        keys = self.keys()
        done = sum(c in self.calc.cache for c in keys)
        return {"done": done, "total": len(keys), "version": self.version, "lab": self.lab.pending()}

    def work(self) -> dict:
        """아직 안 한 묶음 하나를 계산한다."""
        for c in self.keys():
            if c not in self.calc.cache:
                self.calc.row(c)
                break
        else:
            self.lab.work()
        return self.progress()

    # ------------------------------------------------------------------ 결과
    def _totals(self):
        """계산된 묶음만 더한 슬롯별 두께(nm), 반경 분포, 실패 수."""
        thick, prof = np.zeros(BOAT_SLOTS), np.zeros((BOAT_SLOTS, dp.NR + 2))
        r_mm, tags, failures = None, [Confidence.LITERATURE_EXTRAPOLATION], 0
        for (step, c), sec in self.rec.seconds.items():
            if not c.deposits or c not in self.calc.cache:
                continue
            r = self.calc.cache[c]
            if isinstance(r, str):
                failures += 1
                continue
            thick += r.wafer_growth_m_s * sec * 1e9
            prof += r.profile_m_s * sec * 1e9
            r_mm = r.r_m * 1000.0
            tags.append(r.tag)
        return thick, prof, r_mm, Confidence.weakest(*tags), failures

    def status(self) -> tuple[str, str]:
        p = self.progress()
        if self.rec.out_of_scope:
            return "out", dp.OUT_OF_SCOPE
        if p["total"] == 0:
            return "none", "기록 없음"
        if p["done"] < p["total"]:
            return "busy", f"계산 중 {p['done']}/{p['total']}"
        if any(isinstance(self.calc.cache[c], str) for c in self.keys()):
            return "bad", dp.INCOMPLETE
        return "done", dp.DONE

    def view(self, screen: str, slot=None) -> dict:
        if slot is not None:
            if screen == "monitor":
                if int(slot) in MONITOR_SLOTS:
                    self.mslot = int(slot)
            else:
                self.slot = max(1, min(BOAT_SLOTS, int(slot)))
        return {"result": self._result, "analysis": self._analysis, "monitor": self._monitor, "lab": self.lab.view, "spc": self.lab.view_spc}[screen]()

    def _result(self) -> dict:
        kind, text = self.status()
        thick, prof, r_mm, tag, failures = self._totals()
        conf = tag.label
        blocks = [self._layer_switch(), kv("계산 상태", [
            row("result.progress", "상태", text, state={"done": "ok", "busy": "warn", "bad": "alarm", "out": "alarm"}.get(kind), conf=conf),
            row("result.confidence", "확신도(가장 약한 것)", conf, conf=conf),
            row("result.seconds", "SiH4 가 흐른 시간", f"{sum(self.rec.seconds.values()):.1f}", "s", conf=conf),
        ])]
        if kind == "out":
            blocks.append({"type": "banner", "state": "alarm", "id": "result.out", "text": "모델 범위 밖: SiH4 가 흐르는 동안 보트에 웨이퍼가 120장이 아니었습니다. 두께를 계산하지 않습니다."})
            return {"id": "result", "title": "결과", "blocks": blocks}
        if kind == "none":
            blocks.append({"type": "text", "id": "result.none", "lines": ["아직 SiH4 가 흐른 기록이 없습니다. 증착을 실행하면 두께가 계산됩니다."]})
            return {"id": "result", "title": "결과", "blocks": blocks}
        if kind == "bad":
            blocks.append({"type": "banner", "state": "alarm", "id": "result.bad", "text": f"불완전: 엔진이 계산하지 못한 조건이 {failures}개 있어 두께를 내지 않습니다."})
            return {"id": "result", "title": "결과", "blocks": blocks}
        partial = kind == "busy"
        if partial:
            blocks.append({"type": "banner", "state": "warn", "id": "result.partial", "text": f"계산 중입니다({text}). 아래 값은 지금까지 계산된 조건만 더한 일부 값입니다."})
        if r_mm is None:  # 5J-1: 아직 계산된 조건이 하나도 없음(스위치를 바꾼 직후 등). 예전에는 여기서 예외가 났다
            blocks.append({"type": "text", "id": "result.wait", "lines": [f"계산된 조건이 아직 없습니다({text}). 끝나면 값이 나타납니다."]})
            return {"id": "result", "title": "결과", "blocks": blocks}
        ok = thick > 0
        hi, lo = prof.max(axis=1), prof.min(axis=1)
        nonu = np.divide(hi - lo, hi + lo, out=np.zeros(BOAT_SLOTS), where=(hi + lo) > 0)
        w2w = (thick.max() - thick.min()) / (thick.max() + thick.min()) if ok.any() else 0.0
        blocks.append(kv("요약", [
            row("result.mean", "평균 두께", f"{thick.mean():.2f}", "nm", conf=conf),
            row("result.min", "최소 두께", f"{thick.min():.2f}", "nm", conf=conf),
            row("result.max", "최대 두께", f"{thick.max():.2f}", "nm", conf=conf),
            row("result.w2w", "웨이퍼 사이 불균일", f"{w2w * 100:.2f}", "%", conf=conf),
            row("result.wiw", "웨이퍼 안 불균일(평균)", f"{nonu.mean() * 100:.2f}", "%", conf=conf),
        ]))
        blocks.append({"type": "chart", "id": "result.chart", "title": "슬롯별 두께 (nm)", "xlabel": "슬롯(1 = 아래)", "ylabel": "nm",
                       "ylog": False, "series": [{"name": "두께", "points": [[i + 1, float(thick[i])] for i in range(BOAT_SLOTS)]}], "conf": conf})
        items = [ctl("result.slot", label, True, n, on=n == self.slot) for n, label in SLOT_BUTTONS]
        items += [ctl("result.slot", "−10", self.slot > 1, max(1, self.slot - 10)), ctl("result.slot", "−1", self.slot > 1, self.slot - 1),
                  ctl("result.slot", "+1", self.slot < BOAT_SLOTS, self.slot + 1), ctl("result.slot", "+10", self.slot < BOAT_SLOTS, min(BOAT_SLOTS, self.slot + 10))]
        blocks.append(controls("result.slots", "슬롯 선택 (모니터 슬롯: 13, 37, 61, 85, 108)", items))
        k = self.slot - 1
        blocks.append(kv(f"{self.slot}번 슬롯", [
            row("result.slot.kind", "표준 종류", T.KIND_KO[slot_kind(self.slot)], conf=conf),
            row("result.slot.thickness", "평균 두께", f"{thick[k]:.2f}", "nm", conf=conf),
            row("result.slot.nonuniformity", "웨이퍼 안 불균일", f"{nonu[k] * 100:.2f}", "%", conf=conf),
            row("result.slot.center", "중심 두께", f"{prof[k][0]:.2f}", "nm", conf=conf),
            row("result.slot.edge", "가장자리 두께", f"{prof[k][-1]:.2f}", "nm", conf=conf),
        ]))
        blocks.append({"type": "chart", "id": "result.radial", "title": f"{self.slot}번 슬롯 반지름 방향 두께 (nm)", "xlabel": "반지름(mm)", "ylabel": "nm",
                       "ylog": False, "series": [{"name": "두께", "points": [[float(r_mm[j]), float(prof[k][j])] for j in range(len(r_mm))]}], "conf": conf})
        blocks.extend(self._vm_blocks(thick, prof, r_mm, conf))
        if self.layer:
            blocks.extend(self._layer_blocks())
        rows = [[f"{i + 1}", T.KIND_KO[slot_kind(i + 1)], {"id": f"result.slot.{i + 1}", "text": f"{thick[i]:.4f}"}, conf] for i in range(BOAT_SLOTS)]
        blocks.append(table("result.table", "슬롯별 두께 표", ["슬롯", "표준 종류", "두께(nm)", "확신도"], rows))
        return {"id": "result", "title": "결과", "blocks": blocks}


    # ------------------------------------------------------------------ 5J-1: 웨이퍼 온도층과 가상 계측
    def _layer_switch(self) -> dict:
        label = "웨이퍼 온도 반영 끄기" if self.layer else "웨이퍼 온도 반영 켜기"
        return controls("result.layer", "웨이퍼 온도 반영 (기본 꺼짐)", [ctl("layer.toggle", label, True, None, on=self.layer)])

    def _main(self):
        """시간 몫이 가장 큰 조건 중 계산이 끝난 것."""
        for c in self.keys():
            r = self.calc.cache.get(c)
            if r is not None and not isinstance(r, str):
                return c, r
        return None, None

    def _vm_blocks(self, thick, prof, r_mm, conf) -> list:
        if r_mm is None or not (thick > 0).any():
            return []
        vm = wt.virtual_metrology(prof, r_mm, thick)
        band = self.SCALE_BAND
        tag = f"{conf} {band}"
        s9, s49, w2w = vm["sites"]["9"], vm["sites"]["49"], vm["wafer_to_wafer"]
        k = self.slot
        out = [kv("가상 계측 (제품 슬롯 11~110, 더미 20장과 가장자리 3 mm 제외)", [
            row("vm.wiw9", "웨이퍼 안 균일도 9점 평균 (최대−최소)/(최대+최소)", f"{s9['mean_range_pct']:.3f} ({band})", "%", conf=conf),
            row("vm.wiw49", "웨이퍼 안 균일도 49점 평균 (최대−최소)/(최대+최소)", f"{s49['mean_range_pct']:.3f} ({band})", "%", conf=conf),
            row("vm.w2w.range", "웨이퍼 간 균일도 (최대−최소)/(최대+최소)", f"{w2w['range_pct']:.3f} ({band})" if w2w["range_pct"] is not None else "—", "%", conf=conf),
            row("vm.w2w.sigma", "웨이퍼 간 균일도 표준편차/평균", f"{w2w['sigma_pct']:.3f} ({band})" if w2w["sigma_pct"] is not None else "—", "%", conf=conf),
        ])]
        if k in vm["sites"]["9"]["per_slot"]:
            u9, u49 = s9["per_slot"][k], s49["per_slot"][k]
            out.append(kv(f"{k}번 슬롯 가상 계측", [
                row("vm.slot.range9", "9점 균일도 (최대−최소)/(최대+최소)", f"{u9['range_pct']:.3f} ({band})", "%", conf=conf),
                row("vm.slot.sigma9", "9점 표준편차/평균", f"{u9['sigma_pct']:.3f} ({band})", "%", conf=conf),
                row("vm.slot.range49", "49점 균일도 (최대−최소)/(최대+최소)", f"{u49['range_pct']:.3f} ({band})", "%", conf=conf),
                row("vm.slot.sigma49", "49점 표준편차/평균", f"{u49['sigma_pct']:.3f} ({band})", "%", conf=conf),
            ]))
        else:
            out.append({"type": "text", "id": "vm.slot.dummy", "lines": [f"{k}번 슬롯은 더미 구간이라 가상 계측 균일도에서 제외합니다(제품 슬롯은 11~110)."]})
        r9 = wt.site_radii_m("9") * 1000.0
        v9 = wt.read_sites(np.asarray(r_mm) / 1000.0, prof[k - 1], "9")
        rows = [[f"{i + 1}", f"{r9[i]:.1f}", {"id": f"vm.pt9.{i + 1}", "text": f"{v9[i]:.4f}", "value": float(v9[i])}, tag] for i in range(9)]
        out.append(table("vm.table9", f"{k}번 슬롯 9점 두께 (자연 3차 스플라인으로 읽음)", ["점", "반지름(mm)", "두께(nm)", "확신도"], rows))
        return out

    def _ranges_for(self, c):
        if c not in self._ranges:
            self._ranges[c] = wt.variant_range(c.zone_T_K, wt.LayerParams(pitch_m=dp.geometry().wafer_pitch_m))
        return self._ranges[c]

    def _layer_blocks(self) -> list:
        c, r = self._main()
        if c is None or r.layer is None:
            return [{"type": "text", "id": "layer.wait", "lines": ["웨이퍼 온도 계산 중이거나 기록이 없습니다."]}]
        rg = self._ranges_for(c)
        f = r.layer
        K = 273.15
        tag = f.tag.label
        T = f.wafer_T_K - K
        lo, hi = rg["T_min_K"] - K, rg["T_max_K"] - K
        k = self.slot - 1

        def rng(i):
            return f"{T[i]:.2f} (범위 {lo[i]:.2f}…{hi[i]:.2f})"

        mid = 59
        rows = [
            row("layer.t.mid", "가운데 슬롯(60) 웨이퍼 온도", rng(mid), "°C", conf=tag),
            row("layer.t.bottom", "맨 아래 슬롯(1) 웨이퍼 온도", rng(0), "°C", conf=tag),
            row("layer.t.top", "맨 위 슬롯(120) 웨이퍼 온도", rng(119), "°C", conf=tag),
            row("layer.t.slot", f"{self.slot}번 슬롯 웨이퍼 온도", rng(k), "°C", conf=tag),
            row("layer.droop.bottom", "아래 끝 처짐 (슬롯 1 − 슬롯 60)",
                f"{T[0] - T[mid]:.2f} (범위 {lo[0] - hi[mid]:.2f}…{hi[0] - lo[mid]:.2f})", "K", conf=tag),
            row("layer.droop.top", "위 끝 처짐 (슬롯 120 − 슬롯 60)",
                f"{T[-1] - T[mid]:.2f} (범위 {lo[-1] - hi[mid]:.2f}…{hi[-1] - lo[mid]:.2f})", "K", conf=tag),
        ]
        span = f.theta_K[k, -1] - f.theta_K[k, 0]
        rows.append(row("layer.span", f"{self.slot}번 슬롯 웨이퍼 안 온도 폭 (가장자리 − 중심)",
                        f"{span:.4f} (범위 {rg['span_min_K'][k]:.4f}…{rg['span_max_K'][k]:.4f})", "K", conf=tag))
        blocks = [kv("웨이퍼 온도 (복사 계산)", rows)]
        pts = lambda arr: [[i + 1, float(arr[i])] for i in range(wt.SLOTS)]
        blocks.append({"type": "chart", "id": "layer.chart", "title": "슬롯별 웨이퍼 온도 (°C, 범위 최소·최대 함께 표시)", "xlabel": "슬롯(1 = 아래)", "ylabel": "°C",
                       "ylog": False, "conf": tag,
                       "series": [{"name": "기본", "points": pts(T)}, {"name": "범위 최소", "points": pts(lo)}, {"name": "범위 최대", "points": pts(hi)}]})
        rr = np.concatenate(([0.0], f.r_m, [f.params.wafer_radius_m])) * 1000.0
        dT = f.dT_fn()
        zq = (self.slot - 1) * dp.geometry().wafer_pitch_m
        Tr = np.array([float(dT(zq, r / 1000.0)) for r in rr]) + float(f.axial.T_tube_K[k]) - K
        step = max(1, len(rr) // 24)
        blocks.append({"type": "chart", "id": "layer.radial", "title": f"{self.slot}번 슬롯 반지름 방향 웨이퍼 온도 (°C)", "xlabel": "반지름(mm)", "ylabel": "°C",
                       "ylog": False, "conf": tag, "series": [{"name": "온도", "points": [[float(rr[j]), float(Tr[j])] for j in range(0, len(rr), step)]}]})
        blocks.append({"type": "text", "id": "layer.note", "lines": [
            f"확신도 {tag}: 복사 형태계수는 [검증된 물리식], 방출률·끝판 계수·규소 열전도도는 [미규명 가설]입니다. 범위는 이 가설을 한 번에 하나씩 바꾼 9가지 계산의 최소~최대입니다.",
            "정상 상태만 계산합니다. 웨이퍼 사이 기체 전도와 증착열은 넣지 않았습니다. 독립 검증 없음.",
            f"두께·속도 값에는 {self.SCALE_BAND} 를 함께 읽으세요.",
        ]})
        return blocks

    def _monitor(self) -> dict:
        kind, text = self.status()
        thick, prof, r_mm, tag, failures = self._totals()
        conf = tag.label
        title = "모니터 측정"
        blocks = [kv("계산 상태", [
            row("monitor.progress", "상태", text, state={"done": "ok", "busy": "warn", "bad": "alarm", "out": "alarm"}.get(kind), conf=conf),
            row("monitor.confidence", "확신도(가장 약한 것)", conf, conf=conf),
        ])]
        if kind == "out":
            blocks.append({"type": "banner", "state": "alarm", "id": "monitor.out", "text": "모델 범위 밖: SiH4 가 흐르는 동안 보트에 웨이퍼가 120장이 아니었습니다. 두께를 계산하지 않습니다."})
            return {"id": "monitor", "title": title, "blocks": blocks}
        if kind == "none":
            blocks.append({"type": "text", "id": "monitor.none", "lines": ["아직 SiH4 가 흐른 기록이 없습니다. 증착을 실행하면 모니터 웨이퍼를 측정할 수 있습니다."]})
            return {"id": "monitor", "title": title, "blocks": blocks}
        if kind == "bad":
            blocks.append({"type": "banner", "state": "alarm", "id": "monitor.bad", "text": f"불완전: 엔진이 계산하지 못한 조건이 {failures}개 있어 측정값을 내지 않습니다."})
            return {"id": "monitor", "title": title, "blocks": blocks}
        if kind == "busy":
            blocks.append({"type": "banner", "state": "warn", "id": "monitor.partial", "text": f"계산 중입니다({text}). 아래 값은 지금까지 계산된 조건만 더한 일부 값입니다."})
            if r_mm is None:
                blocks.append({"type": "text", "id": "monitor.wait", "lines": [f"계산된 조건이 아직 없습니다({text}). 끝나면 값이 나타납니다."]})
                return {"id": "monitor", "title": title, "blocks": blocks}
        items = [ctl("monitor.slot", f"{n}번", True, n, on=n == self.mslot) for n in MONITOR_SLOTS]
        blocks.append(controls("monitor.slots", "측정할 모니터 웨이퍼 (모니터 슬롯)", items))
        k = self.mslot - 1
        vals = nine_points(r_mm, prof[k])
        mean, hi, lo = sum(vals) / len(vals), max(vals), min(vals)
        nonu = (hi - lo) / (2.0 * mean) * 100.0 if mean > 0 else 0.0
        rows = [[f"{i + 1}", point_label(i), f"{NINE_POINTS[i][0]:g}", {"id": f"monitor.pt.{i + 1}", "text": f"{v:.4f}", "value": v}, conf] for i, v in enumerate(vals)]
        blocks.append(table("monitor.table", f"{self.mslot}번 슬롯 모니터 웨이퍼 9점 두께", ["점", "위치", "반지름(mm)", "두께(nm)", "확신도"], rows))
        blocks.append(kv("측정 요약", [
            row("monitor.mean", "평균 두께", f"{mean:.4f}", "nm", conf=conf),
            row("monitor.min", "최소 두께", f"{lo:.4f}", "nm", conf=conf),
            row("monitor.max", "최대 두께", f"{hi:.4f}", "nm", conf=conf),
            row("monitor.nonu", "불균일도", f"{nonu:.4f}", "%", conf=conf),
        ]))
        blocks.append({"type": "text", "id": "monitor.note", "lines": [
            "[가정] 9점 배치입니다: 중심 1점, 반지름 75 mm 4점, 반지름 147 mm 4점. 실제 장비의 측정 위치는 자료를 찾지 못했습니다.",
            "불균일도 = (최대 − 최소) / (2 × 평균) × 100 %. 이 정의도 관례를 따른 [가정]입니다.",
            "엔진은 웨이퍼가 축대칭이라고 보므로 같은 반지름의 점은 값이 같습니다. 서로 다른 값은 중심, 중간, 가장자리 세 개뿐입니다.",
        ]})
        return {"id": "monitor", "title": title, "blocks": blocks}

    def _analysis(self) -> dict:
        keys = self.keys()
        done = [c for c in keys if c in self.calc.cache and not isinstance(self.calc.cache[c], str)]
        blocks = []
        if not done:
            return {"id": "analysis", "title": "분석 창", "blocks": [{"type": "text", "id": "analysis.dep.none", "lines": ["계산된 증착 조건이 아직 없습니다."]}]}
        main = done[0]  # 시간 몫이 가장 큰 조건
        r = self.calc.cache[main]
        conf = r.tag.label
        pitch = dp.geometry().wafer_pitch_m
        blocks.append(kv("가장 오래 쓴 조건", [
            row("analysis.dep.sih4", "SiH4 유량", f"{main.sih4_sccm:.0f}", "sccm", conf=conf), row("analysis.dep.n2", "N2 유량", f"{main.n2_sccm:.0f}", "sccm", conf=conf),
            row("analysis.dep.pressure", "압력", f"{main.pressure_Pa / 0.13332236842105263:.0f}", "mTorr", conf=conf),
            row("analysis.dep.t0", "아래 구역 웨이퍼 온도", f"{main.zone_T_K[4] - 273.15:.1f}", "°C", conf=conf),
            row("analysis.dep.t1", "위 구역 웨이퍼 온도", f"{main.zone_T_K[0] - 273.15:.1f}", "°C", conf=conf),
        ]))
        blocks.append({"type": "chart", "id": "analysis.rate", "title": "위치별 성장 속도 (nm/min)", "xlabel": "슬롯(1 = 아래)", "ylabel": "nm/min", "ylog": False, "conf": conf,
                       "series": [{"name": "성장 속도", "points": [[i + 1, float(r.wafer_growth_m_s[i] * 60e9)] for i in range(BOAT_SLOTS)]}]})
        blocks.append({"type": "chart", "id": "analysis.y", "title": "환형 구역 SiH4 몰분율 (슬롯 위치별)", "xlabel": "슬롯(1 = 아래)", "ylabel": "몰분율", "ylog": False, "conf": conf,
                       "series": [{"name": "SiH4", "points": [[float(z / pitch + 1), float(y)] for z, y in zip(r.z_cells_m, r.y_sih4)]}]})
        thick, _, _, tag, _ = self._totals()
        blocks.append({"type": "chart", "id": "analysis.thick", "title": "누적 두께 (nm)", "xlabel": "슬롯(1 = 아래)", "ylabel": "nm", "ylog": False, "conf": tag.label,
                       "series": [{"name": "누적", "points": [[i + 1, float(thick[i])] for i in range(BOAT_SLOTS)]}]})
        blocks.append({"type": "text", "id": "analysis.method", "lines": [
            f"쓰인 식: 웨이퍼 사이 기상 반응과 표면 반응을 함께 푸는 다성분 확산 모델(웨르츠 1995 표 6.3 값). 확신도 {conf}.",
            "적용 범위 밖: 300 mm 웨이퍼, 종형로, 120장. 압력이 25 Pa 아래인 구간은 반응식 검토 범위 밖입니다.",
            f"엔진이 남긴 참고 사항 {len(r.notes)}개는 원문이 영어라 화면에 싣지 않았습니다(증착 연결 결과 문서 참고)."]})
        return {"id": "analysis", "title": "분석 창 (두께 계산)", "blocks": blocks}

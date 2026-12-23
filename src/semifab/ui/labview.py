"""5K 공정 실험실과 공정 관리(두께 워커 쪽). 계산은 정산 엔진(weerts_full)과 정밀 엔진의 정상 상태를 부른다.

일감은 work() 한 번에 하나씩 처리해 화면이 멈추지 않는다. 같은 조건은 다시 계산하지 않는다.
"""

from __future__ import annotations

import math

import numpy as np

from semifab import deposition as dp
from semifab import spc
from semifab.confidence import Confidence
from semifab.furnace.config import MTORR
from semifab.ui.blocks import controls, ctl, kv, row, table

HYP, LIT, LAW = (Confidence.UNRESOLVED_HYPOTHESIS.label, Confidence.LITERATURE_EXTRAPOLATION.label, Confidence.VERIFIED_PHYSICS.label)
BAND = "반응기 간 규모 띠 −33 %…+38 %"
T_STEPS, P_STEPS, Q_FACTORS = (-20.0, 0.0, 20.0), (0.6, 1.0, 1.4), (0.75, 1.0, 1.25)
SPEC_U = (3.0, 5.0, 10.0)  # %, 웨이퍼 사이 균일도 규격
SPEC_TIME_MIN = (10.0, 90.0)  # 목표 두께까지의 증착 시간 [분]
PRODUCT = slice(10, 110)
LOADS = (120, 90, 60, 30)
R_GAS, EA = 8.314462618, 160.0e3  # 되풀이의 첫 기울기에만 쓴다(결과는 엔진으로 확인)
LOTS, PM_LOT = 40, 25
DRIFT = {"mfc_per_lot": -0.004, "tc_per_lot_K": 0.08, "noise": 0.003}  # [가정]
LAMBDAS = (0.1, 0.3, 0.6)


def zone_T(T_C: float, offsets) -> tuple:
    return tuple(T_C + float(o) + 273.15 for o in offsets)


def condition(T_C, P_mTorr, q, offsets) -> dp.Condition:
    return dp.Condition(zone_T(T_C, offsets), float(P_mTorr) * MTORR, float(q), 0.0)


def uniformity(growth) -> float:
    g = np.asarray(growth)[PRODUCT]
    return float((g.max() - g.min()) / (g.max() + g.min()) * 100.0)


class Lab:
    def __init__(self, calc: dp.Calculator) -> None:
        self.calc = calc
        self.base: dict | None = None
        self.spec_u, self.target_nm = 5.0, 100.0
        self.grid: list | None = None
        self.tune: dict | None = None
        self.loads: dict | None = None
        self.spc: dict | None = None
        self.lam, self.seed = 0.3, 1

    # ------------------------------------------------------------------ 조작
    def act(self, control: str, arg, draft: dict) -> dict:
        name = control.split(".", 1)[1]
        if control.startswith("lab."):
            if name == "grid":
                self.base = dict(draft)
                self.grid = [{"T": draft["temperature_C"] + t, "P": draft["pressure_mTorr"] * p, "Q": draft["sih4_sccm"] * q}
                             for t in T_STEPS for p in P_STEPS for q in Q_FACTORS]
                lims = (400.0, 700.0, 50.0, 1000.0, 1.0, 200.0)
                self.grid = [g for g in self.grid if lims[0] <= g["T"] <= lims[1] and lims[2] <= g["P"] <= lims[3] and lims[4] <= g["Q"] <= lims[5]]
                return {"ok": True}
            if name == "spec":
                self.spec_u = float(arg)
                return {"ok": True}
            if name == "tune":
                self.tune = {"T": draft["temperature_C"], "P": draft["pressure_mTorr"], "Q": draft["sih4_sccm"], "off": [0.0] * 5, "it": 0, "status": "run", "hist": []}
                return {"ok": True}
            if name == "loads":
                self.loads = {"T": draft["temperature_C"], "P": draft["pressure_mTorr"], "Q": draft["sih4_sccm"], "rows": []}
                return {"ok": True}
        if control.startswith("spc."):
            if name == "run":
                self.seed = int(arg) if arg else self.seed
                self.spc = {"base": dict(draft), "seed": self.seed, "rates": []}
                return {"ok": True}
            if name == "lam":
                self.lam = float(arg)
                return {"ok": True}
        return {"ok": False}

    # ------------------------------------------------------------------ 일감
    def grid_condition(self, g) -> dp.Condition:
        return condition(g["T"], g["P"], g["Q"], self.base["zone_offset_C"])

    def lot_condition(self, k: int) -> dp.Condition:
        """k 번째 로트의 실제 조건. 정비(PM_LOT) 때 어긋남이 0 으로 돌아간다."""
        b = self.spc["base"]
        n = k if k < PM_LOT else k - PM_LOT
        T = zone_T(b["temperature_C"], [o - DRIFT["tc_per_lot_K"] * n for o in b["zone_offset_C"]])
        return dp.Condition(T, b["pressure_mTorr"] * MTORR, b["sih4_sccm"] * (1.0 + DRIFT["mfc_per_lot"] * n), 0.0)

    def pending(self) -> int:
        n = 0
        if self.grid:
            n += sum(self.grid_condition(g) not in self.calc.cache for g in self.grid)
        if self.tune and self.tune["status"] == "run":
            n += 1
        if self.loads:
            n += len(LOADS) - len(self.loads["rows"])
        if self.spc:
            n += LOTS - len(self.spc["rates"])
        return n

    def work(self) -> bool:
        if self.grid:
            for g in self.grid:
                c = self.grid_condition(g)
                if c not in self.calc.cache:
                    self.calc.row(c)
                    return True
        if self.tune and self.tune["status"] == "run":
            self._tune_step()
            return True
        if self.loads and len(self.loads["rows"]) < len(LOADS):
            self._load_step()
            return True
        if self.spc and len(self.spc["rates"]) < LOTS:
            r = self.calc.row(self.lot_condition(len(self.spc["rates"])))
            self.spc["rates"].append(None if isinstance(r, str) else float(r.wafer_growth_m_s[PRODUCT].mean() * 1e9))
            return True
        return False

    def _tune_step(self) -> None:
        t = self.tune
        r = self.calc.row(condition(t["T"], t["P"], t["Q"], t["off"]))
        if isinstance(r, str):
            t["status"] = "fail"
            return
        s = np.arange(1, 121)
        g = np.array([np.interp(z, s, r.wafer_growth_m_s) for z in dp.ZONE_CENTER_SLOT])
        dev = g / g[2] - 1.0
        t["hist"].append({"off": list(t["off"]), "dev": dev.tolist(), "u": uniformity(r.wafer_growth_m_s), "rate": float(r.wafer_growth_m_s[PRODUCT].mean() * 6e10)})
        if np.abs(dev).max() <= 0.01:
            t["status"] = "done"
            return
        T = np.array(zone_T(t["T"], t["off"]))
        # 속도 비를 온도로 바꾼다. 처음은 활성화 에너지 어림, 다음부터는 앞 걸음의 실제 기울기(할선)
        h = t["hist"]
        slope = EA / (R_GAS * T * T)
        new = np.array(t["off"])
        for i in (0, 1, 3, 4):
            m = slope[i]
            if len(h) >= 2:
                do, dd = h[-1]["off"][i] - h[-2]["off"][i], h[-1]["dev"][i] - h[-2]["dev"][i]
                if abs(do) > 0.05 and dd / do > 0.2 * slope[i]:
                    m = dd / do
            new[i] -= dev[i] / m
        lim = np.clip(new, -20.0, 20.0)
        t["it"] += 1
        if np.array_equal(np.round(lim, 6), np.round(t["off"], 6)) or t["it"] >= 12:
            t["status"] = "limit"
            return
        t["off"] = [round(float(x), 3) for x in lim]

    def _load_step(self) -> None:
        from semifab.field.gas import FieldGas
        from semifab.field.thermal import N_PED
        from semifab.furnace.config import Config

        d = self.loads
        n = LOADS[len(d["rows"])]
        G = FieldGas(Config())
        on = np.zeros(128, dtype=bool)
        on[:N_PED + n] = True
        G.set_stack(on, None)
        T = d["T"] + 273.15
        Tg, Ta = np.full(G.V_gap.shape, T), np.full(G.nz, T)
        G.P_fixed = d["P"] * MTORR
        G.fill(G.P_fixed, Tg, Ta)
        for _ in range(1200):
            G.step(0.5, (d["Q"], 0, 0, 0), 0.01, Tg, Ta, Tg[0])
        y = (G.growth_gap[N_PED:] @ G.w_ring) * 6e10
        d["rows"].append({"n": n, "rate": float(y.mean()), "u": float((y.max() - y.min()) / (y.max() + y.min()) * 100), "sih4_out": float(G.y_ax[0, -1])})

    # ------------------------------------------------------------------ 값
    def grid_rows(self) -> list[dict]:
        out = []
        for g in self.grid or []:
            r = self.calc.cache.get(self.grid_condition(g))
            if r is None or isinstance(r, str):
                out.append({**g, "rate": None, "u": None, "min": None, "ok": None})
                continue
            rate = float(r.wafer_growth_m_s[PRODUCT].mean() * 6e10)
            u = uniformity(r.wafer_growth_m_s)
            m = self.target_nm / rate
            out.append({**g, "rate": rate, "u": u, "min": m, "ok": u <= self.spec_u and SPEC_TIME_MIN[0] <= m <= SPEC_TIME_MIN[1]})
        return out

    def spc_result(self) -> dict | None:
        s = self.spc
        if not s or len(s["rates"]) < LOTS or any(r is None for r in s["rates"]):
            return None
        rates = np.array(s["rates"])  # nm/s
        noise = np.random.default_rng(s["seed"]).normal(0.0, DRIFT["noise"], LOTS)
        t0 = self.target_nm / rates[0]
        fixed = rates * t0 * (1.0 + noise)
        # 정비 뒤 첫 로트는 추정 속도를 처음 값으로 되돌린다
        a = spc.ewma_time_control(rates[:PM_LOT], self.target_nm, rates[0], self.lam, noise[:PM_LOT])
        b = spc.ewma_time_control(rates[PM_LOT:], self.target_nm, rates[0], self.lam, noise[PM_LOT:])
        ctrl = np.array(a["measured_nm"] + b["measured_nm"])
        ref = np.random.default_rng(s["seed"] + 10_000).normal(0.0, DRIFT["noise"], 25)
        lim = spc.imr_limits(self.target_nm * (1.0 + ref))  # 기준: 어긋남이 없을 때의 25로트
        return {"fixed": fixed, "ctrl": ctrl, "time": np.array(a["time_s"] + b["time_s"]), "t0": t0, "lim": lim,
                "we_fixed": spc.western_electric(fixed, lim["center"], lim["sigma"]), "we_ctrl": spc.western_electric(ctrl, lim["center"], lim["sigma"])}

    # ------------------------------------------------------------------ 화면
    def view(self) -> dict:
        blocks = [{"type": "text", "id": "lab.note", "lines": [
            "레시피 화면에서 편집 중인 값을 가운데로 두고 정산 엔진을 여러 번 돌립니다. 장비 상태는 바뀌지 않습니다.",
            f"두께·속도 값에는 {BAND} 를 함께 읽으세요. 독립 검증 없음."]}]
        blocks.append(controls("lab.controls", "계산", [ctl("lab.grid", "공정 창 계산 (27조건)", True), ctl("lab.tune", "구역 보정 자동 계산", True),
                                                        ctl("lab.loads", "웨이퍼 장수 효과 계산", True)]))
        blocks.append(controls("lab.specs", "균일도 규격 (웨이퍼 사이, 이하)", [ctl("lab.spec", f"{u:g} %", True, u, on=u == self.spec_u) for u in SPEC_U]))
        n = self.pending()
        blocks.append(kv("진행", [row("lab.pending", "남은 계산", f"{n}", "개", state="warn" if n else None, conf=LAW)]))
        if self.tune:
            blocks += self._tune_blocks()
        if self.grid:
            blocks += self._grid_blocks()
        if self.loads:
            d = self.loads
            blocks.append(table("lab.loads.table", f"웨이퍼 장수 효과 ({d['T']:g} °C, {d['P']:g} mTorr, {d['Q']:g} sccm, 정밀 엔진 정상 상태)",
                                ["웨이퍼(장)", "평균 속도(nm/min)", "웨이퍼 사이 균일도(%)", "배기 쪽 SiH4 몰분율", "확신도"],
                                [[f"{r['n']}", f"{r['rate']:.4f}", f"{r['u']:.2f}", f"{r['sih4_out']:.4f}", HYP] for r in d["rows"]]))
        return {"id": "lab", "title": "공정 실험실", "blocks": blocks}

    def _tune_blocks(self) -> list:
        t = self.tune
        st = {"run": "계산 중", "done": "수렴: 다섯 자리 속도 차 1 % 이하", "limit": "한계(±20 K 또는 12번)에 걸려 멈춤: 이 조건으로는 더 못 맞춥니다", "fail": "엔진이 계산하지 못한 조건이 나왔습니다"}[t["status"]]
        out = [kv(f"구역 보정 자동 계산 ({t['T']:g} °C, {t['P']:g} mTorr, {t['Q']:g} sccm)", [
            row("lab.tune.status", "상태", st, state={"limit": "warn", "fail": "alarm"}.get(t["status"]), conf=LAW), row("lab.tune.it", "되풀이", f"{len(t['hist'])}", "번", conf=LAW)])]
        if t["hist"]:
            h0, h = t["hist"][0], t["hist"][-1]
            out.append(kv("제안 (위 → 아래)", [
                row("lab.tune.off", "구역 보정", " / ".join(f"{o:+.2f}" for o in h["off"]), "K", conf=LIT),
                row("lab.tune.u0", "보정 전 웨이퍼 사이 균일도", f"{h0['u']:.2f}", "%", conf=LIT),
                row("lab.tune.u", "보정 뒤 웨이퍼 사이 균일도", f"{h['u']:.2f}", "%", conf=LIT),
                row("lab.tune.dev", "가장 큰 속도 차", f"{max(abs(x) for x in h['dev']) * 100:.2f}", "%", conf=LIT)]))
            out.append(controls("lab.tune.apply", "적용", [ctl("recipe.offsets", "이 보정을 편집 중인 레시피에 넣기 (편집자 이상)", t["status"] in ("done", "limit"), h["off"])]))
            g0 = self.calc.cache[condition(t["T"], t["P"], t["Q"], h0["off"])].wafer_growth_m_s * 6e10
            g1 = self.calc.cache[condition(t["T"], t["P"], t["Q"], h["off"])].wafer_growth_m_s * 6e10
            out.append({"type": "chart", "id": "lab.tune.chart", "title": "보정 전과 뒤의 슬롯별 속도 (nm/min)", "xlabel": "슬롯(1 = 아래)", "ylabel": "nm/min", "ylog": False, "conf": LIT,
                        "series": [{"name": "보정 전", "points": [[i + 1, float(v)] for i, v in enumerate(g0)]}, {"name": "보정 뒤", "points": [[i + 1, float(v)] for i, v in enumerate(g1)]}]})
        return out

    def _grid_blocks(self) -> list:
        rows = self.grid_rows()
        done = [r for r in rows if r["ok"] is not None]
        good = sum(bool(r["ok"]) for r in done)
        out = [kv(f"공정 창 (목표 {self.target_nm:g} nm, 균일도 {self.spec_u:g} % 이하, 시간 {SPEC_TIME_MIN[0]:g}~{SPEC_TIME_MIN[1]:g}분)", [
            row("lab.window", "규격 안 비율", f"{good}/{len(done)}" + (f" = {good / len(done) * 100:.1f} %" if done else ""), conf=LIT),
            row("lab.grid.done", "계산 끝난 조건", f"{len(done)}/{len(rows)}", conf=LAW)])]
        qs = sorted({r["Q"] for r in rows})
        qm = qs[len(qs) // 2]
        ser = [{"name": f"{p:g} mTorr", "points": [[r["T"], r["u"]] for r in done if r["Q"] == qm and r["P"] == p]} for p in sorted({r["P"] for r in rows})]
        ser = [s for s in ser if s["points"]]
        if ser:
            out.append({"type": "chart", "id": "lab.grid.chart", "title": f"온도와 압력에 따른 웨이퍼 사이 균일도 (%, SiH4 {qm:g} sccm)", "xlabel": "온도(°C)", "ylabel": "%", "ylog": False, "conf": LIT, "series": ser})
        f = lambda v, d: "—" if v is None else f"{v:.{d}f}"  # noqa: E731
        out.append(table("lab.grid.table", "조건별 결과", ["온도(°C)", "압력(mTorr)", "SiH4(sccm)", "평균 속도(nm/min)", "균일도(%)", "목표까지(분)", "판정", "확신도"],
                         [[f"{r['T']:g}", f"{r['P']:g}", f"{r['Q']:g}", f(r["rate"], 4), f(r["u"], 2), f(r["min"], 1), "계산 전" if r["ok"] is None else "규격 안" if r["ok"] else "규격 밖", LIT] for r in rows]))
        return out

    def view_spc(self) -> dict:
        blocks = [{"type": "text", "id": "spc.note", "lines": [
            f"로트 {LOTS}개를 이어서 돌린 것처럼 정산 엔진으로 속도를 계산합니다. 유량계는 로트마다 {DRIFT['mfc_per_lot'] * 100:+.1f} %, 온도는 {-DRIFT['tc_per_lot_K']:+.2f} K 씩 어긋나고 {PM_LOT}번째 로트 앞에서 정비해 0 으로 돌아갑니다.",
            f"어긋남 크기와 측정 잡음({DRIFT['noise'] * 100:.1f} %)은 정한 값입니다([가정]). 실제 장비의 값이 아닙니다."]}]
        blocks.append(controls("spc.controls", "계산", [ctl("spc.run", "연속 로트 계산", True, self.seed), ctl("spc.run", "잡음 씨앗 바꿔 다시", True, self.seed + 1)]))
        blocks.append(controls("spc.lams", "EWMA 가중치 λ", [ctl("spc.lam", f"{x:g}", True, x, on=x == self.lam) for x in LAMBDAS]))
        n = 0 if not self.spc else LOTS - len(self.spc["rates"])
        blocks.append(kv("진행", [row("spc.pending", "남은 로트", f"{n}", "개", state="warn" if n else None, conf=LAW)]))
        r = self.spc_result()
        if r is None:
            return {"id": "spc", "title": "공정 관리", "blocks": blocks}
        L, x = r["lim"], range(1, LOTS + 1)
        tgt = self.target_nm
        line = lambda v: [[1, v], [LOTS, v]]  # noqa: E731
        for key, name in (("fixed", "시간 고정"), ("ctrl", f"EWMA 보정 (λ = {self.lam:g})")):
            v = r[key]
            blocks.append({"type": "chart", "id": f"spc.chart.{key}", "title": f"관리도: {name} (nm)", "xlabel": "로트", "ylabel": "nm", "ylog": False, "conf": HYP,
                           "series": [{"name": "잰 두께", "points": [[i, float(a)] for i, a in zip(x, v)]}, {"name": "상한", "points": line(L["ucl"])}, {"name": "하한", "points": line(L["lcl"])}, {"name": "가운데", "points": line(L["center"])}]})
        blocks.append(kv("비교 (규격: 목표 ±5 %)", [
            row("spc.cpk.fixed", "공정 능력 Cpk, 시간 고정", f"{spc.cpk(r['fixed'], 0.95 * tgt, 1.05 * tgt):.2f}", conf=HYP),
            row("spc.cpk.ctrl", "공정 능력 Cpk, EWMA 보정", f"{spc.cpk(r['ctrl'], 0.95 * tgt, 1.05 * tgt):.2f}", conf=HYP),
            row("spc.err.fixed", "가장 큰 두께 오차, 시간 고정", f"{np.abs(r['fixed'] / tgt - 1).max() * 100:.2f}", "%", conf=HYP),
            row("spc.err.ctrl", "가장 큰 두께 오차, EWMA 보정", f"{np.abs(r['ctrl'] / tgt - 1).max() * 100:.2f}", "%", conf=HYP),
            row("spc.time", "보정한 증착 시간 범위", f"{r['time'].min():.0f} ~ {r['time'].max():.0f}", "s", conf=HYP)]))
        rows = []
        for i, name in enumerate(spc.RULES, 1):
            a, b = r["we_fixed"][i], r["we_ctrl"][i]
            show = lambda z: ("없음" if not z else f"{len(z)}건, 처음 {z[0] + 1}번 로트")  # noqa: E731
            rows.append([f"{i}", name, show(a), show(b), LAW])
        blocks.append(table("spc.rules", "웨스턴 일렉트릭 규칙", ["규칙", "내용", "시간 고정", "EWMA 보정", "확신도"], rows))
        blocks.append(table("spc.table", "로트별 값", ["로트", "시간 고정 두께(nm)", "EWMA 두께(nm)", "EWMA 증착 시간(s)", "비고", "확신도"],
                            [[f"{i + 1}", f"{r['fixed'][i]:.3f}", f"{r['ctrl'][i]:.3f}", f"{r['time'][i]:.1f}", "정비 뒤 첫 로트" if i == PM_LOT else "", HYP] for i in range(LOTS)]))
        return {"id": "spc", "title": "공정 관리", "blocks": blocks}


assert math.isfinite(EA)

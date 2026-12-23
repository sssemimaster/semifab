"""5K 물리엔진 화면: 정밀 엔진의 지금 상태를 읽어 화면 자료로 만든다(읽기 전용)."""

from __future__ import annotations

import numpy as np

from semifab.confidence import Confidence
from semifab.field.gas import H2, HA, N2, S4, SI
from semifab.field.plant import PM_LIMIT_M, PM_WARN_M, TAG
from semifab.furnace.config import MTORR
from semifab.ui.blocks import controls, ctl, kv, row, table

K = 273.15
CONF = TAG.label
LAW = Confidence.VERIFIED_PHYSICS.label
PM_KO = {"ok": "정상", "warn": "주의: 세정 계획 필요", "limit": "한계: 세정 전 새 런 금지 권고"}
SLOTS = (1, 13, 37, 61, 85, 108, 120)


def chart(id_, title, xlabel, ylabel, series, conf=CONF, ylog=False):
    return {"type": "chart", "id": id_, "title": title, "xlabel": xlabel, "ylabel": ylabel, "ylog": ylog, "series": series, "conf": conf}


def pts(x, y):
    return [[float(a), float(b)] for a, b in zip(x, y)]


def balances(session) -> dict:
    """시작부터의 수지. 에너지는 투입 대비, 원자는 들어온 것 대비."""
    p, b = session.furnace.field, session.field_base
    th, g = p.thermal, p.gas
    ein = th.energy_in - b["energy_in"]
    eres = ein - (th.energy_loss - b["energy_loss"]) - (th.stored() - b["stored"])
    pend = 0.0 if g.acc is None else g.acc
    inv = np.zeros(4) if g.fresh else g.inventory()
    net = {k: g.totals[k].copy() for k in g.totals}
    if pend and not g.fresh:  # 아직 풀지 않은 누적분은 재고에 없으므로 수지에서도 뺀다(누적분은 totals 에도 아직 없음)
        pass
    n = net["in"] + net["leak"] - net["out"] - net["vent"] - inv
    si_in, h_in = float(net["in"] @ SI), float(net["in"] @ HA)
    return {"energy_rel": eres / ein if ein > 0 else 0.0, "energy_in_J": ein,
            "si_rel": (float(n @ SI) - session.film_mol) / si_in if si_in > 0 else 0.0, "h_rel": float(n @ HA) / h_in if h_in > 0 else 0.0,
            "si_in_mol": si_in, "film_mol": session.film_mol}


def summary(session) -> dict:
    """장면·화면이 같이 쓰는 숫자."""
    f = session.furnace
    p = f.field
    th, g = p.thermal, p.gas
    on = th.present[8:]
    m = th.wafer_mean() - K
    film = p.wafer_film() @ th.w_ring
    gr = p.wafer_growth() @ th.w_ring
    return {"on": on, "T": m, "film": film, "growth": gr, "n": int(on.sum())}


def physics(session, slot: int) -> dict:
    f = session.furnace
    p = f.field
    th, g = p.thermal, p.gas
    s = summary(session)
    on, T, film, gr = s["on"], s["T"], s["film"] * 1e9, s["growth"] * 6e10
    x = np.arange(1, 121)
    prod = on & (x >= 11) & (x <= 110)
    has = bool(on.any())
    y = g.y_ax
    zslot = (g.zc - th.z0) / th.pitch + 1.0
    pa = g.P if not g.fresh else g.P
    conv = 1.0 - float(y[S4, -1] / max(1.0 - y[H2, -1] / 2.0 - y[N2, -1], 1e-9)) if y[S4, -1] > 1e-6 and f.flow_sih4 > 0 else None
    b = balances(session)
    fmt = lambda v, d=1: "—" if v is None else f"{v:.{d}f}"  # noqa: E731
    blocks = [
        {"type": "text", "id": "physics.note", "lines": [
            "웨이퍼 120장 × 반경 12고리, 관 벽 60칸, 가스 40칸을 0.5초마다 함께 푼 값입니다. 실제 장비에서는 볼 수 없는 값이고 측정값이 아닙니다.",
            "두께의 최종값은 '결과' 화면의 정산 엔진 값입니다. 여기의 두께는 실시간 값입니다."]},
        kv("지금 상태", [
            row("physics.wafers", "보트 웨이퍼", f"{s['n']}", "장", conf=LAW),
            row("physics.T.mean", "웨이퍼 평균 온도", fmt(float(T[on].mean()) if has else None), "°C", conf=CONF),
            row("physics.T.span", "가장 찬 ~ 가장 뜨거운 웨이퍼", f"{T[on].min():.1f} ~ {T[on].max():.1f}" if has else "—", "°C", conf=CONF),
            row("physics.P", "실제 압력", f"{pa / MTORR:.1f}", "mTorr", conf=CONF),
            row("physics.growth", "평균 성장 속도(제품)", fmt(float(gr[prod].mean()) if prod.any() else None, 3), "nm/min", conf=CONF),
            row("physics.film", "평균 두께(제품, 실시간)", fmt(float(film[prod].mean()) if prod.any() else None, 2), "nm", conf=CONF),
            row("physics.conv", "SiH4 소모율(배기 쪽)", "—" if conv is None else f"{conv * 100:.1f}", "%", conf=CONF),
        ]),
        kv("수지 계기 (0 에 가까울수록 계산이 스스로 맞음)", [
            row("physics.bal.energy", "에너지", f"{b['energy_rel']:.1e}", "투입 대비", conf=LAW),
            row("physics.bal.si", "규소 원자", f"{b['si_rel']:.1e}", "공급 대비", conf=LAW),
            row("physics.bal.h", "수소 원자", f"{b['h_rel']:.1e}", "공급 대비", conf=LAW),
            row("physics.rate", "계산 속도", f"{session.tick_rate * f.dt:.0f}" if session.tick_rate else "—", "배속 가능", conf=LAW),
        ]),
    ]
    wall = np.interp(th.z0 + (x - 1) * th.pitch, th.z_wall, th.Tw) - K
    series = [{"name": "관 벽", "points": pts(x, wall)}]
    if has:
        series.insert(0, {"name": "웨이퍼", "points": pts(x[on], T[on])})
    blocks.append(chart("physics.chart.T", "슬롯별 온도 (°C)", "슬롯(1 = 아래)", "°C", series))
    blocks.append(chart("physics.chart.gas", "가스 분압 (Pa)", "높이(슬롯 자리)", "Pa",
                        [{"name": n, "points": pts(zslot, y[i] * pa)} for n, i in (("SiH4", S4), ("H2", H2), ("N2", N2))] if not g.fresh else []))
    if has:
        blocks.append(chart("physics.chart.growth", "슬롯별 성장 속도 (nm/min)", "슬롯(1 = 아래)", "nm/min", [{"name": "성장 속도", "points": pts(x[on], gr[on])}]))
        blocks.append(chart("physics.chart.film", "슬롯별 막 두께, 실시간 (nm)", "슬롯(1 = 아래)", "nm", [{"name": "두께", "points": pts(x[on], film[on])}]))
    blocks.append(controls("physics.slots", "반경 분포를 볼 슬롯", [ctl("phys.slot", f"{n}번", True, n, on=n == slot) for n in SLOTS]))
    if on[slot - 1]:
        r = th.r_c * 1000.0
        D = th.D[8 + slot - 1] - K
        fr = p.wafer_film()[slot - 1] * 1e9
        blocks.append(kv(f"{slot}번 웨이퍼", [
            row("physics.slot.edge", "가장자리 − 중심 온도", f"{D[-1] - D[0]:+.2f}", "K", conf=CONF),
            row("physics.slot.film", "중심 / 가장자리 두께", f"{fr[0]:.2f} / {fr[-1]:.2f}", "nm", conf=CONF)]))
        blocks.append(chart("physics.chart.rT", f"{slot}번 웨이퍼 반지름 방향 온도 (°C)", "반지름(mm)", "°C", [{"name": "온도", "points": pts(r, D)}]))
        blocks.append(chart("physics.chart.rfilm", f"{slot}번 웨이퍼 반지름 방향 두께 (nm)", "반지름(mm)", "nm", [{"name": "두께", "points": pts(r, fr)}]))
    else:
        blocks.append({"type": "text", "id": "physics.slot.none", "lines": [f"{slot}번 칸에 웨이퍼가 없습니다."]})
    wf = g.wall_film * 1e6
    st = p.pm_status()
    can = f.state == "IDLE" and s["n"] == 0
    blocks.append(kv("관 벽 막 (런을 넘어 쌓임)", [
        row("physics.wall.max", "가장 두꺼운 곳", f"{wf.max():.3f}", "µm", conf=CONF),
        row("physics.wall.mean", "평균", f"{wf.mean():.3f}", "µm", conf=CONF),
        row("physics.wall.runs", "세정 뒤 런", f"{p.runs_since_clean}", "회", conf=LAW),
        row("physics.wall.pm", "정비 판단", PM_KO[st], state={"warn": "warn", "limit": "alarm"}.get(st), conf=Confidence.LITERATURE_EXTRAPOLATION.label)]))
    blocks.append(controls("physics.pm", "관 세정(정비): 대기 상태에서 보트가 비었을 때", [ctl("pm.clean", "관 세정하기", can)]))
    blocks.append({"type": "text", "id": "physics.pm.note", "lines": [
        f"주의 {PM_WARN_M * 1e6:.0f} µm, 한계 {PM_LIMIT_M * 1e6:.0f} µm 는 특허에 적힌 세정 기준 범위입니다(US 4657616 5~25 µm, US 6706205 5~10 µm). 벽 막이 속도나 입자에 주는 영향은 자료가 없어 계산하지 않습니다."]})
    rows = [[f"{i + 1}", f"{T[i]:.2f}" if on[i] else "—", f"{gr[i]:.4f}" if on[i] else "—",
             {"id": f"physics.film.{i + 1}", "text": f"{film[i]:.3f}" if on[i] else "—"}, CONF] for i in range(120)]
    blocks.append(table("physics.table", "슬롯별 값", ["슬롯", "온도(°C)", "성장 속도(nm/min)", "두께(nm)", "확신도"], rows))
    return {"id": "physics", "title": "물리엔진", "blocks": blocks}


def scene(session) -> dict:
    """입체 장면이 색칠할 배열. 화면 속도를 위해 소수 자리를 줄인다."""
    f = session.furnace
    p = f.field
    s = summary(session)
    g = p.gas
    y = g.y_ax
    pa = g.P
    return {
        "T_C": [round(float(t), 2) if o else None for t, o in zip(s["T"], s["on"])],
        "film_nm": [round(float(t) * 1e9, 3) if o else None for t, o in zip(s["film"], s["on"])],
        "growth_nm_min": round(float(s["growth"][s["on"]].mean()) * 6e10, 3) if s["n"] else 0.0,
        "wall_C": [round(float(t) - K, 1) for t in p.thermal.Tw],
        "sih4_Pa": [round(float(v) * pa, 5) if not g.fresh else 0.0 for v in y[S4]],
        "h2_Pa": [round(float(v) * pa, 5) if not g.fresh else 0.0 for v in y[H2]],
        "flow": round(float(f.flow_sih4 + f.flow_n2), 2), "z0_mm": round(p.thermal.z0 * 1000.0, 3), "L_mm": round(p.thermal.L * 1000.0, 3),
        "tag": CONF,
    }


# ---------------------------------------------------------------------- 5L: 새 조작 화면이 늘 받는 요약(읽기 전용)
PHASES = (("적재", 0, 3), ("배기·누설 점검", 3, 10), ("승온", 10, 11), ("가스·압력", 11, 13), ("증착", 13, 14), ("배기·퍼지", 14, 18), ("반출", 18, 22))
SPARK = 60  # 최근 점 수(10 s 간격)


CMD_LABEL = {"cmd.start": "런 시작", "cmd.select_recipe": "레시피 선택", "cmd.resume": "재개", "cmd.ack": "확인", "cmd.initialize": "초기화", "cmd.reset": "리셋",
             "cab.open_cylinder": "용기 밸브 열기", "cab.open_av": "공압 밸브 열기", "cab.close_door": "문 닫기", "cab.reset": "차단 복귀", "emo.release": "EMO 풀기",
             "wafers.recover": "웨이퍼 회수", "robot.recover": "이송기 복구", "alarm.ack": "경보 확인"}


def live(session) -> dict:
    """어느 화면에서나 쓰는 값: 레시피 띠, 단면도, 최근 추이. 글자로 보일 값은 이미 있는 화면 행을 쓰고 여기서는 그림에 쓸 숫자만 낸다."""
    from semifab.furnace.machine import RECIPE_STEPS
    from semifab.ui import texts as T

    from semifab.ui import guide, scenespec

    f, tool = session.furnace, session.tool
    c = tool.cfg
    g = guide.next_step(session, scenespec._ctl_index(session))
    g["label"] = CMD_LABEL.get(g.get("control"))
    running = f.state in ("EXECUTING", "PAUSE", "ALARM_HOLD")
    limit = session._step_limit()
    step = f.current_step()
    timed = step.kind in ("time", "deposit", "leak") and limit
    left = max(0.0, limit - f.step_time) if running and timed else None
    sp = session._setpoints()
    h = session.history[-SPARK:]
    locked = session.training.locked
    show = not locked and f.field.thermal.present[8:].any()
    th = f.field.thermal
    m = th.wafer_mean() - K
    on = th.present[8:]
    return {
        "index": f.step_index if running else None, "aborting": f.state == "ABORTING", "elapsed": round(f.step_time, 1), "limit": limit, "left": left,
        "steps": [{"code": f"S{i + 1:02d}", "name": T.STEP_KO[s.name], "sec": f.recipe.dep_time_s if s.kind == "deposit" else s.seconds} for i, s in enumerate(RECIPE_STEPS)],
        "phases": [{"name": n, "from": a, "to": b} for n, a, b in PHASES],
        "zones": [{"name": T.ZONE_KO[i], "act": f.read_tc("profile", i), "heater": f.read_tc("spike", i), "set": sp["zones"][i], "power": round(f.power[i], 1),
                   "contactor": bool(f.contactor_open[i])} for i in range(5)],
        "pmax": f.cfg.power_max, "boat": f.boat.inserted, "door": bool(f.boat.door_closed), "wafers": tool.boat_count,
        "wafer_T": [round(float(m[i]), 1) if on[i] else None for i in range(120)] if show else None, "locked": locked,
        "sih4": f.flow_sih4, "n2": f.flow_n2, "sih4_set": sp["sih4"], "n2_set": sp["n2"], "p": f.chamber.gauge / MTORR, "p_set": sp["pressure"],
        "throttle": f.throttle.u, "vac": bool(f.vac_open), "pump": "pump_stop" not in f.faults, "scrubber": "exhaust_fail" not in f.faults,
        "cyl": bool(tool.cabinet.cylinder_open), "av": bool(tool.cabinet.av_open), "efs": bool(tool.cabinet.efs_tripped), "sv": bool(f.sih4_valve),
        "cab_door": bool(tool.cabinet.door_open), "psig": tool.cabinet.pressure_psig, "mass": tool.cabinet.mass_kg, "ppm": tool.cabinet.ppm,
        "guide": g, "util": {"cooling": tool.cabinet.cooling, "exhaust": tool.cabinet.tool_exhaust, "n2": tool.cabinet.n2_psig, "cda": tool.cabinet.cda_psig},
        "lims": {"mass": 10.0, "psig": 1500.0, "psig_low": c.cylinder_change_psig, "ppm_warn": c.gas_warn_ppm, "ppm_trip": c.gas_trip_ppm,
                 "cooling": [c.cooling_low, c.cooling_normal], "exhaust": [c.tool_exhaust_low, c.tool_exhaust_normal], "n2": [c.n2_low_psig, c.n2_normal_psig],
                 "cda": [c.cda_low_psig, c.cda_normal_psig]},
        "applied": {"sih4_sccm": f.recipe.sih4_sccm, "temperature_C": f.recipe.temperature_C, "pressure_mTorr": f.recipe.pressure_mTorr, "dep_time_s": f.recipe.dep_time_s,
                    "zone_offset_C": list(f.recipe.zone_offset_C)},
        "spark": {"t": [x[0] for x in h], "p": [x[1] for x in h], "zones": [[x[2 + i] for x in h] for i in range(5)], "sih4": [x[7] for x in h], "n2": [x[8] for x in h]},
    }

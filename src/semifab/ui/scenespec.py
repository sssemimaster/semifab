"""5단계 3D 장면의 사양: 치수, 부품 이름, 배치. docs/phase5_preregistration.md.

3D 쪽(JS)은 여기서 받은 값으로 그리기만 한다. 모든 치수는 mm.
- `conf`: "[자료]" 는 엔진이 이미 쓰는 값(출처 키가 있음), "[가정]" 은 정한 값(근거가 있으면 `source` 에 data/ 의 키).
- 실제 장비 도면이 아니다. 화면에 이 사실을 항상 표시한다.
"""

from __future__ import annotations

from semifab import deposition as dp
from semifab.equipment.config import BOAT_SLOTS, MONITOR_SLOTS, EquipmentConfig, slot_kind

BANNER = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."
NOTE = "3D 장면의 치수는 실제 장비 도면이 아니라 문헌의 대략값과 정한 값입니다([가정]). 장비 상태와 물리는 파이썬 엔진이 계산하고, 이 화면은 그 결과를 그리기만 합니다."


def _d(value: float, unit: str, conf: str, note: str, source: str | None = None) -> dict:
    return {"value": value, "unit": unit, "conf": conf, "source": source, "note": note}


def dims() -> dict[str, dict]:
    g = dp.geometry()
    pitch = g.wafer_pitch_m * 1000.0
    eng = "엔진 값"
    D = {
        # ---- 엔진에서 온 값
        "wafer_radius": _d(g.wafer_radius_m * 1000.0, "mm", "[자료]", "300 mm 웨이퍼 반지름", "ul_vertical_300mm_teos"),
        "boat_slots": _d(BOAT_SLOTS, "개", "[자료]", f"{eng}: 보트 칸 수(1번이 맨 아래)"),
        "wafer_pitch": _d(round(pitch, 3), "mm", "[자료]", "보트 웨이퍼 간격(문헌 3~5 mm·10 mm 사이)", "ul_vertical_300mm_teos"),
        "tube_inner_radius": _d(g.tube_radius_m * 1000.0, "mm", "[자료]", "반응관 안 반지름", "weerts_thesis_1995"),
        "heater_zones": _d(5, "개", "[자료]", f"{eng}: 히터 구역 수(문헌 예: 3구역·5구역)", "tel_alpha8_heater_zone_count"),
        "load_ports": _d(EquipmentConfig().load_ports, "개", "[자료]", f"{eng}: 로드포트 수"),
        # ---- 정한 값 (가정)
        "wafer_thickness_visual": _d(1.6, "mm", "[가정]", "표시용 웨이퍼 두께(실제 0.775 mm 보다 일부러 두껍게)"),
        "tube_wall": _d(6.0, "mm", "[가정]", "석영 외관 벽 두께"),
        "liner_inner_radius": _d(180.0, "mm", "[가정]", "석영 내관(라이너) 안 반지름"),
        "liner_wall": _d(4.0, "mm", "[가정]", "라이너 벽 두께"),
        "tube_height": _d(1300.0, "mm", "[가정]", "외관 높이(둥근 윗면 포함)"),
        "boat_rod_radius": _d(6.0, "mm", "[가정]", "보트 기둥 반지름"),
        "boat_rod_center_radius": _d(165.0, "mm", "[가정]", "보트 기둥 중심의 반지름 위치"),
        "boat_ledge": _d(14.0, "mm", "[가정]", "웨이퍼 받침턱이 안쪽으로 나온 길이"),
        "pedestal_height": _d(300.0, "mm", "[가정]", "보트 아래 단열 받침 높이"),
        "heater_zone_height": _d(250.0, "mm", "[가정]", "히터 구역 하나의 높이"),
        "heater_inner_radius": _d(225.0, "mm", "[가정]", "히터 안쪽 반지름"),
        "heater_outer_radius": _d(340.0, "mm", "[가정]", "히터 바깥 반지름"),
        "manifold_height": _d(130.0, "mm", "[가정]", "스테인리스 매니폴드 높이"),
        "manifold_outer_radius": _d(260.0, "mm", "[가정]", "매니폴드 바깥 반지름"),
        "flange_y": _d(1800.0, "mm", "[가정]", "매니폴드 아래 면 높이(실 캡이 닿는 곳)"),
        "elevator_low_y": _d(300.0, "mm", "[가정]", "보트를 내렸을 때 실 캡 윗면 높이(웨이퍼 옮기는 자리)"),
        "frame_w": _d(2200.0, "mm", "[가정]", "장비 외장 폭"),
        "frame_d": _d(2900.0, "mm", "[가정]", "장비 외장 깊이"),
        "frame_h": _d(3500.0, "mm", "[가정]", "장비 외장 높이"),
        "lower_chamber_h": _d(1700.0, "mm", "[가정]", "아래쪽 이송실 높이"),
        "foup_w": _d(390.0, "mm", "[가정]", "FOUP 폭"),
        "foup_d": _d(400.0, "mm", "[가정]", "FOUP 깊이"),
        "foup_h": _d(335.0, "mm", "[가정]", "FOUP 높이(윗면 로봇 손잡이 제외)"),
        "foup_slots": _d(25, "개", "[가정]", "FOUP 하나에 들어가는 웨이퍼 수"),
        "load_port_datum_y": _d(900.0, "mm", "[가정]", "로드포트 기준면 높이(SEMI E15.1 에 약 900 mm)", "semi_e15_1_load_port_datum_height"),
        "load_port_width": _d(505.0, "mm", "[가정]", "로드포트 하나의 폭(약)", "semi_e15_1_load_port_width"),
        "robot_reach": _d(560.0, "mm", "[가정]", "웨이퍼 이송기 포크가 뻗는 길이"),
        "cabinet_w": _d(800.0, "mm", "[가정]", "가스 캐비닛 폭"),
        "cabinet_d": _d(700.0, "mm", "[가정]", "가스 캐비닛 깊이"),
        "cabinet_h": _d(2000.0, "mm", "[가정]", "가스 캐비닛 높이"),
    }
    return D


# 부품 식별자 → (이름, 한 줄 설명, 묶음). 시험(F5·F7)과 화면이 같은 표를 쓴다.
PARTS: list[tuple[str, str, str, str]] = [
    ("frame", "장비 외장", "장비 전체를 둘러싼 틀과 덮개입니다.", "외장"),
    ("tube.outer", "석영 외관", "반응이 일어나는 둥근 석영 관입니다. 안은 진공입니다.", "반응로"),
    ("tube.inner", "석영 내관", "외관 안쪽의 얇은 관으로, 가스 흐름 길을 만듭니다.", "반응로"),
    ("heater.z1", "히터 1구역(아래)", "가장 아래 가열 구역입니다.", "히터"),
    ("heater.z2", "히터 2구역", "아래에서 두 번째 가열 구역입니다.", "히터"),
    ("heater.z3", "히터 3구역(가운데)", "가운데 가열 구역입니다.", "히터"),
    ("heater.z4", "히터 4구역", "위에서 두 번째 가열 구역입니다.", "히터"),
    ("heater.z5", "히터 5구역(위)", "가장 위 가열 구역입니다.", "히터"),
    ("manifold", "매니폴드", "반응관 아래의 스테인리스 받침으로 가스 주입구와 배기구가 달려 있습니다.", "반응로"),
    ("sealcap", "실 캡", "보트를 올려 반응관 아래를 막는 뚜껑입니다.", "반응로"),
    ("shutter", "노구 셔터", "보트가 내려와 있을 때 반응관 아래를 가려 주는 문입니다.", "반응로"),
    ("boat", "웨이퍼 보트", "웨이퍼를 120칸에 세로로 꽂아 두는 탄화규소 받침입니다.", "보트"),
    ("wafers", "웨이퍼", "보트와 FOUP 안의 웨이퍼 150장입니다.", "보트"),
    ("elevator", "보트 엘리베이터", "보트를 반응관 안팎으로 올리고 내립니다.", "이송"),
    ("robot", "웨이퍼 이송기", "FOUP 과 보트 사이에서 웨이퍼를 포크로 옮깁니다.", "이송"),
    ("handler", "FOUP 이송 장치", "FOUP 을 로드포트, 보관 선반, 오프너 사이로 옮깁니다.", "이송"),
    ("loadport.1", "로드포트 1", "FOUP 을 장비에 올리고 내리는 자리입니다.", "캐리어"),
    ("loadport.2", "로드포트 2", "FOUP 을 장비에 올리고 내리는 자리입니다.", "캐리어"),
    ("opener", "FOUP 오프너", "FOUP 문을 열어 웨이퍼 이송기가 접근하게 합니다.", "캐리어"),
    ("stocker", "보관 선반", "FOUP 을 임시로 보관하는 선반입니다.", "캐리어"),
    ("cabinet", "가스 캐비닛", "SiH4 가스통과 밸브, 압력계가 들어 있습니다.", "공급"),
    ("tower", "신호등", "장비 상태를 색으로 알려 줍니다.", "표시"),
    ("pump", "진공 펌프", "반응관 안을 진공으로 만듭니다.", "공급"),
]

# 장면 배치(중심 좌표 mm, x 오른쪽, y 위, z 앞쪽). 반응관 축이 x=0, z=0.
def layout() -> dict[str, dict]:
    d = {k: v["value"] for k, v in dims().items()}
    fw, fd = d["frame_w"], d["frame_d"]
    return {
        "frame": {"box": [-fw / 2, 0.0, -fd * 0.40, fw / 2, d["frame_h"], fd * 0.60]},
        "robot": {"pos": [0.0, 0.0, 700.0]},
        "opener": {"pos": [800.0, 0.0, 700.0]},
        "stocker": {"pos": [-900.0, 0.0, 700.0]},
        "loadport.1": {"pos": [-430.0, 0.0, fd * 0.60 - 0.0]},
        "loadport.2": {"pos": [430.0, 0.0, fd * 0.60 - 0.0]},
        "cabinet": {"pos": [fw / 2 + 700.0, 0.0, -300.0]},
        "pump": {"pos": [-fw / 2 - 600.0, 0.0, -600.0]},
    }


def foup_homes() -> dict[str, list[float]]:
    """미리 보기 상태에서 FOUP 6개가 놓이는 자리(5C 에서 엔진 상태로 바뀐다)."""
    return {}


def spec() -> dict:
    ds = dims()
    return {
        "banner": BANNER,
        "note": NOTE,
        "dims": ds,
        "parts": [{"id": i, "name": n, "desc": t, "group": g} for i, n, t, g in PARTS],
        "layout": layout(),
        "monitor_slots": list(MONITOR_SLOTS),
        "slot_kinds": [slot_kind(i + 1) for i in range(BOAT_SLOTS)],
        "heater_color_stops": HEATER_COLOR_STOPS,
        "preview": True,
    }


# 히터 온도(°C) → 색 단계. 단계 번호는 F1 이 장면 값과 엔진 값을 비교하는 데 쓴다(5C).
HEATER_COLOR_STOPS = [25.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 650.0, 700.0]


def heater_bucket(temp_c: float) -> int:
    """0(상온)–9(700 °C 이상)."""
    n = 0
    for i, t in enumerate(HEATER_COLOR_STOPS):
        if temp_c >= t:
            n = i + 1
    return min(n, 9)


# ---------------------------------------------------------------------- 5C: 엔진 상태 → 장면 상태 (읽기만 함)
def state(session) -> dict:
    """장면이 그릴 상태. 엔진을 바꾸지 않는다(읽기 전용). 규칙은 docs/phase5c_preregistration.md 1절."""
    f, tool = session.furnace, session.tool
    hdr = session.header()
    r = tool.robot
    move = None
    if r.move is not None:
        m = r.move
        move = {"op": m["op"], "carrier": m["carrier"], "src": list(m["src"]), "dst": list(m["dst"]),
                "progress": min(1.0, m["elapsed"] / tool.cfg.move_s), "wafers": list(tool.fork)}
    carriers = []
    for c in sorted(tool.carriers.values(), key=lambda c: (c.order, c.id)):
        carriers.append({"id": c.id, "kind": c.kind, "state": c.state, "order": c.order, "slots": list(c.slots)})
    temps = [t - 273.15 for t in f.thermal.T]
    return {
        "t": f.t, "state_code": f.state, "lamp": hdr["lamp"],
        "boat_pos": f.boat.pos, "boat_travel": f.cfg.boat_travel,
        "shutter_closed": f.boat.pos <= 0.0,
        "heater_C": temps, "heater_bucket": [heater_bucket(t) for t in temps],
        "robot": {"state": r.state, "move": move}, "fork": list(tool.fork),
        "boat": list(tool.boat), "carriers": carriers,
        "limits": {"load_ports": tool.cfg.load_ports, "openers": tool.cfg.openers, "stocker": tool.cfg.stocker,
                   "carrier_slots": tool.cfg.carrier_slots, "forks": tool.cfg.forks, "move_s": tool.cfg.move_s},
    }

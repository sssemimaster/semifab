"""5단계 3D 장면의 사양: 치수, 부품 이름, 배치. docs/phase5_preregistration.md.

3D 쪽(JS)은 여기서 받은 값으로 그리기만 한다. 모든 치수는 mm.
- `conf`: "[자료]" 는 엔진이 이미 쓰는 값(출처 키가 있음), "[가정]" 은 정한 값(근거가 있으면 `source` 에 data/ 의 키).
- 실제 장비 도면이 아니다. 화면에 이 사실을 항상 표시한다.
"""

from __future__ import annotations

from semifab import deposition as dp
from semifab.equipment.config import BOAT_SLOTS, MONITOR_SLOTS, EquipmentConfig, slot_kind
from semifab.ui import fieldview, guide

BANNER = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."
NOTE = "입체 장면의 치수는 실제 장비 도면이 아니라 문헌의 대략값과 정한 값입니다([가정]). 장비 상태와 물리는 파이썬 엔진이 계산하고, 이 화면은 그 결과를 그리기만 합니다."


def _d(value: float, unit: str, conf: str, note: str, source: str | None = None) -> dict:
    return {"value": value, "unit": unit, "conf": conf, "source": source, "note": note}


_DIMS_CACHE: dict[str, dict] | None = None


def dims() -> dict[str, dict]:
    """치수표. 자료 파일에서 읽는 값이라 한 번만 계산한다(5G-1: spec() 이 세 번 읽던 것을 한 번으로 — 같은 값)."""
    global _DIMS_CACHE
    if _DIMS_CACHE is None:
        _DIMS_CACHE = _build_dims()
    return {k: dict(v) for k, v in _DIMS_CACHE.items()}


def _build_dims() -> dict[str, dict]:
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
        "load_port_datum_y": _d(900.0, "mm", "[가정]", "로드포트 기준면 높이(SEMI 로드포트 표준에 약 900 mm)", "semi_e15_1_load_port_datum_height"),
        "load_port_width": _d(505.0, "mm", "[가정]", "로드포트 하나의 폭(약)", "semi_e15_1_load_port_width"),
        "robot_reach": _d(560.0, "mm", "[가정]", "웨이퍼 이송기 포크가 뻗는 길이"),
        "cabinet_w": _d(800.0, "mm", "[가정]", "가스 캐비닛 폭"),
        "cabinet_d": _d(700.0, "mm", "[가정]", "가스 캐비닛 깊이"),
        "cabinet_h": _d(2000.0, "mm", "[가정]", "가스 캐비닛 높이"),
        "console_w": _d(420.0, "mm", "[가정]", "조작 모니터 폭"),
        "console_h": _d(310.0, "mm", "[가정]", "조작 모니터 높이"),
        "console_d": _d(60.0, "mm", "[가정]", "조작 모니터 두께"),
        "console_y": _d(1450.0, "mm", "[가정]", "조작 모니터 중심 높이(선 사람 눈높이 근처)"),
        "emo_base_radius": _d(62.0, "mm", "[가정]", "비상 정지 버튼 노란 받침 반지름"),
        "emo_button_radius": _d(42.0, "mm", "[가정]", "비상 정지 버튼 빨간 머리 반지름"),
        "emo_y": _d(1100.0, "mm", "[가정]", "비상 정지 버튼 중심 높이"),
        # ---- 5G-1 (docs/phase5g_preregistration.md): 세부 구조. 모양은 특허 도면의 구조 개념, 치수는 모두 정한 값
        "injector_radius": _d(18.0, "mm", "[가정]", "가스 주입관 바깥 반지름"),
        "injector_height": _d(1080.0, "mm", "[가정]", "가스 주입관 높이(내관 안)"),
        "tc_sheath_radius": _d(16.0, "mm", "[가정]", "프로파일 열전대 칼집 바깥 반지름"),
        "tc_spike_tip_radius": _d(205.0, "mm", "[가정]", "스파이크 열전대 끝점의 반지름 위치(반응관 중심에서)"),
        "tc_spike_angle": _d(200.0, "°", "[가정]", "스파이크 열전대 방위각(앞쪽 열린 면에서 돌아간 각)"),
        "cooling_duct_radius": _d(110.0, "mm", "[가정]", "히터 냉각 공기 덕트 반지름"),
        "blower_w": _d(400.0, "mm", "[가정]", "냉각 송풍기 상자 폭"),
        "motor_radius": _d(55.0, "mm", "[가정]", "보트 회전 모터 반지름"),
        "cabinet_door_open_deg": _d(100.0, "°", "[가정]", "가스 캐비닛 문이 열렸을 때 각도"),
        "cabinet_gauge_full_sih4": _d(2000.0, "psig", "[가정]", "SiH4 용기 압력계 눈금 끝"),
        "cabinet_gauge_full_n2": _d(100.0, "psig", "[가정]", "N2 압력계 눈금 끝"),
        "cabinet_gauge_full_cda": _d(150.0, "psig", "[가정]", "압축공기 압력계 눈금 끝"),
        "trap_radius": _d(140.0, "mm", "[가정]", "수냉 트랩 반지름"),
        "trap_height": _d(520.0, "mm", "[가정]", "수냉 트랩 높이"),
        "throttle_radius": _d(75.0, "mm", "[가정]", "스로틀 밸브 몸체 반지름"),
        "vacgauge_radius": _d(60.0, "mm", "[가정]", "진공 압력계 지름의 절반"),
        "vacgauge_log_lo": _d(-1.0, "상용로그 Pa", "[가정]", "진공 압력계 눈금 시작(0.1 Pa)"),
        "vacgauge_log_hi": _d(5.0, "상용로그 Pa", "[가정]", "진공 압력계 눈금 끝(10만 Pa)"),
        "opener_door_travel": _d(220.0, "mm", "[가정]", "오프너 문판이 FOUP 문과 함께 안으로 들어가는 거리"),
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
    ("emo", "비상 정지 버튼", "누르면 장비가 즉시 안전한 상태로 멈춥니다. 돌려서 풀 때까지 눌린 채로 있습니다.", "표시"),
    ("console", "조작 모니터", "장비에 명령을 내리는 화면입니다. 초기화, 레시피 선택, 시작, 정지 같은 명령 버튼이 있습니다.", "표시"),
    ("pump", "진공 펌프", "반응관 안을 진공으로 만듭니다.", "공급"),
    # ---- 5G-1
    ("injector", "가스 주입관", "내관 안을 세로로 올라가는 가는 석영 관으로, 높이마다 뚫린 구멍으로 SiH4 를 고르게 뿌립니다.", "반응로"),
    ("tc.sheath", "열전대 칼집", "내관 안 프로파일 열전대의 석영 칼집과, 히터 쪽에서 끝이 들어오는 스파이크 열전대 5개입니다.", "반응로"),
    ("tc.box", "열전대 단자함", "열전대에서 나온 도선을 모아 제어기로 보내는 상자입니다.", "히터"),
    ("heater.power", "히터 전력 단자", "히터 구역 5개에 전력을 넣는 단자입니다. 전력이 들어가는 구역의 표시등이 켜집니다.", "히터"),
    ("heater.cooling", "냉각 공기 덕트", "히터 식힐 때 공기를 보내는 송풍기와 위로 내보내는 덕트입니다.", "히터"),
    ("pedestal.motor", "보트 회전 모터", "실 캡 아래에서 보트를 천천히 돌리는 모터입니다. 실 캡과 함께 오르내립니다.", "반응로"),
    ("cabinet.door", "캐비닛 문", "가스 캐비닛 앞문입니다. 열면 안의 가스 패널이 보입니다.", "공급"),
    ("cabinet.panel", "가스 패널", "SiH4·N2·압축공기 가스 줄의 밸브, 조절기, 필터, 유량 조절기(MFC)와 압력계가 모인 판입니다.", "공급"),
    ("trap", "수냉 트랩", "배기 가스 속 고체 부산물을 식혀서 잡아 밸브와 펌프에 붙지 않게 합니다.", "공급"),
    ("throttle", "스로틀 밸브", "배기 길의 열림 정도로 반응관 압력을 맞추는 밸브입니다.", "공급"),
    ("vacgauge", "진공 압력계", "반응관 안 압력을 로그 눈금으로 보여 주는 계기입니다.", "공급"),
    ("opener.door", "오프너 문", "FOUP 문을 떼어 안쪽으로 가져가는 판입니다. FOUP 이 열리면 안쪽으로 들어갑니다.", "캐리어"),
]

# 근거 기록: 새 부품이 따른 구조 개념의 출처 키(data/sources.yaml). 값 출처가 아니다.
BASIS: dict[str, list[str]] = {
    "injector": ["us12467141_injector_reaction_chamber", "us6027569_lpcvd_gas_injection", "us10883175_vertical_furnace_liner"],
    "tc.sheath": ["us6692249_hot_liner_fixture", "us5171972_heat_treating_furnace", "us6197373_lpcvd_gas_injection_methods", "us5676869_vertical_heat_treatment_apparatus"],
    "tc.box": ["us6692249_hot_liner_fixture", "us5171972_heat_treating_furnace", "us6197373_lpcvd_gas_injection_methods", "us5676869_vertical_heat_treatment_apparatus"],
    "heater.power": ["us5171972_heat_treating_furnace", "us7974525_heat_processing_furnace_cooling_air"],
    "heater.cooling": ["us5249960_forced_cooling_apparatus", "us9099507_vertical_heat_treatment_cooling", "us7974525_heat_processing_furnace_cooling_air"],
    "pedestal.motor": ["us10883175_vertical_furnace_liner"],
    "cabinet.door": ["tempress_gas_cabinet_manual_arizona"],
    "cabinet.panel": ["tempress_gas_cabinet_manual_arizona"],
    "trap": ["us6937963_lpcvd_water_cooled_trap", "us6909993_lpcvd_gas_supply_mfc", "us7305275_silane_lpcvd_gate_valve"],
    "throttle": ["us6937963_lpcvd_water_cooled_trap", "us6909993_lpcvd_gas_supply_mfc", "us7305275_silane_lpcvd_gate_valve"],
    "vacgauge": ["us6937963_lpcvd_water_cooled_trap", "us6909993_lpcvd_gas_supply_mfc", "us7305275_silane_lpcvd_gate_valve"],
    "opener.door": ["us12087606_efem_bottom_purge", "us11348814_transfer_abnormality_mapping"],
}


def ports() -> dict[str, list[float]]:
    """매니폴드 포트 5개와 스파이크 열전대 끝점 5개(장면 mm). docs/phase5g_preregistration.md 2절의 표."""
    import math

    d = {k: v["value"] for k, v in dims().items()}
    R, man_y = d["manifold_outer_radius"], d["flange_y"]
    tube_base = man_y + d["manifold_height"]
    out = {
        "inject": [-R, man_y + 70.0, -120.0],
        "exhaust": [R, man_y + 62.0, -60.0],
        "tc.profile": [-R * math.sin(math.radians(45)), man_y + 80.0, -R * math.cos(math.radians(45))],
        "pressure": [R * math.sin(math.radians(60)), man_y + 100.0, -R * math.cos(math.radians(60))],
        "purge": [-R * math.sin(math.radians(30)), man_y + 40.0, R * math.cos(math.radians(30))],
    }
    a = math.radians(d["tc_spike_angle"])
    for k in range(1, 6):
        y = tube_base + 30.0 + d["heater_zone_height"] * (k - 1) + d["heater_zone_height"] / 2
        out[f"tc.spike.{k}"] = [d["tc_spike_tip_radius"] * math.sin(a), y, d["tc_spike_tip_radius"] * math.cos(a)]
    return out

# 장면 배치(중심 좌표 mm, x 오른쪽, y 위, z 앞쪽). 반응관 축이 x=0, z=0.
def layout() -> dict[str, dict]:
    d = {k: v["value"] for k, v in dims().items()}
    fw, fd = d["frame_w"], d["frame_d"]
    return {
        "frame": {"box": [-fw / 2, 0.0, -fd * 0.40, fw / 2, d["frame_h"], fd * 0.60]},
        "robot": {"pos": [0.0, 0.0, 700.0]},
        "opener": {"pos": [800.0, 0.0, 700.0]},
        "stocker": {"pos": [-940.0, 0.0, 700.0]},
        "loadport.1": {"pos": [-430.0, 0.0, fd * 0.60 - 0.0]},
        "loadport.2": {"pos": [430.0, 0.0, fd * 0.60 - 0.0]},
        "cabinet": {"pos": [fw / 2 + 700.0, 0.0, -300.0]},
        "pump": {"pos": [-fw / 2 - 600.0, 0.0, -600.0]},
        # 조작자 쪽(앞) 오른쪽: 받침대 팔에 조작 모니터, 그 아래 비상 정지 버튼
        "console": {"pos": [900.0, d["console_y"], fd * 0.60 + 190.0]},
        "emo": {"pos": [900.0, d["emo_y"], fd * 0.60 + 40.0]},
        # 5G-1: 배기 계통(매니폴드 배기구 → 트랩 → 스로틀 → 펌프). 장비 뒤 오른쪽 구석
        "trap": {"pos": [760.0, 1200.0, -420.0]},
        "throttle": {"pos": [760.0, 700.0, -420.0]},
        "vacgauge": {"pos": [560.0, 1760.0, -300.0]},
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
        "ports": ports(),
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
def plant(session) -> dict:
    """5G-1: 새 부품이 읽는 엔진 값(읽기 전용). 화면은 이 값에서 규칙대로 움직임만 계산한다."""
    f, cab = session.furnace, session.tool.cabinet
    return {
        "cab_door": bool(cab.door_open), "cab_cyl": bool(cab.cylinder_open), "cab_av": bool(cab.av_open),
        "psig": {"sih4": float(cab.pressure_psig), "n2": float(cab.n2_psig), "cda": float(cab.cda_psig)},
        "mfc": {"sih4": [float(f.mfc_sih4.flow), float(f.mfc_sih4.full_scale)], "n2": [float(f.mfc_n2.flow), float(f.mfc_n2.full_scale)]},
        "throttle_u": float(f.throttle.u), "chamber_Pa": float(f.chamber.P),
        "power": [float(x) for x in f.power],
        # 5G-2: 값 표시용 읽기 전용 값
        "cooling": float(cab.cooling), "tool_exhaust": float(cab.tool_exhaust), "ppm": float(cab.ppm),
        "mfc_set": float(f.mfc_sih4.setpoint), "mfc_age": float(f.t - f.mfc_sih4.changed_at), "sih4_valve": bool(f.sih4_valve),
    }


_WAFER_CACHE: dict = {}


def wafer_temperature_state(session) -> dict | None:
    """5J-1: 스위치 켜짐이면 슬롯별 웨이퍼 온도(엔진 계산값)와 가설 변형 범위. 꺼짐이면 None(열 보기는 기존 보간).
    장면 표시용이라 구역 온도를 1 K 단위로 묶어 한 번만 계산한다. 엔진 상태는 읽기만 한다."""
    if not getattr(session, "wafer_layer", False):
        return None
    from semifab import deposition as dp
    from semifab import wafer_temperature as wt

    key = tuple(round(w) for w in session.furnace.thermal.W)
    hit = _WAFER_CACHE.get(key)
    if hit is None:
        try:
            rg = wt.variant_range([float(w) for w in key], wt.LayerParams(pitch_m=dp.geometry().wafer_pitch_m))
            f = rg["base"]
            hit = {"T_C": [round(float(t) - 273.15, 3) for t in f.wafer_T_K],
                   "T_min_C": [round(float(t) - 273.15, 3) for t in rg["T_min_K"]],
                   "T_max_C": [round(float(t) - 273.15, 3) for t in rg["T_max_K"]],
                   "tag": f.tag.label, "bath_C": [k - 273.15 for k in key]}
        except Exception as exc:  # 조용히 넘기지 않고 이유를 화면에 보인다
            hit = {"error": f"{type(exc).__name__}: {exc}"}
        _WAFER_CACHE.clear()
        _WAFER_CACHE[key] = hit
    return hit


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
    pl = plant(session)
    idx = _ctl_index(session)
    return {
        "t": f.t, "state_code": f.state, "lamp": hdr["lamp"], "emo": bool(session.tool.cabinet.emo),
        "boat_pos": f.boat.pos, "boat_travel": f.cfg.boat_travel,
        "shutter_closed": f.boat.pos <= 0.0,
        "heater_C": temps, "heater_bucket": [heater_bucket(t) for t in temps],
        "robot": {"state": r.state, "move": move}, "fork": list(tool.fork),
        "boat": list(tool.boat), "carriers": carriers,
        "plant": pl,
        "wafer_T": wafer_temperature_state(session),
        # 5K: 정밀 엔진의 지금 값(고장 진단 연습 중에는 잠금)
        **({"field": None if session.training.locked else fieldview.scene(session)} if f.field is not None else {}),
        # 5G-2 (docs/phase5g2_preregistration.md 2절): 안내·점검표·경보·값 표시. 모두 엔진을 읽기만 한다
        "guide": guide.next_step(session, idx), "checklist": guide.checklist(session, idx),
        "alarms": guide.alarm_cards(session), "badges": guide.badges(session, pl, temps),
        "limits": {"load_ports": tool.cfg.load_ports, "openers": tool.cfg.openers, "stocker": tool.cfg.stocker,
                   "carrier_slots": tool.cfg.carrier_slots, "forks": tool.cfg.forks, "move_s": tool.cfg.move_s},
    }


# ---------------------------------------------------------------------- 5D-1: 부품 정보 패널 (docs/phase5d_preregistration.md 1절)
# 부품 → 4C 화면 행. 값 문자열은 4C 화면 모델(session.view)에서 그대로 가져온다(JS 가 다시 만들지 않음).
_ZONES = ["U", "CU", "C", "CL", "L"]  # 위 → 아래
PART_ROWS: dict[str, list[str]] = {
    "heater.z1": ["main.zone.L.temp", "main.zone.L.set"],
    "heater.z2": ["main.zone.CL.temp", "main.zone.CL.set"],
    "heater.z3": ["main.zone.C.temp", "main.zone.C.set"],
    "heater.z4": ["main.zone.CU.temp", "main.zone.CU.set"],
    "heater.z5": ["main.zone.U.temp", "main.zone.U.set"],
    "tube.outer": ["main.pressure", "gas.pressure"],
    "tube.inner": ["main.pressure", "gas.pressure"],
    "manifold": ["gas.pressure", "gas.throttle", "gas.vac"],
    "sealcap": ["main.boat.pos", "main.boat.door"],
    "boat": ["main.boat.pos", "main.boat.door", "transport.boat.count"],
    "wafers": ["main.boat.pos", "main.boat.door", "transport.boat.count"],
    "shutter": ["main.boat.pos", "main.boat.door"],
    "elevator": ["main.boat.pos"],
    "robot": ["transport.robot.state", "transport.robot.move", "transport.robot.moves", "transport.robot.time"],
    "handler": ["transport.robot.state"],
    "cabinet": ["cabinet.mass", "cabinet.pressure", "cabinet.ppm", "cabinet.door", "cabinet.cylinder"],
    "pump": ["gas.pump", "gas.scrubber", "gas.leak"],
    "frame": ["utility.cooling", "utility.exhaust", "utility.n2", "utility.cda"],
    "tower": ["header.state", "header.alarm", "header.warn"],
    "emo": ["utility.emo"],
    "console": ["header.state", "header.alarm", "header.warn"],
    # 5G-1
    "injector": ["gas.sih4.flow", "gas.n2.flow"],
    "tc.sheath": ["main.zone.L.temp", "main.zone.CL.temp", "main.zone.C.temp", "main.zone.CU.temp", "main.zone.U.temp"],
    "tc.box": ["main.zone.L.temp", "main.zone.CL.temp", "main.zone.C.temp", "main.zone.CU.temp", "main.zone.U.temp"],
    "heater.power": ["main.zone.L.set", "main.zone.CL.set", "main.zone.C.set", "main.zone.CU.set", "main.zone.U.set"],
    "heater.cooling": ["utility.exhaust"],
    "pedestal.motor": ["main.boat.pos", "main.boat.door"],
    "cabinet.door": ["cabinet.door"],
    "cabinet.panel": ["cabinet.cylinder", "cabinet.av", "cabinet.pressure", "utility.n2", "utility.cda", "main.sih4.flow", "main.n2.flow"],
    "trap": ["gas.pump", "gas.scrubber", "utility.cooling"],
    "throttle": ["gas.throttle"],
    "vacgauge": ["gas.pressure"],
}
PART_DIMS: dict[str, list[str]] = {
    "frame": ["frame_w", "frame_d", "frame_h", "lower_chamber_h"],
    "tube.outer": ["tube_inner_radius", "tube_wall", "tube_height"],
    "tube.inner": ["liner_inner_radius", "liner_wall"],
    "heater.z1": ["heater_inner_radius", "heater_outer_radius", "heater_zone_height", "heater_zones"],
    "heater.z2": ["heater_inner_radius", "heater_outer_radius", "heater_zone_height", "heater_zones"],
    "heater.z3": ["heater_inner_radius", "heater_outer_radius", "heater_zone_height", "heater_zones"],
    "heater.z4": ["heater_inner_radius", "heater_outer_radius", "heater_zone_height", "heater_zones"],
    "heater.z5": ["heater_inner_radius", "heater_outer_radius", "heater_zone_height", "heater_zones"],
    "manifold": ["manifold_height", "manifold_outer_radius", "flange_y"],
    "sealcap": ["flange_y", "elevator_low_y"],
    "boat": ["boat_slots", "wafer_pitch", "boat_rod_radius", "boat_rod_center_radius", "boat_ledge", "pedestal_height"],
    "wafers": ["wafer_radius", "wafer_thickness_visual", "wafer_pitch"],
    "elevator": ["elevator_low_y", "flange_y"],
    "robot": ["robot_reach"],
    "loadport.1": ["load_port_datum_y", "load_port_width", "load_ports"],
    "loadport.2": ["load_port_datum_y", "load_port_width", "load_ports"],
    "foup": ["foup_w", "foup_d", "foup_h", "foup_slots"],
    "cabinet": ["cabinet_w", "cabinet_d", "cabinet_h"],
    "console": ["console_w", "console_h", "console_d", "console_y"],
    "emo": ["emo_base_radius", "emo_button_radius", "emo_y"],
    "injector": ["injector_radius", "injector_height"],
    "tc.sheath": ["tc_sheath_radius", "tc_spike_tip_radius", "tc_spike_angle"],
    "tc.box": ["tc_spike_tip_radius", "tc_spike_angle"],
    "heater.power": ["heater_zone_height", "heater_outer_radius"],
    "heater.cooling": ["cooling_duct_radius", "blower_w"],
    "pedestal.motor": ["motor_radius", "pedestal_height"],
    "cabinet.door": ["cabinet_w", "cabinet_h", "cabinet_door_open_deg"],
    "cabinet.panel": ["cabinet_gauge_full_sih4", "cabinet_gauge_full_n2", "cabinet_gauge_full_cda"],
    "trap": ["trap_radius", "trap_height"],
    "throttle": ["throttle_radius"],
    "vacgauge": ["vacgauge_radius", "vacgauge_log_lo", "vacgauge_log_hi"],
    "opener.door": ["opener_door_travel", "foup_w"],
}
_HEADER_ROWS = {
    "header.state": ("st-state", "장비 상태"),
    "header.alarm": ("st-alarm", "경보 수"),
    "header.warn": ("st-warn", "주의 수"),
}
_SCREENS = ("main", "transport", "gas", "cabinet", "utility")


def _row_index(session) -> dict[str, dict]:
    idx: dict[str, dict] = {}
    for scr in _SCREENS:
        for b in session.view(scr)["screen"].get("blocks", []):
            for r in b.get("rows", []) if b.get("type") == "kv" else []:
                idx[r["id"]] = r
            if b.get("type") == "table":  # 반송 화면 FOUP 표: 웨이퍼 장수 칸의 data-id 는 transport.carrier.<id>.count
                for row in b.get("rows", []):
                    for c in row if isinstance(row, list) else row.get("cells", []):
                        if isinstance(c, dict) and c.get("id"):
                            idx[c["id"]] = {"id": c["id"], "label": "웨이퍼(장)", "value": c["text"], "unit": "", "state": None, "conf": None}
    return idx


def part_info(session, part_id: str) -> dict:
    """부품 하나의 정보 패널 내용. 엔진을 바꾸지 않는다. 값 문자열은 4C 화면 행과 같다."""
    spec_parts = {i: (n, t, g) for i, n, t, g in PARTS}
    base = part_id
    carrier = None
    if part_id.startswith("foup."):
        base, carrier = "foup", part_id[5:]
        name, desc, group = "FOUP " + carrier, "웨이퍼를 담은 밀폐 운반 용기입니다.", "캐리어"
    elif part_id in spec_parts:
        name, desc, group = spec_parts[part_id]
    else:
        raise KeyError(part_id)
    idx = _row_index(session)
    hdr = session.header()
    rows: list[dict] = []
    ids: list[str] = list(PART_ROWS.get(part_id, []))
    st = state(session)
    cars = st["carriers"]

    def carrier_rows(sel: list[dict]) -> list[str]:
        return [f"transport.carrier.{c['id']}.count" for c in sel]

    if carrier is not None:
        ids = carrier_rows([c for c in cars if c["id"] == carrier]) or ["transport.robot.state"]
    elif part_id in ("loadport.1", "loadport.2"):
        n = int(part_id[-1]) - 1
        port = sorted([c for c in cars if c["state"] == "PORT"], key=lambda c: c["order"])
        ids = carrier_rows(port[n:n + 1]) or ["transport.robot.state"]
    elif part_id in ("opener", "opener.door"):
        ids = carrier_rows([c for c in cars if c["state"] in ("DOCKED", "OPEN")]) or ["transport.robot.state"]
    elif part_id == "stocker":
        ids = carrier_rows([c for c in cars if c["state"] == "STOCK"]) or ["transport.robot.state"]
    for rid in ids:
        if rid in _HEADER_ROWS:
            dom, label = _HEADER_ROWS[rid]
            val = {"st-state": hdr["state"], "st-alarm": str(hdr["alarm_count"]), "st-warn": str(hdr["warning_count"])}[dom]
            rows.append({"id": rid, "label": label, "value": val, "unit": "", "conf": None, "dom": dom})
        elif rid in idx:
            r = idx[rid]
            rows.append({"id": rid, "label": r["label"], "value": r["value"], "unit": r["unit"], "conf": r.get("conf"), "dom": None})
        else:  # 대응표에 있는데 4C 에 없음 → 시험이 불일치로 센다
            rows.append({"id": rid, "label": rid, "value": None, "unit": "", "conf": None, "dom": None, "missing": True})
    D = dims()
    dd = [{"key": k, "label": D[k]["note"], **{x: D[k][x] for x in ("value", "unit", "conf", "source")}} for k in PART_DIMS.get(base if carrier else part_id, []) if k in D]
    return {"id": part_id, "name": name, "desc": desc, "group": group, "rows": rows, "dims": dd, "banner": BANNER}


def selectable_ids(session) -> list[str]:
    """패널이 있는 부품 식별자(FOUP 은 지금 장면에 있는 것)."""
    ids = [i for i, *_ in PARTS]
    ids += [f"foup.{c['id']}" for c in state(session)["carriers"] if c["state"] != "AWAY"]
    return ids


# ---------------------------------------------------------------------- 5F: 장면에서 직접 조작 (docs/phase5f_preregistration.md 2절)
# 조작 항목은 새로 만들지 않고 4C 화면 모델(session._v_*, session.commands)의 제어 항목을 그대로 가져온다.
# 그래서 이름·켜짐·인자가 표 화면의 버튼과 언제나 같다. 엔진을 바꾸지 않는다.
_OPS_SCREENS = ("transport", "cabinet", "utility", "alarm")
_PLACE_KINDS = ("product", "dummy", "monitor")


def _arg_key(arg) -> str:
    import json
    return json.dumps(arg, sort_keys=True, ensure_ascii=False)


def _ctl_index(session) -> dict[tuple[str, str], dict]:
    idx: dict[tuple[str, str], dict] = {}

    def add(c: dict) -> None:
        idx[(c["id"], _arg_key(c.get("arg")))] = c

    for scr in _OPS_SCREENS:
        for b in getattr(session, f"_v_{scr}")().get("blocks", []):
            if b.get("type") == "controls":
                for c in b["items"]:
                    add(c)
            elif b.get("type") == "table":
                for row in b.get("rows", []):
                    for cell in row if isinstance(row, list) else row.get("cells", []):
                        if isinstance(cell, dict) and "control" in cell:
                            add(cell["control"])
    for c in session.commands():
        add(c)
    return idx


def _carrier_ops(idx: dict, cid: str) -> dict:
    return {"title": f"FOUP {cid}", "items": [c for c in (idx.get(("foup.take", _arg_key(cid))), idx.get(("foup.eject", _arg_key(cid)))) if c]}


def part_ops(session, part_id: str, idx: dict | None = None) -> dict:
    """부품 하나를 눌렀을 때 카드에 뜨는 조작. 항목은 4C 화면의 제어 항목과 완전히 같다(읽기 전용)."""
    idx = idx if idx is not None else _ctl_index(session)
    cars = state(session)["carriers"]
    groups: list[dict] = []
    nav: list[dict] = []

    def get(cid: str, arg=None):
        return idx.get((cid, _arg_key(arg)))

    def grp(title: str, items: list) -> None:
        items = [c for c in items if c]
        if items:
            groups.append({"title": title, "items": items})

    if part_id.startswith("foup."):
        grp(f"FOUP {part_id[5:]}", _carrier_ops(idx, part_id[5:])["items"])
    elif part_id in ("loadport.1", "loadport.2"):
        n = int(part_id[-1]) - 1
        port = sorted([c for c in cars if c["state"] == "PORT"], key=lambda c: c["order"])
        if n < len(port):
            g = _carrier_ops(idx, port[n]["id"])
            grp(g["title"], g["items"])
        else:
            grp("FOUP 올리기", [get("foup.place", {"kind": k}) for k in _PLACE_KINDS])
    elif part_id in ("opener", "opener.door", "stocker"):
        want = ("DOCKED", "OPEN") if part_id != "stocker" else ("STOCK",)
        for c in sorted([c for c in cars if c["state"] in want], key=lambda c: c["order"]):
            g = _carrier_ops(idx, c["id"])
            grp(g["title"], g["items"])
    elif part_id in ("handler", "robot"):
        grp("이송기", [get("robot.recover")])
    elif part_id in ("boat", "wafers"):
        grp("웨이퍼", [get("wafers.recover")])
    elif part_id in ("cabinet", "cabinet.door", "cabinet.panel"):
        grp("문", [get("cab.open_door"), get("cab.close_door")])
        grp("용기 밸브", [get("cab.open_cylinder"), get("cab.close_cylinder")])
        grp("공압 밸브", [get("cab.open_av"), get("cab.close_av")])
        grp("차단", [get("cab.reset")])
    elif part_id == "emo":
        grp("비상 정지", [get("emo.press"), get("emo.release")])
    elif part_id == "tower":
        grp("경보", [get("alarm.ack")])
    elif part_id == "console":
        grp("명령", [get(f"cmd.{c}") for c in ("initialize", "select_recipe", "start", "hold", "resume", "abort", "ack", "reset")])
        nav.append({"screen": "recipe", "label": "레시피 편집 화면 열기"})
    return {"id": part_id, "groups": groups, "nav": nav}


def ops_part_ids(session) -> list[str]:
    """지금 조작 항목이 있는 부품(포인터 올림 표시용)."""
    idx = _ctl_index(session)
    out = []
    for pid in selectable_ids(session):
        o = part_ops(session, pid, idx)
        if o["groups"] or o["nav"]:
            out.append(pid)
    return out

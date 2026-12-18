"""화면에 나오는 한국어 문구. 라틴 글자는 사전 등록 3.5절의 허용 목록 안에서만 쓴다."""

STATE_KO = {
    "INIT": "초기화 전", "IDLE": "대기", "SETUP": "레시피 설정", "READY": "준비 완료", "EXECUTING": "실행 중",
    "PAUSE": "일시 정지", "ALARM_HOLD": "경보 정지", "ABORTING": "중단 중",
}
STATES = tuple(STATE_KO)
CMD_KO = {
    "initialize": "초기화", "select_recipe": "레시피 선택", "start": "시작", "hold": "일시 정지", "resume": "재개",
    "abort": "중단", "ack": "확인", "reset": "리셋",
}
CMDS = tuple(CMD_KO)

STEP_KO = {
    "S01_BOAT_OUT": "보트 하강", "S02_LOAD_WAIT": "장입 대기(자동 반송)", "S03_BOAT_IN": "보트 상승",
    "S04_EVAC1": "1차 배기", "S05_EVAC2": "2차 배기", "S06_EVAC3": "3차 배기", "S07_PURGE": "퍼지",
    "S08_EVACUATE": "배기", "S09_LEAKCHECK": "누설 점검", "S10_EVACUATE2": "재배기", "S11_TEMP_STABILIZE": "온도 안정",
    "S12_SET_GASFLOWS": "가스 유량 설정", "S13_SET_PRESSURE": "압력 설정", "S14_DEPOSIT": "증착",
    "S15_EVACUATE3": "배기", "S16_PURGE2": "퍼지", "S17_EVACUATE4": "배기", "S18_READY_WAIT": "반출 확인 대기",
    "S19_BACKFILL": "백필", "S20_UNLOAD_OUT": "보트 하강(반출)", "S21_UNLOAD_WAIT": "반출 대기(자동 반송)",
    "S22_UNLOAD_IN": "보트 복귀",
    "AB0_SECURE": "안전 확보", "AB1_EVAC": "배기", "AB2_PURGE": "퍼지", "AB3_EVAC": "배기", "AB4_READY": "확인 대기",
    "AB5_BACKFILL": "백필", "IDLE": "대기",
}


def step_label(name: str) -> str:
    code = name.split("_")[0]
    return STEP_KO[name] if name == "IDLE" else f"{code} {STEP_KO[name]}"


ZONE_KO = ("위", "중상", "중앙", "중하", "아래")  # U, CU, C, CL, L
KIND_KO = {"product": "제품", "dummy": "더미", "monitor": "모니터"}
CARRIER_STATE_KO = {"AWAY": "장비 밖", "PORT": "로드포트", "STOCK": "선반", "DOCKED": "오프너(닫힘)", "OPEN": "오프너(열림)"}
ROBOT_STATE_KO = {"IDLE": "대기", "CHARGING": "장착 중", "DISCHARGING": "회수 중", "PAUSED": "멈춤", "FAULT": "이상"}

# 코드 → (이름, 원인, 조치, 심각도)  심각도: 중대 / 정지 / 판정 / 주의
ALARMS = {
    "PUMP_FAIL": ("펌프 이상", "진공 펌프가 멈췄습니다.", "펌프 전원과 배기 배관을 확인한 뒤 재시작하고 리셋하세요.", "중대"),
    "EXHAUST_FAIL": ("배기 처리 이상", "배기 처리 장치가 준비되지 않았습니다.", "스크러버 상태를 확인하세요. 해결 전에는 SiH4 를 열 수 없습니다.", "중대"),
    "OVERTEMP": ("과온", "히터 구역이 허용 온도를 넘었습니다.", "접촉기가 열렸습니다. 원인을 점검하고 중단한 뒤 복구하세요.", "중대"),
    "HEATER_SHORT": ("히터 단락", "히터 전력이 지령보다 계속 큽니다.", "해당 구역 접촉기가 열렸습니다. 히터와 전력 소자를 점검하세요.", "중대"),
    "HEATER_BREAK": ("히터 단선", "히터 전력이 지령에 못 미칩니다.", "해당 구역 히터와 배선을 점검하세요.", "정지"),
    "GAS_LEAK": ("SiH4 누출", "가스 검지기가 차단 농도(5 ppm) 이상을 감지했습니다.", "공압 밸브가 닫혀 잠겼습니다. 환기하고 누출 위치를 점검한 뒤 차단 복귀하세요.", "중대"),
    "CAB_EXHAUST": ("캐비닛 배기 상실", "가스 캐비닛 배기가 10 s 넘게 끊겼습니다.", "공압 밸브가 닫혀 잠겼습니다. 배기를 복구한 뒤 차단 복귀하세요.", "중대"),
    "TC_BREAK": ("열전대 단선", "열전대 신호가 없습니다.", "해당 열전대와 배선을 점검하세요.", "정지"),
    "MFC_DEV": ("유량 편차", "MFC 실측이 설정에서 10 % 넘게 벗어났습니다.", "MFC 와 가스 공급을 점검하세요.", "정지"),
    "PRESS_DEV": ("압력 편차", "압력이 설정에서 크게 벗어났습니다.", "스로틀 밸브와 누설을 점검하세요.", "정지"),
    "TEMP_DEV": ("온도 편차", "구역 온도가 목표에서 크게 벗어났습니다.", "히터와 열전대를 점검하세요.", "정지"),
    "LEAK_FAIL": ("누설 점검 실패", "누설률이 한계(10 mTorr/min)를 넘었습니다.", "플랜지와 문 시일을 확인한 뒤 재개하세요. 이 단계를 처음부터 다시 합니다.", "판정"),
    "VAC_FAIL": ("진공 도달 실패", "제한 시간 안에 목표 진공에 닿지 못했습니다.", "펌프와 누설을 확인한 뒤 재개하세요.", "판정"),
    "TEMP_TIMEOUT": ("온도 안정 시간 초과", "제한 시간 안에 온도가 안정되지 않았습니다.", "히터와 제어를 점검한 뒤 재개하세요.", "판정"),
    "PRESS_TIMEOUT": ("압력 설정 시간 초과", "제한 시간 안에 압력이 설정에 닿지 못했습니다.", "스로틀과 가스 유량을 확인한 뒤 재개하세요.", "판정"),
    "BACKFILL_TIMEOUT": ("백필 시간 초과", "제한 시간 안에 대기압에 닿지 못했습니다.", "N2 공급을 확인한 뒤 재개하세요.", "판정"),
    "POWER_FAIL": ("정전", "장비 전원이 끊겼습니다.", "전원 복구 뒤 초기화하세요. 보트에 웨이퍼가 있으면 웨이퍼 회수가 필요합니다.", "중대"),
    "EMO": ("비상 정지", "EMO 가 눌렸습니다.", "원인을 확인하고 EMO 를 푼 뒤 초기화하고 차단 복귀하세요.", "중대"),
    "EXCESS_FLOW": ("과류 차단", "SiH4 유량이 500 sccm 을 넘어 과류 차단기가 작동했습니다.", "배관 파손을 점검한 뒤 과류 차단을 수동으로 복귀하세요.", "정지"),
    "N2_LOW": ("N2 압력 낮음", "N2 공급압이 하한 미만입니다.", "공압 밸브가 닫혔습니다. N2 공급을 복구하고 차단 복귀하세요.", "정지"),
    "CDA_LOW": ("압축공기 압력 낮음", "압축공기가 하한 미만입니다.", "공압 밸브와 진공 밸브가 닫혔습니다. 공급을 복구하고 차단 복귀하세요.", "정지"),
    "UTILITY_LOW": ("설비 부족", "냉각수 또는 장비 배기가 하한 미만입니다.", "냉각수와 배기를 복구한 뒤 재개하세요.", "정지"),
    "SUPPLY_LOST": ("SiH4 공급 끊김", "SiH4 단계에서 가스 공급 조건이 없습니다.", "가스 캐비닛 밸브와 압력을 확인한 뒤 재개하세요.", "정지"),
    "TRANSFER_ERR": ("반송 이상", "이송기에 이상이 생겼습니다.", "원인을 제거하고 이송기를 복구한 뒤 재개하세요. 그 이동을 다시 합니다.", "정지"),
    "WAFER_SHORT": ("웨이퍼 부족", "보트를 채울 웨이퍼가 모자랍니다.", "로드포트에 FOUP 을 올린 뒤 재개하세요.", "정지"),
    "DOOR_OPEN": ("캐비닛 문 열림", "가동 중에 가스 캐비닛 문이 열려 있습니다.", "문을 닫으세요.", "주의"),
    "CYLINDER_LOW": ("실린더 잔량 적음", "실린더 압력이 교체 기준(200 psig) 미만입니다.", "실린더 교체를 준비하세요.", "주의"),
    "GAS_WARN": ("SiH4 검지 주의", "가스 검지기가 경보 농도(2.5 ppm) 이상을 감지했습니다.", "환기하고 누출 위치를 점검하세요.", "주의"),
}
WARNING_CODES = ("DOOR_OPEN", "CYLINDER_LOW", "GAS_WARN")


def alarm_info(code: str):
    return ALARMS.get(code, ("알 수 없는 경보", "정의되지 않은 코드입니다.", "엔지니어에게 알리세요.", "정지"))


FAULTS_KO = {  # 시뮬레이터 조작: 고장 주입 (이름 → (한국어, 값 종류))
    "pump_stop": ("펌프 정지", None), "exhaust_fail": ("배기 처리 이상", None), "power_fail": ("정전", None),
    "tc_break": ("열전대 단선(중앙, 웨이퍼 쪽)", None), "heater_open": ("히터 단선(중앙)", None),
    "heater_stuck_on": ("히터 고착 최대(중앙)", None), "mfc_stuck": ("SiH4 MFC 고착 60 sccm", None),
    "throttle_stuck": ("스로틀 고착(전개)", None), "leak": ("누설 100 mTorr/min", None),
    "cab_exhaust": ("캐비닛 배기 상실", None), "gas_ppm": ("SiH4 검지 10 ppm", None),
    "line_break": ("배관 파단 2000 sccm", None), "cooling": ("냉각수 5 L/min", None),
    "tool_exhaust": ("장비 배기 80 m³/h", None), "n2_psig": ("N2 공급압 10 psig", None),
    "cda_psig": ("압축공기 30 psig", None), "emo": ("EMO", None), "robot_fault": ("이송기 이상", None),
}
FAULT_ARGS = {
    "tc_break": (2, "profile"), "heater_open": 2, "heater_stuck_on": 2, "mfc_stuck": ("SiH4", 60.0),
    "throttle_stuck": 1.0, "leak": 100.0, "gas_ppm": 10.0, "line_break": 2000.0, "cooling": 5.0,
    "tool_exhaust": 80.0, "n2_psig": 10.0, "cda_psig": 30.0,
}

NAV = (
    ("main", "메인"), ("transport", "반송"), ("temp", "온도"), ("gas", "가스·진공"), ("cabinet", "가스 캐비닛"),
    ("utility", "설비"), ("recipe", "레시피"), ("alarm", "경보"), ("trend", "추이·기록"), ("result", "결과"), ("monitor", "모니터 측정"),
    ("auth", "권한"),
)
SCREEN_KO = dict(NAV, analysis="분석 창")
LEVELS = ("작업자", "편집자", "엔지니어")

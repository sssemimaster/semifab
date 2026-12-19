# 5G-1 사전 등록: 실제에 가까운 세부 구조·그래픽

> **2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨.**

작성: 2026-12-19, **코드를 짜기 전**. 기획: `docs/phase5g_plan.md`. 사용자가 고른 범위: 둘로 나눠 차례로(5G-1 구조·그래픽 → 5G-2 조작 편의), 5G-1 에서 먼저 정교하게 할 곳은 **반응관·히터·매니폴드 / 가스 캐비닛 내부·배기 배관 / 로드포트·FOUP·이송**. 외장·마감(볼트·힌지·케이블 트레이 등)은 이번에 하지 않는다. 5G-2(다음에 할 일 안내, 준비 체크리스트·거부·경보 이유, 장면 위 값 표시)는 코드 전에 따로 사전 등록한다.

기준은 값을 보기 전에 고정하며 실행 뒤에 낮추지 않는다. 판정 규칙을 바꿔야 하면 판정을 돌리기 **전에** 이 문서 끝 "보정" 에 사유와 함께 적는다. 실패는 `results/phase5/history/` 에 남기고, 구현 결함은 고쳐 새 실행으로 센다.

## 1. 범위: 새 부품 12개와 기존 부품 보강

새 부품(부품 id: 한국어 이름). 모두 치수는 [가정], 모양은 아래 근거의 **구조 개념**을 따른다(어느 제조사 모델도 재현하지 않음).

| id | 이름 | 내용 | 엔진과 연결 |
|---|---|---|---|
| `injector` | 가스 주입관 | 내관 안 세로 석영 관과 구멍 26개(기존을 독립 부품으로 분리), 매니폴드를 지나는 피팅 | 없음(표시 전용) |
| `tc.sheath` | 열전대 칼집 | 내관 안 프로파일 열전대 칼집 1개와 히터 쪽 스파이크 열전대 5개(구역 가운뎃 높이) | 없음 |
| `tc.box` | 열전대 단자함 | 히터 뒤쪽 단자함과 보상 도선 | 없음 |
| `heater.power` | 히터 전력 단자 | 구역 5개의 단자 블록과 전력 케이블 | **구역별 전력 > 0 이면 단자 표시등 켜짐** |
| `heater.cooling` | 냉각 공기 덕트 | 히터 위 배기 덕트, 아래 송풍기 상자, 공기 구멍 | 없음 |
| `pedestal.motor` | 보트 회전 모터 | 실 캡 아래 모터와 커플링(실 캡과 함께 오르내림) | 없음 |
| `cabinet.door` | 캐비닛 문 | 왼쪽 경첩, 유리 창, 손잡이 | **문이 열리면 열림(0°→100°)** |
| `cabinet.panel` | 가스 패널 | 가스 3줄(SiH4·N2·압축공기)의 수동 밸브·조절기·압력 스위치·필터·공압 밸브와 MFC 2개(SiH4·N2), 배관 | 아래 S4 |
| `trap` | 수냉 트랩 | 배기 배관 중간의 원통 트랩과 냉각수 연결 | 없음 |
| `throttle` | 스로틀 밸브 | 압력 제어 밸브 몸체와 나비판 | **나비판 각도 = 엔진 스로틀 위치** |
| `vacgauge` | 진공 압력계 | 챔버 압력을 보이는 계기 | **바늘 = 챔버 압력** |
| `opener.door` | 오프너 문 | FOUP 문이 오프너 안으로 들어가는 판과 슬라이드 | **캐리어가 OPEN 이면 안쪽 위치** |

기존 부품 보강(새 id 없음): `manifold`(포트 5개 + O링 + 클램프 링), `loadport.1/2`(FOUP 감지 표시등과 정화 노즐 핀), `robot`(U자 포크와 안내 레일), `handler`(레일과 잡는 부분), `pump`(모터·배기 출구), 배기 배관(매니폴드 → 트랩 → 스로틀 → 펌프로 다시 이음), `cabinet` 계기 3개의 바늘을 엔진 값에 연결.

### 근거 기록(`scenespec.BASIS`)

새 부품마다 `data/sources.yaml` 에 이미 있는 출처 키를 1개 이상 단다.

| 부품 | 출처 키 |
|---|---|
| injector | us12467141_injector_reaction_chamber, us6027569_lpcvd_gas_injection, us10883175_vertical_furnace_liner |
| tc.sheath, tc.box | us6692249_hot_liner_fixture, us5171972_heat_treating_furnace, us6197373_lpcvd_gas_injection_methods, us5676869_vertical_heat_treatment_apparatus |
| heater.power | us5171972_heat_treating_furnace, us7974525_heat_processing_furnace_cooling_air |
| heater.cooling | us5249960_forced_cooling_apparatus, us9099507_vertical_heat_treatment_cooling, us7974525_heat_processing_furnace_cooling_air |
| pedestal.motor | us10883175_vertical_furnace_liner |
| cabinet.door, cabinet.panel | tempress_gas_cabinet_manual_arizona |
| trap, throttle, vacgauge | us6937963_lpcvd_water_cooled_trap, us6909993_lpcvd_gas_supply_mfc, us7305275_silane_lpcvd_gate_valve |
| opener.door | us12087606_efem_bottom_purge, us11348814_transfer_abnormality_mapping |

## 2. 포트 표 (S3 의 기준)

좌표는 장면 mm(`scenespec` 치수 `manifold_outer_radius` R = 260, `flange_y` manY = 1800, `heater_zone_height` 250, `tube_height`, `manifold_height` 130 에서 파생). `scenespec.ports()` 가 이 표를 내고, 장면은 각 포트 끝점에 이름 붙은 마디(`port:<이름>`)를 둔다.

| 포트 | x | y | z | 비고 |
|---|---|---|---|---|
| inject | −R | manY + 70 | −120 | 가스 주입 |
| exhaust | +R | manY + 62 | −60 | 배기 |
| tc.profile | −R·sin 45° | manY + 80 | −R·cos 45° | 프로파일 열전대 |
| pressure | +R·sin 60° | manY + 100 | −R·cos 60° | 압력 센서 |
| purge | −R·sin 30° | manY + 40 | R·cos 30° | N2 정화 |
| tc.spike.k (k = 1..5) | 205·sin 200° | 1960 + 250·(k−1) + 125 | 205·cos 200° | 히터 구역 k 가운데 높이, 끝점 반지름 205 |

(1960 = tubeBase(= manY + manifold_height = 1930) + 30, 기존 히터 구역 시작 높이.)

## 3. 판정 항목 (judge: `tools/phase5g1_judge.py`)

| 번호 | 항목 | 합격 조건 |
|---|---|---|
| S1 | 부품·정보 | 위 12개 id 가 `scenespec.PARTS` 에 있고 이름·설명·묶음이 한국어이며 겹치지 않음. 각자 `PART_DIMS` 치수(전부 [가정]), 장면 `S.parts` 에서 메시 1개 이상. 엔진 연결 부품(heater.power, cabinet.door, cabinet.panel, throttle, vacgauge, opener.door)은 `part_info` 의 "지금 값" 행이 1개 이상 |
| S2 | 겹침 없음 | `frame`·`floor` 를 뺀 부품 쌍에서, 메시 경계 상자가 세 축 모두 2 mm 넘게 겹치면 위반. 허용 쌍(같은 구조의 접합·끼움): {tube.outer, tube.inner, injector, tc.sheath, boat, wafers, sealcap, pedestal.motor, manifold, heater.z1–z5, heater.cap, tc.box, heater.power, heater.cooling, shutter} 안의 모든 쌍(반응로 묶음), {cabinet, cabinet.door, cabinet.panel} 안의 쌍, {opener, opener.door} 의 쌍, {loadport.N 와 그 안의 표시등·노즐}. **캐비닛 문은 0°와 100° 두 자세 모두**, 위 허용 쌍 밖과 겹치면 안 됨 |
| S3 | 포트 정합 | 2절 표의 모든 포트(5 + 5 = 10개)의 장면 마디 월드 좌표가 표와 1 mm 이내 |
| S4 | 엔진 연결 | 엔진 상태 7가지(5F S1 과 같은 목록)와 조작(캐비닛 문 열기, 용기 밸브 열기, 공압 밸브 열기, 비상 정지)을 거친 뒤 장면이 읽은 값이 **엔진 속성에서 규칙대로** 계산한 값과 같음. 규칙: 문 각도 = 100°·door_open(±1°); 용기·공압 밸브 지시등 = 열림이면 녹색 방출(방출 강도 > 0.5), 닫힘이면 0; 계기 바늘 각도 = −135° + 270°·clamp(값/눈금 끝)(±0.5°), 눈금 끝 SiH4 용기 2000 psig·N2 100 psig·압축공기 150 psig; MFC 막대 길이 = flow/full_scale(±0.5 %); 스로틀 나비판 각도 = 90°·(1 − u)(±0.5°, u = 엔진 `throttle.u`); 진공계 바늘 각도 = −135° + 270°·clamp((log10 P_Pa + 1)/6)(±0.5°, P = 엔진 `chamber.P`); 히터 단자 표시등 = 전력 > 0 인 구역만 켬; 오프너 문 = 캐리어 state 가 OPEN 이면 안쪽 위치, 아니면 바깥; 로드포트 감지등 = 그 포트에 state PORT 캐리어가 있을 때만 켬 |
| S5 | 그림 확인 | 외장 숨김·단면 0 % 에서 고정 시점 6개(부품 경계 상자 중심을 보는 방위 30°·고도 20°·거리 = 상자 대각선 × 2.2): ① 반응관 가까이(injector, tc.sheath, heater.cooling), ② 매니폴드(포트 5개 마디의 부품 manifold, pedestal.motor), ③ 캐비닛 열림(cabinet.panel, cabinet.door), ④ 배기(trap, throttle, vacgauge), ⑤ 로드포트(loadport.1, opener.door), ⑥ 이송(robot, handler). 화면을 60×34 격자로 광선 표본(`pickPx`)해서 각 대상 부품이 **2 개 이상**의 격자점에서 처음 맞는 부품이어야 함 |
| S6 | 예산 | 보이는 메시 객체 수 ≤ 400, 보이는 삼각형 수 ≤ 400,000(인스턴스 포함: 삼각형 = Σ(색인 수/3) × 인스턴스 수). 시작 전 측정한 기준값: **객체 254, 삼각형 211,502**(5F 병합 코드). 5F H1(엔진 준비 → 장면 표시) ≤ 3 s 는 그대로 |
| S7 | 근거 기록 | `scenespec.BASIS` 가 새 12 부품 모두에 1개 이상의 출처 키를 가지고, 모든 키가 `data/sources.yaml` 에 있음 |
| S8 | 카드 | 새 부품을 눌렀을 때 카드에 이름·설명·치수(신뢰도 표시)가 보이고, 허용 목록 밖 영어 단어가 없으며 맨 위 문구가 있음 |
| NO_ENGINE_EFFECT | 엔진 무영향 | 5D 방식: 새 장면 조작(선택·시점·보기 전환)이 엔진 상태를 바꾸지 않음 |
| ERRORS | 화면 오류 | 판정 중 콘솔 오류·장면 오류 0 |
| R | 회귀 | 5B·5C·5D-1·5D-2·5F 판정 전부 합격, 4C·4D 는 기록된 실패(A10, E4, E4B)만. 새 부품 행 기대표(5D-1 EXPECT_ROWS)와 5B 부품 개수 기대는 판정 도구 갱신이며 기준이 아님(결과 문서에 기록) |

## 4. 사용자 확인 (판정하지 않음)

- U3: 세부가 실제 장비답게 보이는가(비보북 16, `docs/phase5_user_check.md` 에 항목 추가).
- F6: 속도(30 fps)는 기존대로 사용자 확인.

## 5. 정직한 한계

- 치수·배치는 [가정]. 특허 도면은 구조 개념이며 어느 제조사 장비도 아니다.
- 스로틀 위치와 압력계 눈금(1e-1~1e5 Pa 로그)은 표시 규칙으로 정한 것이다. 엔진 값은 바꾸지 않는다.
- 냉각 덕트·열전대·회전 모터는 엔진에 대응하는 값이 없어 표시 전용이다(엔진 무영향으로 확인).

## 보정

(판정 실행 전에만 여기에 추가한다.)

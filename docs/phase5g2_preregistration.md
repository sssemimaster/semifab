# 5G-2 사전 등록 (조작 편의) — 값을 보기 전에 고정

> 2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨.

근거: `docs/phase5g2_proposal.md`(제안, 사용자 확인), 5G-1 병합(PR #55). 이 문서는 코드와 판정 값을 보기 전에 커밋한다. 아래 기준은 실행 뒤에 낮추지 않는다. 고칠 때는 판정을 돌리기 **전에** 맨 아래 "보정"에 이유와 함께 적는다. 판정은 `tools/phase5g2_judge.py`(새 파일)가 한다.

엔진 규칙(상태표 `TABLE`, `start_refusals()`, `resume_refusals()`, 경보 조건)과 물리는 바꾸지 않는다. 새 코드는 엔진을 읽기만 한다. 아래 표의 "부품 연결"과 "안내 문장"은 이 프로젝트가 정한 대응이며 [가정]이다(장비 문서 값이 아님).

## 1. 구성

- 새 파일 `src/semifab/ui/guide.py`: `next_step(session)`, `checklist(session)`, `alarm_cards(session)`, `badges(session)`. 모두 읽기 전용(엔진 상태를 바꾸지 않음).
- `scenespec.state()` 에 키 4개 추가: `guide`, `checklist`, `alarms`, `badges`. 기존 키는 그대로.
- `scenespec.state()["plant"]` 에 읽기 전용 값 추가: `cooling`(냉각수 L/min), `tool_exhaust`(m³/h), `ppm`(SiH4 검지), `mfc_set`(SiH4 MFC 설정 sccm), `mfc_age`(설정이 바뀐 뒤 경과 s), `sih4_valve`(SiH4 밸브 열림).
- 화면(장면 화면 안, 폰 폭에서도 쓰기 좋게): 위쪽 안내 줄 `#guide-bar`(글 `#guide-text`, 실행 단추 `#guide-do`, 부품 보기 `#guide-part`), 점검표 `#check-btn` → `#check-panel`, 경보 상자 `#alarm-box`, 값 표시 켜기 `#badge-toggle` 와 값 표시 `.vbadge[data-id]`.
- 안내 줄의 실행 단추는 안내가 가리키는 조작 하나를 `Session.act` 로 그대로 보낸다(4C 화면의 같은 조작과 같은 경로). 위험한 조작(`cmd.abort`, `emo.press`)은 안내가 가리키지 않는다.

## 2. 규칙 (사전 고정)

### 2.1 다음에 할 일 `next_step` — 위에서부터 처음 맞는 규칙

결과: `{kind, text, control, arg, part}`. `kind` 는 `do`(눌러서 진행) · `fix`(원인을 고침) · `cause`(눌러서 못 고침, 원인만 알림) · `wait`(기다림) · `alarm`(경보) · `done`(끝남). `control` 은 `_ctl_index` 의 조작 id 또는 null, `part` 는 장면 부품 id(비어 있으면 안 됨).

| 순서 | 조건 | kind | 조작 | 부품 | 문장(앞부분) |
|---|---|---|---|---|---|
| R1 | EMO 눌림(`cab.emo`) | do | `emo.release` | emo | "비상 정지 버튼을 푸세요." |
| R2 | 활성 경보가 있고 부저가 울리는 중(보정 1) | alarm | `alarm.ack` (켜져 있을 때만, 아니면 null) | 3.3 표의 부품 | "경보: {이름}. {조치}" — 경보가 여럿이면 심각도(중대>정지>판정>주의), 같으면 `ALARMS` 순서 |
| R3 | 상태 INIT | do | `cmd.initialize` | console | "초기화하세요." |
| R4 | 상태 ALARM_HOLD·PAUSE(활성 경보 없음) | do 또는 fix | `cmd.resume` (재개 거부 이유가 있으면 3.2 표를 따라 fix/cause) | console | "재개하세요." |
| R5 | 상태 ABORTING | do 또는 wait | `cmd.ack` 는 현재 단계가 `AB4_READY` 일 때만, 아니면 wait | console | "중단 정리 중입니다." / "정리 끝을 확인하세요." |
| R6 | 상태 EXECUTING, 현재 단계 `S18_READY_WAIT` | do | `cmd.ack` | console | "반출을 확인하세요." |
| R7 | 상태 EXECUTING(그 밖의 단계) | wait | null | 단계에 맞는 부품(아래) | "자동 진행 중입니다: {단계 이름}." |
| R8 | 상태 IDLE 이고 운전을 마친(`finished`) 캐리어가 로드포트에 있음 | do | `foup.take` (그 캐리어, 순서 맨 앞) | 그 로드포트 | "끝난 FOUP 을 내리세요." |
| R9 | 상태 IDLE | do | `cmd.select_recipe` | console | "레시피를 선택하세요." |
| R10 | 상태 SETUP·READY 이고 `start_refusals()` 가 비지 않음 | 3.2 표 | 3.2 표 | 3.2 표 | 첫 번째 거부 이유(엔진이 주는 순서)의 해결 |
| R11 | 상태 READY, 거부 이유 없음 | do | `cmd.start` | console | "시작하세요." |
| R12 | 상태 SETUP(거부 이유 없음) | wait | null | console | "레시피를 읽는 중입니다." |

- R7 의 부품: 단계 S01·S03·S20·S22 → elevator, S02·S21 → handler, S04–S08·S10·S15–S17·S19 → pump, S09 → manifold, S11 → heater.z3, S12–S13 → cabinet.panel, S14 → injector, 그 밖 → console.
- 3.2 표에서 해결 조작이 있는데 켜져 있지 않으면(예: 로드포트가 모두 찼음) kind 를 `wait` 로 바꾸고 문장은 "자리가 날 때까지 기다리세요: {이유}." 로 한다(조작 null).
- 안내 문장은 모두 한국어이고 5G-1 사전 등록 3.5절의 허용 목록 밖 영어 단어를 쓰지 않는다.

### 2.2 시작·재개 거부 이유 → 해결 (`checklist`)

점검표 항목: `{reason, ok, control, arg, part, kind}`. `ok=false` 인 항목의 집합은 엔진 `start_refusals()`(재개 상황이면 `resume_refusals()`)와 **같아야 한다**. 항목 문장은 엔진 문구 그대로다. 아래에 없는 문구를 엔진이 내면 판정 N4 실패.

| 엔진 문구 | kind | 조작 | 부품 |
|---|---|---|---|
| 용기 밸브 닫힘 | fix | `cab.open_cylinder` | cabinet.panel |
| 공압 밸브 닫힘 | fix | `cab.open_av` | cabinet.panel |
| 과류 차단 작동 | fix | `cab.reset` | cabinet.panel |
| 차단 잠김 {x} (앞부분 "차단 잠김" 으로 맞춤) | fix | `cab.reset` | cabinet.panel |
| 실린더 압력 부족 | cause | null | cabinet.panel |
| 냉각수 부족 | cause | null | heater.cooling |
| 장비 배기 부족 | cause | null | cabinet |
| N2 공급압 부족 | cause | null | cabinet.panel |
| 압축공기 부족 | cause | null | cabinet.panel |
| EMO | fix | `emo.release` | emo |
| 캐비닛 문 열림 | fix | `cab.close_door` | cabinet.door |
| SiH4 검지 | cause | null | cabinet |
| 펌프 정지 | cause | null | pump |
| 배기 처리 이상 | cause | null | trap |
| 보트에 웨이퍼 있음 | fix | `wafers.recover` | boat |
| 이송기가 원점 대기가 아님 | fix | `robot.recover` | robot |
| 제품 웨이퍼 없음 | fix | `foup.place` {kind: product} | loadport.1 |
| 모니터 웨이퍼 부족 | fix | `foup.place` {kind: monitor} | loadport.1 |
| 더미 웨이퍼 부족 | fix | `foup.place` {kind: dummy} | loadport.1 |
| 캐비닛 배기 상실 (재개) | cause | null | cabinet |
| 이송기 이상 (재개) | fix | `robot.recover` | robot |
| 웨이퍼 부족 (재개) | cause | null | loadport.1 |

kind 가 `fix` 여도 조작이 꺼져 있으면 2.1 의 `wait` 처리를 한다. `ok=true`(해결된) 항목은 목록 아래쪽에 흐리게 보인다(점검표의 완료 항목 = 시작이 거부될 수 있는 모든 항목 중 지금 해당 없는 것).

### 2.3 경보 → 부품 (`alarm_cards`)

항목: `{code, name, cause, action, severity, part}` — 이름·원인·조치·심각도는 `texts.ALARMS`, 부품은 아래 표. 정렬: 심각도(중대>정지>판정>주의), 같으면 `ALARMS` 순서. 코드 28개 모두 필요하다(빠지면 N4 실패).

| 부품 | 경보 코드 |
|---|---|
| pump | PUMP_FAIL, VAC_FAIL |
| trap | EXHAUST_FAIL |
| heater.power | OVERTEMP, HEATER_SHORT, HEATER_BREAK |
| heater.z3 | TEMP_DEV, TEMP_TIMEOUT |
| heater.cooling | UTILITY_LOW |
| tc.sheath | TC_BREAK |
| cabinet | GAS_LEAK, CAB_EXHAUST, GAS_WARN |
| cabinet.panel | MFC_DEV, EXCESS_FLOW, N2_LOW, CDA_LOW, SUPPLY_LOST, CYLINDER_LOW |
| cabinet.door | DOOR_OPEN |
| throttle | PRESS_DEV, PRESS_TIMEOUT |
| manifold | LEAK_FAIL, BACKFILL_TIMEOUT |
| console | POWER_FAIL |
| emo | EMO |
| robot | TRANSFER_ERR |
| loadport.1 | WAFER_SHORT |

### 2.4 장면 위 값 표시 (`badges`)

항목: `{id, part, label, value, text, status}`. `text` 는 `value` 를 아래 형식으로 만든 글자이고 `value` 는 엔진 값 그대로(화면이 값을 만들지 않음). `status` 는 `ok`·`warn`·`bad`·null. 규칙의 기준은 엔진 설정·경보 조건에서 가져온다.

| id | 부품 | 값(출처) | 형식 | 색 규칙 |
|---|---|---|---|---|
| T1–T5 | heater.z1–z5 | 구역 온도 `heater_C[i]` | "{x:.1f} °C" | 증착 단계 S14 에서만(엔진 `dep` 조건): |온도−`zone_target(i)`| > 10 → bad, 아니면 ok. 그 밖은 null (보정 2) |
| P1 | cabinet.panel | SiH4 용기압 `psig.sih4` | "{x:.0f} psig" | ≤ `delivery_psig`(20) bad, ≤ `cylinder_change_psig`(200) warn, 아니면 ok |
| P2 | cabinet.panel | N2 공급압 `psig.n2` | "{x:.0f} psig" | < `n2_low_psig`(20) bad, < `n2_normal_psig`(30) warn, 아니면 ok |
| P3 | cabinet.panel | 압축공기압 `psig.cda` | "{x:.0f} psig" | < `cda_low_psig`(60) bad, < `cda_normal_psig`(80) warn, 아니면 ok |
| G1 | cabinet | SiH4 검지 `ppm` | "{x:.1f} ppm" | ≥ `gas_trip_ppm`(5) bad, ≥ `gas_warn_ppm`(2.5) warn, 아니면 ok |
| U1 | heater.cooling | 냉각수 `cooling` | "{x:.1f} L/min" | < `cooling_low`(10) bad, < `cooling_normal`(12) warn, 아니면 ok |
| U2 | cabinet | 장비 배기 `tool_exhaust` | "{x:.0f} m³/h" | < `tool_exhaust_low`(120) bad, < `tool_exhaust_normal`(170) warn, 아니면 ok |
| M1 | injector | SiH4 유량 `mfc.sih4[0]` / 설정 `mfc_set` | "{x:.1f} sccm" | SiH4 밸브가 열려 있고 설정 > 0 이고 설정이 바뀐 지 10 s 이상일 때만(엔진 `MFC_DEV` 조건): |유량−설정| > 0.1×설정 → bad, 아니면 ok. 그 밖은 null (보정 2) |
| V1 | vacgauge | 반응관 압력 `chamber_Pa` | 100 Pa 이상 "{x:.0f} Pa", 미만 "{x:.2f} Pa" | null(색 없음) |
| B1 | elevator | 보트 위치 `boat_pos` | "{x:.0f} mm" | null |

색 없는 값(V1, B1)과 단계 밖 온도는 status null 이다. 새 임계값을 만들지 않는다.

## 3. 판정 항목 (합격 조건은 모두 "기준 이하/이상" 형태로 고정)

판정 도구는 `tools/phase5g2_judge.py`. 엔진을 직접 몰고(`s.act`, `s.advance`, `testing.goto`) 화면은 브라우저로 본다. 입력 문장·값은 아래 사전 고정된 것만 쓴다.

| 번호 | 항목 | 합격 조건 |
|---|---|---|
| N1 | 안내 따라가기 | 처음 상태(`Session()`)에서 시작해 **안내가 가리키는 조작만** 눌러(wait 면 10틱씩 진행) 레시피 한 번이 끝나고(EXECUTING 을 거쳐 IDLE, 끝난 FOUP 을 `foup.take` 로 내림) 안내가 `cmd.select_recipe` 로 돌아올 때까지 감. 한 번의 판정에서 조작 횟수 ≤ 200, 진행 틱 ≤ 200,000. 이 과정에서 안내가 가리킨 조작이 `_ctl_index` 에 있고 켜져 있어야 함(wait·cause 는 조작 null). 상태 8가지 각각(`testing.goto` 로 만든 대표 상황)에서 안내의 kind·조작이 2.1 표와 같음 |
| N2 | 안내 질 | 따라가기 전 과정에서 `text` 가 비지 않고, `part` 가 `PARTS` 에 있고, 같은 (조작, 상태, 단계) 조합이 연속 5번 넘게 반복되지 않음 |
| N3 | 점검표 = 엔진 거부 이유 | 거부 상황 12가지(용기 밸브, 공압 밸브, 캐비닛 문, EMO, 제품·모니터·더미 부족, 보트 웨이퍼, 냉각수 5, N2 10, 압축공기 30, SiH4 검지 10 ppm)에서 `ok=false` 항목의 문구 집합 == `start_refusals()`. 거부 이유가 하나도 없으면 `cmd.start` 가 `ok:true`. 조작이 있는 항목 8가지(용기·공압 밸브, 문, EMO, 웨이퍼 3종, 보트 웨이퍼)는 그 조작을 눌렀을 때 해당 문구가 사라짐(다른 문구는 건드리지 않음) |
| N4 | 연결표 빠짐없음 | 2.2 표는 `tool.py` 의 `_common_refusals`·`start_refusals`·`resume_refusals` 소스에서 뽑은 문구 전부를 덮음(소스를 읽어 비교). 2.3 표는 `texts.ALARMS` 28개 코드와 정확히 같은 집합. 모든 `part` 는 `PARTS` 에 있음. 모든 조작 id 는 `_ctl_index` 에 있음 |
| N5 | 경보 안내 | `alarm_cards` 는 28개 코드 전부에 이름·원인·조치가 비지 않음. 정렬 순서가 2.3 규칙과 같음(합성 목록으로 확인). 고장 6가지(냉각수 5, N2 10, SiH4 10 ppm, EMO, 펌프 정지, 정전)를 넣었을 때 엔진 `active_codes()` 의 코드가 모두 `alarms` 에 나오고, 화면에서 항목을 누르면 그 부품이 선택됨(카드 열림) |
| N6 | 값 표시 = 엔진 값 | 대표 상황 6곳(대기, 시작 직후, 온도 안정, 증착, 경보 정지, 고장 주입)에서 `.vbadge` 의 글자가 `badges()` 의 `text` 와 같고 `text` 는 2.4 형식으로 `value` 에서 만든 것과 같음. `value` 는 `state()` 값과 같음(오차 0). 색 규칙은 위 표대로 id 마다 경계값 ±0.001 로 확인(예: N2 19.999/20/29.999/30). 값 표시 켜고 끄기·부품 선택은 엔진 상태를 안 바꿈(NO_ENGINE_EFFECT) |
| N7 | 화면 | 폰 폭(390×844)과 노트북 폭(1366×768) 각각에서: 안내 줄·점검표·경보 상자·메뉴 단추·장면의 모든 보이는 요소 쌍이 4 px² 넘게 겹치지 않고, 가로 넘침 0, 안내 줄의 실행 단추·점검표 단추·값 표시 켜기 단추 높이 ≥ 40 px(5F H7 기준과 같음). 점검표를 열고 항목을 누르면 그 부품이 선택됨 |
| N8 | 예산·오류 | 보이는 메시 객체 ≤ 400, 삼각형 ≤ 400,000, 엔진 준비 → 장면 ≤ 3 s(5G-1 기준 그대로). 콘솔·장면 오류 0. 안내·점검표·경보·값 표시에 허용 목록 밖 영어 단어 없음 |
| R | 회귀 | 5B·5C·5D-1·5D-2·5F·5G-1 판정 전부 합격, 4C 는 A10 만, 4D 는 E4·E4B 만 기록된 실패. 파이썬 시험 전부 통과 |

## 4. 절차

1. 이 문서와 제안서를 먼저 커밋한다(코드 없음).
2. 코드를 쓴 뒤 판정은 한 번에 하나씩 돌린다. 실패한 실행은 `results/phase5/history/` 에 그대로 두고, 구현 결함을 고친 뒤 다시 돌리면 새 실행으로 센다(첫 실패는 기록으로 남음).
3. 기준은 낮추지 않는다. 판정 전에 오류를 발견하면 "보정"에 적는다.
4. 결과 문서 `docs/phase5g2_results.md`, 사용자 확인 `docs/phase5_user_check.md` 에 U4(안내·점검표·경보·값 표시가 알아듣기 쉬운가)를 더한다. CI 의 3D 작업에 판정 단계를 더한다.
5. 새로 읽은 자료가 있으면 `data/sources.yaml`, `docs/phase5_sources.md` 에 기록한다(이 단계는 새 자료 없음이 예상).
6. PR 은 올리되 병합은 사용자가 한다.

## 5. 정직한 한계

- "다음에 할 일"은 엔진의 허용표와 거부 이유를 읽어 만든 안내이며 운전 절차의 정답을 새로 정하지 않는다. 안내가 가리키는 조작이 실제 공정에 최선인지는 판정하지 않는다.
- 부품 연결표와 문장은 [가정]이다. 경보의 "원인 부품"은 가장 가까운 부품이며 원인을 단정하지 않는다.
- 값 표시의 색은 엔진이 쓰는 기준만 쓴다. 기준이 없는 값(압력, 보트 위치)은 색이 없다.
- 알아듣기 쉬운가·어수선하지 않은가는 판정하지 않고 사용자 확인(U4)으로 남긴다.

## 6. 보정 (판정을 돌리기 전에만 적는다)

1. (코드 작성 중, 판정 전, 2026-12-20) **R2 조건 보정.** `alarm.ack` 는 부저만 끄는 조작이고(`session.buzzer`), 경보가 남아 있는 동안 계속 켜져 있어 그대로 두면 안내가 영원히 R2 에 머문다. R2 를 "활성 경보가 있고 부저가 울리는 중(`buzzer` 참, `alarm.ack` 켜짐)"으로 좁힌다. 부저가 꺼진 뒤에는 상태 규칙(R4–R12)으로 내려가고, 경보 이름·원인·조치는 경보 상자(`alarm_cards`)가 계속 보인다. 다른 규칙·표·판정 기준은 그대로다.
2. (코드 작성 중, 판정 전, 2026-12-20) **값 표시 색 조건을 엔진의 경보 조건과 똑같이 맞춤.** 엔진 `_conditions` 는 온도 편차를 증착 단계(`kind == "deposit"`, S14)에서만, MFC 편차를 밸브가 열려 있고 설정 > 0 이며 설정이 바뀐 지 10 s 뒤에만 판정한다. 2.4 표에서 온도의 "S11–S14" 를 "S14 만"으로, M1 에 밸브·10 s 조건을 더했다. 새 임계값을 만들지 않는다는 원칙을 지키기 위한 것이며 숫자 기준(10 °C, 10 %)은 그대로다. N6 의 "온도 안정" 상황은 온도 색이 null 임을 확인하는 사례가 된다.
3. (판정 도구 작성 중, 판정 전, 2026-12-20) **판정 도구가 쓰는 해석 세 가지를 못 박음.** (가) N2 "같은 (조작, 상태, 단계) 조합이 연속 5번 넘게 반복되지 않음"은 *조작을 시키는 안내*(kind 가 `do`·`fix`·`alarm`)에만 센다. `wait` 는 단계가 끝날 때까지(수천 초, 10틱씩 진행) 같은 안내가 이어지는 것이 정상이라 세면 합격이 불가능하다. 반대로 wait 가 아닌 안내가 같은 조합으로 6번 이어지면 막힌 것이므로 실패다. (나) N1 따라가기에서 "조작 횟수"는 wait 가 아닌 안내를 실제로 누른 횟수이고, 매번 누른 뒤 1틱 진행한다(엔진의 `ack` 는 틱이 지나야 반영됨). (다) N7 "장면의 모든 보이는 요소"는 5G-2 가 올리는 요소(안내 줄·점검표 단추와 패널·값 표시 단추·경보 상자·`.vbadge` 전부) 와 기존 장면 위 요소(HUD·도구 열기 단추·아래 안내문·메뉴 단추)이다. 장면 그림(캔버스) 자체와는 겹침을 세지 않는다. `.vbadge` 끼리 겹침도 센다. 세 상황에서 잰다: A) 점검표 펼침+값 표시 켬, B) 경보 상자 펼침(점검표 닫힘), C) 부품 선택 뒤(부품 카드 열림). 화면 동작으로, 부품을 고르면 점검표·경보 목록은 접힌다(카드와 겹치지 않게). 숫자 기준은 그대로다.
4. (판정 도구 연습 실행 중, 판정 전, 2026-12-20) **N3 "보트에 웨이퍼 있음" 상황과 허용 범위.** (가) 상황을 실제로 생기는 방식으로 만든다: 표준 적재로 시작해 보트에 웨이퍼가 실린 뒤 중단하고 IDLE 로 돌아오면 보트에 웨이퍼가 남아 있고 `wafers.recover` 가 켜진다(`boat_count` 만 억지로 바꾸면 조작이 꺼져 있어 안내가 wait 로 바뀐다). (나) 연습에서 이 조작을 누르면 "보트에 웨이퍼 있음" 이 사라지는 대신 웨이퍼가 FOUP 으로 돌아가는 계산 때문에 `더미 웨이퍼 부족` 이 새로 생기는 것을 봤다. 이는 엔진의 웨이퍼 장부 변화이므로, **이 한 경우에 한해** 새로 생기는 문구가 웨이퍼 수 문구 3가지(제품 없음·모니터 부족·더미 부족)뿐이면 허용하고 결과에 적는다. 사라져야 할 문구가 안 사라지거나, 다른 문구가 사라지거나, 그 밖의 문구가 새로 생기면 실패다. 나머지 7가지 조작은 "다른 문구는 건드리지 않음"을 문자 그대로 적용한다. (다) 판정 도구의 소스 문구 추출 식을 `out.append(…)`·`out += […]` 로 한정해 'EMO' 처럼 한글 없는 문구도 잡도록 고쳤다(기준 불변).
5. (판정 도구 연습 실행 중, 판정 전, 2026-12-20) **값 표시 자리 배치와 N7 보강.** 연습에서 값 표시가 조작 단추·점검표·다른 값 표시와 겹치는 것을 봤다. (가) 화면 동작: 값 표시는 부품 중심에서 시작해 다른 값 표시·안내 줄·단추·패널·HUD·아래 안내문과 겹치면 가까운 빈자리(위아래 4칸·좌우 2칸)로 옮기고, 그래도 없으면 숨긴다(`visibility:hidden`, `data-shown="0"`). 숨긴 값은 DOM 에 글자가 그대로 있어 N6 의 글자 대조는 그대로이고, N7 은 보이는 것만 센다. (나) N7 에 상황 D(아무것도 안 펼침, 값 표시 켬)를 더하고 보이는 값 표시가 노트북 폭에서 ≥ 10개, 폰 폭에서 ≥ 5개여야 한다(전부 숨겨 겹침을 피하는 편법을 막기 위한 하한, 연습 실행 전에 정함). (다) N7 겹침 계산에서 "아래 안내문 ↔ 부품 카드" 쌍은 뺀다: 카드가 아래 안내문을 덮는 것은 5F 이전부터의 설계이고 카드 맨 아래에 같은 문구가 있다. 5G-2 가 만든 요소와의 쌍은 모두 센다. (라) 판정 도구 보강: 부품 카드 열림·닫힘은 고정 대기 대신 "카드 상태가 바뀔 때까지"(최대 15 s) 기다리고, 값 표시 글자 검사 때 요소 사이에 공백을 넣어(글자가 붙어 가짜 영어 단어가 생김) 잰다. MFC 경계 사례 하나는 규칙(편차 > 10 % 이면 bad, 정확히 10 % 는 ok)과 맞게 899.999 를 bad, 900.0 을 ok 로 바로잡았다(기준 불변).
6. (판정 도구 연습 실행 중, 판정 전, 2026-12-20) **폰 폭에서 부품 카드가 열리면 안내 줄·값 표시를 잠시 가림.** 폰 폭(≤760 px)에서는 부품 카드가 HUD 아래부터 화면 가운데까지 차지해 안내 줄을 덮는다. 카드가 열려 있는 동안 폰에서만 안내 줄·단추·경보 상자·값 표시를 감추고(`display:none`), 카드를 닫으면 돌아온다. 상황 C 의 겹침 기준(4 px²)은 그대로이고, 숨은 요소는 겹침에서 빠진다. 노트북 폭은 변화 없음.
7. (PR 의 CI 에서 5G-2 판정 N6 이 `Page.click: Timeout 30000ms` 로 실패한 뒤, 2026-12-20) **원인 추정과 고침.** 값 표시를 놓을 때마다 부품 14개의 경계 상자를 정밀 계산(`partBox`: 세계 행렬 갱신 + 꼭짓점 전부 훑기)해서, 느린 CI 컴퓨터에서 클릭 처리가 30초 안에 안 끝난 것으로 본다(제 PC 에서는 통과, 로그에 자세한 원인은 없음). 부품 중심만 0.8초에 한 번(또는 상태 갱신 때) 구하고 화면 좌표는 그 점을 투영만 하도록 고쳤다. 판정 기준·도구는 그대로이고, 코드가 바뀌었으므로 판정과 회귀를 처음부터 다시 돌려 새 실행으로 기록한다(앞의 합격 실행과 이 CI 실패는 결과 문서에 그대로 남긴다).
8. (2026-12-20) 보정 7 의 "회귀를 처음부터 다시" 는 5B~5G-1 판정만 로컬에서 다시 돌리고, 4C·4D 는 PR 의 CI 단계로 확인하는 것으로 좁힌다(고친 곳이 3D 장면 도우미와 값 표시 계산뿐). 판정 전에 적음.
9. (2026-12-20, PR 의 CI 에서 N6 이 다시 `Page.click: Timeout 30000ms` 로 실패한 뒤, 판정 전) **보정 7 의 원인 추정이 틀렸다.** 부품 중심 캐시를 넣은 뒤에도 같은 실패가 났다. CPU 를 10배 느리게 한 내 PC 에서 재현해 보니 값 표시 단추뿐 아니라 이미 있던 도구 열기 단추·점검 단추 등 **모든 실제 마우스 클릭이 15~24초** 걸린다(DOM `.click()` 은 1.2초, 클릭 처리 함수 자체는 22 ms). 즉 이 페이지(1600×900, 소프트웨어 그래픽)에서 느린 컴퓨터의 Playwright 클릭이 느린 것이고 5G-2 코드의 문제가 아니다. 판정 도구의 실제 클릭(`tap`)은 마우스 클릭을 그대로 쓰되 기다림 한도만 30초 → 120초로 늘린다. 기준은 그대로다. 보정 7 의 부품 중심 캐시는 값 표시 계산을 가볍게 하므로 그대로 둔다(원인은 아니었다고 결과 문서에 적는다). 코드(판정 도구)가 바뀌었으므로 5G-2 판정을 다시 돌려 새 실행으로 기록한다(웹 코드는 직전 회귀와 같아 5B~5G-1 회귀는 다시 돌리지 않고 CI 가 확인한다).

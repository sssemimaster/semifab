# semifab

실제 물리로 계산하고 실제 장비처럼 운전하는 반도체 장비 시뮬레이터입니다.
첫 장비는 **종형 LPCVD 퍼니스(SiH₄ → 다결정 실리콘)** 입니다.

정답을 흉내 내는 프로그램이 아니라, 레시피·장비 상태·물리 파라미터를 넣으면
지배 방정식을 풀어서 결과를 내는 시뮬레이터를 목표로 합니다.

## 신뢰성 원칙

1. **제1원리 가드레일.** 모든 결과는 질량·에너지 보존, 물성 범위 같은 물리 법칙을 통과해야 합니다.
2. **불확도 정량화.** 주요 결과에는 95% 구간과 민감도 분석을 함께 냅니다.
3. **신뢰도 태그.** 모든 계산 결과에 아래 셋 중 하나를 엔진이 직접 붙입니다.
   - `[검증된 물리식]` 실측으로 검증된 식과 범위 안의 계산
   - `[문헌 외삽]` 문헌 값을 검증 범위 밖으로 넓혀 쓴 계산
   - `[미규명 가설]` 아직 확인되지 않은 가정에 기대는 계산
4. **끼워맞추기 금지.** 보정용 데이터와 검증용 데이터를 나누고, 검증 데이터로는 파라미터를 맞추지 않습니다.

## 구조

| 경로 | 내용 |
|---|---|
| `src/semifab/` | 물리 엔진과 장비 제어기 (Python) |
| `src/semifab/field/` | 정밀 엔진: 웨이퍼 120장·관 벽·가스·막을 시간에 따라 함께 푸는 모형 ([결과와 한계](docs/phase5k_results.md)) |
| `web/hmi.js`, `web/hmi.css` | 조작 화면(정밀 엔진의 기본 화면). 옛 화면은 주소 끝에 `?plant=lumped` ([결과](docs/phase5l_results.md)) |
| `data/` | 출처가 붙은 파라미터·검증 데이터 ([규칙](data/README.md)) |
| `docs/` | 단계별 기록과 조사 결과 |
| `tools/pyodide_check/` | 브라우저(Pyodide)에서 라이브러리가 도는지 점검 |
| `tools/check_env.py` | 내 컴퓨터 개발 환경 점검 (`python tools/check_env.py`) |

화면은 웹(Three.js 3D 장면 + HTML/CSS 조작 화면)으로 만들 예정입니다.

## 로드맵

| 단계 | 내용 | 통과 기준 |
|---|---|---|
| 0 | 자료 조사, 개발 환경 | 출처 데이터 정리, 라이브러리 호환성 확인 |
| 1 | 1차원 반응기 물리 | 해석해 극한 일치, MATLAB 독립 구현과 일치, 문헌 모델 결과 재현 (Weerts 1995 6장, Jensen & Graves 1983 은 원문 확보 시) |
| 2 | 물리 정교화 (2A 구조 검증 + 2B 장비 보정 전이, [기준](docs/phase2_criteria_2A_2B.md)) | 원래 기준(보정에 쓰지 않은 실측 대비 축 방향 증착 속도 ±15%, 웨이퍼 안 분포 경향 일치)은 병기해 계속 보고. 3단계는 2A 전 항목과 2B(장비 1개)를 통과하고 사용자가 확인한 뒤에만 개방한다는 원래 조건은 **충족되지 않았고**, 2026-12-17 사용자 결정으로 조건부 개방(위 현재 단계 문단) |
| 3 | 하드웨어·제어기 (화면 없이) | 상태 기계와 하드웨어 동특성 시험 |
| 4 | 2D 조작 화면, 첫 데모 | |
| 5 | 3D 장비 장면 | |

마감일은 두지 않고, 단계마다 통과 기준을 넘어야 다음으로 갑니다.
현재 단계는 **3단계(하드웨어·제어기, 조건부 개방)**입니다. 2026-12-14 사용자가 2단계를 "소진 자료 기반 조건부 완료"로 닫았고(원래 기준·2A·2B 는 통과하지 못한 채 기록, [docs/phase2_closure_conditional_20261214.md](docs/phase2_closure_conditional_20261214.md)), 2026-12-17 사용자가 3단계를 "독립 검증 없음" 표시를 붙여 여는 것을 결정했습니다. **3단계 이후 모든 결과에는 "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."을 붙입니다.** 새 채팅 인계는 [docs/handoff_20261217_phase3.md](docs/handoff_20261217_phase3.md). 3단계 하드웨어·제어기(화면 없이)는 2026-12-18 [사전 등록](docs/phase3_preregistration.md) 뒤 구현했고 상태 기계·인터록·동특성 시험을 통과했습니다([결과](docs/phase3_results.md)). 첫 판에서 드러난 히터 단선 미검출·고착 히터 미차단·큰 온도 오버슈트는 새 사전 등록 뒤 고쳤습니다([수정판 결과](docs/phase3b_results.md)). 통과는 등록한 규칙대로 움직인다는 뜻일 뿐입니다. 4단계의 첫 부분인 4A 장비 확장(FOUP·이송기·가스 캐비닛·유틸리티, 화면 없이)은 [사전 등록](docs/phase4a_preregistration.md) 뒤 구현했습니다([결과](docs/phase4a_results.md)). 4B 증착 연결은 [사전 등록](docs/phase4b_preregistration.md) 뒤 구현했고, 묶음 오차 시험(A4) 하나가 기준을 넘어 **실패**로 기록했습니다. 묶음 눈금을 줄인 수정 후 값은 기준 안이지만 합격으로 세지 않습니다([결과](docs/phase4b_results.md)). 4C 조작 화면(한국어 12개 화면, Pyodide 웹 워커 + 로컬 브리지)은 [사전 등록](docs/phase4c_preregistration.md) 뒤 구현했고 로컬 브리지 판정에서 13개 중 12개 합격, **A10 두께 연결은 실패**(저장값이 장비 없는 런이라 기준이 맞지 않았음)입니다. Pyodide 판정은 CI 에서 확인합니다([결과](docs/phase4c_results.md)). 4D 판정·데모([사전 등록](docs/phase4d_preregistration.md))는 로컬 브리지 판정에서 하루 시나리오(E1)·CPython 동등성(E2)·화면 런 기준 저장값(E3)·모니터 9점 화면(E5)·회귀(R1)가 합격이고, **고장 회복(E4)은 사전 등록 순서로 19가지 중 9가지가 끝나지 않아 실패**입니다. 사용자 확인(E6)은 [체크리스트](docs/phase4d_user_check.md)로 대기 중입니다([결과](docs/phase4d_results.md)). 1단계는 2026-12-12 통과 기준을 모두 넘어 마감했습니다([docs/phase1.md](docs/phase1.md) 5절). 2단계 판정 절차는 실측을 열기 전에 [docs/phase2_preregistration.md](docs/phase2_preregistration.md)에 고정했고, Weerts TEMPRESS 첫 판정은 **실패**했습니다(같은 문서 3절). 두 번째 검증 데이터(Badgwell 1993 산업 퍼니스)도 같은 방식으로 고정한 뒤 판정했고, 주 기준(30점 모두 ±15 %)은 **28점 통과로 실패**했습니다. 중간부 27점은 모두 ±10 % 안이고 실패한 두 점은 가장자리 웨이퍼입니다([8절](docs/phase2_preregistration_badgwell1993.md)). 웨이퍼 안 두께 불균일(그림 13)도 같은 방식으로 고정한 뒤 판정했고 **실패**했습니다(순위 상관 −0.10, 웨이퍼 중간부 모델이 실측의 약 3배, [9절](docs/phase2_preregistration_badgwell1993_fig13.md)). 원인 후보는 기상 중간체 경로이며 사후 관찰일 뿐 모델은 바꾸지 않았습니다. 세 번째 독립 데이터(U.T. 반응기, AIChE 1992 그림 9·10)는 읽어 둔 뒤 [사전 등록](docs/phase2_preregistration_ut1992.md)과 예측 고정까지 마쳤고, 판정했고 주 기준(16점)은 14점 통과로 **실패**했습니다. 내부 12점은 모두 통과(모델 −1~−10 %)하고 양 끝 두 점만 어긋났습니다([8절](docs/phase2_preregistration_ut1992.md)). 2단계는 아직 통과하지 못했습니다. 판정 뒤에 받은 JES 1992 전문에는 SEMATECH 28런 성장 속도·불균일 표(표 IV·V)가 있어 데이터셋으로 넣었고(사전 등록 [문서](docs/phase2_preregistration_sematech28.md) 뒤에 판정했고 **전부 실패**: 모델이 26개 조건 모두에서 실측보다 낮고 평균 −33 %, 실란 몰분율이 낮을수록 더 낮음. 모델은 바꾸지 않았다. 8절), U.T. 표 VI 의 정확한 값으로 위 판정을 다시 계산해도 결론이 같았습니다([9절](docs/phase2_preregistration_ut1992.md)). 새로 받은 Holleman & Verweij 1993(U. Twente 평탄 온도 관, 수소 억제·영역 1 성장 속도)은 그림에서 읽어 둔 뒤 [사전 등록](docs/phase2_preregistration_holleman1993.md)과 판정 허용 범위까지 고정한 뒤 판정했고 **전부 실패**했다(모델의 수소 억제가 약 5배 강하고 영역 1 절대 속도도 약 1.9배 높음, 모델은 바꾸지 않았다. [6절](docs/phase2_preregistration_holleman1993.md)). 이어서 같은 논문의 그림 9(순수 실란, 웨이퍼 간격 5·15 mm)를 읽고 [사전 등록](docs/phase2_preregistration_holleman1993_fig9.md)을 고정했다(판정은 **실패**: 모델이 분압에 따라 18–23 nm/min 으로 평평해 실측의 가파른 상승과 간격 의존을 못 따라간다, 모델은 바꾸지 않았다. [6절](docs/phase2_preregistration_holleman1993_fig9.md). 그림 10·11 은 N2·He 가 엔진에 없어 읽기만 했다). 그림 2(슬롯 위치별 성장 속도)도 읽었지만 5·15 mm 웨이퍼가 한 실행에 섞여 있고 적재 순서를 확인하지 못해 균일 피치 엔진으로 정직하게 재현할 수 없어 계산하지 않고 보류했다([8절](docs/phase2_preregistration_holleman1993_fig9.md)). van den Brekel & Bollen 1981(Philips 저압 반응기, H2 대 N2 캐리어)의 그림 5 를 읽어 [사전 등록](docs/phase2_preregistration_vandenbrekel1981.md)·예측을 고정한 뒤 판정했고 **전부 실패**했다(모델 3.1 대 실측 13.7 nm/min, 모델의 H2 억제가 실측보다 훨씬 강하다. 모델은 바꾸지 않았다. C·D부). 엔진에 N2 불활성 종을 넣고(반응 속도 불변, N2 없으면 이전 결과와 비트 단위 동일) 같은 논문 그림 6(N2 캐리어) 11점을 [사전 등록](docs/phase2_preregistration_vandenbrekel1981_n2.md)대로 판정했고 **실패**했다(6/11 통과, 모델이 평균 +18 % 높음, 실란 분압 6 Pa 미만에서 +20 %). Claassen 1982 그림 5–8 을 읽어 H2 억제를 조사했고([문서](docs/phase2_h2_inhibition_investigation.md)), H2 흡착 상수 규모를 1/54.8 로 줄인 후보 매개변수(`weerts_full_kh_claassen`)가 보정에 안 쓴 H2 캐리어 온도 의존 3곡선을 통과했다([사전 등록](docs/phase2_preregistration_claassen1982_fig78.md), 기본 모델은 0/3). 다만 Weerts 자신의 H2 공급 실험과 충돌해 기본값은 바꾸지 않았다. Si3H8 문헌 조사 결과(원문 표 확인 전)는 같은 문서 9–13절이다(13절: Si3H8 열역학·기상·표면 입력은 저장소 Sandia 메커니즘에 이미 있었고 문헌 값과 교차 점검함. 병목은 입력이 아니라 새 모델을 판정할 독립 데이터). 850 K 불일치 조사는 [docs/phase2_investigation_weerts1996.md](docs/phase2_investigation_weerts1996.md)입니다. 2026-12-13 사용자가 연구실 사이 차이를 고려한 절충 기준(모양 지표는 연구실 범위 띠, 절대 속도는 연구실 배율 분포)을 승인했습니다([docs/phase2_consensus_reference.md](docs/phase2_consensus_reference.md)). 이 기준은 위의 기존 기준을 대체하지 않고 병기하며, 기존 기준으로는 2단계가 통과하지 못한 상태 그대로입니다. 0단계 기록은 [docs/phase0.md](docs/phase0.md)에 있습니다.

## 개발 환경

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python tools/check_env.py   # 환경 점검 + 테스트 전체
```

## 라이선스

[MIT](LICENSE). 논문 PDF와 유료 규격 문서는 저장소에 넣지 않습니다.

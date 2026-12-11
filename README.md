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
| 2 | 물리 정교화 | 보정에 쓰지 않은 실측 대비 축 방향 증착 속도 ±15%, 웨이퍼 안 분포 경향 일치 |
| 3 | 하드웨어·제어기 (화면 없이) | 상태 기계와 하드웨어 동특성 시험 |
| 4 | 2D 조작 화면, 첫 데모 | |
| 5 | 3D 장비 장면 | |

마감일은 두지 않고, 단계마다 통과 기준을 넘어야 다음으로 갑니다.
현재 단계는 **2단계(준비)**입니다. 1단계는 2026-12-12 통과 기준을 모두 넘어 마감했습니다([docs/phase1.md](docs/phase1.md) 5절). 2단계 판정 절차는 실측을 열기 전에 [docs/phase2_preregistration.md](docs/phase2_preregistration.md)에 고정했고, Weerts TEMPRESS 첫 판정은 **실패**했습니다(같은 문서 3절). 두 번째 검증 데이터(Badgwell 1993 산업 퍼니스)는 [판정 절차](docs/phase2_preregistration_badgwell1993.md)와 예측을 실측 비교 전에 고정했습니다. 850 K 불일치 조사는 [docs/phase2_investigation_weerts1996.md](docs/phase2_investigation_weerts1996.md)입니다. 0단계 기록은 [docs/phase0.md](docs/phase0.md)에 있습니다.

## 개발 환경

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python tools/check_env.py   # 환경 점검 + 테스트 전체
```

## 라이선스

[MIT](LICENSE). 논문 PDF와 유료 규격 문서는 저장소에 넣지 않습니다.

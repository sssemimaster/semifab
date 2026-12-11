# MATLAB 독립 구현 (1단계 통과 기준 2)

Weerts 1995 1차원 두 구역 LPCVD 모델을 MATLAB으로 따로 짠 것입니다. Python 구현(`semifab.reactor1d`)과 결과가 맞는지 확인하는 데 씁니다. 대상 모델은 SiH4/H2 두 성분과 6단계 표면 반응입니다.

## 실행 방법 (MATLAB)

1. 이 폴더(`matlab/`)를 MATLAB 현재 폴더로 엽니다.
2. 명령 창에서 `semifab_crosscheck`를 실행합니다. 조건 5개를 돌리고, 일반 노트북에서 1~3분 걸립니다.
3. `results/` 폴더에 다음 두 파일이 생깁니다.
   - `matlab_results.csv`: 조건 5개 × 웨이퍼 30장 결과
   - `matlab_run_info.txt`: MATLAB 버전, 실행 시각, 자체 점검 오차
4. 두 파일을 Claude에게 올리거나 저장소 `matlab/results/`에 커밋합니다. 그러면 `tests/test_matlab_crosscheck.py::test_matlab_run_matches_python`이 Python 기준 결과(`reference/python_reference.csv`)와 비교해 판정합니다.

필요한 것: MATLAB R2016b 이상(`jsondecode`, `bvp5c`). 툴박스는 필요 없습니다.

실행하면 맨 처음에 `자체 점검 (ν=1, 1차 반응, 베셀 해)` 줄이 나옵니다. 오차가 1e-8보다 크면 결과 파일을 쓰기 전에 알려 주세요.

## 무엇이 독립인가

| 항목 | Python | MATLAB (이 폴더) |
|---|---|---|
| 입력 | `data/parameters/*.yaml` | `inputs.json`: 원시 상수만 있고 유도량은 없음 |
| 확산 계수 | 채프먼-엔스코그 + Neufeld Ω | 같은 식을 따로 계산 |
| 빈자리 비율 θ | 구간 뉴턴 | 3차 다항식 근(`roots`) + 뉴턴 다듬기 |
| 웨이퍼 사이 | 유한 체적 + 뉴턴 | `bvp5c`, 무차원 1계 연립(ρ = r/Rw) |
| 가장자리 플럭스 표 | 체비셰프 33점 | 체비셰프 41점, 무게 중심 보간 직접 작성 |
| 환형 구역 | `solve_bvp` | `bvp5c` |
| 웨이퍼 평균 속도 | 셀 합 | 질량 수지(ΔJ/Rw)와 가우스–르장드르 적분 둘 다 계산, 차이를 기록 |

## 파일

- `semifab_crosscheck.m`: 본체(함수 파일 하나)
- `inputs.json`: `tools/export_matlab_inputs.py`가 만듭니다. 데이터가 바뀌면 다시 실행합니다(테스트가 최신인지 확인).
- `reference/python_reference.csv`: 같은 조건의 Python 결과. Python 쪽 웨이퍼 사이 격자는 800칸입니다.
- `octave_shim/`: Octave에는 `bvp5c`, `bvpinit`, `bvpset`, `deval`이 없어서 넣은 시험용 대체 풀이기입니다(Hermite–Simpson 콜로케이션). **MATLAB에서는 쓰지 않습니다.** Octave 실행 결과는 코드 점검용이고 판정에는 쓰지 않습니다.

## 비교 허용 오차

`tests/test_matlab_crosscheck.py` 머리말에 근거를 적었습니다.

| 항목 | 허용 오차 |
|---|---|
| 확산 계수, 속도 상수, Pe | 1e-12 |
| 전환율, 가장자리 몰분율 | 절대 1e-7 |
| 성장 속도 | 상대 1e-7 |
| 불균일도 | 상대 1e-5 |

작업 환경에서 Octave(대체 풀이기)로 돌린 결과는 다음과 같았습니다. MATLAB 결과는 아직 없습니다.

| 항목 | Octave 대 Python 최대 차이 |
|---|---|
| 성장 속도 | 상대 1.8e-9 |
| 전환율 | 6.6e-10 |
| 불균일도 | 상대 3.9e-7 |

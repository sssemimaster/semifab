# 라이브러리 호환성 점검 (0단계)

공개 데모는 브라우저에서 Pyodide(WebAssembly로 컴파일한 CPython)로 엔진을 돌릴 계획입니다.
그래서 엔진 핵심이 기댈 라이브러리가 Pyodide에서 돌아가는지 먼저 확인했습니다.

점검일: 2026-12-11

## 확인 방법

1. npm `pyodide@314.0.8` 패키지의 `pyodide-lock.json`을 열어, 기본 제공 패키지 목록을 직접 확인했습니다. 이 버전은 Python 3.14.2, Emscripten 5.0.3 기반입니다.
2. PyPI에서 각 패키지의 배포 파일(wheel)을 내려받아 순수 Python인지(`py3-none-any`), C/Cython 확장이 있는지 확인했습니다.
3. 실제 Pyodide 실행은 `tools/pyodide_check/check.mjs`로 합니다. 개발 컨테이너에서는 CDN 접근이 막혀 실행하지 못했고, GitHub Actions의 `Pyodide 호환성` 작업에서 매번 돌립니다. 결과는 작업 산출물 `result.json`으로 남습니다.

## 결과

| 패키지 | Pyodide 기본 제공 | PyPI 배포 형태 | 판단 |
|---|---|---|---|
| numpy | 있음 (2.4.6) | | 핵심 의존성 |
| scipy | 있음 (1.18.0) | | 핵심 의존성. `scipy.stats.qmc`, `scipy.stats.sobol_indices` 포함 |
| pyyaml | 있음 (6.0.3) | | 핵심 의존성 (데이터 파일) |
| pandas, matplotlib | 있음 | | 필요할 때만 |
| chaospy 4.3.21 | 없음 | 순수 Python | 의존성 numpoly 최신(1.3.9)은 Cython 확장이 있는 소스 배포뿐. 1.2.14는 순수 wheel이 있어 micropip 설치 가능성은 있으나 CI 실행으로 확인 필요 |
| SALib 1.6.0 | 없음 | 순수 Python | 의존성 multiprocess 0.70.19에 py314 wheel 있음. 설치 가능성 있음, CI로 확인. 병렬 실행 기능은 브라우저에서 기대하지 않음 |
| Cantera 3.2.0 | 없음 | 플랫폼 바이너리만 | 브라우저 불가 |
| Numba 0.68.1 | 없음 | 플랫폼 바이너리 + LLVM | 브라우저 불가. WebAssembly용 빌드가 존재하지 않음 |

## 로컬 교차 확인

같은 시험 함수 Y = x₀² + x₁ (x₀, x₁ ~ 균등분포[0, 1])로 세 방법을 비교했습니다.
해석해: Var(x₀²) = 1/5 − 1/9 = 4/45, Var(x₁) = 1/12 이므로 1차 Sobol 지수는 S₁ = (0.516, 0.484), 평균은 5/6 = 0.8333.

| 방법 | 결과 |
|---|---|
| `scipy.stats.sobol_indices` (n = 1024) | S₁ = (0.516, 0.484) |
| SALib Sobol (N = 256) | S₁ = (0.517, 0.484) |
| chaospy 3차 다항식 카오스 | 평균 0.8333 |

## 결정

- 엔진 핵심은 **numpy, scipy, pyyaml만** 씁니다. 그래야 로컬과 브라우저에서 같은 코드가 돕니다.
- 불확도 정량화의 기본 경로는 scipy(`qmc` 준난수 표본, `sobol_indices`)로 만듭니다.
- chaospy, SALib는 **로컬 교차 검증용**으로 씁니다 (`pip install -e ".[crosscheck]"`). 브라우저 설치가 CI에서 확인되면 데모에서도 쓸 수 있습니다.
- Cantera는 **로컬 교차 검증 전용**입니다. 열역학 물성 비교와 1단계 통과 기준 계산에 씁니다. 엔진의 반응 속도 계산은 직접 구현합니다.
- Numba는 쓰지 않습니다. 반복 계산은 numpy 벡터화로 처리합니다.

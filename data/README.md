# data/ 규칙

이 폴더의 값은 모두 출처가 있어야 하고, 어떻게 읽었는지와 원문 확인 여부가 적혀 있어야 합니다.
규칙은 `src/semifab/data.py` 가 검사하고, `pytest` 가 매번 돌립니다.

## 파일

| 파일 | 내용 |
|---|---|
| `sources.yaml` | 출처 목록 (논문, 보고서, 사양서, 대학 장비 페이지) |
| `parameters/*.yaml` | 출처가 붙은 값 |
| `datasets/*.yaml` | 출처가 붙은 실측 표 (열마다 단위) |

## 값 하나에 반드시 붙는 것

| 항목 | 뜻 |
|---|---|
| `source` | `sources.yaml` 의 키 |
| `extraction` | 어디서 읽었나: `abstract`, `full_text`, `digitized_figure`, `datasheet`, `web_page`, `software_example`, `handbook` |
| `checked` | 원문과 직접 대조했는가. `true` 이면 `locator`(쪽·표·그림 번호)가 필수 |
| `use` | 쓰임새 (아래) |
| `conditions` | 값이 성립하는 조건 (온도, 압력 범위 등) |

지수 표기는 부호를 붙여 `1.33e+5` 처럼 씁니다. YAML 은 `1.33e5` 를 문자열로 읽고, 검사기가 이를 오류로 막습니다.

## 쓰임새 (`use`)

- `model_input`: 엔진이 계산에 쓰는 물리 파라미터
- `validation`: 보정에 쓰지 않고 남겨 두는 실측. 단계 통과 판정에만 쓴다
- `scale_check`: 대학 클린룸 레시피 같은 대략값. 규모가 맞는지 보는 용도이고 보정·검증 어디에도 쓰지 않는다
- `spec`: 하드웨어·실험 장치 사양
- `literature_fit`: 다른 연구자가 자기 실측에 맞춘 값. 비교만 하고 엔진 입력으로 쓰지 않는다. 그 실측이 우리 검증 데이터면 더더욱 쓰지 않는다

**검증 데이터로 파라미터를 맞추지 않습니다.** 같은 측정이 `model_input` 과 `validation` 에 동시에 들어갈 수 없습니다.

## 보정용·검증용 나누기 (`splits.yaml`)

`use: validation` 인 데이터셋은 모두 `splits.yaml` 에서 역할이 정해져 있어야 합니다(`src/semifab/splits.py` 가 검사).

- 반응 속도 상수는 어떤 반응기 실측에도 맞추지 않습니다. 반응식은 반응기와 독립인 실험실 측정(Weerts 1995)에서만 옵니다.
- 맞춰도 되는 값은 `allowed_calibration_parameters`(지금은 열전대–웨이퍼 온도 차이 하나)뿐이고, `calibration_allowed` 로 지정한 런에서만 맞춥니다.
- Lin 1990 은 1~12회가 보정 허용, 13~24회가 판정 전용입니다. 나머지 반응기 실측은 모두 판정 전용입니다.
- 판정 코드는 `semifab.splits.rows_for(데이터셋, "validation_holdout")` 로만 행을 받습니다.

## 저작권

- 논문 PDF, 유료 규격 문서(SEMI E95 등)는 저장소에 넣지 않습니다. `.gitignore` 가 `*.pdf` 를 막습니다.
- 논문 표·그래프에서 읽은 **수치**만 출처와 위치를 붙여 저장합니다.
- 그래프를 디지타이징했으면 `extraction: digitized_figure` 로 표시하고, 디지타이징 오차를 `note` 에 적습니다.

## 인용 추적

- `sources.yaml` 의 `cites`: 이 출처가 참고문헌으로 가리키는 다른 출처 (확인한 것만)
- `sources.yaml` 의 `how_to_get`: 원문을 받는 방법. 유료 출처는 필수
- 값의 `original_source`: 다른 문헌이 인용한 값을 가져왔을 때(2차 인용) 원래 출처
- [docs/citations.md](../docs/citations.md): 출처별로 어떤 값을 어디서 가져왔는지 자동으로 만든 표. `python -m semifab.citations > docs/citations.md`

## 실측 표 (`datasets/`)

파일 하나에 `dataset` 하나. `source`, `locator`, `extraction`, `checked`, `use`, `columns`(이름·단위), `rows` 가 필수입니다.
원문 표에 서로 맞지 않는 값이 있으면 고치지 않고 그대로 옮긴 뒤 `note` 에 적고, 테스트로 그 목록을 고정합니다.

## 현재 상태

출처·매개변수·데이터셋 수와 원문 확인 여부는 [docs/citations.md](../docs/citations.md) 에 자동으로 정리됩니다.
아직 구하지 못한 원문은 [docs/literature-to-find.md](../docs/literature-to-find.md) 에 있습니다.

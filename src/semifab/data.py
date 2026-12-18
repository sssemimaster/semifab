"""출처가 붙은 파라미터 데이터 불러오기와 규칙 검사.

규칙은 data/README.md 에 사람이 읽는 형태로 적혀 있고, 여기서 기계적으로 검사한다.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

ALLOWED_UNITS = {
    "1",
    "L/s",
    "degC/min",
    "g/mol",
    "atm*cm^2/(s*K^s)",
    "K^2",
    "m^3*Pa/(K*s*sccm)",
    "1e-6 P",
    "1e-6 cal/(cm*s*K)",
    "1/cm",
    "W/(m^2*K)",
    "eV/K",
    "eV^0.5/cm",
    "1/(eV*cm)",
    "cm^2/(um^2*K)",
    "1/(cm*um^2*K^1.5)",
    "m^3/(mol*s)",
    "m^3/mol",
    "mol/m^2",
    "J/mol",
    "eV",
    "mol/cm^2",
    "g/cm^3",
    "m^3/h",
    "Torr",
    "mTorr",
    "s",
    "percent",
    "percent_of_setpoint",
    "degC",
    "sccm",
    "angstrom/min",
    "nm/min",
    "min/nm",
    "nm/s",
    "nm/(s*Torr)",
    "K",
    "kJ/mol",
    "kcal/mol",
    "cm",
    "mm",
    "cm^2",
    "degC/cm",
    "ln(angstrom/min)",
    "1e9 dyn/cm^2",
    "log10(percent)",
    "Pa",
    "1/m",
    "1/sccm",
    "cm/angstrom",
    "angstrom/(min*mTorr^alpha)",
    "mm/min",
    "m",
    "um",
    "angstrom",
    "1/s",
    "cal/mol",
    "cm^3/(mol*s)",
    "cm^3/(molecule*s)",
    "mol/(m^2*s*atm)",
    "atm^-0.5",
    "1/atm",
    "cal/(cm*s*K)",
    "cm^5/(mol^2*s)",
    "ohm*mm^2/m",
    "W/(m*K)",
    "J/(mol*K)",
    "mTorr/min",
    "K^-1",
    "K^-2",
    "K^-3",
    "K^-4",
    "cm^2/(mol*s)",
    "Pa*s",
    "Pa*s/K",
    "Pa*s/K^2",
    "Pa*s/K^3",
    "Pa*s/K^4",
    "W/(m*K^2)",
    "W/(m*K^3)",
    "W/(m*K^4)",
    "W/(m*K^5)",
    "J/(g*K)",
    "kJ/(kg*K)",
    "MPa",
    "1e-6/K",
    "1e-6",  # 무차원 비율 (ppm, 길이 변화 ΔL/L)
    "1e-3",  # 무차원 비율 (‰)
    "W/(cm*K)",
    "mW/(m*K)",
    "cal/(g*K)",
    "J/(kg*K)",
    "g/L",
    "kg/m^3",
    "nm",
    "psig",
    "ppm",
    "kg",
    "L/min",
}

# 쓰임새. 엔진 입력과 검증 데이터는 절대 겹치지 않는다.
ALLOWED_USES = {
    "model_input",  # 엔진이 계산에 쓰는 물리 파라미터
    "validation",  # 보정에 쓰지 않고 남겨 두는 실측 (단계 통과 판정용)
    "scale_check",  # 규모 확인용 대략값. 보정·검증 어디에도 쓰지 않는다
    "spec",  # 하드웨어·실험 장치 사양
    "literature_fit",  # 다른 연구자가 실측에 맞춘 값. 비교용으로만 쓰고 엔진 입력으로 쓰지 않는다
}

# 값을 어디서 읽었는가
ALLOWED_EXTRACTIONS = {
    "abstract",  # 초록·요약에서 읽음. 원문 확인 필요
    "full_text",  # 본문 문장·표에서 읽음
    "digitized_figure",  # 그래프를 디지타이징함
    "datasheet",  # 제조사 사양서
    "web_page",  # 대학 장비 페이지 등
    "software_example",  # 소프트웨어 예제 입력값 (측정값 아님)
    "handbook",  # 교과서·핸드북의 표준 물성
    "data_file",  # 공개 기계 판독 데이터 파일(반응 메커니즘·열역학 계수)을 줄 단위로 읽음
}

ALLOWED_ACCESS = {"open", "paywalled", "unknown"}

# 아직 값을 뽑지 않은 출처의 예정 용도. reference 는 수치 없이 다른 출처를 가리키는 데만 쓰는 출처.
ALLOWED_PLANNED_USES = ALLOWED_USES | {"reference"}

REQUIRED_PARAM_KEYS = {
    "id",
    "quantity",
    "value",
    "unit",
    "source",
    "extraction",
    "checked",
    "use",
}
REQUIRED_SOURCE_KEYS = {"kind", "year", "access", "citation_checked"}
REQUIRED_DATASET_KEYS = {
    "id",
    "description",
    "source",
    "locator",
    "extraction",
    "checked",
    "use",
    "columns",
    "rows",
}


class DataRuleError(ValueError):
    """data/ 규칙 위반."""


@dataclass(frozen=True)
class Parameter:
    id: str
    quantity: str
    value: float | tuple[float, float]
    unit: str
    source: str
    extraction: str
    checked: bool
    use: str
    conditions: dict[str, Any]
    locator: str | None
    note: str
    file: str
    original_source: str | None = None


def _is_number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _parse_value(raw: Any, where: str) -> float | tuple[float, float]:
    if _is_number(raw):
        return float(raw)
    if isinstance(raw, list) and len(raw) == 2 and all(_is_number(v) for v in raw):
        lo, hi = float(raw[0]), float(raw[1])
        if lo > hi:
            raise DataRuleError(f"{where}: 범위 하한 {lo} 가 상한 {hi} 보다 큽니다")
        return (lo, hi)
    raise DataRuleError(f"{where}: value 는 숫자 또는 [하한, 상한] 이어야 합니다")


def load_sources(data_dir: Path = DATA_DIR) -> dict[str, dict[str, Any]]:
    doc = yaml.safe_load((data_dir / "sources.yaml").read_text(encoding="utf-8"))
    sources = doc.get("sources") or {}
    for key, src in sources.items():
        missing = REQUIRED_SOURCE_KEYS - src.keys()
        if missing:
            raise DataRuleError(f"출처 {key}: 필수 항목 누락 {sorted(missing)}")
        if src["access"] not in ALLOWED_ACCESS:
            raise DataRuleError(f"출처 {key}: access 값 {src['access']!r} 허용 안 됨")
        if not isinstance(src["citation_checked"], bool):
            raise DataRuleError(f"출처 {key}: citation_checked 는 true/false")
        for use in src.get("planned_use") or []:
            if use not in ALLOWED_PLANNED_USES:
                raise DataRuleError(f"출처 {key}: planned_use {use!r} 허용 안 됨")
    for key, src in sources.items():
        for cited in src.get("cites") or []:
            if cited not in sources:
                raise DataRuleError(f"출처 {key}: cites 의 {cited!r} 가 sources.yaml 에 없음")
            if cited == key:
                raise DataRuleError(f"출처 {key}: 자기 자신을 cites 에 넣음")
    return sources


def _check_original_source(raw: dict[str, Any], sources: dict[str, Any], where: str) -> str | None:
    """2차 인용이면 원 출처를 적는다. 원 출처는 sources.yaml 에 있어야 하고, 인용한 출처와 달라야 한다."""
    orig = raw.get("original_source")
    if orig is None:
        return None
    if orig not in sources:
        raise DataRuleError(f"{where}: original_source {orig!r} 가 sources.yaml 에 없음")
    if orig == raw["source"]:
        raise DataRuleError(f"{where}: original_source 가 source 와 같음")
    return orig


def load_parameters(data_dir: Path = DATA_DIR) -> list[Parameter]:
    sources = load_sources(data_dir)
    params: list[Parameter] = []
    seen: set[str] = set()
    for path in sorted((data_dir / "parameters").glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for raw in doc.get("parameters") or []:
            where = f"{path.name}:{raw.get('id', '?')}"
            missing = REQUIRED_PARAM_KEYS - raw.keys()
            if missing:
                raise DataRuleError(f"{where}: 필수 항목 누락 {sorted(missing)}")
            if raw["id"] in seen:
                raise DataRuleError(f"{where}: id 중복")
            seen.add(raw["id"])
            if raw["source"] not in sources:
                raise DataRuleError(f"{where}: 출처 {raw['source']!r} 가 sources.yaml 에 없음")
            if raw["unit"] not in ALLOWED_UNITS:
                raise DataRuleError(f"{where}: 단위 {raw['unit']!r} 허용 안 됨")
            if raw["use"] not in ALLOWED_USES:
                raise DataRuleError(f"{where}: use {raw['use']!r} 허용 안 됨")
            if raw["extraction"] not in ALLOWED_EXTRACTIONS:
                raise DataRuleError(f"{where}: extraction {raw['extraction']!r} 허용 안 됨")
            if not isinstance(raw["checked"], bool):
                raise DataRuleError(f"{where}: checked 는 true/false")
            if raw["checked"] and not raw.get("locator"):
                raise DataRuleError(f"{where}: 원문 확인(checked)한 값은 locator(쪽·표·그림)가 필요")
            conditions = raw.get("conditions") or {}
            for ck, cv in conditions.items():
                _parse_value(cv, f"{where}.conditions.{ck}")
            original_source = _check_original_source(raw, sources, where)
            params.append(
                Parameter(
                    id=raw["id"],
                    quantity=raw["quantity"],
                    value=_parse_value(raw["value"], where),
                    unit=raw["unit"],
                    source=raw["source"],
                    extraction=raw["extraction"],
                    checked=raw["checked"],
                    use=raw["use"],
                    conditions=conditions,
                    locator=raw.get("locator"),
                    note=raw.get("note", ""),
                    file=path.name,
                    original_source=original_source,
                )
            )
    return params


@dataclass(frozen=True)
class Dataset:
    """표 형태의 실측. 열마다 단위가 붙는다."""

    id: str
    description: str
    source: str
    locator: str
    extraction: str
    checked: bool
    use: str
    columns: tuple[str, ...]
    units: dict[str, str]
    rows: tuple[tuple[float, ...], ...]
    fixed_conditions: dict[str, Any]
    note: str
    file: str
    original_source: str | None = None

    def column(self, name: str) -> list[float]:
        i = self.columns.index(name)
        return [r[i] for r in self.rows]


def load_datasets(data_dir: Path = DATA_DIR) -> list[Dataset]:
    sources = load_sources(data_dir)
    out: list[Dataset] = []
    seen: set[str] = set()
    for path in sorted((data_dir / "datasets").glob("*.yaml")):
        raw = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("dataset") or {}
        where = f"{path.name}:{raw.get('id', '?')}"
        missing = REQUIRED_DATASET_KEYS - raw.keys()
        if missing:
            raise DataRuleError(f"{where}: 필수 항목 누락 {sorted(missing)}")
        if raw["id"] in seen:
            raise DataRuleError(f"{where}: id 중복")
        seen.add(raw["id"])
        if raw["source"] not in sources:
            raise DataRuleError(f"{where}: 출처 {raw['source']!r} 가 sources.yaml 에 없음")
        if raw["use"] not in ALLOWED_USES:
            raise DataRuleError(f"{where}: use {raw['use']!r} 허용 안 됨")
        if raw["extraction"] not in ALLOWED_EXTRACTIONS:
            raise DataRuleError(f"{where}: extraction {raw['extraction']!r} 허용 안 됨")
        if not isinstance(raw["checked"], bool):
            raise DataRuleError(f"{where}: checked 는 true/false")
        if raw["checked"] and not raw.get("locator"):
            raise DataRuleError(f"{where}: 원문 확인(checked)한 값은 locator(쪽·표·그림)가 필요")
        names: list[str] = []
        units: dict[str, str] = {}
        for col in raw["columns"]:
            name, unit = col.get("name"), col.get("unit")
            if not name or name in units:
                raise DataRuleError(f"{where}: 열 이름이 비었거나 중복 ({name!r})")
            if unit not in ALLOWED_UNITS:
                raise DataRuleError(f"{where}: 열 {name} 의 단위 {unit!r} 허용 안 됨")
            names.append(name)
            units[name] = unit
        rows = []
        for i, row in enumerate(raw["rows"]):
            if len(row) != len(names):
                raise DataRuleError(f"{where}: {i + 1}번째 행의 값 개수 {len(row)} 가 열 개수 {len(names)} 와 다름")
            if not all(_is_number(v) for v in row):
                raise DataRuleError(f"{where}: {i + 1}번째 행에 숫자가 아닌 값")
            rows.append(tuple(float(v) for v in row))
        if not rows:
            raise DataRuleError(f"{where}: 행이 없음")
        original_source = _check_original_source(raw, sources, where)
        fixed = raw.get("fixed_conditions") or {}
        for ck, cv in fixed.items():
            _parse_value(cv, f"{where}.fixed_conditions.{ck}")
        out.append(
            Dataset(
                id=raw["id"],
                description=raw["description"],
                source=raw["source"],
                locator=raw["locator"],
                extraction=raw["extraction"],
                checked=raw["checked"],
                use=raw["use"],
                columns=tuple(names),
                units=units,
                rows=tuple(rows),
                fixed_conditions=fixed,
                note=raw.get("note", ""),
                file=path.name,
                original_source=original_source,
            )
        )
    return out

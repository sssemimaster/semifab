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
}

# 쓰임새. 엔진 입력과 검증 데이터는 절대 겹치지 않는다.
ALLOWED_USES = {
    "model_input",  # 엔진이 계산에 쓰는 물리 파라미터
    "validation",  # 보정에 쓰지 않고 남겨 두는 실측 (단계 통과 판정용)
    "scale_check",  # 규모 확인용 대략값. 보정·검증 어디에도 쓰지 않는다
    "spec",  # 하드웨어 사양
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
}

ALLOWED_ACCESS = {"open", "paywalled", "unknown"}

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
    return sources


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
                )
            )
    return params

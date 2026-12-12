"""보정용·검증용 데이터 나누기(data/splits.yaml) 를 읽고 규칙을 검사한다.

규칙
- use: validation 인 데이터셋은 모두 splits.yaml 에 있어야 한다.
- key 로 나눈 데이터셋은 모든 행이 정확히 한 그룹에 들어가야 한다.
- calibration_allowed 그룹은 allowed_calibration_parameters 안의 값만 맞출 수 있다.
- 반응기 실측 데이터셋마다 validation_holdout(또는 shape_only) 그룹이 하나 이상 있어야 한다.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from semifab.data import DATA_DIR, DataRuleError, load_datasets

ROLES = {"validation_holdout", "calibration_allowed", "shape_only", "measured_input", "property_crosscheck", "spent_validation"}


@dataclass(frozen=True)
class Group:
    dataset: str
    role: str
    rows: tuple  # 키 값들, 또는 ("all",)
    calibrate_only: tuple[str, ...]
    reason: str


def load_splits(data_dir: Path = DATA_DIR) -> list[Group]:
    doc = yaml.safe_load((data_dir / "splits.yaml").read_text(encoding="utf-8"))
    allowed = set(doc.get("allowed_calibration_parameters") or [])
    datasets = {d.id: d for d in load_datasets(data_dir)}
    groups: list[Group] = []
    seen: set[str] = set()
    for entry in doc["splits"]:
        ds_id = entry["dataset"]
        if ds_id not in datasets:
            raise DataRuleError(f"splits: 데이터셋 {ds_id!r} 없음")
        if ds_id in seen:
            raise DataRuleError(f"splits: {ds_id} 중복")
        seen.add(ds_id)
        ds = datasets[ds_id]
        key = entry.get("key")
        covered: list = []
        roles = []
        for g in entry["groups"]:
            role = g["role"]
            if role not in ROLES:
                raise DataRuleError(f"splits {ds_id}: 역할 {role!r} 허용 안 됨")
            if not g.get("reason"):
                raise DataRuleError(f"splits {ds_id}: 그룹마다 reason 이 필요")
            cal = tuple(g.get("calibrate_only") or ())
            if role == "calibration_allowed":
                if not cal or not set(cal) <= allowed:
                    raise DataRuleError(f"splits {ds_id}: calibrate_only {cal} 는 {sorted(allowed)} 안이어야 함")
            elif cal:
                raise DataRuleError(f"splits {ds_id}: {role} 그룹에는 calibrate_only 를 둘 수 없음")
            rows = g["rows"]
            if rows == "all":
                if key is not None:
                    raise DataRuleError(f"splits {ds_id}: key 를 쓰면 rows 를 나열해야 함")
                rows_t: tuple = ("all",)
            else:
                if key is None:
                    raise DataRuleError(f"splits {ds_id}: 행을 나열하려면 key 가 필요")
                rows_t = tuple(rows)
                covered.extend(rows_t)
            roles.append(role)
            groups.append(Group(ds_id, role, rows_t, cal, g["reason"]))
        if key is not None:
            keys = list(ds.column(key))
            if sorted(covered) != sorted(keys):
                raise DataRuleError(f"splits {ds_id}: 모든 {key} 가 정확히 한 그룹에 들어가야 함")
        elif len(entry["groups"]) != 1:
            raise DataRuleError(f"splits {ds_id}: key 없이 rows: all 은 그룹 하나만")
        if "calibration_allowed" in roles and "validation_holdout" not in roles:
            raise DataRuleError(f"splits {ds_id}: 보정 그룹이 있으면 판정용 그룹도 있어야 함")
    missing = {d.id for d in datasets.values() if d.use == "validation"} - seen
    if missing:
        raise DataRuleError(f"splits: 검증 데이터셋이 splits.yaml 에 없음 {sorted(missing)}")
    return groups


def rows_for(dataset_id: str, role: str, data_dir: Path = DATA_DIR) -> list[tuple]:
    """해당 역할에 속한 데이터 행. 판정 코드는 반드시 이 함수로 행을 받는다."""
    groups = [g for g in load_splits(data_dir) if g.dataset == dataset_id and g.role == role]
    ds = next(d for d in load_datasets(data_dir) if d.id == dataset_id)
    if not groups:
        return []
    doc = yaml.safe_load((data_dir / "splits.yaml").read_text(encoding="utf-8"))
    key = next(e for e in doc["splits"] if e["dataset"] == dataset_id).get("key")
    if key is None:
        return list(ds.rows)
    idx = ds.columns.index(key)
    wanted = {v for g in groups for v in g.rows}
    return [r for r in ds.rows if r[idx] in wanted]

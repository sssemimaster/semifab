"""인용 기록 만들기: 어느 출처에서 어떤 값을 어디서 가져왔는지 data/ 에서 자동으로 정리한다.

손으로 쓰는 목록은 데이터와 어긋나기 쉬워서, docs/citations.md 는 이 모듈이 만든다.
    python -m semifab.citations > docs/citations.md
테스트가 파일이 최신인지 확인한다.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from .data import DATA_DIR, Dataset, Parameter, load_datasets, load_parameters, load_sources

USE_LABEL = {
    "model_input": "엔진 입력",
    "validation": "검증",
    "scale_check": "규모 확인",
    "spec": "장치 사양",
    "literature_fit": "문헌 맞춤값(비교용)",
    "reference": "참고(수치 없음)",
}
ACCESS_LABEL = {"open": "무료", "paywalled": "유료", "unknown": "확인 필요"}


def _fmt_value(v: float | tuple[float, float]) -> str:
    if isinstance(v, tuple):
        return f"{v[0]:g}–{v[1]:g}"
    return f"{v:g}"


def _citation_line(key: str, src: dict[str, Any]) -> str:
    authors = ", ".join(src.get("authors") or []) or "저자 미상"
    year = src.get("year") or "연도 미상"
    title = src.get("title") or "(제목 확인 필요)"
    where = src.get("venue") or src.get("publisher") or ""
    ident = src.get("identifier")
    parts = [f"{authors} ({year}). {title}."]
    if where:
        parts.append(f"{where}.")
    if ident:
        parts.append(f"`{ident}`")
    if not src.get("citation_checked"):
        parts.append("— 서지 미확인")
    return " ".join(parts)


def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_citations(data_dir: Path = DATA_DIR) -> str:
    sources = load_sources(data_dir)
    params = load_parameters(data_dir)
    datasets = load_datasets(data_dir)

    by_source: dict[str, list[Parameter | Dataset]] = defaultdict(list)
    for item in [*params, *datasets]:
        by_source[item.source].append(item)
    secondary = [i for i in [*params, *datasets] if i.original_source]

    cited_by: dict[str, list[str]] = defaultdict(list)
    for key, src in sources.items():
        for c in src.get("cites") or []:
            cited_by[c].append(key)
    for item in secondary:
        cited_by[item.original_source].append(f"{item.source} ({item.id})")

    n_checked = sum(1 for i in [*params, *datasets] if i.checked)
    lines: list[str] = [
        "# 인용 기록",
        "",
        "> 이 파일은 `python -m semifab.citations > docs/citations.md` 로 만든다. 손으로 고치지 말고 `data/` 를 고친 뒤 다시 만든다.",
        "",
        "어느 출처에서 어떤 값을 가져왔고, 원문 어디에 있으며, 어디에 쓰는지 정리한 표입니다.",
        "",
        f"- 출처 {len(sources)}개 중 값을 가져온 출처 {len(by_source)}개",
        f"- 파라미터 {len(params)}개, 실측 표 {len(datasets)}개 (원문 대조 완료 {n_checked}개)",
        f"- 2차 인용 {len(secondary)}개 (다른 문헌이 인용한 값을 가져온 것. 원 출처를 따로 적음)",
        "",
        "쓰임새: " + ", ".join(f"`{k}` {v}" for k, v in USE_LABEL.items()),
        "",
        "## 값을 가져온 출처",
        "",
    ]

    def source_header(key: str, src: dict[str, Any]) -> None:
        lines.append(f"### `{key}`")
        lines.append("")
        lines.append(_citation_line(key, src))
        lines.append("")
        access = ACCESS_LABEL.get(src["access"], src["access"])
        how = src.get("how_to_get")
        lines.append(f"- 접근: {access}")
        if how:
            lines.append(f"- 받는 방법: {how}")
        if src.get("url"):
            lines.append(f"- 주소: {src['url']}")
        if src.get("reactor"):
            lines.append(f"- 장치: {src['reactor']}")
        if src.get("cites"):
            lines.append("- 이 출처가 가리키는 출처: " + ", ".join(f"`{c}`" for c in src["cites"]))
        if cited_by.get(key):
            lines.append("- 이 출처를 인용한 곳: " + ", ".join(f"`{c}`" for c in sorted(cited_by[key])))

    for key in sorted(by_source):
        src = sources[key]
        source_header(key, src)
        lines.append("")
        lines.append("| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |")
        lines.append("|---|---|---|---|---|---|---|")
        for item in sorted(by_source[key], key=lambda i: i.id):
            if isinstance(item, Dataset):
                kind = f"실측 표 ({len(item.rows)}행)"
                value = ", ".join(item.columns)
                unit = "열별"
            else:
                kind = item.quantity
                value = _fmt_value(item.value)
                unit = item.unit
            loc = item.locator or "—"
            if item.original_source:
                loc += f" (원 출처 `{item.original_source}`)"
            check = "예" if item.checked else "아니오"
            lines.append(
                f"| `{item.id}` | {_escape(kind)} | {_escape(value)} | {_escape(unit)} | "
                f"{USE_LABEL[item.use]} | {_escape(loc)} | {check} |"
            )
        lines.append("")

    lines += ["## 아직 값을 가져오지 않은 출처", ""]
    lines.append("| 출처 | 서지 | 접근 | 받는 방법 | 쓸 예정 |")
    lines.append("|---|---|---|---|---|")
    for key in sorted(set(sources) - set(by_source)):
        src = sources[key]
        planned = ", ".join(USE_LABEL.get(u, u) for u in src.get("planned_use") or []) or "—"
        lines.append(
            f"| `{key}` | {_escape(_citation_line(key, src))} | {ACCESS_LABEL.get(src['access'], src['access'])} | "
            f"{_escape(src.get('how_to_get') or '—')} | {planned} |"
        )
    lines.append("")

    if secondary:
        lines += ["## 2차 인용", "", "| id | 가져온 곳 | 원 출처 | 원 출처 접근 |", "|---|---|---|---|"]
        for item in sorted(secondary, key=lambda i: i.id):
            orig = sources[item.original_source]
            lines.append(
                f"| `{item.id}` | `{item.source}` | `{item.original_source}` | "
                f"{ACCESS_LABEL.get(orig['access'], orig['access'])} |"
            )
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render_citations(), end="")

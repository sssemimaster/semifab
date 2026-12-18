"""web/manifest.json 을 만든다: 브라우저(Pyodide)가 받아 써야 할 파이썬 소스와 자료 파일 목록.

`python tools/make_web_manifest.py` 로 다시 만들고, `--check` 는 최신인지만 본다(어긋나면 종료 코드 1).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "manifest.json"


def build() -> str:
    files = sorted(
        p.relative_to(ROOT).as_posix()
        for base in ("src/semifab", "data")
        for p in (ROOT / base).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix in (".py", ".yaml", ".yml", ".json", ".md")
    )
    return json.dumps({"files": files}, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("최신" if ok else "web/manifest.json 이 최신이 아닙니다: python tools/make_web_manifest.py")
        sys.exit(0 if ok else 1)
    OUT.write_text(text, encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(json.loads(text)['files'])} 개 파일")

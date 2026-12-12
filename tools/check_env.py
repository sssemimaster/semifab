"""개발 환경 점검: 노트북(Windows 포함)에서 한 번 실행해 결과를 확인한다.

    python tools/check_env.py

Python 버전, 엔진 핵심 의존성(numpy, scipy, pyyaml), 데이터 규칙 검사, 테스트 전체를 차례로 확인한다.
선택 패키지(cantera, SALib, chaospy)는 없어도 통과다. MATLAB 은 1단계 교차 구현에서 따로 쓴다.
"""

from __future__ import annotations

import importlib
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ok = True


def line(name: str, good: bool, detail: str = "") -> None:
    global ok
    ok &= good
    print(f"[{'통과' if good else '실패'}] {name} {detail}")


print(f"OS: {platform.platform()}  /  Python {sys.version.split()[0]}  ({sys.executable})")
line("Python 3.11 이상", sys.version_info >= (3, 11))

for mod in ("numpy", "scipy", "yaml"):
    try:
        m = importlib.import_module(mod)
        line(f"필수 패키지 {mod}", True, getattr(m, "__version__", ""))
    except ImportError:
        line(f"필수 패키지 {mod}", False, "→ pip install -e \".[dev]\"")

for mod in ("cantera", "SALib", "chaospy"):
    try:
        m = importlib.import_module(mod)
        print(f"[선택] {mod} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"[선택] {mod} 없음 (교차 확인용이라 없어도 됨)")

try:
    sys.path.insert(0, str(ROOT / "src"))
    from semifab.data import load_datasets, load_parameters, load_sources
    from semifab.splits import load_splits

    line("데이터 규칙 검사", True,
         f"출처 {len(load_sources())}, 매개변수 {len(load_parameters())}, 데이터셋 {len(load_datasets())}, 나누기 {len(load_splits())} 그룹")
except Exception as e:  # noqa: BLE001
    line("데이터 규칙 검사", False, repr(e))

try:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["(출력 없음)"])[-1]
    line("pytest 전체", r.returncode == 0, last)
except FileNotFoundError:
    line("pytest 전체", False, "pytest 없음 → pip install -e \".[dev]\"")

print("\n결과:", "모두 통과" if ok else "실패 항목 확인 필요")
sys.exit(0 if ok else 1)

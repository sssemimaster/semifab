"""3단계: 종형 LPCVD 가상 기준 퍼니스의 하드웨어·제어기 (화면 없음).

규칙·수치·통과 기준은 docs/phase3_preregistration.md 에 고정돼 있다. 증착 물리는 계산하지 않는다.
"""

from semifab.furnace.config import NOTICE, Config, Recipe
from semifab.furnace.machine import Furnace

__all__ = ["NOTICE", "Config", "Recipe", "Furnace"]

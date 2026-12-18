"""4A: 종형 LPCVD 가상 장비의 반송, 가스 캐비닛, 설비 (화면 없음).

규칙·수치·통과 기준은 docs/phase4a_preregistration.md 에 고정돼 있다. 3단계 Furnace 를 감싼다.
"""

from semifab.equipment.cabinet import Cabinet
from semifab.equipment.carriers import CARRIER_EVENTS, CARRIER_STATES, CARRIER_TABLE, Carrier
from semifab.equipment.config import EquipmentConfig, slot_kind
from semifab.equipment.robot import ROBOT_EVENTS, ROBOT_STATES, Robot
from semifab.equipment.tool import Tool

__all__ = [
    "CARRIER_EVENTS", "CARRIER_STATES", "CARRIER_TABLE", "Cabinet", "Carrier", "EquipmentConfig",
    "ROBOT_EVENTS", "ROBOT_STATES", "Robot", "Tool", "slot_kind",
]

"""NASA 7계수 다항식 열역학 (이상 기체).

cp/R = a1 + a2 T + a3 T² + a4 T³ + a5 T⁴
h/RT = a1 + a2 T/2 + a3 T²/3 + a4 T³/4 + a5 T⁴/5 + a6/T
s/R  = a1 ln T + a2 T + a3 T²/2 + a4 T³/3 + a5 T⁴/4 + a7
(McBride, Gordon & Reno, NASA TM-4513, 1993 의 표준 형식. 표준 압력은 Chemkin 관례로 1 atm.)

자료: data/mechanisms/sandia_silane_ho1994.yaml (Ho·Coltrin·Breiland 1994 Sandia 실레인 메커니즘의 THERMO 블록).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

P_STANDARD_ATM = 101325.0
MECH = Path(__file__).resolve().parents[2] / "data" / "mechanisms" / "sandia_silane_ho1994.yaml"
SOURCE = "sandia_silane_mechanism_pychemkin"


@dataclass(frozen=True)
class Nasa7:
    name: str
    t_ranges: tuple[float, float, float]
    low: tuple[float, ...]
    high: tuple[float, ...]

    def _coef(self, T: float) -> np.ndarray:
        if not self.t_ranges[0] <= T <= self.t_ranges[2]:
            raise ValueError(f"{self.name}: {T} K 는 다항식 범위 {self.t_ranges[0]}–{self.t_ranges[2]} K 밖")
        return np.array(self.low if T <= self.t_ranges[1] else self.high)

    def cp_R(self, T: float) -> float:
        a = self._coef(T)
        return float(a[0] + a[1] * T + a[2] * T**2 + a[3] * T**3 + a[4] * T**4)

    def h_RT(self, T: float) -> float:
        a = self._coef(T)
        return float(a[0] + a[1] * T / 2 + a[2] * T**2 / 3 + a[3] * T**3 / 4 + a[4] * T**4 / 5 + a[5] / T)

    def s_R(self, T: float) -> float:
        a = self._coef(T)
        return float(a[0] * np.log(T) + a[1] * T + a[2] * T**2 / 2 + a[3] * T**3 / 3 + a[4] * T**4 / 4 + a[6])

    def g_RT(self, T: float) -> float:
        return self.h_RT(T) - self.s_R(T)


@lru_cache(maxsize=None)
def sandia_species() -> dict[str, Nasa7]:
    doc = yaml.safe_load(MECH.read_text(encoding="utf-8"))
    out = {}
    for sp in doc["species"]:
        th = sp["thermo"]
        if th.get("model") != "NASA7":
            continue
        tr = [float(t) for t in th["temperature-ranges"]]
        data = [tuple(float(c) for c in d) for d in th["data"]]
        if len(data) == 1:  # 한 구간짜리
            tr = [tr[0], tr[-1], tr[-1]]
            data = data * 2
        out[sp["name"]] = Nasa7(sp["name"], tuple(tr), data[0], data[1])
    return out


def kc(T: float, reactants: dict[str, int], products: dict[str, int], species: dict[str, Nasa7] | None = None,
       R: float = 8.314462618) -> float:
    """농도 평형 상수 K_c [ (mol/m³)^Δn ]. K_p = exp(−ΔG°/RT), 표준 압력 1 atm."""
    sp = species or sandia_species()
    dg = sum(n * sp[k].g_RT(T) for k, n in products.items()) - sum(n * sp[k].g_RT(T) for k, n in reactants.items())
    dn = sum(products.values()) - sum(reactants.values())
    return float(np.exp(-dg) * (P_STANDARD_ATM / (R * T)) ** dn)

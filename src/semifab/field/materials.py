"""정밀 엔진의 물성. 값은 모두 data/ 의 자료에서 읽고, 가정은 여기 이름으로 드러낸다."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from semifab.data import load_datasets, load_parameters

SIGMA = 5.670374419e-8
KB = 1.380649e-23
RHO_SI = 2329.0
M_SI = 28.085e-3
SPECIES_GAS = ("SiH4", "H2", "N2")
CP_CV = {"SiH4": 1.2, "H2": 1.4, "N2": 1.4}  # 온도 도약 길이에만 쓴다 [가정: 기체별 대표값]


@lru_cache(maxsize=None)
def tables() -> dict:
    d = {x.id: x for x in load_datasets()}
    p = {x.id: x for x in load_parameters()}
    k = np.array(d["si_k_ho1972"].rows, dtype=float)
    cp = np.array(d["si_cp_janaf"].rows, dtype=float)
    q = np.array([[r[0], r[1], r[3]] for r in d["opaque_quartz_om100"].rows], dtype=float)
    vdi = {int(r[0]): np.array(r[1:], dtype=float) for r in d["vdi_ppds_gas_thermal_conductivity"].rows}
    T = np.arange(250.0, 1400.0, 1.0)
    # 1 K 간격 표: 매 틱 보간을 색인 한 번으로 끝낸다
    cp_si = np.interp(T, cp[:, 0], cp[:, 1]) / M_SI
    cp_q = np.interp(T, q[:, 0] + 273.15, q[:, 2]) * 1000.0
    lo = (float(p["si_total_emissivity_light_280C_timans1993"].value), 280.0 + 273.15)
    hi = (float(p["si_total_emissivity_light_limit_timans1993"].value), 650.0 + 273.15)
    return {
        "T0": 250.0, "n": len(T),
        "k_si": np.interp(T, k[:, 0], k[:, 1] * 100.0),
        "cp_si": cp_si, "h_si": np.concatenate(([0.0], np.cumsum(0.5 * (cp_si[1:] + cp_si[:-1])))),
        "k_q": np.interp(T, q[:, 0] + 273.15, q[:, 1]),
        "cp_q": cp_q, "h_q": np.concatenate(([0.0], np.cumsum(0.5 * (cp_q[1:] + cp_q[:-1])))),
        "eps_si": np.interp(T, [lo[1], hi[1]], [lo[0], hi[0]]),
        "k_gas": {s: sum(vdi[c][i] * T**i for i in range(5)) for s, c in (("SiH4", 1), ("H2", 2), ("N2", 3))},
        "sigma_lj": {"SiH4": float(p["sih4_lj_sigma_svehla"].value), "H2": float(p["h2_lj_sigma_svehla"].value),
                     "N2": float(p["n2_lj_sigma_svehla"].value)},
    }


def lookup(table: np.ndarray, T) -> np.ndarray:
    """1 K 표의 선형 보간(범위 밖은 끝값)."""
    x = np.clip(np.asarray(T) - 250.0, 0.0, len(table) - 1.001)
    i = x.astype(np.intp)
    return table[i] + (table[i + 1] - table[i]) * (x - i)


def jump_length(T, P, y: dict) -> np.ndarray:
    """벽에서의 온도 도약 길이 [m]: (2−a)/a · (9γ−5)/(2(γ+1)) · λ, 적응 계수 a = 1 [가정], λ = kT/(√2 π d² P)."""
    tb = tables()
    d = sum(y[s] * tb["sigma_lj"][s] for s in SPECIES_GAS) * 1e-10
    g = sum(y[s] * CP_CV[s] for s in SPECIES_GAS)
    lam = KB * T / (math.sqrt(2.0) * math.pi * d * d * max(P, 1e-3))
    return (9.0 * g - 5.0) / (2.0 * (g + 1.0)) * lam

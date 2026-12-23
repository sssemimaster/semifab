"""4B 증착 연결: 퍼니스 상태 → 2단계 엔진 → 슬롯별 두께 (docs/phase4b_preregistration.md).

Recorder 는 SiH4 가 흐른 시간을 운전 조건 묶음별로 쌓기만 하고, 퍼니스에 아무것도 되돌려 주지 않는다.
Calculator 는 묶음마다 엔진을 한 번 부르고 보관한다. 틱 안에서는 엔진을 부르지 않는다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline

from semifab import gas_kinetics as gk
from semifab.confidence import Confidence
from semifab.data import load_parameters
from semifab.furnace.config import NOTICE
from semifab.reactor1d import ZERO_C_1ATM, TubeGeometry
from semifab.reactor_multi import simulate_multi

SLOTS = 120
NZ, NR = 48, 16
LAMBDA_N2 = 0.3  # [미규명 가설]
# 등록값은 0.5 K · 0.5 Pa 였고 A4 가 실패해(1.19 %) 0.2 로 줄였다(수정 후, docs/phase4b_results.md)
GRID_T_K, GRID_P_PA, GRID_Q_SCCM = 0.2, 0.2, 1.0
# 구역 (U, CU, C, CL, L) 의 중심 슬롯. 슬롯 1 이 아래(기체 입구)
ZONE_CENTER_SLOT = (108.5, 84.5, 60.5, 36.5, 12.5)

DONE, INCOMPLETE, OUT_OF_SCOPE = "완료", "불완전", "모델 범위 밖"


@lru_cache(maxsize=None)
def geometry() -> TubeGeometry:
    """ASM A412 의 간격·라이너 지름(원래 규모 확인용 자료를 차용) + Weerts 보트 면적비(가정)."""
    p = {x.id: x for x in load_parameters()}
    return TubeGeometry(
        tube_radius_m=float(p["a412_liner_diameter"].value) / 2000.0,
        wafer_radius_m=0.15,
        wafer_pitch_m=float(p["a412_wafer_spacing"].value) / 1000.0,
        n_wafers=SLOTS,
        boat_area_ratio=float(p["weerts1995_boat_tube_area_ratio"].value),
        sources=("ul_vertical_300mm_teos", "weerts_thesis_1995"),
    )


@dataclass(frozen=True)
class Condition:
    zone_T_K: tuple  # (U, CU, C, CL, L)
    pressure_Pa: float
    sih4_sccm: float
    n2_sccm: float

    @property
    def deposits(self) -> bool:
        return self.sih4_sccm > 0.0 and self.pressure_Pa > 0.0


def _snap(x: float, step: float) -> float:
    return math.floor(x / step + 0.5) * step


def bucket(c: Condition) -> Condition:
    return Condition(tuple(_snap(t, GRID_T_K) for t in c.zone_T_K), _snap(c.pressure_Pa, GRID_P_PA),
                     _snap(c.sih4_sccm, GRID_Q_SCCM), _snap(c.n2_sccm, GRID_Q_SCCM))


@dataclass(frozen=True)
class Row:
    """조건 하나의 엔진 결과."""

    wafer_growth_m_s: np.ndarray  # (120,)
    profile_m_s: np.ndarray  # (120, NR+2)
    r_m: np.ndarray  # (NR+2,)
    growth_cells_m_s: np.ndarray  # (nz,)
    z_cells_m: np.ndarray
    si_error: float
    h_error: float
    tag: Confidence
    notes: tuple
    sources: tuple
    y_sih4: np.ndarray | None = None  # (nz,) 환형 구역 SiH4 몰분율 (분석 창용)
    layer: object | None = None  # 5J-1: 웨이퍼 온도층(WaferField). 스위치 꺼짐이면 None


def solve(c: Condition, nz: int = NZ, nr: int = NR, radial_dT_K=None, layer=None) -> Row:
    g = geometry()
    slot_z = [(s - 1.0) * g.wafer_pitch_m for s in ZONE_CENTER_SLOT]
    zs, ts = slot_z[::-1], list(c.zone_T_K)[::-1]  # np.interp 는 오름차순

    def temperature(z):
        return np.interp(z, zs, ts)

    feed = {"SiH4": c.sih4_sccm}
    if c.n2_sccm > 0.0:
        feed["N2"] = c.n2_sccm
    r = simulate_multi(temperature_K=temperature, pressure_Pa=c.pressure_Pa, feed_sccm=feed, geometry=g,
                       flow_reference=ZERO_C_1ATM, params=gk.weerts_full(), nz=nz, nr=nr, lambda_n2=LAMBDA_N2,
                       radial_dT_K=radial_dT_K)
    profile = CubicSpline(r.z_cells_m, r.growth_profile_cells_m_s, axis=0, bc_type="natural", extrapolate=True)(r.wafer_z_m)
    tag = r.tag
    if c.n2_sccm > 0.0:
        tag = Confidence.weakest(tag, Confidence.UNRESOLVED_HYPOTHESIS)
    notes = r.notes
    if layer is not None:
        tag = Confidence.weakest(tag, layer.tag)
        notes = tuple(notes) + tuple(layer.notes)
    return Row(np.asarray(r.wafer_growth_m_s), profile, r.r_profile_m, r.growth_cells_m_s, r.z_cells_m,
               r.si_balance_rel_error, r.h_balance_rel_error, tag, notes, r.sources,
               np.asarray(r.y_annulus[:, gk.I["SiH4"]]), layer)


def solve_layer(c: Condition, nz: int = NZ, nr: int = NR, params=None) -> Row:
    """5J-1: 웨이퍼 온도층을 켠 계산. 구역 온도 → 슬롯·반경별 웨이퍼 온도 → 엔진의 radial_dT_K.
    zone_T_K 는 지금까지 엔진이 쓰던 구역 온도(퍼니스 적재 노드 W)를 복사 욕조 온도로 쓴다."""
    from semifab import wafer_temperature as wt  # 선택 기능이라 필요할 때만 불러온다

    field = wt.solve_field(c.zone_T_K, params or wt.LayerParams(pitch_m=geometry().wafer_pitch_m))
    return solve(c, nz, nr, radial_dT_K=field.dT_fn(), layer=field)


class Calculator:
    """조건 묶음마다 한 번만 계산한다. 실패도 보관해 다시 부르지 않는다."""

    def __init__(self, solver=solve) -> None:
        self.solver = solver
        self.cache: dict[Condition, Row | str] = {}
        self.calls = 0

    def row(self, key: Condition) -> Row | str:
        if key not in self.cache:
            self.calls += 1
            try:
                self.cache[key] = self.solver(key)
            except (RuntimeError, ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
                self.cache[key] = f"{type(exc).__name__}: {exc}"
        return self.cache[key]


class Recorder:
    """런 하나의 기록. attach() 하면 퍼니스가 틱마다 observe() 를 부른다."""

    def __init__(self, boat_count=None) -> None:
        self.seconds: dict[tuple[str, Condition], float] = {}  # (단계 이름, 묶음) → 머문 시간
        self.out_of_scope = False
        self.boat_count = boat_count  # None 이면 가득 찬 보트로 본다

    def attach(self, equipment) -> "Recorder":
        """equipment: Furnace 또는 Tool."""
        furnace = getattr(equipment, "furnace", equipment)
        if furnace is not equipment:
            self.boat_count = lambda: equipment.boat_count
        furnace.probe = self.observe
        return self

    def observe(self, f) -> None:
        if f.flow_sih4 <= 0.0:
            return
        count = SLOTS if self.boat_count is None else self.boat_count()
        cond = Condition(tuple(f.thermal.W), f.chamber.P, f.flow_sih4 * f.mfc_gain, f.flow_n2)
        self.add(f.current_step().name, cond, f.dt, count)

    def add(self, step: str, cond: Condition, seconds: float, boat_count: int = SLOTS) -> None:
        if boat_count != SLOTS:
            self.out_of_scope = True
            return
        k = (step, bucket(cond))
        self.seconds[k] = self.seconds.get(k, 0.0) + seconds

    def keys(self) -> list[Condition]:
        """엔진을 불러야 하는 서로 다른 묶음."""
        return list(dict.fromkeys(c for _, c in self.seconds if c.deposits))

    def result(self, calc: Calculator, steps: tuple | None = None) -> dict:
        """steps 를 주면 그 단계에서 쌓인 몫만 낸다."""
        base = {"notice": NOTICE, "status": DONE, "confidence": Confidence.LITERATURE_EXTRAPOLATION.label,
                "seconds": sum(self.seconds.values()), "thickness_nm": None, "profile_nm": None, "r_mm": None,
                "nonuniformity": None, "notes": [], "failures": []}
        if self.out_of_scope:
            return {**base, "status": OUT_OF_SCOPE}
        thickness, profile, r_m = np.zeros(SLOTS), np.zeros((SLOTS, NR + 2)), None
        tags, notes, failures = [Confidence.LITERATURE_EXTRAPOLATION], [], []
        for (step, key), seconds in self.seconds.items():
            if (steps is not None and step not in steps) or not key.deposits:
                continue
            row = calc.row(key)
            if isinstance(row, str):
                failures.append(row)
                continue
            thickness += row.wafer_growth_m_s * seconds * 1e9
            profile += row.profile_m_s * seconds * 1e9
            r_m = row.r_m
            tags.append(row.tag)
            notes.extend(row.notes)
        base["confidence"] = Confidence.weakest(*tags).label
        base["notes"] = sorted(set(notes))
        if failures:
            return {**base, "status": INCOMPLETE, "failures": failures}
        hi, lo = profile.max(axis=1), profile.min(axis=1)
        nonu = np.divide(hi - lo, hi + lo, out=np.zeros(SLOTS), where=(hi + lo) > 0)
        return {**base, "thickness_nm": thickness.tolist(), "profile_nm": profile.tolist(),
                "r_mm": None if r_m is None else (r_m * 1000.0).tolist(), "nonuniformity": nonu.tolist()}

"""5J-1 웨이퍼 온도층 (docs/phase5j1_preregistration.md).

구역 온도(관 쪽 복사 욕조)에서 슬롯별 웨이퍼 온도와 웨이퍼 안 반경 방향 온도를 복사 열전달로 구한다.

- 축 방향: 이웃 웨이퍼 둘 사이 틈을 "웨이퍼 면 2개 + 관 벽 띠 1개"로 닫힌 회색 확산 3면 복사망(net-radiation method)으로
  푼다. 형태계수는 semifab.radiation 의 해석식([검증된 물리식]). 복사 열량은 E = σT⁴ 에 대해 선형이라
  웨이퍼 온도 4제곱 E_i 를 미지수로 하면 삼중대각 선형 방정식이 되어 반복 없이 정확히 풀린다.
- 반경 방향: 가장자리로 들어온 띠 복사 열량이 면 복사로 이웃에 빠지는 축대칭 원판 전도 문제(유한 체적, NR 셀).
- 방출률·끝판 계수 f_end·규소 열전도도는 가설이다 [미규명 가설]. 그래서 값마다 한 번에 하나씩 바꾼 변형의 범위를 같이 낸다.
- 이 파일은 증착 엔진을 부르지 않는다. 연결은 semifab.deposition 쪽에서 한다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.linalg import solve_banded
from scipy.special import i0e, i1e

from semifab.confidence import Confidence
from semifab.furnace.config import SIGMA
from semifab.radiation import coaxial_disks

SLOTS = 120
NR = 16  # 증착 엔진의 반경 격자
NR_FIELD = 128  # 온도장 내부 반경 격자(엔진 격자보다 촘촘; 판정 J4 의 정확도 근거)
ZONE_CENTER_SLOT = (108.5, 84.5, 60.5, 36.5, 12.5)  # (U, CU, C, CL, L), deposition.py 와 같은 값
DUMMY_SLOTS = tuple(range(1, 11)) + tuple(range(111, 121))
PRODUCT_SLOTS = tuple(range(11, 111))
EDGE_EXCLUSION_M = 0.003
TAG = Confidence.UNRESOLVED_HYPOTHESIS  # 절댓값은 가설(방출률, f_end, k). 복사망 자체는 [검증된 물리식]
TAG_NETWORK = Confidence.VERIFIED_PHYSICS if hasattr(Confidence, "VERIFIED_PHYSICS") else Confidence.LITERATURE_EXTRAPOLATION


@dataclass(frozen=True)
class LayerParams:
    eps_wafer: float = 0.7
    eps_tube: float = 0.7
    f_end: float = 0.5
    k_si: float = 55.0  # W/(m K) [미규명 가설, 상수]
    t_wafer_m: float = 0.775e-3
    T_room_K: float = 298.15
    wafer_radius_m: float = 0.15
    pitch_m: float = 0.0  # 0 이면 deposition.geometry() 의 값을 쓴다


def _pitch(p: LayerParams) -> float:
    if p.pitch_m > 0.0:
        return p.pitch_m
    from semifab import deposition as dp  # 순환 import 방지

    return dp.geometry().wafer_pitch_m


def gap_matrix(R: float, pitch: float, eps_w: float, eps_t: float) -> np.ndarray:
    """Q_out = M @ E (3면: A 아래 원판, B 위 원판, C 관 벽 띠). 행 합 = 0, 열량 [W], E = σT⁴."""
    if not (0.0 < eps_w < 1.0 and 0.0 < eps_t < 1.0):
        raise ValueError("방출률은 0 과 1 사이여야 합니다")
    f = coaxial_disks(R, R, pitch)
    a_d, a_c = math.pi * R * R, 2.0 * math.pi * R * pitch
    f_ca = (1.0 - f) * a_d / a_c
    F = np.array([[0.0, f, 1.0 - f], [f, 0.0, 1.0 - f], [f_ca, f_ca, 1.0 - 2.0 * f_ca]])
    eps = np.array([eps_w, eps_w, eps_t])
    area = np.array([a_d, a_d, a_c])
    S = np.linalg.solve(np.eye(3) - (1.0 - eps)[:, None] * F, np.diag(eps))  # J = S E
    return np.diag(area * eps / (1.0 - eps)) @ (np.eye(3) - S)


def tube_T_at(zone_T_K, s) -> np.ndarray:
    """슬롯 좌표 s(1 = 맨 아래)에서의 구역 온도 선형 보간. 구역 중심 밖은 끝값."""
    return np.interp(np.asarray(s, dtype=float), ZONE_CENTER_SLOT[::-1], list(zone_T_K)[::-1])


@dataclass(frozen=True)
class AxialSolution:
    T_K: np.ndarray  # (SLOTS,) 웨이퍼 평균 온도
    T_tube_K: np.ndarray  # (SLOTS,) 슬롯 높이의 관 온도
    band_gain_W: np.ndarray  # (SLOTS,) 관 띠에서 받는 순 열량
    cap_gain_W: np.ndarray  # (SLOTS,) 끝판에서 받는 순 열량(끝 슬롯만 0 이 아님)
    neighbor_conductance_W_K: np.ndarray  # (SLOTS,) 이웃과의 면 복사 선형화 계수 (두 면 합)
    cap_K: tuple  # (아래 끝판, 위 끝판)
    residual: float  # 슬롯별 순 열량 잔차 / 기준 복사 열량 의 최댓값


def solve_axial(zone_T_K, p: LayerParams = LayerParams()) -> AxialSolution:
    R, pitch = p.wafer_radius_m, _pitch(p)
    M = gap_matrix(R, pitch, p.eps_wafer, p.eps_tube)
    n = SLOTS
    z = np.asarray(zone_T_K, dtype=float)
    T_tube = tube_T_at(z, np.arange(1, n + 1))
    T_gap = tube_T_at(z, np.arange(n + 1) + 0.5)  # 틈 k 는 슬롯 k 와 k+1 사이
    cap_lo = z[4] - p.f_end * (z[4] - p.T_room_K)
    cap_hi = z[0] - p.f_end * (z[0] - p.T_room_K)
    E_gap = SIGMA * T_gap**4
    E_lo, E_hi = SIGMA * cap_lo**4, SIGMA * cap_hi**4
    # 웨이퍼 i (0 기준 i = 0..n-1): 아래 틈 i (B 면), 위 틈 i+1 (A 면)
    diag = np.full(n, M[1, 1] + M[0, 0])
    sub = np.full(n, M[1, 0])  # E_{i-1} 의 계수
    sup = np.full(n, M[0, 1])  # E_{i+1} 의 계수
    rhs = -(M[1, 2] * E_gap[:n] + M[0, 2] * E_gap[1:])
    rhs[0] -= M[1, 0] * E_lo
    rhs[-1] -= M[0, 1] * E_hi
    ab = np.zeros((3, n))
    ab[0, 1:] = sup[:-1]
    ab[1] = diag
    ab[2, :-1] = sub[1:]
    E = solve_banded((1, 1), ab, rhs)
    if np.any(E <= 0.0):
        raise ValueError("웨이퍼 온도 해가 양수가 아닙니다")
    T = (E / SIGMA) ** 0.25
    E_prev = np.concatenate(([E_lo], E[:-1]))
    E_next = np.concatenate((E[1:], [E_hi]))
    band = -(M[1, 2] * (E_gap[:n] - E) + M[0, 2] * (E_gap[1:] - E))
    neigh = -(M[1, 0] * (E_prev - E) + M[0, 1] * (E_next - E))
    cap = np.zeros(n)
    cap[0] = -M[1, 0] * (E_lo - E[0])
    cap[-1] = -M[0, 1] * (E_hi - E[-1])
    resid = np.max(np.abs(band + neigh)) / (SIGMA * p.wafer_radius_m**2 * math.pi * float(np.mean(T)) ** 4)
    cond = -(M[1, 0] + M[0, 1]) * 4.0 * SIGMA * T**3
    return AxialSolution(T, T_tube, band, cap, cond, (float(cap_lo), float(cap_hi)), float(resid))


def solve_radial(Q_edge_W: float, H_W_K: float, p: LayerParams, nr: int = NR_FIELD):
    """θ(r) = T(r) − T_평균, 셀 중심 값. 방정식: k t ∇²θ − H' θ = Q/(πR²), r=R 에서 k t θ' = Q/(2πR).
    반환 (r_center, θ)."""
    R = p.wafer_radius_m
    kt = p.k_si * p.t_wafer_m
    Hp = H_W_K / (math.pi * R * R)
    dr = R / nr
    rf = np.arange(nr + 1) * dr
    rc = 0.5 * (rf[1:] + rf[:-1])
    vol = rc * dr
    coef = kt / dr
    lo = np.concatenate(([0.0], rf[1:nr] * coef))  # 셀 j 의 안쪽 면 계수
    hi = np.concatenate((rf[1:nr] * coef, [0.0]))  # 바깥쪽 면 계수 (맨 바깥 셀은 플럭스 경계)
    a = np.zeros((3, nr))
    a[1] = lo + hi + Hp * vol
    a[2, :-1] = -lo[1:]
    a[0, 1:] = -hi[:-1]
    b = -Q_edge_W / (math.pi * R * R) * vol
    b[-1] += Q_edge_W / (2.0 * math.pi)  # r=R 면으로 들어오는 열량 (r·플럭스)
    return rc, solve_banded((1, 1), a, b)


def radial_analytic(r, Q_edge_W: float, H_W_K: float, p: LayerParams):
    """같은 문제의 닫힌 해: θ = B [I0(m r) − 2 I1(mR)/(mR)], B = Q/(2πR k t m I1(mR)). (지수 스케일 함수로 계산)"""
    R = p.wafer_radius_m
    kt = p.k_si * p.t_wafer_m
    Hp = H_W_K / (math.pi * R * R)
    m = math.sqrt(Hp / kt)
    r = np.asarray(r, dtype=float)
    # I0(mr)/(I1(mR)) = i0e(mr) e^{mr} / (i1e(mR) e^{mR})
    ratio = i0e(m * r) / i1e(m * R) * np.exp(m * (r - R))
    mean_term = 2.0 / (m * R)
    return Q_edge_W / (2.0 * math.pi * R * kt * m) * (ratio - mean_term)


@dataclass(frozen=True)
class WaferField:
    zone_T_K: tuple
    params: LayerParams
    axial: AxialSolution
    r_m: np.ndarray  # (NR,) 셀 중심
    theta_K: np.ndarray  # (SLOTS, NR)
    tag: Confidence
    notes: tuple

    @property
    def wafer_T_K(self) -> np.ndarray:
        return self.axial.T_K

    def T_map_K(self) -> np.ndarray:
        """(SLOTS, NR) 웨이퍼 온도 지도."""
        return self.axial.T_K[:, None] + self.theta_K

    def dT_fn(self):
        """증착 엔진 radial_dT_K 용 함수 (z[m], r[m]) → T_웨이퍼 − T_관 [K]. 방송 가능."""
        pitch = _pitch(self.params)
        R = self.params.wafer_radius_m
        rc = self.r_m
        r_nodes = np.concatenate(([0.0], rc, [R]))
        th = self.theta_K
        first = th[:, :1] + (th[:, :1] - th[:, 1:2]) * (rc[0] / (rc[1] - rc[0]))
        last = th[:, -1:] + (th[:, -1:] - th[:, -2:-1]) * ((R - rc[-1]) / (rc[-1] - rc[-2]))
        table = (self.axial.T_K - self.axial.T_tube_K)[:, None] + np.concatenate((first, th, last), axis=1)
        slots = np.arange(1, SLOTS + 1, dtype=float)

        def fn(z, r):
            z, r = np.broadcast_arrays(np.asarray(z, dtype=float), np.asarray(r, dtype=float))
            s = np.clip(z / pitch + 1.0, 1.0, float(SLOTS))
            r = np.clip(r, 0.0, R)
            i0 = np.clip(np.floor(s).astype(int) - 1, 0, SLOTS - 2)
            w = s - (i0 + 1.0)
            j = np.clip(np.searchsorted(r_nodes, r, side="right") - 1, 0, len(r_nodes) - 2)
            u = (r - r_nodes[j]) / (r_nodes[j + 1] - r_nodes[j])
            lo = table[i0, j] * (1 - u) + table[i0, j + 1] * u
            hi = table[i0 + 1, j] * (1 - u) + table[i0 + 1, j + 1] * u
            return lo * (1 - w) + hi * w

        return fn


def solve_field(zone_T_K, p: LayerParams = LayerParams(), nr: int = NR_FIELD) -> WaferField:
    ax = solve_axial(zone_T_K, p)
    theta = np.empty((SLOTS, nr))
    rc = None
    for i in range(SLOTS):
        rc, theta[i] = solve_radial(float(ax.band_gain_W[i]), float(ax.neighbor_conductance_W_K[i]), p, nr)
    notes = ("복사망·형태계수는 [검증된 물리식], 방출률·끝판 계수 f_end·규소 열전도도는 [미규명 가설]",
             "정상 상태만 풂(승온·강온 중 지연은 5J-3)", "웨이퍼 사이 기체 전도·대류, 증착열은 넣지 않음")
    return WaferField(tuple(float(x) for x in zone_T_K), p, ax, rc, theta, TAG, notes)


# 한 번에 하나씩 바꾼 변형 (기본 제외 8개)
VARIANTS = (
    ("eps_wafer=0.5", {"eps_wafer": 0.5}), ("eps_wafer=0.9", {"eps_wafer": 0.9}),
    ("eps_tube=0.5", {"eps_tube": 0.5}), ("eps_tube=0.9", {"eps_tube": 0.9}),
    ("f_end=0.25", {"f_end": 0.25}), ("f_end=0.75", {"f_end": 0.75}),
    ("k_si×0.5", {"k_si": 27.5}), ("k_si×2", {"k_si": 110.0}),
)


def variant_range(zone_T_K, base: LayerParams = LayerParams()) -> dict:
    """기본 + 변형 8개의 슬롯별 최소·최대 웨이퍼 온도(축 방향), 웨이퍼 안 온도 폭 θ(R)−θ(0)의 최소·최대."""
    fields = [solve_field(zone_T_K, base)]
    scale = {"k_si": base.k_si / 55.0}
    for name, kw in VARIANTS:
        kw = dict(kw)
        if "k_si" in kw:
            kw["k_si"] = kw["k_si"] * scale["k_si"]
        fields.append(solve_field(zone_T_K, replace(base, **kw)))
    T = np.stack([f.wafer_T_K for f in fields])
    span = np.stack([f.theta_K[:, -1] - f.theta_K[:, 0] for f in fields])
    return {"T_min_K": T.min(axis=0), "T_max_K": T.max(axis=0), "span_min_K": span.min(axis=0),
            "span_max_K": span.max(axis=0), "base": fields[0], "n_variants": len(fields)}


# ------------------------------------------------------------------ 가상 계측
def site_radii_m(kind: str, wafer_radius_m: float = 0.15) -> np.ndarray:
    """9점·49점 계측 반지름 [m]. r/R_eff 고정표 (docs/phase5j1_preregistration.md 1-4)."""
    reff = wafer_radius_m - EDGE_EXCLUSION_M
    if kind == "9":
        rel = [0.0] + [0.45] * 4 + [0.85] * 4
    elif kind == "49":
        rel = [0.0] + [0.2] * 6 + [0.4] * 12 + [0.6] * 12 + [0.8] * 18
    else:
        raise ValueError("kind 는 '9' 또는 '49'")
    return np.asarray(rel) * reff


def read_sites(r_grid_m, profile_nm_slot, kind: str) -> np.ndarray:
    """슬롯 하나의 반경 방향 두께 분포를 자연 3차 스플라인으로 읽어 계측점 값."""
    spline = CubicSpline(np.asarray(r_grid_m, dtype=float), np.asarray(profile_nm_slot, dtype=float), bc_type="natural")
    return spline(site_radii_m(kind))


def uniformity(values) -> dict:
    v = np.asarray(values, dtype=float)
    hi, lo, mean = float(v.max()), float(v.min()), float(v.mean())
    if hi + lo <= 0.0 or mean <= 0.0:
        return {"range_pct": None, "sigma_pct": None, "mean": mean}
    return {"range_pct": (hi - lo) / (hi + lo) * 100.0, "sigma_pct": float(v.std()) / mean * 100.0, "mean": mean}


def virtual_metrology(profile_nm, r_mm, thickness_nm=None) -> dict:
    """profile_nm (SLOTS, NR+2) [nm], r_mm 격자 [mm]. 제품 슬롯(11~110)만으로 균일도를 낸다(더미 제외).
    thickness_nm 을 주면 웨이퍼 간 균일도에 그 값을, 안 주면 슬롯별 49점 평균을 쓴다."""
    prof = np.asarray(profile_nm, dtype=float)
    r_m = np.asarray(r_mm, dtype=float) / 1000.0
    out = {"notice_exclusion": "더미 슬롯 1~10, 111~120 제외; 가장자리 3 mm 제외", "sites": {}}
    for kind in ("9", "49"):
        per = {s: uniformity(read_sites(r_m, prof[s - 1], kind)) for s in PRODUCT_SLOTS}
        out["sites"][kind] = {"per_slot": per,
                              "mean_range_pct": float(np.mean([v["range_pct"] for v in per.values()]))}
    means = np.array([out["sites"]["49"]["per_slot"][s]["mean"] for s in PRODUCT_SLOTS]) if thickness_nm is None \
        else np.asarray(thickness_nm, dtype=float)[[s - 1 for s in PRODUCT_SLOTS]]
    out["wafer_to_wafer"] = uniformity(means)
    return out

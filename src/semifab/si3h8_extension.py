"""탐색용(기본 모델 아님): 엔진에 Si3H8 을 7번째 반응 종으로 더한 하위 클래스. 판정·보정에 쓰지 않고 구조 시험(`tools/phase2_si3h8_structure_test.py`)에만 쓴다.

추가한 것 (모두 근거를 붙인다):
 - 기상: SiH2 + Si2H6 ⇌ Si3H8. Si3H8 분해(→ SiH2 + Si2H6) 속도는 Sandia 메커니즘(Ho·Coltrin·Breiland 1994, 저장소 `data/mechanisms/sandia_silane_ho1994.yaml`)의
   Troe 폴오프 식(효율 SiH4·Si2H6 4, 그 밖 1)이고, 정방향은 같은 파일의 NASA 열역학으로 계산한 평형상수를 곱한 값이다. Holleman 표 II(100 Pa, 898 K: 분해 5.5e2 s^-1, 삽입 1.2e8 m3/mol/s)와
   독립이며 값은 1.7·1.5배 작은 같은 자릿수다(`docs/phase2_si3h8_structure_test.md`).
 - 표면: Si3H8 → 3 Si + 4 H2, 부착 확률 gamma(점유·빈 자리와 무관, 속도 gamma·v̄/4·C). gamma = 1 은 Holleman 의 가정이고 이 모형의 새 [미규명 가설]이다. 자리 경쟁(Holleman n=7.5)은 넣지 않았다.
 - 수송: Si3H8 의 LJ 값은 저장소에 없다. Si2H6 의 Chemkin 값에서 σ 만 분자량비의 1/3 제곱으로 키운 추정이다 [미규명 가설].
엔진 본체는 종 목록 선택 고리(`_select_species`) 하나만 추가되었고 기본 동작은 같다.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from . import gas_kinetics as gk
from . import reactor_multi as rm
from . import thermo_nasa

R = gk.R_GAS
CAL = 4.184
SPECIES7 = gk.SPECIES + ("Si3H8",)
M_SI3H8 = None


def _install_lj():
    p = rm._params()
    sig = float(p["si2h6_lj_sigma_chemkin"].value)
    eps = float(p["si2h6_lj_epsilon_chemkin"].value)
    m2 = rm._LJ_KEYS["Si2H6"][2]
    m_si, m_h = float(p["si_atomic_weight_ciaaw"].value), float(p["h_atomic_weight_ciaaw"].value)
    ratio = (3 * m_si + 8 * m_h) / (m2[0] * m_si + m2[1] * m_h)
    p["si3h8_lj_sigma_est"] = SimpleNamespace(value=sig * ratio ** (1.0 / 3.0))
    p["si3h8_lj_epsilon_est"] = SimpleNamespace(value=eps)
    rm._LJ_KEYS["Si3H8"] = ("si3h8_lj_sigma_est", "si3h8_lj_epsilon_est", (3, 8))


_install_lj()


def si3h8_decomposition_k(T, c_sih4, c_si2h6, c_other):
    """Si3H8 → SiH2 + Si2H6 [1/s]: Sandia Troe 폴오프. 농도 mol/m3, M = 4(SiH4 + Si2H6) + 기타 [mol/cm3 로 환산]."""
    M = (4.0 * (c_sih4 + c_si2h6) + c_other) * 1e-6
    k0 = 1.73e69 * T**-15.07 * np.exp(-60491.0 * CAL / (R * T))
    ki = 6.97e12 * T**0.9691 * np.exp(-52677.0 * CAL / (R * T))
    Pr = np.maximum(k0 * M / ki, 1e-300)
    A, T3, T1, T2 = -3.47e-5, 442.0, 2412.0, 128.3
    Fc = (1 - A) * np.exp(-T / T3) + A * np.exp(-T / T1) + np.exp(-T2 / T)
    lf = np.log10(Fc)
    c, n = -0.4 - 0.67 * lf, 0.75 - 1.27 * lf
    lp = np.log10(Pr)
    F = 10.0 ** (lf / (1.0 + ((lp + c) / (n - 0.14 * (lp + c))) ** 2))
    return ki * Pr / (1.0 + Pr) * F


_K_CACHE: dict = {}


def si3h8_equilibrium(T: float) -> float:
    """K_c(SiH2 + Si2H6 ⇌ Si3H8) [m3/mol] (Sandia NASA 다항식)."""
    key = round(float(T), 6)
    if key not in _K_CACHE:
        _K_CACHE[key] = thermo_nasa.kc(float(T), {"SIH2": 1, "SI2H6": 1}, {"SI3H8": 1})
    return _K_CACHE[key]


class Si3H8Problem(rm.MultiReactorProblem):
    rate_scale = 1.0  # Si3H8 ⇌ SiH2 + Si2H6 정·역 속도에 같이 곱하는 감도 배율(평형 유지). 1 이 Sandia 값
    wall_si3h8 = 1.0  # 환형 구역(관벽)에서 Si3H8 부착 확률에 곱하는 배율(1 = 웨이퍼와 같음, 0 = 관벽에 안 붙음). 진단용
    gamma_si3h8 = 1.0  # 부착 확률(점유 무관). 0 이면 기상 반응만(표면 증착 없음)

    @staticmethod
    def _select_species(use_n2: bool, use_he: bool) -> tuple:
        if use_he:
            raise ValueError("Si3H8 확장은 N2 만 불활성 종으로 지원한다(탐색용)")
        return SPECIES7 + (rm.INERT,) if use_n2 else SPECIES7

    def _inert(self, conc):
        return np.clip(conc[rm.NS + 1], 0.0, None) if self.ns == rm.NS + 2 else 0.0

    def _pad8(self, a):
        return a if self.ns == rm.NS + 1 else np.concatenate([a, np.zeros((1,) + a.shape[1:])], axis=0)

    def _rates(self, y):
        conc = np.moveaxis(y * self.C_for(y), -1, 0)  # (7, ...)
        T = self.T_for(1)
        c6, c3 = np.clip(conc[:rm.NS], 0.0, None), np.clip(conc[rm.NS], 0.0, None)
        th = gk.vacant_fraction(T, c6, self.prm)
        s = gk.surface_rates(T, c6, self.prm, theta=th)
        c_in = self._inert(conc)
        w = gk.homogeneous_production(T, c6, self.prm, c_inert=c_in, lambda_inert=self.lambda_n2)
        # Si3H8: SiH2 + Si2H6 ⇌ Si3H8
        kd = si3h8_decomposition_k(T, c6[gk.I["SiH4"]], c6[gk.I["Si2H6"]], c_in + c6[gk.I["H2"]] + c6[gk.I["SiH2"]] + c6[gk.I["H3SiSiH"]] + c6[gk.I["H2SiSiH2"]])
        K = np.vectorize(si3h8_equilibrium)(T) if np.ndim(T) else si3h8_equilibrium(T)
        kd = kd * self.rate_scale
        rr = kd * K * c6[gk.I["SiH2"]] * c6[gk.I["Si2H6"]] - kd * c3  # 정방향 − 역방향 [mol/(m3 s)]
        w_full = np.concatenate([w, np.zeros((self.ns - rm.NS,) + w.shape[1:])], axis=0)
        w_full[gk.I["SiH2"]] -= rr
        w_full[gk.I["Si2H6"]] -= rr
        w_full[rm.NS] += rr
        # 표면: Si3H8 → 3 Si + 4 H2, 속도 γ v̄/4 C
        v = np.sqrt(8.0 * R * T / (np.pi * (3 * 28.0855 + 8 * 1.008) * 1e-3))
        r3 = self.gamma_si3h8 * v / 4.0 * c3
        if self.wall_si3h8 != 1.0:
            r3 = np.array(r3, dtype=float)
            r3[:, 0] *= float(self.wall_si3h8)
        s_full = np.concatenate([s.production, np.zeros((self.ns - rm.NS,) + s.production.shape[1:])], axis=0)
        s_full[rm.NS] -= r3
        s_full[gk.I["H2"]] += 4.0 * r3
        si = s.si_growth + 3.0 * r3
        return np.moveaxis(s_full, 0, -1), np.moveaxis(w_full, 0, -1), si

    def growth_from_y(self, y, which="wafer"):
        """y (..., 7) → Si 성장 [mol/(m2 s)] (표면 속도만, 가장자리·중심 값 계산용)."""
        conc = np.moveaxis(np.clip(y, 0.0, None) * self.C_for(y, which), -1, 0)
        T = self.T_for(0, which)
        s = gk.surface_rates(T, conc[:rm.NS], self.prm)
        v = np.sqrt(8.0 * R * T / (np.pi * (3 * 28.0855 + 8 * 1.008) * 1e-3))
        return s.si_growth + 3.0 * self.gamma_si3h8 * v / 4.0 * conc[rm.NS]


def simulate_si3(*, temperature_K, pressure_Pa, sih4_sccm, geometry, flow_reference, gamma=1.0, params=None, nz=24, nr=8, n2_sccm=0.0, lambda_n2=0.3, rate_scale=1.0, wall_si3h8=1.0):
    """6종+Si3H8 정상상태를 풀어 웨이퍼 첫 값·가운데 가장자리/중심 값을 돌려준다(성장 속도 nm/min)."""
    cls = type("Si3H8Problem_g", (Si3H8Problem,), {"gamma_si3h8": float(gamma), "rate_scale": float(rate_scale), "wall_si3h8": float(wall_si3h8)})
    pb = cls(geometry=geometry, temperature_K=temperature_K, pressure_Pa=pressure_Pa, feed_sccm=({"SiH4": sih4_sccm, "N2": n2_sccm} if n2_sccm > 0 else {"SiH4": sih4_sccm}), flow_reference=flow_reference,
             params=params, nz=nz, nr=nr, lambda_n2=lambda_n2)
    x, it, norm = pb.solve()
    y, Nt = pb.unpack(x)
    s, w, si = pb._rates(y)
    mr = pb.prm.m_si / pb.prm.rho_si * 6e10  # mol/(m2 s) → nm/min
    area = 0.5 * geometry.wafer_radius_m**2
    growth = np.sum(si[:, 1:] * pb.ring, axis=1) / area * mr
    mid = nz // 2
    yw = y[:, 1:]
    y_center = (9.0 * yw[:, 0] - yw[:, 1]) / 8.0
    g_edge = float(pb.growth_from_y(y[mid, 0], "edge") * mr)
    g_center = float(pb.growth_from_y(y_center[mid], "center") * mr)
    conc_mid = y[mid, 0] * pb.C_for(y[mid, 0], "edge")
    return dict(wafer_first=float(growth[0]), wafer_mid=float(growth[mid]), edge=g_edge, center=g_center, ratio=g_edge / g_center,
                x_si3h8_annulus=float(y[mid, 0, rm.NS]), x_si3h8_center=float(y_center[mid, rm.NS]), iterations=it, residual=norm)

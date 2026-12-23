"""정밀 엔진의 열: 히터 요소 5 · 관 벽 60칸 · 원판(단열 받침 8 + 웨이퍼 120) × 고리 12 · 관 천장 · 보트 기둥.

semifab.furnace.plant.Thermal 과 같은 겉모습(E, T, W, spike, profile, advance, energy_in, energy_loss, stored)을 가져
제어기·인터록·열전대 코드가 그대로 돌아간다. 온도 단위 K, 열량 W. 가정은 docs/phase5k_preregistration.md 1-1절.
"""

from __future__ import annotations

import math

import numpy as np

from semifab import deposition as dp
from semifab.field import materials as mt
from semifab.field.enclosure import exchange_matrix, ring_edges
from semifab.furnace.config import SIGMA, Config
from semifab.furnace.plant import Thermal

N_WAFERS = 120
N_PED = 8  # 단열 받침의 석영 원판 수 [가정]
PED_T = 5.0e-3  # m [가정]
WAFER_T = 0.775e-3
HEATER_KERNEL = 0.03  # m, 히터 안쪽 반지름과 관 바깥 반지름의 틈
RODS = 4  # 보트 기둥 수(장면과 같은 수) [가정]
ROD_R = 6.0e-3


def disc_layout(cfg: Config) -> tuple[np.ndarray, np.ndarray]:
    """원판 128장(받침 8 + 웨이퍼 120)의 가운데 높이와 두께 [m]. 웨이퍼 구간은 관 높이의 한가운데, 받침은 아래 여백에 고르게."""
    pitch = dp.geometry().wafer_pitch_m
    z0 = 0.5 * (cfg.height * cfg.zones - (N_WAFERS - 1) * pitch)
    z = np.concatenate(((np.arange(N_PED) + 0.5) * z0 / N_PED, z0 + np.arange(N_WAFERS) * pitch))
    return z, np.concatenate((np.full(N_PED, PED_T), np.full(N_WAFERS, WAFER_T)))


class FieldThermal:
    def __init__(self, cfg: Config, T0_K: float, nr: int = 12, nz: int = 60, constant_props: dict | None = None) -> None:
        self.cfg, self.nr, self.nz = cfg, nr, nz
        base = Thermal(cfg, T0_K)
        self.base = base
        g = dp.geometry()
        self.R, self.Rt, self.pitch = g.wafer_radius_m, g.tube_radius_m, g.wafer_pitch_m
        self.L = cfg.height * cfg.zones
        self.z0 = 0.5 * (self.L - (N_WAFERS - 1) * self.pitch)  # 1번 슬롯 높이(가운데 배치)
        self.scale = {"loss": 1.0}  # 시험용
        self.const = constant_props  # 시험용: {"k":, "cp":} 상수 물성
        self.cap_K = cfg.T_room  # 실 캡 면 온도 [가정: 냉각되어 실온]
        self.no_radiation = False  # 시험용: 원판의 복사·기체 전도를 끄고 전도만
        self.gas = {"P": 101325.0, "y": {"SiH4": 0.0, "H2": 0.0, "N2": 1.0}}  # plant 가 매 틱 갱신

        # ---- 고정 형상
        e = ring_edges(self.R, nr)
        self.r_edges, self.r_c = e, 0.5 * (e[1:] + e[:-1])
        self.A_ring = math.pi * (e[1:] ** 2 - e[:-1] ** 2)
        self.w_ring = self.A_ring / self.A_ring.sum()
        self.face = 2.0 * math.pi * e[1:-1] / np.diff(self.r_c)  # ×t×k → W/K
        self.z_disc, self.t_disc = disc_layout(cfg)
        self.quartz = np.arange(N_PED + N_WAFERS) < N_PED
        self.dz = self.L / nz
        self.z_wall = (np.arange(nz) + 0.5) * self.dz

        # ---- 상태
        nd = N_PED + N_WAFERS
        self.D = np.full((nd, nr), float(T0_K))  # 원판 고리 온도
        self.present = np.ones(nd, dtype=bool)
        self.Tw = np.full(nz, float(T0_K))
        self.Te = np.full(cfg.zones, float(T0_K))
        self.Td = float(T0_K)
        self.Tb = np.full(N_WAFERS, float(T0_K))  # 보트 기둥(슬롯 높이마다)
        self.spike, self.profile = [T0_K] * cfg.zones, [T0_K] * cfg.zones
        self.energy_in = self.energy_loss = 0.0
        self.shift = 0.0  # 보트가 내려온 거리 m

        # ---- 벽·히터 계수
        H = cfg.height
        zones_hi = self.L - np.arange(cfg.zones) * H  # 구역 0(U)이 맨 위
        self.zone_mid = zones_hi - 0.5 * H
        w = HEATER_KERNEL
        cdf = lambda x: np.where(x < 0, 0.5 * np.exp(np.minimum(x, 0) / w), 1.0 - 0.5 * np.exp(-np.maximum(x, 0) / w))  # noqa: E731
        K = cdf(zones_hi[None, :] - self.z_wall[:, None]) - cdf(zones_hi[None, :] - H - self.z_wall[:, None])
        self.K_heat = K / K.sum(axis=1, keepdims=True)  # (nz, 5)
        self.g_et = base.rad_et / SIGMA * (self.dz / H)  # m² 상당, 칸 하나
        self.C_wall = cfg.C_tube * (self.dz / H)
        self.C_dome = math.pi * self.Rt**2 * PED_T * cfg.quartz_density
        self.g_axial = cfg.eps_gap * math.pi * cfg.r_liner**2 * H / self.dz  # ×σ(T⁴ 차)
        self.solid = 1.0 - (self.R / self.Rt) ** 2  # 원판이 막고 있는 높이에서 남는 고리 면적 비
        self.g_dome_ann = cfg.eps_gap * math.pi * (self.Rt**2 - self.R**2)
        self.end_bottom = base.end_geom * (1.0 - (self.R / cfg.r_tube_out) ** 2)
        self.A_rod = RODS * 2.0 * math.pi * ROD_R * self.pitch
        self.C_rod = cfg.boat_mass * cfg.zones / N_WAFERS
        self.kq_x, self.kq_y = np.array(cfg.k_quartz_table, dtype=float).T
        self.ki_x, self.ki_y = np.array(cfg.k_ins_table, dtype=float).T
        self.J = None
        self._S_cache: dict = {}
        self._rebuild()

    # ------------------------------------------------------------------ 적재·이동에 따른 형상
    def set_load(self, wafers) -> None:
        """wafers: 길이 120 의 참/거짓. 새로 놓인 웨이퍼는 실온, 빠진 웨이퍼의 열은 손실로 적는다."""
        new = self.present.copy()
        new[N_PED:] = np.asarray(wafers, dtype=bool)
        if np.array_equal(new, self.present):
            return
        before = self.stored()
        arrived = new & ~self.present
        self.D[arrived] = self.cfg.T_room
        self.present = new
        self._rebuild()
        self.energy_loss += before - self.stored()  # 들고 난 웨이퍼의 열(새로 온 것은 실온만큼 갖고 옴)

    def _S(self, h: float):
        key = round(h * 1e7)
        if key not in self._S_cache:
            if len(self._S_cache) > 4000:
                self._S_cache.clear()
            self._S_cache[key] = exchange_matrix(self.R, h, self.nr)
        return self._S_cache[key]

    def _rebuild(self) -> None:
        """있는 원판들로 틈을 다시 만든다. 틈 k: 원판 k−1 의 윗면과 원판 k 의 아랫면 사이. 0 은 실 캡 위, N 은 천장 아래."""
        idx = np.flatnonzero(self.present)
        self.idx = idx
        z, t = self.z_disc[idx], self.t_disc[idx]
        lo = np.concatenate(([0.0], z + 0.5 * t))  # 틈 아래 끝
        hi = np.concatenate((z - 0.5 * t, [self.L]))
        self.gap_lo, self.gap_hi = lo, hi
        n = len(idx) + 1
        m = 2 * self.nr + 1
        self.S = np.empty((n, m, m))
        self.A = np.empty((n, m))
        h = np.maximum(hi - lo, 1e-4)
        self.gap_h = h.copy()
        self.groups = []  # 높이가 같은 틈끼리: (번호, S)
        keys = np.round(h * 1e7)
        for hk in np.unique(keys[:-1]) if n > 1 else []:
            sel = np.flatnonzero(keys[:-1] == hk)
            S, A = self._S(float(h[sel[0]]))
            self.S[sel], self.A[sel] = S, A
            span = slice(int(sel[0]), int(sel[-1]) + 1) if len(sel) == sel[-1] - sel[0] + 1 else sel
            self.groups.append((span, S))
        self.S[-1], self.A[-1] = exchange_matrix(self.R, float(h[-1]), self.nr)
        self.inv_A = 1.0 / self.A
        J = np.full((n, m), SIGMA * float(np.mean(self.Tw)) ** 4)
        self.J = J if self.J is None or len(self.J) != n else self.J
        self.dD_last = np.zeros((n - 1, self.nr))  # 앞 틱의 온도 변화(비열을 가운데 온도에서 읽는 데 씀)
        self.q_is = self.quartz[idx]
        self.rho_vol = np.where(self.q_is, self.cfg.quartz_density, mt.RHO_SI)[:, None] * self.A_ring[None, :] * t[:, None]
        self.Gk = self.face[None, :] * t[:, None]
        self.A_rim = 2.0 * math.pi * self.R * t
        self._place()

    def _place(self) -> None:
        """보트 위치에 따른 벽 가중치. 관 아래로 나온 몫은 실온."""
        s = self.shift
        lo, hi = self.gap_lo - s, self.gap_hi - s
        hi = hi.copy()
        hi[-1] = self.L  # 천장은 움직이지 않는다
        h_top = hi[-1] - lo[-1]
        if abs(h_top - self.gap_h[-1]) > 1e-7:
            self.gap_h[-1] = h_top
            self.S[-1], self.A[-1] = exchange_matrix(self.R, h_top, self.nr)
            self.inv_A[-1] = 1.0 / self.A[-1]
        self.W_gap, self.amb_gap = self._weights(lo, hi)
        z = self.z_disc[self.idx] - s
        t = self.t_disc[self.idx]
        self.W_rim, self.amb_rim = self._weights(z - 0.5 * t, z + 0.5 * t)
        zs = self.z0 + np.arange(N_WAFERS) * self.pitch - s
        self.W_rod, self.amb_rod = self._weights(zs - 0.5 * self.pitch, zs + 0.5 * self.pitch)
        self.eps_band = self.cfg.eps_tube * (1.0 - self.amb_gap) + self.amb_gap
        top = self.z_disc[self.idx[-1]] - s if len(self.idx) else 0.0
        mid = self.z_wall[:-1] + 0.5 * self.dz
        self.axial_factor = np.where(mid < top, self.solid, 1.0)

    def _weights(self, lo, hi):
        """높이 구간 [lo, hi] 가 벽 칸을 덮는 비율(합 = 1 − 바깥 비율). 칸보다 좁은 구간은 칸 중심 사이 직선 보간."""
        lo, hi = np.asarray(lo, dtype=float), np.asarray(hi, dtype=float)
        length = np.maximum(hi - lo, 1e-12)
        inside_lo, inside_hi = np.clip(lo, 0.0, self.L), np.clip(hi, 0.0, self.L)
        amb = 1.0 - (inside_hi - inside_lo) / length
        amb = np.clip(amb, 0.0, 1.0)
        W = np.zeros((len(lo), self.nz))
        edges = np.arange(self.nz + 1) * self.dz
        wide = length > 2.0 * self.dz
        if wide.any():
            ov = np.minimum(inside_hi[wide, None], edges[None, 1:]) - np.maximum(inside_lo[wide, None], edges[None, :-1])
            W[wide] = np.maximum(ov, 0.0) / length[wide, None]
        nar = np.flatnonzero(~wide)
        if len(nar):
            zc = 0.5 * (inside_lo[nar] + inside_hi[nar])
            x = np.clip(zc / self.dz - 0.5, 0.0, self.nz - 1.0)
            i = np.minimum(x.astype(int), self.nz - 2)
            f = x - i
            W[nar, i] = (1.0 - f) * (1.0 - amb[nar])
            W[nar, i + 1] += f * (1.0 - amb[nar])
        return W, amb

    def _SJ(self, J):
        out = np.empty_like(J)
        for sel, S in self.groups:
            out[sel] = J[sel] @ S
        out[-1] = self.S[-1] @ J[-1]
        return out

    # ------------------------------------------------------------------ 변화율
    def _props(self, D):
        if self.const is not None:
            k = np.full(D.shape, self.const["k"])
            cp = np.full(D.shape, self.const["cp"])
            return k, cp, np.full(D.shape, self.const.get("eps", 0.7))
        tb = mt.tables()
        x = np.clip(D - 250.0, 0.0, tb["n"] - 1.001)
        i = x.astype(np.intp)
        f = x - i
        look = lambda t: t[i] + (t[i + 1] - t[i]) * f  # noqa: E731
        k, cp, eps = look(tb["k_si"]), look(tb["cp_si"]), look(tb["eps_si"])
        q = self.q_is
        if q.any():
            xq, iq, fq = x[q], i[q], f[q]
            k[q] = tb["k_q"][iq] + (tb["k_q"][iq + 1] - tb["k_q"][iq]) * fq
            cp[q] = tb["cp_q"][iq] + (tb["cp_q"][iq + 1] - tb["cp_q"][iq]) * fq
            eps[q] = self.cfg.eps_tube
        return k, cp, eps

    def _cp(self, D):
        tb = mt.tables()
        cp = mt.lookup(tb["cp_si"], D)
        q = self.q_is
        if q.any():
            cp[q] = mt.lookup(tb["cp_q"], D[q])
        return cp

    @staticmethod
    def _implicit(C, q, G, D, dt):
        """고리 삼중대각: C (D1 − D)/dt = q + Σ G (이웃 D1 − D1). (원판, 고리) 배열."""
        a = np.ascontiguousarray(G.T) * dt
        d = np.ascontiguousarray((C).T).copy()
        r = d * D.T + q.T * dt
        d[:-1] += a
        d[1:] += a
        n = len(d)
        for j in range(1, n):
            f = a[j - 1] / d[j - 1]
            d[j] -= f * a[j - 1]
            r[j] += f * r[j - 1]
        r[-1] /= d[-1]
        for j in range(n - 2, -1, -1):
            r[j] = (r[j] + a[j] * r[j + 1]) / d[j]
        return r.T

    def _gas_h(self, D):
        """틈마다 고리 사이 기체 전도 계수 [W/(m² K)] (틈 수, 1)."""
        tb = mt.tables()
        Tm = D.mean(axis=1)
        T = 0.5 * (np.concatenate(([self.cap_K], Tm)) + np.concatenate((Tm, [self.Td])))
        y = self.gas["y"]
        k = sum(y[s] * mt.lookup(tb["k_gas"][s], T) for s in mt.SPECIES_GAS if y[s] > 0.0)
        return (k / (self.gap_h + 2.0 * mt.jump_length(T, self.gas["P"], y)))[:, None]

    def rates(self, D, Tw, Te, Td, Tb, power, h_gas, sweeps: int):
        cfg, nr = self.cfg, self.nr
        Ta = cfg.T_room
        Ea = SIGMA * Ta**4
        k, cp, eps = self._props(D)
        self.cp_mid = cp if self.const is not None else self._cp(D + 0.5 * self.dD_last)
        ED = SIGMA * D * D * D * D
        Ew = SIGMA * Tw**4
        Ed = SIGMA * Td**4
        n = len(self.idx) + 1
        # 틈 면의 흑체 방사와 방사율: [아래 면 고리, 위 면 고리, 띠]
        E = np.empty((n, 2 * nr + 1))
        ep = np.empty_like(E)
        E[0, :nr], ep[0, :nr] = SIGMA * self.cap_K**4, 0.7  # 실 캡 [가정]
        E[1:, :nr], ep[1:, :nr] = ED, eps
        E[-1, nr:2 * nr], ep[-1, nr:2 * nr] = Ed, cfg.eps_tube
        E[:-1, nr:2 * nr], ep[:-1, nr:2 * nr] = ED, eps
        E[:, -1] = self.W_gap @ Ew + self.amb_gap * Ea
        ep[:, -1] = self.eps_band
        J = self.J
        eE, om = ep * E, (1.0 - ep) * self.inv_A
        SJ = self._SJ(J)
        for _ in range(sweeps):
            J = eE + om * SJ
            SJ = self._SJ(J)
        q = self.A * J - SJ  # 면을 떠나는 순 열량(상반 관계라 반복 정도와 무관하게 합이 0)
        self.J = J
        qD = -(q[1:, :nr] + q[:-1, nr:2 * nr])
        q_band = q[:, -1]
        # 웨이퍼 사이 기체 전도
        lowT = np.empty((n, nr)); lowT[0] = self.cap_K; lowT[1:] = D
        upT = np.empty((n, nr)); upT[-1] = Td; upT[:-1] = D
        qg = h_gas * self.A_ring * (lowT - upT)  # 위로 가는 열
        qD -= qg[1:]
        qD += qg[:-1]
        loss = -float(q[0, :nr].sum()) - float(qg[0].sum())  # 실 캡으로 나간 열
        # 웨이퍼 옆면
        qr = eps[:, -1] * self.A_rim * (self.W_rim @ Ew + self.amb_rim * Ea - ED[:, -1])
        qD[:, -1] += qr
        # 관 밖으로 나온 몫의 실온 대류(기존 계수 room_h)
        amb = self.amb_rim
        if amb.any():
            qc = cfg.room_h * 2.0 * math.pi * self.R * self.pitch * amb * (D[:, -1] - Ta)
            qD[:, -1] -= qc
            loss += float(qc.sum())
        if self.no_radiation:
            qD = np.zeros_like(qD)
        G = self.Gk * 0.5 * (k[:, 1:] + k[:, :-1])  # 반경 전도 [W/K], advance 에서 암시적으로 푼다
        # 보트 기둥
        cpb = mt.lookup(mt.tables()["cp_q"], Tb)
        qb = 0.5 * cfg.eps_tube * self.A_rod * (self.W_rod @ Ew + self.amb_rod * Ea - SIGMA * Tb**4)
        dTb = qb / (self.C_rod * cpb)
        # 관 벽
        rim_in = eps[:, -1] * self.A_rim * (Ew @ self.W_rim.T - ED[:, -1] * (1.0 - self.amb_rim))
        rod_in = 0.5 * cfg.eps_tube * self.A_rod * (Ew @ self.W_rod.T - SIGMA * Tb**4 * (1.0 - self.amb_rod))
        qw = -(q_band @ self.W_gap)
        # 옆면·기둥이 벽에서 가져간 열은 덮은 칸이 나눠 낸다
        share = lambda W, s: W / np.maximum(s, 1e-12)[:, None]  # noqa: E731
        qw -= rim_in @ share(self.W_rim, 1.0 - self.amb_rim)
        qw -= rod_in @ share(self.W_rod, 1.0 - self.amb_rod)
        loss -= float((q_band * self.amb_gap).sum())
        loss += float((rim_in - qr).sum() + (rod_in - qb).sum())
        Ee = SIGMA * Te**4
        x = self.g_et * self.K_heat * (Ee[None, :] - Ew[:, None])
        qw += x.sum(axis=1)
        qe = power - x.sum(axis=0)
        ls = self.scale["loss"]
        ins = self.base.ins_geom * np.interp(0.5 * (Te + Ta) - 273.15, self.ki_x, self.ki_y) * (Te - Ta) * ls
        qe = qe - ins
        kq = np.interp(0.5 * (Tw[1:] + Tw[:-1]) - 273.15, self.kq_x, self.kq_y)
        ax = kq * self.base.wall_area / self.dz * (Tw[:-1] - Tw[1:]) + self.g_axial * self.axial_factor * (Ew[:-1] - Ew[1:])
        qw[:-1] -= ax
        qw[1:] += ax
        bottom = ls * self.end_bottom * cfg.k_ins(0.5 * (Tw[0] + Ta)) * (Tw[0] - Ta)
        qw[0] -= bottom
        dome = ls * self.base.end_geom * cfg.k_ins(0.5 * (Td + Ta)) * (Td - Ta)
        d_ann = self.g_dome_ann * (Ew[-1] - Ed)
        qw[-1] -= d_ann
        qd = d_ann - float(q[-1, nr:2 * nr].sum()) + float(qg[-1].sum()) - dome
        loss += float(ins.sum()) + bottom + dome
        return qD, G, qw / self.C_wall, qe / cfg.C_elem, qd / (self.C_dome * float(mt.lookup(mt.tables()["cp_q"], Td))), dTb, loss

    # ------------------------------------------------------------------ 한 걸음
    def advance(self, dt: float, power, inserted: float) -> None:
        cfg = self.cfg
        shift = (1.0 - inserted) * cfg.boat_travel / 1000.0
        if shift != self.shift:
            self.shift = shift
            self._place()
        P = np.asarray(power, dtype=float)
        D = self.D[self.idx]
        h = self._gas_h(D)
        qD, G, dTw, dTe, dTd, dTb, loss = self.rates(D, self.Tw, self.Te, self.Td, self.Tb, P, h, 2)
        new = self._implicit(self.rho_vol * self.cp_mid, qD, G, D, dt)
        self.dD_last = new - D
        self.D[self.idx] = new
        self.Tw = self.Tw + dt * dTw
        self.Te = self.Te + dt * dTe
        self.Td += dt * dTd
        self.Tb = self.Tb + dt * dTb
        self.energy_in += float(P.sum()) * dt
        self.energy_loss += dt * loss
        ks, kp = math.exp(-dt / cfg.spike_tau), math.exp(-dt / cfg.profile_tau)
        tc = np.interp(self.zone_mid, self.z_wall, self.Tw)
        for i in range(cfg.zones):
            self.spike[i] = self.Te[i] + (self.spike[i] - self.Te[i]) * ks
            self.profile[i] = tc[i] + (self.profile[i] - tc[i]) * kp

    # ------------------------------------------------------------------ 읽기
    @property
    def E(self) -> list:
        return self.Te.tolist()

    @property
    def T(self) -> list:
        """구역별 관 벽 평균(구역 0 = U)."""
        z = np.minimum((self.z_wall / self.cfg.height).astype(int), self.cfg.zones - 1)
        return [float(self.Tw[z == self.cfg.zones - 1 - i].mean()) for i in range(self.cfg.zones)]

    def wafer_mean(self) -> np.ndarray:
        """(120,) 면적 평균 웨이퍼 온도."""
        return self.D[N_PED:] @ self.w_ring

    @property
    def W(self) -> list:
        """정산 엔진이 쓰는 슬롯 위치(108.5, 84.5, 60.5, 36.5, 12.5)의 웨이퍼 온도."""
        m = self.wafer_mean()
        return [float(np.interp(s, np.arange(1, N_WAFERS + 1), m)) for s in dp.ZONE_CENTER_SLOT]

    def stored(self) -> float:
        """저장된 열 [J] (250 K 기준)."""
        tb, cfg = mt.tables(), self.cfg
        D = self.D[self.idx]
        hs = mt.lookup(tb["h_si"], D)
        q = self.quartz[self.idx]
        hs[q] = mt.lookup(tb["h_q"], D[q])
        rho = np.where(q, cfg.quartz_density, mt.RHO_SI)[:, None]
        vol = self.A_ring[None, :] * self.t_disc[self.idx][:, None]
        s = float((rho * vol * hs).sum())
        s += self.C_wall * float(self.Tw.sum()) + cfg.C_elem * float(self.Te.sum())
        s += self.C_dome * float(mt.lookup(tb["h_q"], self.Td)) + self.C_rod * float(mt.lookup(tb["h_q"], self.Tb).sum())
        return s

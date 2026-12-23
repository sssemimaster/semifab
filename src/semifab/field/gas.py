"""정밀 엔진의 가스와 막: 축 방향 40칸 + 웨이퍼 사이 틈마다 반경 12고리의 비정상 물질 수지.

- 화학종 SiH4, H2, N2, Si2H6 는 칸마다 몰수로 옮긴다. SiH2 는 그 자리 정상 상태. 속도 상수는 semifab.gas_kinetics.weerts_full 그대로.
- 틈은 반경 방향 삼중대각(가장자리 값의 1차식으로 소거), 관은 축 방향 연립식으로 푼다. 모두 암시적이라 시간 간격에 안정하고,
  소모·생성에 같은 숫자를 쓰므로 원자 수지가 반올림 수준에서 맞는다.
- 압력은 한 값. 칸마다 온도가 다른 이상 기체의 몰수 합으로 정한다. 반응으로 늘어난 몰수와 가열 팽창이 들어간다.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from semifab import deposition as dp
from semifab import gas_kinetics as gk
from semifab.field import materials as mt
from semifab.field.enclosure import ring_edges
from semifab.furnace.config import P_ATM, T_GAS, Config
from semifab.reactor1d import ZERO_C_1ATM

R = gk.R_GAS
SP = ("SiH4", "H2", "N2", "Si2H6")
S4, H2, N2, S6 = range(4)
SI = np.array([1.0, 0.0, 0.0, 2.0])
HA = np.array([4.0, 2.0, 0.0, 6.0])
QUIET_AFTER, QUIET_EVERY = 30.0, 4  # s, 틱
MOL_PER_SCCM = ZERO_C_1ATM.mol_per_s_per_sccm


@lru_cache(maxsize=None)
def _tables():
    """1 K 간격 표(250–1400 K): 이원 확산 계수×P^1 의 C·D [mol/(m s)] 와 기상 평형 상수의 로그."""
    from scipy.interpolate import CubicSpline

    from semifab.reactor_multi import diffusivity_matrix

    names = ("SiH4", "H2", "Si2H6", "N2")
    full = gk.SPECIES + ("N2",)
    grid = np.array([250.0, 300, 350, 400, 500, 600, 700, 800, 900, 1000, 1100, 1250, 1400])
    M = np.array([diffusivity_matrix(float(t), 1000.0, full)[0] for t in grid])
    T = np.arange(250.0, 1400.0, 1.0)
    cd = np.zeros((4, 4, len(T)))
    for a, na in enumerate(SP):
        for b, nb in enumerate(SP):
            if a == b:
                continue
            d = M[:, full.index(na), full.index(nb)]
            cd[a, b] = np.exp(CubicSpline(np.log(grid), np.log(d))(np.log(T))) * 1000.0 / (R * T)  # D 는 1/P 에 비례 → C·D 는 압력과 무관
    prm = gk.weerts_full()
    tk = np.arange(400.0, 1201.0, 10.0)
    lnK = np.array([np.log(gk.equilibrium_constants(float(t), prm)[:2]) for t in tk])
    lk = np.array([np.interp(1.0 / T[::-1], 1.0 / tk[::-1], lnK[::-1, i])[::-1] for i in range(2)])
    assert names
    return cd, lk, prm


def _bern(x):
    """x/(e^x − 1). 지수 맞춤 상류 차분(어떤 흐름에서도 양수성 유지)."""
    small = np.abs(x) < 1e-6
    x = np.where(small, 1.0, np.clip(x, -500.0, 500.0))
    return np.where(small, 1.0 - 0.0 * x, x / np.expm1(x))


class FieldGas:
    def __init__(self, cfg: Config, nr: int = 12, nz: int = 40, react_outside: bool = True) -> None:
        self.cfg, self.nr, self.nz = cfg, nr, nz
        g = dp.geometry()
        self.g = g
        self.Rw, self.Rt = g.wafer_radius_m, g.tube_radius_m
        self.L = cfg.height * cfg.zones
        self.dz = self.L / nz
        self.zc = (np.arange(nz) + 0.5) * self.dz
        e = ring_edges(self.Rw, nr)
        self.A_ring = math.pi * (e[1:] ** 2 - e[:-1] ** 2)
        self.w_ring = self.A_ring / self.A_ring.sum()
        rc = 0.5 * (e[1:] + e[:-1])
        self.g_face, self.g_edge = 2.0 * math.pi * e[1:-1] / np.diff(rc), 2.0 * math.pi * self.Rw / (self.Rw - rc[-1])
        self.react_outside = react_outside  # 시험용: 받침·상하 여백의 반응
        self.V_cold = cfg.volume - math.pi * self.Rt**2 * self.L
        if self.V_cold <= 0:
            raise ValueError("관 부피가 전체 부피보다 큽니다")
        self.cd, self.lnK, self.prm = _tables()
        self.icd = np.divide(1.0, self.cd, out=np.zeros_like(self.cd), where=self.cd > 0)
        self.m_over_rho = self.prm.m_si / self.prm.rho_si
        self.P = P_ATM
        self.P_fixed: float | None = None  # 시험용: 압력을 붙들어 둠
        self.closed = True
        self.totals = {k: np.zeros(4) for k in ("in", "out", "leak", "vent")}  # mol
        self.wall_film = np.zeros(nz)  # m, 관 벽 칸별(런을 넘어 쌓임)
        self.dome_film = 0.0
        self.growth_wall = np.zeros(nz)
        self.set_stack(np.ones(128, dtype=bool), None)

    # ------------------------------------------------------------------ 형상
    def set_stack(self, present, thermal) -> None:
        """있는 원판으로 틈을 만든다. 새 웨이퍼의 막은 0 (plant 가 보관)."""
        from semifab.field.thermal import N_PED, N_WAFERS, disc_layout

        z, t = disc_layout(self.cfg)
        z0 = z[N_PED]
        idx = np.flatnonzero(present)
        self.idx, self.N_PED = idx, N_PED
        z, t = z[idx], t[idx]
        self.h = (z[1:] - 0.5 * t[1:]) - (z[:-1] + 0.5 * t[:-1])  # 틈 g: 원판 g 의 윗면 ~ 원판 g+1 의 아랫면
        zm = 0.5 * (z[1:] + z[:-1])
        ng = len(self.h)
        x = np.clip(zm / self.dz - 0.5, 0.0, self.nz - 1.0)
        i = np.minimum(x.astype(int), self.nz - 2)
        W = np.zeros((ng, self.nz))
        W[np.arange(ng), i] = 1.0 - (x - i)
        W[np.arange(ng), i + 1] = x - i
        self.W = W
        self.Wi, self.W0, self.W1 = i, 1.0 - (x - i), x - i
        self.zm = zm
        self.V_gap = self.A_ring[None, :] * self.h[:, None]
        top = z[-1] + 0.5 * t[-1] if len(idx) else 0.0
        frac = np.clip((top - np.arange(self.nz) * self.dz) / self.dz, 0.0, 1.0)  # 칸이 원판 묶음과 겹치는 비율
        ann = math.pi * (self.Rt**2 - self.Rw**2)
        self.A_cell = ann * frac + math.pi * self.Rt**2 * (1.0 - frac)
        self.V_cell = self.A_cell * self.dz
        A_f = 0.5 * (self.A_cell[1:] + self.A_cell[:-1])
        self.A_face = A_f
        # 반응 면적: 벽(보트 면적비 포함)·천장·맨 위 원판의 윗면
        wall = 2.0 * math.pi * self.Rt * (1.0 + self.g.boat_area_ratio) * self.dz * np.ones(self.nz)
        self.reactive_gap, self.reactive_ax = np.ones(ng), np.ones(self.nz)
        if not self.react_outside:
            lo, hi = z0 - 0.5 * self.g.wafer_pitch_m, z0 + (N_WAFERS - 0.5) * self.g.wafer_pitch_m
            ov = np.clip((np.minimum(hi, (np.arange(self.nz) + 1) * self.dz) - np.maximum(lo, np.arange(self.nz) * self.dz)) / self.dz, 0.0, 1.0)
            wall = wall * ov
            self.reactive_ax = ov  # 여백의 기상 반응도 끈다(정산 엔진의 "웨이퍼 구간 밖 반응 무시"와 같은 조건)
            self.reactive_gap = (idx[:-1] >= N_PED).astype(float)
        self.A_wall = wall
        self.top_cell = min(int(top / self.dz), self.nz - 1)
        self.A_dome = math.pi * self.Rt**2 if self.react_outside else 0.0
        self.n_gap = np.zeros((4, ng, self.nr))
        self.n_ax = np.zeros((4, self.nz))
        self.n_tank = np.zeros(4)
        self.theta = np.full((ng, self.nr), 0.5)
        self.theta_w = np.full(self.nz, 0.5)
        self.prod_gap = np.zeros((ng, self.nr))
        self.prod_ax = np.zeros(self.nz)
        self.growth_gap = np.zeros((ng, self.nr))  # m/s
        self.growth_top = np.zeros(self.nr)
        self.C2_gap = np.zeros((ng, self.nr))
        self.fresh = True
        self.acc = None
        self.key, self.quiet, self.film_dt = (False, (0.0,) * 4), 0.0, 0.0
        self.Vsum = 1.0

    def fill(self, P: float, T_gap, T_ax, y=(0.0, 0.0, 1.0, 0.0)) -> None:
        """균일 조성으로 채운다."""
        y = np.asarray(y, dtype=float)
        self.P = P
        self.n_gap = y[:, None, None] * (P * self.V_gap / (R * T_gap))
        self.n_ax = y[:, None] * (P * self.V_cell / (R * T_ax))
        self.n_tank = y * P * self.V_cold / (R * T_GAS)
        self.prod_ax = np.zeros(self.nz)
        self.prod_gap = np.zeros_like(self.prod_gap)
        self.acc = None
        self.quiet = 0.0
        self.fresh = False

    def inventory(self) -> np.ndarray:
        return self.n_gap.sum(axis=(1, 2)) + self.n_ax.sum(axis=1) + self.n_tank

    @property
    def y_ax(self) -> np.ndarray:
        s = self.n_ax.sum(axis=0)
        return self.n_ax / np.where(s > 0, s, 1.0)

    @property
    def y_gap(self) -> np.ndarray:
        s = self.n_gap.sum(axis=0)
        return self.n_gap / np.where(s > 0, s, 1.0)

    def partial(self, s: int) -> float:
        """관·배관 평균 분압 [Pa] = 몰수/ΣV/(RT)."""
        return 0.0 if self.fresh or self.acc is None else float(self.n_gap[s].sum() + self.n_ax[s].sum() + self.n_tank[s]) / self.Vsum

    def mean_y(self) -> dict:
        n = self.inventory()
        y = n / max(n.sum(), 1e-300)
        return {"SiH4": float(y[S4] + y[S6]), "H2": float(y[H2]), "N2": float(y[N2])}

    # ------------------------------------------------------------------ 물성
    def _inv_cd(self, T):
        """여섯 쌍의 1/(C·D_ij) [m s/mol] 표 (4, 4, …). 대칭, 대각은 0."""
        x = np.clip(T - 250.0, 0.0, self.cd.shape[2] - 1.001)
        i = x.astype(np.intp)
        f = x - i
        out = np.zeros((4, 4) + T.shape)
        for a in range(4):
            for b in range(a + 1, 4):
                t = self.icd[a, b]
                out[a, b] = out[b, a] = t[i] + (t[i + 1] - t[i]) * f
        return out

    @staticmethod
    def _cd_mix(s, y, inv):
        """혼합 평균 C·D_s [mol/(m s)] = (1 − y_s)/Σ_{j≠s} y_j/(CD_sj). s 는 번호 목록, 반환 (len(s), …)."""
        z = y + 1e-12
        tot = z.sum(axis=0)
        return np.stack([(tot - z[k]) / (z * inv[k]).sum(axis=0) for k in s])

    def _rate_constants(self, T, p_eff):
        x = np.clip(T - 250.0, 0.0, self.lnK.shape[1] - 1.001)
        i = x.astype(np.intp)
        f = x - i
        K1, K2 = (np.exp(t[i] + (t[i + 1] - t[i]) * f) for t in self.lnK)
        k1 = self.prm.r1.k(T, p_eff)
        km2 = self.prm.r2r.k(T, p_eff)
        return k1, k1 / K1, km2 * K2, km2  # k1, k−1, k2, k−2

    def _theta(self, T, C4, C2, C6, CH, th, sweeps: int):
        p = self.prm
        k13 = p.k13(T)
        a = 4.0 * p.k5_at(T) * C4
        b = 2.0 * (p.k6 * C2 + p.k7 * C6)
        c = 2.0 * k13 * p.KH(T) * CH
        lo, hi = 0.0, 1.0
        for _ in range(sweeps):
            om = 1.0 - th
            f = a * th * th + b * th - 2.0 * k13 * om + c * th * th / om
            df = 2.0 * a * th + b + 2.0 * k13 + c * (2.0 * th * om + th * th) / (om * om)
            new = th - f / df
            th = np.where(new <= lo, 0.5 * th, np.where(new >= hi, 0.5 * (th + 1.0), new))
        return th

    # ------------------------------------------------------------------ 한 틱: 압력은 매 틱, 조성은 안정하면 QUIET_EVERY 틱마다
    def step(self, dt: float, feed_sccm, S: float, T_gap, T_ax, T_top, leak_mtorr_min: float = 0.0) -> None:
        """feed_sccm: 길이 4 (SiH4, H2, N2, Si2H6). S: 유효 배기 속도 m³/s. T_gap (틈, 고리), T_ax (칸,), T_top (고리,)."""
        if self.fresh:
            self.fill(self.P, T_gap, T_ax)
        feed = np.asarray(feed_sccm, dtype=float) * MOL_PER_SCCM
        if self.acc is None:
            self._start(T_gap, T_ax)
        a = self.acc
        Vs = self.Vsum
        leak = leak_mtorr_min * (101325.0 / 760.0 / 1000.0) / 60.0 * Vs  # 누설은 "압력 상승률"의 뜻을 지킨다
        src = float(feed.sum()) + leak + self.prod_total
        P0 = self.M / Vs
        if self.P_fixed is not None:
            P1, out = self.P_fixed, max(self.M + src * dt - self.P_fixed * Vs, 0.0)
        elif S > 0.0:
            k = S / (R * T_GAS)
            ss = self.cfg.pump_ultimate + src / k
            P1 = ss + (P0 - ss) * math.exp(-k * dt / Vs)
            out = max(self.M + src * dt - P1 * Vs, 0.0)
        else:
            out = max(self.M + src * dt - P_ATM * Vs, 0.0)  # 대기압을 넘는 기체는 배출
        self.M += src * dt - out
        self.P = self.M / Vs
        a["t"] += dt
        a["feed"] += feed * dt
        a["leak"] += leak * dt
        a["out"] += out
        a["n"] += 1
        # 흐름·밸브·압력이 바뀌는 동안은 매 틱, QUIET_AFTER 초 동안 잠잠하면 QUIET_EVERY 틱마다
        key = (S > 0.0, tuple(feed))
        moving = key[0] != self.key[0] or any(abs(x - y) > 1e-3 * max(x, y) for x, y in zip(key[1], self.key[1])) or abs(self.P / P0 - 1.0) > 2e-3
        self.key = key
        self.quiet = 0.0 if moving else self.quiet + dt
        if a["n"] >= (QUIET_EVERY if self.quiet >= QUIET_AFTER else 1):
            self._species(T_gap, T_ax, T_top)

    def _start(self, T_gap, T_ax) -> None:
        self.Vsum = float((self.V_gap / (R * T_gap)).sum() + (self.V_cell / (R * T_ax)).sum()) + self.V_cold / (R * T_GAS)
        self.M = float(self.inventory().sum())
        self.prod_total = float(self.prod_gap.sum() + self.prod_ax.sum())
        self.acc = {"t": 0.0, "feed": np.zeros(4), "leak": 0.0, "out": 0.0, "n": 0}

    @property
    def V_eff(self) -> float:
        """상온 환산 유효 부피 m³ (압력 × 이 부피 = 상온에서 잰 기체량)."""
        return self.Vsum * R * T_GAS

    def _species(self, T_gap, T_ax, T_top, sweeps: int = 2) -> None:
        """누적된 시간만큼 화학종·반응·막을 한 걸음 푼다."""
        a = self.acc
        dt = a["t"]
        feed, leak, out_total = a["feed"] / dt, a["leak"] / dt, a["out"] / dt
        inv_gap, inv_ax = self.V_gap / (R * T_gap), self.V_cell / (R * T_ax)
        P1 = self.P if self.P_fixed is None else self.P_fixed
        Ng, Na, Nk = P1 * inv_gap, P1 * inv_ax, P1 * self.V_cold / (R * T_GAS)

        # ---- 전체 흐름(바깥으로 +): 앞 걸음의 순 생성과 부피 변화가 밀어낸 몫
        ex_g = self.prod_gap + (self.n_gap.sum(axis=0) - Ng) / dt
        Qg = np.cumsum(ex_g, axis=1)  # (틈, 고리) 고리 바깥 면을 지나는 전체 몰 유량
        ex_a = self.prod_ax + (self.n_ax.sum(axis=0) - Na) / dt + Qg[:, -1] @ self.W
        ex_a[0] += leak
        Qa = float(feed.sum()) + np.cumsum(ex_a)  # 칸 위쪽 면(마지막은 배관으로)

        yg, ya = self.n_gap / Ng, self.n_ax / Na
        active = (float(self.n_ax[S4].sum() + self.n_gap[S4].sum()) > 1e-16) or feed[S4] > 0.0
        old_gap, old_ax = self.n_gap, self.n_ax
        cg, ca = P1 / (R * T_gap), P1 / (R * T_ax)  # 전체 농도
        zero = np.zeros_like(ex_g)
        kap = {s: (zero, np.zeros(self.nz)) for s in range(4)}
        srcs = {s: [zero, np.zeros(self.nz)] for s in range(4)}
        if active:
            chem_g = self._chem(T_gap, cg, yg, self.theta, 2.0 / self.h[:, None], self.reactive_gap[:, None], sweeps)
            sv = self.A_wall / self.V_cell
            chem_a = self._chem(T_ax, ca, ya, self.theta_w, sv, self.reactive_ax, sweeps)
            self.theta, self.theta_w = chem_g["th"], chem_a["th"]
            # Si2H6 먼저(원천은 앞 SiH4), 다음 SiH4(새 Si2H6), 다음 H2: 같은 항에 같은 숫자를 쓴다
            f_g = chem_g["f2"] * chem_g["k1"] * old_gap[S4]
            f_a = chem_a["f2"] * chem_a["k1"] * old_ax[S4]
            kap[S6] = (chem_g["km2"] * (1.0 - chem_g["f2"]) + chem_g["s7"], chem_a["km2"] * (1.0 - chem_a["f2"]) + chem_a["s7"])
            srcs[S6] = [f_g, f_a]
        n_gap, n_ax, n_tank = np.empty_like(old_gap), np.empty_like(old_ax), np.empty(4)
        flow_out = np.zeros(4)
        inv_g, inv_a = self._inv_cd(T_gap), self._inv_cd(T_ax)
        feed_all = feed.copy()
        feed_all[N2] += leak

        def solve(*sp):
            k = list(sp)
            n_gap[k], n_ax[k], n_tank[k], flow_out[k] = self._transport(
                k, dt, self._cd_mix(k, yg, inv_g), self._cd_mix(k, ya, inv_a), Ng, Na, Nk, Qg, Qa,
                np.stack([kap[i][0] for i in k]), np.stack([kap[i][1] for i in k]),
                np.stack([srcs[i][0] for i in k]), np.stack([srcs[i][1] for i in k]), feed_all[k], out_total, old_gap[k], old_ax[k], self.n_tank[k])

        self.growing = bool(active)
        if active:
            solve(S6)
            srf = self._top_surface(T_top, T_ax, ca, ya)
            for c, n6, o4, tag in ((chem_g, n_gap[S6], old_gap[S4], 0), (chem_a, n_ax[S6], old_ax[S4], 1)):
                back = c["km2"] * n6 * (1.0 + c["fb"] - c["f2"]) + c["s7"] * n6
                srcs[S4][tag] = back - c["f2"] * c["k1"] * o4
            kap[S4] = (chem_g["s5"] + chem_g["k1"] * (1.0 - chem_g["fb"]), chem_a["s5"] + chem_a["k1"] * (1.0 - chem_a["fb"]) + srf["kap"])
            solve(S4)
            film = []
            for c, n4, n6, o4, tag in ((chem_g, n_gap[S4], n_gap[S6], old_gap[S4], 0), (chem_a, n_ax[S4], n_ax[S6], old_ax[S4], 1)):
                # 라디칼 전체 생성 P2 는 SiH4·Si2H6 수지에 쓴 숫자와 같게: SiH4 쪽은 새 값, f2 가 곱해진 몫은 앞 값
                r1, r2 = c["k1"] * n4, c["km2"] * n6
                mk2 = c["f2"] * c["k1"] * o4 + c["f2"] * r2  # SiH2 → Si2H6
                back = c["fb"] * (r1 + r2)
                dep2 = r1 + r2 - back - mk2  # 나머지는 표면에 붙는다(수지로 정함)
                r5, r7 = c["s5"] * n4, c["s7"] * n6
                extra = srf["kap"] * n4 if tag else 0.0
                h2 = r1 - back + 2.0 * r5 + dep2 + r7 + 2.0 * extra
                srcs[H2][tag] = h2
                film.append(r5 + dep2 + r7)
                net = h2 - r5 - extra - r1 + back - mk2 + r2 + r7 + (mk2 - r2 - r7)
                if tag:
                    self.prod_ax = net
                else:
                    self.prod_gap = net
            self.film_rate(film[0], film[1], srf, n_ax[S4])
        else:
            solve(S4, S6)
            self.prod_gap, self.prod_ax = zero.copy(), np.zeros(self.nz)
            self.growth_gap = np.zeros_like(self.growth_gap)
            self.growth_wall = np.zeros(self.nz)
            self.growth_top = np.zeros(self.nr)
            self.growth_dome = 0.0
        solve(H2, N2)
        self.n_gap, self.n_ax, self.n_tank = n_gap, n_ax, n_tank
        self.totals["in"] += feed * dt
        self.totals["leak"][N2] += leak * dt
        self.totals["out"] += flow_out * dt
        self.wall_film += self.growth_wall * dt
        self.dome_film += self.growth_dome * dt
        self.film_dt = dt
        self._start(T_gap, T_ax)

    growth_dome = 0.0
    film_moles = 0.0
    growing = False

    def _chem(self, T, c, y, th, sv, on, sweeps):
        """칸별 1차 속도 상수 [1/s]. sv: 표면적/부피. on: 반응하는 비율(보통 1, 시험에서 여백은 0)."""
        p = self.prm
        y = np.maximum(y, 0.0)
        C4, CH, CN, C6 = c * y[S4], c * y[H2], c * y[N2], c * y[S6]
        p_eff = R * T * (p.lambda_other * (C4 + C6) + p.lambda_h2 * CH + dp.LAMBDA_N2 * CN)
        k1, km1, k2, km2 = self._rate_constants(T, np.maximum(p_eff, 1e-3))
        if not self.react_outside:
            k1, km2 = k1 * on, km2 * on
            sv = sv * np.maximum(on, 1e-30) if np.ndim(sv) == 2 else sv
        Lt = p.site_density
        prodr = k1 * C4 + km2 * C6
        loss = km1 * CH + k2 * C4 + p.k6 * th * Lt * sv + 1e-30
        C2 = prodr / loss
        th = self._theta(T, C4, C2, C6, CH, th, sweeps)
        loss = km1 * CH + k2 * C4 + p.k6 * th * Lt * sv + 1e-30
        return {"th": th, "k1": k1, "km2": km2, "fb": km1 * CH / loss, "f2": k2 * C4 / loss,
                "s5": p.k5_at(T) * th * th * Lt * sv, "s7": p.k7 * th * Lt * sv}

    def _top_surface(self, T_top, T_ax, ca, ya):
        """맨 위 원판 윗면과 관 천장: 그 높이 칸의 가스로 반응한다(SiH4 직접 경로만)."""
        p = self.prm
        kap = np.zeros(self.nz)
        kt, kd = self.top_cell, self.nz - 1
        out = {"kap": kap}
        for name, k, T, area in (("top", kt, np.asarray(T_top, dtype=float), self.A_ring), ("dome", kd, np.array([T_ax[kd]]), np.array([self.A_dome]))):
            C4, CH = ca[k] * max(ya[S4, k], 0.0), ca[k] * max(ya[H2, k], 0.0)
            th = self._theta(T, C4, 0.0, 0.0, CH, np.full(T.shape, float(self.theta_w[k])), 4)
            r = p.k5_at(T) * th * th * p.site_density  # m/s
            if name == "top" and not self.react_outside:
                r = r * 0.0
            kap[k] += float((r * area).sum()) / self.V_cell[k]
            out[name] = (k, r)
        return out

    def film_rate(self, film_gap, film_ax, srf, n4) -> None:
        """몰 속도 → 성장 속도 m/s. 틈의 막은 마주 보는 두 면이 반씩."""
        m = self.m_over_rho
        self.growth_gap = film_gap / (2.0 * self.A_ring[None, :]) * m
        self.growth_wall = np.divide(film_ax, self.A_wall, out=np.zeros(self.nz), where=self.A_wall > 0) * m
        kt, rt = srf["top"]
        self.growth_top = rt * n4[kt] / self.V_cell[kt] * m
        kd, rd = srf["dome"]
        self.growth_dome = float(rd[0] * n4[kd] / self.V_cell[kd] * m) if self.A_dome > 0 else 0.0
        self.film_moles = float(film_gap.sum() + film_ax.sum() + (srf["kap"] * n4).sum())

    def _transport(self, sp, dt, cdg, cda, Ng, Na, Nk, Qg, Qa, kg, ka, sg, sa, feed, out_total, og, oa, ok):
        """화학종 여러 개(서로 무관한 것끼리)의 암시적 이동. 미지수는 몰분율 y = n/N. 반환 (n_gap, n_ax, n_tank, 나간 몰 유량).
        틈은 (종, 고리, 틈) 순서로 놓고 안쪽 고리에서 바깥으로 소거해 가장자리 값의 1차식으로 만든 뒤, 관의 축 방향 식에 넣는다."""
        nr, nz, h, m = self.nr, self.nz, self.h, len(sp)
        c = np.ascontiguousarray(cdg.transpose(0, 2, 1))  # (종, 고리, 틈)
        Q = np.ascontiguousarray(Qg.T)  # (고리, 틈)
        N = np.ascontiguousarray(Ng.T)
        G = 0.5 * (c[:, 1:] + c[:, :-1]) * self.g_face[:, None] * h
        Ge = c[:, -1] * self.g_edge * h
        # 면 유량 = up·y_안쪽 − dn·y_바깥쪽 (지수 맞춤)
        dn = G * _bern(Q[:-1] / G)
        up = dn + Q[:-1]
        dn_e = Ge * _bern(Q[-1] / Ge)
        up_e = dn_e + Q[-1]
        diag = N * (1.0 / dt + kg.transpose(0, 2, 1))
        diag[:, :-1] += up
        diag[:, 1:] += dn
        diag[:, -1] += up_e
        rr = og.transpose(0, 2, 1) / dt + sg.transpose(0, 2, 1)
        dd = diag
        for j in range(1, nr):
            f = up[:, j - 1] / dd[:, j - 1]
            dd[:, j] -= f * dn[:, j - 1]
            rr[:, j] += f * rr[:, j - 1]
        a0, b0 = rr[:, -1] / dd[:, -1], dn_e / dd[:, -1]  # y_끝 = a0 + b0 y_가장자리
        eff_a, eff_b = up_e * a0, up_e * b0 - dn_e  # 틈에서 관으로 나오는 유량 = eff_a + eff_b y_가장자리
        # 관 축 방향
        Ga = 0.5 * (cda[:, 1:] + cda[:, :-1]) * self.A_face / self.dz
        Qx = Qa[:-1]
        dna = Ga * _bern(Qx / Ga)
        upa = dna + Qx
        A = np.zeros((m, nz + 1, nz + 1))
        i, i0, i1 = np.arange(nz), np.arange(nz - 1), np.arange(1, nz)
        A[:, i, i] = Na * (1.0 / dt + ka)
        A[:, i0, i0] += upa
        A[:, i0, i1] -= dna
        A[:, i1, i1] += dna
        A[:, i1, i0] -= upa
        # 틈의 1차식: 이웃한 두 칸에만 걸린다
        k, w0, w1 = self.Wi, self.W0, self.W1
        for s in range(m):
            e = eff_b[s]
            A[s, i, i] -= np.bincount(k, e * w0 * w0, nz) + np.bincount(k + 1, e * w1 * w1, nz)
            x = np.bincount(k, e * w0 * w1, nz)[:-1]
            A[s, i0, i1] -= x
            A[s, i1, i0] -= x
        b = np.empty((m, nz + 1))
        b[:, :nz] = oa / dt + sa + eff_a @ self.W
        b[:, 0] += feed
        # 배관(상온 혼합조): 관 위쪽 면에서 들어오고 펌프로 나간다. 반대 방향이면 배관 조성이 들어온다
        q = Qa[-1]
        f, bk = max(q, 0.0), max(-q, 0.0)
        A[:, nz - 1, nz - 1] += f
        A[:, nz - 1, nz] -= bk
        A[:, nz, nz] = Nk / dt + bk + out_total
        A[:, nz, nz - 1] = -f
        b[:, nz] = ok / dt
        y = np.linalg.solve(A, b[:, :, None])[:, :, 0]
        ye = y[:, k] * w0 + y[:, k + 1] * w1
        n = np.empty_like(rr)
        yj = a0 + b0 * ye
        n[:, -1] = yj
        for j in range(nr - 2, -1, -1):
            yj = (rr[:, j] + dn[:, j] * yj) / dd[:, j]
            n[:, j] = yj
        return (n * N).transpose(0, 2, 1), y[:, :nz] * Na, y[:, nz] * Nk, out_total * y[:, nz]

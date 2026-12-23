"""하드웨어 동특성: MFC, 압력, 스로틀, 보트, 5구역 열 모델."""

from __future__ import annotations

import math

from semifab.furnace.config import P_ATM, SIGMA, Config


class MFC:
    """무응답 시간 + 1차 지연. 유량 단위 sccm. advance 는 구간 평균 유량을 돌려준다(질량 보존)."""

    def __init__(self, full_scale: float, delay: float, tau: float) -> None:
        self.full_scale, self.delay, self.tau = full_scale, delay, tau
        self.setpoint = 0.0
        self.target = 0.0
        self.flow = 0.0
        self.pending: list[tuple[float, float]] = []
        self.changed_at = -1e9
        self.stuck: float | None = None

    def set(self, sp: float, t: float) -> None:
        sp = min(max(sp, 0.0), self.full_scale)
        if sp != self.setpoint:
            self.setpoint = sp
            self.changed_at = t
            self.pending.append((t + self.delay, sp))

    def shut(self) -> None:
        """차단 밸브가 닫혀 흐름이 끊긴 상태."""
        self.setpoint = self.target = self.flow = 0.0
        self.pending.clear()

    def advance(self, t: float, dt: float) -> float:
        if self.stuck is not None:
            self.flow = self.stuck
            return self.stuck
        total, now, end = 0.0, t, t + dt
        while now < end - 1e-12:
            while self.pending and self.pending[0][0] <= now + 1e-12:
                self.target = self.pending.pop(0)[1]
            seg_end = min(end, self.pending[0][0]) if self.pending else end
            d = seg_end - now
            decay = math.exp(-d / self.tau)
            total += self.target * d + (self.flow - self.target) * self.tau * (1.0 - decay)
            self.flow = self.target + (self.flow - self.target) * decay
            now = seg_end
        return total / dt


class Chamber:
    """V dP/dt = Q − S (P − P_ult). Q 는 Pa·m³/s, S 는 m³/s (0 이면 배기 차단)."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.P = P_ATM
        self.gauge = P_ATM
        self.gauge_gain = 1.0  # 5K: 압력계 어긋남(실제 × 이 값을 읽음)

    def advance(self, dt: float, Q: float, S: float, door_open: bool) -> None:
        cfg = self.cfg
        if door_open:
            self.P = P_ATM
        elif S > 0.0:
            ss = cfg.pump_ultimate + Q / S
            self.P = ss + (self.P - ss) * math.exp(-S * dt / cfg.volume)
        else:
            self.P += Q * dt / cfg.volume
        self.P = min(self.P, P_ATM)  # 대기압을 넘는 기체는 배출
        read = self.P if self.gauge_gain == 1.0 else self.P * self.gauge_gain
        self.gauge = read + (self.gauge - read) * math.exp(-dt / cfg.gauge_tau)


class Throttle:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.u = 1.0
        self.command = 1.0
        self.stuck: float | None = None

    def advance(self, dt: float) -> None:
        if self.stuck is not None:
            self.u = self.stuck
            return
        step = dt / self.cfg.stroke_time
        self.u += min(max(self.command - self.u, -step), step)
        self.u = min(max(self.u, 0.0), 1.0)

    def speed(self, conductance: float | None = None) -> float:
        """펌프와 직렬로 합친 유효 배기 속도."""
        c = self.cfg.c_min + (self.cfg.c_max - self.cfg.c_min) * self.u if conductance is None else conductance
        s = self.cfg.pump_speed
        return s * c / (s + c)


class Boat:
    """pos = 0 이면 완전히 나옴, travel 이면 완전히 들어가 문이 닫힘."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.pos = cfg.boat_travel

    @property
    def door_closed(self) -> bool:
        return self.pos >= self.cfg.boat_travel

    @property
    def inserted(self) -> float:
        return self.pos / self.cfg.boat_travel

    def advance(self, dt: float, target: float | None) -> None:
        if target is None:
            return
        step = self.cfg.boat_speed * dt
        self.pos += min(max(target - self.pos, -step), step)


class Thermal:
    """구역마다 히터 요소 E, 관 T, 적재 W 노드. Heun 적분. 온도 단위 K."""

    def __init__(self, cfg: Config, T0_K: float) -> None:
        self.cfg = cfg
        n = cfg.zones
        self.E, self.T, self.W = [T0_K] * n, [T0_K] * n, [T0_K] * n
        self.spike, self.profile = [T0_K] * n, [T0_K] * n
        self.energy_in = 0.0
        self.energy_loss = 0.0
        # 시험용 결합 배율(1 = 등록한 값)
        self.scale = {"et": 1.0, "tw": 1.0, "ins": 1.0, "end": 1.0, "axial": 1.0, "room": 1.0}
        self.k_ins_override: float | None = None

        H = cfg.height
        A_tube_out = 2 * math.pi * cfg.r_tube_out * H
        A_elem = 2 * math.pi * cfg.r_elem * H
        A_tube_in = 2 * math.pi * cfg.r_liner * H
        A_wafer = 2 * math.pi * cfg.r_wafer * H
        self.rad_et = SIGMA * A_tube_out / (1 / cfg.eps_tube + A_tube_out / A_elem * (1 / cfg.eps_elem - 1))
        self.rad_tw = SIGMA * A_wafer / (1 / cfg.eps_wafer + A_wafer / A_tube_in * (1 / cfg.eps_tube - 1))
        self.rad_gap = SIGMA * math.pi * cfg.r_liner**2 * cfg.eps_gap
        self.wall_area = 2 * math.pi * 0.2 * cfg.wall_thickness
        self.ins_geom = 2 * math.pi * H / math.log(cfg.r_ins_out / cfg.r_elem)
        self.end_geom = math.pi * cfg.r_tube_out**2 / cfg.end_thickness
        self.room_G = cfg.room_h * A_wafer

    def _k_ins(self, T_K: float) -> float:
        return self.k_ins_override if self.k_ins_override is not None else self.cfg.k_ins(T_K)

    def rates(self, E, T, W, power, inserted):
        """노드별 온도 변화율과 바깥으로 나가는 총 열량[W]."""
        cfg, s = self.cfg, self.scale
        n = cfg.zones
        qE, qT, qW = list(power), [0.0] * n, [0.0] * n
        loss = 0.0
        Ta = cfg.T_room
        for i in range(n):
            et = s["et"] * self.rad_et * (E[i] ** 4 - T[i] ** 4)
            tw = s["tw"] * self.rad_tw * (T[i] ** 4 - W[i] ** 4) * inserted
            ins = s["ins"] * self.ins_geom * self._k_ins(0.5 * (E[i] + Ta)) * (E[i] - Ta)
            room = s["room"] * self.room_G * (W[i] - Ta) * (1.0 - inserted)
            qE[i] -= et + ins
            qT[i] += et - tw
            qW[i] += tw - room
            loss += ins + room
        for i in (0, n - 1):
            end = s["end"] * self.end_geom * self._k_ins(0.5 * (T[i] + Ta)) * (T[i] - Ta)
            qT[i] -= end
            loss += end
        for i in range(n - 1):
            k = cfg.k_quartz(0.5 * (T[i] + T[i + 1]))
            q = s["axial"] * (k * self.wall_area / cfg.height * (T[i] - T[i + 1]) + self.rad_gap * (T[i] ** 4 - T[i + 1] ** 4))
            qT[i] -= q
            qT[i + 1] += q
        return (
            [q / cfg.C_elem for q in qE],
            [q / cfg.C_tube for q in qT],
            [q / cfg.C_load for q in qW],
            loss,
        )

    def advance(self, dt: float, power, inserted: float) -> None:
        n = self.cfg.zones
        a = self.rates(self.E, self.T, self.W, power, inserted)
        E1 = [self.E[i] + dt * a[0][i] for i in range(n)]
        T1 = [self.T[i] + dt * a[1][i] for i in range(n)]
        W1 = [self.W[i] + dt * a[2][i] for i in range(n)]
        b = self.rates(E1, T1, W1, power, inserted)
        for i in range(n):
            self.E[i] += 0.5 * dt * (a[0][i] + b[0][i])
            self.T[i] += 0.5 * dt * (a[1][i] + b[1][i])
            self.W[i] += 0.5 * dt * (a[2][i] + b[2][i])
        self.energy_in += sum(power) * dt
        self.energy_loss += 0.5 * (a[3] + b[3]) * dt
        ks = math.exp(-dt / self.cfg.spike_tau)
        kp = math.exp(-dt / self.cfg.profile_tau)
        for i in range(n):
            self.spike[i] = self.E[i] + (self.spike[i] - self.E[i]) * ks
            self.profile[i] = self.T[i] + (self.profile[i] - self.T[i]) * kp

    def stored(self) -> float:
        cfg = self.cfg
        return cfg.C_elem * sum(self.E) + cfg.C_tube * sum(self.T) + cfg.C_load * sum(self.W)

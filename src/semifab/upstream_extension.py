"""웨이퍼 앞 가열된 빈 관(입구 구간)을 같은 축 방향 확산 모형 안에서 푸는 확장 (탐색용, 기본 경로에는 영향 없음).

배경: 엔진의 Danckwerts 입구 경계는 웨이퍼부 안의 축 방향 확산으로 상류 효과를 일부 담는다. 빈 관을 엔진 앞에
플러그 흐름으로 따로 붙이면 같은 효과를 두 번 세는 일이 생긴다(docs/phase2_preregistration_entrance_rule.md 정정).
여기서는 영역을 상류로 늘려, 빈 관 구간 [−L_up, 0) 도 환형 구역과 같은 Stefan–Maxwell 확산 + 기상·표면 반응으로 푼다.

모형 (1차원, 단면 평균)
- 빈 관 셀: 단면적 A_t = π R_t², 벽 둘레 2π R_t (보트·웨이퍼 없음, 가장자리 유입 없음), 벽에서 후보 자신의 표면 모형(웨이퍼와 같음).
- 모든 플럭스는 환형 단면적 A_ann 기준 몰 유량(몰/s / A_ann)으로 통일한다. 빈 관 면에서 참 플럭스 = 기준 플럭스 × A_ann/A_t.
- 접합면(빈 관 마지막 셀 ↔ 웨이퍼부 첫 환형 셀): 열린 면적은 A_ann (첫 웨이퍼가 중심을 막음). 몰분율은 연속.
- 관 입구(z = −L_up): Danckwerts (플럭스 = 공급).
- 등온(웨이퍼와 같은 온도)만 지원한다. 압력 강하·접합부 정체 영역은 무시한다.

사용: reactor_multi.simulate_multi(..., upstream_length_m=L) 이 L > 0 일 때 이 문제 클래스를 쓴다. L = 0 이면 기존 경로 그대로다.
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp

from semifab import gas_kinetics as gk
from semifab.reactor_multi import MultiReactorProblem, stefan_maxwell_fluxes


class UpstreamTubeProblem(MultiReactorProblem):
    tube_wall_factor = 1.0  # 진단용: 빈 관 벽 표면 반응에 곱하는 값(1 = 웨이퍼와 같은 표면 모형, 규칙 값). 규칙에는 쓰지 않는다.

    def __init__(self, *, upstream_length_m: float, n_upstream: int | None = None, **kw):
        if upstream_length_m <= 0:
            raise ValueError("upstream_length_m 은 양수여야 합니다")
        if kw.get("radial_dT_K") is not None or callable(kw.get("temperature_K")):
            raise NotImplementedError("입구 구간 확장은 등온 경로만 지원합니다")
        if kw.get("injectors"):
            raise NotImplementedError("입구 구간 확장은 옆 주입과 함께 쓸 수 없습니다")
        g = kw["geometry"]
        self.L_up = float(upstream_length_m)
        nz = kw.get("nz", 48)
        dz = g.wafer_section_length_m / nz
        self.n_up = int(n_upstream) if n_upstream else max(6, int(np.ceil(self.L_up / dz)))
        self.dz_up = self.L_up / self.n_up
        self.A_t = np.pi * g.tube_radius_m**2
        self.P_t = 2.0 * np.pi * g.tube_radius_m
        self.A_ann = g.annulus_area_m2
        super().__init__(**kw)
        self.n_w = self.nz * (self.nr + 1) * self.nv  # 웨이퍼 쪽 미지수 개수
        self.upstream_deposition_mol_s = 0.0

    # ------------------------------------------------------------ 미지수 배치: [웨이퍼부 | 빈 관 셀들]
    def unpack(self, x):
        return super().unpack(x[: self._nw()])

    def _nw(self):
        return self.nz * (self.nr + 1) * self.nv

    def unpack_upstream(self, x):
        X = x[self._nw():].reshape(self.n_up, self.nv)
        return X[:, : self.ns], X[:, self.ns] * self.F0

    def initial_guess(self):
        xw = super().initial_guess()
        Xu = np.zeros((self.n_up, self.nv))
        Xu[:, : self.ns] = self.y_feed
        Xu[:, self.ns] = 1.0
        return np.concatenate([xw, Xu.reshape(-1)])

    # ------------------------------------------------------------ 잔차
    def _tube_fluxes(self, yu, Ntu, ya0):
        """빈 관 면 플럭스(기준 단위). 마지막 항목이 접합면. 반환 (n_up, ns)."""
        n = self.n_up
        Nout = np.empty((n, self.ns))
        # 관 안쪽 면 (n−1 개)
        yf = 0.5 * (yu[:-1] + yu[1:])
        gr = (yu[1:] - yu[:-1]) / self.dz_up
        ratio = self.A_ann / self.A_t
        Ntrue = stefan_maxwell_fluxes(yf, gr, Ntu[:-1] * ratio, self.C, self.D)
        Nout[:-1] = Ntrue / ratio
        # 접합면: 열린 면적 = A_ann
        yfi = 0.5 * (yu[-1] + ya0)
        dzi = 0.5 * (self.dz_up + self.dz)
        gri = (ya0 - yu[-1]) / dzi
        Nout[-1] = stefan_maxwell_fluxes(yfi[None, :], gri[None, :], Ntu[-1:], self.C, self.D)[0]
        return Nout

    def residual(self, x):
        nw = self._nw()
        res_w = super().residual(x[:nw]).copy()
        yu, Ntu = self.unpack_upstream(x)
        y, _ = self.unpack(x)
        ya0 = y[0, 0, :]
        Nout = self._tube_fluxes(yu, Ntu, ya0)
        # 웨이퍼부 첫 환형 셀의 입구 플럭스를 '공급'에서 '접합면 플럭스'로 바꾼다
        corr = (self.F0 * self.y_feed - Nout[-1]) / self.F0
        res_w[: self.ns] += corr  # 노드 (0, 0) 의 성분 수지 행 (맨 앞 ns 개)
        # 빈 관 셀 수지
        Nin = np.concatenate([(self.F0 * self.y_feed)[None, :], Nout[:-1]], axis=0)
        s, w, _ = self._rates(yu)
        src = (self.P_t * self.tube_wall_factor * s + self.A_t * w) / self.A_ann
        res_u = (Nout - Nin) - src * self.dz_up
        out_u = np.concatenate([res_u / self.F0, (yu.sum(axis=-1) - 1.0)[:, None]], axis=-1)
        return np.concatenate([res_w, out_u.reshape(-1)])

    # ------------------------------------------------------------ 희소 구조
    def _build_sparsity(self):
        super()._build_sparsity()  # 웨이퍼부 S, colors (아래에서 확장해 다시 칠한다)
        Sw = self.S
        nw = Sw.shape[0]
        nv, n_up = self.nv, self.n_up
        nodes_u = sp.diags([np.ones(n_up - 1), np.ones(n_up), np.ones(n_up - 1)], [-1, 0, 1], shape=(n_up, n_up), format="csr")
        Su = sp.kron(nodes_u, sp.csr_matrix(np.ones((nv, nv)))).tocsc()
        # 웨이퍼 노드 (0,0) 과 빈 관 마지막 노드 사이 결합
        B = sp.lil_matrix((nw, n_up * nv))
        B[0:nv, (n_up - 1) * nv: n_up * nv] = 1.0
        C = sp.lil_matrix((n_up * nv, nw))
        C[(n_up - 1) * nv: n_up * nv, 0:nv] = 1.0
        S = sp.bmat([[Sw, B.tocsc()], [C.tocsc(), Su]], format="csc")
        S.data[:] = 1.0
        self.S = S
        conflict = (S.T @ S).tolil()
        n = S.shape[1]
        color = -np.ones(n, dtype=int)
        for c in range(n):
            used = {color[o] for o in conflict.rows[c] if color[o] >= 0}
            k = 0
            while k in used:
                k += 1
            color[c] = k
        self.colors = color
        self.n_colors = color.max() + 1

    # ------------------------------------------------------------ 후처리 보조
    def finalize(self, x):
        """빈 관 벽 증착(몰 Si/s)을 기록한다 (simulate_multi 의 원소 수지에 더해진다)."""
        yu, _ = self.unpack_upstream(x)
        _, _, si = self._rates(yu)
        self.upstream_deposition_mol_s = float(np.sum(si) * self.P_t * self.dz_up)
        self.y_upstream = yu
        self.z_upstream_m = -self.L_up + (np.arange(self.n_up) + 0.5) * self.dz_up

"""다성분 1차원 두 구역 반응기 (1단계 5번 모듈): Weerts 1995 6.3.1 전체 모델.

기체 6종(gas_kinetics.SPECIES), 기상 반응 + 표면 반응(semifab.gas_kinetics), Stefan–Maxwell 다성분 확산.

지배 방정식 (Weerts 식 6.1–6.12, 원문 쪽 이미지에서 확인)
- 웨이퍼 사이(간격 Δ 높이 평균, 반경 r):  (1/r) d(r N_i)/dr = (2/Δ) s_i + ω_i,  r = 0: N_i = 0,  r = Rw: y_i = y_i^a(z)
- 환형 구역(축 z):  dN_i/dz = [P_wall s_i(y^a) + P_edge N_i^w(Rw)] / A_ann + ω_i(y^a)
    P_wall = 2π Rt (1 + α), P_edge = 2π Rw, A_ann = π (Rt² − Rw²)
  z = 0: N_i = F0 y_i,0 (Danckwerts),  z = L: dy_i/dz = 0
- 두 구역 모두 Stefan–Maxwell: dy_i/dx = Σ_j (y_i N_j − y_j N_i)/(C D_ij).
  s_i: 표면 순 생성 [mol/(m² s)], ω_i: 기상 순 생성 [mol/(m³ s)].

이산화 (유한 체적, 2차)
- 셀마다 미지수 7개: 몰분율 6개 + 그 셀 바깥쪽(웨이퍼 사이) / 하류쪽(환형) 면의 전체 몰 플럭스 N_tot.
  식 7개: 성분 수지 6개 + Σy = 1. 면 플럭스는 면 몰분율(평균)과 기울기로 Stefan–Maxwell 을 풀고,
  N−1 개 독립 식 가운데 하나를 Σ N_i = N_tot 으로 바꾼 6×6 선형계를 면마다 푼다.
- 모든 식이 국소적이라 야코비안이 희소하다. 열 색칠(column coloring) 유한 차분으로 야코비안을 만들고
  감쇠 뉴턴 + 희소 LU 로 푼다. 수렴 판정은 크기를 맞춘 잔차 1e-10.
- 원문은 6차 직교 콜로케이션 + NAG C05NBF 로 풀었다(p.189). 방법이 달라 원문 곡선 재현이 곧 독립 구현 확인이 된다.

가정 (원문과 같음): 등온, 등압, 정상 상태, 연속체, 웨이퍼 두께 무시, 웨이퍼 구간 밖 반응 무시, 벽·보트에 같은 표면 반응.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from semifab import gas_kinetics as gk
from semifab.confidence import Confidence, Tagged
from semifab.data import load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry, sccm_to_mol_s
from semifab.transport import binary_diffusivity, sih4_h2_diffusivity

R_GAS = gk.R_GAS
NS = len(gk.SPECIES)
NV = NS + 1
INERT = "N2"  # 반응하지 않는 7번째 종(선택). 공급에 N2 가 있을 때만 켜지며, 없으면 6종 경로 그대로다.
INERT_HE = "He"  # N2 와 같은 방식의 선택적 7번째 불활성 종. N2 와 He 를 함께 넣는 것은 지원하지 않는다(8종).
SPECIES_N2 = gk.SPECIES + (INERT,)
SPECIES_HE = gk.SPECIES + (INERT_HE,)
LAMBDA_N2_DEFAULT = 0.3  # [미규명 가설] Weerts 는 H2·Ar 0.3, 나머지 1.0 으로 둠(5.4.3절). N2 값은 원문에 없어 같은 불활성 배경 기체 값으로 가정
LAMBDA_HE_DEFAULT = 0.3  # [미규명 가설] He 값도 원문에 없다. N2 와 같은 불활성 배경 기체 값으로 가정(감도는 0~1 로 본다)
MODEL_SOURCES = ("weerts_thesis_1995",)

_LJ_KEYS = {
    "SiH4": ("sih4_lj_sigma_svehla", "sih4_lj_epsilon_svehla", (1, 4)),
    "SiH2": ("sih2_lj_sigma_chemkin", "sih2_lj_epsilon_chemkin", (1, 2)),
    "Si2H6": ("si2h6_lj_sigma_chemkin", "si2h6_lj_epsilon_chemkin", (2, 6)),
    "H3SiSiH": ("h3sisih_lj_sigma_chemkin", "h3sisih_lj_epsilon_chemkin", (2, 4)),
    "H2SiSiH2": ("h2sisih2_lj_sigma_chemkin", "h2sisih2_lj_epsilon_chemkin", (2, 4)),
    "H2": ("h2_lj_sigma_svehla", "h2_lj_epsilon_svehla", (0, 2)),
    "N2": ("n2_lj_sigma_svehla", "n2_lj_epsilon_svehla", None),  # 질량은 n_atomic_weight_ciaaw × 2
    "He": ("he_lj_sigma_svehla", "he_lj_epsilon_svehla", None),  # 질량은 he_atomic_weight_ciaaw
}


@lru_cache(maxsize=None)
def _params() -> dict:
    return {p.id: p for p in load_parameters()}


def molar_masses_g_mol(species: tuple = gk.SPECIES) -> np.ndarray:
    p = _params()
    m_si, m_h = float(p["si_atomic_weight_ciaaw"].value), float(p["h_atomic_weight_ciaaw"].value)

    def mass(s):
        if s == INERT:
            return 2.0 * float(p["n_atomic_weight_ciaaw"].value)
        if s == INERT_HE:
            return float(p["he_atomic_weight_ciaaw"].value)
        return _LJ_KEYS[s][2][0] * m_si + _LJ_KEYS[s][2][1] * m_h

    return np.array([mass(s) for s in species])


def diffusivity_matrix(T: float, p: float, species: tuple = gk.SPECIES) -> tuple[np.ndarray, Confidence, tuple[str, ...]]:
    """D_ij [m²/s] (대각은 1, 쓰지 않음). SiH4–H2 는 transport.sih4_h2_diffusivity 와 같은 값.
    species 에 N2(또는 He)를 넣으면 7×7 (앞 6×6 은 기본 호출과 같은 값)."""
    prm = _params()
    M = molar_masses_g_mol(species)
    n = len(species)
    D = np.ones((n, n))
    tags = []
    for i, a in enumerate(species):
        for j, b in enumerate(species):
            if j <= i:
                continue
            d = binary_diffusivity(
                temperature_K=T, pressure_Pa=p, molar_mass_a_g_mol=M[i], molar_mass_b_g_mol=M[j],
                sigma_a_angstrom=float(prm[_LJ_KEYS[a][0]].value), sigma_b_angstrom=float(prm[_LJ_KEYS[b][0]].value),
                epsilon_a_K=float(prm[_LJ_KEYS[a][1]].value), epsilon_b_K=float(prm[_LJ_KEYS[b][1]].value))
            D[i, j] = D[j, i] = d.value
            tags.append(d.tag)
    ref = sih4_h2_diffusivity(T, p)
    assert abs(D[gk.I["SiH4"], gk.I["H2"]] / ref.value - 1) < 1e-12
    sources = ("svehla_nasa_tr_r132", "ansys_chemkin_tran_dat", "neufeld_jcp_1972", "ciaaw_abridged_atomic_weights")
    return D, Confidence.weakest(*tags), sources


_D_GRID_K = np.arange(700.0, 1000.1, 10.0)


@lru_cache(maxsize=8)
def _diffusivity_table(p: float, species: tuple = gk.SPECIES):
    """반경 방향 온도장용: D_ij 를 (700–1000 K, 10 K 간격) 격자에서 한 번 계산해 log–log 3차 스플라인으로 보간한다.
    diffusivity_matrix 한 번이 0.4 s 라 셀마다 부르면 느리다. 보간 오차는 테스트에서 직접 호출과 비교한다."""
    from scipy.interpolate import CubicSpline
    mats, tag, srcs = [], [], ()
    for t in _D_GRID_K:
        D, tg, srcs = diffusivity_matrix(float(t), p, species)
        mats.append(D)
        tag.append(tg)
    lnD = np.log(np.array(mats))  # (nT, NS, NS)
    return CubicSpline(np.log(_D_GRID_K), lnD, axis=0), Confidence.weakest(*tag), srcs


def diffusivity_matrix_array(T: np.ndarray, p: float, species: tuple = gk.SPECIES):
    """T 배열 (임의 모양) → D (…, NS, NS). 온도는 700–1000 K 안이어야 한다."""
    T = np.asarray(T, dtype=float)
    if np.any(T < _D_GRID_K[0]) or np.any(T > _D_GRID_K[-1]):
        raise ValueError(f"온도 {T.min():.1f}–{T.max():.1f} K 가 확산 계수 격자 범위 밖")
    cs, tag, srcs = _diffusivity_table(float(p), species)
    return np.exp(cs(np.log(T))), tag, srcs


def stefan_maxwell_fluxes(y_face: np.ndarray, grad: np.ndarray, n_tot: np.ndarray, C: float, D: np.ndarray):
    """면마다 Σ_j (y_i N_j − y_j N_i)/D_ij = C dy_i/dx (i = 1..NS−1), Σ N_i = N_tot 을 푼다.

    y_face, grad: (..., NS), n_tot: (...). 반환 (..., NS).
    """
    Dinv = 1.0 / D
    idx = np.arange(y_face.shape[-1])
    if np.ndim(D) == 2:
        np.fill_diagonal(Dinv, 0.0)
        A = y_face[..., :, None] * Dinv  # A_ij = y_i / D_ij (j ≠ i)
        diag = -(y_face @ Dinv.T)  # A_ii = −Σ_j y_j / D_ij
        rhs = C * grad
    else:  # 셀·면마다 다른 D (…, NS, NS) 와 C (…): 앞쪽 차원이 y_face.shape[:-1] 로 방송된다
        Dinv[..., idx, idx] = 0.0
        A = y_face[..., :, None] * Dinv
        diag = -np.einsum("...j,...ij->...i", y_face, Dinv)
        rhs = np.asarray(C, dtype=float)[..., None] * grad
    A[..., idx, idx] = diag
    A[..., -1, :] = 1.0
    rhs = rhs.copy()
    rhs[..., -1] = n_tot
    return np.linalg.solve(A, rhs[..., None])[..., 0]


@dataclass(frozen=True)
class MultiResult:
    geometry: TubeGeometry
    temperature_K: float
    pressure_Pa: float
    z_cells_m: np.ndarray
    r_cells_m: np.ndarray
    y_annulus: np.ndarray  # (nz, NS)
    y_interwafer: np.ndarray  # (nz, nr, NS)
    growth_cells_m_s: np.ndarray  # (nz,) 웨이퍼 한 면 면적 평균
    growth_paths_cells_m_s: np.ndarray  # (nz, 4) 면적 평균 성장 기여: SiH4, SiH2, Si2H6, Si2H4 두 이성질체
    center_growth_cells_m_s: np.ndarray  # (nz,) r = 0 (2차 외삽)
    edge_growth_cells_m_s: np.ndarray  # (nz,) r = Rw (면 조성)
    wall_growth_cells_m_s: np.ndarray
    wafer_z_m: np.ndarray
    wafer_growth_m_s: np.ndarray
    wafer_nonuniformity: np.ndarray
    y_inlet: np.ndarray  # (NS,) 환형 구역 z = 0+ 몰분율 (Danckwerts 계단 뒤, 2차 외삽)
    outlet_flux: np.ndarray  # (NS,) mol/(m² s) 환형 단면 기준
    inlet_flux: np.ndarray
    si_balance_rel_error: float
    h_balance_rel_error: float
    newton_iterations: int
    residual_norm: float
    tag: Confidence
    sources: tuple[str, ...]
    notes: tuple[str, ...]
    temperature_cells_K: np.ndarray | None = None  # (nz,) 셀 중심 온도 (등온이면 모두 같은 값)
    injected_flux: np.ndarray | None = None  # (NS,) 옆 주입 합 (환형 단면 기준), 없으면 0
    temperature_field_K: np.ndarray | None = None  # (nz, nr+1) 반경 방향 온도장 (0 = 환형 구역), 없으면 None
    growth_profile_cells_m_s: np.ndarray | None = None  # (nz, nr+2) 웨이퍼 한 면 성장 속도, 반지름 r_profile_m 위
    r_profile_m: np.ndarray | None = None  # (nr+2,) 0, 웨이퍼 사이 셀 중심들, Rw

    def sih4_conversion(self) -> tuple[float, float]:
        """원문 식 (2.8) 몰 유량 기준 SiH4 전환율 (웨이퍼 구간 입구 대류 유량 기준, 출구)."""
        i = gk.I["SiH4"]
        f0 = self.inlet_flux[i]
        x_in = 1.0 - self.y_inlet[i] * self.inlet_flux.sum() / f0
        return float(x_in), float(1.0 - self.outlet_flux[i] / f0)

    def edge_nonuniformity_cells(self) -> np.ndarray:
        """원문 식 (6.43) 의 웨이퍼 가장자리 값: (R(Rw) − R(0)) / R(0)."""
        return self.edge_growth_cells_m_s / self.center_growth_cells_m_s - 1.0

    def mean_growth(self) -> Tagged:
        return Tagged(float(self.wafer_growth_m_s.mean()), "m/s", self.tag, sources=self.sources,
                      note="웨이퍼 평균 성장 속도 (다성분 모델)")


class MultiReactorProblem:
    def __init__(self, *, geometry: TubeGeometry, temperature_K, pressure_Pa: float, feed_sccm: dict,
                 flow_reference: FlowReference, params: gk.FullParams | None = None, nz: int = 48, nr: int = 16,
                 diffusivity_factor: float = 1.0, injectors: tuple = (), radial_dT_K=None,
                 lambda_n2: float = LAMBDA_N2_DEFAULT, lambda_he: float = LAMBDA_HE_DEFAULT):
        """lambda_he: 공급에 He 가 있을 때만 쓰이는 He 의 제3체 충돌 효율 [미규명 가설, 기본 0.3]. N2 와 He 를 함께 넣을 수 없다.
        lambda_n2: 공급에 N2 가 있을 때만 쓰이는 N2 의 제3체 충돌 효율 [미규명 가설, 기본 0.3].
        temperature_K: 숫자(등온, 기존 경로 그대로) 또는 z[m] → T[K] 호출 가능 객체(셀 중심에서 계산).
        injectors: ((z_m, {성분: sccm}), …) 웨이퍼 구간 좌표 z 의 환형 구역 셀에 더해지는 옆 주입.
        radial_dT_K: 선택. (z[m], r[m]) → ΔT[K] (두 인자는 방송되는 배열). 웨이퍼 사이 온도 = temperature_K(z) + ΔT(z, r),
        환형 구역 기체 온도 = temperature_K(z) + ΔT(z, Rw). None 이면 기존 경로(반경 방향 균일) 그대로."""
        g = geometry
        self.g, self.p = g, pressure_Pa
        use_n2 = (feed_sccm.get(INERT, 0.0) > 0) or any(comp.get(INERT, 0.0) > 0 for _, comp in injectors)
        use_he = (feed_sccm.get(INERT_HE, 0.0) > 0) or any(comp.get(INERT_HE, 0.0) > 0 for _, comp in injectors)
        if use_n2 and use_he:
            raise ValueError("N2 와 He 를 함께 넣는 공급은 지원하지 않습니다(불활성 종은 하나만)")
        self.species = self._select_species(use_n2, use_he)  # 불활성이 없으면 기존 6종 경로 그대로
        self.ns, self.nv = len(self.species), len(self.species) + 1
        self._sp_arg = (self.species,) if self.species != gk.SPECIES else ()  # 6종이면 기존 호출 모양 그대로(외부에서 확산 함수를 바꿔 끼우는 코드와 호환)
        self.lambda_n2 = float(lambda_n2)
        self.lambda_he = float(lambda_he)
        self.inert_name = INERT if use_n2 else INERT_HE if use_he else None
        self.lambda_inert = self.lambda_he if use_he else self.lambda_n2
        self.prm = params or gk.weerts_full()
        self.nz, self.nr = nz, nr
        self.L = g.wafer_section_length_m
        self.dz = self.L / nz
        self.zc = (np.arange(nz) + 0.5) * self.dz
        self.radial = radial_dT_K is not None
        self.uniform = not callable(temperature_K) and not self.radial
        if self.radial:
            self._init_radial(temperature_K, radial_dT_K, pressure_Pa, diffusivity_factor)
        elif self.uniform:
            self.T = float(temperature_K)
            self.T_cells = np.full(nz, self.T)
            self.C = pressure_Pa / (R_GAS * self.T)
            D, self.d_tag, self.d_sources = diffusivity_matrix(self.T, pressure_Pa, *self._sp_arg)
            self.D = D * diffusivity_factor
            self.C_face, self.D_face = self.C, self.D
            self.C_wafer, self.D_wafer = self.C, self.D
        else:
            self.T_cells = np.asarray(temperature_K(self.zc), dtype=float)
            if self.T_cells.shape != (nz,) or not np.all(np.isfinite(self.T_cells)) or np.any(self.T_cells <= 0):
                raise ValueError("온도 분포는 셀마다 양의 유한한 값이어야 합니다")
            self.T = None  # 셀별 값은 T_cells, gk 에 넘길 모양은 T_for
            self.C = None  # 셀별 값은 C_cells, 곱할 모양은 C_for
            Tf = 0.5 * (self.T_cells[:-1] + self.T_cells[1:])  # 환형 구역 면: 이웃 셀 평균
            cache: dict[float, tuple] = {}

            def dmat(T):
                if T not in cache:
                    cache[T] = diffusivity_matrix(T, pressure_Pa, *self._sp_arg)
                return cache[T]

            Dc = [dmat(float(t)) for t in self.T_cells]
            Df = [dmat(float(t)) for t in Tf]
            self.d_tag = Confidence.weakest(*[d[1] for d in Dc + Df])
            self.d_sources = Dc[0][2]
            self.D_wafer = (np.array([d[0] for d in Dc]) * diffusivity_factor)[:, None]  # (nz, 1, NS, NS)
            self.C_wafer = (pressure_Pa / (R_GAS * self.T_cells))[:, None]  # (nz, 1)
            self.D_face = np.array([d[0] for d in Df]) * diffusivity_factor  # (nz−1, NS, NS)
            self.C_face = pressure_Pa / (R_GAS * Tf)
            self.D = None
        unknown = set(feed_sccm) - set(self.species)
        if unknown:
            raise ValueError(f"지원하지 않는 공급 성분: {unknown}")
        q = np.array([feed_sccm.get(s, 0.0) for s in self.species], dtype=float)
        if q.sum() <= 0:
            raise ValueError("공급 유량이 0")
        self.y_feed = q / q.sum()
        self.F0 = sccm_to_mol_s(q.sum(), flow_reference) / g.annulus_area_m2
        self.flow_reference = flow_reference
        self.dr = g.wafer_radius_m / nr
        self.rf = np.arange(nr + 1) * self.dr  # 면
        self.ring = 0.5 * (self.rf[1:] ** 2 - self.rf[:-1] ** 2)  # ∫ r dr
        self.rc = 0.5 * (self.rf[1:] + self.rf[:-1])
        self.C_cells = pressure_Pa / (R_GAS * self.T_cells)
        self.inj = np.zeros((nz, self.ns))  # 셀 k 에 더해지는 성분별 몰 유량 / 환형 단면적 [mol/(m² s)]
        for z_inj, comp in injectors:
            if not 0.0 <= z_inj <= self.L:
                raise ValueError(f"주입구 위치 {z_inj} m 가 웨이퍼 구간 [0, {self.L:.4g}] 밖")
            bad = set(comp) - set(self.species)
            if bad:
                raise ValueError(f"지원하지 않는 주입 성분: {bad}")
            k = min(int(z_inj / self.dz), nz - 1)
            for i, sp_name in enumerate(self.species):
                self.inj[k, i] += sccm_to_mol_s(comp.get(sp_name, 0.0), flow_reference) / g.annulus_area_m2
        self._build_sparsity()

    @staticmethod
    def _select_species(use_n2: bool, use_he: bool) -> tuple:
        """종 목록 선택(하위 클래스가 반응 종을 더하는 탐색용 고리). 기본 동작은 기존과 같다."""
        return SPECIES_N2 if use_n2 else SPECIES_HE if use_he else gk.SPECIES

    def _init_radial(self, temperature_K, dT_fn, pressure_Pa, diffusivity_factor):
        """반경 방향 온도장: T2 (nz, nr+1) (0 = 환형 구역 = r=Rw, 1..nr = 웨이퍼 사이 셀 중심), 면 온도는 직접 계산."""
        g, nz, nr = self.g, self.nz, self.nr
        Ta = (np.full(nz, float(temperature_K)) if not callable(temperature_K)
              else np.asarray(temperature_K(self.zc), dtype=float))
        if Ta.shape != (nz,):
            raise ValueError("축 방향 온도는 셀마다 하나여야 합니다")
        dr = g.wafer_radius_m / nr
        rf = np.arange(nr + 1) * dr
        rc = 0.5 * (rf[1:] + rf[:-1])
        zz = self.zc[:, None]

        def field(r):
            d = np.asarray(dT_fn(zz, np.asarray(r, dtype=float)[None, :]), dtype=float)
            return np.broadcast_to(d, (nz, len(r))).copy()

        self.T_cells = Ta
        self.T2 = np.empty((nz, nr + 1))
        self.T2[:, 0] = Ta + field([g.wafer_radius_m])[:, 0]
        self.T2[:, 1:] = Ta[:, None] + field(rc)
        self.T_ctr = Ta + field([0.0])[:, 0]
        Tface_r = Ta[:, None] + field(rf[1:])  # (nz, nr): 면 j+1/2 의 온도 (마지막 = r=Rw)
        Tface_z = 0.5 * (self.T2[:-1, 0] + self.T2[1:, 0])  # 환형 구역 면
        for name, arr in (("T2", self.T2), ("T_ctr", self.T_ctr), ("Tface_r", Tface_r)):
            if not np.all(np.isfinite(arr)) or np.any(arr <= 0):
                raise ValueError(f"온도장 {name} 은 양의 유한한 값이어야 합니다")
        self.T = None
        self.C = None
        Dw, tag1, src = diffusivity_matrix_array(Tface_r, pressure_Pa, *self._sp_arg)
        Df, tag2, _ = diffusivity_matrix_array(Tface_z, pressure_Pa, *self._sp_arg)
        self.d_tag = Confidence.weakest(tag1, tag2)
        self.d_sources = src
        self.D_wafer = Dw * diffusivity_factor  # (nz, nr, NS, NS)
        self.C_wafer = pressure_Pa / (R_GAS * Tface_r)  # (nz, nr)
        self.D_face = Df * diffusivity_factor
        self.C_face = pressure_Pa / (R_GAS * Tface_z)
        self.D = None

    def _radial_T(self, which):
        return {"all": self.T2, "wafer": self.T2[:, 1:], "center": self.T_ctr, "edge": self.T2[:, 0]}[which]

    def C_for(self, y, which="all"):
        """y (nz, …, NS) 에 곱할 전체 몰 농도: 등온이면 숫자, 아니면 셀별 값을 방송 모양으로.
        반경 방향 온도장이면 which ('all' | 'wafer' | 'center' | 'edge') 가 y 의 위치를 알려 준다."""
        if self.radial:
            return (self.p / (R_GAS * self._radial_T(which)))[..., None]
        if self.uniform:
            return self.C
        return self.C_cells.reshape((self.nz,) + (1,) * (np.ndim(y) - 1))

    def T_for(self, ndim_trailing: int, which="all"):
        """gk 함수에 넘길 온도: 등온이면 숫자, 아니면 (nz, 1, …) 로 방송되는 배열 (뒤쪽 차원 수만큼)."""
        if self.radial:
            return self._radial_T(which)
        if self.uniform:
            return self.T
        return self.T_cells.reshape((self.nz,) + (1,) * ndim_trailing)

    # ------------------------------------------------------------ 잔차
    def unpack(self, x):
        X = x.reshape(self.nz, self.nr + 1, self.nv)
        return X[..., :self.ns], X[..., self.ns] * self.F0  # y (nz, nr+1, NS), Ntot (nz, nr+1); 인덱스 0 = 환형, 1..nr = 웨이퍼 사이

    def _rates(self, y):
        """y (..., NS) → (표면 순 생성 (..., NS), 기상 순 생성 (..., NS), Si 성장 (...))."""
        conc = np.moveaxis(y * self.C_for(y), -1, 0)
        T = self.T_for(1)  # y 는 (nz, nr+1, NS) 또는 (nz, nr, NS)
        conc6, inert = self._split(conc)
        th = gk.vacant_fraction(T, np.clip(conc6, 0.0, None), self.prm)
        s = gk.surface_rates(T, conc6, self.prm, theta=th)
        w = gk.homogeneous_production(T, conc6, self.prm, c_inert=inert, lambda_inert=self.lambda_inert)
        return self._pad(np.moveaxis(s.production, 0, -1)), self._pad(np.moveaxis(w, 0, -1)), s.si_growth

    def _split(self, conc):
        """conc (ns, ...) → (반응 6종 (6, ...), N2 농도 (…) 또는 0). N2 는 표면에서 반응하지 않고 기상에서는 제3체로만 작용한다."""
        if self.ns == NS:
            return conc, 0.0
        return conc[:NS], np.clip(conc[NS], 0.0, None)

    def _pad(self, a):
        """(…, 6) 생성 속도 → (…, ns): N2 의 순 생성은 0."""
        if self.ns == NS:
            return a
        return np.concatenate([a, np.zeros(a.shape[:-1] + (1,))], axis=-1)

    def residual(self, x):
        g = self.g
        y, Nt = self.unpack(x)
        ya, yw = y[:, 0, :], y[:, 1:, :]
        Nta, Ntw = Nt[:, 0], Nt[:, 1:]
        s, w, _ = self._rates(y)
        nr, nz = self.nr, self.nz
        res = np.empty_like(y)

        # 웨이퍼 사이 면 플럭스 (nz, nr, NS): 면 j+1/2, j = 0..nr−1 (마지막이 r = Rw)
        yface = np.empty_like(yw)
        grad = np.empty_like(yw)
        yface[:, :-1] = 0.5 * (yw[:, :-1] + yw[:, 1:])
        grad[:, :-1] = (yw[:, 1:] - yw[:, :-1]) / self.dr
        yface[:, -1] = ya  # r = Rw 경계 조건 y = y^a
        grad[:, -1] = (8.0 * ya - 9.0 * yw[:, -1] + yw[:, -2]) / (3.0 * self.dr)  # 2차 한쪽 차분
        Nw = stefan_maxwell_fluxes(yface, grad, Ntw, self.C_wafer, self.D_wafer)  # 바깥 방향 양수
        rN = self.rf[1:, None] * Nw
        rN_in = np.concatenate([np.zeros((nz, 1, self.ns)), rN[:, :-1]], axis=1)
        src_w = (2.0 / g.wafer_pitch_m) * s[:, 1:] + w[:, 1:]
        res_w = (rN - rN_in) - src_w * self.ring[None, :, None]
        res[:, 1:] = res_w / (g.wafer_radius_m * self.F0)

        # 환형 구역 면 플럭스: 면 k+1/2, k = 0..nz−1 (마지막이 출구)
        yfa = np.empty_like(ya)
        ga = np.empty_like(ya)
        yfa[:-1] = 0.5 * (ya[:-1] + ya[1:])
        ga[:-1] = (ya[1:] - ya[:-1]) / self.dz
        Na = np.empty_like(ya)
        Na[:-1] = stefan_maxwell_fluxes(yfa[:-1], ga[:-1], Nta[:-1], self.C_face, self.D_face)
        Na[-1] = ya[-1] * Nta[-1]  # 출구: dy/dz = 0
        Na_in = np.concatenate([(self.F0 * self.y_feed)[None, :], Na[:-1]], axis=0)
        edge = Nw[:, -1, :]  # r = Rw 바깥 방향 플럭스 (높이 평균)
        src_a = (g.wall_perimeter_m * s[:, 0] + g.edge_perimeter_m * edge) / g.annulus_area_m2 + w[:, 0]
        res_a = (Na - Na_in) - src_a * self.dz - self.inj
        res[:, 0] = res_a / self.F0

        out = np.concatenate([res, (y.sum(axis=-1) - 1.0)[..., None]], axis=-1)
        # 성분 수지 6개 중 하나는 나머지 + Σy 로 정해지지 않으므로(N_tot 이 미지수) 모두 둔다: 7 식 / 7 미지수
        return out.reshape(-1)

    # ------------------------------------------------------------ 야코비안 (열 색칠 유한 차분)
    def _build_sparsity(self):
        nz, nr = self.nz, self.nr
        nodes = nz * (nr + 1)

        def node(k, j):
            return k * (nr + 1) + j

        rows, cols = [], []
        for k in range(nz):
            for j in range(nr + 1):
                u = node(k, j)
                nb = {u}
                if j == 0:
                    if k > 0:
                        nb.add(node(k - 1, 0))
                    if k < nz - 1:
                        nb.add(node(k + 1, 0))
                    nb.add(node(k, nr))
                    if nr > 1:
                        nb.add(node(k, nr - 1))  # 가장자리 2차 한쪽 차분
                else:
                    if j > 1:
                        nb.add(node(k, j - 1))
                    if j < nr:
                        nb.add(node(k, j + 1))
                    if j == nr:
                        nb.add(node(k, 0))
                for v in nb:
                    rows.append(u)
                    cols.append(v)
        node_s = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(nodes, nodes))
        S = sp.kron(node_s, sp.csr_matrix(np.ones((self.nv, self.nv)))).tocsc()
        S.data[:] = 1.0
        self.S = S
        # 탐욕 색칠: 같은 행에 걸리는 두 열은 같은 색이 될 수 없다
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

    def jacobian(self, x, f0):
        S = self.S
        h = 1.5e-8 * np.maximum(np.abs(x), 1.0)  # 몰분율·무차원 플럭스는 O(1) 이하라 절대 간격과 같다
        rows_all, cols_all, vals_all = [], [], []
        Scoo = S.tocoo()
        for c in range(self.n_colors):
            cols = np.nonzero(self.colors == c)[0]
            xp = x.copy()
            xp[cols] += h[cols]
            df = (self.residual(xp) - f0)
            mask = np.isin(Scoo.col, cols)
            r, cc = Scoo.row[mask], Scoo.col[mask]
            rows_all.append(r)
            cols_all.append(cc)
            vals_all.append(df[r] / h[cc])
        return sp.csc_matrix((np.concatenate(vals_all), (np.concatenate(rows_all), np.concatenate(cols_all))),
                             shape=S.shape)

    # ------------------------------------------------------------ 풀이
    def initial_guess(self):
        X = np.zeros((self.nz, self.nr + 1, self.nv))
        X[..., :self.ns] = self.y_feed
        X[:, 0, self.ns] = 1.0
        return X.reshape(-1)

    def solve(self, x0=None, tol=1e-10, max_iter=60):
        x = self.initial_guess() if x0 is None else x0.copy()
        f = self.residual(x)
        norm = np.linalg.norm(f)
        it = 0
        for it in range(1, max_iter + 1):
            J = self.jacobian(x, f)
            dx = splu(J).solve(-f)
            lam = 1.0
            while True:
                xn = x + lam * dx
                fn = self.residual(xn)
                nn = np.linalg.norm(fn)
                if nn < norm or lam < 1e-4:
                    break
                lam *= 0.5
            x, f, norm = xn, fn, nn
            if np.max(np.abs(f)) < tol and np.max(np.abs(lam * dx)) < 1e-9:
                break
        else:
            raise RuntimeError(f"뉴턴 반복이 수렴하지 않았습니다 (잔차 {np.max(np.abs(f)):.2e})")
        return x, it, float(np.max(np.abs(f)))


def simulate_multi(*, temperature_K, pressure_Pa: float, feed_sccm: dict, geometry: TubeGeometry,
                   flow_reference: FlowReference, params: gk.FullParams | None = None, nz: int = 48, nr: int = 16,
                   diffusivity_factor: float = 1.0, injectors: tuple = (), radial_dT_K=None,
                   lambda_n2: float = LAMBDA_N2_DEFAULT, lambda_he: float = LAMBDA_HE_DEFAULT,
                   upstream_length_m: float = 0.0, n_upstream: int | None = None) -> MultiResult:
    """temperature_K: 숫자(등온) 또는 z[m] → T[K] 호출 가능 객체. injectors: ((z_m, {성분: sccm}), …).
    radial_dT_K: 선택, (z[m], r[m]) → ΔT[K] 웨이퍼 안 온도 차이 (MultiReactorProblem 참고).
    upstream_length_m: 0 이면 기존 경로 그대로. 양수면 웨이퍼 앞 가열된 빈 관을 같은 확산 모형 안에서 푼다(semifab.upstream_extension, 탐색용, 등온만)."""
    kw = dict(geometry=geometry, temperature_K=temperature_K, pressure_Pa=pressure_Pa,
              feed_sccm=feed_sccm, flow_reference=flow_reference, params=params, nz=nz, nr=nr,
              diffusivity_factor=diffusivity_factor, injectors=injectors, radial_dT_K=radial_dT_K,
              lambda_n2=lambda_n2, lambda_he=lambda_he)
    if upstream_length_m > 0.0:
        from semifab.upstream_extension import UpstreamTubeProblem  # 순환 import 방지

        pb = UpstreamTubeProblem(upstream_length_m=upstream_length_m, n_upstream=n_upstream, **kw)
    else:
        pb = MultiReactorProblem(**kw)
    x, it, norm = pb.solve()
    if upstream_length_m > 0.0:
        pb.finalize(x)
    g, prm = geometry, pb.prm
    y, Nt = pb.unpack(x)
    s, w, si = pb._rates(y)
    m_over_rho = prm.m_si / prm.rho_si
    area = 0.5 * g.wafer_radius_m**2
    growth = np.sum(si[:, 1:] * pb.ring, axis=1) / area * m_over_rho
    conc = np.moveaxis(np.clip(y[:, 1:], 0, None) * pb.C_for(y[:, 1:], "wafer"), -1, 0)[:NS]
    ga = gk.surface_rates(pb.T_for(1, "wafer"), conc, prm).global_rates  # (5, nz, nr)
    per = np.stack([ga[0], ga[1], ga[2], 2 * ga[3] + 2 * ga[4]], axis=-1)  # (nz, nr, 4)
    paths = np.einsum("kjp,j->kp", per, pb.ring) / area * m_over_rho
    yw = y[:, 1:]
    y_center = (9.0 * yw[:, 0] - yw[:, 1]) / 8.0  # y = a + b r² 를 첫 두 셀에 맞춘 r = 0 값
    y_edge = y[:, 0]  # 경계 조건
    rate = lambda yy, wh: gk.surface_rates(pb.T_for(0, wh), np.moveaxis(np.clip(yy, 0, None) * pb.C_for(yy, wh), -1, 0)[:NS], prm).si_growth  # noqa: E731
    g_center, g_edge = rate(y_center, "center") * m_over_rho, rate(y_edge, "edge") * m_over_rho
    prof = np.concatenate([g_center[:, None], si[:, 1:] * m_over_rho, g_edge[:, None]], axis=1)
    hi, lo = prof.max(axis=1), prof.min(axis=1)
    nonu = (hi - lo) / (hi + lo)
    wall = si[:, 0] * m_over_rho
    y_in = 1.5 * y[0, 0] - 0.5 * y[1, 0]

    # 출구 플럭스와 원소 수지 (보존형 이산화라 기계 정밀도여야 한다)
    out = y[-1, 0] * Nt[-1, 0]
    inn = pb.F0 * pb.y_feed
    injected = pb.inj.sum(axis=0)  # 옆 주입으로 더해진 성분별 유량 (환형 단면 기준)
    A = g.annulus_area_m2
    dep_wafer = np.sum(si[:, 1:] * pb.ring, axis=1) * 2.0 * 2.0 * np.pi / g.wafer_pitch_m * pb.dz  # mol/s, 두 면
    dep_wall = si[:, 0] * g.wall_perimeter_m * pb.dz
    n_extra = pb.ns - NS  # N2 는 Si·H 를 갖지 않는다
    si_atoms, h_atoms = (np.concatenate([a, np.zeros(n_extra)]) for a in (gk.SI_ATOMS, gk.H_ATOMS))
    si_in, si_out = si_atoms @ (inn + injected) * A, si_atoms @ out * A
    dep = dep_wafer.sum() + dep_wall.sum() + getattr(pb, "upstream_deposition_mol_s", 0.0)
    si_err = abs(si_in - si_out - dep) / si_in
    h_in = h_atoms @ (inn + injected)
    h_err = abs(h_in - h_atoms @ out) / h_in if h_in > 0 else 0.0  # N2 만 넣은 (반응 없는) 공급이면 H 가 없다

    zw = np.arange(g.n_wafers) * g.wafer_pitch_m
    # 셀 중심 값을 웨이퍼 위치로: 안쪽은 3차 보간, 끝은 2차 외삽 (격자 수렴은 테스트에서 확인)
    from scipy.interpolate import CubicSpline
    cs = CubicSpline(pb.zc, growth, bc_type="natural", extrapolate=True)
    cn = CubicSpline(pb.zc, nonu, bc_type="natural", extrapolate=True)
    Tmin, Tmax = (float(pb.T2.min()), float(pb.T2.max())) if pb.radial else (float(pb.T_cells.min()), float(pb.T_cells.max()))
    k_tag = Confidence.weakest(*{gk.fit_range_tag(t, pressure_Pa) for t in (Tmin, Tmax)})
    tag = Confidence.weakest(Confidence.LITERATURE_EXTRAPOLATION, k_tag, pb.d_tag)
    notes = [
        f"유량 기준: {flow_reference.label}",
        "평형 상수: Sandia 1994 NASA 다항식 (원문은 Coltrin 1986·1989)",
        "실리콘 중간체 LJ 값: Chemkin tran.dat (일부 추정치)",
        ("등온" if pb.uniform else f"온도 분포 {Tmin:.1f}–{Tmax:.1f} K" + (" (웨이퍼 안 반경 방향 포함)" if pb.radial else ""))
        + ", 기상 반응 포함, 웨이퍼 구간 밖 반응 무시 (Weerts 6.3.1)",
    ]
    if pb.ns > NS:
        notes.append(f"{pb.inert_name} 불활성 종 포함(7종): LJ 는 Svehla 1962, 제3체 충돌 효율 λ_{pb.inert_name} = {pb.lambda_inert} [미규명 가설, 원문에 없음]")
    if np.any(pb.inj):
        notes.append(f"옆 주입 {np.count_nonzero(pb.inj.sum(axis=1))} 곳 (환형 구역 셀에 더함)")
    if k_tag == Confidence.UNRESOLVED_HYPOTHESIS:
        notes.append("반응 속도식 회귀 범위(25–125 Pa, 863–963 K) 밖")
    sources = tuple(dict.fromkeys(MODEL_SOURCES + g.sources + (gk.SOURCE, "sandia_silane_mechanism_pychemkin")
                                  + pb.d_sources + flow_reference.sources))
    return MultiResult(
        geometry=g, temperature_K=(pb.T if pb.uniform else float(pb.T_cells.mean())), pressure_Pa=pressure_Pa, z_cells_m=pb.zc, r_cells_m=pb.rc,
        y_annulus=y[:, 0], y_interwafer=y[:, 1:], growth_cells_m_s=growth, growth_paths_cells_m_s=paths,
        center_growth_cells_m_s=g_center, edge_growth_cells_m_s=g_edge, wall_growth_cells_m_s=wall, y_inlet=y_in,
        wafer_z_m=zw, wafer_growth_m_s=cs(zw), wafer_nonuniformity=cn(zw), outlet_flux=out, inlet_flux=inn,
        si_balance_rel_error=float(si_err), h_balance_rel_error=float(h_err), newton_iterations=it,
        residual_norm=float(norm), tag=tag, sources=sources, notes=tuple(notes),
        temperature_cells_K=pb.T_cells.copy(), injected_flux=injected,
        temperature_field_K=(pb.T2.copy() if pb.radial else None),
        growth_profile_cells_m_s=prof, r_profile_m=np.concatenate([[0.0], pb.rc, [g.wafer_radius_m]]),
    )


def without_gas_phase(prm: gk.FullParams) -> gk.FullParams:
    """기상 반응을 모두 끈 매개변수 (검증용)."""
    z = lambda f: replace(f, A=0.0)  # noqa: E731
    return replace(prm, r1=z(prm.r1), r2r=z(prm.r2r), r3=z(prm.r3), r4=z(prm.r4))

"""조사 (판정 아님): Holleman 1993 이 서술한 구조(기상 SiH2·Si2H6·Si3H8 + 표면 점유 경쟁)를 표 II·III 값으로 **반경 방향까지** 푼다.
웨이퍼 사이 틈(0 ≤ r ≤ Rw)은 1차원 반경 확산-반응(국소 면적/부피 = 2/간격), 환형 구역은 완전 혼합 한 칸(면적/부피 S_ann, 가장자리 유입)이며
SiH4 는 고정(비고갈 첫 웨이퍼), H2 는 0, Si2H4 는 논문처럼 제외한다. 우리 엔진·매개변수는 쓰지 않고 표 II·III 값(0차원 도구와 같은 읽기 선택지)만 쓴다.
논문은 이 수송·정상상태 식을 인쇄하지 않았으므로 이것은 재현이 아니라 '서술을 읽은 해석'이다 [미규명 가설]. 읽기 선택지(a_Si2H6, n_SiH2, p_ord)를 모두 훑는다.
환형 구역 면적/부피 S_ann 은 캡션 면적/부피(138·244 1/m)로 맞춘 엔진 지오메트리의 값(140 1/m)과, 관벽만(보트 0)인 값 두 가지를 쓴다. 확산계수는 Chapman-Enskog 추정(엔진 모듈)이다.
출력: results/phase2/holleman1993_radial_structure.json   실행: PYTHONPATH=src python3 tools/phase2_holleman_radial_structure.py
"""
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_bvp, solve_ivp

from semifab import holleman1993 as hl
from semifab import reactor_multi as rm
from semifab import si3h8_extension as ext  # Si3H8 의 LJ(추정)를 등록하는 부수 효과
from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
R, T = 8.314462618, 898.15
VM = 1.205e-5
K3 = {"SiH4": 0.154, "Si2H6": 5.5, "SiH2": 199.0, "Si3H8": 119.0}
K2 = 5.2e-5
KA0, K62, K63, KR2, KR3 = 0.35, 7.8e2, 5.5e2, 5.2e7, 1.2e8
XS = {"SiH4": 1, "Si2H6": 2, "SiH2": 1, "Si3H8": 3}
SP = ("SiH2", "Si2H6", "Si3H8")
EDGE_M = 1e-3
N2_EFF = 0.8  # 표 III k'N2 읽기 [추론]
GEO = hl.geometry(10)
E_ANN = GEO.edge_perimeter_m / GEO.annulus_area_m2  # 가장자리 둘레/환형 면적 (1/m)
S_ANN_ENGINE = GEO.wall_perimeter_m / GEO.annulus_area_m2
S_ANN_TUBE = 2.0 * np.pi * hl.TUBE_RADIUS_M / GEO.annulus_area_m2
RW = hl.WAFER_RADIUS_M


def diffusivities(p_sih4, p_n2):
    """SiH2, Si2H6, Si3H8 의 혼합 기체 확산계수 [m2/s]: Blanc 식, SiH4 와 N2 에 대한 이성분 값(엔진 Chapman-Enskog)."""
    sp7 = rm.gk.SPECIES + ("Si3H8",)
    ptot = p_sih4 + p_n2
    D4, *_ = rm.diffusivity_matrix(T, ptot, sp7)
    out = []
    for name in SP:
        i = sp7.index(name)
        d = D4[i, sp7.index("SiH4")]
        if p_n2 > 0:
            sp8 = sp7 + ("N2",)
            D8, *_ = rm.diffusivity_matrix(T, ptot, sp8)
            dn = D8[sp8.index(name), sp8.index("N2")]
            d = 1.0 / ((p_sih4 / ptot) / d + (p_n2 / ptot) / dn)
        out.append(d)
    return np.array(out)


class Model:
    def __init__(self, p_sih4, p_n2, spacing_mm, a_si2h6, n_sih2, p_ord, s_ann, scale=None):
        self.p, self.pn = p_sih4, p_n2
        self.C4 = p_sih4 / (R * T)
        peff = p_sih4 + N2_EFF * p_n2
        s = peff / 100.0
        self.ka = KA0 * s
        self.k62, self.k63 = K62 * s**p_ord, K63 * s**p_ord
        self.kr2, self.kr3 = KR2 * s**p_ord, KR3 * s**p_ord
        for key, f in (scale or {}).items():  # 상수군 교체 시험: 해당 상수에 배율
            setattr(self, key, getattr(self, key) * f)
        self.a2 = a_si2h6
        self.n = {"SiH4": 3.0, "Si2H6": 4.0, "SiH2": n_sih2, "Si3H8": 7.5}
        self.AV_gap = 2.0 / (spacing_mm * 1e-3)
        self.S_ann = s_ann
        self.D = diffusivities(p_sih4, p_n2)

    def theta(self, c1, c2, c3):
        n, K = self.n, {k: v / K2 for k, v in K3.items()}
        A0 = 1.0 + n["SiH2"] * K["SiH2"] * c1 + n["Si3H8"] * K["Si3H8"] * c3
        B = n["SiH4"] * K["SiH4"] * self.C4
        if self.a2 == 2:
            B = B + n["Si2H6"] * K["Si2H6"] * c2
        else:
            A0 = A0 + n["Si2H6"] * K["Si2H6"] * c2
        return (-A0 + np.sqrt(A0**2 + 4.0 * B)) / (2.0 * B)

    def wall_velocities(self, c):
        th = self.theta(*c)
        return np.array([K3["SiH2"] + 0 * th, K3["Si2H6"] * th**self.a2, K3["Si3H8"] + 0 * th]), th

    def production(self, c):
        c1, c2, c3 = c
        f1 = self.ka * self.C4 + self.k62 * c2 + self.k63 * c3 - self.kr2 * self.C4 * c1 - self.kr3 * c2 * c1
        f2 = self.kr2 * self.C4 * c1 + self.k63 * c3 - self.k62 * c2 - self.kr3 * c2 * c1
        f3 = self.kr3 * c2 * c1 - self.k63 * c3
        return np.array([f1, f2, f3])

    def growth_nm_min(self, c):
        """c (3, m) → 성장 속도 [nm/min] (SiH4 포함)."""
        w, th = self.wall_velocities(c)
        r = XS["SiH4"] * K3["SiH4"] * th**2 * self.C4 + XS["SiH2"] * w[0] * c[0] + XS["Si2H6"] * w[1] * c[1] + XS["Si3H8"] * w[2] * c[2]
        return r * VM * 1e9 * 60.0

    def zero_d(self, AV):
        def rhs(t, c):
            c = np.clip(c, 0.0, None)
            w, _ = self.wall_velocities(c)
            return self.production(c) - w * AV * c
        sol = solve_ivp(rhs, (0.0, 5.0), [0.0, 0.0, 0.0], method="Radau", rtol=1e-8, atol=1e-30)
        return np.clip(sol.y[:, -1], 1e-30, None)

    def solve(self):
        s = np.maximum(self.zero_d(self.AV_gap), 1e-20)
        sa = np.maximum(self.zero_d(self.S_ann), 1e-20)
        D, Rw = self.D, RW

        def fun(x, y, par):
            u, v = y[:3], y[3:]
            c = np.clip(u * s[:, None], 0.0, None)
            w, _ = self.wall_velocities(c)
            prod = self.production(c)
            loss = w * self.AV_gap * c
            upp = (Rw**2 / D[:, None]) * (loss - prod) / s[:, None] - v / x
            return np.vstack([v, upp])

        def bc(ya, yb, par):
            ca = np.clip(par * s, 0.0, None)
            w, _ = self.wall_velocities(ca[:, None])
            bal = self.production(ca) - w[:, 0] * self.S_ann * ca - (D / Rw) * yb[3:] * s * E_ANN
            return np.concatenate([ya[3:], yb[:3] - par, bal / s])

        x0 = 1e-3
        t = np.linspace(0.0, 1.0, 400)
        x = x0 + (1.0 - x0) * np.sin(0.5 * np.pi * t)
        guess = np.ones((6, x.size))
        guess[:3] = (sa / s)[:, None] + (1.0 - sa / s)[:, None] * 0.0 + 0 * x
        guess[:3] = 0.5 * (1.0 + (sa / s)[:, None])
        sol = solve_bvp(fun, bc, x, guess, p=np.array(sa / s), tol=1e-6, max_nodes=60000)
        return sol, s


def run(p_sih4, p_n2, spacing_mm, a2, n2, pord, s_ann, scale=None):
    m = Model(p_sih4, p_n2, spacing_mm, a2, n2, pord, s_ann, scale)
    sol, s = m.solve()
    if not sol.success:
        return None
    xr = np.linspace(1e-3, 1.0, 4001)
    u = sol.sol(xr)[:3]
    c = np.clip(u * s[:, None], 0.0, None)
    g = m.growth_nm_min(c)
    r = xr * RW
    center, edge = g[0], float(np.interp(RW - EDGE_M, r, g))
    mean = float(np.trapezoid(g * xr, xr) * 2.0)
    ann = np.clip(sol.p * s, 0.0, None)
    return dict(ratio=edge / center, center=float(center), edge=edge, mean=mean, rms=float(sol.rms_residuals.max()),
                nodes=int(sol.x.size), u_ann_over_center=(ann / np.clip(c[:, 0], 1e-300, None)).round(3).tolist())


# 엔진(Weerts) 898 K / 103 Pa 값과 Holleman 표 II 값의 비 (이전 조사): 삽입 3.6e6/5.2e7, Si2H6 분해 50.7/780, SiH4 분해 0.370/0.35
ENGINE_RATIO = {"kr2": 3.6e6 / 5.2e7, "k62": 50.7 / 780.0, "ka": 0.370 / 0.35}


def swap():
    """상수군 교체 시험: 대표 읽기(a_Si2H6=2, n_SiH2=2, p_ord=0.5)에서 Holleman 상수를 엔진 값으로 바꾸거나 Si3H8 을 끈다."""
    variants = {
        "Holleman 전부": None,
        "삽입(SiH2+SiH4)만 엔진값": {"kr2": ENGINE_RATIO["kr2"]},
        "Si2H6 분해만 엔진값": {"k62": ENGINE_RATIO["k62"]},
        "삽입+Si2H6 분해 엔진값": {"kr2": ENGINE_RATIO["kr2"], "k62": ENGINE_RATIO["k62"]},
        "Si3H8 끔": {"kr3": 0.0},
        "삽입+Si2H6 분해 엔진값 + Si3H8 끔": {"kr2": ENGINE_RATIO["kr2"], "k62": ENGINE_RATIO["k62"], "kr3": 0.0},
        "SiH4 분해 ×1/3": {"ka": 1.0 / 3.0},
    }
    res = {}
    for s_name, s_ann in (("환형=엔진 140", S_ANN_ENGINE), ("환형=관벽만", S_ANN_TUBE)):
        for name, sc in variants.items():
            r131 = run(131.0, 0.0, 10, 2, 2.0, 0.5, s_ann, sc)
            r49 = run(49.4, 133.0 - 49.4, 10, 2, 2.0, 0.5, s_ann, sc)
            g5, g15 = run(103.3, 0.0, 5, 2, 2.0, 0.5, s_ann, sc), run(103.3, 0.0, 15, 2, 2.0, 0.5, s_ann, sc)
            row = dict(ratio_131=r131 and r131["ratio"], ratio_49=r49 and r49["ratio"], gap=(g15["mean"] - g5["mean"]) if g5 and g15 else None,
                       u_ann_over_center_131=r131 and r131["u_ann_over_center"])
            res[f"{s_name} | {name}"] = row
            print(s_name, name, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items() if k != "u_ann_over_center_131"}, flush=True)
    return res


def main():
    out = {"fig6": [], "gap": []}
    for s_name, s_ann in (("환형=엔진 140", S_ANN_ENGINE), ("환형=관벽만", S_ANN_TUBE)):
        for a2, nsih2, pord in itertools.product((1, 2), (1.0, 2.0, 3.0), (0.5, 1.0)):
            row = dict(s_ann=s_name, a_si2h6=a2, n_sih2=nsih2, p_ord=pord)
            for key, (p4, pn) in {"131Pa": (131.0, 0.0), "49Pa_N2": (49.4, 133.0 - 49.4)}.items():
                r = run(p4, pn, 10, a2, nsih2, pord, s_ann)
                row[key] = r
            g = {}
            for sp in (5, 15):
                g[sp] = run(103.3, 0.0, sp, a2, nsih2, pord, s_ann)
            row["G5_mean"] = g[5] and g[5]["mean"]
            row["G15_mean"] = g[15] and g[15]["mean"]
            row["gap_diff"] = (g[15]["mean"] - g[5]["mean"]) if g[5] and g[15] else None
            out["fig6"].append(row)
            f = lambda r, k: "x" if r is None else round(r[k], 2)  # noqa: E731
            print(s_name, a2, nsih2, pord, "비 131", f(row["131Pa"], "ratio"), "비 49", f(row["49Pa_N2"], "ratio"), "G15-G5", row["gap_diff"] and round(row["gap_diff"], 2), flush=True)
    out["swap"] = swap()
    out["data"] = dict(ratio_49=1.47, ratio_131=3.98, gap_nm_min=21.0)
    out["note"] = "Holleman 표 II·III 읽기, 반경 방향 확장. 판정 아님. [미규명 가설]"
    (ROOT / "results/phase2/holleman1993_radial_structure.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

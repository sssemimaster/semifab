"""조사 (판정 아님, spent_validation 자료 사용): Holleman 1993 이 서술한 구조(기상 SiH2·Si2H6·Si3H8 의 '표면적/부피로 제한된 정상상태' + 표면
Langmuir-Hinshelwood 자리 경쟁)를 논문 표 II·III 의 값으로 0차원 구현해, 간격(면적/부피)에 민감한 초과분 G15-G5 의 압력 차수가 자료의 4~6 에 닿는지 본다.

논문은 기상 정상상태·수송 식(본문 식 9~12 자리)을 인쇄하지 않았다(식 번호가 8 에서 13 으로 건너뜀). 그래서 이것은 재현이 아니라 '서술을 읽은 해석'이며
읽기 선택지(아래 CHOICES)를 모두 훑어 어느 선택에서도 차수가 닿는지만 본다. 닿으면 후보, 안 닿으면 이 구조 읽기로는 원인이 아니다. 우리 엔진·매개변수는 쓰지 않는다.
읽기(가정) 목록 [추론]:
 A1 0차원 정상상태, SiH4 는 고정(비고갈), H2 는 0(SiH2+H2 역반응 무시), Si2H4 는 논문처럼 제외.
 A2 SiH4·Si2H6: 자유 자리에만 붙음(k_H=0), SiH2·Si3H8: 점유 무관 부착(a=1). SiH4 의 a=2(이중 자리). Si2H6 의 a 는 1 또는 2 를 훑는다.
 A3 θ* = 1/(1+Σ n_i K_i C_i θ*^(a_i-1)), K_i = k_i/k2, n_SiH4=3, n_Si2H6=4, n_Si3H8=7.5(표 III), n_SiH2 는 1~3 을 훑는다.
 A4 기상 반응 상수(표 II, 898 K, 100 Pa): k6(SiH4)=0.35 s^-1 ∝ P_eff, k6(Si2H6)=7.8e2, k6(Si3H8)=5.5e2 s^-1 (압력 차수 p_ord 를 0.5 또는 1 로 훑음),
    k-6(SiH2+SiH4→Si2H6)=5.2e7, k-6(SiH2+Si2H6→Si3H8)=1.2e8 m3/mol/s (같은 압력 차수). 
 A5 부착 상수 k3: SiH4 0.154 m/s, Si2H6 5.5, SiH2 199, Si3H8 119 m/s. k2 = 5.2e-5 mol m^-2 s^-1.
결과는 [미규명 가설], 판정 아님. 출력: results/phase2/holleman1993_0d_structure_scan.json   실행: PYTHONPATH=src python3 tools/phase2_holleman_0d_structure.py
"""
import itertools
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.integrate import solve_ivp

ROOT = Path(__file__).resolve().parents[1]
R, T = 8.314462618, 898.15
VM = 1.205e-5  # Si 몰 부피 m3/mol
K1, K2 = {"SiH4": 0.154, "Si2H6": 5.5, "SiH2": 199.0, "Si3H8": 119.0}, 5.2e-5
KA0, K62, K63 = 0.35, 7.8e2, 5.5e2
KR2, KR3 = 5.2e7, 1.2e8
XS = {"SiH4": 1, "Si2H6": 2, "SiH2": 1, "Si3H8": 3}


def solve(p, AV, a_si2h6, n_sih2, p_ord, n_si3h8=7.5, off=()):
    C4 = p / (R * T)
    s = (p / 100.0)
    ka = KA0 * s
    k62, k63, kr2, kr3 = K62 * s**p_ord, K63 * s**p_ord, KR2 * s**(p_ord - 0.0) / (s**p_ord) * s**p_ord, KR3 * s**p_ord
    kr3 = 0.0 if "Si3H8" in off else kr3
    n = {"SiH4": 3.0, "Si2H6": 4.0, "SiH2": n_sih2, "Si3H8": n_si3h8}
    a = {"SiH4": 2, "Si2H6": a_si2h6, "SiH2": 1, "Si3H8": 1}

    def theta(c):
        C = {"SiH4": C4, "SiH2": c[0], "Si2H6": c[1], "Si3H8": c[2]}
        th = 0.1
        for _ in range(200):
            f = 1.0 / (1.0 + sum(n[i] * K1[i] / K2 * C[i] * th ** (a[i] - 1) for i in C))
            th = 0.5 * th + 0.5 * f
        return th

    def rates(c):
        th = theta(c)
        C = {"SiH4": C4, "SiH2": c[0], "Si2H6": c[1], "Si3H8": c[2]}
        r = {i: (0.0 if i in off else XS[i] * K1[i] * C[i] * (th ** a[i] if i in ("SiH4", "Si2H6") else 1.0)) for i in C}
        wall = {i: K1[i] * (th ** a[i] if i in ("SiH4", "Si2H6") else 1.0) for i in C}  # m/s 유효 벽 손실 속도
        return th, r, wall

    def res(logc):
        c = np.exp(logc)
        th, r, wall = rates(c)
        c1, c2, c3 = c
        d1 = ka * C4 + k62 * c2 + k63 * c3 - kr2 * C4 * c1 - kr3 * c2 * c1 - wall["SiH2"] * AV * c1
        d2 = kr2 * C4 * c1 + k63 * c3 - k62 * c2 - kr3 * c2 * c1 - wall["Si2H6"] * AV * c2
        d3 = kr3 * c2 * c1 - k63 * c3 - wall["Si3H8"] * AV * c3
        sc = np.array([ka * C4, ka * C4, ka * C4]) + 1e-30
        out = np.array([d1, d2, d3]) / sc
        if kr3 == 0.0:
            out[2] = (logc[2] + 60.0) * 1e-3  # Si3H8 생성을 끄면 c3 를 거의 0 으로 고정
        return out

    # 정상상태: 0 에서 시간 적분(여러 근 중 물리적인 근을 보장), 끝에서 잔차 확인
    def rhs(t, c):
        c = np.clip(c, 0.0, None)
        th, r, wall = rates(c)
        c1, c2, c3 = c
        d1 = ka * C4 + k62 * c2 + k63 * c3 - kr2 * C4 * c1 - kr3 * c2 * c1 - wall["SiH2"] * AV * c1
        d2 = kr2 * C4 * c1 + k63 * c3 - k62 * c2 - kr3 * c2 * c1 - wall["Si2H6"] * AV * c2
        d3 = kr3 * c2 * c1 - k63 * c3 - wall["Si3H8"] * AV * c3
        return [d1, d2, d3]

    sol = solve_ivp(rhs, (0.0, 5.0), [0.0, 0.0, 0.0], method="Radau", rtol=1e-8, atol=1e-30)
    best = np.log(np.clip(sol.y[:, -1], 1e-300, None))
    d = np.array(rhs(0, sol.y[:, -1]))
    if np.abs(d).max() > 1e-4 * ka * C4:
        best = None
    if best is None:
        return None
    th, r, wall = rates(np.exp(best))
    tot = sum(r.values()) * VM * 1e9 * 60.0
    return dict(G=tot, G_sih4=r["SiH4"] * VM * 1e9 * 60.0, G_gas=(tot - r["SiH4"] * VM * 1e9 * 60.0), theta=th, by_species={i: r[i] * VM * 1e9 * 60.0 for i in r})


def slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def ablation():
    """소거: 읽기 선택 중 대표(a_Si2H6=2, n_SiH2=2, p_ord=0.5)에서 경로를 하나씩 끈다."""
    xs = [57.1, 69.4, 82.4, 92.1, 103.3, 108.4]
    res = {}
    for label, off in (("전체", ()), ("Si3H8 끔(생성·부착)", ("Si3H8",)), ("Si2H6 부착 끔", ("Si2H6",)), ("SiH2 부착 끔", ("SiH2",)), ("SiH2·Si3H8 부착 끔", ("SiH2", "Si3H8"))):
        g15 = [solve(p, 138.0, 2, 2.0, 0.5, off=off) for p in xs]
        g5 = [solve(p, 244.0, 2, 2.0, 0.5, off=off) for p in xs]
        G15 = np.array([v["G"] for v in g15]); G5 = np.array([v["G"] for v in g5]); d = G15 - G5
        X = np.array(xs); hi = (X >= 69) & (d > 0.2)
        res[label] = dict(G15=G15.round(2).tolist(), G5=G5.round(2).tolist(), diff=d.round(2).tolist(), order_diff=slope(X[hi], d[hi]) if hi.sum() >= 3 else None,
                          species_103_15mm={k: round(v, 2) for k, v in g15[4]["by_species"].items()})
        print(label, "차이@103", round(float(d[4]), 2), "차수", res[label]["order_diff"] and round(res[label]["order_diff"], 2), res[label]["species_103_15mm"])
    return res


def main():
    rows = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig9.yaml", encoding="utf-8"))["dataset"]["rows"]
    xs = [57.1, 69.4, 82.4, 92.1, 103.3, 108.4]
    CH = list(itertools.product((1, 2), (1.0, 2.0, 3.0), (0.5, 1.0)))
    out = []
    for a2, nsih2, pord in CH:
        g15 = [solve(p, 138.0, a2, nsih2, pord) for p in xs]
        g5 = [solve(p, 244.0, a2, nsih2, pord) for p in xs]
        if any(v is None for v in g15 + g5):
            out.append(dict(a_si2h6=a2, n_sih2=nsih2, p_ord=pord, ok=False))
            continue
        G15 = np.array([v["G"] for v in g15]); G5 = np.array([v["G"] for v in g5])
        d = G15 - G5; X = np.array(xs); hi = (X >= 69) & (d > 0.2)
        out.append(dict(a_si2h6=a2, n_sih2=nsih2, p_ord=pord, ok=True, G15=G15.round(2).tolist(), G5=G5.round(2).tolist(), diff=d.round(2).tolist(),
                        gas15=[round(v["G_gas"], 2) for v in g15], order_diff=slope(X[hi], d[hi]) if hi.sum() >= 3 else None,
                        order_G15=slope(X[X >= 69], G15[X >= 69]), diff_at_103=round(float(d[4]), 2)))
        o = out[-1]
        print(f"a_Si2H6={a2} n_SiH2={nsih2} p_ord={pord}: G15@103 {G15[4]:.1f} G5@103 {G5[4]:.1f} 차이 {d[4]:.1f} 차수(G15-G5) {o['order_diff'] and round(o['order_diff'],2)} 차수G15 {o['order_G15']:.2f}")
    abl = ablation()
    json.dump(dict(x_Pa=xs, ablation=abl, measured_diff_at_103=20.5, measured_order_diff=4.7, results=out, note="판정 아님, [미규명 가설]; 읽기 선택지 전체 훑음"),
              open(ROOT / "results/phase2/holleman1993_0d_structure_scan.json", "w"), indent=1)


if __name__ == "__main__":
    main()

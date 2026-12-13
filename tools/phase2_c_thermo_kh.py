"""작업 C 탐색 1(설명용, 자료 spent): H2 해리 흡착 평형 상수 K_H 를 문헌 열역학(흡착 에너지 E, 기체 엔트로피)으로 계산하고,
모델의 Weerts 표 6.3 쌍(A_H, dHH)과 비교한다. 보정 없음: E 는 문헌 구간(Raschke·Höfer 2001: 1.9±0.3 eV)에서만 움직인다.
K_H 의 정의는 모델 식에서 H2 만 있을 때 θ_H²/θ_v² = K_H·c_H2 (m³/mol) 로 정확히 읽힌다."""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from semifab import gas_kinetics as gk, thermo_nasa as tn
from phase2_c_surface_explore import table  # noqa: E402

R = 8.314462618
EV = 96485.33212  # J/mol per eV (N_A·e)
P0 = 101325.0  # NASA 다항식 표준 압력 1 atm
T_FIT = (798.15, 898.15, 973.15)
H2 = tn.sandia_species()["H2"]


def kc_thermo(T, E_eV, s_ads):
    """K_c [m³/mol] = (RT/P0)·exp(ΔS/R)·exp(−ΔH/RT), ΔH = −E (상수), ΔS = −S_H2(T) + s_ads (s_ads: 흡착 상태 진동 엔트로피 합, J/mol/K)."""
    dS = -H2.s_R(T) * R + s_ads
    return (R * T / P0) * np.exp(dS / R) * np.exp(E_eV * EV / (R * T))


def arrhenius_pair(E_eV, s_ads):
    x = np.array([1.0 / T for T in T_FIT])
    y = np.log([kc_thermo(T, E_eV, s_ads) for T in T_FIT])
    slope, icpt = np.polyfit(x, y, 1)
    return float(np.exp(icpt)), float(slope * R)  # A_H [m³/mol], dHH = slope·R (K = A·exp(−dHH/RT) → ln K = lnA − dHH/R · 1/T → dHH = −slope·R)


HC = 1.438777  # K per cm-1


def s_vib_mode(nu_cm, T):
    x = nu_cm * HC / T
    return R * (x / np.expm1(x) - np.log1p(-np.exp(-x)))


def s_ads_vib(T):
    """H* 두 개의 진동 엔트로피 합 [J/mol/K]. H 하나당 신축 1개(2085 cm⁻¹)와 굽힘 2개(626 cm⁻¹).
    주파수는 Si(111)-(1×1):H 의 값(J. Phys. Chem. C 112, 1034 (2008) 초록)을 Si(100) 에 그대로 쓴 [문헌 외삽]이다. 빈 자리(댕글링 결합)의 진동 엔트로피와 격자 변형은 무시했다."""
    return 2.0 * (s_vib_mode(2085.0, T) + 2.0 * s_vib_mode(626.0, T))


C1_E_EV = 1.9


def c1_pair():
    """후보 C1 의 (A_H, dHH): E = 1.9 eV(Raschke·Höfer 2001 의 1.9±0.3 eV 중심), 흡착 상태 진동 엔트로피는 898 K 값으로 고정."""
    A, slope_R = arrhenius_pair(C1_E_EV, float(s_ads_vib(898.15)))
    return A, -slope_R


def main():
    base = gk.weerts_full()
    out = {"model_KH_898K": float(base.KH(898.15)), "model_AH": base.AH, "model_dHH_kJ": base.dHH / 1e3, "variants": {}}
    for E in (1.6, 1.9, 2.2):
        for s_ads in (0.0, 35.0):
            A, slope_R = arrhenius_pair(E, s_ads)
            dHH = -slope_R
            prm = replace(base, AH=A, dHH=dHH)
            k = float(prm.KH(898.15))
            out["variants"][f"E{E}_s{int(s_ads)}"] = {"AH": A, "dHH_kJ": dHH / 1e3, "KH_898K": k, "ratio_to_model": k / out["model_KH_898K"],
                                                      "tab": table({"v": prm})["v"]}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Weerts·de Croon·Marin, Surf. Sci. 367 (1996) 321 (TAP)의 저온 삽입 경로를 LPCVD 에 그대로 더하면 어떻게 되는가 (선별 계산, 판정 아님).

TAP 논문 표 2: 순수 SiH4 삽입 반응 k_ins = 424 exp(-5140/(R T)) m^3/(mol s) (원문 단위 m_g^3 mol^-1 s^-1), 합 표면 농도 L_t 와 곱해 식 (9) 의
소멸항 a_s L_t k_ins C 로 쓰인다. L_t 는 원문에 수치가 없어 저장소 모델의 Γ = 1.13e-5 mol/m² 를 쓴다(k5 와 같은 값에서 3.8e4 가 재현되어
같은 L_t 로 보인다, 아래 검산). 원문이 이 저온 구간을 ~820 K 까지로 적었으므로 850 K 이상은 **외삽**이다.
비교 자료: Park 1991 그림 3(순수 SiH4, 100 sccm, `checked: false` 판독), Weerts TEMPRESS 실측.
"""
import json

import numpy as np
import yaml

R = 8.314462618
GAMMA = 1.13e-5          # mol/m^2 (gas_kinetics.py, Weerts 1995)
M_SI, RHO_SI = 0.0280855, 2330.0
A_INS, EA_INS = 424.0, 5140.0   # 표 2
MSIH4 = 0.03212


def k_ins(T):
    return A_INS * np.exp(-EA_INS / (R * T))


def growth_nm_s(T, P_Pa, scale=1.0):
    C = P_Pa / (R * T)
    return scale * k_ins(T) * GAMMA * C * M_SI / RHO_SI * 1e9


out = {"note": "선별 계산. 판정 아님. L_t=Γ 가정, 850 K 이상은 TAP 원문의 저온 구간(≤820 K) 밖 외삽."}

# 검산 1: 표 1 의 811 K 값(1.98e2) 재현
out["check_k_ins_811K"] = dict(computed=round(float(k_ins(811.0)), 1), paper=198.0)
# 검산 2: k5 = s v̄/(4 Γ), s = 2.3e-3 (원문 4.3절, 박사논문 값에서 계산)
vbar = np.sqrt(8 * R * 849.0 / (np.pi * MSIH4))
out["check_k5_849K"] = dict(from_sticking_2p3e_minus3=round(float(2.3e-3 * vbar / 4 / GAMMA), 0), paper_ka_849K=37776, engine_k5=3.89e4)

# 삽입 경로 단독(외삽, 배율 1)
rows = []
tempress_meas = {(850, 50): 0.120, (900, 50): 0.304, (950, 50): 0.664, (900, 25): 0.261}
tempress_model = {(850, 50): 0.073, (900, 50): 0.281, (950, 50): 0.729, (900, 25): 0.250}  # 기존 조사 2.1절 평균
for (T, P), m in tempress_meas.items():
    ins = growth_nm_s(T, P)
    rows.append(dict(case=f"TEMPRESS {T} K {P} Pa", meas=m, model=tempress_model[(T, P)], insertion_full=round(float(ins), 3),
                     model_plus_insertion=round(tempress_model[(T, P)] + float(ins), 3)))
# Park 1991: 823.1 K, 500·1000 mTorr
park = yaml.safe_load(open("data/datasets/park1991_fig3.yaml"))["dataset"]["rows"]
for P_mT, T, g in park:
    if abs(T - 823.1) < 0.5:
        P = P_mT * 0.133322
        rows.append(dict(case=f"Park 1991 {P_mT} mTorr 823 K", meas=round(g / 10 / 60, 4), model=None,
                         insertion_full=round(float(growth_nm_s(T, P)), 3)))
out["rows"] = rows

# TEMPRESS 850 K 부족분(0.047 nm/s)을 삽입 경로 배율 f 로 메우면 다른 자료는?
f = (0.120 - 0.073) / growth_nm_s(850, 50)
out["scale_to_close_850K_gap"] = round(float(f), 3)
out["with_that_scale"] = dict(
    tempress_900K_50Pa_extra=round(float(growth_nm_s(900, 50, f)), 3), tempress_900K_50Pa_needed=round(0.304 - 0.281, 3),
    park_823K_500mTorr_extra=round(float(growth_nm_s(823.1, 500 * 0.133322, f)), 3), park_823K_500mTorr_total_measured=round(17.3 / 10 / 60, 4),
    park_823K_1000mTorr_extra=round(float(growth_nm_s(823.1, 1000 * 0.133322, f)), 3), park_823K_1000mTorr_total_measured=round(33.5 / 10 / 60, 4),
)
json.dump(out, open("results/phase2/tap_insertion_screen.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

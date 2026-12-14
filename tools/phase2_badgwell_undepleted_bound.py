"""Badgwell 1993 그림 12 비고갈 상한 점검 + Lin 1~12회 유량 의존성 + TEMPRESS 축 방향 모양 (판정 아님, 원인 조사용).

모두 spent_validation 또는 calibration_allowed 자료만 쓴다(data/splits.yaml). 모델·매개변수는 바꾸지 않는다.

1. Badgwell 그림 12(spent_validation): 웨이퍼별 공칭 온도(표 III 평균 - 15 K, 사전 등록 2.3)에서 순수 SiH4 180 mTorr 의
   표면 직접 경로 상한(비고갈)과 실측 비교. 실측/상한 > 1 이면 '모델 직접 경로 부족 또는 웨이퍼가 더 뜨거움' 신호이다.
2. Lin 1990 1~12회(calibration_allowed): 같은 상한 대비 비를 유량 Q 로 정렬해 본다(압력·온도와 뒤섞임 확인).
3. Weerts TEMPRESS(spent_validation): 실측과 모델(고정 예측)의 첫 웨이퍼 대비 마지막 웨이퍼 성장 속도 비(축 방향 모양).
"""
import csv
import json

import numpy as np
import yaml
from scipy.optimize import brentq

from semifab import gas_kinetics as gk

R = 8.314462618
prm = gk.weerts_full()


def bound_A_min(T, P_mTorr):
    """순수 SiH4, 표면 직접 경로만, 기상 중간체·고갈 없음. [Å/min]"""
    C = np.zeros((6, 1))
    C[0, 0] = P_mTorr * 0.133322 / (R * T)
    return float(gk.surface_rates(T, C, prm).si_growth[0] * prm.m_si / prm.rho_si * 1e10 * 60)


# ---------------------------------------------------------------- 1. Badgwell 그림 12
bad = []
for r in csv.DictReader(open("results/phase2/badgwell1993_verdict.csv")):
    T, meas, mod = float(r["temperature_nominal_K"]), float(r["measured_A_min"]), float(r["model_A_min"])
    b = bound_A_min(T, 180.0)
    dT = brentq(lambda x: bound_A_min(T + x, 180.0) - meas, -40, 60)
    bad.append(dict(wafer=float(r["wafer_number"]), pos=float(r["boat_position"]), T_K=T, meas=meas, model=mod,
                    bound=round(b, 2), meas_over_bound=round(meas / b, 3), model_over_bound=round(mod / b, 3),
                    dT_to_reach_bound_K=round(float(dT), 1)))
mid = [x for x in bad if 0.2 <= x["pos"] <= 0.8]

# ---------------------------------------------------------------- 2. Lin 1~12회
lin = json.load(open("results/phase2/lin_undepleted_bound.json"))["rows"]
lin_sorted = sorted(lin, key=lambda x: (round(x["T_K"] / 10), x["Q_sccm"]))

# ---------------------------------------------------------------- 3. TEMPRESS 축 방향 모양
pred = list(csv.DictReader(open("results/phase2/weerts_tempress_predictions.csv")))
exp = yaml.safe_load(open("data/datasets/weerts1996_fig2.yaml"))["dataset"]["rows"]
shape = []
for T, P in [(850, 50), (900, 50), (950, 50), (900, 25)]:
    m = sorted((float(x["z_reactor_m"]), float(x["growth_nominal_nm_s"])) for x in pred
               if float(x["temperature_K"]) == T and float(x["pressure_Pa"]) == P)
    e = sorted((x[2], x[3]) for x in exp if x[0] == T and x[1] == P)
    z = np.array([a for a, _ in m]); g = np.array([b for _, b in m])
    ez = np.array([a for a, _ in e]); eg = np.array([b for _, b in e])
    gi = np.interp(ez, z, g)
    shape.append(dict(T_K=T, P_Pa=P, exp_last_over_first=round(float(eg[-1] / eg[0]), 3),
                      model_last_over_first=round(float(gi[-1] / gi[0]), 3),
                      exp_over_model_first=round(float(eg[0] / gi[0]), 3),
                      exp_over_model_last=round(float(eg[-1] / gi[-1]), 3)))

out = dict(
    note="판정 아님. 원인 조사용. 모델·매개변수 변경 없음.",
    badgwell_fig12=dict(rows=bad,
                        meas_over_bound_range_all=[min(x["meas_over_bound"] for x in bad), max(x["meas_over_bound"] for x in bad)],
                        meas_over_bound_range_mid=[min(x["meas_over_bound"] for x in mid), max(x["meas_over_bound"] for x in mid)]),
    lin_1_12=lin_sorted,
    tempress_shape=shape,
)
json.dump(out, open("results/phase2/badgwell_undepleted_bound.json", "w"), ensure_ascii=False, indent=1)
print("Badgwell 실측/상한 전체", out["badgwell_fig12"]["meas_over_bound_range_all"], "중간부", out["badgwell_fig12"]["meas_over_bound_range_mid"])
for s in shape:
    print(s)

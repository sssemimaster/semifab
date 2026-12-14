"""Lin 1990 보정용 1~12회: 기하 없이 계산되는 '비고갈 상한'과 실측 R0 비교 (판정 아님, 입력 점검용).

비고갈 상한 = 순수 SiH4, 압력 P, 온도 T 에서 기상 중간체 없이 표면 직접 경로만으로 나오는 성장 속도.
관 반경·웨이퍼 크기·상류 길이가 필요 없어서 13~24회(validation_holdout)를 쓰지 않고도 입력 점검에 쓸 수 있다.
주의: 기상 중간체 기여와 열전대-웨이퍼 온도 차이를 분리하지 못한다. 상한을 넘는 것은 '모델 직접 경로가 부족하거나 웨이퍼가
열전대보다 뜨겁다'는 두 가능성만 남기며 어느 쪽인지 정하지 못한다.
"""
import json
import numpy as np
import yaml
from scipy.optimize import brentq
from semifab import gas_kinetics as gk

R = 8.314462618
rows = yaml.safe_load(open("data/datasets/lin1990_table5_1.yaml"))["dataset"]["rows"][:12]  # calibration_allowed 만
prm = gk.weerts_full()


def bound(T, P_mTorr):
    C = np.zeros((6, 1)); C[0, 0] = P_mTorr * 0.133322 / (R * T)
    return gk.surface_rates(T, C, prm).si_growth[0] * prm.m_si / prm.rho_si * 1e10 * 60  # Å/min


out = []
for run, P, T, Q, t, r0, lnr0, *_ in rows:
    b = bound(T, P)
    rec = dict(run=run, P_mTorr=P, T_K=T, Q_sccm=Q, R0_col=r0, R0_ln=round(float(np.exp(lnr0)), 1),
               bound=round(b, 1), ratio_col=round(r0 / b, 2), ratio_ln=round(float(np.exp(lnr0)) / b, 2))
    if min(r0, np.exp(lnr0)) > b:  # 두 열 모두 상한을 넘는 경우만 필요한 ΔT 계산
        rec["dT_needed_K"] = round(float(brentq(lambda d: bound(T + d, P) - min(r0, np.exp(lnr0)), 0, 60)), 1)
    out.append(rec)
    print(rec)
json.dump(dict(note="Lin 1~12회(보정 허용) 기하 없는 비고갈 상한 점검, 판정 아님", params="weerts_full() 기본", rows=out),
          open("results/phase2/lin_undepleted_bound.json", "w"), ensure_ascii=False, indent=1)

"""조사 (판정 아님): 순수 SiH4 103 Pa, 625 °C 에서 엔진의 확산계수 배율(diffusivity_factor)을 바꾸어 간격 초과분 G15-G5 가 0차원 값(`phase2_zero_d_vs_engine.py`)으로 다가가는지 본다.
확산이 작아지면(틈 밖으로 중간체가 덜 빠지면) 0차원(탈출 없음) 값에 가까워지는지가 수송 가설의 직접 시험이다. 배율 1 이 물리값이다(Chapman-Enskog 추정과 같은 크기). 판정 아님.
출력: results/phase2/diffusivity_scan.json   실행: PYTHONPATH=src python3 tools/phase2_diffusivity_scan.py
"""
import numpy as np, json
from dataclasses import replace
from semifab import gas_kinetics as gk, holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi
REF=FlowReference.weerts_eq69()
out={}
for name,prm in (("base",gk.weerts_full()),("V1",gk.weerts_full_vacancy_free())):
  for df in (0.01,0.1,1.0,10.0):
    g={}
    for sp in (5,15):
        r=simulate_multi(temperature_K=hl.T_K,pressure_Pa=103.3,feed_sccm={"SiH4":3000.0},geometry=hl.geometry(sp),flow_reference=REF,params=prm,nz=24,nr=8,lambda_n2=0.3,diffusivity_factor=df)
        g[sp]=float(r.wafer_growth_m_s[0])*6e10
    out[f"{name} D x{df}"]=g
    print(name,df,{k:round(v,2) for k,v in g.items()},"차이",round(g[15]-g[5],2),flush=True)
from pathlib import Path
Path(__file__).resolve().parents[1].joinpath('results/phase2/diffusivity_scan.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')

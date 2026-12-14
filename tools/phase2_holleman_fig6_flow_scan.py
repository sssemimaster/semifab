"""조사 (판정 아님): 그림 6 조건(총압 133 Pa, 625 °C, 간격 10 mm 가정)에서 총유량(30~3000 sccm)을 바꾸어도 엔진의 가장자리/중심 비가 자료(분압 49 Pa 에서 1.47, 131 Pa 에서 3.98)에 닿는지 본다.
엔진 값은 r = Rw 면 값이고 자료는 가장자리 1 mm 안쪽이다. 결과는 [미규명 가설]. 출력: results/phase2/holleman1993_fig6_flow_scan.json
실행: PYTHONPATH=src python3 tools/phase2_holleman_fig6_flow_scan.py
"""
import json
from dataclasses import replace
from semifab import gas_kinetics as gk, holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi
REF=FlowReference.weerts_eq69()
out={}
for name,prm in (("base",gk.weerts_full()),("V1",gk.weerts_full_vacancy_free())):
  for p in (49.4,131.0):
    for fl in (30.,100.,300.,1000.,3000.):
        feed={"SiH4":fl}
        if p<132: feed["N2"]=fl*(133-p)/p
        r=simulate_multi(temperature_K=hl.T_K,pressure_Pa=133.0,feed_sccm=feed,geometry=hl.geometry(10),flow_reference=REF,params=prm,nz=24,nr=8,lambda_n2=0.3)
        e,c=r.edge_growth_cells_m_s,r.center_growth_cells_m_s
        out[f"{name} p{p} F{fl}"]=dict(first=float(e[0]/c[0]),mid=float(e[len(c)//2]/c[len(c)//2]),g0=float(r.wafer_growth_m_s[0])*6e10,sih4_out_frac=float(r.outlet_flux[0]/ (r.inlet_flux[0]+1e-30)))
        print(name,p,fl,{k:round(v,2) for k,v in out[f"{name} p{p} F{fl}"].items()},flush=True)
from pathlib import Path
Path(__file__).resolve().parents[1].joinpath('results/phase2/holleman1993_fig6_flow_scan.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')

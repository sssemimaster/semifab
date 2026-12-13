"""K_H 규모 후보(f = 1/54.8)를 보정에 쓰지 않은 자료에 대 보고(판정 아님, 모두 spent 자료). 실행: PYTHONPATH=src python3 tools/phase2_check_kh_candidate.py"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
import numpy as np
from dataclasses import replace
from semifab import gas_kinetics as gk
from semifab.data import load_datasets
import phase2_calibrate_kh_claassen as c
f=1/54.8
ds={d.id:d for d in load_datasets()}
print("== Claassen Fig 5 (ratio diagnostic; N2 vs H2 absolute) ==")
for name,carrier in (("claassen1982_fig5_n2","N2"),("claassen1982_fig5_h2","H2")):
    d=ds[name]; P=d.column("sih4_pressure"); G=d.column("growth_rate"); pt=d.column("point")
    for p,g,k in zip(P,G,pt):
        if k>6: continue
        hfrac=0.0 if carrier=="N2" else 1.0
        m1=c.first_wafer(1.0,p,hfrac); mf=c.first_wafer(f,p,hfrac)
        print(f"{carrier} pSiH4 {p:6.3f} Pa data {g:6.2f}  model f=1 {m1:6.2f} ({m1/g-1:+.0%})  model f=1/55 {mf:6.2f} ({mf/g-1:+.0%})")
print("== vdb Fig 5 H2 carrier, 0.5 Torr x=0.1 saturated (data 13.62,13.74,13.74), N2 data 14.24-14.59 ==")
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
for q in (500.,1000.):
    for ff in (1.0,f):
        prm=replace(c.BASE,AH=c.BASE.AH*ff)
        pt=0.5*101325/760
        r=c.simulate_multi(temperature_K=898.15,pressure_Pa=pt,feed_sccm={"SiH4":0.1*q,"H2":0.9*q},geometry=c.geom(0.0),flow_reference=c.FLOW,params=prm,nz=24,nr=8)
        print(f"Q {q:.0f} f={ff:.4f}: H2 first wafer {r.wafer_growth_m_s[0]*c.NM:.2f}")
print("== Weerts cofeed R(0.5)/R(1.25) surface-only at 912 K ==")
T=912.0
for ptot,psi in ((25.,25*2.6/6.3),(50.,50*2.6/6.3)):
    for ff in (1.0,f):
        prm=replace(c.BASE,AH=c.BASE.AH*ff)
        out=[]
        for rho in (0.5,1.25):
            C=np.array([psi,0,0,0,0,rho*psi])/(8.314462618*T)
            out.append(gk.surface_rates(T,C,prm).si_growth)
        print(f"ptot {ptot} f={ff:.4f}: factor R(0.5)/R(1.25) = {out[0]/out[1]:.3f}")

"""H2 억제 형태 진단 (소진 자료, 검증 아님): 비율형(엔진식) 대 경쟁 흡착형.

R = G(H2 존재) / G(H2 없음), 625 °C 자료만(Claassen 1982 그림 5·6, Holleman 1993 그림 5·7).
형태: rho  R = 1/(1 + K p_H2/p_SiH4)           (현재 엔진이 내포한 비율형)
      pH   R = 1/(1 + c p_H2)                   (SiH4 와 무관)
      comp R = 1/(1 + c p_H2/(1 + b p_SiH4))    (경쟁 흡착, Wilke 식과 같은 분모 구조)
보정과 평가가 같은 점이라 검증이 아니다. 출처 한 곳으로 맞춰 다른 곳을 예측하는 점검을 함께 낸다.
"""
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]


def L(n):
    return yaml.safe_load(open(ROOT / 'data' / 'datasets' / f'{n}.yaml'))['dataset']['rows']

# Claassen fig6
pts=[]  # (source, pS, pH2, R)
f6=L('claassen1982_fig6'); g0=f6[0][2]
for _,X,G in f6[1:]:
    pts.append(('claassen_fig6',0.41,X*70.0-0.41*X,G/g0))
# Claassen fig5: ratio H2/N2 (N2 baseline log-log interpolation)
n2=np.array([(r[1],r[2]) for r in L('claassen1982_fig5_n2')])
for _,pS,G in L('claassen1982_fig5_h2'):
    if pS<n2[0,0] or pS>n2[-1,0]: continue
    base=np.exp(np.interp(np.log(pS),np.log(n2[:,0]),np.log(n2[:,1])))
    pts.append(('claassen_fig5',pS,70.0-pS,G/base))
# Holleman fig5 region1 at 5 Pa (N2 baseline interp) and fig7 625C
h5=L('holleman1993_fig5_region1')
b=np.array([(r[0],r[2]) for r in h5 if r[1]==0 and r[0]>=4.3 and r[0]<=5.4]); b=b[np.argsort(b[:,0])]
r0=np.interp(5.0,[4.3,5.4],[7.37,8.04])
pts.append(('holleman_fig5',5.0,100.0,4.03/r0))
for T,pH,d in L('holleman1993_fig7'):
    if T==625: pts.append(('holleman_fig7',5.0,pH,1.0/(1.0+d*r0)))
P=np.array([[p[1],p[2],p[3]] for p in pts]); src=[p[0] for p in pts]
def model(th,pS,pH,form):
    if form=='rho': return 1/(1+th[0]*pH/pS)
    if form=='pH': return 1/(1+th[0]*pH)
    return 1/(1+th[0]*pH/(1+th[1]*pS))


def fit(idx, form, th0):
    f = lambda th: np.log(model(th, P[idx, 0], P[idx, 1], form)) - np.log(P[idx, 2])
    r = least_squares(f, th0, bounds=(1e-9, 1e3))
    return r


def report(idx_fit, idx_eval, form, th0):
    r = fit(idx_fit, form, th0)
    pred = model(r.x, P[idx_eval, 0], P[idx_eval, 1], form)
    err = pred / P[idx_eval, 2] - 1
    return {'params': [float(x) for x in r.x], 'n_fit': int(len(idx_fit)), 'n_eval': int(len(idx_eval)),
            'max_abs_err': float(np.max(np.abs(err))), 'median_signed_err': float(np.median(err))}


S = np.array(src)
allidx = np.arange(len(P))
forms = (('rho', [0.01]), ('pH', [0.01]), ('comp', [0.02, 0.3]))
out = {'n_points': len(P), 'all_points': {}, 'claassen_fit_holleman_pred': {}, 'holleman_fit_claassen_pred': {}}
for form, th0 in forms:
    rep = report(allidx, allidx, form, th0)
    rep['per_source_max_abs_err'] = {}
    r = fit(allidx, form, th0)
    err = model(r.x, P[:, 0], P[:, 1], form) / P[:, 2] - 1
    for s_ in sorted(set(src)):
        rep['per_source_max_abs_err'][s_] = float(np.max(np.abs(err[S == s_])))
    out['all_points'][form] = rep
    cl = np.where(np.char.startswith(S, 'claassen'))[0]
    ho = np.where(np.char.startswith(S, 'holleman'))[0]
    out['claassen_fit_holleman_pred'][form] = report(cl, ho, form, th0)
    out['holleman_fit_claassen_pred'][form] = report(ho, cl, form, th0)
out['points'] = [{'source': p[0], 'p_sih4_Pa': float(p[1]), 'p_h2_Pa': float(p[2]), 'R': float(p[3])} for p in pts]
b_over_c = out['all_points']['comp']['params'][1] / out['all_points']['comp']['params'][0]
out['comp_b_over_c'] = float(b_over_c)
# Duverneuil 1992 식(Wilke 외 1986 식 인용) 분모의 898 K 계수 비: b_W/a_W (압력 단위가 같아 비는 단위와 무관)
T = 898.15
out['wilke_b_over_a_898K'] = float(8.3e-6 * np.exp(18000 / T) / (4.9e-3 * np.exp(10000 / T)))
Path(ROOT / 'results' / 'phase2' / 'h2_competitive_form_diagnostic.json').write_text(
    json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
print(json.dumps({k: out[k] for k in ('all_points', 'claassen_fit_holleman_pred', 'holleman_fit_claassen_pred', 'comp_b_over_c', 'wilke_b_over_a_898K')}, ensure_ascii=False))

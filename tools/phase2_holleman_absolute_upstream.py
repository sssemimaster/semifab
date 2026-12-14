"""일관성 점검 (판정 아님): Holleman 1993 그림 9·10·11 의 절대 성장 속도를 입구 빈 관(0.318 m, 확산 모형)을 넣고/빼고 비교한다.

규칙: docs/phase2_preregistration_entrance_rule.md (원문이 입구 유효 면적 1200 cm² 를 적음), 사전 등록된 그림 9~11 판정 규칙의 모델 설정과 같다
(SiH4 3000 sccm + 캐리어를 총압 비율로 같은 비율, λ_N2 = λ_He = 0.3, 첫 웨이퍼 웨이퍼 면 평균). 격자만 (24, 8) (원문 사전 등록 문서에서 (40,12) 와 비 1.000~1.001 확인).
후보 6개에 똑같이 적용한다. 세 자료는 이미 판정에 쓴 자료라서 이 결과는 검증이 아니라 일관성 점검이다.
출력: results/phase2/holleman_absolute_upstream.json
"""
import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
REF = FlowReference.weerts_eq69()
spec = importlib.util.spec_from_file_location("ue", ROOT / "tools/phase2_upstream_entrance_check.py")
ue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ue)
L_UP = ue.L_ENTRANCE
CANDIDATES = {
    "기본": gk.weerts_full(), "Claassen": gk.weerts_full_kh_claassen(), "중심": gk.weerts_full_kh_center(),
    "C1": gk.weerts_full_c1_thermo(), "V1": gk.weerts_full_vacancy_free(),
    "V2": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True),
}
DATASETS = {"fig9": None, "fig10": "N2", "fig11": "He"}
FLOW = 3000.0


def first_wafer(prm, p_sih4, p_tot, spacing, carrier, L):
    feed = {"SiH4": FLOW}
    if p_tot > p_sih4 * 1.0001:
        feed[carrier or "N2"] = FLOW * (p_tot - p_sih4) / p_sih4
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p_tot, feed_sccm=feed, geometry=hl.geometry(int(spacing)), flow_reference=REF,
                       params=prm, nz=24, nr=8, lambda_n2=0.3, lambda_he=0.3, upstream_length_m=L)
    return float(r.wafer_growth_m_s[0]) * 6e10


def main():
    out = {"L_up_m": L_UP, "datasets": {}}
    for ds_name, carrier in DATASETS.items():
        ds = yaml.safe_load(open(ROOT / f"data/datasets/holleman1993_{ds_name}.yaml"))["dataset"]
        rows = ds["rows"]
        entries = []
        cache = {}
        for p_s, p_t, sp, _av, g in rows:
            key = (p_s, p_t, sp)
            if key not in cache:
                cache[key] = {name: {"without": first_wafer(prm, p_s, p_t, sp, carrier, 0.0), "with": first_wafer(prm, p_s, p_t, sp, carrier, L_UP)}
                              for name, prm in CANDIDATES.items()}
            entries.append(dict(p_sih4=p_s, p_total=p_t, spacing_mm=sp, measured=g, model=cache[key],
                                in_rule_A=bool(p_s <= 35.0 and p_t <= 133.3)))
        out["datasets"][ds_name] = entries
        print(ds_name, len(entries), "행 완료", flush=True)
    (ROOT / "results/phase2/holleman_absolute_upstream.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for ds_name, entries in out["datasets"].items():
        for name in CANDIDATES:
            for tag in ("without", "with"):
                rel = np.array([e["model"][name][tag] / e["measured"] - 1 for e in entries])
                print(f"{ds_name:6s} {name:8s} {tag:8s} ±15 % 안 {int((np.abs(rel) <= 0.15).sum())}/{len(rel)}  평균 {rel.mean():+.2f}  중앙 {np.median(rel):+.2f}")


if __name__ == "__main__":
    main()

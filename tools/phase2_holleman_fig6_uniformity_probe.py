"""조사 (판정 아님): Holleman 1993 그림 6(웨이퍼 가장자리 1 mm 와 중심의 성장 속도 비, 총압 133 Pa, 625 °C)의 비도핑 점을 읽고,
엔진(기본·V1·V2)이 만드는 가장자리/중심 비와 비교해 틈 밖 수송(중간체 탈출)이 맞는 정도인지 본다. 그림 6 은 이전에 판정·보정에 쓴 적이 없다.
이 비교도 원인 조사이고 판정이 아니며, 웨이퍼 간격(그림 5 와 같은 10 mm 로 가정)·웨이퍼 위치는 원문에 없어 값을 훑는다.
그림 읽기(400 dpi, 축 눈금 보정, 읽기 오차 ±0.05 비·±3 % 압력): 비도핑 △ 는 SiH4 분압 1~25 Pa 에서 1.0, 약 50 Pa 에서 1.47, 약 131 Pa(순수 실란, 총압 133 Pa)에서 3.98.
엔진의 가장자리 값은 r = Rw 면 값이라 '1 mm 안쪽' 과 다르다(가장자리 쪽 기울기가 크면 엔진 비가 약간 크게 나옴).
출력: results/phase2/holleman1993_fig6_uniformity_probe.json   실행: PYTHONPATH=src python3 tools/phase2_holleman_fig6_uniformity_probe.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
REF = FlowReference.weerts_eq69()
PTOT = 133.0
DATA = {25.0: 1.0, 49.4: 1.47, 131.0: 3.98}
VARIANTS = {"기본": gk.weerts_full(), "V1": gk.weerts_full_vacancy_free(), "V2": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True)}


def main():
    out = {}
    for name, prm in VARIANTS.items():
        for sp in (10, 15):
            row = {}
            for p in DATA:
                feed = {"SiH4": 3000.0}
                if p < PTOT - 1.0:
                    feed["N2"] = 3000.0 * (PTOT - p) / p
                r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=PTOT, feed_sccm=feed, geometry=hl.geometry(sp), flow_reference=REF, params=prm, nz=24, nr=8, lambda_n2=0.3)
                mid = len(r.center_growth_cells_m_s) // 2
                row[p] = dict(ratio_first=float(r.edge_growth_cells_m_s[0] / r.center_growth_cells_m_s[0]),
                              ratio_mid=float(r.edge_growth_cells_m_s[mid] / r.center_growth_cells_m_s[mid]),
                              center_nm_min=float(r.center_growth_cells_m_s[mid]) * 6e10)
            out[f"{name} {sp}mm"] = row
            print(name, sp, {p: (round(v["ratio_first"], 2), round(v["ratio_mid"], 2)) for p, v in row.items()}, flush=True)
    res = dict(data_ratio=DATA, engine=out, note="비도핑 △ 읽기. 간격 10 mm 는 가정. 판정 아님. [미규명 가설]")
    (ROOT / "results/phase2/holleman1993_fig6_uniformity_probe.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

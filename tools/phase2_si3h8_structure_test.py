"""조사 (판정 아님): 엔진에 부착 확률 1 인 Si3H8 을 7번째 반응 종으로 더한 복사본(`semifab.si3h8_extension`)이
(a) Holleman 그림 6 의 가장자리/중심 비(자료 1.47 @49 Pa, 3.98 @131 Pa; 총압 133 Pa, 625 °C, 간격 10 mm 가정)와
(b) 그림 9 의 간격 초과분 G15−G5 @103 Pa (자료 ≈21 nm/min, 소진된 자료)를 만드는지 본다.
기본 엔진·후보 파라미터·splits 는 바꾸지 않았다. 감도: γ 0/1, Si3H8 정·역 속도 배율 1/10(평형 유지). 판정 아님. [미규명 가설]
출력: results/phase2/si3h8_structure_test.json   실행: PYTHONPATH=src python3 tools/phase2_si3h8_structure_test.py
"""
import json
from dataclasses import replace
from pathlib import Path

from semifab import gas_kinetics as gk, holleman1993 as hl
from semifab import si3h8_extension as x
from semifab.reactor1d import FlowReference

REF = FlowReference.weerts_eq69()
ROOT = Path(__file__).resolve().parents[1]
PTOT = 133.0
VARIANTS = {"기본": gk.weerts_full(), "V1": gk.weerts_full_vacancy_free()}


def main():
    out = {"fig6": {}, "gap": {}}
    for name, prm in VARIANTS.items():
        for gamma, scale in ((0.0, 1.0), (1.0, 1.0), (1.0, 10.0)):
            key = f"{name} γ={gamma:g} 배율={scale:g}"
            f6 = {}
            for sp in (10, 15):
                for p in (49.4, 131.0):
                    n2 = 3000.0 * (PTOT - p) / p if p < PTOT - 1.0 else 0.0
                    r = x.simulate_si3(temperature_K=hl.T_K, pressure_Pa=PTOT, sih4_sccm=3000.0, n2_sccm=n2, geometry=hl.geometry(sp), flow_reference=REF,
                                       gamma=gamma, params=prm, rate_scale=scale)
                    f6[f"{sp}mm {p}Pa"] = dict(ratio=r["ratio"], first=r["wafer_first"], x_si3h8_center=r["x_si3h8_center"])
            g = {}
            for sp in (5, 15):
                r = x.simulate_si3(temperature_K=hl.T_K, pressure_Pa=103.3, sih4_sccm=3000.0, geometry=hl.geometry(sp), flow_reference=REF, gamma=gamma, params=prm, rate_scale=scale)
                g[sp] = r["wafer_first"]
            out["fig6"][key] = f6
            out["gap"][key] = dict(G5=g[5], G15=g[15], diff=g[15] - g[5])
            print(key, {k: round(v["ratio"], 3) for k, v in f6.items()}, "G15-G5", round(g[15] - g[5], 2), flush=True)
    out["data"] = dict(fig6_ratio={"49.4": 1.47, "131": 3.98}, gap_nm_min=21.0)
    out["note"] = "탐색용 복사본. Si3H8 LJ 는 추정, 표면 γ=1 은 Holleman 가정. 판정 아님. [미규명 가설]"
    (ROOT / "results/phase2/si3h8_structure_test.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

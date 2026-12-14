"""조사 (판정 아님): Si3H8 복사본(`si3h8_extension`)에서 환형 구역(관벽)의 Si3H8 부착 확률 배율 f 를 0·0.01·0.1·1 로 바꿔
가장자리/중심 비(그림 6)와 간격 초과분(그림 9)이 어떻게 달라지는지 본다. f=1 이 앞 시험과 같은 설정이다.
f 는 맞추기용 자유 매개변수가 아니라 '무엇이 가장자리 강화를 막는가' 를 찾는 민감도 진단이며, f<1 의 물리 근거는 아직 없다 [미규명 가설].
출력: results/phase2/si3h8_wall_scan.json   실행: PYTHONPATH=src python3 tools/phase2_si3h8_wall_scan.py
"""
import json
from pathlib import Path

from semifab import gas_kinetics as gk, holleman1993 as hl
from semifab import si3h8_extension as x
from semifab.reactor1d import FlowReference

REF = FlowReference.weerts_eq69()
ROOT = Path(__file__).resolve().parents[1]
PTOT = 133.0
VARIANTS = {"기본": gk.weerts_full(), "V1": gk.weerts_full_vacancy_free()}


def main():
    out = {}
    for name, prm in VARIANTS.items():
        for f in (1.0, 0.1, 0.01, 0.0):
            row = {}
            for p in (49.4, 131.0):
                n2 = 3000.0 * (PTOT - p) / p if p < PTOT - 1.0 else 0.0
                r = x.simulate_si3(temperature_K=hl.T_K, pressure_Pa=PTOT, sih4_sccm=3000.0, n2_sccm=n2, geometry=hl.geometry(10), flow_reference=REF, gamma=1.0, params=prm, wall_si3h8=f)
                row[f"ratio_{p:g}"] = r["ratio"]
                row[f"x_ann_{p:g}"] = r["x_si3h8_annulus"]
            g = {}
            for sp in (5, 15):
                r = x.simulate_si3(temperature_K=hl.T_K, pressure_Pa=103.3, sih4_sccm=3000.0, geometry=hl.geometry(sp), flow_reference=REF, gamma=1.0, params=prm, wall_si3h8=f)
                g[sp] = r["wafer_first"]
            row.update(G5=g[5], G15=g[15], diff=g[15] - g[5])
            out[f"{name} f={f:g}"] = row
            print(name, f, {k: round(v, 3) for k, v in row.items() if k.startswith(("ratio", "diff"))}, flush=True)
    out["data"] = dict(ratio_49=1.47, ratio_131=3.98, gap_nm_min=21.0)
    (ROOT / "results/phase2/si3h8_wall_scan.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

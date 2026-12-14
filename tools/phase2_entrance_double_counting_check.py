"""정정용 점검 (판정 아님): 엔진의 Danckwerts 입구 단계가 이미 상류 빈 관 효과를 포함하는지 확인한다.

Weerts 1996 CES 그림 4: 예열부를 명시한 2차원 모델과 예열부 없이 Danckwerts 경계를 쓴 1차원 모델이 웨이퍼부 입구까지 같은 실란 몰분율을 준다.
여기서는 각 후보에 대해 (a) 엔진의 Danckwerts 단계 뒤 입구 실란 몰분율과 (b) 빈 관(플러그 흐름) 0.32 m 뒤 실란 몰분율을 비교한다.
(a) 가 (b) 이하이면 빈 관을 엔진 앞에 따로 붙이는 것은 같은 효과를 두 번 세는 것이다.
출력: results/phase2/entrance_double_counting_check.json
"""
import importlib.util
import json
from pathlib import Path

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ec = load("ec", "tools/phase2_tempress_entrance_consistency.py")
    ue = load("ue", "tools/phase2_upstream_entrance_check.py")
    out = {"tempress": {}, "holleman": {}}
    for name, prm in ec.CANDIDATES.items():
        out["tempress"][name] = {}
        for T, p in ec.CONDITIONS:
            r = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": 90.0}, geometry=ec.GEOM, flow_reference=ec.REF, params=prm, nz=24, nr=8)
            F = ec.upstream(prm, T, p, 0.32)
            out["tempress"][name][f"T{T:.0f}_P{p:.0f}"] = dict(danckwerts_y_sih4=float(r.y_inlet[0]), plug_y_sih4=float(F[0] / F.sum()))
    for name, prm in ue.VARIANTS.items():
        r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=103.3, feed_sccm={"SiH4": 3000.0}, geometry=hl.geometry(10), flow_reference=ue.REF, params=prm, nz=24, nr=8)
        F = ue.upstream(prm, 103.3, 3000.0, ue.L_ENTRANCE)
        out["holleman"][name] = dict(danckwerts_y_sih4=float(r.y_inlet[0]), plug_y_sih4=float(F[0] / F.sum()))
    (ROOT / "results/phase2/entrance_double_counting_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

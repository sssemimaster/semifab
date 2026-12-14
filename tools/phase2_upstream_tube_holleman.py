"""조사 (판정 아님): Holleman 1993 의 첫 웨이퍼 앞 가열된 빈 관(원문 입구 유효 면적 1200 cm² → 0.318 m)을
엔진 영역을 상류로 늘려(같은 축 방향 확산 모형, semifab.upstream_extension) 푼 결과.
앞서 플러그 흐름 앞붙이기(tools/phase2_upstream_entrance_check.py)는 상류 확산을 무시한 근사였다. 이 도구는 그것을 대체한다.
자료(그림 6·9)는 이미 소진, 후보 V1·V2 는 소진 자료로 개발된 것이라 이 결과는 일관성 점검이다.
출력: results/phase2/upstream_tube_holleman.json
"""
import importlib.util
import json
from pathlib import Path

from semifab import holleman1993 as hl
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ue", ROOT / "tools/phase2_upstream_entrance_check.py")
ue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ue)
L_UP = ue.L_ENTRANCE


def run(prm, p, flow, L, spacing, n2=0.0):
    feed = {"SiH4": flow}
    if n2 > 0:
        feed["N2"] = n2
    return simulate_multi(temperature_K=hl.T_K, pressure_Pa=p, feed_sccm=feed, geometry=hl.geometry(spacing), flow_reference=ue.REF,
                          params=prm, nz=24, nr=8, lambda_n2=0.3, upstream_length_m=L)


def main():
    out = {"L_up_m": L_UP, "data": dict(gap_nm_min=21.0, ratio_131=3.98, ratio_49=1.47)}
    for name, prm in ue.VARIANTS.items():
        for flow in (3000.0, 10000.0):
            for L in (0.0, L_UP):
                g = {sp: float(run(prm, 103.3, flow, L, sp).wafer_growth_m_s[0]) * 6e10 for sp in (5, 15)}
                r131 = run(prm, 131.0, flow, L, 10)
                n2 = flow * (133.0 - 49.4) / 49.4
                r49 = run(prm, 133.0, flow, L, 10, n2)
                key = f"{name} {flow:g}sccm L={L:.2f}"
                out[key] = dict(G5=g[5], G15=g[15], diff=g[15] - g[5],
                                ratio_131=float(r131.edge_growth_cells_m_s[0] / r131.center_growth_cells_m_s[0]),
                                ratio_49=float(r49.edge_growth_cells_m_s[0] / r49.center_growth_cells_m_s[0]),
                                si_err=float(max(r131.si_balance_rel_error, r49.si_balance_rel_error)))
                print(key, {k: round(v, 3) for k, v in out[key].items()}, flush=True)
    (ROOT / "results/phase2/upstream_tube_holleman.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

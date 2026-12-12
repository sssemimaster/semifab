"""조사(진단) 전용: Weerts TEMPRESS 실측(spent_validation)과 모델의 온도 의존성 차이를 정량화한다.

모델 값·매개변수는 바꾸지 않는다. 이 결과는 어떤 모델의 검증 근거로도 쓰지 않는다.
출력: results/phase2/investigation_weerts1996.json
"""
import json
from pathlib import Path
import numpy as np
import yaml
from scipy.optimize import brentq
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618
G, W = TubeGeometry.weerts_tempress(), FlowReference.weerts_eq69()


def model_at(T, p, z):
    r = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": 90}, geometry=G, flow_reference=W, nz=30, nr=12)
    return np.interp(z, 0.32 + r.wafer_z_m, r.wafer_growth_m_s * 1e9), r.wafer_growth_m_s.mean() * 1e9


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/weerts1996_fig2.yaml"))["dataset"]
    out = {"cases": {}}
    for T, p in [(850, 50), (900, 50), (950, 50), (900, 25)]:
        rows = [(z, g) for t, pp, z, g in ds["rows"] if t == T and pp == p]
        z = np.array([a for a, _ in rows]); meas = np.array([b for _, b in rows])
        m, mean_full = model_at(T, p, z)
        ratio = float(meas.mean() / m.mean())

        def f(dT):
            return model_at(T + dT, p, z)[0].mean() - meas.mean()
        dT = brentq(f, -15, 45, xtol=0.05)
        out["cases"][f"T{T}_P{p}"] = dict(n=len(rows), meas_mean_nm_s=float(meas.mean()), model_mean_at_z_nm_s=float(m.mean()),
                                          model_wafer_mean_nm_s=float(mean_full), ratio_meas_over_model=ratio, implied_dT_K=float(dT))
    c = out["cases"]
    def ea(a, b, key):
        (T1, T2) = a, b
        g = lambda k, T: np.log(c[f"T{T}_P50"][k])
        return float(-R * (g(key, T2) - g(key, T1)) / (1 / T2 - 1 / T1) / 1000)
    out["apparent_Ea_kJ_mol"] = {
        "850-900": dict(measured=ea(850, 900, "meas_mean_nm_s"), model_at_same_z=ea(850, 900, "model_mean_at_z_nm_s")),
        "900-950": dict(measured=ea(900, 950, "meas_mean_nm_s"), model_at_same_z=ea(900, 950, "model_mean_at_z_nm_s")),
        "850-950": dict(measured=ea(850, 950, "meas_mean_nm_s"), model_at_same_z=ea(850, 950, "model_mean_at_z_nm_s")),
    }
    out["note"] = ("z 위치 집합이 온도마다 약간 달라 같은 z 에서 모델을 읽은 값과 비교한다. dT 는 모델 평균이 실측 평균과 같아지는 "
                   "온도 이동량(진단). 보정값이 아니다.")
    (ROOT / "results/phase2/investigation_weerts1996.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

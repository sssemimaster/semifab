"""Sachs 1992 소진 자료로 +38 % 과대 예측의 위치를 가르는 진단 (판정 아님, 모델 변경 없음).

질문: 엔진이 계산한 기체 조성(고갈, H2 축적)에 Sachs 자신의 속도식(식 1, 상수는 이 자료에 맞춘 값)을 넣으면 실측이 나오는가?
 - 나오면 → 엔진의 이송·조성은 이 자료와 크게 어긋나지 않고, 차이는 표면 속도식(Weerts 식) 수준에 있다.
 - 안 나오면 → 조성(고갈 정도, 주입 해석, 온도, 유량 기준)에서도 어긋난다.
Sachs 식은 이 자료에 맞춘 값이라 모델 검증이 아니다. 판정 규칙과 무관하며 어떤 값도 보정에 쓰지 않는다.
출력: results/phase2/sachs1992_rate_decomposition.json   실행: PYTHONPATH=src:tools python3 tools/phase2_sachs_rate_decomposition.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import yaml

import phase2_predict_sachs1992 as P
from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
JUDGED = [26, 35, 45, 55, 65, 75, 85, 95, 105, 115, 124]
ISI, IH2 = 0, 5
ATM = 101325.0
SI_MOLAR_VOLUME_M3 = 12.06e-6  # 2.33 g/cm3, 28.09 g/mol → 12.05 cm3/mol (엔진의 rho_si·m_si 와 같은 값 사용 가능, 여기선 표준값)
SCCM_MOL_S = 101325.0 / (8.314462618 * 273.15) * 1e-6 / 60.0
# Sachs 식 (1)(2): k1 = 1.202e10 exp(-18500/T) mol/m2/s/atm, Ks = 0.386e5 /atm, Kh = 1.904e4 /atm^0.5 (본문 IV-A, 9개 실험 맞춤값)
SACHS = dict(k0=1.202e10, E=18500.0, Ks=0.386e5, Kh=1.904e4)


def sachs_rate_A_min(x_sih4, p_tot_atm, T):
    k1 = SACHS["k0"] * np.exp(-SACHS["E"] / T)
    r = k1 * x_sih4 * p_tot_atm / (1.0 + SACHS["Ks"] * x_sih4 * p_tot_atm + SACHS["Kh"] * np.sqrt(p_tot_atm * (1.0 - x_sih4)))
    return r * SI_MOLAR_VOLUME_M3 * 1e10 * 60.0  # m/s → Å/min


def run(run_name, cand="base", params=None):
    cfg = P.RUNS[run_name]
    geom = TubeGeometry(tube_radius_m=P.LINER_ID_M / 2.0, wafer_radius_m=P.WAFER_R_M, wafer_pitch_m=P.PITCH_NOMINAL_M,
                        n_wafers=P.N_WAFERS, boat_area_ratio=0.0)
    L = geom.wafer_section_length_m
    first = P.TUBE_CENTER_M - L / 2.0
    q_exh = P.Q_TOTAL_SCCM - cfg["q_load"] - cfg["q_center"]
    inj = ((P.TUBE_CENTER_M - first, {"SiH4": cfg["q_center"]}), (P.TUBE_CENTER_M + cfg["x_exh_cm"] / 100.0 - first, {"SiH4": q_exh}))
    r = simulate_multi(temperature_K=P.T_K, pressure_Pa=cfg["P_mtorr"] / 1000.0 * P.TORR_PA, feed_sccm={"SiH4": cfg["q_load"]},
                       geometry=geom, flow_reference=FlowReference.from_conditions(273.15, 101325.0), params=(params if params is not None else P.CANDIDATES[cand]()),
                       nz=P.GRID[0], nr=P.GRID[1], injectors=inj)
    return r, cfg


def scaled(p, which, s):
    from dataclasses import replace
    if which == "A13":
        return replace(p, A13=p.A13 * s)
    if which == "surface_all":  # 표면 속도 상수 전부(직접 경로 k13 과 표면 단계 k5~k9)
        return replace(p, A13=p.A13 * s, k5=p.k5 * s, k6=p.k6 * s, k7=p.k7 * s, k8=p.k8 * s, k9=p.k9 * s)
    raise ValueError(which)


def scale_to_match(name, which, meas_mean):
    """진단: 면 평균 성장 속도의 판정 구간(웨이퍼 26–124) 평균이 실측 평균과 같아지는 일률 배율(이분법). 보정이 아니라 크기 가늠용."""
    lo, hi = 0.05, 1.5
    base = P.CANDIDATES["base"]()
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        r, _c = run(name, params=scaled(base, which, mid))
        pitch = P.PITCH_NOMINAL_M
        g = np.interp([(w - 1) * pitch for w in JUDGED], r.z_cells_m, r.growth_cells_m_s) * 1e10 * 60.0
        if g.mean() > meas_mean:
            hi = mid
        else:
            lo = mid
    s = 0.5 * (lo + hi)
    r, _c = run(name, params=scaled(base, which, s))
    g = np.interp([(w - 1) * pitch for w in JUDGED], r.z_cells_m, r.growth_cells_m_s) * 1e10 * 60.0
    return s, g, r


def main():
    d = yaml.safe_load((ROOT / "data" / "datasets" / "sachs1992_figs4_7.yaml").read_text(encoding="utf-8"))["dataset"]
    names = {4: "fig4_optimum", 5: "fig5_exp1", 6: "fig6_exp2", 7: "fig7_exp6"}
    meas = {}
    for fig, w, v in d["rows"]:
        meas[(names[int(fig)], int(w))] = float(v)
    out = {}
    for name in names.values():
        r, cfg = run(name)
        pitch = P.PITCH_NOMINAL_M
        zc = r.z_cells_m
        zw = np.array([(w - 1) * pitch for w in JUDGED])
        ya = np.array([np.interp(zw, zc, r.y_annulus[:, k]) for k in range(r.y_annulus.shape[1])]).T  # (n, NS)
        yi = r.y_interwafer.mean(axis=1)  # 웨이퍼 사이 반경 평균 (nz, NS)
        yw = np.array([np.interp(zw, zc, yi[:, k]) for k in range(yi.shape[1])]).T
        eng = np.interp(zw, zc, r.growth_cells_m_s) * 1e10 * 60.0
        p_atm = r.pressure_Pa / ATM
        res = {}
        for lab, y in (("annulus", ya), ("interwafer_mean", yw)):
            x = y[:, ISI] / (y[:, ISI] + y[:, IH2])
            sr = sachs_rate_A_min(x, p_atm, P.T_K)
            m = np.array([meas[(name, w)] for w in JUDGED])
            res[lab] = dict(x_sih4=[round(float(v), 4) for v in x], sachs_law_A_min=[round(float(v), 1) for v in sr],
                            sachs_over_meas_mean=round(float(np.mean(sr / m)), 3), sachs_over_meas_range=[round(float(np.min(sr / m)), 3), round(float(np.max(sr / m)), 3)])
        m = np.array([meas[(name, w)] for w in JUDGED])
        # 엔진 총 Si 소비(wafer 표면 + 벽) 대비 공급, 실측 성장 속도만으로 얻는 웨이퍼 표면 소비의 하한
        feed = P.Q_TOTAL_SCCM * SCCM_MOL_S
        face_area = P.N_WAFERS * 2.0 * np.pi * P.WAFER_R_M**2
        meas_si_sccm = float(np.mean(m)) * 1e-10 / 60.0 / SI_MOLAR_VOLUME_M3 * face_area / SCCM_MOL_S
        eng_si_sccm = float(np.mean(eng)) * 1e-10 / 60.0 / SI_MOLAR_VOLUME_M3 * face_area / SCCM_MOL_S
        # 엔진의 SiH4 환원: 출구 플럭스
        out_si = float(r.outlet_flux[ISI] * r.geometry.annulus_area_m2 / SCCM_MOL_S)
        res.update(dict(engine_growth_A_min=[round(float(v), 1) for v in eng], meas_A_min=[float(v) for v in m],
                        wafer_si_consumption_sccm_from_data=round(meas_si_sccm, 1), wafer_si_consumption_sccm_engine=round(eng_si_sccm, 1),
                        feed_sccm=P.Q_TOTAL_SCCM, engine_si_balance=r.si_balance_rel_error,
                        engine_outlet_SiH4_sccm=round(out_si, 1), engine_y_inlet_SiH4=round(float(r.y_inlet[ISI]), 4)))
        sc = {}
        for which in ("A13", "surface_all"):
            sfac, g, r2 = scale_to_match(name, which, float(np.mean(m)))
            e = (g - m) / m
            fa = np.array([np.interp(zw, r2.z_cells_m, r2.y_annulus[:, k]) for k in (ISI, IH2)]).T
            sc[which] = dict(scale=round(float(sfac), 4), shape_rel_err_max_abs=round(float(np.max(np.abs(e))), 3),
                             shape_rel_err_first_last=[round(float(e[0]), 3), round(float(e[-1]), 3)],
                             x_sih4_mean=round(float(np.mean(fa[:, 0] / (fa[:, 0] + fa[:, 1]))), 3),
                             outlet_SiH4_sccm=round(float(r2.outlet_flux[ISI] * r2.geometry.annulus_area_m2 / SCCM_MOL_S), 1))
        res["scale_to_match_mean_diagnostic"] = sc
        print("   배율(평균 맞춤, 진단):", sc)
        out[name] = res
        print(name, "x_SiH4(annulus) 26→124:", res["annulus"]["x_sih4"][0], "→", res["annulus"]["x_sih4"][-1],
              "| Sachs식/실측 평균", res["annulus"]["sachs_over_meas_mean"], res["annulus"]["sachs_over_meas_range"],
              "(웨이퍼 평균 조성:", res["interwafer_mean"]["sachs_over_meas_mean"], ")",
              "| 웨이퍼 Si 소비 자료/엔진 sccm", res["wafer_si_consumption_sccm_from_data"], res["wafer_si_consumption_sccm_engine"],
              "| 엔진 출구 SiH4", res["engine_outlet_SiH4_sccm"])
    (ROOT / "results" / "phase2" / "sachs1992_rate_decomposition.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

"""MATLAB 독립 구현용 입력과 Python 기준 결과를 내보낸다.

    PYTHONPATH=src python3 tools/export_matlab_inputs.py

- matlab/inputs.json: 원시 상수만 담는다(Neufeld 계수, LJ 값, 원자량, 표 4.4 ΔS·ΔH, 형상, 유량 상수, 계산 조건).
  확산 계수·속도 상수·Pe 같은 유도량은 넣지 않는다. MATLAB 쪽이 처음부터 다시 계산해야 독립 확인이 된다.
- matlab/reference/python_reference.csv: 같은 조건의 Python 결과(semifab.reactor1d). 웨이퍼 사이 격자를 기본보다
  촘촘하게(800칸) 해 Python 쪽 이산화 오차를 비교 허용 오차보다 충분히 작게 한다.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from semifab import kinetics
from semifab.data import load_parameters
from semifab.interwafer import solve_interwafer
from semifab.reactor1d import NU_SIH4, FlowReference, TubeGeometry, simulate_lpcvd_poly
from semifab.transport import sih4_h2_diffusivity

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "matlab"

# 이름, T [K], p [Pa], SiH4 [sccm], H2 [sccm]. Weerts 표 6.2 조건 + H2 를 섞은 조건 하나(분모 1+(ν−1)y 와 θ 의 H2 항 확인용)
CASES = [
    ("T850_P50", 850.0, 50.0, 90.0, 0.0),
    ("T900_P50", 900.0, 50.0, 90.0, 0.0),
    ("T950_P50", 950.0, 50.0, 90.0, 0.0),
    ("T900_P25", 900.0, 25.0, 90.0, 0.0),
    ("T900_P40_H2", 900.0, 40.0, 90.0, 60.0),
]
N_CELLS_REF = 800


def raw_inputs() -> dict:
    p = {q.id: q for q in load_parameters()}
    v = lambda k: float(p[k].value)  # noqa: E731
    g = TubeGeometry.weerts_tempress()
    return {
        "_readme": "semifab MATLAB 교차 확인 입력. 원시 상수만 있다. 단위는 키 이름 끝에 적었다. tools/export_matlab_inputs.py 가 만든다.",
        "constants": {"R_J_molK": kinetics.R_GAS, "kB_J_K": kinetics.K_B, "h_Js": kinetics.H_PLANCK,
                      "NA_1_mol": 6.02214076e23},
        "neufeld_omega11": {k: v(f"neufeld1972_omega11_{k}") for k in "ABCDEFGH"},
        "lj": {"sih4_sigma_A": v("sih4_lj_sigma_svehla"), "sih4_eps_K": v("sih4_lj_epsilon_svehla"),
               "h2_sigma_A": v("h2_lj_sigma_svehla"), "h2_eps_K": v("h2_lj_epsilon_svehla")},
        "atomic_weight_g_mol": {"Si": v("si_atomic_weight_ciaaw"), "H": v("h_atomic_weight_ciaaw")},
        "six_step": {"dS1_J_molK": v("weerts1995_6step_dS1"), "dH1_kJ_mol": v("weerts1995_6step_dH1"),
                     "dS5_J_molK": v("weerts1995_6step_dS5"), "dH5_kJ_mol": v("weerts1995_6step_dH5"),
                     "dSH_J_molK": v("weerts1995_6step_dSH"), "dHH_kJ_mol": v("weerts1995_6step_dHH"),
                     "z": v("weerts1995_6step_z"), "site_density_mol_m2": v("weerts1995_site_density"),
                     "m_si_g_mol": v("weerts1995_si_molar_mass"), "rho_si_kg_m3": v("weerts1995_si_density")},
        "geometry": {"tube_radius_m": g.tube_radius_m, "wafer_radius_m": g.wafer_radius_m,
                     "wafer_pitch_m": g.wafer_pitch_m, "n_wafers": g.n_wafers, "boat_area_ratio": g.boat_area_ratio},
        "flow": {"weerts_eq69_constant_m3Pa_KsSccm": v("weerts1995_eq69_constant"),
                 "note": "몰 유량 [mol/s] = 상수 / R × sccm (Weerts 식 6.9)"},
        "nu_sih4": NU_SIH4,
        "cases": [{"name": n, "T_K": T, "p_Pa": P, "sih4_sccm": s, "h2_sccm": h} for n, T, P, s, h in CASES],
    }


def center_value(T, P, D, y_edge, rate, g):
    """r = 0 의 증착 속도. 유한 체적 셀 값에 y = a + b r² 를 맞춰 2차 외삽."""
    s = solve_interwafer(radius_m=g.wafer_radius_m, gap_m=g.wafer_pitch_m, total_concentration_mol_m3=P / (kinetics.R_GAS * T),
                         diffusivity_m2_s=D, y_edge=float(y_edge), rate=rate, nu_product=NU_SIH4, n_cells=N_CELLS_REF)
    y0 = (9.0 * s.y[0] - s.y[1]) / 8.0
    return float(rate(np.array([y0]))[0])


def python_reference() -> list[dict]:
    g = TubeGeometry.weerts_tempress()
    W = FlowReference.weerts_eq69()
    rows = []
    for name, T, P, s, h in CASES:
        r = simulate_lpcvd_poly(temperature_K=T, pressure_Pa=P, sih4_sccm=s, h2_sccm=h, geometry=g, flow_reference=W,
                                n_cells=N_CELLS_REF, n_table=33)
        prm = kinetics.weerts_six_step()
        k1, k5, kh = kinetics.rate_constants(T, prm)
        rate = kinetics.interwafer_rate_function(T, P, prm=prm)
        D = sih4_h2_diffusivity(T, P).value
        for i in range(g.n_wafers):
            ye = r.wafer_y_edge[i]
            r_edge = float(rate(np.array([ye]))[0])
            r_center = center_value(T, P, D, ye, rate, g)
            rows.append({
                "case": name, "wafer": i + 1, "z_m": r.wafer_z_m[i], "D_m2_s": D, "k1_m3_mol_s": k1, "k5_1_s": k5,
                "KH_m3_mol": kh, "peclet": r.peclet, "conversion": r.sih4_conversion, "y_edge": ye,
                "growth_m_s": r.wafer_growth_m_s[i],
                "nonuniformity_endpoints": abs(r_edge - r_center) / (r_edge + r_center),
            })
    return rows


COLUMNS = ["case", "wafer", "z_m", "D_m2_s", "k1_m3_mol_s", "k5_1_s", "KH_m3_mol", "peclet", "conversion", "y_edge",
           "growth_m_s", "nonuniformity_endpoints"]


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "reference").mkdir(exist_ok=True)
    (OUT / "inputs.json").write_text(json.dumps(raw_inputs(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(OUT / "reference" / "python_reference.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for row in python_reference():
            w.writerow({k: (repr(float(x)) if isinstance(x, (float, np.floating)) else x) for k, x in row.items()})


if __name__ == "__main__":
    main()

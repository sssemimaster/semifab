"""Badgwell 1993 모델 입력(src/semifab/badgwell.py)과 사전 등록 규칙 시험."""
from pathlib import Path

import numpy as np
import pytest

from semifab import badgwell as bw

ROOT = Path(__file__).resolve().parents[1]


def test_geometry_and_injectors():
    g = bw.geometry()
    assert g.tube_radius_m == pytest.approx(0.145) and g.n_wafers == 150 and g.wafer_pitch_m == pytest.approx(0.00479)
    assert bw.geometry("tube").tube_radius_m == pytest.approx(0.16)
    z1, z2 = bw.injector_positions_m()
    assert z1 == pytest.approx(1.14 - 0.744) and z2 == pytest.approx(1.36 - 0.744)
    assert bw.PRESSURE_PA == pytest.approx(24.0, rel=1e-4)


def test_wafer_temperatures_exclude_bad_tc():
    wt = bw.wafer_temperatures()
    assert len(wt.wafer_number) == 11 and wt.n_tc[wt.wafer_number == 148][0] == 8
    assert wt.mean_degC.max() < 615.0 and wt.mean_degC[wt.wafer_number == 76][0] == pytest.approx(612.7, abs=0.05)


def test_profile_values_from_registration():
    g = bw.geometry()
    T = bw.z_profile(g)(np.arange(150) * g.wafer_pitch_m)
    assert T.min() == pytest.approx(843.46, abs=0.05) and T.max() == pytest.approx(870.88, abs=0.05)
    assert np.count_nonzero(T >= 863.0) == 141  # 사전 등록 6절 표


def test_profile_outside_table_raises():
    with pytest.raises(ValueError):
        bw.wafer_temperatures().profile_K()(np.array([0.5]))


def test_prediction_code_does_not_read_growth_measurements():
    for path in (ROOT / "src" / "semifab" / "badgwell.py", ROOT / "src" / "semifab" / "uq_badgwell.py",
                 ROOT / "tools" / "phase2_predict_badgwell1993.py"):
        text = path.read_text(encoding="utf-8")
        assert "fig12" not in text and "fig13" not in text, path.name


# ------------------------------------------------------------ 고정 예측 (성장 속도 실측은 읽지 않음)
import csv
import json

PRED = ROOT / "results" / "phase2" / "badgwell1993_predictions.csv"
COARSE = ROOT / "results" / "phase2" / "badgwell1993_nominal_coarse.csv"


def test_prediction_file_shape_and_band():
    rows = list(csv.DictReader(open(PRED)))
    assert [int(r["wafer"]) for r in rows] == list(range(1, 151))
    nom = np.array([float(r["growth_nominal_nm_s"]) for r in rows])
    lo = np.array([float(r["growth_lo95_nm_s"]) for r in rows])
    hi = np.array([float(r["growth_hi95_nm_s"]) for r in rows])
    assert np.all(lo <= nom) and np.all(nom <= hi) and np.all(lo > 0)
    mid = slice(30, 120)
    assert np.all((hi[mid] - lo[mid]) / nom[mid] > 0.1)  # 온도 불확도 ±6.5 K ≈ ±15 %


def test_frozen_coarse_nominal_reproduces():
    from semifab import uq_badgwell

    frozen = np.array([float(r["growth_nominal_nm_s_grid30x8"]) for r in csv.DictReader(open(COARSE))])
    res = uq_badgwell.run_case(grid=(30, 8))
    assert np.allclose(res.wafer_growth_m_s * 1e9, frozen, rtol=1e-9, atol=0)


def test_frozen_verdict_numbers():
    """2026-12-12 판정 결과 (docs/phase2_preregistration_badgwell1993.md 8절). 결과 파일이 바뀌면 안 된다."""
    import json

    v = json.loads((ROOT / "results" / "phase2" / "badgwell1993_verdict.json").read_text())
    assert v["main_pass"] is False and v["n_within_tol"] == 28 and v["n_points"] == 30
    assert v["interior_points"]["n_within_tol"] == 27 and v["interior_points"]["band_overlap_fraction"] == 1.0
    assert v["edge_points"]["n_within_tol"] == 1


# ------------------------------------------------------------ 웨이퍼 안 온도 입력 (두 번째 사전 등록)
def test_radial_prediction_code_does_not_read_nonuniformity_values():
    for path in (ROOT / "src" / "semifab" / "uq_badgwell_radial.py", ROOT / "tools" / "phase2_predict_badgwell1993_radial.py"):
        text = path.read_text(encoding="utf-8")
        assert "thickness_nonuniformity" not in text, path.name
    assert "fig13" not in (ROOT / "src" / "semifab" / "badgwell.py").read_text(encoding="utf-8")


def test_radial_inputs_pass_through_table3_points():
    rt = bw.radial_temperatures()
    c, d35, d70 = rt.components()
    g = bw.geometry()
    t_ax, dt = bw.radial_inputs(g, shift_K=0.0, dT_scale=1.0)
    for i, w in enumerate(rt.wafer_number):
        z = (w - 1.0) * g.wafer_pitch_m
        assert float(t_ax(z)) == pytest.approx(c[i] + 273.15, abs=1e-9)
        assert float(dt(z, 0.035)) == pytest.approx(d35[i], abs=1e-9)
        assert float(dt(z, 0.070)) == pytest.approx(d70[i], abs=1e-9)
        assert float(dt(z, 0.0)) == 0.0


def test_radial_ring_assignment_and_bad_tc_excluded():
    assert sorted(bw.TC_RING_35MM + bw.TC_RING_70MM + (bw.TC_CENTER,)) == list(range(9))
    rt = bw.radial_temperatures()
    i148 = list(rt.wafer_number).index(148.0)
    assert np.isnan(rt.tc[i148, 2]) and np.count_nonzero(np.isnan(rt.tc)) == 1
    c, d35, d70 = rt.components()
    assert np.all(np.isfinite(d35)) and np.all(np.isfinite(d70))


RPRED = ROOT / "results" / "phase2" / "badgwell1993_radial_predictions.csv"
RMETA = ROOT / "results" / "phase2" / "badgwell1993_radial_predictions_meta.json"


def test_frozen_radial_prediction_is_consistent():
    rows = list(csv.DictReader(open(RPRED)))
    assert len(rows) == 30
    wn = np.array([float(r["wafer_number"]) for r in rows])
    assert wn[0] == pytest.approx(1.0) and np.all(np.diff(wn) > 0) and wn[-1] < 150.0
    n = np.array([float(r["N_model_pct"]) for r in rows])
    lo = np.array([float(r["N_lo95_pct"]) for r in rows])
    hi = np.array([float(r["N_hi95_pct"]) for r in rows])
    assert np.all(lo <= n) and np.all(n <= hi) and np.all(n > 0)
    sig = np.array([float(r["sigma_T_model_K"]) for r in rows])
    assert list(wn[sig >= 0.6]) == [1.0]  # 사전 등록 8절: M2 에 해당하는 웨이퍼는 하나뿐
    meta = json.loads(RMETA.read_text())
    assert meta["working_tree_dirty_src_or_data"] is False and meta["n_samples"] == 64
    assert meta["grid_nominal"] == [150, 16]


def test_frozen_radial_verdict():
    v = json.loads((ROOT / "results" / "phase2" / "badgwell1993_radial_verdict.json").read_text())
    assert v["overall_pass"] is False and v["M1"]["pass"] is False and v["M2"]["pass"] is False
    assert v["M1"]["spearman_rho"] == pytest.approx(-0.101, abs=0.001)
    assert v["M2"]["signal_wafers"] == [1.0] and v["M2"]["ratio_model_over_meas"][0] == pytest.approx(0.411, abs=0.001)
    assert v["noise_bin"]["ratio_quartiles_25_50_75"][1] == pytest.approx(3.0, abs=0.05)


# ------------------------------------------------------------ U.T. 반응기 입력 (네 번째 사전 등록)
def test_ut_code_does_not_read_growth_values_and_geometry():
    from semifab import ut1992
    for path in (ROOT / "src" / "semifab" / "ut1992.py", ROOT / "src" / "semifab" / "uq_ut1992.py",
                 ROOT / "tools" / "phase2_predict_ut1992.py"):
        text = path.read_text(encoding="utf-8")
        assert "growth_rate_mean" not in text and "growth_rate_min" not in text, path.name
    g = ut1992.geometry()
    assert g.n_wafers == 50 and g.tube_radius_m == pytest.approx(0.075) and g.wafer_radius_m == pytest.approx(0.050)
    assert g.wafer_section_length_m == pytest.approx(0.237, abs=0.001)  # 표 4 의 마지막 − 첫 웨이퍼
    assert ut1992.PRESSURE_PA == pytest.approx(42.93, abs=0.01)


def test_ut_temperature_profile_nominal_equals_table3_and_scale_acts_on_deviation():
    from semifab import ut1992
    g = ut1992.geometry()
    f1 = ut1992.z_profile(g)
    f2 = ut1992.z_profile(g, shape_scale=0.5)
    wt = bw.wafer_temperatures().profile_K(0.0)
    z = np.array([0.0, g.wafer_section_length_m / 2.0, g.wafer_section_length_m])
    assert np.allclose(f1(z), wt(np.array([1.0, 75.5, 150.0])))
    mid = float(f1(z[1]))
    assert float(f2(z[0])) == pytest.approx(mid + 0.5 * (float(f1(z[0])) - mid))


def test_frozen_ut_prediction_is_consistent():
    rows = list(csv.DictReader(open(ROOT / "results" / "phase2" / "ut1992_predictions.csv")))
    assert len(rows) == 16
    pos = np.array([float(r["boat_position"]) for r in rows])
    assert pos[0] == 0.0 and pos[-1] == 1.0 and np.all(np.diff(pos) > 0)
    nom = np.array([float(r["growth_nominal_A_min"]) for r in rows])
    lo = np.array([float(r["growth_lo95_A_min"]) for r in rows])
    hi = np.array([float(r["growth_hi95_A_min"]) for r in rows])
    assert np.all(lo <= nom) and np.all(nom <= hi) and np.all(nom > 0)
    meta = json.loads((ROOT / "results" / "phase2" / "ut1992_predictions_meta.json").read_text())
    assert meta["working_tree_dirty_src_or_data"] is False and meta["n_samples"] == 64 and meta["grid_nominal"] == [50, 16]


def test_frozen_ut_verdict():
    v = json.loads((ROOT / "results" / "phase2" / "ut1992_verdict.json").read_text())
    assert v["main_pass"] is False and v["interior_pass"] is True and v["band_overlap_pass"] is True
    assert v["n_within_tolerance"] == 14 and v["n_interior_within_tolerance"] == 12 and v["n_band_overlap"] == 16
    assert v["failed_positions"] == [0.0, 1.0]
    assert -0.10 < v["level_bias_model_mean_over_meas_minus_1"] < -0.09
    assert v["interpretation_row"].startswith("내부 통과, 끝만 실패")


def _ds(name):
    import yaml
    return yaml.safe_load(open(ROOT / "data" / "datasets" / f"{name}.yaml"))["dataset"]


def test_jes1992_tables_structure_and_design():
    t4, t5 = _ds("badgwell1992_jes_table4"), _ds("badgwell1992_jes_table5")
    assert [r[0] for r in t4["rows"]] == list(range(1, 29)) == [r[0] for r in t5["rows"]]
    assert [r[:5] for r in t4["rows"]] == [r[:5] for r in t5["rows"]]  # 두 표의 조건이 같다
    conds = {int(r[0]): tuple(r[1:5]) for r in t4["rows"]}
    centre = (615.0, 0.6, 230.0, 325.0)
    assert [k for k, v in conds.items() if v == centre] == [1, 2, 24]
    assert conds[3] == (630.0, 0.6, 230.0, 325.0)       # 온도만 바꾼 점검 런
    assert conds[26] == (615.0, 1.0, 230.0, 325.0)       # 기상 중합 뒤 압력을 낮춰 다시 한 런
    assert conds[11] == (600.0, 0.2, 230.0, 325.0)       # 본문의 예(런 11 = - - 0 0)
    assert len(set(conds.values())) == 26                # 중심점 3회가 한 조건
    # 중심점 세 번의 성장 속도가 서로 가깝다(원문: 높은 신뢰)
    g = {int(r[0]): r[5:] for r in t4["rows"]}
    for a, b in ((1, 2), (1, 24)):
        assert max(abs(x / y - 1) for x, y in zip(g[a][:8], g[b][:8])) < 0.03
    # 원문이 믿을 수 없다고 한 웨이퍼 150 의 불균일은 20 % 초과
    n = {int(r[0]): r[5:] for r in t5["rows"]}
    assert all(n[k][8] > 19 for k in (19, 21, 23, 28))
    # 텍스트층 오류를 이미지로 바로잡은 칸
    assert n[24][8] == 4.20


def test_ut_table6_matches_digitized_within_stated_uncertainty():
    fig9, t6 = _ds("aiche1992_ut_fig9")["rows"], _ds("badgwell1992_jes_table6")["rows"]
    assert len(fig9) == len(t6) == 16
    for f, t in zip(fig9, t6):
        assert abs(f[0] - (t[0] - 1) / 49) < 0.005
        assert abs(f[1] - sum(t[1:]) / 3) <= 1.0


def test_frozen_ut_table6_recheck_keeps_verdict():
    v = json.loads((ROOT / "results" / "phase2" / "ut1992_table6_recheck.json").read_text())
    assert v["main_pass"] is False and v["n_within_tolerance"] == 14 and v["n_interior_within_tolerance"] == 12
    assert v["failed_positions"][0] == 0.0 and abs(v["failed_positions"][1] - 1.0) < 1e-12
    assert v["max_abs_difference_mean_digitized_vs_table_A_min"] <= 1.0


def test_sematech28_code_reads_only_conditions_and_builds_26_conditions():
    from semifab import sematech28
    for path in (ROOT / "src" / "semifab" / "sematech28.py", ROOT / "src" / "semifab" / "uq_sematech28.py",
                 ROOT / "tools" / "phase2_predict_sematech28.py"):
        text = path.read_text(encoding="utf-8")
        assert "wafer_1" not in text and "wafer_150" not in text and "badgwell1992_jes_table5" not in text, path.name
    src = (ROOT / "src" / "semifab" / "sematech28.py").read_text(encoding="utf-8")
    assert "row[1:N_CONDITION_COLUMNS]" in src and "row[N_CONDITION_COLUMNS" not in src
    conds = sematech28.conditions()
    assert len(conds) == 26 and sum(len(c.runs) for c in conds) == 28
    centre = [c for c in conds if c.is_centre]
    assert len(centre) == 1 and centre[0].runs == (1, 2, 24)
    assert centre[0].feed_sccm == {"SiH4": pytest.approx(138.0), "H2": pytest.approx(92.0)} and centre[0].shift_nominal_K == 0.0
    c26 = [c for c in conds if 26 in c.runs][0]
    assert c26.feed_sccm == {"SiH4": pytest.approx(230.0)} and c26.pressure_mTorr == 325.0  # 재실행 조건
    assert sematech28.geometry().tube_radius_m == pytest.approx(0.160) and sematech28.geometry().n_wafers == 150


def test_sematech28_profile_nominal_equals_table3_shift_and_scale():
    from semifab import sematech28
    g = sematech28.geometry()
    wt = bw.wafer_temperatures().profile_K(0.0)
    z = np.array([0.0, 74.5 * g.wafer_pitch_m, 149.0 * g.wafer_pitch_m])
    assert np.allclose(sematech28.z_profile(g, 0.0)(z), wt(np.array([1.0, 75.5, 150.0])))
    assert np.allclose(sematech28.z_profile(g, 15.0)(z), wt(np.array([1.0, 75.5, 150.0])) + 15.0)
    mid = float(sematech28.z_profile(g, 0.0)(z[1]))
    assert float(sematech28.z_profile(g, 0.0, 0.0, 0.5)(z[0])) == pytest.approx(mid + 0.5 * (float(wt(1.0)) - mid))


def test_frozen_sematech28_prediction_is_consistent():
    rows = list(csv.DictReader(open(ROOT / "results" / "phase2" / "sematech28_predictions.csv")))
    assert len(rows) == 26 and rows[0]["runs"] == "1+2+24"
    waf = (1, 13, 26, 51, 76, 101, 126, 138, 150)
    n_uq = 0
    for r in rows:
        nom = np.array([float(r[f"nominal_w{n}_A_min"]) for n in waf])
        assert np.all(nom > 0) and nom[3] > nom[0] and nom[3] > nom[-1]  # 끝 웨이퍼가 중간부보다 낮다
        if r["has_uq"] == "True":
            n_uq += 1
            lo = np.array([float(r[f"lo95_w{n}_A_min"]) for n in waf])
            hi = np.array([float(r[f"hi95_w{n}_A_min"]) for n in waf])
            assert np.all(lo <= nom + 1e-9) and np.all(nom <= hi + 1e-9)
    assert n_uq == 10
    meta = json.loads((ROOT / "results" / "phase2" / "sematech28_predictions_meta.json").read_text())
    assert meta["working_tree_dirty_src_or_data"] is False and meta["n_samples"] == 16 and meta["n_conditions"] == 26
    assert meta["grid_nominal"] == [150, 16] and meta["monitor_wafers"] == list(waf)


def test_frozen_sematech28_verdict():
    v = json.loads((ROOT / "results" / "phase2" / "sematech28_verdict.json").read_text())
    assert v["overall_pass"] is False and not v["M1"]["pass"] and not v["M2"]["pass"] and not v["M3"]["pass"]
    assert v["M2"]["n_total"] == 182 and v["M2"]["n_within"] == 13
    assert all(-0.35 < e < -0.28 for e in v["M1"]["rel_error_centre_interior"])
    eff = v["M3"]["factor_effect_ln_ratio_low_to_high"]
    assert eff["temperature"] > v["M3"]["limit"] and eff["composition"] > v["M3"]["limit"]
    assert abs(eff["flow"]) < v["M3"]["limit"] and abs(eff["pressure"]) < v["M3"]["limit"]
    assert v["rel_error_interior_min_max"][1] < 0.0  # 모든 조건·웨이퍼에서 모델이 낮다
    assert v["uq_band_coverage"] == 0.0
    d = json.loads((ROOT / "results" / "phase2" / "sematech28_diagnosis.json").read_text())
    assert d["pearson_error_vs_h2_feed_fraction"] < -0.8 and d["gas_phase_off_worse_in_conditions"] == 26

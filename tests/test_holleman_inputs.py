"""Holleman & Verweij 1993 데이터셋(그림 7·5 영역 1)과 사전 등록 입력 점검. 모델은 부르지 않는다."""
import json
from pathlib import Path

import numpy as np

from semifab.data import load_datasets
from semifab.splits import load_splits, rows_for

ROOT = Path(__file__).resolve().parents[1]


def _ds(name):
    return next(d for d in load_datasets() if d.id == name)


def test_fig7_shape_and_units():
    d = _ds("holleman1993_fig7")
    assert len(d.rows) == 17
    assert d.units["delta_inverse_growth_rate"] == "min/nm"
    assert sorted({r[0] for r in d.rows}) == [625, 650, 675, 700]
    # 같은 온도에서 H2 분압이 오르면 Δ(1/r)도 오른다(읽은 값의 단조성)
    for t in (625, 650, 675, 700):
        v = [r[2] for r in d.rows if r[0] == t]
        assert v == sorted(v)
    assert d.checked is True


def test_fig5_region1_rows():
    d = _ds("holleman1993_fig5_region1")
    n2 = [r for r in d.rows if r[1] == 0]
    h2 = [r for r in d.rows if r[1] == 100]
    assert len(n2) == 8 and len(h2) == 3
    assert max(r[0] for r in n2) <= 5.4
    # 같은 p_SiH4 에서 수소를 넣으면 성장 속도가 내려간다
    assert h2[0][2] < np.interp(h2[0][0], [r[0] for r in n2], [r[2] for r in n2])


def test_fig7_fig8_consistency_of_100pa_points():
    """그림 8 의 네 점(85, 55, 22, 9.5 ×1e6 min/m)이 그림 7 의 100 Pa 점과 같은 값이다(둘 다 이미지로 읽음)."""
    d = _ds("holleman1993_fig7")
    got = {r[0]: r[2] * 1e3 for r in d.rows if r[1] == 100}
    for t, ref in {625: 85, 650: 55, 675: 22, 700: 9.5}.items():
        assert abs(got[t] - ref) / ref < 0.08


def test_holleman_spent_after_verdict():
    for name in ("holleman1993_fig7", "holleman1993_fig5_region1"):
        assert [g.role for g in load_splits() if g.dataset == name] == ["spent_validation"]
        assert rows_for(name, "validation_holdout") == []


def test_data_stats_frozen_file_matches_formulas():
    p = ROOT / "results" / "phase2" / "holleman1993_data_stats.json"
    j = json.loads(p.read_text())
    for t in ("625", "650", "675", "700"):
        u = j["fig7"][t]["level_u"]
        lo, hi = j["fig7"][t]["level_band"]
        assert abs(np.log(hi) - u) < 1e-12 and abs(np.log(lo) + u) < 1e-12
        assert u >= np.sqrt(np.log(1.15) ** 2 + np.log(1.05) ** 2) - 1e-12
    assert j["fig7"]["E_app_kJ_mol"]["tol"] >= 25.0
    assert len(j["fig5"]["n2_region1_means_nm_min"]) == 7


def test_fig9_inputs_and_geometry():
    from semifab import holleman1993 as hl

    d = _ds("holleman1993_fig9")
    assert len(d.rows) == 17
    assert sorted({r[2] for r in d.rows}) == [5, 15]
    assert len(hl.conditions()) == 14
    assert abs(hl.boat_area_ratio() - 1.504) < 0.01
    g = hl.geometry(5)
    assert abs(g.wafer_pitch_m - 0.005) < 1e-12 and g.tube_radius_m == 0.060


def test_fig9_spacing_ratio_stats_in_preregistration():
    """사전 등록 4절의 데이터 비(82, 92, 103, 108 Pa)를 읽은 값으로 다시 계산해 문서와 맞춘다."""
    d = _ds("holleman1993_fig9")
    groups = {82: (82.0, 83.0), 92: (91.5, 93.0), 103: (102.5, 103.5), 108: (108.0, 109.0)}
    got = {}
    for k, (lo, hi) in groups.items():
        m = {s: np.mean([r[4] for r in d.rows if r[2] == s and lo <= r[0] <= hi]) for s in (5, 15)}
        got[k] = m[15] / m[5]
    assert [round(got[k], 2) for k in (82, 92, 103, 108)] == [1.19, 1.51, 1.72, 1.71]


def test_fig9_spent_and_fig10_11_reserved():
    assert [g.role for g in load_splits() if g.dataset == "holleman1993_fig9"] == ["spent_validation"]
    assert rows_for("holleman1993_fig9", "validation_holdout") == []
    # 그림 10(N2)은 2026-12-13 판정하고 소진했다(docs/phase2_preregistration_holleman1993_fig10.md 5절). 그림 11(He)만 남는다.
    assert [g.role for g in load_splits() if g.dataset == "holleman1993_fig10"] == ["spent_validation"]
    assert [g.role for g in load_splits() if g.dataset == "holleman1993_fig11"] == ["validation_holdout"]


def test_fig2_dataset_and_reservation():
    d = _ds("holleman1993_fig2")
    assert len(d.rows) == 27
    assert d.checked is True
    cols = d.columns
    sp = cols.index("wafer_spacing")
    apv = cols.index("area_per_volume")
    for r in d.rows:
        # 캡션: 15 mm → 138, 5 mm → 244 1/m
        assert (r[sp], r[apv]) in ((15, 138), (5, 244))
        assert r[cols.index("sih4_input_pressure")] == r[cols.index("total_pressure")]
    # 각 분압·간격 묶음에서 슬롯이 커질수록 성장 속도는 내려간다(읽은 값의 경향)
    keys = {(r[0], r[sp]) for r in d.rows}
    assert len(keys) == 6
    for k in keys:
        pts = sorted((r[cols.index("slot_position")], r[cols.index("growth_rate")]) for r in d.rows if (r[0], r[sp]) == k)
        g = [v for _, v in pts]
        assert g == sorted(g, reverse=True)
    # 적재 순서를 몰라 모델 비교에 쓰지 않는다: 보류 역할이어야 한다
    roles = {g["role"] for g in rows_for_roles("holleman1993_fig2")}
    assert roles == {"validation_holdout"}


def rows_for_roles(name):
    import yaml
    raw = yaml.safe_load((ROOT / "data" / "splits.yaml").read_text(encoding="utf-8"))
    entries = raw["splits"] if "splits" in raw else raw
    ent = next(e for e in entries if e["dataset"] == name)
    return ent["groups"]


def test_raghunath_lin_si3h8_entries_are_unchecked_and_consistent():
    from semifab.data import load_parameters

    ps = {p.id: p for p in load_parameters()}
    k1 = ps["k1_sih2_si2h6_to_si3h8_kinf_A_raghunath_lin"]
    dec = ps["si3h8_decomposition_to_sih2_si2h6_kinf_A_raghunath_lin"]
    assert k1.checked is False and dec.checked is False
    # 표 4: 표 숫자로 다시 계산한 k(500 K) 가 표값(4.64e-10)과 5 % 안
    k500 = 2.55e7 * 500.0 ** -5.83 * np.exp(-1141 / 500.0)
    assert abs(k500 / 4.64e-10 - 1) < 0.05
    # 표 6: 요약기가 옮긴 Ea/R=2887 은 표 k(500 K)=9.89e-9 와 맞지 않고, 데이터에도 넣지 않았다
    bad = 7.64e33 * 500.0 ** -6.23 * np.exp(-2887 / 500.0)
    assert bad > 1e10 * 9.89e-9
    assert "Ea/R" in dec.note


def test_raghunath_lin_table6_channels_recomputed_k500():
    """표 6 의 네 채널: 표 A·n·Ea/R 로 다시 계산한 k(500 K)가 표값과 맞는다(옮긴 숫자의 일관성). 어긋나는 한 곳은 알려진 의심으로 따로 둔다."""
    rows = {
        "sih4_sih3sih": (8.59e38, -7.68, 29126, 8.24e-8),
        "h2_sih3sihsih": (8.86e12, 0.09, 26513, 1.45e-10),
        "sih3_si2h5": (2.02e23, -1.83, 38031, 2.14e-15),
    }
    for _, (a, n, e, k) in rows.items():
        assert abs(a * 500.0**n * np.exp(-e / 500.0) / k - 1) < 0.05
    # 옮겨 적힌 2.72e-8 은 재계산(2.64e-9)과 10배 어긋난다: 의심 항목
    assert abs(9.46e22 * 500.0**-2.83 * np.exp(-27534 / 500.0) / 2.72e-8 - 1) > 0.5


def test_si3h8_thermo_entries_unchecked_and_consistent():
    from semifab.data import load_parameters

    ps = {p.id: p for p in load_parameters()}
    want = [
        "si3h8_formation_enthalpy_298K_vuori_w1x1",
        "si3h8_entropy_298K_vuori_w1x1",
        "si3h8_heat_capacity_298K_vuori_w1x1",
        "si3h8_heat_capacity_500K_vuori_w1x1",
        "si3h8_heat_capacity_1000K_vuori_w1x1",
        "si3h8_formation_enthalpy_298K_experimental_vuori",
        "si3h8_formation_enthalpy_298K_experimental_wong",
    ]
    for k in want:
        assert ps[k].checked is False
    # 열용량은 온도에 대해 단조 증가
    cp = [ps[f"si3h8_heat_capacity_{t}K_vuori_w1x1"].value for t in (298, 500, 1000)]
    assert cp == sorted(cp)
    # 실험 두 값은 같은 수(kcal → kJ), 계산 W1X-1 은 실험 불확도(4.4 kJ/mol) 안
    wong = ps["si3h8_formation_enthalpy_298K_experimental_wong"].value * 4.184
    vexp = ps["si3h8_formation_enthalpy_298K_experimental_vuori"].value
    w1x = ps["si3h8_formation_enthalpy_298K_vuori_w1x1"].value
    assert abs(wong - vexp) < 0.1
    assert abs(w1x - vexp) < 4.4


def test_repo_si3h8_thermo_consistent_with_literature_and_cv_reading():
    """저장소 Sandia 다항식의 Si3H8 값이 문헌 값과 맞고, Vuori 표의 '열용량'이 Cp 가 아니라 Cv 로 읽힌다는 점검."""
    from semifab.thermo_nasa import sandia_species

    R = 8.314462618
    sp = sandia_species()
    h = R * 300.0 * sp["SI3H8"].h_RT(300.0) / 1000.0  # kJ/mol
    s = R * sp["SI3H8"].s_R(300.0)
    assert abs(h - 120.9) < 4.4  # 실험 열량값 ± 불확도
    assert abs(s / 350.3 - 1) < 0.01  # Vuori W1X-1 엔트로피
    # SiH4 줄로 정의 확인: 표에서 읽은 34.7/51.0/76.2 = Cp - R (Cp 와는 8 안팎 차이)
    for t, read in ((300.0, 34.7), (500.0, 51.0), (1000.0, 76.2)):
        cp = R * sp["SIH4"].cp_R(t)
        assert abs((cp - R) - read) < 1.0
        assert abs(cp - read) > 6.0
    # Si3H8: Cp - R 가 Vuori 값과 5 % 이내
    for t, read in ((300.0, 105.8), (500.0, 144.0), (1000.0, 194.9)):
        assert abs((R * sp["SI3H8"].cp_R(t) - R) / read - 1) < 0.05


def test_detailed_balance_supports_ea_over_r_28870():
    """500 K 세부 균형: 저장소 열역학 K_c 와 Raghunath 표의 k1/k_분해 가 한 자리 안(10배)에서 맞는다."""
    from semifab.thermo_nasa import kc, sandia_species

    na = 6.02214076e23
    sp = sandia_species()
    k_c = kc(500.0, {"SIH2": 1, "SI2H6": 1}, {"SI3H8": 1}, sp) * 1e6 / na  # cm3/molecule
    ratio = 4.64e-10 / 9.89e-9
    assert 0.1 < ratio / k_c < 10.0
    # 요약기가 옮긴 Ea/R = 2887 K 로 만든 분해 속도는 이 균형과 20 자릿수 어긋난다
    k_bad = 7.64e33 * 500.0**-6.23 * np.exp(-2887 / 500.0)
    assert (4.64e-10 / k_bad) / k_c < 1e-10

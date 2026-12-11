"""실측 표(data/datasets/)의 규칙 검사와, 원문 값끼리의 교차 확인.

교차 확인은 물리 모델 검증이 아니다. 옮겨 적기 실수나 단위 실수를 잡기 위한 것이다.
"""

import math
import shutil
from pathlib import Path

import pytest
import yaml

from semifab.data import DATA_DIR, DataRuleError, load_datasets, load_parameters

R_J_PER_MOL_K = 8.314462618  # CODATA 2018 정확값
CAL_IN_J = 4.184  # 열화학 칼로리
KELVIN_OFFSET = 273.15


def _by_id():
    return {p.id: p for p in load_parameters()}


def _datasets():
    return {d.id: d for d in load_datasets()}


def test_datasets_load_and_are_checked():
    ds = _datasets()
    assert {"lin1990_table5_1", "gieske1977_fig7", "shimizu_ecs203_fig1"} <= ds.keys()
    for d in ds.values():
        assert d.locator
        # 원문 전체를 보지 못한 표(검색 발췌, 미리보기, OCR)는 checked: false 로 두고 그 이유를 note 에 적는다.
        if not d.checked:
            assert d.note.strip(), f"{d.id}: checked: false 인 이유가 note 에 없습니다"


def test_validation_sources_never_feed_model_input():
    """검증 데이터를 낸 연구의 '맞춘 값' 이 엔진 입력으로 들어가지 않았는지 본다."""
    validation_only = {"berkeley_erl_90_44", "shimizu_ecs_203_2042"}
    for p in load_parameters():
        if p.source in validation_only:
            assert p.use != "model_input", f"{p.id}: 검증 데이터 출처의 값이 model_input"


# ---------------------------------------------------------------- Lin 1990 표 5.1

# 원문에서 R0 와 ln R0 가 0.005 넘게 어긋나는 런. 원문 그대로임을 이미지로 확인했다.
# 새로 옮겨 적다 틀리면 이 목록과 달라지므로 테스트가 실패한다.
LIN_KNOWN_INCONSISTENT_RUNS = {1, 3, 4, 5, 6, 7, 9, 10, 11, 12}


def test_lin_table_ln_column_consistency():
    d = _datasets()["lin1990_table5_1"]
    bad = set()
    for run, r0, ln_r0 in zip(d.column("run"), d.column("r0"), d.column("ln_r0")):
        if abs(math.log(r0) - ln_r0) > 0.005:
            bad.add(int(run))
    assert bad == LIN_KNOWN_INCONSISTENT_RUNS


def test_lin_table_shape_and_ranges():
    d = _datasets()["lin1990_table5_1"]
    assert d.column("run") == [float(i) for i in range(1, 25)]
    assert all(290 <= p <= 560 for p in d.column("pressure"))
    assert all(875 <= t <= 930 for t in d.column("temperature"))
    assert all(100 <= q <= 250 for q in d.column("sih4_flow"))


def test_lin_final_model_constants_are_self_consistent():
    """식 (5.5) 의 계수와 식 (5.6) 아래 상수가 서로 맞는지 (옮겨 적기 확인)."""
    p = _by_id()
    assert math.exp(p["lin1990_final_ln_r0_intercept"].value) == pytest.approx(
        p["lin1990_final_prefactor"].value, rel=0.01
    )
    ea_from_slope_kcal = 15189.21 * 1.98719 / 1000  # 식 (5.5) 의 1/T 계수 x 원문 기체 상수
    assert ea_from_slope_kcal == pytest.approx(p["lin1990_final_activation_energy"].value, rel=0.001)


# ---------------------------------------------------------------- Gieske 1977

def _gieske_rate_nm_per_s(t_k: float, p_sih4_torr: float) -> float:
    p = _by_id()
    a = p["sih4_poly_rate_prefactor_gieske1977"].value
    ea = p["sih4_poly_rate_ea_gieske1977_eq4"].value * 1000
    return a * math.exp(-ea / (R_J_PER_MOL_K * t_k)) * p_sih4_torr


def test_gieske_eq4_exponent_matches_abstract_value():
    p = _by_id()
    assert p["sih4_poly_rate_ea_gieske1977_eq4"].value * 1000 == pytest.approx(
        p["sih4_poly_ea_gieske1977"].value, rel=0.005
    )


def test_gieske_eq4_reproduces_its_own_fig7_first_wafer():
    """식 (4) 가 같은 보고서 그림 7 의 첫 웨이퍼(고갈 전) 속도와 같은 규모인지. 독립 검증이 아니라 입력 확인용."""
    d = _datasets()["gieske1977_fig7"]
    for temp, p_torr, wafer, rate in d.rows:
        if wafer < 20:
            predicted = _gieske_rate_nm_per_s(temp + KELVIN_OFFSET, p_torr)
            assert 0.5 < predicted / rate < 2.0, (temp, predicted, rate)


def test_gieske_fig7_depletion_ordering():
    """원문 본문: 700 °C 에서 출구 쪽으로 크게 떨어지고, 600 °C 에서는 거의 고갈이 없다."""
    d = _datasets()["gieske1977_fig7"]
    series = {}
    for temp, _, wafer, rate in d.rows:
        series.setdefault(temp, []).append((wafer, rate))
    drop = {t: v[0][1] / v[-1][1] for t, v in ((t, sorted(v)) for t, v in series.items())}
    assert drop[700] > 5
    assert drop[650] > 1.2
    assert drop[600] == pytest.approx(1.0, abs=0.1)


def test_gieske_eq4_against_lin_independent_data():
    """독립 연구(Lin)의 첫 웨이퍼 속도와 Gieske 식 (4) 비교. 규모 확인이며 통과 기준이 아니다.

    Lin 의 압력은 반응관 전체 압력이고 순수 SiH4 이므로 SiH4 부분압으로 본다.
    결과 범위 0.9~1.6 배. 고압 런에서 과대예측이 커지는 것은 1차식의 한계로 보이며,
    이 데이터로 맞추지 않는다 (docs/phase0.md).
    """
    d = _datasets()["lin1990_table5_1"]
    ratios = []
    for p_mtorr, t_k, r0 in zip(d.column("pressure"), d.column("temperature"), d.column("r0")):
        g_angstrom_per_min = _gieske_rate_nm_per_s(t_k, p_mtorr / 1000) * 10 * 60
        ratios.append(g_angstrom_per_min / r0)
    assert 0.8 < min(ratios) and max(ratios) < 1.8


def test_gieske_eq4_against_mit_recipe_scale():
    """MIT 클린룸 레시피(625 °C, 200 mTorr, 약 100 Å/min)와 같은 규모인지."""
    by_id = _by_id()
    mit = by_id["mit_mtl_poly_deposition_rate"]
    predicted_nm_min = _gieske_rate_nm_per_s(625 + KELVIN_OFFSET, 0.2) * 60
    measured_nm_min = mit.value / 10 if mit.unit == "angstrom/min" else mit.value
    assert 0.5 < predicted_nm_min / measured_nm_min < 2.0


def test_kinetic_theory_rsc_same_order_as_gieske_rate():
    """기체 분자 운동론 벽 충돌 플럭스 x 반응 확률 5e-5 (SAND89 인용) 가 Gieske 속도와 같은 자릿수인지."""
    t_k = 625 + KELVIN_OFFSET
    p_pa = 0.2 * 133.322368
    m_sih4 = 32.1173e-3 / 6.02214076e23  # kg
    k_b = 1.380649e-23
    flux = p_pa / math.sqrt(2 * math.pi * m_sih4 * k_b * t_k)  # m^-2 s^-1
    gamma = _by_id()["sih4_rsc_625c_lpcvd_buss_via_sand89"].value
    si_atoms_per_m3 = 2.329e3 / (28.0855e-3 / 6.02214076e23)
    rate_kinetic = flux * gamma / si_atoms_per_m3 * 1e9  # nm/s
    rate_gieske = _gieske_rate_nm_per_s(t_k, 0.2)
    assert 0.1 < rate_kinetic / rate_gieske < 10


def test_sand89_equations_reproduce_quoted_625c_value():
    """SAND89 식 (3) 이 625 °C 에서 5e-5 를 주고, 식 (1) 보다 약 33배 큰지 (원문 문장 확인)."""
    p = _by_id()
    t = 625 + KELVIN_OFFSET
    eq1 = p["sih4_rsc_prefactor_sand89_eq1"].value * math.exp(-p["sih4_rsc_activation_temperature_sand89_eq1"].value / t)
    eq3 = p["sih4_rsc_prefactor_sand89_eq3"].value * math.exp(-p["sih4_rsc_activation_temperature_sand89_eq3"].value / t)
    quoted = p["sih4_rsc_625c_lpcvd_buss_via_sand89"].value
    assert eq3 == pytest.approx(quoted, rel=0.05)
    assert quoted / eq1 == pytest.approx(33, rel=0.1)
    assert p["sih4_rsc_activation_temperature_sand89_eq3"].value * R_J_PER_MOL_K / CAL_IN_J / 1000 == pytest.approx(40, rel=0.01)


def test_activation_energies_lin_vs_gieske():
    p = _by_id()
    lin_j = p["lin1990_final_activation_energy"].value * CAL_IN_J * 1000
    assert abs(lin_j - p["sih4_poly_ea_gieske1977"].value) / lin_j < 0.1


# ---------------------------------------------------------------- Shimizu

def test_shimizu_profile_is_normalized_at_center_and_rises_at_edge():
    d = _datasets()["shimizu_ecs203_fig1"]
    center = [t for r, t in d.rows if abs(r) < 1]
    assert center and center[0] == pytest.approx(1.0, abs=1e-4)
    edge = max(d.rows, key=lambda row: abs(row[0]))
    assert edge[1] > 1.005


# ---------------------------------------------------------------- 규칙 위반 잡기

def _copy_data(tmp_path: Path) -> Path:
    dst = tmp_path / "data"
    shutil.copytree(DATA_DIR, dst)
    return dst


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda d: d.update(source="nope"), "출처"),
        (lambda d: d.update(use="fit_anything"), "use"),
        (lambda d: d.update(checked=True, locator=None), "locator"),
        (lambda d: d["columns"][0].update(unit="furlong"), "단위"),
        (lambda d: d["rows"][0].append(1.0), "개수"),
        (lambda d: d["rows"][0].__setitem__(0, "x"), "숫자"),
        (lambda d: d.pop("rows"), "누락"),
    ],
)
def test_dataset_rule_violations_are_caught(tmp_path, mutation, message):
    data = _copy_data(tmp_path)
    path = data / "datasets" / "lin1990_table5_1.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    mutation(doc["dataset"])
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    with pytest.raises(DataRuleError, match=message):
        load_datasets(data)

"""2026-12-13 밤 점검 결과(가로축 해석, 0차원 읽기, 850 K 추가 경로 한계, 차수 불확도)가 저장된 결과와 문서에서 유지되는지 확인한다. 판정이 아니다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "phase2"


def _load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def test_xaxis_interpretation_does_not_reach_order_four():
    for r in _load("holleman1993_fig9_xaxis_scan.json")["results"]:
        if r["order_diff"] is not None:
            assert r["order_diff"] < 3.0
        assert r["diff"][-1] < 5.0  # 108 Pa 에서 자료 약 21 nm/min 보다 훨씬 작다


def test_zero_d_reading_scans_all_choices_and_stays_near_order_two_half():
    d = _load("holleman1993_0d_structure_scan.json")
    ok = [r for r in d["results"] if r["ok"]]
    assert len(ok) == 12
    assert all(2.0 < r["order_diff"] < 3.0 for r in ok)
    assert all(12.0 < r["diff_at_103"] < 16.0 for r in ok)
    ab = d["ablation"]
    assert ab["SiH2·Si3H8 부착 끔"]["diff"][4] < 1.0 < ab["전체"]["diff"][4]


def test_noise_check_widens_order_interval():
    d = _load("holleman1993_fig9_noise_check.json")
    seven = d["7%(앞 분석)"]
    wide = [v for k, v in d.items() if k.startswith("반복 점")][0]
    assert 0.10 < d["per_point_sd_rel"] < 0.15
    assert wide["order_16_84"][0] < seven["order_16_84"][0]
    assert wide["P(order<=2.6)"] > 0.05


def test_850k_additive_path_must_be_nearly_temperature_independent():
    d = _load("850k_additive_path_bound.json")
    assert d["e850_min_over_model850"] > 0.4
    assert d["allowed_Ea_kJ_mol"][1] < 40.0


def test_doc_exists_and_mentions_missing_equations():
    t = (ROOT / "docs" / "phase2_structure_checks_20261213.md").read_text(encoding="utf-8")
    assert "식 9~12" in t and "판정이 아니다" in t

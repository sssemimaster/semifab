"""docs/phase2_spent_data_clues.md: 그림 9·10 결합 차수 맞춤과 V1/V2 후보 비율 대조를 재현한다."""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_combined_order_fit():
    subprocess.run([sys.executable, str(ROOT / "tools/phase2_holleman_fig9_10_order_fit.py")], check=True, capture_output=True)
    r = json.loads((ROOT / "results/phase2/holleman1993_fig9_10_order_fit.json").read_text(encoding="utf-8"))
    a, b = r["meas_order_p_sih4_median_16_84"][0], r["meas_order_p_total_median_16_84"][0]
    assert 2.2 < a < 2.9 and 1.3 < b < 1.9
    assert 3.8 < a + b < 4.5
    assert 0.7 < r["model_order_p_sih4"] < 1.0 and 0.9 < r["model_order_p_total"] < 1.3
    assert r["n_pairs"] == 19


def test_variant_ratios_from_dev_json():
    d = json.loads((ROOT / "results/phase2/vacancy_free_dev.json").read_text(encoding="utf-8"))["holleman"]
    ex = lambda n, c: d[n][str((c[0], c[1], 15))] - d[n][str((c[0], c[1], 5))]
    pure, d500, d200 = (102.8, 102.8), (47.5, 500), (47.5, 200)
    ratio = lambda n: ex(n, pure) / ex(n, d500)
    assert abs(ratio("data_read") - 1.17) < 0.02
    assert ratio("base") < 0.4 and 0.65 < ratio("vf") < 0.75 and 1.0 < ratio("vf_si2h6") < 1.15
    assert abs(ex("data_read", d500) / ex("data_read", d200) - 2.08) < 0.03
    assert abs(ex("vf_si2h6", d500) / ex("vf_si2h6", d200) - 2.03) < 0.05

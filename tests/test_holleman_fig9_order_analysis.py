"""docs/phase2_holleman_fig9_order_analysis.md: 간격 민감 성장분의 압력 차수(실측 약 4.7 대 모델 약 1.9)를 재현한다."""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_order_measured_vs_model():
    subprocess.run([sys.executable, str(ROOT / "tools/phase2_holleman_fig9_order_analysis.py")], check=True, capture_output=True)
    r = json.loads((ROOT / "results/phase2/holleman1993_fig9_order_analysis.json").read_text(encoding="utf-8"))
    assert 4.3 < r["order_meas_diff_69_108"] < 5.1
    lo, hi = r["order_meas_diff_mc_16_84"]
    assert lo > 3.0 and hi < 7.0
    assert 1.7 < r["order_model_diff_69_108"] < 2.1
    assert r["order_meas_diff_69_108"] - r["order_model_diff_69_108"] > 2.0

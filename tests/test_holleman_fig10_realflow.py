"""docs/phase2_holleman_fig10_realflow.md 의 수치가 저장된 결과와 맞는지 확인한다(조사 결과, 판정 아님)."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results" / "phase2"


def _rows():
    return list(csv.DictReader(open(ROOT / "holleman1993_fig10_realflow_scan.csv")))


def _get(tot, L, p, pt, sp):
    for r in _rows():
        if (float(r["total_sccm"]), float(r["L_up_m"]), float(r["sih4_Pa"]), float(r["total_Pa"]), int(r["spacing_mm"])) == (tot, L, p, pt, sp):
            return r
    raise KeyError((tot, L, p, pt, sp))


def test_rows_complete():
    assert len(_rows()) == 150


def test_real_flow_without_upstream_matches_3000sccm_proxy():
    # 웨이퍼 앞 구간이 없으면 유량을 1 slm 아래로 낮춰도 첫 웨이퍼 값은 대용(3000 sccm)과 같은 수준
    pred = {(float(r["sih4_Pa"]), float(r["total_Pa"]), int(r["spacing_mm"])): float(r["w0"]) for r in csv.DictReader(open(ROOT / "holleman1993_fig10_predictions.csv"))}
    for r in _rows():
        if float(r["L_up_m"]) == 0.0:
            k = (float(r["sih4_Pa"]), float(r["total_Pa"]), int(r["spacing_mm"]))
            assert abs(float(r["model"]) / pred[k] - 1) < 0.25


def test_upstream_generation_raises_level_but_loses_spacing_dependence_and_overshoots_low_pressure():
    hi15, hi5 = _get(1000.0, 0.15, 47.5, 500.0, 15), _get(1000.0, 0.15, 47.5, 500.0, 5)
    assert float(hi15["model"]) / float(hi5["model"]) < 1.1  # 실측 1.45
    lo = _get(1000.0, 0.15, 25.3, 200.0, 15)
    assert float(lo["model"]) > 1.4 * float(lo["meas"])  # 낮은 분압에서는 실측을 넘어선다

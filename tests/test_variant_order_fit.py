"""docs/phase2_spent_data_clues.md 4절: V1/V2 의 간격 민감 초과분 차수가 실측(합 약 4.1)에 못 미친다는 결과 파일을 확인한다."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_variant_orders_stay_below_measured():
    d = json.loads((ROOT / "results/phase2/variant_order_fit.json").read_text(encoding="utf-8"))["variants"]
    tot = {n: v["order_p_sih4"] + v["order_p_total"] for n, v in d.items()}
    assert 1.7 < tot["base"] < 2.1
    assert 1.2 < tot["vf"] < 1.7
    assert 1.8 < tot["vf_si2h6"] < 2.4
    assert max(tot.values()) < 0.7 * 4.1
    assert d["vf_si2h6"]["diff_nm_min"][0] > 10 * 0.4  # 57 Pa 에서 V2 는 실측(0.4)보다 크게 과대

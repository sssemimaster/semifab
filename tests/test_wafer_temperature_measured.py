"""Badgwell 표 III 실측 웨이퍼 온도: 중앙부는 설정보다 몇 K 낮을 뿐이다(맞춘 −13~−18 K 와 비교용)."""
from semifab import badgwell as bw


def test_central_wafers_close_to_setpoint():
    wt = bw.wafer_temperatures()
    cent = {int(n): float(m) - 615.0 for n, m in zip(wt.wafer_number, wt.mean_degC) if 26 <= n <= 126}
    assert set(cent) == {26, 76, 126}
    assert all(-4.0 < v < -2.0 for v in cent.values())

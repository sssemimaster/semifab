"""CI 에서 되풀이 확인할 수 있게 표본 격자(30×8) 공칭 예측을 저장한다 (Badgwell 사전 등록). 성장 속도 실측은 읽지 않는다."""
import csv
from pathlib import Path

from semifab import uq_badgwell

OUT = Path(__file__).resolve().parents[1] / "results" / "phase2" / "badgwell1993_nominal_coarse.csv"
r = uq_badgwell.run_case(grid=(30, 8))
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["wafer", "growth_nominal_nm_s_grid30x8"])
    for k, v in enumerate(r.wafer_growth_m_s):
        w.writerow([k + 1, repr(float(v * 1e9))])

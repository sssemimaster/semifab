"""끝 웨이퍼 오차를 온도 입력 오차로 읽으면 몇 K 인가 (Badgwell 1993 공칭, 기본 모델, 설명용·자료 spent).

모델에 균일 온도 이동 ±5 K 를 주어 웨이퍼별 d ln R / dT 를 구하고, 실측 대비 모양 오차 e = q/g − 1 (g = 프로파일 배율)을
ΔT = −ln(1+e) / (d ln R/dT) 로 환산한다. 이는 '온도 입력만으로 설명한다면 필요한 이동'이며 원인 확정이 아니다.
실행: PYTHONPATH=src python3 tools/phase2_end_wafer_temperature_inverse.py EXTRA_K   (한 값씩, 150×8)
"""
import json
import sys
from pathlib import Path

from semifab import uq_badgwell

OUT = Path(__file__).resolve().parents[1] / "results" / "phase2" / "end_wafer_convergence"
PICK = [1, 5, 10, 75, 140, 146, 150]

if __name__ == "__main__":
    k = float(sys.argv[1])
    r = uq_badgwell.run_case(extra_K=k, grid=(150, 8))
    g = r.wafer_growth_m_s * 1e10 * 60
    (OUT / f"tshift_{k:+.0f}K.json").write_text(json.dumps({"extra_K": k, "wafer_A_min": {str(w): float(g[w - 1]) for w in PICK}}, indent=1))
    print(k, {w: round(float(g[w - 1]), 3) for w in PICK})

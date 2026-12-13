"""끝 웨이퍼 값의 격자 수렴 점검 (Badgwell 1993 공칭 조건, 기본 모델, 설명용·자료 spent).

목적: 새 결함 4(보트 끝 웨이퍼에서 모델이 낮음)가 물리 구조인지 끝 셀 외삽(수치)인지 가린다.
사전 등록 문서(docs/phase2_preregistration_badgwell1993.md 7.1절)가 이미 끝 웨이퍼 값이 격자에 35–48 % 민감하다고 적었다.
각 격자의 결과를 results/phase2/end_wafer_convergence/ 에 하나씩 저장하므로 중단 후 이어 실행할 수 있다.

실행: PYTHONPATH=src python3 tools/phase2_end_wafer_convergence.py NZ NR   (한 격자씩)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

from semifab import uq_badgwell

OUT = Path(__file__).resolve().parents[1] / "results" / "phase2" / "end_wafer_convergence"
PICK = [1, 2, 3, 5, 10, 20, 75, 130, 140, 146, 148, 149, 150]


def main(nz: int, nr: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    r = uq_badgwell.run_case(grid=(nz, nr))
    g = r.wafer_growth_m_s * 1e10 * 60  # Å/min
    res = {"nz": nz, "nr": nr, "seconds": round(time.time() - t0, 1), "wafer_A_min": {str(k): float(g[k - 1]) for k in PICK},
           "first_cell_A_min": float(r.growth_cells_m_s[0] * 1e10 * 60), "last_cell_A_min": float(r.growth_cells_m_s[-1] * 1e10 * 60),
           "first_cell_z_over_pitch": float(r.z_cells_m[0] / r.geometry.wafer_pitch_m),
           "si_balance_rel_error": r.si_balance_rel_error, "newton_iterations": r.newton_iterations}
    (OUT / f"nz{nz}_nr{nr}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))

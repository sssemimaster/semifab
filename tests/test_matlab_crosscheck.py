"""MATLAB 독립 구현(matlab/semifab_crosscheck.m) 과 Python(semifab.reactor1d) 비교 — 1단계 통과 기준 2.

- 판정: 사용자가 MATLAB 으로 실행한 matlab/results/matlab_results.csv (+ matlab_run_info.txt 에 'engine: MATLAB') 가
  있을 때만 돈다. 없으면 건너뛴다.
- Octave 시험: 작업 환경에 octave 가 있으면 대체 풀이기(octave_shim)로 두 조건을 돌려 같은 기준으로 비교한다.
  MATLAB 코드 자체의 실수를 잡는 용도이고 판정은 아니다(CI 에는 octave 가 없어 건너뜀).

허용 오차 (근거)
- 확산 계수·속도 상수·Pe: 같은 식을 각자 계산 → 1e-12 (부동 소수점 순서 차이만)
- 전환율·웨이퍼 가장자리 몰분율: 절대 1e-7. 두 풀이기 허용 오차(bvp5c RelTol 1e-9, Python solve_bvp 1e-10)와
  가장자리 플럭스 보간 오차(1e-8 수준)보다 크고, 물리적으로 의미 있는 차이(1e-4 이상)보다 충분히 작다
- 성장 속도: 상대 1e-7, 같은 이유
- 웨이퍼 안 불균일도(양 끝점 기준): 상대 1e-5. Python 쪽 중심값이 유한 체적 800칸 셀에서 2차 외삽한 값이라 그 오차를 둔다
- 웨이퍼 사이 질량 수지(MATLAB 자체 점검): 1e-8
"""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
MATLAB_DIR = ROOT / "matlab"
REF = MATLAB_DIR / "reference" / "python_reference.csv"
RESULTS = MATLAB_DIR / "results" / "matlab_results.csv"
INFO = MATLAB_DIR / "results" / "matlab_run_info.txt"

sys.path.insert(0, str(ROOT / "tools"))
import export_matlab_inputs as exporter  # noqa: E402

EXACT = ["D_m2_s", "k1_m3_mol_s", "k5_1_s", "KH_m3_mol", "peclet"]


def _read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def compare(ref_rows, other_rows):
    key = lambda r: (r["case"], int(r["wafer"]))  # noqa: E731
    ref = {key(r): r for r in ref_rows}
    assert other_rows, "비교할 행이 없음"
    for r in other_rows:
        q = ref[key(r)]
        for c in EXACT:
            assert float(r[c]) == pytest.approx(float(q[c]), rel=1e-12), (key(r), c)
        assert float(r["z_m"]) == pytest.approx(float(q["z_m"]), abs=1e-12)
        assert abs(float(r["conversion"]) - float(q["conversion"])) < 1e-7, key(r)
        assert abs(float(r["y_edge"]) - float(q["y_edge"])) < 1e-7, key(r)
        assert float(r["growth_m_s"]) == pytest.approx(float(q["growth_m_s"]), rel=1e-7), key(r)
        assert float(r["nonuniformity_endpoints"]) == pytest.approx(float(q["nonuniformity_endpoints"]), rel=1e-5), key(r)
        assert float(r["interwafer_mass_balance"]) < 1e-8, key(r)


def test_inputs_json_is_current():
    """inputs.json 은 데이터 파일에서 다시 만든 것과 같아야 한다 (tools/export_matlab_inputs.py 를 다시 돌릴 것)."""
    stored = json.loads((MATLAB_DIR / "inputs.json").read_text(encoding="utf-8"))
    assert stored == json.loads(json.dumps(exporter.raw_inputs(), ensure_ascii=False))


def test_inputs_json_holds_raw_constants_only():
    """독립 확인이 되려면 유도량(확산 계수, 속도 상수, Pe)이 입력에 없어야 한다."""
    text = (MATLAB_DIR / "inputs.json").read_text(encoding="utf-8")
    for banned in ["D_m2_s", "k1_m3", "peclet", "KH_m3"]:
        assert banned not in text


def test_reference_csv_is_current_for_one_case():
    rows = [r for r in _read(REF) if r["case"] == "T900_P50"]
    assert len(rows) == 30
    from semifab import kinetics
    from semifab.reactor1d import FlowReference, TubeGeometry, simulate_lpcvd_poly
    r = simulate_lpcvd_poly(temperature_K=900.0, pressure_Pa=50.0, sih4_sccm=90.0, geometry=TubeGeometry.weerts_tempress(),
                            flow_reference=FlowReference.weerts_eq69(), n_cells=exporter.N_CELLS_REF)
    assert np.allclose([float(x["growth_m_s"]) for x in rows], r.wafer_growth_m_s, rtol=1e-12)
    assert float(rows[0]["k1_m3_mol_s"]) == pytest.approx(kinetics.rate_constants(900.0, kinetics.weerts_six_step())[0], rel=1e-14)


@pytest.mark.skipif(shutil.which("octave") is None, reason="octave 없음 (CI). 로컬 점검용")
def test_octave_run_matches_python(tmp_path):
    cmd = f"addpath('{MATLAB_DIR}'); semifab_crosscheck({{'T900_P50','T900_P40_H2'}}, '{tmp_path}');"
    p = subprocess.run(["octave", "--no-gui", "--quiet", "--eval", cmd], capture_output=True, text=True, timeout=900)
    assert p.returncode == 0, p.stderr[-2000:]
    rows = _read(tmp_path / "matlab_results.csv")
    assert {r["case"] for r in rows} == {"T900_P50", "T900_P40_H2"}
    compare(_read(REF), rows)
    info = (tmp_path / "matlab_run_info.txt").read_text(encoding="utf-8")
    err = float(info.split("selftest_bessel_center_rel_err:")[1].split()[0])
    assert err < 1e-8


@pytest.mark.skipif(not RESULTS.exists(), reason="사용자 MATLAB 실행 결과(matlab/results/matlab_results.csv)가 아직 없음")
def test_matlab_run_matches_python():
    """1단계 통과 기준 2 판정."""
    info = INFO.read_text(encoding="utf-8")
    assert info.startswith("engine: MATLAB"), "판정은 MATLAB 실행 결과로만 한다 (Octave 결과는 판정용이 아님)"
    rows = _read(RESULTS)
    assert {r["case"] for r in rows} == {c[0] for c in exporter.CASES}, "모든 조건을 돌린 결과여야 한다"
    compare(_read(REF), rows)

"""K_H 후보(weerts_full_kh_claassen)를 이미 판정된 자료에 다시 돌리는 사후 점검 러너.

검증이 아니다(자료는 이미 spent). 동결된 results/phase2/ 를 덮어쓰지 않도록
기존 phase2_*.py 를 임시 폴더(그림자 트리)에 복사해 gk.weerts_full 만 후보로 바꿔 실행한다.

사용:
  1) 그림자 트리 만들기: mkdir -p $SH/results/phase2 $SH/tools; ln -s $PWD/src $SH/src; ln -s $PWD/data $SH/data
     각 tools/phase2_{predict,judge}*.py 를 $SH/tools 로 복사하면서 /tmp/<x>cache 를 $SH 쪽 캐시로 치환
  2) PYTHONPATH=$SH/src python3 tools/phase2_scoreboard_kh_candidate.py cand $SH/tools/<script>.py
     (첫 인자 base 면 기본 모델 그대로)
"""
import dataclasses
import runpy
import sys

import semifab.gas_kinetics as gk

mode, script = sys.argv[1], sys.argv[2]
if mode == "cand":
    _orig = gk.weerts_full

    def _cand(gas4_reading=0):
        b = _orig(gas4_reading)
        return dataclasses.replace(b, AH=b.AH * gk.KH_CLAASSEN_SCALE)

    gk.weerts_full = _cand
sys.path.insert(0, str(__import__("pathlib").Path(script).parent))
runpy.run_path(script, run_name="__main__")

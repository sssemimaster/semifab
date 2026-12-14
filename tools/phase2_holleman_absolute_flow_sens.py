"""감도 (판정 아님): 그림 9·10 절대 성장 속도 비교에서 총유량 가정(3000 sccm)을 1000·10000 sccm 으로 바꾸고, 기본 후보만 입구 유무를 비교한다.
유량은 원문에 없는 가정이고 입구 효과는 유량에 따라 달라진다.
출력: results/phase2/holleman_absolute_flow_sens.json
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import yaml

from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ha", ROOT / "tools/phase2_holleman_absolute_upstream.py")
ha = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ha)
BASE = gk.weerts_full()


def safe(*a):
    """수렴하지 않으면 NaN (통과로 세지 않고 따로 센다)."""
    try:
        return ha.first_wafer(*a)
    except RuntimeError:
        return float("nan")


def main():
    out = {}
    for flow in (1000.0, 10000.0):
        ha.FLOW = flow
        for ds_name, carrier in (("fig9", None), ("fig10", "N2")):
            ds = yaml.safe_load(open(ROOT / f"data/datasets/holleman1993_{ds_name}.yaml"))["dataset"]
            cache, rel = {}, {"without": [], "with": []}
            for p_s, p_t, sp, _av, g in ds["rows"]:
                key = (p_s, p_t, sp)
                if key not in cache:
                    cache[key] = {t: safe(BASE, p_s, p_t, sp, carrier, 0.0 if t == "without" else ha.L_UP) for t in ("without", "with")}
                for t in rel:
                    rel[t].append(cache[key][t] / g - 1)
            out[f"{ds_name} {flow:g}sccm"] = {t: dict(n_within_15=int((np.abs(np.array(r)) <= 0.15).sum()), n=len(r), n_nonconverged=int(np.isnan(r).sum()),
                                                   mean=float(np.nanmean(r)), median=float(np.nanmedian(r))) for t, r in rel.items()}
            print(ds_name, flow, out[f"{ds_name} {flow:g}sccm"], flush=True)
    (ROOT / "results/phase2/holleman_absolute_flow_sens.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

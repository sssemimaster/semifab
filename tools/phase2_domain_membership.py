"""조사 (판정 아님): 영역 한정 기준 초안(규칙 A)이 기존 검증·소진 데이터셋의 어느 행을 영역 안으로 두는지 **조건만으로** 센다(성장 속도 열은 읽지 않는다).
규칙 A (결과와 무관한 근거만 사용):
 R1 웨이퍼 온도(설정값) 863.15–963.15 K : 엔진 반응 속도식의 회귀 온도 범위(Weerts 1996 CES).
 R2 입구 실란 분압 ≤ 35 Pa : Holleman & Verweij 1993 이 '기상 반응이 지배하고 균일도·간격 의존이 생기는 영역 3' 을 35 Pa 위로 정의함(본문).
 R3 총압 ≤ 133.3 Pa : Holleman 실험 총압 상한이자 엔진 회귀 압력(25–125 Pa)에 가장 가까운 정수 조건.
이전 영역 경계 초안(`docs/phase2_domain_boundary.md`, 약 70 Pa)은 모델이 틀린 지점을 본 뒤 정한 값이라 사전 등록에 쓸 수 없다.
출력: results/phase2/domain_membership_ruleA.json   실행: PYTHONPATH=src python3 tools/phase2_domain_membership.py
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TORR, MTORR = 133.322, 0.133322
T_LO, T_HI, P_SIH4_MAX, P_TOT_MAX = 863.15, 963.15, 35.0, 133.3


def load(name):
    d = yaml.safe_load(open(ROOT / f"data/datasets/{name}.yaml", encoding="utf-8"))["dataset"]
    return d, [c["name"] for c in d["columns"]], d["rows"], d.get("fixed_conditions") or {}


def conds(name):
    """(T_K, p_SiH4_Pa, p_total_Pa) 목록. 알 수 없으면 None 항목. 성장 속도 열은 쓰지 않는다."""
    d, cols, rows, fx = load(name)
    ix = {c: i for i, c in enumerate(cols)}
    out = []
    for r in rows:
        g = lambda c: r[ix[c]]  # noqa: E731
        if name == "lin1990_table5_1":
            p = g("pressure") * MTORR; out.append((g("temperature"), p, p))
        elif name == "weerts1996_fig2":
            out.append((g("temperature"), g("pressure"), g("pressure")))
        elif name in ("badgwell1992_jes_table4", "badgwell1992_jes_table5"):
            p = g("pressure") * MTORR; out.append((g("temperature_setpoint") + 273.15, g("sih4_mole_fraction") * p, p))
        elif name == "park1991_fig3":
            p = g("pressure") * MTORR; out.append((g("temperature"), p, p))
        elif name == "cobianu1997_fig1":
            out.append((g("temperature") + 273.15, g("input_sih4_pressure"), g("input_sih4_pressure")))
        elif name == "holleman1993_fig2":
            out.append((898.15, g("sih4_input_pressure"), g("total_pressure")))
        elif name in ("holleman1993_fig9", "holleman1993_fig10", "holleman1993_fig11"):
            out.append((898.15, g("sih4_partial_pressure"), g("total_pressure")))
        elif name == "holleman1993_fig5_region1":
            out.append((898.15, g("sih4_partial_pressure"), fx["total_pressure_Pa"]))
        elif name == "holleman1993_fig7":
            out.append((g("temperature") + 273.15, fx["sih4_partial_pressure_Pa"], fx["sih4_partial_pressure_Pa"] + g("h2_partial_pressure")))
        elif name in ("vandenbrekel1981_fig5_h2", "vandenbrekel1981_fig5_n2"):
            p = fx["total_pressure_torr"] * TORR; out.append((898.15, fx["sih4_mole_fraction"] * p, p))
        elif name == "vandenbrekel1981_fig6":
            p = g("total_pressure") * TORR; out.append((898.15, g("sih4_mole_fraction") * p, p))
        elif name.startswith("claassen1982"):
            T = (g("temperature") if "temperature" in ix else fx.get("temperature_degC", 625)) + 273.15
            ps = g("sih4_pressure") if "sih4_pressure" in ix else fx.get("sih4_pressure_Pa", fx.get("sih4_pressure_Pa"))
            out.append((T, ps, fx["total_pressure_Pa"]))
        elif name in ("badgwell1993_fig12", "badgwell1993_fig13"):
            p = fx["pressure_mTorr"] * MTORR; out.append((fx["temperature_setpoint_degC"] + 273.15, p, p))  # 순수 실란 가정 [확인 필요]
        elif name in ("aiche1992_ut_fig9", "aiche1992_ut_fig10"):
            p = fx["pressure_mTorr"] * MTORR; out.append((fx["temperature_setpoint_degC"] + 273.15, fx["sih4_mole_fraction"] * p, p))
        elif name in ("badgwell1992_jes_table6", "badgwell1992_jes_table7"):
            p = fx["pressure_mTorr"] * MTORR; out.append((fx["temperature_setpoint_degC"] + 273.15, p, p))  # 순수 실란 가정 [확인 필요]
        elif name == "shimizu_ecs203_fig1":
            tot = fx["sih4_flow_sccm"] + fx["n2_flow_sccm"]
            out.append((fx["temperature_degC"] + 273.15, fx["pressure_Pa"] * fx["sih4_flow_sccm"] / tot, fx["pressure_Pa"]))
        elif name == "comfort1989_fig3_h2":
            out.append((fx["temperature_degC"] + 273.15, fx["sih4_pressure_Pa"], None))
        else:
            out.append(None)
    return out


def inside(c):
    if c is None:
        return None
    T, ps, pt = c
    ok_t = T_LO <= T <= T_HI
    ok_s = ps <= P_SIH4_MAX
    ok_p = True if pt is None else pt <= P_TOT_MAX
    return ok_t and ok_s and ok_p, dict(T=ok_t, pSiH4=ok_s, ptot=ok_p)


# 기존 판정 결과(README·docs 기록, 이 규칙과 무관하게 이미 있었던 것)
PRIOR = {
    "weerts1996_fig2": "첫 판정 실패 (850 K 쪽 모델이 낮음)", "badgwell1993_fig12": "주 기준 28/30 실패 (가장자리 웨이퍼 2점)",
    "badgwell1993_fig13": "실패 (웨이퍼 안 불균일, 순위 상관 -0.10)", "aiche1992_ut_fig9": "주 기준 14/16 실패 (양 끝 2점)",
    "badgwell1992_jes_table4": "SEMATECH 28런 전부 실패 (평균 -33 %)", "holleman1993_fig5_region1": "전부 실패 (수소 억제 약 5배 강함, 영역 1 절대 속도 약 1.9배 높음)",
    "holleman1993_fig7": "전부 실패 (같은 문서)", "vandenbrekel1981_fig5_h2": "전부 실패 (3.1 대 13.7 nm/min)", "vandenbrekel1981_fig5_n2": "N2 11점 중 6점 통과(+18 %)",
}


def main():
    sp = yaml.safe_load(open(ROOT / "data/splits.yaml", encoding="utf-8"))["splits"]
    roles = {s["dataset"]: [g["role"] for g in s.get("groups", [])] for s in sp}
    res = {}
    for name, rl in roles.items():
        if not any(r in ("spent_validation", "validation_holdout", "calibration_allowed") for r in rl):
            continue
        if name.startswith("lee2015"):
            res[name] = dict(roles=rl, n=None, n_in=None, note="복사 모듈(CVD 기체 반응 영역 아님), 규칙 대상 아님")
            continue
        cs = conds(name)
        ins = [inside(c) for c in cs]
        known = [i for i in ins if i is not None]
        n_in = sum(1 for i in known if i[0])
        why = {k: sum(1 for i in known if not i[1][k]) for k in ("T", "pSiH4", "ptot")}
        res[name] = dict(roles=rl, n=len(cs), n_known=len(known), n_in=n_in, out_by=why, prior=PRIOR.get(name))
        print(f"{name:34s} {rl[0]:20s} 행 {len(cs):3d} 영역 안 {n_in:3d} 밖 사유(온도/분압/총압) {why['T']}/{why['pSiH4']}/{why['ptot']}  {PRIOR.get(name, '')}")
    (ROOT / "results/phase2/domain_membership_ruleA.json").write_text(json.dumps(dict(rule=dict(T_K=[T_LO, T_HI], pSiH4_max_Pa=P_SIH4_MAX, ptot_max_Pa=P_TOT_MAX), membership=res), indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

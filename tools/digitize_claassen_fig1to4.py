"""Claassen 1982 그림 1~4 점(표식) 읽기 → data/datasets/claassen1982_fig{1,2,3,4}_*.yaml.

픽셀 좌표는 400 dpi 쪽 이미지(pdftoppm -r 400)에서 표식 연결 성분의 무게중심으로 구했고(겹친 그림 3 의 z = 25·35 일부는
확대해 픽셀 단위로 손으로 읽음), 눈금 두 점 이상으로 로그(그림 1, 2, 4) 또는 선형(그림 3) 보정한다.
PDF 는 저장소에 넣지 않는다. 실행: python3 tools/digitize_claassen_fig1to4.py   (좌표와 보정은 이 파일의 상수)
"""
import math
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "data" / "datasets"
Z = (5, 15, 25, 35, 45)


def logcal(y1, g1, y2, g2):
    b = (y2 - y1) / (math.log10(g2) - math.log10(g1))
    return lambda y: 10 ** (math.log10(g1) + (y - y1) / b)


def logfit(pairs):
    ys = np.array([p[0] for p in pairs])
    ls = np.log10([p[1] for p in pairs])
    b, a = np.polyfit(ls, ys, 1)
    return lambda y: 10 ** ((y - a) / b)


def lincal(y1, g1, y2, g2):
    return lambda y: g1 + (y - y1) * (g2 - g1) / (y2 - y1)


# ---- 그림 1 (H2, 쪽 2): 패널 = 온도. + = 1.64 Pa, ○ = 0.82 Pa
F1 = {
    700: (logcal(544.0, 20, 733.0, 10), [554.1, 689.3, 770.5, 838.9, 877.9], [732.9, 814.7, 863.8, 891.2, 904.6]),
    625: (logcal(967.0, 4, 1154.5, 2), [977.4, 960.4, 967.6, 978.5, 1006.9], [1128.9, 1125.8, 1130.0, 1146.5, 1170.6]),
    575: (logcal(1389.0, 1, 1577.0, 0.5), [1380.4, 1376.4, 1375.4, 1370.5, 1362.6], [1555.7, 1545.2, 1542.5, 1543.1, 1543.5]),
}
# ---- 그림 2 (N2, 쪽 2): 실란 0.51 Pa
F2 = {
    625: (logcal(2184.5, 4, 2370.0, 2), [2174.9, 2218.1, 2311.6, 2362.1, 2421.1]),
    600: (logcal(2606.5, 2, 2791.5, 1), [2616.7, 2606.0, 2613.6, 2630.2, 2660.7]),
    575: (logcal(3026.5, 1, 3208.5, 0.5), [3077.4, 3037.3, 3030.6, 3043.4, 3067.3]),
}
# ---- 그림 3 (625 °C, 0.33 Pa, 선형 세로축, 쪽 3): X = 0 (+), 0.25 (●), 0.50 (×), 0.996 (○)
F3CAL = lincal(1024.0, 1.0, 788.0, 2.0)
F3 = {
    0.0: [615.7, 754.5, 910.5, 985.3, 1113.1],
    0.25: [844.0, 895.5, 953.4, 1011.0, 1080.0],
    0.50: [921.4, 944.7, 986.4, 1033.0, 1095.8],
    0.996: [992.8, 993.1, 998.3, 1019.5, 1041.8],
}
F3_UNCERTAIN = {(0.25, 35): 0.02, (0.996, 35): 0.01, (0.50, 35): 0.01, (0.996, 25): 0.01, (0.50, 25): 0.01}
# ---- 그림 4 (쪽 3, 로그): 눈금 10, 5, 2, 1 → y
F4CAL = logfit([(550.3, 10), (692.0, 5), (881.0, 2), (1021.0, 1)])
F4 = {
    ("H2", 700, 0.41): {5: [679.0, 707.7, 750.9, 846.4, 889.5], 50: [699.4, 845.2, 946.7, 1077.5, 1235.9]},
    ("N2", 625, 0.66): {5: [724.7, 741.8, 751.5, 793.5, 869.6], 50: [732.5, 758.0, 822.5, 870.8, 941.8]},
}


def r(v):
    return float(f"{v:.3g}")


def write(name, desc, locator, cols, rows, fixed, note):
    lines = ["dataset:", f"  id: {name}", "  description: >-", f"    {desc}", "  source: claassen_jcg_1982",
             f'  locator: "{locator}"', "  extraction: digitized_figure", "  checked: true", "  use: validation", "  fixed_conditions:"]
    lines += [f"    {k}: {v}" for k, v in fixed.items()]
    lines.append("  columns:")
    lines += [f'    - {{name: {n}, unit: "{u}"}}' for n, u in cols]
    lines.append("  rows:")
    lines += ["    - [" + ", ".join(str(x) for x in row) + "]" for row in rows]
    lines += ["  note: >-", f"    {note}"]
    (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    common = dict(total_pressure_Pa=70, total_flow_sccm=1000, wafers_in_boat=50, wafer_pitch_cm=1)
    rows = []
    for t, (cal, plus, circ) in F1.items():
        for z, y in zip(Z, plus):
            rows.append([1.64, t, z, r(cal(y))])
        for z, y in zip(Z, circ):
            rows.append([0.82, t, z, r(cal(y))])
    write("claassen1982_fig1_h2", "H2 캐리어, 총압 70 Pa, 1000 scc/min, 50장 보트의 웨이퍼 위치 z(cm)별 성장 속도. 실란 1.64 Pa(+)와 0.82 Pa(○), 575·625·700 °C 세 패널.",
          "J. Cryst. Growth 57(2) 그림 1, p.261 (PDF p2, 400 dpi)", [("sih4_pressure", "Pa"), ("temperature", "degC"), ("z", "cm"), ("growth_rate", "nm/min")],
          rows, common, "점(표식)만 읽음. 표식이 z = 5, 15, 25, 35, 45 cm 의 모니터 웨이퍼에만 있어 보트 끝 슬롯은 측정점이 없다. 세로 로그 눈금 두 점(패널별)으로 보정, 읽기 불확실성 약 ±1.5 %.")
    rows = []
    for t, (cal, ys) in F2.items():
        for z, y in zip(Z, ys):
            rows.append([0.51, t, z, r(cal(y))])
    write("claassen1982_fig2_n2", "N2 캐리어, 총압 70 Pa, 1000 scc/min, 50장 보트의 웨이퍼 위치별 성장 속도, 실란 0.51 Pa, 575·600·625 °C.",
          "J. Cryst. Growth 57(2) 그림 2, p.261 (PDF p2, 400 dpi)", [("sih4_pressure", "Pa"), ("temperature", "degC"), ("z", "cm"), ("growth_rate", "nm/min")],
          rows, common, "점(표식)만 읽음. 위치 z = 5~45 cm 의 5점. 세로 로그 눈금으로 보정, 읽기 불확실성 약 ±1.5 %.")
    rows = []
    for x, ys in F3.items():
        for z, y in zip(Z, ys):
            rows.append([x, z, r(F3CAL(y))])
    write("claassen1982_fig3_mix", "H2+N2 혼합, X = p_H2/p_tot, 625 °C, 실란 0.33 Pa, 총압 70 Pa, 1000 scc/min, 50장 보트의 위치별 성장 속도. X = 0(+), 0.25(●), 0.50(×), 0.996(○).",
          "J. Cryst. Growth 57(2) 그림 3, p.261 (PDF p3, 400 dpi)", [("X", "1"), ("z", "cm"), ("growth_rate", "nm/min")],
          rows, dict(common, sih4_pressure_Pa=0.33, temperature_degC=625), "점(표식)만 읽음. 선형 세로축(1, 2, 3 nm/min) 두 눈금으로 보정, 읽기 불확실성 약 ±0.01 nm/min. z = 25·35 cm 에서 표식이 서로 겹쳐 확대해 픽셀 단위로 나눠 읽었고 그 점들은 약 ±0.02 nm/min(X = 0.25, z = 35) 또는 ±0.01 이다.")
    rows = []
    for (car, t, p), d in F4.items():
        for n, ys in d.items():
            for z, y in zip(Z, ys):
                rows.append([p, t, n, z, r(F4CAL(y))])
    write("claassen1982_fig4_wafers", "50장(+)과 5장(●) 보트의 위치별 성장 속도. SiH4-H2 700 °C 실란 0.41 Pa, SiH4-N2 625 °C 실란 0.66 Pa, 총압 70 Pa, 1000 scc/min.",
          "J. Cryst. Growth 57(2) 그림 4, p.261 (PDF p3, 400 dpi)", [("sih4_pressure", "Pa"), ("temperature", "degC"), ("n_wafers", "1"), ("z", "cm"), ("growth_rate", "nm/min")],
          rows, dict(total_pressure_Pa=70, total_flow_sccm=1000, wafer_pitch_cm=1),
          "캐리어는 온도로 구분(700 °C = H2, 625 °C = N2). 점(표식)만 읽음. 세로 로그 눈금 4점(10, 5, 2, 1)을 최소제곱으로 맞춰 보정. 오른쪽 패널 z = 5 의 ●와 +는 서로 겹쳐 픽셀 단위로 나눠 읽었다. 5장 곡선의 웨이퍼 배치(슬롯 5, 15, ...)는 사전 등록의 가정이다.")


if __name__ == "__main__":
    main()

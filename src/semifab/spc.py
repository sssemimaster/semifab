"""관리도와 run-to-run 보정의 계산식 (docs/phase5k_preregistration.md Q5).

- 개별값·이동 범위(I-MR): 관리 한계 = 평균 ± 2.66 × 평균 이동 범위, 이동 범위 상한 3.267 × 평균 이동 범위(n = 2 의 표준 상수).
- 웨스턴 일렉트릭 규칙 4개. 되돌리는 번호는 위반이 완성된 점.
- EWMA 시간 보정: 추정 속도 r̂ ← λ·(잰 두께/시간) + (1−λ)·r̂, 다음 시간 = 목표/r̂ (US 6161054 가 설명한 방식).
"""

from __future__ import annotations

import numpy as np

D2, E2, D4 = 1.128, 2.66, 3.267
RULES = ("1점이 3σ 밖", "연속 3점 중 2점이 같은 쪽 2σ 밖", "연속 5점 중 4점이 같은 쪽 1σ 밖", "연속 8점이 가운데선 같은 쪽")


def imr_limits(x) -> dict:
    x = np.asarray(x, dtype=float)
    if len(x) < 2:
        raise ValueError("기준 자료가 2점 이상 필요합니다")
    mr = np.abs(np.diff(x))
    m, b = float(x.mean()), float(mr.mean())
    return {"center": m, "sigma": b / D2, "ucl": m + E2 * b, "lcl": m - E2 * b, "mr_center": b, "mr_ucl": D4 * b}


def western_electric(x, center: float, sigma: float) -> dict[int, list[int]]:
    """{규칙 번호 1–4: [점 번호(0부터)]}."""
    z = (np.asarray(x, dtype=float) - center) / sigma if sigma > 0 else np.zeros(len(x))
    hit: dict[int, list[int]] = {1: [], 2: [], 3: [], 4: []}
    for i in range(len(z)):
        if abs(z[i]) > 3.0:
            hit[1].append(i)
        for rule, n, k, lim in ((2, 3, 2, 2.0), (3, 5, 4, 1.0), (4, 8, 8, 0.0)):
            if i + 1 < n:
                continue
            w = z[i + 1 - n:i + 1]
            if (w > lim).sum() >= k or (w < -lim).sum() >= k:
                hit[rule].append(i)
    return hit


def ewma_time_control(rates, target: float, rate0: float, lam: float, noise=None) -> dict:
    """rates: 런마다 실제 속도(nm/s). 반환: 시간, 실제 두께, 잰 두께, 추정 속도."""
    n = len(rates)
    noise = np.zeros(n) if noise is None else np.asarray(noise, dtype=float)
    est, t, true, meas, hist = float(rate0), [], [], [], []
    for r, e in zip(rates, noise):
        tk = target / est
        th = r * tk
        m = th * (1.0 + e)
        t.append(tk)
        true.append(th)
        meas.append(m)
        est = lam * (m / tk) + (1.0 - lam) * est
        hist.append(est)
    return {"time_s": t, "true_nm": true, "measured_nm": meas, "rate_est": hist}


def cpk(x, lsl: float, usl: float) -> float:
    x = np.asarray(x, dtype=float)
    s = float(x.std(ddof=1))
    return float(min(usl - x.mean(), x.mean() - lsl) / (3.0 * s)) if s > 0 else float("inf")

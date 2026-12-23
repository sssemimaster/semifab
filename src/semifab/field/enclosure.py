"""원판 두 장과 그 사이 원통 띠로 닫힌 틈의 고리별 직접 교환 면적.

동축 원판 형태계수(semifab.radiation, [검증된 물리식])의 차로 고리 사이 교환 면적을 정확히 구한다.
S[i, j] = A_i F_ij [m²] 는 대칭이고 행 합이 A_i 다. 순서: 아래 면 고리 nr 개, 위 면 고리 nr 개, 옆 띠 1개.
"""

from __future__ import annotations

import numpy as np


def disk_exchange(ra, rb, h: float) -> np.ndarray:
    """반지름 ra, rb 인 동축 원판(간격 h)의 교환 면적 π ra² F(ra→rb). 0 반지름은 0."""
    ra, rb = np.broadcast_arrays(np.asarray(ra, dtype=float), np.asarray(rb, dtype=float))
    s = ra * ra + rb * rb + h * h
    # F = (X − √(X² − 4(rb/ra)²))/2 에 π ra² 을 곱한 꼴. 뺄셈 오차를 줄이려고 켤레로 쓴다
    return 2.0 * np.pi * (ra * rb) ** 2 / (s + np.sqrt(np.maximum(s * s - 4.0 * (ra * rb) ** 2, 0.0)))


def ring_edges(R: float, nr: int) -> np.ndarray:
    """고리 경계. 관 벽 복사는 가장자리에서 틈 높이(6 mm 안팎)만큼만 들어오므로 가장자리로 갈수록 촘촘하게 나눈다(12개면 바깥 고리 1.9 mm)."""
    return R * (1.0 - (1.0 - np.arange(nr + 1) / nr) ** 1.75)


def exchange_matrix(R: float, h: float, nr: int) -> tuple[np.ndarray, np.ndarray]:
    """(S, A)."""
    e = ring_edges(R, nr)
    G = disk_exchange(e[:, None], e[None, :], h)
    ring = G[1:, 1:] - G[:-1, 1:] - G[1:, :-1] + G[:-1, :-1]
    ring = 0.5 * (ring + ring.T)
    a = np.pi * (e[1:] ** 2 - e[:-1] ** 2)
    band = a - ring.sum(axis=1)
    ab = 2.0 * np.pi * R * h
    n = 2 * nr + 1
    S = np.zeros((n, n))
    S[:nr, nr:2 * nr] = ring
    S[nr:2 * nr, :nr] = ring
    S[:nr, -1] = S[nr:2 * nr, -1] = band
    S[-1, :nr] = S[-1, nr:2 * nr] = band
    S[-1, -1] = ab - 2.0 * band.sum()
    return S, np.concatenate((a, a, [ab]))

"""Block bootstrap (moving block, Künsch 1989) cho chuỗi ngày có tự tương quan.

Ý tưởng: lấy lại mẫu các KHỐI ngày liên tiếp (giữ cấu trúc tự tương quan trong khối), ghép đủ n ngày,
tính thống kê, lặp B lần -> khoảng tin cậy phân vị 2,5–97,5 %. Ngày thiếu (NaN) giữ nguyên vị trí và bị
bỏ qua khi tính thống kê (nan-aware). Seed cố định để tái lập.
"""
from __future__ import annotations

import numpy as np

from Source.config import SEED

BLOCK_DAYS = 14   # ~ n^(1/3) với n ≈ 2000 ngày; dùng chung mọi phân tích theo ngày
B_DEFAULT = 1000


def block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    k = int(np.ceil(n / block))
    starts = rng.integers(0, max(n - block + 1, 1), size=k)
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]


def block_bootstrap(rows: np.ndarray, stat, block: int = BLOCK_DAYS, B: int = B_DEFAULT, seed: int = SEED,
                    alpha: float = 0.05):
    """rows: mảng (n_ngày, ...) theo thứ tự thời gian. stat(rows_resampled) -> số hoặc vectơ.
    Trả về (ước lượng điểm, cận dưới, cận trên)."""
    rng = np.random.default_rng(seed)
    point = np.asarray(stat(rows), dtype=float)
    boots = np.array([stat(rows[block_indices(len(rows), block, rng)]) for _ in range(B)], dtype=float)
    lo = np.nanpercentile(boots, 100 * alpha / 2, axis=0)
    hi = np.nanpercentile(boots, 100 * (1 - alpha / 2), axis=0)
    return point, lo, hi

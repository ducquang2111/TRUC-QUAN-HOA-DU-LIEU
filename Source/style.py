"""Bảng màu và kiểu hình dùng chung – xây từ hệ HSL (kiểm chứng in xám + mù màu ở GĐ4).

Nguyên tắc: nền trung tính (S thấp, chỉ đổi L), MỘT màu nhấn đỏ đậm cho điểm cần chú ý / vượt QCVN,
một màu phụ xanh-xám cho dữ liệu MÔ HÌNH (CAMS) – luôn đi kèm nét đứt/hoa văn, không chỉ dựa vào màu.
"""
from __future__ import annotations

import colorsys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def hsl(h: float, s: float, l: float) -> str:
    """HSL (độ, %, %) -> mã hex."""
    r, g, b = colorsys.hls_to_rgb(h / 360, l / 100, s / 100)
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


HSL = {  # định nghĩa gốc – mọi màu suy ra từ đây
    "ink": (210, 10, 14), "dark": (210, 8, 30), "mid": (210, 6, 48), "light": (210, 6, 72),
    "pale": (210, 8, 88), "paper": (0, 0, 100),
    "accent": (355, 72, 38),          # nhấn / vượt QCVN
    "accent_soft": (355, 45, 78),
    "model": (205, 30, 42),           # CAMS – dữ liệu mô hình
}
C = {k: hsl(*v) for k, v in HSL.items()}
# 3 mức thứ tự: ≤ WHO · WHO–QCVN · > QCVN (độ sáng giảm dần -> đọc được khi in xám)
LEVEL_COLORS = [hsl(210, 6, 82), hsl(210, 8, 52), C["accent"]]
LEVEL_LABELS = ["≤ WHO (15)", "WHO – QCVN", "> QCVN"]
SEASON_ORDER = ["Đông", "Xuân", "Hè", "Thu"]


def setup() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.labelsize": 9, "axes.labelcolor": C["dark"],
        "axes.edgecolor": C["mid"], "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": C["dark"], "ytick.color": C["dark"], "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "axes.grid": False, "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200,
        "savefig.bbox": "tight", "axes.prop_cycle": matplotlib.cycler(color=[C["ink"], C["model"], C["mid"], C["accent"]]),
    })


def hline_thresholds(ax, qcvn=None, who=15.0, horizontal=True):
    """Vạch ngưỡng tham chiếu – nét đứt, chữ nhỏ, không lấn át dữ liệu."""
    f = ax.axhline if horizontal else ax.axvline
    f(who, color=C["mid"], lw=0.8, ls=":", zorder=1)
    if qcvn is not None:
        f(qcvn, color=C["accent"], lw=0.9, ls="--", zorder=1)

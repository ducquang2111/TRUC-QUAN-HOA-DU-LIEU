"""Hình cho báo cáo giữa kỳ (GĐ2). Chạy: python -m Source.figures_gd2

- gd2_h1_quy_trinh.png      : sơ đồ quy trình từ dữ liệu thô đến sản phẩm (Graphviz)
- gd2_h2_ngay_hop_le.png    : dòng thời gian ngày hợp lệ của 4 trạm OpenAQ (số liệu thật)
- gd2_h3_wireframe_us1.png  : phác thảo bố cục dashboard – User Story 1
- gd2_h4_wireframe_us2.png  : phác thảo bố cục dashboard – User Story 2
Wireframe chỉ minh hoạ BỐ CỤC: các hình khối không mang giá trị dữ liệu.
Mọi hình dùng thang xám + kiểu nét/hoa văn để đọc được khi in đen trắng.
"""
from __future__ import annotations

import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

from Source.config import FIGURES, MIN_HOURS_PER_DAY, OPENAQ_STATIONS, STATION_ROLES
from Source.quality_report import daily_valid

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})
INK, MID, LIGHT, PAPER = "#1f1f1f", "#7a7a7a", "#d9d9d9", "#ffffff"
ACCENT = "#b2182b"  # chỉ dùng cho điểm cần chú ý (tiền chú ý); vẫn tối khi in xám


# --------------------------------------------------------------------------- H1
def h1_process() -> str:
    dot = r'''
digraph G {
  graph [rankdir=TB, fontname="DejaVu Sans", nodesep=0.35, ranksep=0.45, bgcolor="white", pad=0.2, newrank=true];
  node  [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=10, fillcolor="#f2f2f2", color="#1f1f1f", penwidth=1.2];
  edge  [color="#555555", arrowsize=0.7];

  subgraph cluster_src { label="Nguồn (công khai)"; fontname="DejaVu Sans"; fontsize=10; style="rounded"; color="#9a9a9a";
    oaq  [label="OpenAQ archive\n(S3, csv.gz)\n4 trạm Hà Nội\nĐO ĐẠC"];
    wx   [label="Open-Meteo\nthời tiết lịch sử\n(tái phân tích)"];
    cams [label="Open-Meteo CAMS\nPM2.5 34 tỉnh\nMÔ HÌNH", style="rounded,filled,dashed"];
  }
  raw  [label="Data/raw\ngiữ nguyên\nmanifest SHA-256\n(GĐ1 ✓)", fillcolor="#d9d9d9"];
  qa   [label="Kiểm tra chất lượng\nmã thiếu, âm, kẹt,\nngoại lai, độ phủ\n(GĐ1 ✓)", fillcolor="#d9d9d9"];
  cln  [label="Làm sạch & chuẩn hoá\nUTC+7, cờ chất lượng,\nTB giờ/ngày ≥18 giờ,\nnội suy ≤3 giờ (GĐ3)"];
  proc [label="Data/processed\n+ data dictionary\n(GĐ3)"];
  eda  [label="EDA\nphân phối, chuỗi thời gian,\nphân rã mùa vụ, tương quan,\nbản đồ (GĐ3)"];
  mdl  [label="Dự báo D+1\npersistence vs\nLightGBM quantile\nrolling-origin (GĐ3)"];
  app  [label="Dashboard web\nUS1 · US2\n(GĐ4)", penwidth=2.2];
  ev   [label="Đánh giá theo\n2 User Story\n(GĐ5)"];
  {rank=same; raw; qa; cln; proc;}
  {rank=same; eda; mdl;}
  {rank=same; app; ev;}
  oaq -> raw; wx -> raw; cams -> raw;
  raw -> qa -> cln -> proc; proc -> eda; proc -> mdl; eda -> app; mdl -> app; app -> ev;
}'''
    out = FIGURES / "gd2_h1_quy_trinh.png"
    subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", str(out)], input=dot.encode(), check=True)
    return out.name


# --------------------------------------------------------------------------- H2
def h2_timeline() -> str:
    locs = list(OPENAQ_STATIONS) + [2161306]
    role_vi = {"primary": "đánh giá chính", "demo": "chỉ trình diễn", "descriptive": "mô tả lịch sử"}
    names = {7441: "7441 ĐSQ Hoa Kỳ", 2161292: "2161292 Lưu Quang Vũ",
             4946812: "4946812 Nhân Chính", 2161306: "2161306 Minh Khai"}
    names = {k: v + "\n(" + role_vi.get(STATION_ROLES.get(k, {}).get("role"), "đã loại") + ")" for k, v in names.items()}
    fig, ax = plt.subplots(figsize=(9, 3.1))
    for i, loc in enumerate(locs):
        d = daily_valid(loc)
        idx = pd.to_datetime(pd.Index(d.index))
        valid = d.values >= MIN_HOURS_PER_DAY
        partial = (d.values > 0) & ~valid
        y = len(locs) - 1 - i
        ax.vlines(idx[valid], y - 0.35, y + 0.35, color=INK, lw=0.6)
        ax.vlines(idx[partial], y - 0.35, y + 0.35, color=LIGHT, lw=0.6)
    ax.set_yticks(range(len(locs)), [names[l] for l in locs][::-1])
    ax.axvline(pd.Timestamp("2026-01-01"), color=MID, ls="--", lw=0.8)
    ax.text(pd.Timestamp("2026-01-10"), len(locs) - 0.45, "QCVN 24h: 50 → 45 µg/m³", fontsize=7, color=MID)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_ylim(-0.6, len(locs) - 0.1)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=INK, lw=3, label=f"ngày hợp lệ (≥{MIN_HOURS_PER_DAY} giờ)"),
                       Line2D([], [], color=LIGHT, lw=3, label="có dữ liệu nhưng < 18 giờ"),
                       matplotlib.patches.Patch(fc=PAPER, ec=MID, lw=0.6, label="không có dữ liệu")],
              loc="lower left", fontsize=7, frameon=False, ncol=3, bbox_to_anchor=(0, -0.42))
    fig.tight_layout()
    out = FIGURES / "gd2_h2_ngay_hop_le.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out.name


# --------------------------------------------------------------------------- wireframe helpers
def _panel(ax, x, y, w, h, title, kind=None, note=None, emphasis=False, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.01",
                                fc=PAPER, ec=INK if emphasis else MID, lw=1.6 if emphasis else 0.9,
                                ls="--" if dashed else "-"))
    ax.text(x + 0.012, y + h - 0.025, title, fontsize=8.5, weight="bold", va="top", color=INK)
    if note:
        ax.text(x + 0.012, y + 0.015, note, fontsize=6.8, color=MID, va="bottom", style="italic")
    ix, iy, iw, ih = x + 0.03, y + 0.06, w - 0.06, h - 0.14
    if kind == "bars":  # xếp hạng: thanh ngang giảm dần
        n = 8
        for k in range(n):
            ax.add_patch(Rectangle((ix, iy + ih - (k + 1) * ih / n + 0.004), iw * (1 - k / (n + 2)), ih / n * 0.6,
                                   fc=ACCENT if k == 0 else LIGHT, ec="none"))
        ax.plot([ix + iw * 0.55] * 2, [iy, iy + ih], color=INK, lw=0.8, ls=":")
    elif kind == "map":
        ax.add_patch(Rectangle((ix + iw * 0.15, iy), iw * 0.45, ih, fc=LIGHT, ec=MID, lw=0.6))
        ax.add_patch(Rectangle((ix + iw * 0.22, iy + ih * 0.62), iw * 0.14, ih * 0.16, fc=PAPER, ec=INK, lw=0.6, hatch="////"))
        ax.add_patch(Rectangle((ix + iw * 0.30, iy + ih * 0.08), iw * 0.14, ih * 0.12, fc=PAPER, ec=INK, lw=0.6, hatch="////"))
        ax.add_patch(Rectangle((ix + iw * 0.68, iy + ih * 0.55), iw * 0.25, ih * 0.4, fc=PAPER, ec=MID, lw=0.6, ls=":"))
        ax.text(ix + iw * 0.805, iy + ih * 0.75, "ô phụ:\nHoàng Sa,\nTrường Sa", fontsize=6.5, ha="center", va="center", color=MID)
    elif kind == "heat":
        r, c = 5, 12
        for i in range(r):
            for j in range(c):
                ax.add_patch(Rectangle((ix + j * iw / c, iy + i * ih / r), iw / c * 0.92, ih / r * 0.86,
                                       fc=str(0.88 - 0.6 * ((i * 7 + j * 3) % 10) / 10), ec="none"))
    elif kind == "violin":
        for k in range(4):
            cx = ix + (k + 0.5) * iw / 4
            ax.add_patch(matplotlib.patches.Ellipse((cx, iy + ih / 2), iw / 4 * 0.45, ih * 0.9, fc=LIGHT, ec=MID, lw=0.6))
            ax.plot([cx - iw / 20, cx + iw / 20], [iy + ih / 2] * 2, color=INK, lw=1)
    elif kind == "line":
        xs = np.linspace(ix, ix + iw, 60)
        ax.plot(xs, iy + ih * (0.45 + 0.25 * np.sin(np.linspace(0, 5, 60))), color=INK, lw=1)
        ax.plot([ix, ix + iw], [iy + ih * 0.62] * 2, color=MID, lw=0.8, ls="--")
    elif kind == "profile":
        xs = np.linspace(ix, ix + iw, 24)
        yy = iy + ih * (0.45 + 0.2 * np.cos(np.linspace(0, 2 * np.pi, 24)))
        ax.fill_between(xs, yy - ih * 0.12, yy + ih * 0.12, color=LIGHT, lw=0)
        ax.plot(xs, yy, color=INK, lw=1)
    elif kind == "interval":
        cy = iy + ih * 0.45
        for x0, x1, g in ((0.0, 0.25, "0.93"), (0.25, 0.6, "0.82"), (0.6, 1.0, "0.68")):
            ax.add_patch(Rectangle((ix + iw * x0, cy - ih * 0.2), iw * (x1 - x0), ih * 0.4, fc=g, ec="none"))
        ax.plot([ix + iw * 0.30, ix + iw * 0.70], [cy, cy], color=INK, lw=2)
        ax.plot([ix + iw * 0.38, ix + iw * 0.60], [cy, cy], color=INK, lw=6, solid_capstyle="butt")
        ax.plot(ix + iw * 0.48, cy, "o", ms=8, mfc=PAPER, mec=ACCENT, mew=2)
        ax.text(ix + iw * 0.48, cy + ih * 0.3, "trung vị · khoảng 80 % · 95 %", fontsize=6.5, ha="center", color=MID)
        for xx, lab in ((0.25, "WHO 15"), (0.6, "QCVN")):
            ax.text(ix + iw * xx, cy - ih * 0.33, lab, fontsize=6.5, ha="center", color=MID)
    elif kind == "levels":
        labs = ["Bình thường", "Hạn chế hoạt động kéo dài", "Chuyển hoạt động vào trong nhà"]
        for k, lab in enumerate(labs):
            yy = iy + ih * (0.72 - 0.3 * k)
            on = k == 1
            ax.add_patch(FancyBboxPatch((ix, yy), iw, ih * 0.22, boxstyle="round,pad=0.003",
                                        fc=INK if on else PAPER, ec=INK, lw=0.8))
            ax.text(ix + 0.012, yy + ih * 0.11, ("▶ " if on else "   ") + lab, fontsize=7.5, va="center",
                    color=PAPER if on else INK, weight="bold" if on else "normal")
    elif kind == "kpi":
        ax.text(x + w / 2, y + h * 0.42, "▮▮", fontsize=18, ha="center", va="center", color=INK)
    elif kind == "coverage":
        for k in range(10):
            hh = ih * (0.4 + 0.05 * (k % 3))
            ax.add_patch(Rectangle((ix + k * iw / 10, iy), iw / 10 * 0.7, hh, fc=LIGHT, ec="none"))
        ax.plot([ix, ix + iw], [iy + ih * 0.5] * 2, color=INK, lw=0.8, ls="--")


def _frame(title, subtitle):
    fig = plt.figure(figsize=(11, 7.2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(Rectangle((0.01, 0.01), 0.98, 0.98, fc=PAPER, ec=INK, lw=1))
    ax.text(0.025, 0.965, title, fontsize=13, weight="bold", va="top")
    ax.text(0.025, 0.928, subtitle, fontsize=8, color=MID, va="top")
    # thanh dữ liệu đến ngày – cố định trên mọi trang
    ax.add_patch(Rectangle((0.66, 0.925), 0.315, 0.05, fc=LIGHT, ec=INK, lw=0.8))
    ax.text(0.817, 0.95, "DỮ LIỆU ĐẾN NGÀY dd/mm/yyyy · không phải thời gian thực",
            fontsize=7.2, ha="center", va="center", weight="bold")
    ax.text(0.5, 0.012, "PHÁC THẢO BỐ CỤC – hình khối không mang giá trị dữ liệu", fontsize=7, ha="center",
            va="bottom", color=MID)
    return fig, ax


def h3_wire_us1() -> str:
    fig, ax = _frame("Trang 1 · Quản lý môi trường (User Story 1)",
                     "So sánh PM2.5 và số ngày vượt chuẩn theo khu vực, mùa, năm → ưu tiên nơi và thời điểm can thiệp")
    # bộ lọc
    for k, lab in enumerate(["Năm ▾", "Mùa ▾", "Ngưỡng: QCVN | WHO", "Nguồn: Trạm đo | CAMS (mô hình)"]):
        ax.add_patch(FancyBboxPatch((0.025 + k * 0.16, 0.86), 0.15, 0.035, boxstyle="round,pad=0.003",
                                    fc=PAPER, ec=MID, lw=0.8))
        ax.text(0.03 + k * 0.16, 0.877, lab, fontsize=7.5, va="center")
    # KPI
    for k, lab in enumerate(["Ngày vượt QCVN (trạm đo)", "Ngày vượt WHO 15", "PM2.5 TB năm vs QCVN 25",
                             "Thay đổi so với năm trước"]):
        _panel(ax, 0.025 + k * 0.24, 0.735, 0.225, 0.11, lab, kind="kpi")
    _panel(ax, 0.025, 0.31, 0.40, 0.41, "Bản đồ 34 tỉnh – PM2.5 CAMS", kind="map",
           note="Nhãn: DỮ LIỆU MÔ HÌNH · gạch chéo = tỉnh dùng chung ô CAMS", dashed=True)
    _panel(ax, 0.44, 0.31, 0.535, 0.41, "Xếp hạng tỉnh/vùng: số ngày vượt ngưỡng (CAMS, mô hình)", kind="bars",
           note="Thanh tô đậm = tỉnh đang chọn (tiền chú ý: màu) · đường chấm = mức Hà Nội thực đo", emphasis=True)
    _panel(ax, 0.025, 0.06, 0.55, 0.23, "Lịch nhiệt: ngày vượt chuẩn theo tháng × năm (trạm đo Hà Nội)", kind="heat",
           note="Thang xám đơn sắc theo độ sáng – in đen trắng vẫn đọc được")
    _panel(ax, 0.59, 0.06, 0.385, 0.23, "Phân phối theo mùa (violin + trung vị)", kind="violin",
           note="Khoảng tin cậy block bootstrap cho trung bình mùa")
    fig.savefig(FIGURES / "gd2_h3_wireframe_us1.png", dpi=170)
    plt.close(fig)
    return "gd2_h3_wireframe_us1.png"


def h4_wire_us2() -> str:
    fig, ax = _frame("Trang 2 · Y tế trường học (User Story 2)",
                     "Xem PM2.5 theo giờ và dự báo ngày mai kèm khoảng bất định → quyết định hoạt động ngoài trời")
    ax.add_patch(FancyBboxPatch((0.025, 0.86), 0.30, 0.035, boxstyle="round,pad=0.003", fc=PAPER, ec=MID, lw=0.8))
    ax.text(0.03, 0.877, "Trạm: 2161292 (hồi cứu) | 4946812 (trình diễn) ▾", fontsize=7.5, va="center")
    ax.add_patch(Rectangle((0.34, 0.855), 0.635, 0.045, fc=PAPER, ec=INK, lw=1, ls="--"))
    ax.text(0.348, 0.877, "⚠ Cảnh báo trạm (lấy từ config.STATION_ROLES): không đạt C1, C2 · thêm sau khi xem dữ liệu · "
            "thiết bị chưa xác minh · cỡ mẫu nhỏ", fontsize=6.8, va="center")
    _panel(ax, 0.025, 0.53, 0.47, 0.31, "Dự báo TB 24 giờ ngày mai", kind="interval", emphasis=True,
           note="Nền xám theo mức: ≤ WHO · ≤ QCVN · vượt QCVN (biến thứ tự)")
    _panel(ax, 0.51, 0.53, 0.465, 0.31, "Mức khuyến nghị hoạt động ngoài trời (biến thứ tự)", kind="levels",
           note="Văn bản + vị trí + độ đậm, không chỉ dựa vào màu · nội dung khuyến nghị cần chuyên môn y tế xác nhận")
    _panel(ax, 0.025, 0.28, 0.6, 0.23, "PM2.5 theo giờ – 72 giờ cuối có dữ liệu", kind="line",
           note="Đường đứt = ngưỡng tham chiếu; khoảng trống dữ liệu để trống, không nối")
    _panel(ax, 0.64, 0.28, 0.335, 0.23, "Hồ sơ giờ trong ngày (trung vị, IQR)", kind="profile",
           note="Theo mùa – chọn khung giờ ít ô nhiễm")
    _panel(ax, 0.025, 0.06, 0.95, 0.2, "Độ tin cậy mô hình (riêng từng trạm – không gộp): MAE, RMSE theo tháng · "
           "độ phủ khoảng 80/95 % thực tế vs danh nghĩa", kind="coverage",
           note="So với baseline persistence · số cặp (D, D+1) dùng để đánh giá hiển thị cạnh mỗi chỉ số")
    fig.savefig(FIGURES / "gd2_h4_wireframe_us2.png", dpi=170)
    plt.close(fig)
    return "gd2_h4_wireframe_us2.png"


def main() -> None:
    FIGURES.mkdir(exist_ok=True)
    for f in (h1_process, h2_timeline, h3_wire_us1, h4_wire_us2):
        print("->", f())


if __name__ == "__main__":
    main()

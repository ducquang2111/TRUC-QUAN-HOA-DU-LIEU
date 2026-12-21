"""GĐ5 – hình bổ sung cho báo cáo cuối kỳ.

gd5_quy_trinh.png  : quy trình hoàn chỉnh, ghi mô-đun và trạng thái thực tế.
gd5_truoc_sau.png  : hai lỗi thiết kế đã gặp và cách sửa (răng cưa histogram; trung bình năm thô bị lệch do độ phủ).
Chạy:  python -m Source.figures_gd5
"""
from __future__ import annotations

import subprocess

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

from Source.config import FIGURES, PROCESSED
from Source.style import C as COL
from Source.style import setup


def pipeline() -> str:
    n_prov = int(pd.read_parquet(PROCESSED / "cams_daily.parquet").query("kind == 'province_seat'").point_id.nunique())
    dot = r'''
digraph G {
  graph [rankdir=TB, fontname="DejaVu Sans", nodesep=0.3, ranksep=0.42, bgcolor="white", pad=0.2, newrank=true];
  node  [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=10, fillcolor="#e6e8eb", color="#202427", penwidth=1.1];
  edge  [color="#464c53", arrowsize=0.7];
  subgraph cluster_src { label="Nguồn công khai"; fontname="DejaVu Sans"; fontsize=10; style="rounded"; color="#9aa0a6";
    oaq  [label="OpenAQ archive (S3)\n4 trạm Hà Nội – ĐO ĐẠC\ndownload_openaq.py"];
    wx   [label="Open-Meteo thời tiết\n(tái phân tích)\ndownload_openmeteo.py"];
    cams [label="Open-Meteo CAMS\nPM2.5 ''' + str(n_prov) + r'''/34 tỉnh – MÔ HÌNH\ndownload_openmeteo.py", style="rounded,filled,dashed"];
    ne   [label="Natural Earth\n(góc nhìn Việt Nam)\ndownload_basemap.py"];
  }
  raw  [label="Data/raw – giữ nguyên\nSHA-256: integrity.py"];
  qa   [label="GĐ1 Chất lượng & sàng lọc trạm\nquality_report.py\n(C1–C3, mã thiếu, quy ước giờ)"];
  cln  [label="GĐ3 Làm sạch\nclean.py\nUTC+7 · cờ · ≥18 giờ · nội suy ≤3 giờ"];
  proc [label="Data/processed\n+ từ điển dữ liệu"];
  mis  [label="Dữ liệu thiếu\nmissing.py"];
  eda  [label="EDA + bất định\neda.py · uncertainty.py"];
  mdl  [label="Dự báo D+1\nmodel.py\npersistence · LightGBM · CQR"];
  app  [label="GĐ4 Dashboard\nApp/index.html · App/app.js · build_web.py", penwidth=2.4];
  acc  [label="Màu: xám + mù màu\naccessibility.py"];
  ev   [label="GĐ5 Đánh giá theo US\ngd5_numbers.py · requirements_check.py\n→ báo cáo .docx"];
  {rank=same; mis; eda; mdl;}
  {rank=same; app; acc;}
  oaq -> raw; wx -> raw; cams -> raw; ne -> raw;
  raw -> qa -> cln -> proc; proc -> mis; proc -> eda; proc -> mdl; mis -> app; eda -> app; mdl -> app; app -> acc; app -> ev; acc -> ev;
}'''
    out = FIGURES / "gd5_quy_trinh.png"
    subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", str(out)], input=dot.encode(), check=True)
    return out.name


def before_after() -> str:
    setup()
    h = pd.read_parquet(PROCESSED / "pm25_hourly.parquet", columns=["station", "pm25"])
    x = h.loc[(h.station == 7441) & h.pm25.notna(), "pm25"].to_numpy()
    d = pd.read_parquet(PROCESSED / "pm25_daily.parquet")
    d = d[d.valid & (d.station == 7441)]
    fig, ax = plt.subplots(2, 2, figsize=(10, 6.4))
    # (a) histogram bin 1 µg/m³ – răng cưa do số liệu làm tròn số nguyên
    ax[0, 0].hist(x[x <= 150], bins=np.arange(0, 151, 1), color=COL["mid"], lw=0)
    ax[0, 0].set_title("(a) TRƯỚC: histogram bin 1 µg/m³ – răng cưa giả", fontsize=9)
    ax[0, 0].set_xlabel("PM2.5 giờ (µg/m³)"); ax[0, 0].set_ylabel("số giờ")
    frac_int = float(np.mean(np.isclose(x, np.round(x))))
    ax[0, 0].text(0.98, 0.95, f"{100 * frac_int:.0f} % giá trị là số nguyên".replace(".", ","), transform=ax[0, 0].transAxes,
                  ha="right", va="top", fontsize=8, color=COL["accent"])
    # (b) mật độ hạt nhân trên thang log
    lx = np.log10(x[x > 0])
    grid = np.linspace(lx.min(), lx.max(), 300)
    ax[0, 1].fill_between(10 ** grid, gaussian_kde(lx)(grid), color=COL["pale"], lw=0)
    ax[0, 1].plot(10 ** grid, gaussian_kde(lx)(grid), color=COL["ink"], lw=1.2)
    ax[0, 1].set_xscale("log"); ax[0, 1].set_yticks([]); ax[0, 1].set_ylim(bottom=0)
    ax[0, 1].set_title("(b) SAU: mật độ hạt nhân trên thang log10", fontsize=9)
    ax[0, 1].set_xlabel("PM2.5 giờ (µg/m³, thang log)")
    # (c) trung bình năm thô – lệch vì năm thiếu tháng
    raw = d.groupby("year").agg(mean=("pm25_mean", "mean"), months=("month", "nunique"))
    ax[1, 0].bar(raw.index, raw["mean"], color=[COL["light"] if m < 12 else COL["mid"] for m in raw["months"]], lw=0)
    for y, r in raw.iterrows():
        ax[1, 0].text(y, r["mean"] + 1, f"{int(r['months'])} th", ha="center", fontsize=7)
    ax[1, 0].set_title("(c) TRƯỚC: TB năm thô (số trên cột = số tháng có dữ liệu)", fontsize=9)
    ax[1, 0].set_ylabel("µg/m³")
    # (d) chỉ năm có mọi tháng ≥ 10 ngày – trung bình cân bằng theo tháng + KTC
    import json
    yr = json.loads((PROCESSED / "gd3_eda.json").read_text(encoding="utf-8"))["week_month_year"]["year"]
    ok = {int(k): v for k, v in yr.items() if not v.get("skipped")}
    for y, v in ok.items():
        ax[1, 1].errorbar(y, v["mean_balanced"], yerr=[[v["mean_balanced"] - v["ci"][0]], [v["ci"][1] - v["mean_balanced"]]],
                          fmt="o", color=COL["ink"], capsize=3)
    for y, v in yr.items():
        if v.get("skipped"):
            ax[1, 1].plot(int(y), v["raw_mean_biased"], "o", mfc="none", mec=COL["light"])
    ax[1, 1].set_title("(d) SAU: chỉ ước lượng năm đủ 12 tháng × ≥10 ngày, KTC 95 %", fontsize=9)
    ax[1, 1].set_xlim(ax[1, 0].get_xlim()); ax[1, 1].set_ylim(ax[1, 0].get_ylim())
    for a in ax.ravel():
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = FIGURES / "gd5_truoc_sau.png"
    fig.savefig(out); plt.close(fig)
    return out.name


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    print(pipeline(), before_after())


if __name__ == "__main__":
    main()

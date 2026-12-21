"""GĐ4 – hình Plotly cho dashboard. Bảng màu lấy từ Source/style.py (HSL).

Nguyên tắc: thang xám + MỘT màu nhấn (đỏ đậm) cho đối tượng đang chọn / vượt QCVN;
dữ liệu mô hình CAMS dùng hoa văn gạch chéo hoặc nét đứt – không chỉ dựa vào màu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from Source.dash_data import MODEL_LABEL, SEASONS, vn
from Source.style import C as COL
from Source.style import LEVEL_COLORS, hsl

FONT = "Arial, Helvetica, sans-serif"
GREYS = [[0, hsl(210, 6, 95)], [0.5, hsl(210, 6, 62)], [1, hsl(210, 10, 14)]]   # đơn sắc theo độ sáng


def _base(fig: go.Figure, title: str, h: int = 360, subtitle: str | None = None) -> go.Figure:
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:11px;color:{COL['mid']}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0, xanchor="left", font=dict(size=14, color=COL["ink"])),
                      font=dict(family=FONT, size=12, color=COL["dark"]), height=h,
                      paper_bgcolor="white", plot_bgcolor="white", margin=dict(l=10, r=10, t=(62 + 16 * t.count("<br>") - 16 if subtitle else 40), b=10),
                      hoverlabel=dict(bgcolor="white", font_family=FONT), showlegend=False)
    fig.update_xaxes(showgrid=False, linecolor=COL["light"], ticks="outside", tickcolor=COL["light"], zeroline=False)
    fig.update_yaxes(showgrid=False, linecolor=COL["light"], ticks="outside", tickcolor=COL["light"], zeroline=False)
    return fig


# ------------------------------------------------------------------ US1
def _rings(geom: dict) -> list[list]:
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [ring for poly in polys for ring in poly[:1]]          # chỉ vành ngoài (đảo nhỏ không có lỗ đáng kể)


def _poly_xy(features: list[dict]) -> tuple[list, list]:
    xs, ys = [], []
    for f in features:
        for ring in _rings(f["geometry"]):
            xs += [c[0] for c in ring] + [None]
            ys += [c[1] for c in ring] + [None]
    return xs, ys


def fig_map(rank: pd.DataFrame, basemap: dict, selected: str, metric_label: str) -> go.Figure:
    """Bản đồ vẽ trên trục Descartes (không cần tải topojson từ Internet – chạy được offline).
    Tỉ lệ trục y/x = 1/cos(16°) xấp xỉ phép chiếu đẳng góc cho vùng vĩ độ Việt Nam."""
    fig = go.Figure()
    others = [f for f in basemap["features"] if f["id"] != "VNM"]
    vnf = [f for f in basemap["features"] if f["id"] == "VNM"]
    x, y = _poly_xy(others)
    fig.add_trace(go.Scatter(x=x, y=y, fill="toself", fillcolor=COL["pale"], line=dict(color="white", width=0.6),
                             mode="lines", hoverinfo="skip"))
    x, y = _poly_xy(vnf)
    fig.add_trace(go.Scatter(x=x, y=y, fill="toself", fillcolor="#f4f5f6", line=dict(color=COL["mid"], width=0.8),
                             mode="lines", hoverinfo="skip"))
    vmax = max(40.0, float(rank["share"].max()))
    size = 6 + 16 * np.sqrt(rank["share"].clip(lower=0) / vmax)
    hover = [f"<b>{r.province}</b> ({r.region})<br>{metric_label}: {vn(r.share)} % ({int(r.n_exceed)}/{int(r.n_days)} ngày)"
             f"<br>PM2.5 TB: {vn(r.mean)} µg/m³<br><i>CAMS – mô hình</i>"
             + (f"<br>* dùng chung ô lưới với {r.shares_with}" if r.shared_prov else "") for r in rank.itertuples()]
    fig.add_trace(go.Scatter(x=rank["lon"], y=rank["lat"], mode="markers", hovertext=hover, hoverinfo="text", customdata=rank["province"],
                             selected=dict(marker=dict(opacity=0.95)), unselected=dict(marker=dict(opacity=0.95)),
                             marker=dict(size=size, color=rank["share"], colorscale=GREYS, cmin=0, cmax=vmax,
                                         line=dict(color=COL["ink"], width=0.6), opacity=0.95,
                                         colorbar=dict(title=dict(text="% ngày", side="top"), thickness=10, len=0.4,
                                                       x=0.97, y=0.3, ticksuffix=" %"))))
    sh = rank[rank["shared_prov"]]
    fig.add_trace(go.Scatter(x=sh["lon"], y=sh["lat"], mode="markers+text", text=["*"] * len(sh), textposition="top right",
                             textfont=dict(size=15, color=COL["ink"]), hoverinfo="skip",
                             marker=dict(size=size[sh.index] + 9, symbol="circle-open", color=COL["ink"], line=dict(width=1))))
    s = rank[rank["province"] == selected]
    if len(s):
        fig.add_trace(go.Scatter(x=s["lon"], y=s["lat"], mode="markers+text", text=[selected], textposition="middle left",
                                 textfont=dict(color=COL["accent"], size=12), hoverinfo="skip",
                                 marker=dict(size=size[s.index] + 7, symbol="circle-open", color=COL["accent"], line=dict(width=2.5))))
    for name, lon, lat, box in (("QĐ. Hoàng Sa<br>(Việt Nam)", 111.95, 17.75, (110.9, 113.0, 15.6, 17.3)),
                                ("QĐ. Trường Sa<br>(Việt Nam)", 114.25, 12.25, (111.5, 117.0, 7.6, 11.6))):
        fig.add_shape(type="rect", x0=box[0], x1=box[1], y0=box[2], y1=box[3], line=dict(color=COL["mid"], width=0.8, dash="dash"))
        fig.add_annotation(x=lon, y=lat, text=name, showarrow=False, font=dict(size=10, color=COL["dark"]))
    _base(fig, "Bản đồ % ngày vượt ngưỡng – CAMS (dữ liệu mô hình)", h=580,
          subtitle="Kích thước, độ đậm = % ngày vượt · * = dùng chung ô lưới CAMS với tỉnh khác<br>Vòng đỏ = tỉnh đang chọn · bấm vào một điểm để chọn tỉnh")
    fig.update_xaxes(range=[101.5, 118.0], visible=False)
    fig.update_yaxes(range=[7.3, 23.6], visible=False, scaleanchor="x", scaleratio=1 / np.cos(np.radians(16)))
    fig.update_layout(margin=dict(l=0, r=0, t=75, b=0))
    return fig


def fig_rank(rank: pd.DataFrame, selected: str, measured: tuple[float, int, int] | None, metric_label: str,
             by_region: bool = False) -> go.Figure:
    df = rank.iloc[::-1]
    key = "region" if by_region else "province"
    ylab = df["region"] if by_region else df["label"]
    colors = [COL["accent"] if (not by_region and p == selected) else COL["light"] for p in df[key]]
    hover = ([f"<b>{r.region}</b><br>{vn(r.share)} % (TB {r.n_cells} ô lưới / {r.n_prov} tỉnh)" for r in df.itertuples()] if by_region else
             [f"<b>{r.label}</b><br>{vn(r.share)} % ({int(r.n_exceed)}/{int(r.n_days)} ngày)" for r in df.itertuples()])
    fig = go.Figure(go.Bar(x=df["share"], y=ylab, orientation="h", marker=dict(color=colors, line=dict(width=0),
                                                                              pattern=dict(shape="/", fgcolor="white", size=7, solidity=0.3, fillmode="overlay")),
                           text=[f"{vn(v)} %" for v in df["share"]], textposition="outside", cliponaxis=False,
                           textfont=dict(size=10, color=COL["dark"]), hovertext=hover, hoverinfo="text",
                           customdata=None if by_region else df["province"],
                           selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    if measured is not None and not np.isnan(measured[0]):
        v, n, st = measured
        fig.add_vline(x=v, line=dict(color=COL["ink"], width=1.2, dash="dot"))
        fig.add_annotation(x=v, y=0, yref="paper", text=f"┆ Hà Nội THỰC ĐO (trạm {st}): {vn(v)} % · {n} ngày",
                           showarrow=False, xanchor="left", yanchor="top", yshift=-28, font=dict(size=10, color=COL["ink"]))
    n = len(df)
    _base(fig, ("Xếp hạng vùng" if by_region else "Xếp hạng tỉnh") + f": {metric_label} – CAMS (mô hình)",
          h=max(300, 22 * n + 140),
          subtitle=("Mỗi ô lưới CAMS chỉ tính một lần trong vùng" if by_region else
                    "* = dùng chung ô lưới CAMS với tỉnh khác · thanh gạch chéo = dữ liệu mô hình · bấm vào thanh để chọn tỉnh"))
    fig.update_xaxes(title=None, ticksuffix=" %", range=[0, max(5, float(df["share"].max()) * 1.18)])
    fig.update_layout(margin=dict(l=10, r=10, t=60, b=50))
    fig.update_yaxes(ticks="", tickfont=dict(size=11))
    return fig


def fig_heatmap(k: pd.DataFrame, n: pd.DataFrame, source_label: str, metric_label: str, is_model: bool) -> go.Figure:
    share = 100 * k / n
    share = share.where(n >= 10)            # < 10 ngày hợp lệ: để trống
    txt = np.where(n.fillna(0).to_numpy() >= 10, (k.fillna(0).astype(int).astype(str) + "/" + n.fillna(0).astype(int).astype(str)).to_numpy(), "")
    fig = go.Figure(go.Heatmap(z=share.to_numpy(), x=[f"T{m}" for m in share.columns], y=[str(y) for y in share.index],
                               colorscale=GREYS, zmin=0, zmax=100, text=txt, texttemplate="%{text}", textfont=dict(size=9),
                               xgap=2, ygap=2, hovertemplate="Năm %{y}, %{x}: %{z:.0f} % (%{text} ngày)<extra></extra>",
                               colorbar=dict(title="% ngày", thickness=10, ticksuffix=" %")))
    _base(fig, f"Lịch nhiệt tháng × năm: {metric_label} – {source_label}", h=max(260, 34 * len(share) + 120),
          subtitle=("CAMS – DỮ LIỆU MÔ HÌNH · " if is_model else "Số đo trạm · ") +
          "ô ghi số ngày vượt / số ngày hợp lệ<br>Ô trống = < 10 ngày hợp lệ (không đủ để so sánh)")
    fig.update_yaxes(autorange="reversed", type="category", ticks="")
    fig.update_xaxes(ticks="", side="bottom")
    return fig


def fig_violin(df: pd.DataFrame, stats: pd.DataFrame, limit_note: str, source_label: str, is_model: bool) -> go.Figure:
    fig = go.Figure()
    for s in SEASONS:
        x = df.loc[df["season"] == s, "v"]
        if len(x):
            fig.add_trace(go.Violin(x=[s] * len(x), y=x, name=s, line=dict(color=COL["model"] if is_model else COL["mid"], width=1),
                                    fillcolor=hsl(205, 30, 90) if is_model else COL["pale"], opacity=1, points=False, spanmode="hard", width=0.8,
                                    meanline_visible=False, box_visible=False, hoverinfo="skip"))
    st = stats.dropna(subset=["mean"])
    fig.add_trace(go.Scatter(x=st["season"], y=st["mean"], mode="markers", marker=dict(color=COL["ink"], size=8),
                             error_y=dict(type="data", symmetric=False, array=st["hi"] - st["mean"], arrayminus=st["mean"] - st["lo"],
                                          color=COL["ink"], thickness=1.5, width=6),
                             hovertext=[f"{r.season}: TB {vn(r.mean)} [{vn(r.lo)}; {vn(r.hi)}] · trung vị {vn(r.median)} · n = {r.n}" for r in st.itertuples()],
                             hoverinfo="text"))
    fig.add_trace(go.Scatter(x=stats["season"], y=stats["median"], mode="markers", marker=dict(symbol="line-ew", size=26,
                             line=dict(color=COL["accent"], width=2)), hoverinfo="skip"))
    fig.add_hline(y=15, line=dict(color=COL["mid"], width=0.8, dash="dot"), annotation_text="WHO 15",
                  annotation_position="top left", annotation_font_size=9)
    _base(fig, f"Phân phối PM2.5 ngày theo mùa – {source_label}", h=380,
          subtitle=("CAMS – DỮ LIỆU MÔ HÌNH (nền xanh xám) · " if is_model else "") +
          f"chấm đen = trung bình + KTC 95 % (bootstrap khối 14 ngày)<br>gạch đỏ = trung vị · {limit_note}")
    fig.update_yaxes(title="µg/m³ (TB ngày)", rangemode="tozero")
    fig.update_xaxes(categoryorder="array", categoryarray=SEASONS)
    return fig


# ------------------------------------------------------------------ US2
def fig_forecast(card: dict) -> go.Figure:
    top = max(card["hi95"] * 1.12, card["limit"] * 1.6)
    fig = go.Figure()
    bands = [(0, card["who"], LEVEL_COLORS[0], f"≤ WHO {int(card['who'])}"),
             (card["who"], card["limit"], hsl(210, 6, 70), f"WHO – QCVN {int(card['limit'])}"),
             (card["limit"], top, hsl(210, 8, 52), f"> QCVN {int(card['limit'])}")]
    for x0, x1, c, lab in bands:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=0, y1=1, fillcolor=c, line_width=0, layer="below")
        fig.add_annotation(x=(x0 + x1) / 2, y=-0.02, yref="y", text=lab, showarrow=False, yanchor="top",
                           font=dict(size=11, color=COL["ink"]))
    fig.add_trace(go.Scatter(x=[card["lo95"], card["hi95"]], y=[0.5, 0.5], mode="lines", line=dict(color=COL["ink"], width=2),
                             hoverinfo="text", hovertext=f"95 %: {vn(card['lo95'])}–{vn(card['hi95'])} µg/m³"))
    fig.add_trace(go.Scatter(x=[card["lo80"], card["hi80"]], y=[0.5, 0.5], mode="lines", line=dict(color=COL["ink"], width=14),
                             hoverinfo="text", hovertext=f"80 %: {vn(card['lo80'])}–{vn(card['hi80'])} µg/m³"))
    fig.add_trace(go.Scatter(x=[card["median"]], y=[0.5], mode="markers", hoverinfo="text",
                             hovertext=f"Trung vị {vn(card['median'])} µg/m³",
                             marker=dict(size=20, color="white", line=dict(color=COL["accent"], width=4))))
    fig.add_trace(go.Scatter(x=[card["persistence"]], y=[0.82], mode="markers+text", text=["persistence"],
                             textposition="middle right", textfont=dict(size=10, color=COL["dark"]), hoverinfo="text",
                             hovertext=f"Persistence (TB 24 h trước 20:00): {vn(card['persistence'])}",
                             marker=dict(symbol="triangle-down", size=10, color=COL["model"])))
    for v, lab in ((card["lo95"], "95 %"), (card["lo80"], "80 %"), (card["median"], f"<b>{vn(card['median'])}</b>"), (card["hi80"], "80 %"), (card["hi95"], "95 %")):
        fig.add_annotation(x=v, y=0.2, text=lab if lab.startswith("<b>") else f"{vn(v)}", showarrow=False, font=dict(size=10, color=COL["ink"]))
    _base(fig, f"Dự báo PM2.5 trung bình 24 h ngày {card['target']:%d/%m/%Y} – trạm {card['station']}", h=270,
          subtitle=f"Phát hành {card['issue']} · vòng đỏ = trung vị<br>Thanh đậm = khoảng 80 % · đường mảnh = khoảng 95 % (đã hiệu chỉnh CQR)")
    fig.update_xaxes(range=[0, top], title="µg/m³", showline=False)
    fig.update_yaxes(range=[-0.25, 1], visible=False)
    return fig


def fig_last_hours(s: pd.Series, limit: float, station: int) -> go.Figure:
    fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines+markers", connectgaps=False,
                               line=dict(color=COL["ink"], width=1.6), marker=dict(size=3, color=COL["ink"]),
                               hovertemplate="%{x|%H:00 %d/%m}: %{y:.1f} µg/m³<extra></extra>"))
    fig.add_hline(y=limit, line=dict(color=COL["accent"], width=1, dash="dash"))
    n_miss = int(s.isna().sum())
    _base(fig, f"PM2.5 theo giờ – 72 giờ cuối có dữ liệu (trạm {station})", h=320,
          subtitle=f"Khoảng trống không nối ({n_miss}/72 giờ thiếu) · UTC+7, mỗi điểm = giờ bắt đầu<br>"
                   f"<span style='color:{COL['accent']}'>Nét đứt = QCVN 24 h ({int(limit)}): tham chiếu cho TB ngày, không phải ngưỡng giờ</span>")
    fig.update_yaxes(title="µg/m³", rangemode="tozero")
    fig.update_xaxes(tickformat="%H:00<br>%d/%m")
    return fig


def fig_profile(p: pd.DataFrame, window: tuple[int, int], season: str, n_days: int, note: str = "") -> go.Figure:
    fig = go.Figure()
    fig.add_vrect(x0=window[0] - 0.5, x1=window[1] - 0.5, fillcolor=hsl(355, 60, 75), opacity=0.35, line_width=0, layer="above")
    fig.add_trace(go.Scatter(x=list(p.index) + list(p.index[::-1]), y=list(p["q75"]) + list(p["q25"][::-1]), fill="toself",
                             fillcolor=COL["pale"], line=dict(width=0), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=p.index, y=p["median"], mode="lines", line=dict(color=COL["ink"], width=2),
                             hovertemplate="%{x}:00 – trung vị %{y:.1f} µg/m³<extra></extra>"))
    _base(fig, f"Hồ sơ giờ trong ngày – mùa: {season}", h=300,
          subtitle=f"Đường = trung vị, dải = IQR · {n_days} ngày có số đo<br><span style='color:{COL['accent']}'>Vùng đỏ nhạt = 3 giờ "
                   f"thấp nhất trong 6–18 h: {window[0]}:00–{window[1]}:00</span>" + (f"<br>{note}" if note else ""))
    fig.update_xaxes(title="giờ (bắt đầu, UTC+7)", dtick=3, range=[-0.5, 23.5])
    fig.update_yaxes(title="µg/m³", rangemode="tozero")
    return fig


def fig_monthly_errors(g: pd.DataFrame, station: int) -> go.Figure:
    fig = go.Figure()
    small = g["n"] < 10
    fig.add_trace(go.Scatter(x=g["month"], y=g["mae_pers"], mode="markers", name="persistence",
                             marker=dict(symbol="circle-open", size=9, color=COL["model"], line=dict(width=2)),
                             customdata=g["n"], hovertemplate="%{x|%m/%Y} persistence: %{y:.1f} (n = %{customdata})<extra></extra>"))
    fig.add_trace(go.Scatter(x=g["month"], y=g["mae_model"], mode="markers", name="LightGBM",
                             marker=dict(size=8, color=[COL["light"] if s_ else COL["ink"] for s_ in small]),
                             customdata=g["n"], hovertemplate="%{x|%m/%Y} LightGBM: %{y:.1f} (n = %{customdata})<extra></extra>"))
    _base(fig, f"Sai số tuyệt đối trung bình theo tháng – trạm {station} (không gộp trạm)", h=320,
          subtitle="Chấm đặc = LightGBM (nhạt: tháng < 10 ngày kiểm định – kém tin cậy) · vòng rỗng = persistence · rê chuột xem n")
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15, x=0, xanchor="left", yanchor="top"),
                      margin=dict(l=10, r=10, t=60, b=40))
    fig.update_xaxes(tickformat="%m/%Y")
    fig.update_yaxes(title="MAE (µg/m³)", rangemode="tozero")
    return fig


def fig_coverage(cov: pd.DataFrame, station: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[75, 100, 100, 75], y=[70, 95, 105, 80], mode="lines", fill="toself", fillcolor=COL["pale"],
                             line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=[75, 100], y=[75, 100], mode="lines", line=dict(color=COL["mid"], dash="dot", width=1),
                             hoverinfo="skip", showlegend=False))
    styles = [(COL["model"], "square", "dash"), (COL["mid"], "circle-open", "dot"), (COL["ink"], "circle", "solid")]
    for i, ((_, r), (c, sym, dash)) in enumerate(zip(cov.iterrows(), styles)):
        fig.add_trace(go.Scatter(x=[80, 95], y=[r["80"], r["95"]], mode="lines+markers+text" if i == 2 else "lines+markers",
                                 name=r["phương pháp"], hovertemplate="%{y:.1f} %<extra>" + r["phương pháp"] + "</extra>",
                                 line=dict(color=c, dash=dash, width=1.6), marker=dict(symbol=sym, size=9, color=c, line=dict(width=2, color=c)),
                                 text=[f"{vn(r['80'])}", f"{vn(r['95'])}"], textposition="middle right", textfont=dict(size=9)))
    _base(fig, f"Độ phủ thực tế vs danh nghĩa – trạm {station}", h=320,
          subtitle="Trục ngang: độ phủ danh nghĩa · dải xám = ±5 điểm % (tiêu chí US2(b))")
    fig.update_layout(showlegend=True, legend=dict(orientation="v", x=0, y=-0.2, xanchor="left", yanchor="top", font=dict(size=10)),
                      margin=dict(l=10, r=30, t=60, b=90), height=380)
    fig.update_xaxes(range=[75, 100], tickvals=[80, 95], ticksuffix=" %")
    fig.update_yaxes(range=[50, 100], title="thực tế (%)")
    return fig

"""GĐ3 – EDA: phân phối, chuỗi thời gian, phân rã mùa vụ, hồ sơ theo giờ/thứ/tháng/năm (có KTC block bootstrap),
tương quan với thời tiết (KHÔNG suy luận nhân quả), số ngày vượt chuẩn, bản đồ CAMS (dữ liệu mô hình).

Chạy: python -m Source.eda   ->  Figures/gd3_eda_*.png, Data/processed/gd3_eda.json
"""
from __future__ import annotations

import json

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from Source.config import FIGURES, LOCAL_TZ, PROCESSED, QCVN_24H_BEFORE_2026, RAW, SEED, STATION_ROLES, WHO_24H
from Source.style import C as COL
from Source.style import SEASON_ORDER, setup
from Source.uncertainty import BLOCK_DAYS, block_bootstrap

ST = [7441, 2161292, 4946812]
NAME = {7441: "7441 ĐSQ Hoa Kỳ", 2161292: "2161292 Lưu Quang Vũ", 4946812: "4946812 Nhân Chính"}
LS = {7441: "-", 2161292: "--", 4946812: ":"}
OUT: dict = {"block_days": BLOCK_DAYS, "seed": SEED}
WX_POINT = {7441: "OAQ7441", 2161292: "OAQ2161292", 4946812: "OAQ2161292"}


def save(fig, name):
    fig.savefig(FIGURES / name)
    plt.close(fig)
    return name


def qcvn_step(ax, start, end):
    """Đường ngưỡng QCVN theo thời gian: 50 đến 31/12/2025, 45 từ 01/01/2026."""
    sw = pd.Timestamp("2026-01-01")
    xs = [start, min(end, sw)]
    ax.plot(xs, [50, 50], color=COL["accent"], lw=0.9, ls="--")
    if end > sw:
        ax.plot([sw, end], [45, 45], color=COL["accent"], lw=0.9, ls="--")


# =========================================================================== 1. phân phối
def fig_distribution(h, d):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    grid = np.linspace(0, np.log10(600), 300)
    res = {}
    for st in ST:
        x = h.loc[h.station == st, "pm25"].dropna()
        x = x[x > 0]
        # trạm 7441 ghi số nguyên -> histogram log có răng cưa ở giá trị nhỏ; dùng KDE trên log10 (bw Scott)
        kde = stats.gaussian_kde(np.log10(x))
        axes[0].plot(10 ** grid, kde(grid), color=COL["ink"], ls=LS[st], lw=1.3, label=NAME[st])
        y = np.sort(d.loc[(d.station == st) & d.valid, "pm25_mean"].values)
        axes[1].step(y, np.arange(1, len(y) + 1) / len(y), where="post", color=COL["ink"], ls=LS[st], lw=1.2, label=NAME[st])
        dd = d[(d.station == st) & d.valid]
        res[st] = {"n_hours": int(len(x)), "hourly_median": round(float(x.median()), 1), "hourly_p95": round(float(x.quantile(.95)), 1),
                   "n_days": int(len(dd)), "daily_median": round(float(dd.pm25_mean.median()), 1),
                   "share_days_gt_50_pct": round(100 * float((dd.pm25_mean > 50).mean()), 1),
                   "share_days_gt_who_pct": round(100 * float((dd.pm25_mean > WHO_24H).mean()), 1),
                   "share_days_gt_qcvn_effective_pct": round(100 * float(dd.exceed_qcvn.astype(float).mean()), 1),
                   "skew_hourly": round(float(stats.skew(x)), 2)}
    axes[0].set_xscale("log")
    axes[0].set_xlabel("PM2.5 giờ (µg/m³, thang log)")
    axes[0].set_ylabel("mật độ (theo log10 µg/m³)")
    axes[0].set_title("Phân phối giờ – lệch phải mạnh")
    for v, c, ls in ((WHO_24H, COL["mid"], ":"), (50, COL["accent"], "--")):
        axes[1].axvline(v, color=c, ls=ls, lw=0.9)
    axes[1].text(WHO_24H + 2, 0.03, "WHO 15", fontsize=7, color=COL["dark"])
    axes[1].text(52, 0.03, "QCVN 50", fontsize=7, color=COL["accent"])
    axes[1].set_xlim(0, 200)
    axes[1].set_xlabel("PM2.5 trung bình 24 giờ (µg/m³)")
    axes[1].set_ylabel("tỉ lệ ngày ≤ x")
    axes[1].set_title("ECDF trung bình ngày (ngày ≥ 18 giờ)")
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    OUT["distribution"] = res
    return save(fig, "gd3_eda_phan_phoi.png")


# =========================================================================== 2. chuỗi thời gian
def fig_timeseries(d):
    fig, axes = plt.subplots(3, 1, figsize=(10, 6.4), sharex=False)
    for ax, st in zip(axes, ST):
        x = d[d.station == st].set_index("date")["pm25_mean"]
        ax.plot(x.index, x.values, ".", ms=1.6, color=COL["light"], zorder=1)
        roll = x.rolling(31, center=True, min_periods=15).median()
        ax.plot(roll.index, roll.values, color=COL["ink"], lw=1.3, zorder=2)
        ax.axhline(WHO_24H, color=COL["mid"], ls=":", lw=0.8)
        qcvn_step(ax, x.index.min(), x.index.max())
        ax.set_ylim(0, min(250, np.nanpercentile(x, 99.5) * 1.1))
        ax.set_title(f"{NAME[st]} – {STATION_ROLES[st]['label'].lower()}", fontsize=9)
        ax.set_ylabel("µg/m³")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y" if st != 7441 else "%Y"))
    axes[0].text(axes[0].get_xlim()[0], 52, " QCVN 50", fontsize=7, color=COL["accent"], va="bottom")
    from matplotlib.lines import Line2D
    axes[2].legend(handles=[Line2D([], [], marker=".", ls="", color=COL["light"], label="TB ngày (ngày ≥ 18 giờ)"),
                            Line2D([], [], color=COL["ink"], label="trung vị trượt 31 ngày"),
                            Line2D([], [], color=COL["accent"], ls="--", label="QCVN (50; 45 từ 2026)"),
                            Line2D([], [], color=COL["mid"], ls=":", label="WHO 15")], fontsize=7, ncol=4, loc="upper left",
                   bbox_to_anchor=(0, -0.25))
    fig.tight_layout()
    return save(fig, "gd3_eda_chuoi_thoi_gian.png")


# =========================================================================== 3. mùa: violin + KTC
def fig_season(d):
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
    res = {}
    for ax, st in zip(axes, ST):
        dd = d[(d.station == st)].sort_values("date")
        data = [dd.loc[dd.season == s, "pm25_mean"].dropna().values for s in SEASON_ORDER]
        parts = ax.violinplot([v if len(v) else [np.nan] for v in data], positions=range(4), showextrema=False, widths=0.8)
        for b in parts["bodies"]:
            b.set_facecolor(COL["pale"]); b.set_edgecolor(COL["mid"]); b.set_alpha(1); b.set_linewidth(0.6)
        res[st] = {}
        for i, s in enumerate(SEASON_ORDER):
            vals = np.where(dd.season == s, dd.pm25_mean, np.nan)
            if np.isfinite(vals).sum() < 10:
                continue
            m, lo, hi = block_bootstrap(vals, lambda r: np.nanmean(r))
            med = float(np.nanmedian(vals))
            ax.plot([i, i], [lo, hi], color=COL["ink"], lw=2.2)
            ax.plot(i, m, "o", ms=4.5, mfc=COL["paper"], mec=COL["ink"])
            ax.plot([i - .18, i + .18], [med, med], color=COL["accent"], lw=1.2)
            res[st][s] = {"n_days": int(np.isfinite(vals).sum()), "mean": round(float(m), 1), "ci": [round(float(lo), 1), round(float(hi), 1)], "median": round(med, 1)}
        ax.set_xticks(range(4), SEASON_ORDER)
        ax.axhline(WHO_24H, color=COL["mid"], ls=":", lw=0.8)
        ax.axhline(50, color=COL["accent"], ls="--", lw=0.8)
        ax.set_title(NAME[st], fontsize=9)
        ax.set_ylim(0, 200)
    axes[0].set_ylabel("PM2.5 TB ngày (µg/m³)")
    axes[1].text(-0.4, 190, "○ TB + KTC 95 % (block bootstrap) · vạch đỏ: trung vị", fontsize=7, color=COL["dark"])
    fig.tight_layout()
    OUT["season"] = res
    return save(fig, "gd3_eda_mua_violin.png")


# =========================================================================== 4. hồ sơ giờ trong ngày
def day_hour_matrix(h, st, col="pm25"):
    x = h[h.station == st][["time", col]].copy()
    x["date"] = x["time"].dt.tz_localize(None).dt.normalize()
    x["hour"] = x["time"].dt.hour
    m = x.pivot_table(index="date", columns="hour", values=col, aggfunc="first")
    m = m.reindex(pd.date_range(m.index.min(), m.index.max(), freq="D"))
    return m


def diurnal_harmonics(h):
    """Biên độ TB các hài k = 1..6 (chu kỳ 24, 12, 8, 6, 4,8, 4 giờ) của độ lệch giờ so với TB ngày,
    trên các ngày đủ 24 giờ. Phổ khí quyển thường giảm dần theo k; đỉnh bất thường ở k = 4 (6 giờ) gợi ý
    chu trình thiết bị/xử lý dữ liệu – chỉ là dấu hiệu, không kết luận nguyên nhân."""
    res = {}
    for st in ST:
        m = day_hour_matrix(h, st).dropna()
        dev = m.sub(m.mean(axis=1), axis=0).values
        F = np.abs(np.fft.rfft(dev, axis=1)).mean(axis=0)
        res[st] = {"n_full_days": int(len(m)), "amp_k1_to_k6": [round(float(a), 1) for a in F[1:7]],
                   "ratio_6h_to_24h": round(float(F[4] / F[1]), 2), "k4_exceeds_k2_and_k3": bool(F[4] > F[2] and F[4] > F[3])}
    OUT["diurnal_harmonics"] = res
    return res


def fig_diurnal(h):
    """Lưới nhỏ: hàng = trạm, cột = mùa; mỗi ô một đường TB theo giờ + dải KTC 95 % (block bootstrap theo ngày)."""
    fig, axes = plt.subplots(3, 4, figsize=(10, 6.4), sharex=True, sharey="row")
    res = {}
    for i, st in enumerate(ST):
        m = day_hour_matrix(h, st)
        season = pd.Series(m.index.month).map({12: "Đông", 1: "Đông", 2: "Đông", 3: "Xuân", 4: "Xuân", 5: "Xuân",
                                               6: "Hè", 7: "Hè", 8: "Hè", 9: "Thu", 10: "Thu", 11: "Thu"}).values
        res[st] = {}
        for j, s_ in enumerate(SEASON_ORDER):
            ax = axes[i, j]
            rows = np.where((season == s_)[:, None], m.values, np.nan)
            nd = int((np.isfinite(rows).sum(axis=1) > 0).sum())
            if np.isfinite(rows).sum() < 24 * 20:
                ax.text(11.5, 0.5, "không đủ dữ liệu", transform=ax.get_xaxis_transform(), ha="center", fontsize=7, color=COL["mid"])
                continue
            p, lo, hi = block_bootstrap(rows, lambda r: np.nanmean(r, axis=0), B=500)
            ax.fill_between(range(24), lo, hi, color=COL["pale"], lw=0)
            ax.plot(range(24), p, color=COL["ink"], lw=1.3)
            k = int(np.nanargmax(p))
            ax.plot(k, p[k], "o", ms=4, color=COL["accent"])
            ax.text(0.02, 0.95, f"n = {nd} ngày", transform=ax.transAxes, fontsize=6.5, color=COL["mid"], va="top")
            res[st][s_] = {"n_days": nd, "peak_hour": k, "trough_hour": int(np.nanargmin(p)),
                           "peak": round(float(np.nanmax(p)), 1), "trough": round(float(np.nanmin(p)), 1)}
            if i == 0:
                ax.set_title(s_, fontsize=9.5)
            if i == 2:
                ax.set_xlabel("giờ (UTC+7)")
            ax.set_xticks([0, 6, 12, 18])
        axes[i, 0].set_ylabel(f"{NAME[st]}\nµg/m³", fontsize=8)
    fig.suptitle("Hồ sơ PM2.5 theo giờ trong ngày, theo mùa · dải xám: KTC 95 % · chấm đỏ: giờ cao nhất", x=0.01, ha="left", fontsize=10, weight="bold")
    fig.tight_layout()
    OUT["diurnal"] = res
    return save(fig, "gd3_eda_ho_so_gio.png")


# =========================================================================== 5. thứ, tháng, năm
def fig_week_month_year(d):
    from matplotlib.lines import Line2D
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3))
    res = {"dow": {}, "month": {}, "year": {}}
    for st in ST:
        dd = d[d.station == st].sort_values("date")
        v = dd.pm25_mean.values
        dow = dd.dow.cat.codes.values
        p, lo, hi = block_bootstrap(np.c_[v, dow], lambda r: np.array([np.nanmean(np.where(r[:, 1] == k, r[:, 0], np.nan)) for k in range(7)]), B=500)
        axes[0].errorbar(np.arange(7) + (ST.index(st) - 1) * 0.15, p, yerr=[p - lo, hi - p], fmt="o", ms=3.5, color=COL["ink"],
                         mfc=COL["paper"] if st != 7441 else COL["ink"], capsize=0, lw=0.9, ls="none", label=NAME[st])
        res["dow"][st] = {"means": [round(float(a), 1) for a in p], "ci_lo": [round(float(a), 1) for a in lo], "ci_hi": [round(float(a), 1) for a in hi]}
        mo = dd.month.values
        pm, lom, him = block_bootstrap(np.c_[v, mo], lambda r: np.array([np.nanmean(np.where(r[:, 1] == k, r[:, 0], np.nan)) for k in range(1, 13)]), B=500)
        axes[1].fill_between(range(1, 13), lom, him, color=COL["light"], alpha=0.35, lw=0)
        axes[1].plot(range(1, 13), pm, color=COL["ink"], ls=LS[st], marker="o", ms=3, lw=1.1)
        res["month"][st] = {"means": [None if np.isnan(a) else round(float(a), 1) for a in pm]}
    axes[0].set_xticks(range(7), ["T2", "T3", "T4", "T5", "T6", "T7", "CN"])
    axes[0].set_title("Thứ trong tuần (TB, KTC 95 %)")
    axes[0].set_ylabel("PM2.5 TB ngày (µg/m³)")
    axes[0].legend(fontsize=6.5, loc="upper right")
    axes[1].set_xticks(range(1, 13))
    axes[1].set_title("Tháng trong năm (TB, KTC 95 %)")
    axes[1].legend(handles=[Line2D([], [], color=COL["ink"], ls=LS[t], label=str(t)) for t in ST], fontsize=6.5, loc="upper center")
    axes[1].axhline(50, color=COL["accent"], ls="--", lw=0.8)
    # năm – 7441: TB CÂN BẰNG THEO THÁNG (TB của 12 TB tháng) để năm thiếu mùa không bị lệch;
    # chỉ so sánh năm có MỌI tháng ≥ 10 ngày hợp lệ. Độ phủ tính trên cả năm dương lịch.
    x = d[d.station == 7441].sort_values("date")
    def balanced(r):  # r[:,0]=giá trị, r[:,1]=tháng
        return np.nanmean([np.nanmean(np.where(r[:, 1] == k, r[:, 0], np.nan)) for k in range(1, 13)])
    for yv, g in x.groupby("year"):
        days_in_year = 366 if pd.Timestamp(f"{yv}-12-31").dayofyear == 366 else 365
        cov = g.valid.sum() / days_in_year
        per_month = g.groupby("month").valid.sum().reindex(range(1, 13), fill_value=0)
        lacking = [int(m) for m in per_month[per_month < 10].index]
        if lacking:
            raw = float(g.pm25_mean.mean())
            axes[2].plot(yv, raw, "o", ms=4.5, mfc=COL["paper"], mec=COL["mid"])
            res["year"][int(yv)] = {"coverage_pct": round(100 * cov, 1), "skipped": True, "raw_mean_biased": round(raw, 1),
                                    "months_lt10_days": lacking}
            continue
        arr = np.c_[g.pm25_mean.values, g.month.values]
        p, lo, hi = block_bootstrap(arr, balanced)
        arr2 = np.c_[g.exceed_qcvn50.astype(float).values, g.month.values]
        e, elo, ehi = block_bootstrap(arr2, lambda r: 100 * balanced(r))
        axes[2].errorbar(yv, p, yerr=[[p - lo], [hi - p]], fmt="o", color=COL["ink"], ms=4.5, capsize=0, lw=1.4)
        res["year"][int(yv)] = {"coverage_pct": round(100 * cov, 1), "mean_balanced": round(float(p), 1), "ci": [round(float(lo), 1), round(float(hi), 1)],
                                "share_days_gt50_pct_balanced": round(float(e), 1), "share_ci": [round(float(elo), 1), round(float(ehi), 1)],
                                "n_valid_days": int(g.valid.sum())}
    axes[2].set_xticks(sorted(res["year"]), [str(y)[2:] for y in sorted(res["year"])])
    from matplotlib.lines import Line2D
    axes[2].legend(handles=[Line2D([], [], marker="o", ls="", color=COL["ink"], label="đủ 12 tháng: TB cân bằng + KTC"),
                            Line2D([], [], marker="o", ls="", mfc=COL["paper"], mec=COL["mid"], label="thiếu tháng: TB thô (lệch mùa)")],
                   fontsize=6.5, loc="upper right")
    axes[2].set_title("Năm – trạm 7441")
    axes[2].set_xlabel("năm (20xx)")
    fig.tight_layout()
    OUT["week_month_year"] = res
    return save(fig, "gd3_eda_thu_thang_nam.png")


# =========================================================================== 6. phân rã mùa vụ
def fig_decomposition(d, h):
    """(a) Hồi quy điều hoà trên log PM2.5 ngày của 7441: xu hướng (spline) + chu kỳ năm (3 cặp sin/cos) + thứ.
       Dùng mọi ngày hợp lệ, không cần lấp khoảng trống. KTC theo HAC (Newey–West, 14 trễ).
       (b) MSTL thật (chu kỳ 24 giờ và 168 giờ) trên đoạn giờ liền mạch dài nhất của 2161292 (đã nội suy ≤ 3 giờ)."""
    from patsy import dmatrix
    from statsmodels.tsa.seasonal import MSTL
    x = d[(d.station == 7441) & d.valid].sort_values("date").copy()
    x["y"] = np.log(x.pm25_mean.clip(lower=1))
    t = (x.date - x.date.min()).dt.days.values
    doy = x.date.dt.dayofyear.values
    X_tr = np.asarray(dmatrix("cr(t, df=8) - 1", {"t": t}))
    X_se = np.column_stack([f(2 * np.pi * k * doy / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)])
    X_dw = pd.get_dummies(x.dow, drop_first=True).astype(float).values
    X = np.column_stack([X_tr, X_se, X_dw])
    fit = sm.OLS(x.y.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 14})
    ntr, nse = X_tr.shape[1], X_se.shape[1]

    def comp(Xpart, sl):
        b = fit.params[sl]
        V = fit.cov_params()[sl, sl]
        mu = Xpart @ b
        se = np.sqrt(np.einsum("ij,jk,ik->i", Xpart, V, Xpart))
        return mu, se
    tr, tr_se = comp(X_tr, slice(0, ntr))
    grid = np.arange(1, 366)
    G = np.column_stack([f(2 * np.pi * k * grid / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)])
    se_mu, se_se = comp(G, slice(ntr, ntr + nse))
    fig, axes = plt.subplots(2, 2, figsize=(10, 5.6))
    ax = axes[0, 0]
    ax.plot(x.date, x.pm25_mean, ".", ms=1.5, color=COL["light"])
    ax.plot(x.date, np.exp(fit.fittedvalues), color=COL["ink"], lw=0.6)
    ax.set_yscale("log"); ax.set_title("(a) TB ngày 7441 và giá trị khớp (thang log)"); ax.set_ylabel("µg/m³")
    ax = axes[0, 1]
    c0 = tr - tr.mean()
    ax.fill_between(x.date, np.exp(c0 - 1.96 * tr_se), np.exp(c0 + 1.96 * tr_se), color=COL["light"], lw=0)
    ax.plot(x.date, np.exp(c0), color=COL["ink"], lw=1.3)
    ax.axhline(1, color=COL["mid"], lw=0.6, ls=":")
    ax.set_title("(b) Xu hướng dài hạn (hệ số nhân, KTC 95 % HAC)")
    ax = axes[1, 0]
    m0 = se_mu - se_mu.mean()
    ax.fill_between(grid, np.exp(m0 - 1.96 * se_se), np.exp(m0 + 1.96 * se_se), color=COL["light"], lw=0)
    ax.plot(grid, np.exp(m0), color=COL["ink"], lw=1.3)
    ax.axhline(1, color=COL["mid"], lw=0.6, ls=":")
    ax.set_xticks([1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335], list(range(1, 13)))
    ax.set_title("(c) Chu kỳ năm (hệ số nhân so với mức TB)"); ax.set_xlabel("tháng")
    amp = float(np.exp(m0.max()) / np.exp(m0.min()))
    OUT["decomposition_7441"] = {"n_days": int(len(x)), "annual_peak_doy": int(grid[np.argmax(m0)]), "annual_trough_doy": int(grid[np.argmin(m0)]),
                                 "annual_peak_to_trough_ratio": round(amp, 2), "r2": round(float(fit.rsquared), 3),
                                 "trend_start_end_ratio": round(float(np.exp(c0[-1] - c0[0])), 2)}
    # (d) MSTL hourly – đoạn liền mạch dài nhất (pm25_interp)
    s = h[h.station == 2161292].set_index("time")["pm25_interp"]
    ok = s.notna()
    run = (~ok).cumsum()
    best = ok.groupby(run).sum().idxmax()
    seg = s[(run == best) & ok]
    res = MSTL(np.log(seg.clip(lower=1)).values, periods=(24, 168)).fit()
    ax = axes[1, 1]
    daily_cycle = pd.Series(res.seasonal[:, 0], index=seg.index).groupby(seg.index.hour).mean()
    wk = pd.Series(res.seasonal[:, 1], index=seg.index).groupby(seg.index.dayofweek).mean()
    ax.plot(daily_cycle.index, np.exp(daily_cycle.values), color=COL["ink"], lw=1.4)
    ax.axhline(1, color=COL["mid"], lw=0.6, ls=":")
    ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xlabel("giờ (UTC+7)")
    ax.set_title(f"(d) MSTL – thành phần chu kỳ 24 giờ, trạm 2161292", fontsize=9.5)
    ax.text(0.02, 0.04, f"{len(seg)} giờ liền mạch {seg.index.min():%d/%m}–{seg.index.max():%d/%m/%Y} (mùa hè)\n"
            f"chu kỳ tuần: biên độ ×{np.exp(wk.max() - wk.min()):.2f}", transform=ax.transAxes, fontsize=7, color=COL["dark"])
    frac_interp = float(h[(h.station == 2161292)].set_index("time").loc[seg.index, "flag_interpolated"].mean())
    OUT["mstl_2161292"] = {"hours": int(len(seg)), "from": str(seg.index.min()), "to": str(seg.index.max()),
                           "pct_interpolated": round(100 * frac_interp, 2),
                           "daily_peak_hour": int(daily_cycle.idxmax()), "daily_trough_hour": int(daily_cycle.idxmin()),
                           "daily_amplitude_ratio": round(float(np.exp(daily_cycle.max() - daily_cycle.min())), 2),
                           "weekly_amplitude_ratio": round(float(np.exp(wk.max() - wk.min())), 2)}
    fig.tight_layout()
    return save(fig, "gd3_eda_phan_ra.png")


# =========================================================================== 7. tương quan thời tiết
WX = {"temperature_2m": "nhiệt độ", "relative_humidity_2m": "độ ẩm", "wind_speed_10m": "tốc độ gió", "boundary_layer_height": "lớp biên (TB)",
      "blh_min": "lớp biên (min)", "precipitation": "mưa", "surface_pressure": "áp suất", "shortwave_radiation": "bức xạ"}


def fig_correlation(d, w):
    rows, res = [], {}
    for st in ST:
        dd = d[(d.station == st) & d.valid][["date", "pm25_mean", "season"]]
        wx = w[w.point_id == WX_POINT[st]]
        z = dd.merge(wx, on="date", how="inner").sort_values("date")
        res[st] = {"n_days": int(len(z)), "weather_point": WX_POINT[st] + (" (thay thế)" if st == 4946812 else "")}
        for v in WX:
            if z[v].notna().sum() < 30:
                continue
            arr = z[["pm25_mean", v]].values
            r, lo, hi = block_bootstrap(arr, lambda a: stats.spearmanr(a[:, 0], a[:, 1], nan_policy="omit").statistic, B=300)
            rows.append({"station": st, "var": v, "rho": float(r), "lo": float(lo), "hi": float(hi)})
            res[st][v] = {"rho": round(float(r), 2), "ci": [round(float(lo), 2), round(float(hi), 2)]}
        # trong từng mùa (kiểm tra mối liên hệ có phải chỉ do cùng nhịp mùa không)
        res[st]["within_season_rho"] = {s: {v: round(float(stats.spearmanr(g.pm25_mean, g[v], nan_policy="omit").statistic), 2)
                                            for v in ("wind_speed_10m", "boundary_layer_height", "relative_humidity_2m")}
                                        for s, g in z.groupby("season", observed=True) if len(g) >= 30}
    df = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(10, 3.4))
    vars_ = list(WX)
    for i, st in enumerate(ST):
        g = df[df.station == st].set_index("var").reindex(vars_)
        xs = np.arange(len(vars_)) + (i - 1) * 0.22
        ax.errorbar(xs, g.rho, yerr=[g.rho - g.lo, g.hi - g.rho], fmt="o", ms=4, color=COL["ink"],
                    mfc=[COL["ink"], COL["paper"], COL["light"]][i], capsize=0, lw=1, label=NAME[st])
    ax.axhline(0, color=COL["mid"], lw=0.7)
    ax.set_xticks(range(len(vars_)), [WX[v] for v in vars_])
    ax.set_ylabel("Spearman ρ (KTC 95 %)")
    ax.set_title("Tương quan thứ hạng PM2.5 ngày – thời tiết cùng ngày (không phải quan hệ nhân quả)")
    ax.legend(fontsize=7, ncol=3, loc="upper right")
    fig.tight_layout()
    OUT["correlation"] = res
    return save(fig, "gd3_eda_tuong_quan.png")


def fig_hexbin(d, w):
    z = d[(d.station == 7441) & d.valid].merge(w[w.point_id == "OAQ7441"], on="date")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, v, lab in ((axes[0], "blh_min", "độ cao lớp biên nhỏ nhất trong ngày (m)"), (axes[1], "wind_speed_10m", "tốc độ gió TB (km/h)")):
        hb = ax.hexbin(z[v], z.pm25_mean, gridsize=35, cmap="Greys", mincnt=1, yscale="log", linewidths=0.1)
        q = z.groupby(pd.qcut(z[v], 10), observed=True).agg(x=(v, "median"), y=("pm25_mean", "median"))
        ax.plot(q.x, q.y, color=COL["accent"], marker="o", ms=3, lw=1.3, label="trung vị theo thập phân vị")
        ax.set_xlabel(lab)
        ax.axhline(50, color=COL["accent"], ls="--", lw=0.7)
    axes[0].set_ylabel("PM2.5 TB ngày (µg/m³, log)")
    axes[0].legend(fontsize=7)
    fig.colorbar(hb, ax=axes, fraction=0.02, label="số ngày")
    fig.suptitle("Trạm 7441: PM2.5 cao tập trung ở ngày lớp biên thấp và gió yếu (mô tả, không nhân quả)", x=0.01, ha="left", fontsize=10, weight="bold")
    return save(fig, "gd3_eda_hexbin.png")


# =========================================================================== 8. CAMS: bản đồ + xếp hạng (MÔ HÌNH)
def cams_rank(cd, year: int):
    x = cd[(cd.kind == "province_seat") & (cd.year == year)]
    g = x.groupby(["point_id", "province", "region", "lat", "lon", "shared_cell", "shares_with_province"], dropna=False).agg(
        n=("cams_pm25", "size"), mean=("cams_pm25", "mean"), share_gt_qcvn=("exceed_qcvn", "mean")).reset_index()
    g["share_gt_qcvn"] *= 100
    return g.sort_values("share_gt_qcvn", ascending=False)


def fig_cams_map(cd, d, year: int):
    import geopandas as gpd
    from matplotlib.patches import FancyBboxPatch, Rectangle
    from shapely.geometry import box
    g = cams_rank(cd, year)
    # cờ "dùng chung ô" chỉ khi trùng ô với MỘT TỈNH KHÁC (trùng với điểm trạm đo không ảnh hưởng so sánh tỉnh)
    g["shared_prov"] = g["shares_with_province"].fillna("").str.len() > 0
    world = gpd.read_file(RAW / "basemap" / "ne_10m_admin_0_countries_vnm.geojson")
    bb = box(101.5, 7.3, 118.0, 24.0)
    world = world[world.intersects(bb)].copy()
    world["geometry"] = world.intersection(bb)
    vn = world[world.ADM0_A3 == "VNM"]
    vmax = max(40, float(g.share_gt_qcvn.max()))
    size = lambda v: 14 + 3.2 * v

    def draw(ax, ext, label=False):
        world[world.ADM0_A3 != "VNM"].plot(ax=ax, color=COL["pale"], edgecolor=COL["paper"], lw=0.4)
        vn.plot(ax=ax, color="#ececec", edgecolor=COL["mid"], lw=0.6 if not label else 0.8)
        ax.scatter(g.lon, g.lat, s=size(g.share_gt_qcvn), c=g.share_gt_qcvn, cmap="Greys", vmin=0, vmax=vmax,
                   edgecolor=COL["ink"], lw=0.5, zorder=3)
        sh = g[g.shared_prov]
        ax.scatter(sh.lon, sh.lat, s=size(sh.share_gt_qcvn) + 60, facecolor="none", edgecolor=COL["accent"], lw=1, ls="--", zorder=4)
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        if label:
            for _, r in g[(g.lon.between(*ext[:2])) & (g.lat.between(*ext[2:]))].iterrows():
                right = r.lon > 106.4  # điểm sát mép phải ô phóng to: đặt nhãn bên trái, Quảng Ninh đặt phía trên
                ax.annotate(r.province, (r.lon, r.lat), xytext=(-5, 5 if r.province == "Quảng Ninh" else -3) if right else (5, -3),
                            textcoords="offset points", fontsize=6.5, ha="right" if right else "left")
    fig = plt.figure(figsize=(11.5, 7))
    ax = fig.add_axes([0.0, 0.06, 0.43, 0.84])
    draw(ax, (101.5, 118, 7.3, 24))
    ax.axis("off")
    for nm, (x0, x1, y0, y1), (lx, ly) in (("QĐ. Hoàng Sa (Việt Nam)", (110.9, 113.0, 15.6, 17.3), (111.95, 17.5)),
                                          ("QĐ. Trường Sa (Việt Nam)", (111.5, 117.0, 7.6, 11.6), (114.25, 11.85))):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.4", fill=False,
                                    ec=COL["dark"], lw=0.8, ls=(0, (3, 2))))
        ax.text(lx, ly, nm, fontsize=7.2, ha="center", color=COL["dark"], style="italic")
    ax.add_patch(Rectangle((104.8, 20.0), 2.5, 2.3, fill=False, ec=COL["ink"], lw=0.8))
    ax.set_title(f"PM2.5 CAMS – DỮ LIỆU MÔ HÌNH, năm {year}\n% ngày vượt 50 µg/m³ tại tỉnh lỵ", fontsize=9.5, loc="left")
    # ô phóng to vùng đồng bằng sông Hồng
    axz = fig.add_axes([0.44, 0.50, 0.21, 0.36])
    draw(axz, (104.8, 107.3, 20.0, 22.3), label=True)
    axz.set_title("Phóng to: khung đen trên bản đồ", fontsize=8, loc="left")
    for sp in axz.spines.values():
        sp.set_edgecolor(COL["ink"]); sp.set_linewidth(0.8)
    # chú giải kích thước (trục riêng, không đè bản đồ)
    axl = fig.add_axes([0.46, 0.16, 0.15, 0.24]); axl.axis("off")
    axl.text(0, 1.0, "% ngày > 50 µg/m³", fontsize=7.5, weight="bold", transform=axl.transAxes)
    for k, v in enumerate((0, 20, 50)):
        axl.scatter(0.12, 0.75 - k * 0.27, s=size(v), c=[v], cmap="Greys", vmin=0, vmax=vmax, edgecolor=COL["ink"], lw=0.5, transform=axl.transAxes)
        axl.text(0.32, 0.75 - k * 0.27, f"{v} %", fontsize=7.5, va="center", transform=axl.transAxes)
    ax.text(101.6, 7.0, "○ đứt đỏ: tỉnh dùng chung ô CAMS với tỉnh khác – không phân biệt được\n"
            "Ninh Bình: CHỜ DỮ LIỆU · nền: Natural Earth (quan điểm Việt Nam)", fontsize=6.6, color=COL["dark"])
    # xếp hạng (dot plot) – nhóm theo vùng (Gestalt: gần nhau)
    ax2 = fig.add_axes([0.73, 0.08, 0.26, 0.84])
    g2 = g.sort_values(["region", "share_gt_qcvn"], ascending=[True, True]).reset_index(drop=True)
    ypos, labels, yy, last = [], [], 0, None
    for _, r in g2.iterrows():
        if last is not None and r.region != last:
            yy += 1.0
        ypos.append(yy); labels.append(r.province + (" *" if r.shared_prov else "")); last = r.region; yy += 1
    ypos = np.array(ypos)
    ax2.hlines(ypos, 0, g2.share_gt_qcvn, color=COL["light"], lw=1)
    ax2.plot(g2.share_gt_qcvn, ypos, "o", ms=4, color=COL["ink"])
    hn = (g2.province == "Hà Nội").values
    ax2.plot(g2.share_gt_qcvn[hn], ypos[hn], "o", ms=6.5, color=COL["accent"])
    ax2.set_yticks(ypos, labels, fontsize=6.8)
    obs = d[(d.year == year) & d.valid & (d.station == 2161292)]
    if len(obs) >= 100:
        v = 100 * obs.exceed_qcvn50.astype(float).mean()
        ax2.axvline(v, color=COL["accent"], ls=":", lw=1)
        ax2.text(v + 0.6, -1.6, f"trạm đo 2161292 (Hà Nội): {v:.0f} %", fontsize=6.8, color=COL["accent"], va="center")
        OUT.setdefault("cams_map", {})["station_2161292_share_gt50_pct"] = round(float(v), 1)
        OUT["cams_map"]["station_2161292_valid_days"] = int(len(obs))
    for reg, sub in pd.DataFrame({"region": g2.region, "y": ypos}).groupby("region"):
        ax2.text(1.0, sub.y.max() + 0.75, reg, fontsize=6.5, color=COL["mid"], ha="left", weight="bold",
                 transform=ax2.get_yaxis_transform(), clip_on=False) if False else ax2.annotate(
            reg, (0, sub.y.max() + 0.7), xytext=(-2, 0), textcoords="offset points", fontsize=6.5, color=COL["mid"], weight="bold", ha="left")
    ax2.set_ylim(-2.4, ypos.max() + 1.6)
    ax2.set_xlabel(f"% ngày {year} có PM2.5 CAMS > 50 µg/m³ (mô hình)")
    ax2.spines["left"].set_visible(False); ax2.tick_params(axis="y", length=0)
    ax2.set_title("Xếp hạng tương đối (mô hình) · * dùng chung ô", fontsize=9, loc="left")
    OUT.setdefault("cams_map", {}).update({"year": year, "n_provinces": int(len(g)),
        "top5": g.head(5)[["province", "share_gt_qcvn", "mean"]].round(1).to_dict(orient="records"),
        "bottom5": g.tail(5)[["province", "share_gt_qcvn", "mean"]].round(1).to_dict(orient="records"),
        "hanoi": g[g.province == "Hà Nội"][["share_gt_qcvn", "mean"]].round(1).to_dict(orient="records"),
        "shared_province_pairs": sorted({" – ".join(sorted([r.province] + r.shares_with_province.split(", "))) for r in g[g.shared_prov].itertuples()})})
    g.to_csv(PROCESSED / f"gd3_cams_rank_{year}.csv", index=False, encoding="utf-8")
    return save(fig, f"gd3_eda_cams_ban_do_{year}.png")


def fig_cams_vs_station(cd, d):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharex=True, sharey=True)
    for ax, st in zip(axes, (7441, 2161292)):
        z = d[(d.station == st) & d.valid][["date", "pm25_mean"]].merge(
            cd[cd.point_id == f"OAQ{st}"][["date", "cams_pm25"]], on="date")
        ax.scatter(z.pm25_mean, z.cams_pm25, s=6, color=COL["model"], alpha=0.5, lw=0)
        lim = [0, 250]
        ax.plot(lim, lim, color=COL["ink"], lw=0.8, ls=":")
        ax.axvline(50, color=COL["accent"], lw=0.6, ls="--"); ax.axhline(50, color=COL["accent"], lw=0.6, ls="--")
        both = ((z.pm25_mean > 50) == (z.cams_pm25 > 50)).mean()
        ax.set_title(f"{NAME[st]} · n = {len(z)} ngày", fontsize=9)
        ax.text(5, 235, f"đồng thuận vượt/không vượt 50: {100 * both:.0f} %", fontsize=7)
        ax.set_xlabel("số đo trạm (µg/m³)")
        OUT.setdefault("cams_vs_station_agreement", {})[st] = {"n_days": int(len(z)), "agree_gt50_pct": round(100 * float(both), 1),
            "cams_gt50_when_obs_gt50_pct": round(100 * float((z.cams_pm25[z.pm25_mean > 50] > 50).mean()), 1),
            "obs_gt50_days": int((z.pm25_mean > 50).sum())}
    axes[0].set_ylabel("CAMS – mô hình (µg/m³)")
    axes[0].set_xlim(0, 250); axes[0].set_ylim(0, 250)
    fig.tight_layout()
    return save(fig, "gd3_eda_cams_vs_tram.png")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    setup()
    h = pd.read_parquet(PROCESSED / "pm25_hourly.parquet")
    d = pd.read_parquet(PROCESSED / "pm25_daily.parquet")
    w = pd.read_parquet(PROCESSED / "weather_daily.parquet")
    cd = pd.read_parquet(PROCESSED / "cams_daily.parquet")
    diurnal_harmonics(h)
    figs = [fig_distribution(h, d), fig_timeseries(d), fig_season(d), fig_diurnal(h), fig_week_month_year(d),
            fig_decomposition(d, h), fig_correlation(d, w), fig_hexbin(d, w), fig_cams_map(cd, d, 2025), fig_cams_vs_station(cd, d)]
    OUT["figures"] = figs
    (PROCESSED / "gd3_eda.json").write_text(json.dumps(OUT, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(OUT, ensure_ascii=False, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()

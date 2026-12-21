"""GĐ3 – Dữ liệu thiếu: ma trận thiếu, cơ chế thiếu, đánh giá nội suy bằng che dữ liệu nhân tạo.

Chạy: python -m Source.missing
Ra:   Figures/gd3_missing_*.png, Data/processed/gd3_missing.json
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from Source.clean import interp_short
from Source.config import FIGURES, MAX_INTERP_GAP_H, PROCESSED, SEED, STATION_ROLES
from Source.style import C as COL, setup

NAMES = {7441: "7441 ĐSQ Hoa Kỳ", 2161292: "2161292 Lưu Quang Vũ", 4946812: "4946812 Nhân Chính"}
# điểm thời tiết dùng cho từng trạm; 4946812 chưa có điểm riêng -> dùng điểm 2161292 (cách ~1,4 km) – GHI RÕ
WX_POINT = {7441: "OAQ7441", 2161292: "OAQ2161292", 4946812: "OAQ2161292"}


def load():
    h = pd.read_parquet(PROCESSED / "pm25_hourly.parquet")
    w = pd.read_parquet(PROCESSED / "weather_hourly.parquet")
    return h, w


# --------------------------------------------------------------------------- ma trận thiếu
def fig_matrix(h: pd.DataFrame) -> str:
    setup()
    locs = list(NAMES)
    fig, axes = plt.subplots(len(locs), 1, figsize=(10, 6.2), gridspec_kw={"height_ratios": [3, 1.3, 1.3]})
    for ax, loc in zip(axes, locs):
        x = h[h.station == loc].copy()
        x["date"] = x["time"].dt.tz_localize(None).dt.normalize()
        x["hour"] = x["time"].dt.hour
        code = np.where(x["pm25"].notna(), 2, np.where(x["flag_interpolated"], 1, 0))
        x["code"] = code
        m = x.pivot_table(index="hour", columns="date", values="code", aggfunc="first")
        dates = m.columns
        cmap = matplotlib_colors([COL["paper"], COL["accent"], COL["ink"]])
        ax.imshow(m.values, aspect="auto", interpolation="nearest", cmap=cmap, vmin=0, vmax=2,
                  extent=[mdates_num(dates[0]), mdates_num(dates[-1]) + 1, 24, 0])
        ax.set_yticks([0, 6, 12, 18, 24])
        ax.set_ylabel("giờ")
        ax.xaxis_date()
        ax.set_title(f"{NAMES[loc]} – {STATION_ROLES[loc]['label'].lower()}", fontsize=9)
        for sp in ax.spines.values():
            sp.set_visible(False)
    from matplotlib.patches import Patch
    axes[-1].legend(handles=[Patch(fc=COL["ink"], label="có số đo"), Patch(fc=COL["accent"], label="nội suy (khoảng trống ≤ 3 giờ)"),
                             Patch(fc=COL["paper"], ec=COL["mid"], label="thiếu")], loc="upper left", bbox_to_anchor=(0, -0.35), ncol=3, fontsize=8)
    fig.tight_layout()
    out = "gd3_missing_matrix.png"
    fig.savefig(FIGURES / out)
    plt.close(fig)
    return out


def matplotlib_colors(cols):
    from matplotlib.colors import ListedColormap
    return ListedColormap(cols)


def mdates_num(t):
    import matplotlib.dates as mdates
    return mdates.date2num(pd.Timestamp(t))


# --------------------------------------------------------------------------- cơ chế thiếu
def mechanism(h: pd.DataFrame, w: pd.DataFrame) -> dict:
    res = {}
    for loc in NAMES:
        x = h[h.station == loc][["time", "pm25", "gap_len_h"]].copy()
        x["miss"] = x["pm25"].isna().astype(int)
        x["hour"], x["month"], x["year"] = x["time"].dt.hour, x["time"].dt.month, x["time"].dt.year
        # thiếu ngắn (≤ 3h) và thiếu dài – hai cơ chế khác nhau
        x["miss_short"] = ((x["gap_len_h"] > 0) & (x["gap_len_h"] <= MAX_INTERP_GAP_H)).astype(int)
        by_hour = x.groupby("hour")["miss"].mean()
        tab = pd.crosstab(x["hour"], x["miss"])
        chi2, p, dof, _ = stats.chi2_contingency(tab)
        tab_s = pd.crosstab(x["hour"], x["miss_short"])
        chi2s, ps, _, _ = stats.chi2_contingency(tab_s)
        # MAR: thiếu NGẮN có liên quan thời tiết không? (logistic, SE cụm theo ngày; loại các giờ trong khoảng trống dài)
        wx = w[w.point_id == WX_POINT[loc]][["time", "relative_humidity_2m", "precipitation", "wind_speed_10m"]]
        z = x[(x["gap_len_h"] == 0) | (x["miss_short"] == 1)].merge(wx, on="time", how="inner").dropna(
            subset=["relative_humidity_2m", "precipitation", "wind_speed_10m"])
        z["rain"] = (z["precipitation"] > 0.1).astype(int)
        z["rh10"] = z["relative_humidity_2m"] / 10
        z["day"] = z["time"].dt.strftime("%Y-%m-%d")
        logit = None
        if z["miss_short"].sum() >= 30:
            mdl = smf.logit("miss_short ~ rh10 + rain + wind_speed_10m + C(month)", data=z).fit(
                disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(z["day"])[0]})
            ci = mdl.conf_int()
            logit = {v: {"OR": round(float(np.exp(mdl.params[v])), 3), "CI95": [round(float(np.exp(ci.loc[v, 0])), 3), round(float(np.exp(ci.loc[v, 1])), 3)],
                         "p": round(float(mdl.pvalues[v]), 4)} for v in ("rh10", "rain", "wind_speed_10m")}
            logit["n"] = int(len(z)); logit["n_missing_short"] = int(z["miss_short"].sum())
        # PM2.5 ngay trước khoảng trống vs mức chung (thiết bị hỏng khi ô nhiễm cao?)
        s = x.set_index("time")["pm25"]
        start = x["miss"].diff().eq(1)
        before = s.shift(1)[start.values].dropna()
        res[loc] = {
            "pct_missing_hours": round(100 * x["miss"].mean(), 2),
            "pct_missing_short_hours": round(100 * x["miss_short"].mean(), 2),
            "missing_by_hour_minmax_pct": [round(100 * by_hour.min(), 1), round(100 * by_hour.max(), 1)],
            "hour_most_missing": int(by_hour.idxmax()),
            "chi2_hour_all": {"chi2": round(chi2, 1), "dof": int(dof), "p": float(f"{p:.3g}")},
            "chi2_hour_short": {"chi2": round(chi2s, 1), "p": float(f"{ps:.3g}")},
            "missing_by_year_pct": {int(k): round(100 * v, 1) for k, v in x.groupby("year")["miss"].mean().items()},
            "logit_short_gaps": logit,
            "pm25_before_gap_median": round(float(before.median()), 1), "pm25_overall_median": round(float(s.median()), 1),
            "mannwhitney_before_gap_vs_all_p": float(f"{stats.mannwhitneyu(before, s.dropna(), alternative='two-sided').pvalue:.3g}"),
            "n_gap_starts": int(len(before)),
            "weather_point": WX_POINT[loc] + (" (điểm thay thế, cách ~1,4 km)" if loc == 4946812 else ""),
        }
    return res


def fig_by_hour(h: pd.DataFrame) -> str:
    setup()
    fig, axes = plt.subplots(1, 2, figsize=(9, 3), sharey=False)
    for loc, ls in zip(NAMES, ["-", "--", ":"]):
        x = h[h.station == loc]
        miss = x["pm25"].isna()
        short = (x["gap_len_h"] > 0) & (x["gap_len_h"] <= MAX_INTERP_GAP_H)
        hr = x["time"].dt.hour
        axes[0].plot(range(24), 100 * miss.groupby(hr).mean(), ls=ls, color=COL["ink"], lw=1.2, label=NAMES[loc])
        axes[1].plot(range(24), 100 * short.groupby(hr).mean(), ls=ls, color=COL["ink"], lw=1.2)
    axes[0].set_title("Mọi khoảng trống")
    axes[1].set_title(f"Chỉ khoảng trống ngắn (≤ {MAX_INTERP_GAP_H} giờ)")
    for ax in axes:
        ax.set_xlabel("giờ trong ngày (UTC+7)")
        ax.set_xticks([0, 6, 12, 18, 23])
    axes[0].set_ylabel("% giờ thiếu")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    out = "gd3_missing_by_hour.png"
    fig.savefig(FIGURES / out)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------- che dữ liệu nhân tạo
def masking_experiment(h: pd.DataFrame, n_per_len: int = 1500, lengths=(1, 2, 3, 4, 6), seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for loc in NAMES:
        s = h[h.station == loc].set_index("time")["pm25"]
        s.index = s.index.tz_convert("UTC").tz_localize(None)
        obs = s.notna().values
        vals = s.values
        for L in lengths:
            # vị trí bắt đầu hợp lệ: cả cửa sổ [i-1, i+L] đều có số đo (để có hai đầu nội suy + giá trị thật)
            win = pd.Series(obs).rolling(L + 2).sum().values  # tổng tại vị trí cuối cửa sổ
            ends = np.where(win == L + 2)[0]
            starts = ends - L  # vị trí giờ đầu bị che
            pick = rng.choice(starts, size=min(n_per_len, len(starts)), replace=False)
            for i in pick:
                lo, hi = i - 1, i + L  # hai đầu có số đo
                truth = vals[i:i + L]
                lin = vals[lo] + (vals[hi] - vals[lo]) * (np.arange(1, L + 1) / (L + 1))
                locf = np.repeat(vals[lo], L)
                for method, pred in (("tuyến tính", lin), ("giữ giá trị trước (LOCF)", locf)):
                    e = pred - truth
                    rows.append({"station": loc, "L": L, "method": method, "abs_err": np.abs(e).mean(),
                                 "sq_err": (e ** 2).mean(), "err": e.mean(), "truth_mean": truth.mean()})
    return pd.DataFrame(rows)


def boot_ci(x: np.ndarray, rng, B: int = 1000) -> tuple[float, float]:
    idx = rng.integers(0, len(x), size=(B, len(x)))
    m = x[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def summarize_masking(df: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    out = []
    for (loc, L, mth), g in df.groupby(["station", "L", "method"]):
        lo, hi = boot_ci(g["abs_err"].values, rng)
        out.append({"station": loc, "L": L, "method": mth, "n": len(g), "MAE": g["abs_err"].mean(), "MAE_lo": lo, "MAE_hi": hi,
                    "RMSE": float(np.sqrt(g["sq_err"].mean())), "bias": g["err"].mean(),
                    "MAE_pct_of_mean": 100 * g["abs_err"].mean() / g["truth_mean"].mean()})
    return pd.DataFrame(out)


def fig_masking(sm: pd.DataFrame) -> str:
    setup()
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.1), sharey=True)
    for ax, loc in zip(axes, NAMES):
        for mth, ls, mk in (("tuyến tính", "-", "o"), ("giữ giá trị trước (LOCF)", "--", "s")):
            g = sm[(sm.station == loc) & (sm.method == mth)].sort_values("L")
            ax.errorbar(g["L"], g["MAE"], yerr=[g["MAE"] - g["MAE_lo"], g["MAE_hi"] - g["MAE"]], ls=ls, marker=mk, ms=4,
                        color=COL["ink"] if mth == "tuyến tính" else COL["mid"], capsize=2, lw=1.1, label=mth)
        ax.axvspan(0.5, MAX_INTERP_GAP_H + 0.5, color=COL["pale"], zorder=0)
        ax.text(0.6, ax.get_ylim()[1] if False else 0, "", fontsize=7)
        ax.set_title(NAMES[loc], fontsize=9)
        ax.set_xlabel("độ dài khoảng che (giờ)")
        ax.set_xticks([1, 2, 3, 4, 6])
    axes[0].set_ylabel("MAE (µg/m³), KTC 95 %")
    axes[0].legend(fontsize=7, loc="upper left")
    axes[1].text(2, axes[1].get_ylim()[1] * 0.92, "vùng được phép nội suy (≤ 3 giờ)", fontsize=7, ha="center", color=COL["dark"])
    fig.tight_layout()
    out = "gd3_missing_masking.png"
    fig.savefig(FIGURES / out)
    plt.close(fig)
    return out


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    h, w = load()
    figs = [fig_matrix(h), fig_by_hour(h)]
    mech = mechanism(h, w)
    mk = masking_experiment(h)
    sm = summarize_masking(mk)
    sm.to_csv(PROCESSED / "gd3_masking_summary.csv", index=False, encoding="utf-8")
    figs.append(fig_masking(sm))
    out = {"figures": figs, "mechanism": mech, "masking": sm.round(3).to_dict(orient="records"),
           "masking_n_per_length": int(mk.groupby(["station", "L", "method"]).size().min()), "seed": SEED}
    (PROCESSED / "gd3_missing.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(mech, ensure_ascii=False, indent=1, default=str))
    print(sm.round(2).to_string())


if __name__ == "__main__":
    main()

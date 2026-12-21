"""GĐ3 – Dự báo PM2.5 trung bình 24 giờ ngày D+1, phát hành lúc 20:00 ngày D (UTC+7).

KHÔNG RÒ RỈ: mọi đặc trưng chỉ dùng các giờ có giờ BẮT ĐẦU ≤ 19:00 ngày D (tức đã kết thúc trước 20:00 D).
Không dùng thời tiết thực của D+1 (là thông tin tương lai; dự báo thời tiết lưu trữ không có trong dữ liệu).

Mô hình (mỗi trạm MỘT mô hình riêng – phương án B+; sai số KHÔNG gộp):
  - persistence: TB 24 giờ gần nhất trước 20:00 D; khoảng = phân vị sai số persistence trong tập huấn luyện
  - LightGBM quantile α ∈ {0,025; 0,1; 0,5; 0,9; 0,975}; siêu tham số CỐ ĐỊNH trước (không tinh chỉnh trên tập kiểm định)
Kiểm định rolling-origin: cửa sổ mở rộng; tại mỗi mốc huấn luyện lại rồi dự báo 7 ngày kế tiếp.
Chỉ số: MAE, RMSE (trung vị), độ phủ khoảng 80 % và 95 %, độ rộng khoảng; KTC block bootstrap cho chênh MAE.

Chạy: python -m Source.model  ->  Data/processed/forecast_*.parquet, gd3_model.json, Figures/gd3_model_*.png
"""
from __future__ import annotations

import json

import lightgbm as lgb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from Source.config import DICTIONARY
from Source.config import FIGURES, LOCAL_TZ, MIN_HOURS_PER_DAY, PROCESSED, SEED, STATION_ROLES, qcvn_24h_limit
from Source.style import C as COL
from Source.style import setup
from Source.uncertainty import block_bootstrap

ISSUE_HOUR = 20            # phát hành 20:00 ngày D
LAST_HOUR_START = ISSUE_HOUR - 1   # giờ cuối được dùng: 19:00–20:00 ngày D
ALPHAS = [0.025, 0.1, 0.5, 0.9, 0.975]
STEP_DAYS = 7
MIN_TRAIN = {2161292: 180, 4946812: 120}
WX_POINT = {2161292: "OAQ2161292", 4946812: "OAQ2161292"}   # 4946812: điểm thay thế ~1,4 km (ghi rõ)
PARAMS = dict(objective="quantile", learning_rate=0.05, n_estimators=300, num_leaves=15, min_child_samples=20,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, random_state=SEED,
              deterministic=True, force_row_wise=True, n_jobs=1, verbose=-1)


# --------------------------------------------------------------------------- đặc trưng
def build_features(hourly: pd.Series, wx_hourly: pd.DataFrame | None, daily: pd.DataFrame) -> pd.DataFrame:
    """hourly: PM2.5 giờ (chỉ số = giờ bắt đầu, UTC+7, tần suất giờ đầy đủ, NaN = thiếu).
    Trả về bảng theo ngày phát hành D với đặc trưng chỉ từ giờ ≤ 19:00 D và mục tiêu = TB ngày D+1."""
    s = hourly.asfreq("h")
    feat = pd.DataFrame(index=s.index)
    feat["last24_mean"] = s.rolling(24, min_periods=16).mean()
    feat["last24_n"] = s.rolling(24, min_periods=1).count()
    feat["last6_mean"] = s.rolling(6, min_periods=4).mean()
    feat["last3_mean"] = s.rolling(3, min_periods=2).mean()
    feat["last_value"] = s
    feat["prev24_mean"] = feat["last24_mean"].shift(24)
    feat["last24_max"] = s.rolling(24, min_periods=16).max()
    if wx_hourly is not None and len(wx_hourly):
        w = wx_hourly.set_index("time").reindex(s.index)
        feat["wx_temp_24"] = w["temperature_2m"].rolling(24, min_periods=18).mean()
        feat["wx_rh_24"] = w["relative_humidity_2m"].rolling(24, min_periods=18).mean()
        feat["wx_wind_24"] = w["wind_speed_10m"].rolling(24, min_periods=18).mean()
        feat["wx_wind_6"] = w["wind_speed_10m"].rolling(6, min_periods=4).mean()
        feat["wx_blh_24"] = w["boundary_layer_height"].rolling(24, min_periods=18).mean()
        feat["wx_blh_min_24"] = w["boundary_layer_height"].rolling(24, min_periods=18).min()
        feat["wx_precip_24"] = w["precipitation"].rolling(24, min_periods=18).sum()
        feat["wx_pres_change_24"] = w["surface_pressure"] - w["surface_pressure"].shift(24)
        rad = np.deg2rad(w["wind_direction_10m"])
        feat["wx_u_24"] = (-w["wind_speed_10m"] * np.sin(rad)).rolling(24, min_periods=18).mean()
        feat["wx_v_24"] = (-w["wind_speed_10m"] * np.cos(rad)).rolling(24, min_periods=18).mean()
    # lấy đúng hàng của giờ 19:00 ngày D  ->  thông tin tại thời điểm phát hành 20:00 D
    at = feat[feat.index.hour == LAST_HOUR_START].copy()
    at.index = at.index.tz_localize(None).normalize()
    at.index.name = "issue_date"
    dly = daily.set_index("date")["pm25_mean"]
    at["dm1_mean"] = dly.reindex(at.index - pd.Timedelta(days=1)).values       # ngày D-1 trọn vẹn
    at["dm2_mean"] = dly.reindex(at.index - pd.Timedelta(days=2)).values
    roll7 = dly.rolling("7D", min_periods=4).mean()
    at["d7_mean"] = roll7.reindex(at.index - pd.Timedelta(days=1)).values      # 7 ngày kết thúc D-1
    at["trend_24"] = at["last24_mean"] - at["prev24_mean"]
    tgt = at.index + pd.Timedelta(days=1)
    doy = tgt.dayofyear.values
    at["doy_sin"], at["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    at["target_dow"] = tgt.dayofweek.values
    at["target_date"] = tgt
    at["y"] = dly.reindex(tgt).values
    at["persistence"] = at["last24_mean"].fillna(at["dm1_mean"])
    return at


FEATS_PM = ["last24_mean", "last24_n", "last6_mean", "last3_mean", "last_value", "prev24_mean", "last24_max",
            "dm1_mean", "dm2_mean", "d7_mean", "trend_24", "doy_sin", "doy_cos", "target_dow"]


def station_frame(st: int):
    h = pd.read_parquet(PROCESSED / "pm25_hourly.parquet")
    d = pd.read_parquet(PROCESSED / "pm25_daily.parquet")
    w = pd.read_parquet(PROCESSED / "weather_hourly.parquet")
    s = h[h.station == st].set_index("time")["pm25"]
    wx = w[w.point_id == WX_POINT[st]][["time", "temperature_2m", "relative_humidity_2m", "wind_speed_10m", "wind_direction_10m",
                                         "boundary_layer_height", "precipitation", "surface_pressure"]]
    f = build_features(s, wx, d[d.station == st])
    feats = FEATS_PM + [c for c in f.columns if c.startswith("wx_")]
    return f, feats


# --------------------------------------------------------------------------- rolling-origin
CAL_FRAC, CAL_MIN = 0.25, 40   # CQR: 25 % cuối (theo thời gian) của tập huấn luyện làm tập hiệu chỉnh
PAIRS = {80: (0.1, 0.9), 95: (0.025, 0.975)}


def _fit_predict(train, test, feats, alphas):
    return np.column_stack([lgb.LGBMRegressor(alpha=a, **PARAMS).fit(train[feats], train["y"]).predict(test[feats]) for a in alphas])


def cqr_adjust(cal_y, cal_lo, cal_hi, level):
    """Conformalized quantile regression (Romano et al., 2019): điểm phù hợp E = max(lo − y, y − hi);
    nới (hoặc thu) khoảng bằng phân vị ⌈(n+1)·level⌉/n của E trên tập hiệu chỉnh."""
    E = np.maximum(cal_lo - cal_y, cal_y - cal_hi)
    n = len(E)
    k = min(1.0, np.ceil((n + 1) * level / 100) / n)
    return float(np.quantile(E, k, method="higher"))


def rolling_origin(f: pd.DataFrame, feats_by_variant: dict[str, list[str]], min_train: int) -> pd.DataFrame:
    data = f[f["y"].notna() & f["persistence"].notna()].sort_index()
    n = len(data)
    rows = []
    origin = min_train
    while origin < n:
        train, test = data.iloc[:origin], data.iloc[origin:origin + STEP_DAYS]
        # rào chắn rò rỉ: mọi ngày mục tiêu trong tập huấn luyện phải ≤ ngày phát hành sớm nhất của tập kiểm định
        assert train["target_date"].max() <= test.index.min(), "rò rỉ: tập huấn luyện chứa mục tiêu tương lai"
        out = {}
        for v, feats in feats_by_variant.items():
            P = np.sort(_fit_predict(train, test, feats, ALPHAS), axis=1)          # chống giao cắt phân vị
            for k, a in enumerate(ALPHAS):
                out[f"{v}_q{a}"] = P[:, k]
            # CQR: mô hình biên huấn luyện trên phần đầu, hiệu chỉnh trên phần cuối (vẫn trong quá khứ)
            ncal = max(CAL_MIN, int(len(train) * CAL_FRAC))
            proper, cal = train.iloc[:-ncal], train.iloc[-ncal:]
            for lev, (lo_a, hi_a) in PAIRS.items():
                Pc = np.sort(_fit_predict(proper, cal, feats, [lo_a, hi_a]), axis=1)
                Pt = np.sort(_fit_predict(proper, test, feats, [lo_a, hi_a]), axis=1)
                q = cqr_adjust(cal["y"].values, Pc[:, 0], Pc[:, 1], lev)
                out[f"{v}_cqr{lev}_lo"], out[f"{v}_cqr{lev}_hi"] = np.maximum(Pt[:, 0] - q, 0), Pt[:, 1] + q
        err = (train["y"] - train["persistence"]).values
        qp = np.quantile(err, ALPHAS)
        for i, (idx, r) in enumerate(test.iterrows()):
            rows.append({"issue_date": idx, "target_date": r["target_date"], "y": r["y"], "n_train": len(train),
                         **{k: v[i] for k, v in out.items()},
                         "pers": r["persistence"], **{f"pers_q{a}": r["persistence"] + qp[k] for k, a in enumerate(ALPHAS)}})
        origin += STEP_DAYS
    return pd.DataFrame(rows)


def metrics(fc: pd.DataFrame, variants: list[str]) -> dict:
    out = {}
    specs = [("persistence", "pers", "pers_q0.1", "pers_q0.9", "pers_q0.025", "pers_q0.975")]
    for v in variants:
        specs.append((v, f"{v}_q0.5", f"{v}_q0.1", f"{v}_q0.9", f"{v}_q0.025", f"{v}_q0.975"))
        specs.append((f"{v}_cqr", f"{v}_q0.5", f"{v}_cqr80_lo", f"{v}_cqr80_hi", f"{v}_cqr95_lo", f"{v}_cqr95_hi"))
    obs = fc.y > 50
    lim = fc.target_date.map(qcvn_24h_limit).astype(float)     # 50 trước 2026, 45 từ 01/01/2026
    obs_q = fc.y > lim
    for name, med, lo80, hi80, lo95, hi95 in specs:
        e = fc[med] - fc["y"]
        pr = fc[med] > 50
        out[name] = {"MAE": round(float(e.abs().mean()), 2), "RMSE": round(float(np.sqrt((e ** 2).mean())), 2),
                     "bias": round(float(e.mean()), 2),
                     "cover80_pct": round(100 * float(((fc.y >= fc[lo80]) & (fc.y <= fc[hi80])).mean()), 1),
                     "cover95_pct": round(100 * float(((fc.y >= fc[lo95]) & (fc.y <= fc[hi95])).mean()), 1),
                     "width80": round(float((fc[hi80] - fc[lo80]).mean()), 1), "width95": round(float((fc[hi95] - fc[lo95]).mean()), 1),
                     "exceed50_hit_rate_pct": round(100 * float((pr & obs).sum() / max(obs.sum(), 1)), 1),
                     "exceed50_false_alarm_pct": round(100 * float((pr & ~obs).sum() / max(pr.sum(), 1)), 1)}
        # quy tắc cảnh báo (mô tả, đặt sau khi xem kết quả): cảnh báo khi CẬN TRÊN khoảng 80 % > 50 µg/m³
        wn = fc[hi80] > 50
        out[name]["warn_upper80_hit_rate_pct"] = round(100 * float((wn & obs).sum() / max(obs.sum(), 1)), 1)
        out[name]["warn_upper80_false_alarm_pct"] = round(100 * float((wn & ~obs).sum() / max(wn.sum(), 1)), 1)
        out[name]["warn_upper80_days_pct"] = round(100 * float(wn.mean()), 1)
        # theo ngưỡng QCVN áp dụng cho NGÀY MỤC TIÊU (50/45)
        pq, wq = fc[med] > lim, fc[hi80] > lim
        out[name]["qcvn_hit_rate_pct"] = round(100 * float((pq & obs_q).sum() / max(obs_q.sum(), 1)), 1)
        out[name]["qcvn_false_alarm_pct"] = round(100 * float((pq & ~obs_q).sum() / max(pq.sum(), 1)), 1)
        out[name]["qcvn_warn_upper80_hit_rate_pct"] = round(100 * float((wq & obs_q).sum() / max(obs_q.sum(), 1)), 1)
        out[name]["qcvn_warn_upper80_false_alarm_pct"] = round(100 * float((wq & ~obs_q).sum() / max(wq.sum(), 1)), 1)
    for v in variants:
        arr = np.c_[np.abs(fc[f"{v}_q0.5"] - fc.y), np.abs(fc["pers"] - fc.y)]
        p, lo, hi = block_bootstrap(arr, lambda r: np.mean(r[:, 0]) - np.mean(r[:, 1]))
        out[f"mae_diff_{v}_minus_pers"] = {"est": round(float(p), 2), "ci95": [round(float(lo), 2), round(float(hi), 2)]}
        out[f"skill_mae_pct_{v}"] = round(100 * (1 - out[v]["MAE"] / out["persistence"]["MAE"]), 1)
    out["n_test_days"] = int(len(fc)); out["n_exceed50_days"] = int(obs.sum()); out["n_exceed_qcvn_days"] = int(obs_q.sum())
    out["test_from"], out["test_to"] = str(fc.target_date.min().date()), str(fc.target_date.max().date())
    season = fc.target_date.dt.month.map({12: "Đông", 1: "Đông", 2: "Đông", 3: "Xuân", 4: "Xuân", 5: "Xuân",
                                         6: "Hè", 7: "Hè", 8: "Hè", 9: "Thu", 10: "Thu", 11: "Thu"})
    out["by_season_MAE"] = {s: {"n": int(len(g)), "persistence": round(float((g.pers - g.y).abs().mean()), 2),
                                **{v: round(float((g[f"{v}_q0.5"] - g.y).abs().mean()), 2) for v in variants}}
                            for s, g in fc.assign(season=season).groupby("season")}
    return out


def final_forecast(f: pd.DataFrame, feats: list[str], variant: str) -> dict:
    """Huấn luyện trên TOÀN BỘ dữ liệu có mục tiêu; dự báo cho ngày phát hành cuối có đặc trưng PM2.5.
    Khoảng 80/95 % hiệu chỉnh CQR với 25 % cuối làm tập hiệu chỉnh."""
    train = f[f["y"].notna() & f["persistence"].notna()]
    last = f[f["last24_mean"].notna()].iloc[[-1]]
    P = np.sort(_fit_predict(train, last, feats, ALPHAS)[0])
    ncal = max(CAL_MIN, int(len(train) * CAL_FRAC))
    proper, cal = train.iloc[:-ncal], train.iloc[-ncal:]
    iv = {}
    for lev, (lo_a, hi_a) in PAIRS.items():
        Pc = np.sort(_fit_predict(proper, cal, feats, [lo_a, hi_a]), axis=1)
        Pt = np.sort(_fit_predict(proper, last, feats, [lo_a, hi_a])[0])
        q = cqr_adjust(cal["y"].values, Pc[:, 0], Pc[:, 1], lev)
        iv[f"cqr{lev}"] = [round(float(max(Pt[0] - q, 0)), 1), round(float(Pt[1] + q), 1)]
    miss_wx = [c for c in feats if c.startswith("wx_") and pd.isna(last[c].iloc[0])]
    return {"variant": variant, "issue_time_local": f"{last.index[0].date()} {ISSUE_HOUR}:00",
            "data_until_local": f"{last.index[0].date()} {ISSUE_HOUR}:00", "target_date": str(last["target_date"].iloc[0].date()),
            "median": round(float(P[2]), 1), "raw_quantiles": {str(a): round(float(v), 1) for a, v in zip(ALPHAS, P)},
            "intervals_cqr": iv, "persistence": round(float(last["persistence"].iloc[0]), 1),
            "missing_weather_features": miss_wx, "n_train": int(len(train))}


def importance(f: pd.DataFrame, feats: list[str]) -> dict:
    train = f[f["y"].notna() & f["persistence"].notna()]
    m = lgb.LGBMRegressor(alpha=0.5, importance_type="gain", **PARAMS).fit(train[feats], train["y"])
    imp = pd.Series(m.feature_importances_, index=feats)
    imp = 100 * imp / imp.sum()
    return imp.sort_values(ascending=False).round(1).head(10).to_dict()


# --------------------------------------------------------------------------- hình
def fig_forecast(fc: pd.DataFrame, st: int, met: dict, v: str) -> str:
    setup()
    fig, ax = plt.subplots(figsize=(10, 3.4))
    fc = fc.sort_values("target_date").reset_index(drop=True)
    x, lo95, hi95 = fc.target_date, fc[f"{v}_cqr95_lo"], fc[f"{v}_cqr95_hi"]
    # ngắt dải và đường tại khoảng trống > 2 ngày để không "nối" qua giai đoạn thiếu dữ liệu
    g = fc.set_index("target_date").reindex(pd.date_range(x.min(), x.max(), freq="D"))
    xg = g.index
    ax.fill_between(xg, g[f"{v}_cqr95_lo"], g[f"{v}_cqr95_hi"], color=COL["pale"], lw=0, label="khoảng 95 % (CQR)")
    ax.fill_between(xg, g[f"{v}_cqr80_lo"], g[f"{v}_cqr80_hi"], color=COL["light"], lw=0, label="khoảng 80 % (CQR)")
    ax.plot(xg, g[f"{v}_q0.5"], color=COL["ink"], lw=1, label="LightGBM – trung vị")
    ax.plot(xg, g["pers"], color=COL["model"], lw=0.8, ls="--", label="persistence")
    out = (fc.y < lo95) | (fc.y > hi95)
    ax.plot(x[~out], fc.y[~out], ".", ms=3, color=COL["ink"], label="quan sát")
    ax.plot(x[out], fc.y[out], "o", ms=4, mfc="none", mec=COL["accent"], label="quan sát ngoài khoảng 95 %")
    ax.plot(xg, [qcvn_24h_limit(d) for d in xg], color=COL["accent"], ls="--", lw=0.8, drawstyle="steps-post")
    ax.text(x.min(), 51.5, "QCVN 24 h: 50 → 45 từ 01/01/2026", fontsize=6.5, color=COL["accent"])
    ax.set_ylim(bottom=0)
    ax.set_ylabel("PM2.5 TB ngày D+1 (µg/m³)")
    lab = STATION_ROLES[st]["label"]
    ax.set_title(f"Trạm {st} – {lab.lower()}: dự báo rolling-origin, phát hành 20:00 ngày D "
                 f"(MAE {met[v]['MAE']:.1f} vs persistence {met['persistence']['MAE']:.1f}; n = {met['n_test_days']})".replace(".", ","),
                 fontsize=9)
    ax.legend(fontsize=6.8, ncol=4, loc="upper left")
    fig.tight_layout()
    return _save(fig, f"gd3_model_du_bao_{st}.png")


def fig_calibration(results: dict) -> str:
    """Độ phủ thực tế vs danh nghĩa: persistence, LightGBM gốc, LightGBM + CQR – mỗi trạm một ô (không gộp)."""
    setup()
    fig, axes = plt.subplots(1, len(results), figsize=(9.5, 3.4), sharey=True)
    for ax, (st, (met, v)) in zip(np.atleast_1d(axes), results.items()):
        for name, lab, mk, col, ls in (("persistence", "persistence (phân vị sai số)", "s", COL["model"], "--"),
                                       (v, "LightGBM gốc", "o", COL["mid"], ":"), (f"{v}_cqr", "LightGBM + CQR", "o", COL["ink"], "-")):
            ax.plot([80, 95], [met[name]["cover80_pct"], met[name]["cover95_pct"]], marker=mk, color=col, ls=ls, lw=1.3, label=lab)
        ax.fill_between([75, 100], [70, 95], [80, 105], color=COL["pale"], lw=0, zorder=0)
        ax.plot([75, 100], [75, 100], color=COL["mid"], ls=":", lw=0.8)
        ax.set_xlim(75, 100); ax.set_ylim(50, 100)
        ax.set_xticks([80, 95]); ax.set_xlabel("độ phủ danh nghĩa (%)")
        ax.set_title(f"Trạm {st} – {'đánh giá chính' if STATION_ROLES[st]['role'] == 'primary' else 'chỉ trình diễn'} · biến thể {v}", fontsize=8.5)
    np.atleast_1d(axes)[0].set_ylabel("độ phủ thực tế (%)")
    np.atleast_1d(axes)[0].legend(fontsize=7, loc="lower right")
    np.atleast_1d(axes)[0].text(76, 97, "dải xám: ±5 điểm % (tiêu chí US2)", fontsize=6.8, color=COL["dark"])
    fig.tight_layout()
    return _save(fig, "gd3_model_do_phu.png")


def _save(fig, name):
    fig.savefig(FIGURES / name)
    plt.close(fig)
    return name


def write_forecast_dictionary(fc: pd.DataFrame) -> None:
    """Từ điển dữ liệu cho forecast_rolling_<trạm>.parquet (sinh từ cột thực tế)."""
    rows = []
    for c in fc.columns:
        if c in ("issue_date",):
            r = ("thời gian", "ngày, UTC+7", "Ngày phát hành D (dự báo lúc 20:00, dùng dữ liệu đến hết giờ 19:00–20:00)")
        elif c == "target_date":
            r = ("thời gian", "ngày, UTC+7", "Ngày mục tiêu D+1")
        elif c == "y":
            r = ("tỉ lệ", "µg/m³", "PM2.5 trung bình ngày D+1 quan sát (≥18 giờ hợp lệ)")
        elif c == "n_train":
            r = ("tỉ lệ", "ngày", "Số mẫu huấn luyện tại gốc thời gian (origin) đó")
        elif c == "pers":
            r = ("tỉ lệ", "µg/m³", "Dự báo persistence = TB 24 giờ cuối trước 20:00 ngày D")
        elif c.startswith("pers_q"):
            r = ("tỉ lệ", "µg/m³", f"Persistence + phân vị {c[6:]} của sai số trên tập huấn luyện")
        elif "_cqr" in c:
            v, rest = c.split("_cqr")
            lev, side = rest.split("_")
            r = ("tỉ lệ", "µg/m³", f"Biến thể {v}: cận {'dưới' if side == 'lo' else 'trên'} khoảng {lev} % sau hiệu chỉnh CQR (cận dưới cắt tại 0)")
        elif "_q" in c:
            v, a = c.split("_q")
            r = ("tỉ lệ", "µg/m³", f"Biến thể {v}: phân vị {a} (LightGBM quantile, đã sắp xếp chống giao cắt)")
        else:
            r = ("–", "–", "")
        rows.append({"bang": "forecast_rolling_<trạm>", "bien": c, "kieu_du_lieu": str(fc[c].dtype),
                     "kieu_bien": r[0], "don_vi": r[1], "mo_ta": r[2]})
    DICTIONARY.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(DICTIONARY / "forecast_data_dictionary.csv", index=False, encoding="utf-8-sig")


VARIANT_PRIMARY = {2161292: "lgb_full", 4946812: "lgb_pm"}   # 4946812 trình diễn hiện hành: thời tiết tái phân tích công bố trễ (bản tải chỉ đến 07/12/2026 06:00) nên không có lúc 20:00


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = {"issue_hour_local": ISSUE_HOUR, "alphas": ALPHAS, "step_days": STEP_DAYS, "params": dict(PARAMS), "seed": SEED,
           "cqr": {"cal_frac": CAL_FRAC, "cal_min": CAL_MIN},
           "variants": {"lgb_full": "PM2.5 + lịch + thời tiết tái phân tích đến 19:00–20:00 ngày D",
                        "lgb_pm": "chỉ PM2.5 + lịch (vận hành được lúc 20:00 vì không cần dữ liệu tái phân tích trễ)"}}
    cal_input = {}
    for st in (2161292, 4946812):
        f, feats = station_frame(st)
        fv = {"lgb_full": feats, "lgb_pm": FEATS_PM}
        fc = rolling_origin(f, fv, MIN_TRAIN[st])
        fc.to_parquet(PROCESSED / f"forecast_rolling_{st}.parquet", index=False)
        write_forecast_dictionary(fc)
        met = metrics(fc, list(fv))
        v = VARIANT_PRIMARY[st]
        cal_input[st] = (met, v)
        out[str(st)] = {"role": STATION_ROLES[st]["role"], "caveat": STATION_ROLES[st]["caveat"], "weather_point": WX_POINT[st],
                        "n_samples": int((f.y.notna() & f.persistence.notna()).sum()), "min_train": MIN_TRAIN[st],
                        "primary_variant": v, "features": fv, "metrics": met,
                        "importance_gain_pct_top10": importance(f, fv[v]),
                        "final_forecast": final_forecast(f, fv[v], v), "figure": fig_forecast(fc, st, met, v)}
    out["calibration_figure"] = fig_calibration(cal_input)
    (PROCESSED / "gd3_model.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for st in ("2161292", "4946812"):
        m = out[st]["metrics"]
        for k in ("persistence", "lgb_full", "lgb_full_cqr", "lgb_pm", "lgb_pm_cqr"):
            print(st, k, m[k])
        print(st, {k: v for k, v in m.items() if k.startswith(("mae_diff", "skill"))})
        print("   by season", m["by_season_MAE"]); print("   imp", out[st]["importance_gain_pct_top10"]); print("   final", out[st]["final_forecast"])


if __name__ == "__main__":
    main()

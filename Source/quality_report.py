"""GĐ1 – Báo cáo chất lượng dữ liệu thô (mọi con số đều tính từ Data/raw).

Chạy:  python -m Source.quality_report
Ra:    Reports/GD1_bao_cao_chat_luong_du_lieu.md
       Data/processed/gd1_quality_summary.json
       Figures/gd1_*.png
Không sửa/xoá dữ liệu thô; chỉ đếm và ĐÁNH DẤU vấn đề.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from Source.config import (FIGURES, LOCAL_TZ, MIN_HOURS_PER_DAY, OPENAQ_STATIONS, PROCESSED, RAW, REPORTS,
                        SCREEN_C1_MIN_PAIRS, SCREEN_C2_MIN_DAYS_PER_MONTH, SCREEN_C3_MIN_SHARE_RECENT,
                        SCREEN_C3_WINDOW_DAYS, STATION_ROLES)

SENTINELS = (-999.0, -9999.0)  # mã "không có dữ liệu" quan sát được trong tệp gốc
STUCK_RUN_H = 4         # >= 4 giờ liên tiếp cùng một giá trị -> nghi "kẹt"
OUTLIER_ABS = 1000.0     # µg/m³ – vượt giới hạn vật lý hợp lý của PM2.5 xung quanh
HAMPEL_K, HAMPEL_W = 6.0, 24  # Hampel: |x - median_24h| > 6 * 1.4826 * MAD_24h


# =========================================================================== OpenAQ
def load_openaq(loc: int) -> pd.DataFrame:
    files = sorted((RAW / "openaq" / f"locationid={loc}").rglob("*.csv.gz"))
    if not files:
        return pd.DataFrame()
    df = pd.concat((pd.read_csv(f, compression="gzip") for f in files), ignore_index=True)
    df["_offset"] = df["datetime"].astype(str).str[-6:]
    df["dt_utc"] = pd.to_datetime(df["datetime"], utc=True, format="ISO8601")
    df["dt_local"] = df["dt_utc"].dt.tz_convert(LOCAL_TZ)
    df["_n_files"] = len(files)
    return df


def _runs(values: pd.Series) -> pd.Series:
    """Độ dài chuỗi giá trị giống nhau liên tiếp mà mỗi điểm thuộc về."""
    grp = (values != values.shift()).cumsum()
    return values.groupby(grp).transform("size")


def hourly_usable(pm: pd.DataFrame) -> dict:
    """Chuỗi PM2.5 giờ "dùng được" (UTC, tần suất giờ, NaN = thiếu) từ bản ghi gốc một trạm.

    Dùng chung cho báo cáo GĐ1 và các hình/phân tích sau – một logic duy nhất.
"""
    # --- chuẩn hoá về chuỗi giờ ---------------------------------------------------------
    # mã thiếu & giá trị âm được đánh dấu ở MỨC BẢN GHI GỐC rồi loại trước khi lấy trung bình
    sentinel_rec = pm["value"].isin(SENTINELS)
    neg_rec = (pm["value"] < 0) & ~sentinel_rec
    # OpenAQ dùng chuẩn "kết thúc giờ": mốc 03:00 = dữ liệu 02:00–02:59 (docs.openaq.org/using-the-api/dates-datetimes).
    # -> chỉ số chuỗi giờ là GIỜ BẮT ĐẦU khoảng đo: (mốc - 1 giây).floor("h"); áp dụng cho cả dữ liệu giờ và 5 phút.
    pm = pm.assign(hour_start=(pm["dt_utc"] - pd.Timedelta(seconds=1)).dt.floor("h"))
    good = pm[~sentinel_rec & ~neg_rec]
    step_min = float(pm.drop_duplicates("dt_utc")["dt_utc"].diff().dt.total_seconds().div(60).median())
    if step_min >= 60:
        # dữ liệu giờ: một giá trị/giờ (trung vị nếu >1 sensor)
        hourly = good.groupby("hour_start")["value"].median()
        need = 1
        rejected_incomplete = 0
    else:
        # dữ liệu dưới giờ (vd. 5 phút): trung bình theo giờ, cần >= 75 % số mẫu
        need = int(np.ceil(0.75 * 60 / step_min))
        agg = good.groupby("hour_start")["value"].agg(["mean", "size"])
        hourly = agg.loc[agg["size"] >= need, "mean"]
        rejected_incomplete = int((agg["size"] < need).sum())
    full_idx = pd.date_range(pm["hour_start"].min(), pm["hour_start"].max(), freq="h")
    s = hourly.reindex(full_idx)
    present = s.notna()
    return {"s": s, "present": present, "hourly": hourly, "full_idx": full_idx, "step_min": step_min,
            "need": need, "rejected_incomplete": rejected_incomplete,
            "sentinel_rec": sentinel_rec, "neg_rec": neg_rec}


def daily_valid(loc: int) -> pd.Series:
    """Số giờ dùng được theo ngày (giờ địa phương) của một trạm – cho hình dòng thời gian."""
    df = load_openaq(loc)
    pm = df[df["parameter"].astype(str).str.lower().isin(["pm25", "pm2.5"])].sort_values("dt_utc")
    s = hourly_usable(pm)["s"]
    s.index = s.index.tz_convert(LOCAL_TZ)
    return s.notna().groupby(s.index.date).sum()


def openaq_quality(loc: int) -> tuple[dict, pd.DataFrame | None]:
    df = load_openaq(loc)
    if df.empty:
        return {"loc": loc, "status": "KHÔNG CÓ DỮ LIỆU"}, None
    meta = {
        "loc": loc,
        "n_files": int(df["_n_files"].iloc[0]),
        "n_raw_rows_all_parameters": int(len(df)),
        "location_names": sorted(df["location"].astype(str).unique().tolist()),
        "lat_lon": sorted({(round(a, 5), round(b, 5)) for a, b in zip(df["lat"], df["lon"])}),
        "parameters": df.groupby("parameter")["units"].agg(lambda s: sorted(s.astype(str).unique())).to_dict(),
        "sensors_by_param": df.groupby("parameter")["sensors_id"].agg(lambda s: sorted(s.unique().tolist())).to_dict(),
        "tz_offsets_in_source": df["_offset"].value_counts().to_dict(),
        "columns": list(df.columns[:9]),
    }
    pm = df[df["parameter"].astype(str).str.lower().isin(["pm25", "pm2.5"])].copy()
    if pm.empty:
        meta["status"] = "KHÔNG CÓ PM2.5"
        return meta, None
    pm = pm.sort_values("dt_utc")
    n = len(pm)
    exact_dup = pm.duplicated(["sensors_id", "dt_utc", "value"]).sum()
    key_dup = pm.duplicated(["sensors_id", "dt_utc"], keep=False)
    conflict = pm[key_dup].groupby(["sensors_id", "dt_utc"])["value"].nunique().gt(1).sum()
    non_hour = (pm["dt_utc"].dt.minute != 0).sum()

    h = hourly_usable(pm)
    s, present, hourly, full_idx = h["s"], h["present"], h["hourly"], h["full_idx"]
    step_min, need, rejected_incomplete = h["step_min"], h["need"], h["rejected_incomplete"]
    sentinel_rec, neg_rec = h["sentinel_rec"], h["neg_rec"]
    hourly_raw = pm.groupby("dt_utc")["value"].median()
    sentinel = hourly_raw.isin(SENTINELS)

    v = hourly
    n_sentinel = int(sentinel_rec.sum())
    neg = int(neg_rec.sum())
    zero = int((v == 0).sum())
    runs = _runs(v.reindex(full_idx)).where(present)
    stuck = int(((runs >= STUCK_RUN_H) & (s.diff().eq(0) | s.diff(-1).eq(0)) & present).sum())
    med = s.rolling(HAMPEL_W, center=True, min_periods=12).median()
    mad = (s - med).abs().rolling(HAMPEL_W, center=True, min_periods=12).median()
    hampel = int(((s - med).abs() > HAMPEL_K * 1.4826 * mad.replace(0, np.nan)).sum())
    too_high = int((v > OUTLIER_ABS).sum())

    # khoảng trống
    gap_id = present.cumsum()
    gaps = (~present).groupby(gap_id).sum()
    gaps = gaps[gaps > 0]
    gap_bins = pd.cut(gaps, [0, 1, 3, 6, 24, 24 * 7, np.inf],
                      labels=["1h", "2–3h", "4–6h", "7–24h", "1–7 ngày", ">7 ngày"]).value_counts().sort_index()

    # theo giờ địa phương
    loc_series = s.copy()
    loc_series.index = loc_series.index.tz_convert(LOCAL_TZ)
    day_cnt = loc_series.notna().groupby(loc_series.index.date).sum()
    all_days = pd.date_range(min(day_cnt.index), max(day_cnt.index), freq="D").date
    day_ok = (day_cnt.reindex(all_days, fill_value=0) >= MIN_HOURS_PER_DAY)
    valid_days = int(day_ok.sum())
    # cặp (D, D+1) đều hợp lệ = số mẫu dùng được cho dự báo ngày mai
    pairs = day_ok & day_ok.shift(-1, fill_value=False)
    run_id = (~day_ok).cumsum()
    longest_run = int(day_ok.groupby(run_id).sum().max())
    day_ok.index = pd.to_datetime(day_ok.index)
    pairs.index = day_ok.index
    valid_by_year = day_ok.groupby(day_ok.index.year).agg(["sum", "size"])
    pairs_by_year = pairs.groupby(pairs.index.year).sum()
    last_valid_day = str(day_ok[day_ok].index.max().date()) if day_ok.any() else None
    monthly_valid_days = day_ok.groupby([day_ok.index.year, day_ok.index.month]).agg(["sum", "size"])
    ym = loc_series.notna().groupby([loc_series.index.year, loc_series.index.month]).mean().unstack()
    by_year = loc_series.notna().groupby(loc_series.index.year).agg(["sum", "size"])
    by_year["pct"] = (100 * by_year["sum"] / by_year["size"]).round(1)

    q = {
        **meta,
        "status": "OK",
        "pm25_units": sorted(pm["units"].astype(str).unique()),
        "pm25_sensors": sorted(pm["sensors_id"].unique().tolist()),
        "first_local": str(loc_series.index.min()),
        "last_local": str(loc_series.index.max()),
        "n_records": int(n),
        "native_step_minutes": step_min,
        "hourly_rule": ("1 bản ghi/giờ" if step_min >= 60 else
                        f"trung bình giờ (floor) từ mẫu {step_min:g} phút, cần ≥ {need} mẫu/giờ"),
        "hours_rejected_incomplete": rejected_incomplete,
        "sentinel_missing_codes": n_sentinel,
        "sentinel_values_seen": sorted(float(x) for x in pm.loc[sentinel_rec, "value"].unique()),
        "exact_duplicates": int(exact_dup),
        "conflicting_duplicate_keys": int(conflict),
        "non_hourly_timestamps": int(non_hour),
        "expected_hours": int(len(full_idx)),
        "present_hours": int(present.sum()),
        "pct_present": round(100 * present.mean(), 2),
        "negatives": neg,
        "zeros": zero,
        "stuck_points_run>=%d" % STUCK_RUN_H: stuck,
        "hampel_flags": hampel,
        "values_gt_%d" % OUTLIER_ABS: too_high,
        "value_describe": {k: round(float(x), 2) for k, x in v.describe(percentiles=[.01, .5, .99]).items()},
        "n_gaps": int(len(gaps)),
        "gap_length_hist": {str(k): int(x) for k, x in gap_bins.items()},
        "longest_gap_h": int(gaps.max()) if len(gaps) else 0,
        "interpolable_hours_le3": int(gaps[gaps <= 3].sum()),
        "calendar_days": int(len(day_cnt)),
        "valid_days_ge18h": valid_days,
        "pct_valid_days": round(100 * valid_days / len(day_ok), 1),
        "forecast_pairs_D_D+1": int(pairs.sum()),
        "longest_run_valid_days": longest_run,
        "last_valid_day": last_valid_day,
        "coverage_by_year": {int(y): {"hours": int(r["sum"]), "pct": float(r["pct"]),
                                      "valid_days": int(valid_by_year.loc[y, "sum"]),
                                      "days": int(valid_by_year.loc[y, "size"]),
                                      "pairs": int(pairs_by_year.loc[y])} for y, r in by_year.iterrows()},
        "monthly_valid_days": {f"{y}-{m:02d}": f"{int(r['sum'])}/{int(r['size'])}"
                               for (y, m), r in monthly_valid_days.iterrows()},
    }
    return q, ym


def plot_coverage(ym: pd.DataFrame, loc: int) -> Path:
    fig, ax = plt.subplots(figsize=(7, 0.35 * len(ym) + 1.2))
    im = ax.imshow(ym.values * 100, aspect="auto", cmap="Greys", vmin=0, vmax=100)
    ax.set_yticks(range(len(ym)), ym.index)
    ax.set_xticks(range(ym.shape[1]), [f"T{m}" for m in ym.columns])
    for (i, j), val in np.ndenumerate(ym.values):
        if not np.isnan(val):
            ax.text(j, i, f"{val*100:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if val > 0.6 else "black")
    ax.set_title(f"Tỉ lệ giờ PM2.5 dùng được (%) – OpenAQ {loc} (giờ UTC+7)", fontsize=10)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.03, label="%")
    fig.tight_layout()
    out = FIGURES / f"gd1_coverage_openaq_{loc}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


# =========================================================================== Open-Meteo
EXCLUDED_FILES: list[str] = []


def load_om(kind: str) -> pd.DataFrame:
    """Đọc JSON gốc; bỏ qua (và ghi nhận) tệp không khớp toạ độ điểm trong points.csv."""
    rows = []
    pts_path = RAW / "openmeteo" / "geocoding" / "points.csv"
    pts = pd.read_csv(pts_path).set_index("point_id") if pts_path.exists() else None
    for f in sorted((RAW / "openmeteo" / kind).glob("*.json.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            js = json.load(fh)
        pid, req = f.name.rsplit("_", 1)[0], js.get("_request", {})
        if pts is not None and (pid not in pts.index
                                or abs(float(req.get("latitude", 1e9)) - pts.at[pid, "lat"]) > 1e-4
                                or abs(float(req.get("longitude", 1e9)) - pts.at[pid, "lon"]) > 1e-4):
            if f"{kind}/{f.name}" not in EXCLUDED_FILES:
                EXCLUDED_FILES.append(f"{kind}/{f.name}")
            continue
        h = pd.DataFrame(js["hourly"])
        h["point_id"] = f.name.rsplit("_", 1)[0]
        # toạ độ ô lưới mà API thực sự dùng (khác toạ độ yêu cầu)
        h["grid_lat"], h["grid_lon"] = js.get("latitude"), js.get("longitude")
        req = js.get("_request", {})
        h["req_lat"], h["req_lon"] = req.get("latitude"), req.get("longitude")
        h.attrs["units"] = js.get("hourly_units", {})
        rows.append((h, js.get("hourly_units", {}), js.get("timezone"), js.get("latitude"), js.get("longitude")))
    if not rows:
        return pd.DataFrame()
    df = pd.concat([r[0] for r in rows], ignore_index=True)
    df.attrs["units"] = rows[0][1]
    df.attrs["timezones"] = sorted({str(r[2]) for r in rows})
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df


def om_quality(kind: str) -> dict:
    df = load_om(kind)
    if df.empty:
        return {"kind": kind, "status": "KHÔNG CÓ DỮ LIỆU"}
    vars_ = [c for c in df.columns if c not in ("time", "point_id", "grid_lat", "grid_lon", "req_lat", "req_lon")]
    out = {"kind": kind, "status": "OK", "n_points": int(df["point_id"].nunique()),
           "units": df.attrs["units"], "api_timezone": df.attrs["timezones"],
           "time_min_utc": str(df["time"].min()), "time_max_utc": str(df["time"].max()),
           "n_rows": int(len(df)), "dup_point_time": int(df.duplicated(["point_id", "time"]).sum())}
    out["pct_missing"] = {v: round(float(100 * df[v].isna().mean()), 2) for v in vars_}
    tmax = df.groupby("point_id")["time"].max()
    out["points_incomplete"] = {k: str(v.date()) for k, v in tmax[tmax < tmax.max() - pd.Timedelta(days=30)].items()}
    if "boundary_layer_height" in df:
        blh = df[df["boundary_layer_height"].isna()]
        if len(blh):
            out["boundary_layer_height_missing_span_utc"] = [str(blh.time.min()), str(blh.time.max())]
    out["negatives"] = {v: int((df[v] < 0).sum()) for v in vars_ if pd.api.types.is_numeric_dtype(df[v])}
    # bước thời gian thực sự có giá trị (CAMS global dự kiến 3 giờ)
    if kind == "cams":
        nn = df.dropna(subset=["pm2_5"])
        step = nn.sort_values("time").groupby("point_id")["time"].diff().dt.total_seconds().div(3600)
        out["pm25_value_step_h_counts"] = {str(k): int(x) for k, x in step.value_counts().head(5).items()}
        first = nn.groupby("point_id")["time"].min()
        out["pm25_first_value_utc_range"] = [str(first.min()), str(first.max())]
    return out


def grid_cells(kind: str) -> pd.DataFrame:
    """Xác định các điểm dùng chung ô lưới mô hình bằng CHUỖI GIÁ TRỊ TRÙNG HỆT.

    Toạ độ API trả về (`grid_lat/lon`) đã được làm tròn và không phản ánh đúng ô mô hình
    (GĐ1 phát hiện: hai điểm cùng toạ độ trả về có chuỗi khác nhau, hai điểm khác toạ độ có chuỗi trùng),
    nên chỉ giữ lại để tham khảo.
    """
    df = load_om(kind)
    if df.empty:
        return pd.DataFrame()
    var = "pm2_5" if kind == "cams" else "temperature_2m"
    pts = pd.read_csv(RAW / "openmeteo" / "geocoding" / "points.csv")
    piv = df.pivot_table(index="time", columns="point_id", values=var).round(4)
    key = piv.apply(lambda c: hash(tuple(c.fillna(-9e9).values)))
    gid = key.map({k: i for i, k in enumerate(pd.unique(key))})
    g = (df.groupby("point_id")[["grid_lat", "grid_lon", "req_lat", "req_lon"]].first()
         .join(gid.rename("cell_group")).reset_index()
         .merge(pts[["point_id", "province", "kind"]], on="point_id", how="left"))
    g["shared_cell"] = g.groupby("cell_group")["point_id"].transform("size") > 1
    g["shares_with"] = g.apply(lambda r: ", ".join(sorted(
        g.loc[(g.cell_group == r.cell_group) & (g.point_id != r.point_id), "point_id"])), axis=1)
    g["shares_with_province"] = g.apply(lambda r: ", ".join(sorted(
        g.loc[(g.cell_group == r.cell_group) & (g.point_id != r.point_id) & (g.kind == "province_seat"), "province"])), axis=1)
    g["criterion"] = f"chuỗi {var} trùng hệt"
    return g.sort_values(["cell_group", "point_id"])


def _metrics(j: pd.DataFrame) -> dict:
    e = j["cams"] - j["station"]
    return {"n_days": len(j), "from": str(min(j.index)), "to": str(max(j.index)),
            "mean_station": round(j.station.mean(), 1), "mean_cams": round(j.cams.mean(), 1),
            "bias_cams_minus_station": round(e.mean(), 1), "MAE": round(e.abs().mean(), 1),
            "RMSE": round(float(np.sqrt((e ** 2).mean())), 1),
            "pearson_r": round(j.corr().iloc[0, 1], 3),
            "spearman_r": round(j.corr(method="spearman").iloc[0, 1], 3)}


def cams_vs_station() -> pd.DataFrame:
    """Đối chiếu PM2.5 CAMS (mô hình) với số đo OpenAQ tại cùng điểm, theo trung bình ngày (UTC+7).

    Ngày CAMS hợp lệ: nếu API trả giá trị mỗi giờ -> >= MIN_HOURS_PER_DAY giờ; nếu mỗi 3 giờ -> đủ 8/8 mốc.
    Thêm một dòng cho mỗi trạm tính trên những ngày CẢ HAI trạm cùng có số đo (tách hiệu ứng giai đoạn).
    """
    cams = load_om("cams")
    if cams.empty:
        return pd.DataFrame()
    joined = {}
    for loc in OPENAQ_STATIONS:
        pid = f"OAQ{loc}"
        c = cams[cams.point_id == pid].set_index("time")["pm2_5"].dropna()
        if c.empty:
            continue
        step_h = float(c.index.to_series().diff().dt.total_seconds().div(3600).mode().iloc[0])
        need = MIN_HOURS_PER_DAY if step_h <= 1 else int(round(24 / step_h))
        c.index = c.index.tz_convert(LOCAL_TZ)
        c_day = c.groupby(c.index.date).agg(["mean", "size"])
        c_day = c_day[c_day["size"] >= need]["mean"]
        df = load_openaq(loc)
        pm = hourly_usable(df[df.parameter == "pm25"].sort_values("dt_utc"))["s"].dropna()
        pm.index = pm.index.tz_convert(LOCAL_TZ)
        s_day = pm.groupby(pm.index.date).agg(["mean", "size"])
        s_day = s_day[s_day["size"] >= MIN_HOURS_PER_DAY]["mean"]
        joined[loc] = pd.concat({"station": s_day, "cams": c_day}, axis=1).dropna()
    out = []
    for loc, j in joined.items():
        out.append({"station": loc, "period": "toàn bộ", **(_metrics(j) if len(j) >= 10 else {"n_days": len(j)})})
    if len(joined) >= 2:
        common = sorted(set.intersection(*(set(j.index) for j in joined.values())))
        if len(common) >= 10:
            for loc, j in joined.items():
                out.append({"station": loc, "period": "ngày chung hai trạm", **_metrics(j.loc[common])})
    return pd.DataFrame(out)


def haversine_km(a, b) -> float:
    lat1, lon1, lat2, lon2 = map(np.radians, (*a, *b))
    h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return float(2 * 6371.0 * np.arcsin(np.sqrt(h)))


# =========================================================================== report
def fmt_table(d: dict, head=("Chỉ tiêu", "Giá trị")) -> str:
    lines = [f"| {head[0]} | {head[1]} |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in d.items()]
    return "\n".join(lines)


def forecast_sufficiency(q: dict, ref_date: str) -> dict:
    """Tiêu chí (đề xuất, nêu rõ trong báo cáo) để đánh giá trạm có đủ dữ liệu cho dự báo D+1."""
    mv = pd.Series({k: int(v.split("/")[0]) for k, v in q["monthly_valid_days"].items()})
    by_month = mv.groupby(mv.index.str[-2:]).sum()
    ref = pd.Timestamp(ref_date)
    last180 = {k: v for k, v in q["monthly_valid_days"].items()
               if pd.Timestamp(k + "-01") > ref - pd.Timedelta(days=SCREEN_C3_WINDOW_DAYS)}
    v180 = sum(int(v.split("/")[0]) for v in last180.values())
    d180 = sum(int(v.split("/")[1]) for v in last180.values())
    return {
        f"C1: tổng cặp (D,D+1) ≥ {SCREEN_C1_MIN_PAIRS}":
            f"{q['forecast_pairs_D_D+1']} → {'ĐẠT' if q['forecast_pairs_D_D+1'] >= SCREEN_C1_MIN_PAIRS else 'KHÔNG'}",
        f"C2: mọi tháng 1–12 có ≥ {SCREEN_C2_MIN_DAYS_PER_MONTH} ngày hợp lệ (gộp các năm)":
            f"tháng ít nhất = {int(by_month.min())} ngày → "
            f"{'ĐẠT' if len(by_month) == 12 and by_month.min() >= SCREEN_C2_MIN_DAYS_PER_MONTH else 'KHÔNG'}",
        f"C3: ≥ {SCREEN_C3_MIN_SHARE_RECENT:.0%} ngày hợp lệ trong ~6 tháng gần nhất (tính đến {ref.date()})":
            (f"{v180}/{d180} → {'ĐẠT' if v180 / d180 >= SCREEN_C3_MIN_SHARE_RECENT else 'KHÔNG'}" if d180
             else f"trạm không còn dữ liệu (ngày cuối {q['last_valid_day']}) → KHÔNG (chỉ dùng cho phân tích lịch sử)"),
    }


def main(locs: list[int] | None = None, out_name: str = "GD1_bao_cao_chat_luong_du_lieu.md") -> None:
    FIGURES.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    locs = locs or list(OPENAQ_STATIONS)
    ref_date = str(pd.Timestamp.now(tz=LOCAL_TZ).date())
    summary = {"generated_local": str(pd.Timestamp.now(tz=LOCAL_TZ).floor("s")), "openaq": {}, "openmeteo": {}}
    md = ["# GĐ1 – Báo cáo chất lượng dữ liệu thô", "",
          f"*Sinh tự động bởi `python -m Source.quality_report` lúc {summary['generated_local']}; "
          "mọi con số tính từ `Data/raw/`. Giờ địa phương UTC+7.*", "",
          "Quy ước: **giờ dùng được** = có bản ghi, không phải mã thiếu (−999/−9999), không âm. "
          f"**Ngày hợp lệ** = ≥ {MIN_HOURS_PER_DAY} giờ dùng được. **Cặp (D, D+1)** = hai ngày liên tiếp đều hợp lệ "
          "– đơn vị mẫu cho dự báo ngày mai.", ""]
    fig_no = 1
    md.append("## 1. OpenAQ (dữ liệu đo tại trạm)\n")
    for loc in locs:
        q, ym = openaq_quality(loc)
        summary["openaq"][loc] = q
        md.append(f"### Trạm {loc}\n")
        if loc in STATION_ROLES:
            md.append(f"**Vai trò:** {STATION_ROLES[loc]['label']}. *{STATION_ROLES[loc]['caveat']}*\n")
        md.append(fmt_table({k: v for k, v in q.items() if k not in ("coverage_by_year", "monthly_valid_days")}))
        if "coverage_by_year" in q:
            md.append("\n**Độ phủ theo năm (chỉ tính giá trị dùng được):**\n")
            md.append("| Năm | Giờ dùng được | % giờ | Ngày hợp lệ / số ngày | Cặp (D, D+1) |\n|---|---|---|---|---|")
            md += [f"| {y} | {r['hours']} | {r['pct']} | {r['valid_days']}/{r['days']} | {r['pairs']} |"
                   for y, r in q["coverage_by_year"].items()]
            md.append("\n**Ngày hợp lệ theo tháng (18 tháng cuối chuỗi):**\n")
            md.append("| Tháng | Ngày hợp lệ / số ngày |\n|---|---|")
            md += [f"| {k} | {v} |" for k, v in list(q["monthly_valid_days"].items())[-18:]]
            fs = forecast_sufficiency(q, ref_date)
            q["forecast_sufficiency"] = fs
            md.append("\n**Đánh giá đủ dữ liệu cho dự báo D+1 (tiêu chí đề xuất):**\n")
            md.append(fmt_table(fs, ("Tiêu chí", "Kết quả")))
        if ym is not None:
            p = plot_coverage(ym, loc)
            md.append(f"\n![Hình {fig_no}](../Figures/{p.name})\n")
            md.append(f"*Hình {fig_no}. Tỉ lệ giờ dùng được theo tháng – trạm {loc} (thang xám, in đen trắng được).*\n")
            fig_no += 1
        md.append("")
    ok = {l: q for l, q in summary["openaq"].items() if q.get("status") == "OK"}
    if len(ok) >= 2:
        (l1, a), (l2, b) = list(ok.items())[:2]
        ov_s, ov_e = max(a["first_local"], b["first_local"]), min(a["last_local"], b["last_local"])
        summary["overlap_local"] = [ov_s, ov_e] if ov_s < ov_e else None
        dist = haversine_km(a["lat_lon"][0], b["lat_lon"][0])
        summary["distance_km"] = round(dist, 2)
        md.append(f"**Hai trạm {l1} và {l2}:** cách nhau {dist:.2f} km; cùng hoạt động {summary['overlap_local']}.\n")

    md.append("## 2. Open-Meteo\n")
    pts = pd.read_csv(RAW / "openmeteo" / "geocoding" / "points.csv") if (RAW / "openmeteo" / "geocoding" / "points.csv").exists() else pd.DataFrame()
    for kind, label in (("weather", "Thời tiết lịch sử (tái phân tích)"), ("cams", "PM2.5 CAMS – DỮ LIỆU MÔ HÌNH")):
        q = om_quality(kind)
        have = sorted({f.name.rsplit("_", 1)[0] for f in (RAW / "openmeteo" / kind).glob("*.json.gz")})
        if not pts.empty:
            q["points_expected"] = int(len(pts))
            q["points_missing"] = sorted(set(pts.point_id) - set(have))
        q["files_excluded_coord_mismatch"] = [x for x in EXCLUDED_FILES if x.startswith(kind)]
        summary["openmeteo"][kind] = q
        md.append(f"### {label}\n")
        md.append(fmt_table(q))
        g = grid_cells(kind)
        if not g.empty:
            g.to_csv(PROCESSED / f"gd1_grid_cells_{kind}.csv", index=False, encoding="utf-8")
            sh = g[g.shared_cell]
            groups = [", ".join(x) for _, x in sh.groupby("cell_group")["point_id"]]
            summary["openmeteo"][kind]["n_cells"] = int(g.cell_group.nunique())
            summary["openmeteo"][kind]["shared_cell_groups"] = groups
            md.append(f"\n{len(g)} điểm thuộc {g.cell_group.nunique()} ô lưới phân biệt (tiêu chí: {g.criterion.iloc[0]}); "
                      f"nhóm dùng chung ô: {'; '.join('[' + x + ']' for x in groups) if groups else 'không có'} "
                      f"(chi tiết `Data/processed/gd1_grid_cells_{kind}.csv`).\n")
        md.append("")
    cv = cams_vs_station()
    md.append("## 3. Đối chiếu CAMS (mô hình) với số đo tại Hà Nội – trung bình ngày\n")
    if cv.empty:
        md.append("*Chưa có dữ liệu CAMS – mục này sẽ tự điền khi chạy lại sau khi tải CAMS.*\n")
    else:
        cv.to_csv(PROCESSED / "gd1_cams_vs_station.csv", index=False, encoding="utf-8")
        md.append(cv.to_markdown(index=False))
        md.append("\n*CAMS là dữ liệu mô hình. Nếu hai trạm nằm ở hai ô CAMS khác nhau (xem mục 2), "
                  "chênh lệch độ lệch giữa hai trạm gồm cả khác biệt ô mô hình lẫn khác biệt vị trí đo.*")
        summary["cams_vs_station"] = cv.to_dict(orient="records")
    n_raw = sum(q.get("n_raw_rows_all_parameters", 0) for q in summary["openaq"].values()) + \
        sum(q.get("n_rows", 0) for q in summary["openmeteo"].values())
    summary["n_raw_rows_total"] = int(n_raw)
    md.insert(5, f"**Tổng số dòng dữ liệu thô:** {n_raw:,} (OpenAQ mọi thông số + thời tiết + CAMS).\n".replace(",", "."))
    (PROCESSED / out_name.replace(".md", ".json").replace("GD1_bao_cao_chat_luong_du_lieu", "gd1_quality_summary")).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    out = REPORTS / out_name
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"-> {out}")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--loc", type=int, nargs="*", help="sàng lọc trạm ứng viên (ghi ra báo cáo riêng)")
    a = ap.parse_args()
    if a.loc:
        main(a.loc, "GD1_sang_loc_tram_" + "_".join(map(str, a.loc)) + ".md")
    else:
        main()

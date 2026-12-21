"""GĐ3 – Làm sạch & chuẩn hoá -> Data/processed (không sửa Data/raw).

Đầu ra (parquet):
  pm25_hourly.parquet   : chuỗi giờ mọi trạm, chỉ số = giờ BẮT ĐẦU (UTC+7), kèm cờ chất lượng
  pm25_daily.parquet    : trung bình ngày (chỉ khi >= 18 giờ quan sát), mức thứ tự, vượt chuẩn
  weather_hourly.parquet, weather_daily.parquet : thời tiết tái phân tích, UTC+7
  cams_hourly.parquet, cams_daily.parquet       : PM2.5 CAMS – DỮ LIỆU MÔ HÌNH, kèm nhóm ô lưới
  data_dictionary_processed.csv

Quy tắc (xem NHAT_KY_QUYET_DINH.md):
  - mã thiếu −999/−9999 và giá trị âm: đánh dấu, loại khỏi biến phân tích `pm25`
  - > 1000 µg/m³: đánh dấu `flag_implausible`, loại khỏi `pm25` (không có ở 3 trạm dùng)
  - kẹt (≥ 4 giờ cùng giá trị) và Hampel: CHỈ đánh dấu, giữ trong `pm25`
  - nội suy tuyến tính CHỈ cho khoảng trống ≤ 3 giờ -> cột `pm25_interp` + `flag_interpolated`
  - trung bình ngày chỉ từ giờ QUAN SÁT (không tính giờ nội suy), cần ≥ 18 giờ
"""
from __future__ import annotations

import gzip
import json

import numpy as np
import pandas as pd

from Source.config import DICTIONARY
from Source.config import (LOCAL_TZ, MAX_INTERP_GAP_H, MIN_HOURS_PER_DAY, OPENAQ_STATIONS, PROCESSED, RAW,
                        STATION_ROLES, WHO_24H, qcvn_24h_limit)
from Source.quality_report import HAMPEL_K, HAMPEL_W, OUTLIER_ABS, SENTINELS, STUCK_RUN_H, load_openaq

SEASON = {12: "Đông", 1: "Đông", 2: "Đông", 3: "Xuân", 4: "Xuân", 5: "Xuân",
          6: "Hè", 7: "Hè", 8: "Hè", 9: "Thu", 10: "Thu", 11: "Thu"}
LEVELS = ["≤ WHO", "WHO–QCVN", "> QCVN"]
DOW = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def gap_lengths(isna: pd.Series) -> pd.Series:
    """Độ dài khoảng trống (số giờ liên tiếp NaN) mà mỗi điểm NaN thuộc về; 0 nếu có dữ liệu."""
    grp = (~isna).cumsum()
    return isna.groupby(grp).transform("sum").where(isna, 0)


def interp_short(s: pd.Series, max_gap: int = MAX_INTERP_GAP_H) -> pd.Series:
    """Nội suy tuyến tính theo thời gian, CHỈ lấp khoảng trống ≤ max_gap giờ nằm giữa hai giá trị."""
    filled = s.interpolate(method="time", limit_area="inside")
    gl = gap_lengths(s.isna())
    return s.where(s.notna(), filled.where(gl <= max_gap))


def station_hourly(loc: int) -> pd.DataFrame:
    df = load_openaq(loc)
    pm = df[df["parameter"].astype(str).str.lower().isin(["pm25", "pm2.5"])].sort_values("dt_utc").copy()
    pm["hour_start"] = (pm["dt_utc"] - pd.Timedelta(seconds=1)).dt.floor("h")  # chuẩn "kết thúc giờ" của OpenAQ
    pm["is_code"] = pm["value"].isin(SENTINELS)
    pm["is_neg"] = (pm["value"] < 0) & ~pm["is_code"]
    step = float(pm.drop_duplicates("dt_utc")["dt_utc"].diff().dt.total_seconds().div(60).median())
    good = pm[~pm["is_code"] & ~pm["is_neg"]]
    g_all = pm.groupby("hour_start")
    out = pd.DataFrame({"n_records": g_all.size(), "n_code": g_all["is_code"].sum(), "n_neg": g_all["is_neg"].sum()})
    if step >= 60:
        val = good.groupby("hour_start")["value"].median()
        nval = good.groupby("hour_start").size()
        need = 1
    else:
        val = good.groupby("hour_start")["value"].mean()
        nval = good.groupby("hour_start").size()
        need = int(np.ceil(0.75 * 60 / step))
    out["pm25_raw_mean"] = val
    out["n_valid_samples"] = nval
    idx = pd.date_range(pm["hour_start"].min(), pm["hour_start"].max(), freq="h")
    out = out.reindex(idx)
    out[["n_records", "n_code", "n_neg", "n_valid_samples"]] = out[["n_records", "n_code", "n_neg", "n_valid_samples"]].fillna(0).astype(int)
    out["flag_missing_code"] = (out["n_code"] > 0) & (out["n_valid_samples"] == 0)
    out["flag_negative"] = (out["n_neg"] > 0) & (out["n_valid_samples"] == 0)
    out["flag_incomplete"] = (out["n_valid_samples"] > 0) & (out["n_valid_samples"] < need)
    out["flag_implausible"] = out["pm25_raw_mean"] > OUTLIER_ABS
    ok = (out["n_valid_samples"] >= need) & ~out["flag_implausible"]
    out["pm25"] = out["pm25_raw_mean"].where(ok)
    s = out["pm25"]
    run = s.groupby((s != s.shift()).cumsum()).transform("size").where(s.notna())
    out["flag_stuck"] = (run >= STUCK_RUN_H).fillna(False)
    med = s.rolling(HAMPEL_W, center=True, min_periods=12).median()
    mad = (s - med).abs().rolling(HAMPEL_W, center=True, min_periods=12).median()
    out["flag_hampel"] = ((s - med).abs() > HAMPEL_K * 1.4826 * mad.replace(0, np.nan)).fillna(False)
    out["gap_len_h"] = gap_lengths(s.isna()).astype(int)
    out["pm25_interp"] = interp_short(s)
    out["flag_interpolated"] = s.isna() & out["pm25_interp"].notna()
    out.index = out.index.tz_convert(LOCAL_TZ)
    out.index.name = "time"
    out = out.reset_index()
    out.insert(0, "station", loc)
    out["native_step_min"] = step
    return out


def daily_from_hourly(h: pd.DataFrame) -> pd.DataFrame:
    h = h.assign(date=h["time"].dt.tz_localize(None).dt.normalize())
    obs = h.dropna(subset=["pm25"])
    g = obs.groupby(["station", "date"])
    d = pd.DataFrame({"n_hours": g.size(), "pm25_obs_mean": g["pm25"].mean(), "pm25_max_h": g["pm25"].max(),
                      "n_flag_hampel": g["flag_hampel"].sum(), "n_flag_stuck": g["flag_stuck"].sum()})
    # độ nhạy: loại thêm giờ bị cờ kẹt/Hampel
    obs2 = obs[~obs["flag_hampel"] & ~obs["flag_stuck"]]
    g2 = obs2.groupby(["station", "date"])
    d["pm25_mean_excl_flagged"] = g2["pm25"].mean().where(g2.size() >= MIN_HOURS_PER_DAY)
    full = []
    for st, sub in d.groupby(level=0):
        dates = pd.date_range(sub.index.get_level_values(1).min(), sub.index.get_level_values(1).max(), freq="D")
        full.append(sub.droplevel(0).reindex(dates).assign(station=st))
    d = pd.concat(full).rename_axis("date").reset_index()
    d["n_hours"] = d["n_hours"].fillna(0).astype(int)
    d["valid"] = d["n_hours"] >= MIN_HOURS_PER_DAY
    d["pm25_mean"] = d["pm25_obs_mean"].where(d["valid"])
    return add_calendar_levels(d)


def add_calendar_levels(d: pd.DataFrame, col: str = "pm25_mean") -> pd.DataFrame:
    d["year"], d["month"] = d["date"].dt.year, d["date"].dt.month
    d["season"] = pd.Categorical(d["month"].map(SEASON), categories=["Đông", "Xuân", "Hè", "Thu"], ordered=False)
    d["dow"] = pd.Categorical(d["date"].dt.dayofweek.map(dict(enumerate(DOW))), categories=DOW, ordered=True)
    d["qcvn_limit"] = d["date"].map(qcvn_24h_limit)
    d["exceed_qcvn"] = (d[col] > d["qcvn_limit"]).where(d[col].notna())
    d["exceed_qcvn50"] = (d[col] > 50).where(d[col].notna())   # ngưỡng cố định 50 để so sánh các năm
    d["exceed_who"] = (d[col] > WHO_24H).where(d[col].notna())
    lvl = np.select([d[col] <= WHO_24H, d[col] <= d["qcvn_limit"]], [0, 1], 2)
    d["muc_nguong"] = pd.Categorical.from_codes(np.where(d[col].notna(), lvl, -1), categories=LEVELS, ordered=True)
    return d


# --------------------------------------------------------------------------- Open-Meteo
def _load_om(kind: str) -> pd.DataFrame:
    pts = pd.read_csv(RAW / "openmeteo" / "geocoding" / "points.csv").set_index("point_id")
    rows = []
    for f in sorted((RAW / "openmeteo" / kind).glob("*.json.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            js = json.load(fh)
        pid, req = f.name.rsplit("_", 1)[0], js.get("_request", {})
        if pid not in pts.index or abs(float(req["latitude"]) - pts.at[pid, "lat"]) > 1e-4 \
                or abs(float(req["longitude"]) - pts.at[pid, "lon"]) > 1e-4:
            continue  # tệp không khớp toạ độ điểm hiện hành (đã cách ly ở GĐ1)
        h = pd.DataFrame(js["hourly"])
        h["point_id"] = pid
        rows.append(h)
    df = pd.concat(rows, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"], utc=True).dt.tz_convert(LOCAL_TZ)
    df = df.drop_duplicates(["point_id", "time"]).sort_values(["point_id", "time"])
    return df.merge(pts[["province", "region", "kind", "lat", "lon"]].reset_index(), on="point_id", how="left")


def weather_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    w = _load_om("weather")
    w = w.assign(date=w["time"].dt.tz_localize(None).dt.normalize())
    agg = {"temperature_2m": "mean", "relative_humidity_2m": "mean", "dew_point_2m": "mean",
           "precipitation": "sum", "surface_pressure": "mean", "wind_speed_10m": "mean", "cloud_cover": "mean",
           "shortwave_radiation": "mean", "boundary_layer_height": "mean"}
    g = w.groupby(["point_id", "date"])
    d = g.agg(agg)
    d["blh_min"] = g["boundary_layer_height"].min()
    # hướng gió: trung bình vectơ (biến tuần hoàn)
    rad = np.deg2rad(w["wind_direction_10m"])
    w["_u"], w["_v"] = -w["wind_speed_10m"] * np.sin(rad), -w["wind_speed_10m"] * np.cos(rad)
    uv = w.groupby(["point_id", "date"])[["_u", "_v"]].mean()
    d["wind_u"], d["wind_v"] = uv["_u"], uv["_v"]
    d["n_hours"] = g.size()
    d = d[d["n_hours"] >= MIN_HOURS_PER_DAY].reset_index()
    return w.drop(columns=["_u", "_v"]), d


def cams_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    c = _load_om("cams")
    cells = pd.read_csv(PROCESSED / "gd1_grid_cells_cams.csv")[["point_id", "cell_group", "shared_cell", "shares_with_province"]]
    c = c.merge(cells, on="point_id", how="left")
    c = c.assign(date=c["time"].dt.tz_localize(None).dt.normalize())
    g = c.dropna(subset=["pm2_5"]).groupby(["point_id", "date"])
    d = pd.DataFrame({"cams_pm25": g["pm2_5"].mean(), "n_hours": g.size()})
    d = d[d["n_hours"] >= MIN_HOURS_PER_DAY].reset_index()
    meta = c.drop_duplicates("point_id").set_index("point_id")[["province", "region", "kind", "lat", "lon", "cell_group", "shared_cell", "shares_with_province"]]
    d = d.merge(meta.reset_index(), on="point_id", how="left")
    d = add_calendar_levels(d, "cams_pm25")
    d["source"] = "CAMS – mô hình"
    return c, d


DICT = {
    "station": ("định danh", "–", "Mã trạm OpenAQ"), "time": ("thời gian", "giờ, UTC+7", "Giờ BẮT ĐẦU của khoảng đo 1 giờ"),
    "n_records": ("tỉ lệ", "bản ghi", "Số bản ghi gốc trong giờ"), "n_code": ("tỉ lệ", "bản ghi", "Số bản ghi là mã thiếu −999/−9999"),
    "n_neg": ("tỉ lệ", "bản ghi", "Số bản ghi âm thật"), "pm25_raw_mean": ("tỉ lệ", "µg/m³", "Giá trị giờ trước khi loại (trung vị/TB mẫu hợp lệ)"),
    "n_valid_samples": ("tỉ lệ", "mẫu", "Số mẫu hợp lệ trong giờ"), "flag_missing_code": ("định danh (nhị phân)", "–", "Giờ chỉ có mã thiếu"),
    "flag_negative": ("định danh (nhị phân)", "–", "Giờ chỉ có giá trị âm"), "flag_incomplete": ("định danh (nhị phân)", "–", "Dữ liệu dưới giờ không đủ ≥ 75 % mẫu"),
    "flag_implausible": ("định danh (nhị phân)", "–", "> 1000 µg/m³"), "pm25": ("tỉ lệ", "µg/m³", "PM2.5 giờ dùng cho phân tích (đã loại mã thiếu, âm, phi lý)"),
    "flag_stuck": ("định danh (nhị phân)", "–", "Thuộc chuỗi ≥ 4 giờ cùng giá trị (chỉ đánh dấu)"),
    "flag_hampel": ("định danh (nhị phân)", "–", "Ngoại lai Hampel 24 giờ, k = 6 (chỉ đánh dấu)"),
    "gap_len_h": ("tỉ lệ", "giờ", "Độ dài khoảng trống chứa giờ này"), "pm25_interp": ("tỉ lệ", "µg/m³", "pm25 + nội suy tuyến tính khoảng trống ≤ 3 giờ"),
    "flag_interpolated": ("định danh (nhị phân)", "–", "Giá trị được nội suy"), "native_step_min": ("tỉ lệ", "phút", "Bước ghi gốc của trạm"),
    "date": ("thời gian", "ngày, UTC+7", "Ngày lịch Việt Nam"), "n_hours": ("tỉ lệ", "giờ", "Số giờ có dữ liệu trong ngày"),
    "pm25_obs_mean": ("tỉ lệ", "µg/m³", "TB giờ quan sát trong ngày (mọi n_hours)"), "pm25_max_h": ("tỉ lệ", "µg/m³", "Giá trị giờ lớn nhất trong ngày"),
    "n_flag_hampel": ("tỉ lệ", "giờ", "Số giờ có cờ Hampel"), "n_flag_stuck": ("tỉ lệ", "giờ", "Số giờ có cờ kẹt"),
    "pm25_mean_excl_flagged": ("tỉ lệ", "µg/m³", "TB ngày khi loại thêm giờ có cờ (phân tích độ nhạy)"),
    "valid": ("định danh (nhị phân)", "–", "Ngày có ≥ 18 giờ"), "pm25_mean": ("tỉ lệ", "µg/m³", "TB 24 giờ – chỉ khi valid"),
    "year": ("thời gian", "năm", "Năm"), "month": ("thời gian", "tháng", "Tháng"), "season": ("định danh (chu kỳ)", "–", "Đông (12–2), Xuân (3–5), Hè (6–8), Thu (9–11)"),
    "dow": ("thứ tự (chu kỳ)", "–", "Thứ trong tuần"), "qcvn_limit": ("tỉ lệ", "µg/m³", "Ngưỡng QCVN 24 giờ có hiệu lực ngày đó (50; 45 từ 2026)"),
    "exceed_qcvn": ("định danh (nhị phân)", "–", "Vượt ngưỡng QCVN có hiệu lực"), "exceed_qcvn50": ("định danh (nhị phân)", "–", "Vượt 50 µg/m³ (so sánh các năm)"),
    "exceed_who": ("định danh (nhị phân)", "–", "Vượt WHO 15 µg/m³"), "muc_nguong": ("thứ tự", "–", "≤ WHO < WHO–QCVN < > QCVN"),
    "point_id": ("định danh", "–", "Mã điểm Open-Meteo"), "province": ("định danh", "–", "Tỉnh/thành (sau 01/07/2025)"),
    "region": ("định danh", "–", "Vùng"), "kind": ("định danh", "–", "province_seat | openaq_station"), "lat": ("không gian", "độ", "Vĩ độ"), "lon": ("không gian", "độ", "Kinh độ"),
    "cams_pm25": ("tỉ lệ", "µg/m³", "PM2.5 CAMS TB ngày – DỮ LIỆU MÔ HÌNH"), "cell_group": ("định danh", "–", "Nhóm ô CAMS (chuỗi trùng hệt)"),
    "shared_cell": ("định danh (nhị phân)", "–", "Điểm dùng chung ô CAMS"), "shares_with_province": ("định danh", "–", "Tỉnh dùng chung ô"),
    "source": ("định danh", "–", "Nguồn – luôn ghi 'mô hình' cho CAMS"),
    "role": ("định danh", "–", "Vai trò trạm theo phương án B+ (primary/demo/descriptive)"),
    "temperature_2m": ("khoảng", "°C", "Nhiệt độ 2 m (TB ngày)"), "relative_humidity_2m": ("tỉ lệ", "%", "Độ ẩm tương đối (TB ngày)"),
    "dew_point_2m": ("khoảng", "°C", "Điểm sương"), "precipitation": ("tỉ lệ", "mm", "Tổng mưa ngày"), "surface_pressure": ("tỉ lệ", "hPa", "Áp suất bề mặt"),
    "wind_speed_10m": ("tỉ lệ", "km/h", "Tốc độ gió 10 m (TB vô hướng)"), "cloud_cover": ("tỉ lệ", "%", "Mây"), "shortwave_radiation": ("tỉ lệ", "W/m²", "Bức xạ sóng ngắn"),
    "boundary_layer_height": ("tỉ lệ", "m", "Độ cao lớp biên (TB ngày)"), "blh_min": ("tỉ lệ", "m", "Độ cao lớp biên nhỏ nhất trong ngày"),
    "wind_u": ("khoảng", "km/h", "Thành phần gió Đông–Tây (TB vectơ)"), "wind_v": ("khoảng", "km/h", "Thành phần gió Bắc–Nam (TB vectơ)"),
}


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    locs = list(OPENAQ_STATIONS)
    hourly = pd.concat([station_hourly(l) for l in locs], ignore_index=True)
    daily = daily_from_hourly(hourly)
    daily["role"] = daily["station"].map(lambda s: STATION_ROLES[s]["role"])
    hourly.to_parquet(PROCESSED / "pm25_hourly.parquet", index=False)
    daily.to_parquet(PROCESSED / "pm25_daily.parquet", index=False)
    wh, wd = weather_tables()
    wh.to_parquet(PROCESSED / "weather_hourly.parquet", index=False)
    wd.to_parquet(PROCESSED / "weather_daily.parquet", index=False)
    ch, cd = cams_tables()
    ch.to_parquet(PROCESSED / "cams_hourly.parquet", index=False)
    cd.to_parquet(PROCESSED / "cams_daily.parquet", index=False)
    rows = []
    for name, df in (("pm25_hourly", hourly), ("pm25_daily", daily), ("weather_daily", wd), ("cams_daily", cd)):
        for col in df.columns:
            k, u, m = DICT.get(col, ("?", "?", "?"))
            rows.append({"bang": name, "bien": col, "kieu_du_lieu": str(df[col].dtype), "kieu_bien": k, "don_vi": u, "mo_ta": m,
                         "ti_le_thieu_%": round(100 * df[col].isna().mean(), 2)})
    dd = pd.DataFrame(rows)
    DICTIONARY.mkdir(parents=True, exist_ok=True)
    dd.to_csv(DICTIONARY / "processed_data_dictionary.csv", index=False, encoding="utf-8-sig")
    missing_desc = dd[dd["kieu_bien"] == "?"]["bien"].tolist()
    summ = {"hourly_rows": len(hourly), "daily_rows": len(daily), "weather_daily_rows": len(wd), "cams_daily_rows": len(cd),
            "stations": {int(l): {"hours": int((hourly.station == l).sum()), "obs_hours": int(hourly.loc[hourly.station == l, "pm25"].notna().sum()),
                                  "interp_hours": int(hourly.loc[hourly.station == l, "flag_interpolated"].sum()),
                                  "valid_days": int(daily.loc[daily.station == l, "valid"].sum()),
                                  "hampel": int(hourly.loc[hourly.station == l, "flag_hampel"].sum()),
                                  "stuck": int(hourly.loc[hourly.station == l, "flag_stuck"].sum())} for l in locs},
            "undocumented_columns": missing_desc}
    (PROCESSED / "gd3_clean_summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

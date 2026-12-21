"""GĐ4 – lớp dữ liệu cho dashboard (không phụ thuộc Streamlit, kiểm thử được).

Mọi số hiển thị trên dashboard được tính ở đây từ Data/processed (sinh bởi GĐ3).
Không có giá trị nhập tay. CAMS luôn mang nhãn "dữ liệu mô hình".
"""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np
import pandas as pd

from Source.config import (PROCESSED, QCVN_ANNUAL, RAW, STATION_ROLES, WHO_24H, qcvn_24h_limit)
from Source.uncertainty import block_bootstrap

DESCRIPTIVE_STATIONS = (7441, 2161292)          # trạm đo dùng cho US1 (mô tả)
FORECAST_STATIONS = (2161292, 4946812)          # trạm dùng cho US2 (dự báo)
SEASONS = ["Đông", "Xuân", "Hè", "Thu"]
MODEL_LABEL = "CAMS – dữ liệu mô hình, không phải số đo"
REGION_ORDER = ["Trung du & miền núi phía Bắc", "Đồng bằng sông Hồng", "Bắc Trung Bộ & DH miền Trung",
                "Tây Nguyên", "Đông Nam Bộ", "Đồng bằng sông Cửu Long"]
BBOX = (101.5, 7.3, 118.0, 24.0)                # lon0, lat0, lon1, lat1 – khung bản đồ


# ------------------------------------------------------------------ nạp dữ liệu
@lru_cache(maxsize=1)
def daily() -> pd.DataFrame:
    d = pd.read_parquet(PROCESSED / "pm25_daily.parquet")
    d = d[d["valid"]].copy()
    d["exceed_qcvn"] = d["exceed_qcvn"].astype(bool)
    d["exceed_who"] = d["exceed_who"].astype(bool)
    return d


@lru_cache(maxsize=1)
def hourly() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / "pm25_hourly.parquet", columns=["station", "time", "pm25", "pm25_interp", "flag_interpolated"])


@lru_cache(maxsize=1)
def cams() -> pd.DataFrame:
    c = pd.read_parquet(PROCESSED / "cams_daily.parquet")
    c = c[c["kind"] == "province_seat"].copy()
    c["shared_prov"] = c["shares_with_province"].fillna("").str.len() > 0
    return c


@lru_cache(maxsize=1)
def model_json() -> dict:
    return json.loads((PROCESSED / "gd3_model.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def forecast_rolling(st: int) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / f"forecast_rolling_{st}.parquet")


# ------------------------------------------------------------------ "dữ liệu đến ngày"
def data_until() -> dict:
    """Mốc dữ liệu cuối: GIỜ BẮT ĐẦU của giờ có số đo cuối cùng (UTC+7) của từng trạm và ngày CAMS cuối cùng."""
    h = hourly()
    last = h[h["pm25"].notna()].groupby("station")["time"].max()
    out = {int(s): t for s, t in last.items()}
    out["cams"] = cams()["date"].max()
    w = pd.read_parquet(PROCESSED / "weather_hourly.parquet", columns=["time", "temperature_2m"])
    out["weather"] = w.dropna()["time"].max()
    return out


def fmt_date(t) -> str:
    return pd.Timestamp(t).strftime("%d/%m/%Y")


def fmt_dt(t) -> str:
    """Giờ đo cuối dạng 'hh:00–hh+1:00 ngày dd/mm/yyyy'."""
    t = pd.Timestamp(t)
    return f"{t:%H}:00–{(t.hour + 1):02d}:00 ngày {t:%d/%m/%Y}"


def vn(x, nd=1) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    s = f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "−")


# ------------------------------------------------------------------ US1
def _exceed_col(threshold: str) -> str:
    return "exceed_qcvn" if threshold == "QCVN" else "exceed_who"


def _filter(df: pd.DataFrame, year: int | None, season: str | None) -> pd.DataFrame:
    if year is not None:
        df = df[df["year"] == year]
    if season and season != "Cả năm":
        df = df[df["season"] == season]
    return df


def years_available() -> list[int]:
    ys = set(daily()["year"].unique()) | set(cams()["year"].unique())
    return sorted(int(y) for y in ys)


def station_kpis(st: int, year: int, season: str, threshold: str) -> dict:
    """KPI trạm đo cho năm/mùa đã chọn. Tỉ lệ so sánh giữa năm dùng % ngày hợp lệ, không dùng số ngày tuyệt đối."""
    d = daily()
    d = d[d["station"] == st]
    cur = _filter(d, year, season)
    prev = _filter(d, year - 1, season)
    col = _exceed_col(threshold)
    n = len(cur)
    out = {"station": st, "n_valid": n, "n_qcvn": int(cur["exceed_qcvn"].sum()), "n_who": int(cur["exceed_who"].sum()),
           "share": 100 * cur[col].mean() if n else np.nan, "prev_share": 100 * prev[col].mean() if len(prev) else np.nan,
           "n_prev": len(prev)}
    # trung bình năm so với QCVN năm (25 µg/m³) – chỉ khi mọi tháng có ≥ 10 ngày hợp lệ (cân bằng theo tháng)
    yr = d[d["year"] == year]
    per_month = yr.groupby("month").size().reindex(range(1, 13), fill_value=0)
    out["annual_ok"] = bool((per_month >= 10).all())
    out["annual_mean"] = float(yr.groupby("month")["pm25_mean"].mean().mean()) if out["annual_ok"] else np.nan
    out["months_short"] = [int(m) for m, v in per_month.items() if v < 10]
    out["annual_limit"] = QCVN_ANNUAL
    out["delta_pp"] = out["share"] - out["prev_share"] if (n >= 30 and out["n_prev"] >= 30) else np.nan
    return out


def default_station(year: int) -> int:
    d = daily()
    cnt = d[d["year"] == year].groupby("station").size().reindex(DESCRIPTIVE_STATIONS, fill_value=0)
    return int(cnt.idxmax()) if cnt.max() > 0 else DESCRIPTIVE_STATIONS[0]


def cams_rank(year: int, season: str, threshold: str) -> pd.DataFrame:
    c = _filter(cams(), year, season)
    col = _exceed_col(threshold)
    g = (c.groupby(["point_id", "province", "region", "lat", "lon", "shared_prov", "cell_group"], dropna=False)
         .agg(n_days=("cams_pm25", "size"), n_exceed=(col, "sum"), mean=("cams_pm25", "mean")).reset_index())
    g["share"] = 100 * g["n_exceed"] / g["n_days"]
    partner = c.drop_duplicates("point_id").set_index("point_id")["shares_with_province"]
    g["shares_with"] = g["point_id"].map(partner).fillna("")
    g["label"] = g["province"] + np.where(g["shared_prov"], "*", "")
    return g.sort_values(["share", "mean"], ascending=False).reset_index(drop=True)


def region_rank(rank: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp theo vùng: mỗi ô lưới CAMS chỉ tính MỘT lần (tránh đếm trùng tỉnh dùng chung ô)."""
    u = rank.drop_duplicates(["region", "cell_group"])
    r = u.groupby("region").agg(share=("share", "mean"), mean=("mean", "mean"), n_cells=("cell_group", "size"),
                                n_prov=("province", "size")).reset_index()
    r["n_prov"] = r["region"].map(rank.groupby("region").size())
    return r.sort_values("share", ascending=False).reset_index(drop=True)


def measured_share(st: int, year: int, season: str, threshold: str) -> tuple[float, int]:
    d = _filter(daily()[daily()["station"] == st], year, season)
    return (100 * d[_exceed_col(threshold)].mean() if len(d) else np.nan, len(d))


def heatmap_table(source: str, threshold: str, season: str = "Cả năm") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bảng tháng × năm: % ngày vượt và số ngày hợp lệ. source = 'st:<id>' hoặc 'cams:<point_id>'."""
    kind, key = source.split(":")
    if kind == "st":
        df = daily()[daily()["station"] == int(key)]
    else:
        df = cams()[cams()["point_id"] == key]
    df = _filter(df, None, season)
    col = _exceed_col(threshold)
    n = df.pivot_table(index="year", columns="month", values=col, aggfunc="size").reindex(columns=range(1, 13))
    k = df.pivot_table(index="year", columns="month", values=col, aggfunc="sum").reindex(columns=range(1, 13))
    return k, n


def season_stats(source: str, year: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    kind, key = source.split(":")
    if kind == "st":
        df = daily()[daily()["station"] == int(key)].rename(columns={"pm25_mean": "v"})
    else:
        df = cams()[cams()["point_id"] == key].rename(columns={"cams_pm25": "v"})
    if year is not None:
        df = df[df["year"] == year]
    df = df[["date", "season", "v"]].sort_values("date")
    rows = []
    for s in SEASONS:
        x = df.loc[df["season"] == s, "v"].to_numpy()
        if len(x) >= 20:
            p, lo, hi = block_bootstrap(x, np.mean)
            rows.append({"season": s, "n": len(x), "mean": p, "lo": lo, "hi": hi, "median": float(np.median(x))})
        else:
            rows.append({"season": s, "n": len(x), "mean": np.nan, "lo": np.nan, "hi": np.nan,
                         "median": float(np.median(x)) if len(x) else np.nan})
    return df, pd.DataFrame(rows)


def source_options() -> dict[str, str]:
    opts = {f"st:{s}": f"Trạm đo {s} – {STATION_ROLES[s]['label']}" for s in DESCRIPTIVE_STATIONS}
    for pid, prov in cams().drop_duplicates("point_id").sort_values("province")[["point_id", "province"]].itertuples(index=False):
        opts[f"cams:{pid}"] = f"CAMS (mô hình) – {prov}"
    return opts


@lru_cache(maxsize=1)
def basemap() -> dict:
    """Bản đồ nền khu vực (Natural Earth, góc nhìn Việt Nam) cắt theo khung và đơn giản hoá, lưu đệm ở Data/processed."""
    cache = PROCESSED / "basemap_vn_region.geojson"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    from shapely.geometry import box, mapping, shape
    src = json.loads((RAW / "basemap" / "ne_10m_admin_0_countries_vnm.geojson").read_text(encoding="utf-8"))
    bb = box(*BBOX)
    feats = []
    for f in src["features"]:
        g = shape(f["geometry"])
        if not g.intersects(bb):
            continue
        g = g.intersection(bb).simplify(0.01, preserve_topology=True)
        if g.is_empty:
            continue
        feats.append({"type": "Feature", "id": f["properties"]["ADM0_A3"],
                      "properties": {"ADM0_A3": f["properties"]["ADM0_A3"], "NAME": f["properties"]["NAME"]},
                      "geometry": mapping(g)})
    out = {"type": "FeatureCollection", "features": feats,
           "source": "Natural Earth ne_10m_admin_0_countries_vnm (Public Domain), cắt khung và đơn giản hoá 0,01°"}
    cache.write_text(json.dumps(out), encoding="utf-8")
    return out


def cams_bias() -> pd.DataFrame:
    """Độ lệch CAMS − trạm đo (GĐ1, toàn bộ ngày chung của từng trạm)."""
    b = pd.read_csv(PROCESSED / "gd1_cams_vs_station.csv")
    return b[b["period"] == "toàn bộ"].set_index("station")


# ------------------------------------------------------------------ US2
REC_LEVELS = [
    ("Bình thường", "Giữ hoạt động ngoài trời theo kế hoạch."),
    ("Hạn chế hoạt động gắng sức kéo dài", "Rút ngắn các hoạt động gắng sức kéo dài ngoài trời; theo dõi học sinh nhạy cảm."),
    ("Chuyển hoạt động gắng sức vào trong nhà", "Ưu tiên tổ chức hoạt động thể chất trong nhà."),
]
REC_RULE = ("Quy tắc minh hoạ của đồ án: Bình thường khi cận trên khoảng 80 % ≤ ngưỡng QCVN; Hạn chế khi trung vị ≤ QCVN "
            "< cận trên 80 %; Chuyển vào trong nhà khi trung vị > QCVN. Quy tắc đặt sau khi xem kết quả hồi cứu và "
            "nội dung khuyến nghị CẦN chuyên môn y tế xác nhận trước khi sử dụng.")


def recommendation(median: float, hi80: float, limit: float) -> int:
    if median > limit:
        return 2
    if hi80 > limit:
        return 1
    return 0


def forecast_card(st: int) -> dict:
    m = model_json()[str(st)]
    ff = m["final_forecast"]
    tgt = pd.Timestamp(ff["target_date"])
    limit = qcvn_24h_limit(tgt)
    lo80, hi80 = ff["intervals_cqr"]["cqr80"]
    lo95, hi95 = ff["intervals_cqr"]["cqr95"]
    met = m["metrics"]
    v = m["primary_variant"]
    return {"station": st, "role": m["role"], "caveat": STATION_ROLES[st]["caveat"], "label": STATION_ROLES[st]["label"],
            "variant": v, "issue": ff["issue_time_local"], "target": tgt, "median": ff["median"], "lo80": lo80, "hi80": hi80,
            "lo95": lo95, "hi95": hi95, "persistence": ff["persistence"], "limit": limit, "who": WHO_24H,
            "level": recommendation(ff["median"], hi80, limit), "missing_wx": len(ff["missing_weather_features"]) if v == "lgb_full" else 0,
            "n_test": met["n_test_days"], "test_from": met["test_from"], "test_to": met["test_to"],
            "mae": met[v]["MAE"], "mae_pers": met["persistence"]["MAE"], "mae_diff": met[f"mae_diff_{v}_minus_pers"],
            "cover80": met[f"{v}_cqr"]["cover80_pct"], "cover95": met[f"{v}_cqr"]["cover95_pct"],
            "rule_hit": met[f"{v}_cqr"]["qcvn_warn_upper80_hit_rate_pct"], "rule_fa": met[f"{v}_cqr"]["qcvn_warn_upper80_false_alarm_pct"],
            "n_exceed": met["n_exceed_qcvn_days"]}


def last_hours(st: int, n: int = 72) -> pd.Series:
    """n giờ cuối tính tới giờ có số đo cuối cùng; giờ thiếu giữ NaN để biểu đồ không nối qua khoảng trống."""
    h = hourly()
    h = h[h["station"] == st].set_index("time")["pm25"]
    end = h.dropna().index.max()
    idx = pd.date_range(end - pd.Timedelta(hours=n - 1), end, freq="h")
    return h.reindex(idx)


def diurnal_profile(st: int, season: str) -> tuple[pd.DataFrame, tuple[int, int], int]:
    h = hourly()
    h = h[(h["station"] == st) & h["pm25"].notna()].copy()
    m = h["time"].dt.month
    h["season"] = m.map({12: "Đông", 1: "Đông", 2: "Đông", 3: "Xuân", 4: "Xuân", 5: "Xuân",
                         6: "Hè", 7: "Hè", 8: "Hè", 9: "Thu", 10: "Thu", 11: "Thu"})
    if season != "Cả năm":
        h = h[h["season"] == season]
    h["hour"] = h["time"].dt.hour
    p = h.groupby("hour")["pm25"].agg(median="median", q25=lambda x: x.quantile(0.25), q75=lambda x: x.quantile(0.75),
                                      n="size").reindex(range(24))
    # khung 3 giờ liên tiếp (trong 6–18 h, giờ học) có trung vị thấp nhất
    roll = p["median"].rolling(3).mean()
    day = roll.loc[8:18]                    # cửa sổ kết thúc trong 8–18 h → bắt đầu 6–16 h
    end = int(day.idxmin())
    return p, (end - 2, end + 1), int(h["time"].dt.date.nunique())


def monthly_errors(st: int) -> pd.DataFrame:
    fc = forecast_rolling(st)
    v = model_json()[str(st)]["primary_variant"]
    fc = fc.assign(month=fc["target_date"].dt.to_period("M"))
    g = fc.groupby("month").apply(lambda x: pd.Series({
        "n": len(x), "mae_model": (x[f"{v}_q0.5"] - x["y"]).abs().mean(), "mae_pers": (x["pers"] - x["y"]).abs().mean()}),
        include_groups=False).reset_index()
    g["month"] = g["month"].dt.to_timestamp()
    return g


def coverage_table(st: int) -> pd.DataFrame:
    m = model_json()[str(st)]
    v = m["primary_variant"]
    met = m["metrics"]
    rows = [("Persistence (phân vị sai số)", met["persistence"]), ("LightGBM – gốc", met[v]), ("LightGBM + CQR (hiển thị)", met[f"{v}_cqr"])]
    return pd.DataFrame([{"phương pháp": n, "80": r["cover80_pct"], "95": r["cover95_pct"], "rộng 80": r["width80"],
                          "rộng 95": r["width95"], "MAE": r["MAE"]} for n, r in rows])

"""Dashboard dạng WEB tĩnh (App/index.html + App/app.js + App/data.js) – không cần Python/Streamlit để xem.

Tạo App/data.js từ Data/processed qua Source/dash_data.py và thông tin nhóm trong Source/config.py. Mở App/index.html bằng trình duyệt, hoặc đưa thư mục App/ lên bất kỳ máy chủ tĩnh nào.
Chạy:  python -m Source.build_web
"""
from __future__ import annotations

import json
import warnings
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from Source import dash_data as D
from Source.config import APP, STUDENT_INFO, PROVINCES, QCVN_24H_BEFORE_2026, QCVN_24H_FROM_2026, QCVN_ANNUAL, STATION_ROLES, WHO_24H

warnings.filterwarnings("ignore")
WEB = APP


def _round_safe(x: float) -> float:
    """Làm tròn 2 chữ số nhưng KHÔNG để việc làm tròn đổi kết quả so với các ngưỡng (WHO 15, QCVN 45/50)."""
    r = round(x, 2)
    for thr in (WHO_24H, QCVN_24H_FROM_2026, QCVN_24H_BEFORE_2026):
        if (x > thr) != (r > thr):
            r = thr + 0.01 if x > thr else thr
    return r


def _series(df: pd.DataFrame, col: str, start, end) -> list:
    s = df.set_index("date")[col].reindex(pd.date_range(start, end, freq="D"))
    return [None if pd.isna(x) else _round_safe(float(x)) for x in s]


def _rings(geom: dict) -> list:
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [[[round(x, 2), round(y, 2)] for x, y in poly[0]] for poly in polys if len(poly[0]) >= 4]


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, np.ndarray):
        return _clean(o.item()) if o.ndim == 0 else [_clean(v) for v in o.tolist()]
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if np.isnan(o) else round(float(o), 3)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (pd.Timestamp,)):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main() -> None:
    u = D.data_until()
    d, c = D.daily(), D.cams()
    daily = {}
    for st in D.DESCRIPTIVE_STATIONS:
        g = d[d.station == st]
        daily[st] = {"start": g.date.min().strftime("%Y-%m-%d"), "v": _series(g, "pm25_mean", g.date.min(), g.date.max())}
    c0, c1 = c.date.min(), c.date.max()
    provs = []
    for pid, g in c.groupby("point_id"):
        r = g.iloc[0]
        provs.append({"pid": pid, "name": r.province, "region": r.region, "lat": round(float(r.lat), 3), "lon": round(float(r.lon), 3),
                      "cell": int(r.cell_group) if pd.notna(r.cell_group) else pid, "sharesWith": "" if pd.isna(r.shares_with_province) else str(r.shares_with_province),
                      "v": _series(g, "cams_pm25", c0, c1)})
    stats = {}
    for src in list(D.source_options()):
        _, s = D.season_stats(src, None)
        stats[src] = s.to_dict("records")
    bm = D.basemap()
    us2 = {}
    for st in D.FORECAST_STATIONS:
        card = D.forecast_card(st)
        h = D.last_hours(st)
        prof = {}
        for season in ["Cả năm"] + D.SEASONS:
            p, win, nd = D.diurnal_profile(st, season)
            prof[season] = {"median": p["median"].tolist(), "q25": p["q25"].tolist(), "q75": p["q75"].tolist(), "win": list(win), "nDays": nd}
        me = D.monthly_errors(st)
        us2[st] = {"card": card, "untilDate": D.fmt_date(u[st]), "untilDt": D.fmt_dt(u[st]),
                   "last72": {"start": h.index[0].strftime("%Y-%m-%dT%H:00"), "v": h.tolist()}, "profiles": prof,
                   "monthly": [{"m": r.month.strftime("%Y-%m-01"), "n": int(r.n), "model": r.mae_model, "pers": r.mae_pers} for r in me.itertuples()],
                   "coverage": D.coverage_table(st).rename(columns={"phương pháp": "name", "80": "c80", "95": "c95"})[["name", "c80", "c95"]].to_dict("records")}
    bias = [{"station": int(s), "bias": r.bias_cams_minus_station, "n": int(r.n_days)} for s, r in D.cams_bias().iterrows()]
    data = {
        "student": STUDENT_INFO,
        "generated": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%H:%M %d/%m/%Y"),
        "until": {"7441": D.fmt_date(u[7441]), "2161292": D.fmt_date(u[2161292]), "4946812": D.fmt_date(u[4946812]), "cams": D.fmt_date(u["cams"]),
                  "weather": D.fmt_dt(u["weather"])},
        "thr": {"qcvnBefore": QCVN_24H_BEFORE_2026, "qcvnFrom": QCVN_24H_FROM_2026, "switch": "2026-01-01", "who": WHO_24H, "annual": QCVN_ANNUAL},
        "stations": {str(k): {"label": v["label"], "role": v["role"], "caveat": v["caveat"]} for k, v in STATION_ROLES.items()},
        "descriptive": list(D.DESCRIPTIVE_STATIONS), "forecast": list(D.FORECAST_STATIONS), "seasons": D.SEASONS,
        "daily": daily, "cams": {"start": c0.strftime("%Y-%m-%d"), "provinces": provs}, "allProvinces": [p[1] for p in PROVINCES],
        "seasonStats": stats, "bias": bias, "us2": us2, "recLevels": D.REC_LEVELS, "recRule": D.REC_RULE,
        "basemap": {"vn": [r for f in bm["features"] if f["id"] == "VNM" for r in _rings(f["geometry"])],
                    "others": [r for f in bm["features"] if f["id"] != "VNM" for r in _rings(f["geometry"])]},
    }
    WEB.mkdir(exist_ok=True)
    js = "// SINH TỰ ĐỘNG bởi Source/build_web.py từ Data/processed – không sửa tay.\nwindow.PM25 = " + \
        json.dumps(_clean(data), ensure_ascii=False, separators=(",", ":")) + ";\n"
    (WEB / "data.js").write_text(js, encoding="utf-8")
    print(f"-> App/data.js ({len(js) / 1024:.0f} KB), {len(provs)} tỉnh, {len(stats)} nguồn")


if __name__ == "__main__":
    main()

"""Sinh data dictionary cho dữ liệu THÔ; đơn vị đọc trực tiếp từ tệp gốc (không gõ tay).

Kiểu biến theo yêu cầu đề: định danh / thứ tự / khoảng / tỉ lệ / thời gian / không gian.
Chạy: python -m Source.data_dictionary  ->  Data/data_dictionary/raw_data_dictionary.csv
"""
from __future__ import annotations

import gzip
import json

import pandas as pd

from Source.config import DICTIONARY
from Source.config import RAW

OUT = DICTIONARY

# (nguồn, biến, kiểu thang đo, mô tả)
SPEC = [
    ("openaq", "location_id", "định danh", "Mã trạm OpenAQ"),
    ("openaq", "sensors_id", "định danh", "Mã cảm biến"),
    ("openaq", "location", "định danh", "Tên trạm (thay đổi theo thời gian, xem báo cáo GĐ1)"),
    ("openaq", "datetime", "thời gian", "Mốc thời gian ISO 8601 kèm độ lệch múi giờ"),
    ("openaq", "lat", "không gian", "Vĩ độ trạm (WGS84)"),
    ("openaq", "lon", "không gian", "Kinh độ trạm (WGS84)"),
    ("openaq", "parameter", "định danh", "Tên chất ô nhiễm"),
    ("openaq", "units", "định danh", "Đơn vị đo ghi trong tệp"),
    ("openaq", "value", "tỉ lệ", "Nồng độ trung bình giờ; −999/−9999 là mã thiếu dữ liệu"),
    ("weather", "time", "thời gian", "Mốc giờ UTC (yêu cầu timezone=GMT)"),
    ("weather", "temperature_2m", "khoảng", "Nhiệt độ không khí 2 m"),
    ("weather", "relative_humidity_2m", "tỉ lệ", "Độ ẩm tương đối 2 m"),
    ("weather", "dew_point_2m", "khoảng", "Nhiệt độ điểm sương 2 m"),
    ("weather", "precipitation", "tỉ lệ", "Lượng mưa trong giờ trước"),
    ("weather", "surface_pressure", "tỉ lệ", "Áp suất bề mặt"),
    ("weather", "wind_speed_10m", "tỉ lệ", "Tốc độ gió 10 m"),
    ("weather", "wind_direction_10m", "khoảng (vòng tròn)", "Hướng gió 10 m – biến tuần hoàn, cần mã hoá sin/cos"),
    ("weather", "cloud_cover", "tỉ lệ", "Độ che phủ mây"),
    ("weather", "shortwave_radiation", "tỉ lệ", "Bức xạ sóng ngắn"),
    ("weather", "boundary_layer_height", "tỉ lệ", "Độ cao lớp biên khí quyển"),
    ("cams", "time", "thời gian", "Mốc giờ UTC; API trả giá trị mỗi giờ (tài liệu nguồn ghi CAMS global bước 3 giờ)"),
    ("cams", "pm2_5", "tỉ lệ", "PM2.5 – DỮ LIỆU MÔ HÌNH CAMS, không phải đo đạc"),
    ("cams", "pm10", "tỉ lệ", "PM10 – DỮ LIỆU MÔ HÌNH CAMS, không phải đo đạc"),
    ("points", "point_id", "định danh", "Mã điểm (tỉnh lỵ hoặc trạm OAQ<id>)"),
    ("points", "province", "định danh", "Tỉnh/thành sau sắp xếp 01/07/2025"),
    ("points", "region", "định danh", "Vùng kinh tế – xã hội"),
    ("points", "lat", "không gian", "Vĩ độ điểm yêu cầu"),
    ("points", "lon", "không gian", "Kinh độ điểm yêu cầu"),
]


def _units() -> dict:
    u = {}
    f = next((RAW / "openaq").rglob("*.csv.gz"), None)
    if f is not None:
        df = pd.read_csv(f, compression="gzip")
        u[("openaq", "value")] = "; ".join(f"{p}: {x}" for p, x in df.groupby("parameter")["units"].first().items())
        u[("openaq", "lat")] = u[("openaq", "lon")] = "độ"
    for kind in ("weather", "cams"):
        f = next((RAW / "openmeteo" / kind).glob("*.json.gz"), None)
        if f is not None:
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                for k, v in json.load(fh).get("hourly_units", {}).items():
                    u[(kind, k)] = v
    u[("points", "lat")] = u[("points", "lon")] = "độ"
    return u


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    u = _units()
    rows = [{"nguon": s, "bien": v, "kieu_bien": t, "don_vi": u.get((s, v), "–" if t in ("định danh", "thời gian") else "CHƯA XÁC ĐỊNH (chưa có tệp)"),
             "mo_ta": d} for s, v, t, d in SPEC]
    pd.DataFrame(rows).to_csv(OUT / "raw_data_dictionary.csv", index=False, encoding="utf-8-sig")
    print(f"-> {OUT / 'raw_data_dictionary.csv'}")


if __name__ == "__main__":
    main()

"""Tải dữ liệu Open-Meteo: (1) geocode tỉnh lỵ, (2) thời tiết lịch sử, (3) PM2.5 mô hình CAMS.

- Mọi yêu cầu dùng timezone=GMT (UTC); chuyển sang UTC+7 ở bước xử lý để minh bạch.
- Phản hồi JSON gốc được lưu nén nguyên trạng ở Data/raw/openmeteo/...; tải theo từng năm
  để chạy lại được (bỏ qua phần đã có) khi chạm giới hạn lượt gọi miễn phí.
- CAMS là DỮ LIỆU MÔ HÌNH (CAMS global ~0,4°, 3 giờ/lần), không phải đo đạc.

Cách dùng:
    python -m Source.download_openmeteo geocode
    python -m Source.download_openmeteo weather
    python -m Source.download_openmeteo cams
    python -m Source.download_openmeteo all
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from Source.config import (FIXED_SEATS, CAMS_START, CAMS_VARS, OM_AQ_URL, OM_ARCHIVE_URL, OM_GEOCODE_URL,
                        OPENAQ_STATIONS, PROVINCES, RAW, WEATHER_START, WEATHER_VARS)

OUT = RAW / "openmeteo"
POINTS = OUT / "geocoding" / "points.csv"
S = requests.Session()
S.headers["User-Agent"] = "pm25vn-student-project/1.0"


OFFLINE = False  # --offline: geocode chỉ từ phản hồi đã lưu trong Data/raw


class RateLimited(Exception):
    pass


def _get_json(url: str, params: dict) -> dict:
    waits_429 = 0
    for i in range(8):
        r = S.get(url, params=params, timeout=120)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429:
            # giới hạn theo phút/giờ: chờ rồi thử lại; giới hạn theo ngày: dừng để chạy lại hôm sau
            msg = r.text[:300]
            if "daily" in msg.lower() or waits_429 >= 4:
                raise RateLimited(msg)
            wait = 65 if "minut" in msg.lower() else 600
            print(f"  … Open-Meteo báo vượt giới hạn ({msg[:80]}); chờ {wait}s", file=sys.stderr)
            time.sleep(wait)
            waits_429 += 1
            continue
        if r.status_code == 400:  # tham số sai (vd. biến không hỗ trợ) -> báo lên
            raise ValueError(r.text[:500])
        print(f"  ! HTTP {r.status_code}; thử lại sau {2**i}s", file=sys.stderr)
        time.sleep(2**i)
    raise RuntimeError(f"Thất bại: {url} {params}")


def _save(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


# --------------------------------------------------------------------------- geocode
def _norm(x: str) -> str:
    import unicodedata
    x = str(x).replace("đ", "d").replace("Đ", "D").replace("Ð", "D").replace("ð", "d")
    x = unicodedata.normalize("NFD", x)
    x = "".join(c for c in x if unicodedata.category(c) != "Mn").lower()
    for w in ("thanh pho ", "tinh ", "tp. ", "tp "):
        x = x.replace(w, "")
    return x.replace(" ", "").strip()


def _admin1_ok(province: str, admin1) -> bool:
    """Ứng viên hợp lệ khi admin1 của GeoNames khớp tên tỉnh mới (sau 01/07/2025)."""
    a, p = _norm(admin1 or ""), _norm(province)
    if p == "hue":
        return "hue" in a
    return bool(a) and (p in a or a in p)


def geocode() -> pd.DataFrame:
    rank = {"PPLC": 0, "PPLA": 1, "PPLA2": 2, "PPL": 3}
    rows = []
    for pid, name, seats, region in PROVINCES:
        if pid in FIXED_SEATS:
            fx = FIXED_SEATS[pid]
            rows.append({"point_id": pid, "kind": "province_seat", "province": name, "region": region,
                         "seat_query": fx["source"], "geonames_id": None, "geonames_name": None,
                         "feature_code": "FIXED", "admin1": name, "lat": fx["lat"], "lon": fx["lon"]})
            print(f"  {pid} {name}: toạ độ cố định {fx['lat']}, {fx['lon']} ({fx['source']})")
            continue
        seats = [seats] if isinstance(seats, str) else list(seats)
        best, used = None, None
        for i, seat in enumerate(seats):
            raw_path = OUT / "geocoding" / (f"{pid}.json.gz" if i == 0 else f"{pid}__{i}.json.gz")
            if raw_path.exists():
                with gzip.open(raw_path, "rt", encoding="utf-8") as f:
                    js = json.load(f)
            elif OFFLINE:  # chỉ dùng phản hồi đã lưu, không gọi mạng
                continue
            else:
                js = _get_json(OM_GEOCODE_URL, {"name": seat, "count": 20, "language": "vi",
                                                "countryCode": "VN", "format": "json"})
                _save(raw_path, js)
                time.sleep(0.3)
            res = [r for r in (js.get("results") or [])
                   if str(r.get("feature_code", "")).startswith("PPL") and _admin1_ok(name, r.get("admin1"))]
            res = sorted(res, key=lambda r: (rank.get(r.get("feature_code"), 9), -(r.get("population") or 0)))
            if res:
                best, used = res[0], seat
                break
        if best is None:
            print(f"!! Không geocode được '{name}' với {seats}: không ứng viên nào thuộc đúng tỉnh -> BỎ QUA tỉnh này. "
                  "Bổ sung tên tỉnh lỵ khác trong config.PROVINCES rồi chạy lại.", file=sys.stderr)
            continue
        rows.append({"point_id": pid, "kind": "province_seat", "province": name, "region": region,
                     "seat_query": used, "geonames_id": best.get("id"), "geonames_name": best.get("name"),
                     "feature_code": best.get("feature_code"), "admin1": best.get("admin1"),
                     "lat": best["latitude"], "lon": best["longitude"]})
    # điểm trạm OpenAQ: lấy toạ độ từ chính tệp gốc OpenAQ
    for loc in OPENAQ_STATIONS:
        files = sorted((RAW / "openaq" / f"locationid={loc}").rglob("*.csv.gz"))
        if not files:
            print(f"  ! chưa có dữ liệu OpenAQ trạm {loc}; bỏ qua điểm trạm")
            continue
        df = pd.read_csv(files[-1], compression="gzip", nrows=5)
        rows.append({"point_id": f"OAQ{loc}", "kind": "openaq_station", "province": "Hà Nội",
                     "region": "Đồng bằng sông Hồng", "seat_query": str(df["location"].iloc[0]),
                     "geonames_id": None, "geonames_name": None, "feature_code": None, "admin1": None,
                     "lat": float(df["lat"].iloc[0]), "lon": float(df["lon"].iloc[0])})
    out = pd.DataFrame(rows)
    out.to_csv(POINTS, index=False, encoding="utf-8")
    print(f"[geocode] {len(out)} điểm -> {POINTS}")
    return out


def _have_valid(path: Path, lat: float, lon: float, kind: str) -> bool:
    """Tệp đã tải có đúng toạ độ điểm hiện tại không? Sai -> cách ly (giữ nguyên nội dung) để tải lại."""
    if not path.exists():
        return False
    with gzip.open(path, "rt", encoding="utf-8") as f:
        req = json.load(f).get("_request", {})
    if abs(float(req.get("latitude", 1e9)) - lat) < 1e-4 and abs(float(req.get("longitude", 1e9)) - lon) < 1e-4:
        return True
    q = RAW / "_quarantine" / f"openmeteo_{kind}_{path.stem.split('_')[0]}_sai_vi_tri"
    q.mkdir(parents=True, exist_ok=True)
    path.rename(q / path.name)
    print(f"  ! {path.name}: toạ độ cũ {req.get('latitude')},{req.get('longitude')} ≠ {lat},{lon} -> cách ly vào {q}")
    return False


def _year_chunks(start: str, end: str):
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    for y in range(s.year, e.year + 1):
        a = max(s, pd.Timestamp(f"{y}-01-01"))
        b = min(e, pd.Timestamp(f"{y}-12-31"))
        yield y, a.date().isoformat(), b.date().isoformat()


def _station_start(point_id: str) -> str:
    """Ngày đầu tiên có dữ liệu OpenAQ của trạm (từ tên tệp gốc)."""
    loc = point_id.replace("OAQ", "")
    files = sorted((RAW / "openaq" / f"locationid={loc}").rglob("*.csv.gz"))
    d = files[0].name.split("-")[-1][:8]
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


# --------------------------------------------------------------------------- weather
def weather(points: pd.DataFrame) -> None:
    end = (date.today() - timedelta(days=7)).isoformat()  # ERA5 có độ trễ vài ngày
    variables = list(WEATHER_VARS)
    # điểm trạm trước (cần cho mô hình), tỉnh lỵ sau
    points = points.sort_values("kind", key=lambda k: k.ne("openaq_station"))
    for _, p in points.iterrows():
        # trạm OpenAQ: toàn bộ thời gian phủ; tỉnh lỵ: từ khi có CAMS (để so sánh vùng)
        start = max(WEATHER_START, _station_start(p.point_id)) if p.kind == "openaq_station" else CAMS_START
        for y, a, b in _year_chunks(start, end):
            path = OUT / "weather" / f"{p.point_id}_{y}.json.gz"
            if _have_valid(path, p.lat, p.lon, "weather") and y < date.today().year:
                continue
            params = {"latitude": p.lat, "longitude": p.lon, "start_date": a, "end_date": b,
                      "hourly": ",".join(variables), "timezone": "GMT"}
            try:
                js = _get_json(OM_ARCHIVE_URL, params)
            except ValueError as e:
                if "boundary_layer_height" in variables:
                    print(f"  ! API từ chối biến boundary_layer_height ({e!s:.120}); bỏ biến này")
                    variables.remove("boundary_layer_height")
                    params["hourly"] = ",".join(variables)
                    js = _get_json(OM_ARCHIVE_URL, params)
                else:
                    raise
            js["_request"] = {k: v for k, v in params.items()}
            _save(path, js)
            time.sleep(2)
        print(f"[weather] {p.point_id} xong")


# --------------------------------------------------------------------------- CAMS
def cams(points: pd.DataFrame) -> None:
    end = (date.today() - timedelta(days=1)).isoformat()
    points = points.sort_values("kind", key=lambda k: k.ne("openaq_station"))
    for _, p in points.iterrows():
        for y, a, b in _year_chunks(CAMS_START, end):
            path = OUT / "cams" / f"{p.point_id}_{y}.json.gz"
            if _have_valid(path, p.lat, p.lon, "cams") and y < date.today().year:
                continue
            params = {"latitude": p.lat, "longitude": p.lon, "start_date": a, "end_date": b,
                      "hourly": ",".join(CAMS_VARS), "domains": "cams_global", "timezone": "GMT"}
            js = _get_json(OM_AQ_URL, params)
            js["_request"] = params
            js["_note"] = "CAMS global – DỮ LIỆU MÔ HÌNH (không phải đo đạc)"
            _save(path, js)
            time.sleep(2)
        print(f"[cams] {p.point_id} xong")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["geocode", "weather", "cams", "all"])
    ap.add_argument("--offline", action="store_true", help="geocode chỉ từ phản hồi đã lưu")
    ap.add_argument("--only", nargs="+", metavar="POINT_ID", help="chỉ tải các điểm này, vd. --only NBH OAQ4946812")
    a = ap.parse_args()
    global OFFLINE
    OFFLINE = a.offline
    print("download_openmeteo – phiên bản GĐ5-v5 (Ninh Bình dùng toạ độ cố định 20,2545; 105,9765; tự cách ly tệp sai toạ độ)")
    try:
        pts = geocode() if a.step in ("geocode", "all") or not POINTS.exists() else pd.read_csv(POINTS)
        if a.only:
            missing = sorted(set(a.only) - set(pts.point_id))
            if missing:
                print(f"!! Không có điểm {missing} (trạm OpenAQ cần có dữ liệu trong Data/raw/openaq).", file=sys.stderr)
            pts = pts[pts.point_id.isin(a.only)]
            for p in pts.itertuples():
                print(f"  -> sẽ tải {p.point_id} tại {p.lat:.4f}, {p.lon:.4f}")
        # CAMS trước (nhẹ, cần cho so sánh tỉnh), thời tiết sau
        if a.step in ("cams", "all"):
            cams(pts)
        if a.step in ("weather", "all"):
            weather(pts)
    except RateLimited as e:
        print(f"\n!! Chạm giới hạn lượt gọi Open-Meteo: {e}\n   Chạy lại lệnh sau (phần đã tải được giữ nguyên).")
        sys.exit(2)


if __name__ == "__main__":
    main()

"""Tải bản đồ nền Natural Earth (phạm vi công cộng) – bản THEO QUAN ĐIỂM VIỆT NAM.

ne_10m_admin_0_countries_vnm: ranh giới quốc gia theo quan điểm Việt Nam (Natural Earth v5+ "point-of-view"),
thể hiện quần đảo Hoàng Sa và Trường Sa thuộc Việt Nam. Nguồn: https://www.naturalearthdata.com
(bản sao GitHub nvkelso/natural-earth-vector). Giấy phép: Public Domain.

Chạy: python -m Source.download_basemap  ->  Data/raw/basemap/*.geojson + manifest.csv
"""
from __future__ import annotations

import csv
import hashlib
from datetime import datetime, timezone

import requests

from Source.config import RAW

BASE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
FILES = ["ne_10m_admin_0_countries_vnm.geojson"]
OUT = RAW / "basemap"


def main() -> None:
    """Chỉ ghi khi tệp CHƯA có. Nếu đã có: kiểm tra SHA-256 với manifest, không ghi lại gì vào Data/raw."""
    OUT.mkdir(parents=True, exist_ok=True)
    man = OUT / "manifest.csv"
    if man.exists():
        old = {r["file"]: r for r in csv.DictReader(man.open(encoding="utf-8"))}
        if all((OUT / f).exists() and f in old for f in FILES):
            for f in FILES:
                h = hashlib.sha256((OUT / f).read_bytes()).hexdigest()
                if h != old[f]["sha256"]:
                    raise SystemExit(f"SHA-256 của {f} không khớp manifest – tệp gốc đã bị thay đổi")
            print("bản đồ nền đã có, SHA-256 khớp manifest – không tải lại")
            return
    rows = []
    for f in FILES:
        dest = OUT / f
        if not dest.exists():
            r = requests.get(BASE + f, timeout=120)
            r.raise_for_status()
            dest.write_bytes(r.content)
        data = dest.read_bytes()
        rows.append({"file": f, "url": BASE + f, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                     "license": "Public Domain (Natural Earth)", "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    with man.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("->", OUT)


if __name__ == "__main__":
    main()

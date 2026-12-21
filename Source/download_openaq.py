"""Tải dữ liệu thô OpenAQ từ kho lưu trữ công khai (AWS Open Data, không cần tài khoản).

Cấu trúc kho (https://docs.openaq.org/aws/about):
    records/csv.gz/locationid={id}/year={yyyy}/month={mm}/location-{id}-{yyyymmdd}.csv.gz

Cách dùng:
    python -m Source.download_openaq                 # tải mọi trạm trong config
    python -m Source.download_openaq --dry-run       # chỉ liệt kê, không tải
    python -m Source.download_openaq --loc 7441

Kết quả:
    Data/raw/openaq/locationid=<id>/...csv.gz     (giữ nguyên tệp gốc, KHÔNG sửa)
    Data/raw/openaq/manifest_<id>.csv             (key, size, etag, last_modified, sha256, downloaded_at)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import requests

from Source.config import OPENAQ_BUCKET_URL, OPENAQ_PREFIX, OPENAQ_STATIONS, RAW

NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
OUT = RAW / "openaq"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "pm25vn-student-project/1.0"


def _get(url: str, params: dict | None = None, retries: int = 5, stream: bool = False) -> requests.Response:
    for i in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=60, stream=stream)
            if r.status_code == 200:
                return r
            if r.status_code in (403, 404):
                r.raise_for_status()
        except requests.RequestException as e:  # mạng chập chờn -> thử lại
            if i == retries - 1:
                raise
            print(f"  ! lỗi {e!s:.120}; thử lại sau {2**i}s", file=sys.stderr)
        time.sleep(2**i)
    raise RuntimeError(f"Không tải được {url}")


def list_keys(loc: int) -> list[dict]:
    """Liệt kê toàn bộ object của một trạm bằng S3 ListObjectsV2 (ẩn danh)."""
    prefix = OPENAQ_PREFIX.format(loc=loc)
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            params["continuation-token"] = token
        root = ET.fromstring(_get(OPENAQ_BUCKET_URL + "/", params).content)
        for c in root.findall("s3:Contents", NS):
            keys.append(
                {
                    "key": c.findtext("s3:Key", namespaces=NS),
                    "size": int(c.findtext("s3:Size", namespaces=NS)),
                    "etag": c.findtext("s3:ETag", namespaces=NS).strip('"'),
                    "last_modified": c.findtext("s3:LastModified", namespaces=NS),
                }
            )
        if root.findtext("s3:IsTruncated", namespaces=NS) == "true":
            token = root.findtext("s3:NextContinuationToken", namespaces=NS)
        else:
            break
    return keys


def download(loc: int, dry_run: bool = False) -> Path:
    print(f"[OpenAQ] trạm {loc}: liệt kê tệp…")
    keys = list_keys(loc)
    print(f"  {len(keys)} tệp, tổng {sum(k['size'] for k in keys)/1e6:.2f} MB")
    if not keys:
        print("  !! Không có tệp nào – kiểm tra lại mã trạm.")
    manifest = OUT / f"manifest_{loc}.csv"
    if dry_run:
        for k in keys[:5]:
            print("   ", k["key"])
        return manifest

    done = {}
    if manifest.exists():
        with manifest.open(encoding="utf-8") as f:
            done = {r["key"]: r for r in csv.DictReader(f)}

    rows = []
    for i, k in enumerate(keys, 1):
        dest = OUT / k["key"].split("records/csv.gz/", 1)[1]
        prev = done.get(k["key"])
        if dest.exists() and prev and prev["etag"] == k["etag"]:
            rows.append(prev)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = _get(f"{OPENAQ_BUCKET_URL}/{k['key']}").content
        dest.write_bytes(data)
        rows.append(
            {**k, "sha256": hashlib.sha256(data).hexdigest(),
             "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        )
        if i % 100 == 0:
            print(f"  {i}/{len(keys)}")
    with manifest.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["key", "size", "etag", "last_modified", "sha256", "downloaded_at"])
        w.writeheader()
        w.writerows(rows)
    print(f"  xong -> {manifest.relative_to(OUT.parents[2])}")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loc", type=int, nargs="*", default=list(OPENAQ_STATIONS))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for loc in a.loc:
        download(loc, a.dry_run)


if __name__ == "__main__":
    main()

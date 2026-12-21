"""GĐ5 – kiểm tra toàn vẹn Data/raw (yêu cầu: dữ liệu thô giữ nguyên).

1) So SHA-256 của mọi tệp OpenAQ với manifest tải về (manifest_<trạm>.csv) và bản đồ nền (basemap/manifest.csv).
2) So mọi tệp trong Data/raw với ảnh chụp tham chiếu Data/raw_checksums_reference.csv
   (tạo ở lần chạy đầu – nằm NGOÀI Data/raw). Phát hiện tệp bị sửa, thêm hoặc mất.
Đầu ra: Data/processed/gd5_integrity.json.   Chạy:  python -m Source.integrity [--before | --after]
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone

from Source.config import DATA, PROCESSED, RAW

REF = DATA / "raw_checksums_reference.csv"


def sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot() -> dict[str, str]:
    return {str(p.relative_to(RAW)).replace("\\", "/"): sha(p) for p in sorted(RAW.rglob("*")) if p.is_file()}


def check_manifests(snap: dict[str, str]) -> dict:
    out = {}
    for man in sorted((RAW / "openaq").glob("manifest_*.csv")):
        rows = list(csv.DictReader(man.open(encoding="utf-8")))
        bad = [r["key"] for r in rows if snap.get("openaq/" + r["key"].split("records/csv.gz/", 1)[1]) != r["sha256"]]
        out[man.stem] = {"n_files": len(rows), "n_mismatch": len(bad), "examples": bad[:3]}
    bm = RAW / "basemap" / "manifest.csv"
    if bm.exists():
        rows = list(csv.DictReader(bm.open(encoding="utf-8")))
        bad = [r["file"] for r in rows if snap.get("basemap/" + r["file"]) != r["sha256"]]
        out["basemap"] = {"n_files": len(rows), "n_mismatch": len(bad), "examples": bad}
    return out


def main(mode: str = "--after") -> dict:
    snap = snapshot()
    res = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "n_files_raw": len(snap),
           "manifests": check_manifests(snap)}
    if not REF.exists():
        with REF.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["path", "sha256"])
            w.writerows(sorted(snap.items()))
        res["reference"] = {"created": True, "n_files": len(snap)}
    else:
        ref = {r["path"]: r["sha256"] for r in csv.DictReader(REF.open(encoding="utf-8"))}
        changed = [k for k in ref if k in snap and snap[k] != ref[k]]
        missing = [k for k in ref if k not in snap]
        added = [k for k in snap if k not in ref]
        res["reference"] = {"created": False, "n_files_reference": len(ref), "n_changed": len(changed), "n_missing": len(missing),
                            "n_added": len(added), "examples_changed": changed[:5], "examples_added": added[:5]}
    res["ok"] = all(v["n_mismatch"] == 0 for v in res["manifests"].values()) and \
        (res["reference"].get("created") or (res["reference"]["n_changed"] == 0 and res["reference"]["n_missing"] == 0))
    PROCESSED.mkdir(parents=True, exist_ok=True)
    (PROCESSED / f"gd5_integrity{'_before' if mode == '--before' else ''}.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("n_files_raw", "ok")}, ensure_ascii=False), res["reference"])
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "--after")

"""Gom mọi con số dùng trong báo cáo/slide giữa kỳ vào Data/processed/gd2_numbers.json.

Báo cáo .docx và slide .pptx CHỈ đọc số từ tệp này (không gõ tay số liệu).
Chạy sau: python -m Source.quality_report && python -m Source.quality_report --loc 2161306 4946812
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from Source.config import DICTIONARY
from Source.config import (STUDENT_INFO, STUDENT_ID, STUDENT_NAME, MIN_HOURS_PER_DAY, PROCESSED, PROVINCES, QCVN_24H_BEFORE_2026, QCVN_24H_FROM_2026,
                        QCVN_ANNUAL, RAW, SCREEN_C1_MIN_PAIRS, SCREEN_C2_MIN_DAYS_PER_MONTH,
                        SCREEN_C3_MIN_SHARE_RECENT, STATION_ROLES, WHO_24H, WHO_ANNUAL, MAX_INTERP_GAP_H)


def vn(x, nd=0):
    """Định dạng số kiểu Việt Nam: 1.234,5"""
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def main() -> None:
    q = json.loads((PROCESSED / "gd1_quality_summary.json").read_text(encoding="utf-8"))
    sc = json.loads((PROCESSED / "GD1_sang_loc_tram_2161306_4946812.json").read_text(encoding="utf-8"))
    st = {**{k: v for k, v in sc["openaq"].items()}, **q["openaq"]}
    cv = pd.read_csv(PROCESSED / "gd1_cams_vs_station.csv")
    cells = pd.read_csv(PROCESSED / "gd1_grid_cells_cams.csv")
    pts = pd.read_csv(RAW / "openmeteo" / "geocoding" / "points.csv")
    dd = pd.read_csv(DICTIONARY / "raw_data_dictionary.csv")

    stations = {}
    for loc, s in st.items():
        fs = s.get("forecast_sufficiency", {})
        stations[loc] = {
            "name": s["location_names"][-1].rsplit("-", 1)[0],
            "first": s["first_local"][:10], "last": s["last_local"][:10], "last_valid_day": s["last_valid_day"],
            "step_min": s["native_step_minutes"], "hourly_rule": s["hourly_rule"],
            "records_pm25": s["n_records"], "rows_all": s["n_raw_rows_all_parameters"],
            "params": sorted(s["parameters"]), "units_pm25": s["pm25_units"],
            "sentinels": s["sentinel_missing_codes"], "sentinel_values": s["sentinel_values_seen"],
            "negatives": s["negatives"], "dups": s["exact_duplicates"] + s["conflicting_duplicate_keys"],
            "pct_present": s["pct_present"], "valid_days": s["valid_days_ge18h"],
            "calendar_days": s["calendar_days"], "pct_valid_days": s["pct_valid_days"],
            "pairs": s["forecast_pairs_D_D+1"], "longest_gap_h": s["longest_gap_h"],
            "mean_hourly": s["value_describe"]["mean"], "max_hourly": s["value_describe"]["max"],
            "stuck": s["stuck_points_run>=4"], "hampel": s["hampel_flags"],
            "C": list(fs.values()), "C_keys": list(fs.keys()),
            "role": STATION_ROLES.get(int(loc), {}).get("role", "rejected"),
            "role_label": STATION_ROLES.get(int(loc), {}).get("label", "Đã loại sau sàng lọc"),
            "caveat": STATION_ROLES.get(int(loc), {}).get("caveat", "Trượt C1, C2, C3."),
        }
    n_files = {loc: len(list((RAW / "openaq" / f"locationid={loc}").rglob("*.csv.gz"))) for loc in st}
    quarantined = len(list((RAW / "_quarantine").rglob("*.json.gz")))
    sh = cells[cells.shared_cell]
    groups = []
    for _, g in sh.groupby("cell_group"):
        groups.append([r.province if r.kind == "province_seat" else f"trạm {r.point_id[3:]}" for r in g.itertuples()])
    prov_have = sorted(set(pts.loc[pts.kind == "province_seat", "province"]))
    prov_missing = sorted({p[1] for p in PROVINCES} - set(prov_have))
    out = {
        "generated_from": q["generated_local"],
        "raw_rows_total": q["n_raw_rows_total"] + sum(st[k]["n_raw_rows_all_parameters"] for k in sc["openaq"]
                                                       if k not in q["openaq"]),
        "openaq_files_total": sum(n_files.values()), "openaq_files": n_files,
        "quarantined_files": quarantined,
        "distance_7441_2161292_km": q["distance_km"], "overlap_7441_2161292": [x[:10] for x in q["overlap_local"]],
        "stations": stations,
        "weather": {k: q["openmeteo"]["weather"][k] for k in ("n_points", "n_rows", "time_min_utc", "time_max_utc",
                                                              "boundary_layer_height_missing_span_utc")},
        "cams": {k: q["openmeteo"]["cams"][k] for k in ("n_points", "n_rows", "time_min_utc", "time_max_utc",
                                                        "pm25_value_step_h_counts", "n_cells")},
        "cams_pct_missing_pm25": q["openmeteo"]["cams"]["pct_missing"]["pm2_5"],
        "cams_shared_groups": groups,
        "provinces_with_cams": len(prov_have), "provinces_missing": prov_missing,
        "cams_vs_station": cv.to_dict(orient="records"),
        "data_dictionary": dd.to_dict(orient="records"),
        "thresholds": {"qcvn_before": QCVN_24H_BEFORE_2026, "qcvn_from_2026": QCVN_24H_FROM_2026,
                       "qcvn_annual": QCVN_ANNUAL, "who_24h": WHO_24H, "who_annual": WHO_ANNUAL,
                       "min_hours_day": MIN_HOURS_PER_DAY, "max_interp_h": MAX_INTERP_GAP_H,
                       "C1": SCREEN_C1_MIN_PAIRS, "C2": SCREEN_C2_MIN_DAYS_PER_MONTH, "C3": SCREEN_C3_MIN_SHARE_RECENT},
    }
    # định dạng sẵn kiểu Việt Nam cho văn bản
    out["student"] = STUDENT_INFO
    out["fmt"] = {"raw_rows_total": vn(out["raw_rows_total"]), "openaq_files_total": vn(out["openaq_files_total"]),
                  "weather_rows": vn(out["weather"]["n_rows"]), "cams_rows": vn(out["cams"]["n_rows"])}
    for loc, s in stations.items():
        out["fmt"][loc] = {k: vn(s[k], 1 if isinstance(s[k], float) and k != "step_min" else 0)
                           for k in ("records_pm25", "rows_all", "valid_days", "pairs", "sentinels", "negatives",
                                     "mean_hourly", "max_hourly", "pct_present", "pct_valid_days", "calendar_days")}
    (PROCESSED / "gd2_numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str),
                                                encoding="utf-8")
    print("-> Data/processed/gd2_numbers.json")


if __name__ == "__main__":
    main()

"""GĐ5 – gom MỌI con số cho báo cáo cuối kỳ, bảng đối chiếu và câu hỏi bảo vệ vào một tệp JSON.

Nguồn: gd2_numbers.json, gd3_*.json, gd4_accessibility.json, gd5_integrity.json, kết quả pytest (JUnit XML)
và các bảng Data/processed. Không có số nhập tay.
Chạy:  python -m Source.gd5_numbers   ->  Data/processed/gd5_numbers.json
"""
from __future__ import annotations

import json
import warnings
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from Source import dash_data as D
from Source.config import PROCESSED, SEED, STATION_ROLES, STUDENT_ID, STUDENT_INFO, STUDENT_NAME

warnings.filterwarnings("ignore")
J = lambda n: json.loads((PROCESSED / n).read_text(encoding="utf-8"))  # noqa: E731


def _r(x, nd=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


def sensitivity() -> dict:
    """Độ nhạy: kết quả khi loại các giờ bị cờ Hampel/kẹt (không xoá trong dữ liệu chính)."""
    d = pd.read_parquet(PROCESSED / "pm25_daily.parquet")
    d = d[d["valid"]]
    out = {}
    for st, g in d.groupby("station"):
        out[str(st)] = {"n_days": int(len(g)), "mean": _r(g.pm25_mean.mean(), 2), "mean_excl": _r(g.pm25_mean_excl_flagged.mean(), 2),
                        "share_gt50": _r(100 * (g.pm25_mean > 50).mean()), "share_gt50_excl": _r(100 * (g.pm25_mean_excl_flagged > 50).mean())}
    return out


def answer_key() -> dict:
    """Đáp án tham chiếu cho kịch bản kiểm thử người dùng (Phụ lục A) – tính từ dữ liệu."""
    r = D.cams_rank(2025, "Cả năm", "QCVN")
    top = r.iloc[0]
    d = D.daily()
    g = d[(d.station == 2161292) & (d.year == 2025)].assign(m=lambda t: t.date.dt.month).groupby("m")["exceed_qcvn"].sum()
    _, st = D.season_stats("st:7441")
    iqr = {}
    df, _ = D.season_stats("st:7441")
    for s in D.SEASONS:
        x = df.loc[df.season == s, "v"]
        iqr[s] = _r(x.quantile(0.75) - x.quantile(0.25))
    c = D.forecast_card(2161292)
    return {"q1_top_province_2025": top.province, "q1_top_share": _r(top.share), "q1_is_model": True,
            "q2_station": 2161292, "q2_year": 2025, "q2_month_most_exceed": int(g.idxmax()), "q2_days": int(g.max()),
            "q3_iqr_by_season_7441": iqr, "q4_station": 2161292, "q4_target": str(c["target"].date()), "q4_hi80": c["hi80"],
            "q4_limit": c["limit"], "q4_touches": bool(c["hi80"] > c["limit"]), "q4_level": D.REC_LEVELS[c["level"]][0],
            "q5_data_until": D.fmt_date(D.data_until()[2161292])}


def tests() -> dict:
    p = PROCESSED / "pytest_report.xml"
    if not p.exists():
        return {"available": False}
    root = ET.parse(p).getroot()
    ts = root if root.tag == "testsuite" else root.find("testsuite")
    cases = [tc.get("classname", "").split(".")[-1] + "::" + tc.get("name") for tc in ts.iter("testcase")]
    return {"available": True, "tests": int(ts.get("tests")), "failures": int(ts.get("failures")), "errors": int(ts.get("errors")),
            "skipped": int(ts.get("skipped", 0)), "time_s": _r(float(ts.get("time")), 1), "cases": cases}


def vn(x, nd=1) -> str:
    return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def us_evaluation(m3: dict, acc: dict, rank: pd.DataFrame) -> list[dict]:
    p = m3["2161292"]["metrics"]
    v = m3["2161292"]["primary_variant"]
    dd = p[f"mae_diff_{v}_minus_pers"]
    cqr = p[f"{v}_cqr"]
    raw = p[v]
    n_prov = int(len(rank))
    ok = lambda b: "Đạt" if b else "Chưa đạt"  # noqa: E731
    return [
        {"us": "US1", "id": "US1(a)", "criterion": "Hiển thị số ngày vượt QCVN/WHO cho đủ 34 tỉnh theo năm và mùa",
         "measure": f"{n_prov}/34 tỉnh có dữ liệu CAMS; bộ lọc năm (2022–2026), mùa, ngưỡng QCVN/WHO hoạt động",
         "status": "Đạt một phần" if n_prov < 34 else "Đạt", "evidence": "Chương 9 (Trang 1); Tests/test_dashboard.py"},
        {"us": "US1", "id": "US1(b)", "criterion": "100 % biểu đồ dùng CAMS có nhãn \"mô hình\" và cờ tỉnh dùng chung ô",
         "measure": f"4/4 thành phần dùng CAMS (bản đồ, xếp hạng tỉnh, xếp hạng vùng, lịch nhiệt/violin khi chọn CAMS) có nhãn; "
                    f"{int(rank.shared_prov.sum())} tỉnh được gắn *", "status": "Đạt", "evidence": "test_cams_figures_labelled_as_model"},
        {"us": "US1", "id": "US1(c)", "criterion": "Người dùng trả lời 3 câu hỏi mẫu, mỗi câu ≤ 3 thao tác lọc",
         "measure": "Theo thiết kế: câu 1 cần 1 thao tác, câu 2 cần 0–1, câu 3 cần 0. Chưa đo với người dùng thật",
         "status": "Chưa kiểm chứng", "evidence": "Phụ lục A (kịch bản để sinh viên tự thực hiện)"},
        {"us": "US2", "id": "US2(a)", "criterion": "MAE LightGBM thấp hơn persistence (trạm 2161292, hồi cứu), kèm KTC bootstrap của chênh lệch",
         "measure": f"MAE {vn(raw['MAE'], 2)} so với {vn(p['persistence']['MAE'], 2)}; chênh {vn(dd['est'], 2)} [KTC 95 % {vn(dd['ci95'][0], 2)}; {vn(dd['ci95'][1], 2)}]",
         "status": "Đạt về điểm ước lượng; chưa có ý nghĩa thống kê" if dd["ci95"][1] >= 0 else "Đạt",
         "evidence": "Chương 8.2; gd3_model.json"},
        {"us": "US2", "id": "US2(b)", "criterion": "Độ phủ thực tế của khoảng 80 %/95 % lệch mức danh nghĩa không quá ±5 điểm %",
         "measure": f"Khoảng hiển thị (CQR): {vn(cqr['cover80_pct'])} % / {vn(cqr['cover95_pct'])} %. Khoảng LightGBM gốc: {vn(raw['cover80_pct'])} % / {vn(raw['cover95_pct'])} %",
         "status": ok(abs(cqr["cover80_pct"] - 80) <= 5 and abs(cqr["cover95_pct"] - 95) <= 5) + " (bản CQR); bản gốc không đạt",
         "evidence": "Chương 8.4; Trang 2 dashboard"},
        {"us": "US2", "id": "US2(c)", "criterion": "Luôn hiển thị \"dữ liệu đến ngày …\" và cảnh báo trạm",
         "measure": "Banner trên cả 3 trang; khung cảnh báo trạm lấy từ cấu hình, kiểm thử tự động cho cả hai trạm",
         "status": "Đạt", "evidence": "test_app_pages_banner_and_caveats"},
        {"us": "US2", "id": "US2(d)", "criterion": "Người dùng xác định được khoảng dự báo có vượt QCVN không trong ≤ 30 giây",
         "measure": "Câu trả lời viết thành chữ dưới hình dự báo; chưa đo thời gian với người dùng thật",
         "status": "Chưa kiểm chứng", "evidence": "Phụ lục A"},
        {"us": "Chung", "id": "Màu", "criterion": "Đọc được khi in đen trắng và với người mù màu",
         "measure": f"3 mức ngưỡng phân biệt trong cả 5 điều kiện (ΔE nhỏ nhất "
                    f"{vn(min(acc['deltaE_CAM02UCS'][s][k] for s in acc['deltaE_CAM02UCS'] for k in ('level0~level1', 'level1~level2')))}); "
                    "cặp màu yếu được bù bằng hình dạng/nét/hoa văn",
         "status": "Đạt (mô phỏng); chưa thử với người mù màu thật", "evidence": "Chương 4.4, 9.2; gd4_accessibility.json"},
    ]


def main() -> None:
    g2, cl, ms, ed, m3, acc = (J("gd2_numbers.json"), J("gd3_clean_summary.json"), J("gd3_missing.json"), J("gd3_eda.json"),
                               J("gd3_model.json"), J("gd4_accessibility.json"))
    integ = J("gd5_integrity.json") if (PROCESSED / "gd5_integrity.json").exists() else None
    u = D.data_until()
    rank = D.cams_rank(2025, "Cả năm", "QCVN")
    cards = {str(s): {k: (str(v.date()) if isinstance(v, pd.Timestamp) else v) for k, v in D.forecast_card(s).items()}
             for s in D.FORECAST_STATIONS}
    out = {
        "student": STUDENT_INFO,
        "generated_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(timespec="minutes"), "seed": SEED,
        "data_until": {str(k): (D.fmt_date(v)) for k, v in u.items()},
        "raw_rows_total": g2["raw_rows_total"], "openaq_files_total": g2["openaq_files_total"],
        "roles": {str(k): {"label": v["label"], "role": v["role"], "caveat": v["caveat"]} for k, v in STATION_ROLES.items()},
        "provinces_with_cams": int(len(rank)), "provinces_missing": g2["provinces_missing"],
        "rank2025_top5": rank.head(5)[["province", "share", "mean"]].round(1).to_dict("records"),
        "rank2025_regions": D.region_rank(rank).round(1)[["region", "share", "n_cells", "n_prov"]].to_dict("records"),
        "forecast_cards": cards, "sensitivity": sensitivity(), "answer_key": answer_key(), "tests": tests(),
        "integrity": integ, "us_evaluation": us_evaluation(m3, acc, rank),
        "clean": cl["stations"],
        "masking": pd.read_csv(PROCESSED / "gd3_masking_summary.csv").round(2).to_dict("records"),
        "dict_processed": pd.read_csv(PROCESSED.parent / "data_dictionary" / "processed_data_dictionary.csv")
            .query("bang in ['pm25_daily', 'cams_daily']").fillna("").to_dict("records"),
        "dict_counts": pd.read_csv(PROCESSED.parent / "data_dictionary" / "processed_data_dictionary.csv").groupby("kieu_bien").size().to_dict(), "accessibility": {"gray_L": acc["gray_L_star"], "deltaE": acc["deltaE_CAM02UCS"],
                                                  "contrast_accent": acc["colors"]["accent"]["contrast_vs_white"]},
    }
    (PROCESSED / "gd5_numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("-> Data/processed/gd5_numbers.json;", out["tests"].get("tests"), "kiểm thử;", out["answer_key"])


if __name__ == "__main__":
    main()

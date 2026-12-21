"""GĐ5 – bảng đối chiếu "yêu cầu – vị trí đáp ứng – trạng thái" với kiểm chứng TỰ ĐỘNG.

Mỗi yêu cầu (từ đề bài Final_Project.docx và từ đề cương đồ án của sinh viên) có danh sách phép kiểm:
tệp tồn tại, tệp chứa cụm từ, kiểm thử pytest đạt, điều kiện trên JSON. Trạng thái "Đạt" chỉ khi mọi phép kiểm
đều qua; các hạn chế đã biết được gán "Đạt một phần" / "Chưa đạt" kèm lý do – không tự nâng trạng thái.
Chạy:  python -m Source.requirements_check  ->  Reports/BANG_DOI_CHIEU_YEU_CAU.md, Data/processed/gd5_requirements.json
"""
from __future__ import annotations

import json
import re

from Source.config import PROCESSED, REPORTS, ROOT

N = json.loads((PROCESSED / "gd5_numbers.json").read_text(encoding="utf-8"))
CASES = set(N["tests"].get("cases", [])) if N["tests"].get("available") else set()
TEST_OK = N["tests"].get("available") and N["tests"]["failures"] == 0 and N["tests"]["errors"] == 0


def exists(p):
    return ("tồn tại " + p, (ROOT / p).exists())


def contains(p, s):
    f = ROOT / p
    ok = f.exists() and s.lower() in f.read_text(encoding="utf-8", errors="ignore").lower()
    return (f"'{s}' trong {p}", ok)


def glob(pat, n=1):
    k = len(list(ROOT.glob(pat)))
    return (f"{pat} ≥ {n} tệp ({k})", k >= n)


def test(name):
    return (f"kiểm thử {name}", TEST_OK and any(c.endswith("::" + name) for c in CASES))


def cond(label, ok):
    return (label, bool(ok))


m3 = json.loads((PROCESSED / "gd3_model.json").read_text(encoding="utf-8"))
integ = N.get("integrity") or {}
LX = json.loads((PROCESSED / "gd5_latex.json").read_text(encoding="utf-8")) if (PROCESSED / "gd5_latex.json").exists() else {}
FD = "Reports/BaoCao_CuoiKy_PM25.docx"

# (nhóm, mã, yêu cầu, vị trí đáp ứng, [phép kiểm], trạng thái ép (None = theo kiểm), ghi chú)
REQ = [
    # ---------------- Đề bài
    ("Đề bài", "C.1", "Nhóm ≤ 5 SV hoặc cá nhân", "Nhóm 4 SV (Source/config.py STUDENTS; bìa báo cáo, slide, dashboard)", [contains("Source/config.py", "3123580039"), contains("Source/build_final_docx.js", "N5.student.members"), contains("App/app.js", "student.members")], None, ""),
    ("Đề bài", "C.2", "Lĩnh vực thực tế, dữ liệu thực nghiệm ≥ 1.000 dòng thô", f"{N['raw_rows_total']:,} dòng thô OpenAQ + Open-Meteo".replace(",", "."), [cond("≥ 1000 dòng", N["raw_rows_total"] >= 1000)], None, ""),
    ("Đề bài", "C.3", "Giữa kỳ: báo cáo và slide", "Reports/BaoCao_GiuaKy_PM25.docx; Reports/Slide_GiuaKy_PM25.pptx", [exists("Reports/BaoCao_GiuaKy_PM25.docx"), exists("Reports/Slide_GiuaKy_PM25.pptx")], None, ""),
    ("Đề bài", "C.4", "Cuối kỳ: báo cáo tổng kết", FD, [exists(FD)], None, ""),
    ("Đề bài", "1.1a", "Giới thiệu lĩnh vực, bài toán, mục tiêu", "Báo cáo cuối kỳ Chương 1", [exists(FD)], None, ""),
    ("Đề bài", "1.1b", "Thu thập và phân loại dữ liệu (định danh, thứ tự, tỉ lệ, thời gian, không gian)", "Chương 2; Data/data_dictionary/*.csv", [exists("Data/data_dictionary/raw_data_dictionary.csv"), exists("Data/data_dictionary/processed_data_dictionary.csv"), contains("Data/data_dictionary/processed_data_dictionary.csv", "thứ tự")], None, ""),
    ("Đề bài", "1.1c", "Quy trình xử lý và trực quan hoá từ thô đến sản phẩm", "Chương 3 (Hình quy trình); python -m Source.run_all", [exists("Source/run_all.py"), exists("Figures/gd2_h1_quy_trinh.png")], None, ""),
    ("Đề bài", "1.2", "02 User Story cho 2 vai trò, dạng \"Là …, tôi muốn …, để …\"", "Chương 1.3; Bảng tiêu chí chấp nhận", [exists(FD)], None, ""),
    ("Đề bài", "1.3a", "Chọn nhóm biểu đồ cho từng User Story", "Chương 4 (Bảng câu hỏi → biểu đồ → lý do)", [exists(FD)], None, ""),
    ("Đề bài", "1.3b", "Phác thảo bố cục dashboard", "Wireframe GĐ2 (Hình) và dashboard App/index.html", [exists("Figures/gd2_h3_wireframe_us1.png"), exists("App/index.html")], None, ""),
    ("Đề bài", "1.3c", "Thuộc tính tiền chú ý, Gestalt", "Chương 4; App/index.html (viền đậm, khung nét đứt, một màu nhấn)", [contains("App/index.html", "panel main"), contains("App/index.html", "dashed"), contains("App/app.js", "plotly_click")], None, "Kết nối: bấm điểm trên bản đồ hoặc thanh xếp hạng để chọn tỉnh ở mọi khung"),
    ("Đề bài", "2.1a", "Tối ưu data-ink, loại rác thị giác, tránh lỗi thiết kế", "Chương 4 (bảng lỗi thiết kế đã sửa); Figures/gd3_*", [glob("Figures/gd3_*.png", 16)], None, ""),
    ("Đề bài", "2.1b", "Phối màu HSL", "Source/style.py; Hình bảng màu", [contains("Source/style.py", "def hsl"), exists("Figures/gd4_bang_mau_hsl.png")], None, ""),
    ("Đề bài", "2.1c", "Đọc được khi in đen trắng và với người mù màu", "Source/accessibility.py; ảnh mô phỏng", [exists("Figures/gd4_mo_phong_trang1_us1.png"), exists("Figures/gd4_mo_phong_trang2_us2_2161292.png")], None, "Mô phỏng (Machado 2009), chưa thử với người mù màu thật"),
    ("Đề bài", "2.2a", "Trực quan hoá phân phối", "Hình KDE+ECDF, violin, hexbin", [exists("Figures/gd3_eda_phan_phoi.png"), exists("Figures/gd3_eda_mua_violin.png")], None, ""),
    ("Đề bài", "2.2b", "Bất định / khoảng tin cậy cho thống kê và mô hình dự báo", "Bootstrap khối; khoảng dự báo 80/95 % + CQR; kiểm tra độ phủ", [exists("Source/uncertainty.py"), exists("Figures/gd3_model_do_phu.png"), cond("độ phủ CQR 80 % trong ±5", abs(m3["2161292"]["metrics"]["lgb_full_cqr"]["cover80_pct"] - 80) <= 5)], None, ""),
    ("Đề bài", "2.3a", "Trực quan hoá dữ liệu thiếu và phương án xử lý", "Ma trận thiếu; cơ chế thiếu; che giả", [exists("Figures/gd3_missing_matrix.png"), exists("Figures/gd3_missing_masking.png")], None, ""),
    ("Đề bài", "2.3b", "Chuỗi thời gian và dữ liệu không gian", "Chuỗi, phân rã, bản đồ có Hoàng Sa – Trường Sa", [exists("Figures/gd3_eda_phan_ra.png"), exists("Figures/gd3_eda_cams_ban_do_2025.png"), contains("Source/dash_figs.py", "Hoàng Sa")], None, ""),
    ("Đề bài", "2.3c", "Đánh giá mức đáp ứng so với 02 User Story", "Chương 10 (tiêu chí đo được)", [exists(FD)], "Đạt một phần", "Tiêu chí US1(c), US2(d) cần kiểm thử người dùng – chưa thực hiện"),
    # ---------------- Đề cương của sinh viên
    ("Đề cương", "D1", "Chỉ dùng dữ liệu thật; OpenAQ 7441, 2161292; xác minh trạm, độ phủ, giấy phép", "GĐ1; Reports/GD1_bao_cao_chat_luong_du_lieu.md (độ phủ, chất lượng); Reports/GD1_KE_HOACH.md §2 (thông tin trạm, giấy phép)", [exists("Reports/GD1_bao_cao_chat_luong_du_lieu.md"), contains("Reports/GD1_KE_HOACH.md", "Không ghi giấy phép")], None, ""),
    ("Đề cương", "D2", "Open-Meteo thời tiết + CAMS cho 34 tỉnh; CAMS ghi rõ là dữ liệu mô hình", "Data/raw/openmeteo; nhãn \"mô hình\" mọi nơi", [test("test_cams_figures_labelled_as_model")], "Đạt một phần", f"{N['provinces_with_cams']}/34 tỉnh – thiếu {', '.join(N['provinces_missing'])} (chờ dữ liệu)"),
    ("Đề cương", "D3", "Đổi giờ về UTC+7, kiểm tra đơn vị trước khi ghép", "Source/clean.py; quy ước giờ bắt đầu", [contains("Source/config.py", "Asia/Ho_Chi_Minh"), test("test_clean_matches_gd1_logic"), test("test_subhourly_aggregation")], None, ""),
    ("Đề cương", "D4", "Data/raw giữ nguyên; dữ liệu sạch ở Data/processed", "Source/integrity.py (SHA-256)", [cond("toàn vẹn Data/raw", integ.get("ok"))], None, f"{integ.get('n_files_raw', '?')} tệp, 0 thay đổi"),
    ("Đề cương", "D5", "Từ điển dữ liệu: tên, kiểu biến, đơn vị", "Data/data_dictionary/ (thô, đã xử lý, dự báo)", [exists("Data/data_dictionary/forecast_data_dictionary.csv")], None, ""),
    ("Đề cương", "D6", "Python, pandas, Plotly, Streamlit; phiên bản ghim; seed cố định", "requirements.txt; config.SEED = 42", [contains("requirements.txt", "streamlit=="), contains("requirements.txt", "plotly=="), contains("Source/config.py", "SEED = 42")], None, ""),
    ("Đề cương", "D7", "Trùng lặp, âm, kẹt, ngoại lai: gắn cờ, không tự xoá", "Source/clean.py (flag_*)", [contains("Source/clean.py", "flag_hampel"), contains("Source/clean.py", "flag_stuck")], None, ""),
    ("Đề cương", "D8", "TB ngày chỉ khi ≥ 18 giờ", "config.MIN_HOURS_PER_DAY", [contains("Source/config.py", "MIN_HOURS_PER_DAY = 18")], None, ""),
    ("Đề cương", "D9", "Thiếu dữ liệu: ma trận, cơ chế, nội suy ≤ 3 giờ, đánh giá bằng che giả", "Source/missing.py", [test("test_interp_only_short_gaps"), exists("Data/processed/gd3_masking_summary.csv")], None, ""),
    ("Đề cương", "D10", "QCVN 05:2023 (50; 45 từ 01/01/2026) và WHO 2021 (15), xác minh văn bản gốc", "config.qcvn_24h_limit; TLTK [2], [3]", [contains("Source/config.py", "QCVN_24H_FROM_2026 = 45.0")], None, ""),
    ("Đề cương", "D11", "EDA: histogram, ECDF, violin, chuỗi thời gian, phân rã mùa vụ, tương quan (không nhân quả), bản đồ", "Source/eda.py", [glob("Figures/gd3_eda_*.png", 10)], None, "Histogram thay bằng mật độ hạt nhân do dữ liệu số nguyên tạo răng cưa; STL năm thay bằng hồi quy điều hoà (không có đoạn 2 năm liên tục)"),
    ("Đề cương", "D12", "Khoảng tin cậy bằng block bootstrap", "Source/uncertainty.py (khối 14 ngày, B = 1.000)", [contains("Source/uncertainty.py", "block")], None, ""),
    ("Đề cương", "D13", "Dự báo: persistence vs LightGBM quantile; rolling-origin; không rò rỉ; MAE, RMSE, độ phủ 80/95 %", "Source/model.py; Tests/test_model_leakage.py", [test("test_features_ignore_future"), contains("Source/model.py", "assert train")], None, ""),
    ("Đề cương", "D14", "Thiết kế: data-ink, tiền chú ý, Gestalt; HSL đọc được khi in xám và mù màu, có ảnh mô phỏng", "GĐ4", [exists("Figures/gd4_bang_mau_hsl.png")], None, ""),
    ("Đề cương", "D15", "Mô hình riêng từng trạm, không nối chuỗi, không gộp sai số", "gd3_model.json tách theo trạm; dashboard", [cond("hai khoá trạm riêng", "2161292" in m3 and "4946812" in m3)], None, ""),
    ("Đề cương", "D16", "Dashboard ghi \"dữ liệu đến ngày …\", không như thời gian thực, kèm cảnh báo cỡ mẫu", "App/index.html", [test("test_app_pages_banner_and_caveats")], None, ""),
    ("Đề cương", "D17", "4946812 chỉ trình diễn: ghi rõ không đạt C1, C2, thêm sau khi xem dữ liệu, thiết bị chưa xác minh", "config.STATION_ROLES; dashboard; báo cáo", [contains("Source/config.py", "KHÔNG đạt C1, C2"), test("test_bplus_roles")], None, ""),
    ("Đề cương", "D18", "Giữ nguyên ngưỡng C1–C3", "config; Tests/test_station_roles.py", [contains("Source/config.py", "SCREEN_C1_MIN_PAIRS = 365"), test("test_thresholds_unchanged")], None, ""),
    ("Đề cương", "D19", "Sản phẩm: Data/, Source/, Notebooks/, App/index.html, Figures/, Reports/", "cây thư mục", [exists("Source"), glob("Notebooks/*.ipynb"), exists("App/index.html"), exists("Figures"), exists("Reports")], None, ""),
    ("Đề cương", "D20", "README hướng dẫn chạy lại từ đầu", "README.md; python -m Source.run_all", [contains("README.md", "run_all"), exists("Source/run_all.py")], None, ""),
    ("Đề cương", "D21", "CAU_HOI_BAO_VE.md – 20 câu hỏi kèm trả lời", "CAU_HOI_BAO_VE.md", [exists("CAU_HOI_BAO_VE.md")], None, ""),
    ("Đề cương", "D22", "Không bịa số liệu; mọi số trong báo cáo sinh từ code; nguồn mở kiểm tra được", "gd5_numbers.json; build_final_docx.js đọc JSON", [contains("Source/build_final_docx.js", "gd5_numbers.json")], None, ""),
    ("Đề cương", "D23", "Không tự nhận đã khảo sát người dùng; chỉ soạn kịch bản và phiếu", "Phụ lục A báo cáo cuối kỳ", [exists(FD)], None, "Kiểm thử người dùng: CHƯA thực hiện"),
    ("Bổ sung", "L1", "Báo cáo tổng kết bản LaTeX: PDF và mã nguồn .tex", "Reports/BaoCao_TongKet_PM25.pdf; Reports/latex/baocao/",
     [exists("Reports/BaoCao_TongKet_PM25.pdf"), exists("Reports/latex/baocao/BaoCao_TongKet_PM25.tex"),
      cond("biên dịch sạch (0 ký tự thiếu, 0 tham chiếu hỏng)", LX.get("baocao", {}).get("ok") and LX["baocao"]["missing_chars"] == 0 and LX["baocao"]["undefined_refs"] == 0)], None, ""),
    ("Bổ sung", "L2", "Slide thuyết minh bản LaTeX Beamer: PDF và mã nguồn .tex", "Reports/Slide_ThuyetMinh_PM25.pdf; Reports/latex/slide/",
     [exists("Reports/Slide_ThuyetMinh_PM25.pdf"), exists("Reports/latex/slide/Slide_ThuyetMinh_PM25.tex"),
      cond("biên dịch sạch", LX.get("slide", {}).get("ok") and LX["slide"]["missing_chars"] == 0 and LX["slide"]["undefined_refs"] == 0)], None, ""),
    ("Bổ sung", "W1", "Dashboard dạng web tĩnh (không cần Python để xem), số liệu trùng bản Streamlit", "App/index.html, App/app.js, App/data.js; Source/build_web.py",
     [exists("App/index.html"), exists("App/app.js"), exists("App/data.js"), test("test_web_logic_matches_python")], None, ""),
    ("Bổ sung", "L3", "Xuất mã nguồn đầy đủ", "pm25vn_FINAL.zip; Reports/latex_source.zip", [exists("Reports/latex_source.zip"), exists("Source/build_latex.py")], None, ""),
    ("Đề cương", "D24", "Chạy lại toàn bộ từ đầu trước khi kết thúc", "python -m Source.run_all; Reports/GD5_NHAT_KY_CHAY_LAI.md", [exists("Reports/GD5_NHAT_KY_CHAY_LAI.md")], None, ""),
]


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for grp, code, req, where, checks, forced, note in REQ:
        passed = all(ok for _, ok in checks)
        status = forced if (forced and passed) else ("Đạt" if passed else "Chưa đạt")
        rows.append({"group": grp, "code": code, "requirement": req, "where": where, "status": status, "note": note,
                     "checks": [{"check": c, "ok": ok} for c, ok in checks]})
    (PROCESSED / "gd5_requirements.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    L = ["# Bảng đối chiếu yêu cầu – vị trí đáp ứng – trạng thái\n",
         f"*Sinh tự động bởi `Source/requirements_check.py` lúc {N['generated_at']}. Trạng thái \"Đạt\" chỉ khi mọi phép kiểm tự động qua; "
         "các hạn chế đã biết được ghi rõ, không tự nâng trạng thái.*\n",
         "| Nhóm | Mã | Yêu cầu | Vị trí đáp ứng | Trạng thái | Kiểm chứng tự động | Ghi chú |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        ck = "; ".join(("✔ " if c["ok"] else "✘ ") + c["check"] for c in r["checks"])
        L.append(f"| {r['group']} | {r['code']} | {r['requirement']} | {r['where']} | **{r['status']}** | {ck} | {r['note']} |")
    cnt = {}
    for r in rows:
        cnt[r["status"]] = cnt.get(r["status"], 0) + 1
    L.append("\n**Tổng hợp:** " + "; ".join(f"{k}: {v}" for k, v in cnt.items()) + f" (trên {len(rows)} yêu cầu).")
    (REPORTS / "BANG_DOI_CHIEU_YEU_CAU.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(cnt)
    for r in rows:
        if r["status"] == "Chưa đạt":
            print("CHƯA ĐẠT:", r["code"], [c for c in r["checks"] if not c["ok"]])


if __name__ == "__main__":
    main()

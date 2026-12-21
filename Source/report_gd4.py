"""GĐ4 – sinh báo cáo dashboard (markdown). Mọi số đọc từ dữ liệu/JSON qua Source.dash_data và gd4_accessibility.json.
Chạy:  python -m Source.report_gd4
"""
from __future__ import annotations

import json
import warnings

from Source import dash_data as D
from Source.config import PROCESSED, REPORTS

warnings.filterwarnings("ignore")


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    acc = json.loads((PROCESSED / "gd4_accessibility.json").read_text(encoding="utf-8"))
    u = D.data_until()
    cards = {s: D.forecast_card(s) for s in D.FORECAST_STATIONS}
    rank = D.cams_rank(2025, "Cả năm", "QCVN")
    de, gl, col = acc["deltaE_CAM02UCS"], acc["gray_L_star"], acc["colors"]
    n = [0]

    def fig(path, title, comment):
        n[0] += 1
        return f"\n![Hình 4.{n[0]}](../Figures/{path})\n\n**Hình 4.{n[0]}.** {title}\n\n*Nhận xét.* {comment}\n"

    L = []
    w = L.append
    w("# GĐ4 – Dashboard web cho hai User Story\n")
    w("*Sinh tự động bởi `Source/report_gd4.py`. Mở `App/index.html`. Ảnh chụp bằng `Source/screenshots.py` "
      "(Playwright + Chrome headless), mô phỏng màu bằng `Source/accessibility.py`.*\n")
    w("## 1. Cấu trúc\n")
    w("| Trang | Người dùng | Thành phần (theo wireframe giữa kỳ) |")
    w("|---|---|---|")
    w("| 1 · Quản lý môi trường | US1 – cán bộ quản lý môi trường | Bộ lọc Năm · Mùa · Ngưỡng (QCVN/WHO) · Nguồn; 4 thẻ KPI trạm đo; bản đồ CAMS (khung nét đứt); "
      "xếp hạng tỉnh/vùng (khung viền đậm – kênh so sánh chính); lịch nhiệt tháng × năm; violin theo mùa + KTC bootstrap |")
    w("| 2 · Y tế trường học | US2 – chuyên viên y tế trường học | Chọn trạm + khung cảnh báo nét đứt (nội dung lấy từ `config.STATION_ROLES`); "
      "dự báo dạng bullet (trung vị, 80 %, 95 % trên nền mức ngưỡng – khung viền đậm); mức khuyến nghị thứ tự; 72 giờ cuối; "
      "hồ sơ giờ theo mùa; độ tin cậy mô hình riêng từng trạm |")
    w("| 3 · Về dữ liệu | Mọi người dùng | Nguồn, loại (số đo/mô hình), giấy phép, ngưỡng, các tỉnh dùng chung ô CAMS |\n")
    w("Dữ liệu được chuẩn bị bởi `Source/dash_data.py` và `Source/build_web.py`.  "
      "`App/app.js` vẽ biểu đồ Plotly trong `App/index.html`. Bản đồ vẽ trên trục Descartes từ GeoJSON Natural Earth "
      "góc nhìn Việt Nam nên **chạy được không cần Internet** (Plotly geo mặc định phải tải topojson từ CDN).\n")
    w("## 2. Các yêu cầu bắt buộc của sinh viên\n")
    w(f"- **\"Dữ liệu đến ngày …\", không trình bày như thời gian thực:** banner trên mọi trang. Trang 1: trạm 7441 đến {D.fmt_date(u[7441])} "
      f"(đã ngừng), 2161292 đến {D.fmt_date(u[2161292])}, CAMS đến {D.fmt_date(u['cams'])}. Trang 2 ghi giờ đo cuối của trạm đang chọn "
      f"(2161292: {D.fmt_dt(u[2161292])}; 4946812: {D.fmt_dt(u[4946812])}) và nói rõ ngày mục tiêu dự báo không phải \"ngày mai\" theo lịch hôm nay.")
    w("- **Cảnh báo trạm + cỡ mẫu nhỏ:** khung nét đứt luôn hiển thị; với 4946812 nêu đủ \"KHÔNG đạt C1, C2\", \"thêm SAU KHI xem dữ liệu\", "
      f"\"thiết bị chưa xác minh\", dao động 6 giờ, và cỡ mẫu kiểm định ({cards[4946812]['n_test']} ngày, {cards[4946812]['n_exceed']} ngày vượt QCVN).")
    w("- **Hai mô hình riêng, không gộp sai số:** phần độ tin cậy chỉ hiển thị số liệu của trạm đang chọn.")
    w(f"- **CAMS là dữ liệu mô hình:** tiêu đề mọi hình CAMS ghi \"mô hình\"; thanh CAMS có hoa văn gạch chéo; dấu * và vòng tròn "
      f"đánh dấu {int(rank['shared_prov'].sum())} tỉnh dùng chung ô lưới với tỉnh khác; đường chấm trên biểu đồ xếp hạng là tỉ lệ Hà Nội **thực đo**.")
    w(f"- **Khuyến nghị:** quy tắc minh hoạ, ghi rõ cần chuyên môn y tế xác nhận và kèm hiệu năng hồi cứu (2161292: phát hiện "
      f"{D.vn(cards[2161292]['rule_hit'])} % ngày vượt thật, {D.vn(cards[2161292]['rule_fa'])} % cảnh báo là báo động sai).\n")
    w("## 3. Ảnh chụp dashboard\n")
    w(fig("gd4_trang1_us1.png", "Trang 1 (US1), năm 2025, cả năm, ngưỡng QCVN.",
          "Thẻ KPI dùng trạm có nhiều ngày hợp lệ nhất trong năm; TB năm chỉ hiện khi mọi tháng có ≥ 10 ngày hợp lệ, nếu không ghi \"chưa đủ dữ liệu\" "
          "và liệt kê tháng thiếu. Thay đổi so với năm trước so sánh **tỉ lệ** ngày vượt (điểm %) vì số ngày hợp lệ mỗi năm khác nhau."))
    w(fig("gd4_trang2_us2_2161292.png", "Trang 2 (US2), trạm 2161292 – đánh giá hồi cứu.",
          f"Dự báo cho {cards[2161292]['target']:%d/%m/%Y}: trung vị {D.vn(cards[2161292]['median'])}, khoảng 80 % "
          f"{D.vn(cards[2161292]['lo80'])}–{D.vn(cards[2161292]['hi80'])} µg/m³ chạm ngưỡng QCVN {int(cards[2161292]['limit'])} → mức "
          f"\"{D.REC_LEVELS[cards[2161292]['level']][0]}\". Câu trả lời \"có vượt QCVN không\" được viết thành chữ ngay dưới hình."))
    w(fig("gd4_trang2_us2_4946812.png", "Trang 2 (US2), trạm 4946812 – chỉ trình diễn.",
          "Khung cảnh báo dài hơn và có cảnh báo cỡ mẫu; hồ sơ giờ ghi chú dao động 6 giờ chưa xác minh."))
    w(fig("gd4_trang3_ve_du_lieu.png", "Trang 3 – nguồn dữ liệu, giấy phép, ngưỡng.", "Phân biệt rõ số đo và mô hình."))
    w("## 4. Màu sắc: HSL, in đen trắng, người mù màu\n")
    w(fig("gd4_bang_mau_hsl.png", "Bảng màu HSL (nguồn: `Source/style.py`) ở dạng gốc, thang xám L* và ba mô phỏng thiếu sắc giác (Machado và cs., 2009, mức nặng 100).",
          f"Ba mức thứ tự (≤ WHO, WHO–QCVN, > QCVN) có L* lần lượt {gl['level0']}, {gl['level1']}, {gl['level2']} → vẫn phân biệt khi in xám. "
          f"Màu nhấn có tương phản {col['accent']['contrast_vs_white']}:1 với nền trắng (≥ 4,5:1 theo WCAG cho chữ thường)."))
    pairs = list(de["Gốc"])
    w("| Cặp màu | " + " | ".join(de) + " |")
    w("|---|" + "---:|" * len(de))
    for p in pairs:
        w(f"| {p.replace('~', ' – ')} | " + " | ".join(D.vn(de[s][p]) for s in de) + " |")
    w("\n*Bảng 4.1. Khác biệt màu ΔE (CAM02-UCS) giữa các cặp phải phân biệt. Giá trị nhỏ (khoảng < 10) là khó phân biệt.*\n")
    weak = [(s, p, v) for s in de for p, v in de[s].items() if v < 10]
    w("**Cặp yếu và cách bù.** " + "; ".join(f"{p.replace('~', ' – ')} ở {s} (ΔE = {D.vn(v)})" for s, p, v in weak) +
      ". Vì vậy không có thông tin nào chỉ mã hoá bằng màu: persistence dùng **vòng rỗng / ô vuông + nét đứt**, LightGBM dùng **chấm đặc + nét liền**; "
      "dữ liệu CAMS dùng **hoa văn gạch chéo** và chữ \"mô hình\"; tỉnh đang chọn vừa đổi màu vừa tối hơn (L*) vừa có nhãn chữ.\n")
    w(fig("gd4_mo_phong_trang1_us1.png", "Trang 1 dưới năm điều kiện thị giác (gốc, xám, mù đỏ, mù lục, mù lam).",
          "Thanh \"Hà Nội\" đang chọn vẫn nổi bật ở cả năm ô vì khác độ sáng so với các thanh xám, không chỉ khác sắc độ."))
    w(fig("gd4_mo_phong_trang2_us2_2161292.png", "Trang 2 dưới năm điều kiện thị giác.",
          "Mức khuyến nghị được chọn dùng nền đen chữ trắng và mũi tên ▶ – đọc được trong mọi điều kiện; trung vị dự báo là vòng tròn rỗng có viền."))
    w("## 5. Tình trạng tiêu chí chấp nhận (sơ bộ – đánh giá chính thức ở GĐ5)\n")
    c = cards[2161292]
    w("| Tiêu chí | Tình trạng hiện tại |")
    w("|---|---|")
    w(f"| US1(a) đủ 34 tỉnh theo năm và mùa | {len(rank)}/34 – thiếu Ninh Bình (chờ dữ liệu) |")
    w("| US1(b) 100 % biểu đồ CAMS có nhãn mô hình và cờ dùng chung ô | Có – kiểm thử `test_cams_figures_labelled_as_model` |")
    w("| US1(c) 3 câu hỏi mẫu, mỗi câu ≤ 3 thao tác lọc | Thiết kế: câu 1 cần 1 thao tác (chọn năm), câu 2 cần 0–1, câu 3 cần 0. **Chưa kiểm thử với người dùng** |")
    w(f"| US2(a) MAE LightGBM < persistence kèm KTC | MAE {D.vn(c['mae'], 2)} < {D.vn(c['mae_pers'], 2)}, nhưng KTC chênh "
      f"[{D.vn(c['mae_diff']['ci95'][0], 2)}; {D.vn(c['mae_diff']['ci95'][1], 2)}] chứa 0 → đạt về điểm ước lượng, chưa có ý nghĩa thống kê |")
    w(f"| US2(b) độ phủ lệch ≤ ±5 điểm % | Bản CQR: {D.vn(c['cover80'])} % / {D.vn(c['cover95'])} % – đạt; bản gốc không đạt |")
    w("| US2(c) luôn hiện \"dữ liệu đến ngày\" và cảnh báo trạm | Có – kiểm thử `test_app_pages_banner_and_caveats` |")
    w("| US2(d) xác định vượt QCVN trong ≤ 30 giây | Câu trả lời viết thành chữ dưới hình dự báo. **Chưa kiểm thử với người dùng** |\n")
    w("## Tài liệu tham khảo bổ sung\n")
    w("- Machado, G. M., Oliveira, M. M., & Fernandes, L. A. F. (2009). A physiologically-based model for simulation of color vision deficiency. "
      "*IEEE TVCG, 15*(6), 1291–1298. https://doi.org/10.1109/TVCG.2009.113")
    w("- colorspacious 1.1.2 (Smith, N. J.). https://github.com/njsmith/colorspacious")
    w("- W3C (2018). Web Content Accessibility Guidelines (WCAG) 2.1 – Contrast (Minimum). https://www.w3.org/TR/WCAG21/#contrast-minimum")
    (REPORTS / "GD4_BAO_CAO_DASHBOARD.md").write_text("\n".join(L), encoding="utf-8")
    print("đã ghi Reports/GD4_BAO_CAO_DASHBOARD.md – số hình:", n[0])


if __name__ == "__main__":
    main()

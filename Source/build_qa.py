"""GĐ5 – sinh CAU_HOI_BAO_VE.md: 20 câu hỏi có thể gặp khi bảo vệ, kèm trả lời. Mọi số đọc từ JSON.
Chạy:  python -m Source.build_qa
"""
from __future__ import annotations

import json

from Source.config import PROCESSED, ROOT

J = lambda n: json.loads((PROCESSED / n).read_text(encoding="utf-8"))  # noqa: E731


def f(x, nd=1):
    s = f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "−")


def main() -> None:
    N2, MS, ED, MD, AC, N5 = (J("gd2_numbers.json"), J("gd3_missing.json"), J("gd3_eda.json"), J("gd3_model.json"),
                             J("gd4_accessibility.json"), J("gd5_numbers.json"))
    m = MD["2161292"]["metrics"]; v = MD["2161292"]["primary_variant"]
    m8 = MD["4946812"]["metrics"]; v8 = MD["4946812"]["primary_variant"]
    dd = m[f"mae_diff_{v}_minus_pers"]
    se, co, di = ED["season"], ED["correlation"], ED["distribution"]
    S = N2["stations"]
    cv = {r["station"]: r for r in N2["cams_vs_station"] if r["period"] == "ngày chung hai trạm"}
    mk = {(r["station"], r["L"], r["method"]): r["MAE"] for r in N5["masking"]}
    ak = N5["answer_key"]
    weak = [(s, p, x) for s, d in AC["deltaE_CAM02UCS"].items() for p, x in d.items() if x < 10]
    QA = [
        ("Vì sao chọn PM2.5 và Hà Nội? Dữ liệu có đủ lớn theo đề bài không?",
         f"PM2.5 là chất ô nhiễm có tác động sức khoẻ lớn nhất theo WHO. Hà Nội là nơi duy nhất có chuỗi đo công khai đủ dài trên OpenAQ. "
         f"Tổng dữ liệu thô là {N2['raw_rows_total']:,} dòng".replace(",", ".") + ", vượt xa mức 1.000 dòng."),
        ("Vì sao không nối chuỗi trạm 7441 (đến 2025) với 2161292 (từ 2024) thành một chuỗi dài?",
         f"Hai trạm khác thiết bị, khác vị trí (cách {f(N2['distance_7441_2161292_km'])} km) và cho mức khác nhau trên cùng ngày; CAMS còn lệch ngược chiều với hai trạm "
         f"({f(cv[7441]['bias_cams_minus_station'])} và {f(cv[2161292]['bias_cams_minus_station'])} µg/m³). Nối chuỗi sẽ tạo bước nhảy giả. Vì vậy mỗi trạm một mô hình, không gộp sai số."),
        ("Trạm 4946812 không đạt C1, C2 sao vẫn dùng?",
         "Chỉ dùng để TRÌNH DIỄN dự báo với dữ liệu hiện hành, vì 2161292 trượt C3. Báo cáo và dashboard ghi rõ: không đạt C1, C2; thêm sau khi xem dữ liệu; thiết bị chưa xác minh; "
         f"cỡ mẫu kiểm định nhỏ ({m8['n_test_days']} ngày). Kết quả của nó không gộp với trạm đánh giá chính và ngưỡng C1–C3 được giữ nguyên."),
        ("CAMS là dữ liệu mô hình – dùng để so sánh tỉnh có đáng tin không?",
         f"Chỉ cho so sánh TƯƠNG ĐỐI. Tại Hà Nội CAMS bám biến động ngày (r ≈ {f(min(cv[7441]['pearson_r'], cv[2161292]['pearson_r']), 2)}–{f(max(cv[7441]['pearson_r'], cv[2161292]['pearson_r']), 2)}) nhưng lệch mức tuyệt đối. "
         "Mọi biểu đồ CAMS có nhãn \"mô hình\", hoa văn gạch chéo, cờ tỉnh dùng chung ô, và đường tỉ lệ Hà Nội THỰC ĐO để người xem thấy độ lệch."),
        ("\"Dùng chung ô lưới\" nghĩa là gì và xác định thế nào?",
         "CAMS có độ phân giải thô nên hai tỉnh lỵ có thể nằm trong cùng một ô và nhận chuỗi giống hệt. Toạ độ ô do API trả về đã làm tròn nên không tin được; đồ án xác định "
         "\"trùng ô\" bằng chuỗi PM2.5 trùng hệt. Khi tổng hợp theo vùng, mỗi ô chỉ tính một lần."),
        ("Xử lý múi giờ và quy ước thời gian ra sao?",
         "OpenAQ ghi mốc kết thúc giờ (03:00 = dữ liệu 02:00–02:59). Đồ án đổi về UTC+7 và đánh chỉ số theo giờ bắt đầu; Open-Meteo được tải ở GMT rồi chuyển đổi. "
         "Sửa quy ước này làm số cặp ngày của 2161292 đổi từ 603 thành 601 – kết luận không đổi, và đã ghi vào nhật ký quyết định."),
        ("Vì sao gắn cờ ngoại lai mà không xoá?",
         f"Đề cương yêu cầu không tự xoá: đỉnh ô nhiễm thật có thể trông như ngoại lai. Phân tích độ nhạy cho thấy loại giờ bị cờ chỉ đổi tỉ lệ ngày > 50 ở 7441 từ "
         f"{f(N5['sensitivity']['7441']['share_gt50'])} % thành {f(N5['sensitivity']['7441']['share_gt50_excl'])} %."),
        ("Vì sao trung bình ngày cần ≥ 18 giờ và chỉ nội suy ≤ 3 giờ?",
         f"Ngày thiếu nhiều giờ dễ lệch (nhất là khi thiếu theo giờ trong ngày như 2161292 năm 2026). Thí nghiệm che giả cho thấy sai số nội suy tăng theo độ dài khoảng trống: "
         f"MAE tuyến tính ở 7441 là {f(mk[(7441, 1, 'tuyến tính')], 2)} (1 giờ), {f(mk[(7441, 3, 'tuyến tính')], 2)} (3 giờ), {f(mk[(7441, 6, 'tuyến tính')], 2)} µg/m³ (6 giờ). Giá trị nội suy không dùng để tính trung bình ngày."),
        ("Dữ liệu thiếu thuộc cơ chế nào (MCAR/MAR/MNAR)?",
         f"Không phải MCAR ở 2161292: thiếu phụ thuộc giờ (χ² p = {MS['mechanism']['2161292']['chi2_hour_all']['p']:.1e}). Ở 7441 khoảng trống ngắn gắn yếu với gió và xảy ra khi PM thấp hơn → phù hợp MAR. "
         "Không thể loại trừ MNAR chỉ bằng dữ liệu quan sát; báo cáo nói rõ giới hạn này."),
        ("Vì sao dùng bootstrap khối thay vì khoảng tin cậy t thông thường?",
         "PM2.5 ngày tự tương quan mạnh; giả định độc lập sẽ cho khoảng quá hẹp. Bootstrap khối 14 ngày (Künsch 1989) giữ cấu trúc phụ thuộc ngắn hạn. B = 1.000, seed 42."),
        ("PM2.5 thay đổi theo mùa và giờ ra sao (Q1)?",
         f"Mùa Đông cao nhất: ở 7441 {f(se['7441']['Đông']['mean'])} µg/m³ [{f(se['7441']['Đông']['ci'][0])}; {f(se['7441']['Đông']['ci'][1])}], so với mùa Hè {f(se['7441']['Hè']['mean'])}. "
         "Trong ngày, điểm nhất quán là trũng buổi chiều (14–18 h); giờ đỉnh thay đổi theo trạm và mùa. Khác biệt giữa các thứ nhỏ hơn độ bất định."),
        ("Có kết luận được xu hướng nhiều năm không?",
         "Không. Chỉ những năm có đủ 12 tháng × ≥ 10 ngày hợp lệ mới được ước lượng trung bình năm (cân bằng theo tháng); số năm như vậy quá ít để kết luận xu hướng. "
         "Hình trước/sau trong báo cáo cho thấy trung bình năm thô sẽ gây hiểu sai."),
        ("Thời tiết liên hệ với PM2.5 thế nào (Q2)? Có phải nhân quả?",
         f"Ở 7441: lớp biên tối thiểu ρ = {f(co['7441']['blh_min']['rho'], 2)}, mưa {f(co['7441']['precipitation']['rho'], 2)}, gió {f(co['7441']['wind_speed_10m']['rho'], 2)}; trong riêng mùa Đông ρ với gió vẫn là "
         f"{f(co['7441']['within_season_rho']['Đông']['wind_speed_10m'], 2)}. Đây là tương quan, không phải nhân quả – nguồn phát thải và vận chuyển xa có thể gây nhiễu."),
        ("Làm sao bảo đảm mô hình không rò rỉ dữ liệu tương lai?",
         "Dự báo phát hành 20:00 ngày D chỉ dùng dữ liệu đến giờ bắt đầu 19:00. Rolling-origin huấn luyện lại mỗi 7 ngày chỉ trên quá khứ; assert trong vòng lặp; "
         "kiểm thử tự động thay mọi giá trị sau 20:00 bằng 10⁶ và khẳng định đặc trưng không đổi. Siêu tham số cố định trước, không tinh chỉnh trên tập kiểm định."),
        ("LightGBM có tốt hơn persistence không (Q3)?",
         f"Tại 2161292 (n = {m['n_test_days']} ngày): MAE {f(m[v]['MAE'], 2)} so với {f(m['persistence']['MAE'], 2)}; chênh {f(dd['est'], 2)} với KTC 95 % [{f(dd['ci95'][0], 2)}; {f(dd['ci95'][1], 2)}] chứa 0. "
         "Kết luận trung thực: chưa đủ bằng chứng LightGBM tốt hơn. Persistence là đường cơ sở mạnh cho chuỗi tự tương quan cao."),
        ("CQR là gì và vì sao cần?",
         f"Khoảng phân vị LightGBM gốc quá tự tin: khoảng 80 % chỉ chứa {f(m[v]['cover80_pct'])} % quan sát. Conformalized Quantile Regression (Romano và cs., 2019) dùng phần cuối tập huấn luyện để đo sai lệch "
         f"và nới khoảng, chỉ dùng quá khứ nên không rò rỉ. Kết quả {f(m[v + '_cqr']['cover80_pct'])} % / {f(m[v + '_cqr']['cover95_pct'])} %, đạt tiêu chí ±5 điểm %. Quyết định này đưa ra sau khi xem kết quả nên báo cáo trình bày cả bản gốc."),
        ("Dashboard có phải thời gian thực không? Dự báo \"ngày mai\" là ngày nào?",
         f"Không. Mọi trang có banner \"dữ liệu đến ngày …\" (2161292: {N5['data_until']['2161292']}). Ngày mục tiêu dự báo là ngày sau ngày dữ liệu cuối ({ak['q4_target']}), "
         "và dashboard ghi rõ đó không phải \"ngày mai\" theo lịch hôm nay."),
        ("Mức khuyến nghị cho nhà trường dựa trên căn cứ nào?",
         f"Là quy tắc minh hoạ dựa trên khoảng 80 % so với QCVN. Hồi cứu ở 2161292: phát hiện {f(N5['forecast_cards']['2161292']['rule_hit'])} % ngày vượt thật nhưng "
         f"{f(N5['forecast_cards']['2161292']['rule_fa'])} % cảnh báo là báo động sai. Nội dung khuyến nghị cần chuyên môn y tế xác nhận – dashboard ghi rõ điều này."),
        ("Màu sắc có đọc được khi in đen trắng và với người mù màu không?",
         "Bảng màu xây từ HSL: thứ tự mức độ mã hoá bằng độ sáng. Mô phỏng Machado (2009) qua colorspacious cho thấy ba mức ngưỡng vẫn phân biệt ở cả 5 điều kiện; "
         f"các cặp yếu ({', '.join(p.replace('~', '–') + ' ở ' + s for s, p, _ in weak)}) được bù bằng hình dạng, kiểu nét, hoa văn. Chưa thử với người mù màu thật."),
        ("Đã kiểm thử với người dùng chưa? Tiêu chí US nào chưa đạt?",
         "CHƯA kiểm thử với người dùng – đồ án không tự nhận đã khảo sát. Hai tiêu chí US1(c) (≤ 3 thao tác) và US2(d) (≤ 30 giây) ở trạng thái \"chưa kiểm chứng\"; "
         f"US1(a) mới đạt {N5['provinces_with_cams']}/34 tỉnh (thiếu Ninh Bình). Phụ lục A có kịch bản, đáp án tham chiếu và biểu mẫu để thực hiện."),
    ]
    assert len(QA) == 20
    L = ["# 20 câu hỏi có thể gặp khi bảo vệ – kèm trả lời\n",
         f"*Sinh tự động bởi `Source/build_qa.py` lúc {N5['generated_at']}; mọi con số đọc từ `Data/processed/*.json`. "
         "Trả lời ngắn gọn trước, chi tiết sau; dẫn chiếu chương/hình trong báo cáo cuối kỳ khi cần.*\n"]
    for i, (q, a) in enumerate(QA, 1):
        L += [f"## {i}. {q}\n", a + "\n"]
    (ROOT / "CAU_HOI_BAO_VE.md").write_text("\n".join(L), encoding="utf-8")
    print("-> CAU_HOI_BAO_VE.md (20 câu)")


if __name__ == "__main__":
    main()

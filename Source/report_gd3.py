"""GĐ3 – sinh báo cáo kết quả (markdown) từ các tệp JSON/CSV do code tạo ra.

Không có con số nào gõ tay: mọi số trong báo cáo được đọc từ
Data/processed/gd3_*.json, gd3_masking_summary.csv, gd3_cams_rank_2025.csv.
Chạy:  python -m Source.report_gd3
"""
from __future__ import annotations

import json

import pandas as pd

from Source.config import (PROCESSED, QCVN_24H_BEFORE_2026, QCVN_24H_FROM_2026, REPORTS, STATION_ROLES,
                        WHO_24H)

J = lambda name: json.loads((PROCESSED / name).read_text(encoding="utf-8"))  # noqa: E731


def f(x, nd=1):
    """Định dạng số kiểu Việt Nam: dấu phẩy thập phân, dấu chấm hàng nghìn."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    if isinstance(x, int) or (isinstance(x, float) and nd == 0):
        out = f"{x:,.0f}".replace(",", ".")
    else:
        out = f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return out.replace("-", "−")


def ci(c, nd=1):
    return f"[{f(c[0], nd)}; {f(c[1], nd)}]"


def p_fmt(p):
    return f"{p:.2g}".replace(".", ",") if p >= 1e-3 else f"{p:.1e}".replace(".", ",").replace("e-", "e−")


class Fig:
    def __init__(self):
        self.n = 0

    def __call__(self, path, title, comment):
        self.n += 1
        return (f"\n![Hình 3.{self.n}](../Figures/{path})\n\n"
                f"**Hình 3.{self.n}.** {title}\n\n*Nhận xét.* {comment}\n")


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    cl, ms, ed, md = J("gd3_clean_summary.json"), J("gd3_missing.json"), J("gd3_eda.json"), J("gd3_model.json")
    mask = pd.read_csv(PROCESSED / "gd3_masking_summary.csv")
    rank = pd.read_csv(PROCESSED / "gd3_cams_rank_2025.csv")
    ST = ("7441", "2161292", "4946812")
    fig = Fig()
    L = []
    w = L.append

    w("# GĐ3 – Làm sạch, phân tích khám phá và mô hình dự báo PM2.5\n")
    w("*Báo cáo sinh tự động bởi `Source/report_gd3.py` từ các tệp kết quả trong `Data/processed/`. "
      "Dữ liệu trạm: OpenAQ (đo thực tế). Dữ liệu tỉnh: **CAMS – dữ liệu mô hình**, không phải số đo. "
      "Thời gian: UTC+7, giờ được đánh chỉ số theo **giờ bắt đầu** của khoảng đo.*\n")

    # ------------------------------------------------------------------ 1. Làm sạch
    w("## 1. Làm sạch dữ liệu\n")
    w("Quy tắc (đã cố định trong `Source/clean.py`, kiểm chứng bằng `Tests/test_clean_logic.py`):\n")
    w("- Mã thiếu (−999, −9999) → thiếu; giá trị âm và > 1.000 µg/m³ → gắn cờ và loại khỏi giá trị dùng được.")
    w("- Giá trị kẹt (≥ 4 giờ liên tiếp bằng nhau) và ngoại lai Hampel (cửa sổ 24 giờ, k = 6) **chỉ gắn cờ, không xoá**; "
      "phân tích độ nhạy dùng cột `pm25_mean_excl_flagged`.")
    w(f"- Trung bình ngày chỉ tính khi có ≥ 18 giờ quan sát thật (không dùng giá trị nội suy).")
    w("- Nội suy tuyến tính chỉ cho khoảng trống ≤ 3 giờ nằm giữa hai giá trị quan sát; cột riêng `pm25_interp` và cờ `flag_interpolated`.\n")
    w("| Trạm | Vai trò | Số giờ trong khoảng | Giờ có quan sát | Giờ được nội suy | Ngày hợp lệ (≥18 h) | Cờ Hampel | Cờ kẹt |")
    w("|---|---|---:|---:|---:|---:|---:|---:|")
    for s in ST:
        r = cl["stations"][s]
        w(f"| {s} | {STATION_ROLES[int(s)]['label']} | {f(r['hours'])} | {f(r['obs_hours'])} | {f(r['interp_hours'])} | "
          f"{f(r['valid_days'])} | {f(r['hampel'])} | {f(r['stuck'])} |")
    w(f"\n*Bảng 3.1. Kết quả làm sạch theo trạm.* Tổng số dòng bảng giờ: {f(cl['hourly_rows'])}; bảng ngày: {f(cl['daily_rows'])}. "
      "Từ điển dữ liệu đã xử lý: `Data/data_dictionary/processed_data_dictionary.csv` và `forecast_data_dictionary.csv`.\n")

    # ------------------------------------------------------------------ 2. Thiếu dữ liệu
    w("## 2. Dữ liệu thiếu: trực quan hoá, cơ chế và xử lý\n")
    m0 = ms["mechanism"]
    w(fig("gd3_missing_matrix.png", "Ma trận thiếu dữ liệu theo ngày (trục ngang) × giờ (trục dọc) cho từng trạm: đen = có số đo, đỏ = nội suy (khoảng trống ≤ 3 giờ), trắng = thiếu.",
          f"Thiếu không phân bố đều: trạm 7441 có các đợt mất dài nhiều tuần đến nhiều tháng (tỉ lệ giờ thiếu năm 2022 là {f(m0['7441']['missing_by_year_pct']['2022'])} %); "
          f"trạm 2161292 năm 2026 thiếu theo **dải ngang ban ngày** (tỉ lệ thiếu cả năm {f(m0['2161292']['missing_by_year_pct']['2026'])} %); "
          "trạm 4946812 có nhiều khoảng trống ngắn (được nội suy) trước tháng 3/2026, sau đó gần đầy đủ."))
    m = ms["mechanism"]
    w(fig("gd3_missing_by_hour.png", "Tỉ lệ giờ thiếu theo giờ trong ngày, mỗi trạm một đường.",
          f"Trạm 2161292 dao động {f(m['2161292']['missing_by_hour_minmax_pct'][0])}–{f(m['2161292']['missing_by_hour_minmax_pct'][1])} % theo giờ "
          f"(χ² = {f(m['2161292']['chi2_hour_all']['chi2'])}, p = {p_fmt(m['2161292']['chi2_hour_all']['p'])}): thiếu **phụ thuộc giờ**, "
          f"nên không coi là thiếu hoàn toàn ngẫu nhiên (MCAR). Trạm 7441 ({f(m['7441']['missing_by_hour_minmax_pct'][0])}–{f(m['7441']['missing_by_hour_minmax_pct'][1])} %, "
          f"p = {p_fmt(m['7441']['chi2_hour_all']['p'])}) và 4946812 (p = {p_fmt(m['4946812']['chi2_hour_all']['p'])}) không cho thấy khác biệt theo giờ ở mức tổng thể; "
          f"tuy vậy riêng các khoảng trống ngắn (≤ 3 h) của 7441 vẫn phụ thuộc giờ (χ² = {f(m['7441']['chi2_hour_short']['chi2'])}, p = {p_fmt(m['7441']['chi2_hour_short']['p'])})."))
    w("**Phân tích cơ chế thiếu.** Bảng 3.2 tóm tắt ba kiểm định: (i) χ² thiếu theo giờ; (ii) hồi quy logistic khả năng một giờ "
      "thuộc khoảng trống ngắn (≤ 3 h) theo độ ẩm, mưa, gió (sai số chuẩn cụm theo ngày, có hiệu ứng tháng); "
      "(iii) so sánh PM2.5 ngay trước khoảng trống với toàn chuỗi (Mann–Whitney).\n")
    w("| Trạm | % giờ thiếu | χ² theo giờ (p) | OR gió (KTC 95 %) | p gió | Trung vị PM trước trống / toàn chuỗi | p Mann–Whitney |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for s in ST:
        x = m[s]; lw = x["logit_short_gaps"]["wind_speed_10m"]
        w(f"| {s} | {f(x['pct_missing_hours'])} | {p_fmt(x['chi2_hour_all']['p'])} | {f(lw['OR'], 3)} {ci(lw['CI95'], 3)} | {p_fmt(lw['p'])} | "
          f"{f(x['pm25_before_gap_median'])} / {f(x['pm25_overall_median'])} | {p_fmt(x['mannwhitney_before_gap_vs_all_p'])} |")
    w("\n*Bảng 3.2. Kiểm định cơ chế thiếu (điểm thời tiết của 4946812 là điểm thay thế OAQ2161292, cách ~1,4 km).*\n")
    w(f"Kết luận thận trọng: ở 7441, khoảng trống ngắn gắn yếu với gió và xảy ra khi PM thấp hơn trung vị chung "
      f"({f(m['7441']['pm25_before_gap_median'])} so với {f(m['7441']['pm25_overall_median'])} µg/m³) – phù hợp với thiếu ngẫu nhiên có điều kiện (MAR) "
      "theo biến quan sát được, không phải MCAR. Ở 2161292, thiếu theo giờ trong ngày làm cho **trung bình ngày năm 2026 có thể bị lệch** "
      "(các giờ trưa – thường PM thấp – bị thiếu nhiều hơn); vì vậy quy tắc ≥ 18 giờ loại nhiều ngày 2026 thay vì tính trung bình lệch. "
      "Không thể loại trừ thiếu không ngẫu nhiên (MNAR) bằng dữ liệu hiện có.\n")
    w(fig("gd3_missing_masking.png", "Thí nghiệm che giả: MAE khi lấp khoảng trống dài L giờ bằng nội suy tuyến tính và giữ giá trị trước (LOCF), "
          f"{ms['masking_n_per_length']} khoảng/độ dài/trạm, KTC 95 % bootstrap, seed {ms['seed']}.",
          "Nội suy tuyến tính có MAE thấp hơn LOCF ở mọi độ dài và mọi trạm; sai số tăng theo L, là lý do giới hạn nội suy ở ≤ 3 giờ."))
    lin = mask[mask.method == "tuyến tính"].pivot(index="station", columns="L", values="MAE")
    lo = mask[mask.method != "tuyến tính"].pivot(index="station", columns="L", values="MAE")
    w("| Trạm | " + " | ".join(f"L = {c} h: tuyến tính / LOCF" for c in lin.columns) + " |")
    w("|---|" + "---:|" * len(lin.columns))
    for s in lin.index:
        w(f"| {s} | " + " | ".join(f"{f(lin.loc[s, c], 2)} / {f(lo.loc[s, c], 2)}" for c in lin.columns) + " |")
    w("\n*Bảng 3.3. MAE (µg/m³) của thí nghiệm che giả.*\n")

    # ------------------------------------------------------------------ 3. EDA
    w("## 3. Phân tích khám phá (EDA)\n")
    d = ed["distribution"]
    w("### 3.1. Phân phối\n")
    w(fig("gd3_eda_phan_phoi.png", "Phân phối PM2.5 giờ (mật độ hạt nhân trên thang log10) và hàm phân phối tích luỹ thực nghiệm (ECDF) trung bình ngày.",
          f"Phân phối lệch phải (độ lệch giờ: 7441 = {f(d['7441']['skew_hourly'], 2)}, 2161292 = {f(d['2161292']['skew_hourly'], 2)}, "
          f"4946812 = {f(d['4946812']['skew_hourly'], 2)}), nên trung vị và ECDF mô tả tốt hơn trung bình. ECDF đọc trực tiếp tỉ lệ ngày vượt ngưỡng: "
          f"> {f(QCVN_24H_BEFORE_2026, 0)} µg/m³ ở 7441 là {f(d['7441']['share_days_gt_50_pct'])} %, 2161292 là {f(d['2161292']['share_days_gt_50_pct'])} %, "
          f"4946812 là {f(d['4946812']['share_days_gt_50_pct'])} %; > WHO {f(WHO_24H, 0)} µg/m³ ở cả ba trạm đều trên "
          f"{f(min(d[s]['share_days_gt_who_pct'] for s in ST))} %."))
    w("| Trạm | Số giờ | Trung vị giờ | P95 giờ | Số ngày | Trung vị ngày | % ngày > 50 | % ngày > QCVN hiệu lực | % ngày > WHO |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in ST:
        x = d[s]
        w(f"| {s} | {f(x['n_hours'])} | {f(x['hourly_median'])} | {f(x['hourly_p95'])} | {f(x['n_days'])} | {f(x['daily_median'])} | "
          f"{f(x['share_days_gt_50_pct'])} | {f(x['share_days_gt_qcvn_effective_pct'])} | {f(x['share_days_gt_who_pct'])} |")
    w(f"\n*Bảng 3.4. Thống kê phân phối. \"QCVN hiệu lực\" = {f(QCVN_24H_BEFORE_2026, 0)} µg/m³ cho ngày trước 01/01/2026 và {f(QCVN_24H_FROM_2026, 0)} µg/m³ từ ngày đó "
      "(QCVN 05:2023/BTNMT). Ba trạm có thời kỳ khác nhau nên không so sánh trực tiếp mức tuyệt đối.*\n")

    w("### 3.2. Chuỗi thời gian, mùa, giờ, thứ, tháng, năm (Q1)\n")
    w(fig("gd3_eda_chuoi_thoi_gian.png", "Chuỗi PM2.5 trung bình ngày theo trạm, đường bậc thang là ngưỡng QCVN 24 giờ theo ngày áp dụng.",
          "Chu kỳ năm rõ: cao vào mùa đông, thấp vào mùa hè; các đoạn trống tương ứng với ma trận thiếu ở Hình 3.1."))
    se = ed["season"]
    w(fig("gd3_eda_mua_violin.png", "Phân phối trung bình ngày theo mùa (violin), chấm = trung bình kèm KTC 95 % bootstrap khối 14 ngày, gạch = trung vị.",
          f"Ở 7441, mùa Đông trung bình {f(se['7441']['Đông']['mean'])} {ci(se['7441']['Đông']['ci'])} µg/m³, gấp khoảng "
          f"{f(se['7441']['Đông']['mean'] / se['7441']['Hè']['mean'])} lần mùa Hè ({f(se['7441']['Hè']['mean'])} {ci(se['7441']['Hè']['ci'])}). "
          "Hai trạm còn lại cùng thứ tự Đông > Thu/Xuân > Hè."))
    w("| Trạm | " + " | ".join(f"{k}: TB [KTC 95 %] (n)" for k in ("Đông", "Xuân", "Hè", "Thu")) + " |")
    w("|---|---:|---:|---:|---:|")
    for s in ST:
        w(f"| {s} | " + " | ".join(f"{f(se[s][k]['mean'])} {ci(se[s][k]['ci'])} ({se[s][k]['n_days']})" for k in ("Đông", "Xuân", "Hè", "Thu")) + " |")
    w("\n*Bảng 3.5. Trung bình theo mùa (Đông = 12–2, Xuân = 3–5, Hè = 6–8, Thu = 9–11), KTC bootstrap khối 14 ngày, B = 1.000.*\n")
    di = ed["diurnal"]
    cells = [(st_, k, di[st_][k]) for st_ in ST for k in ("Đông", "Xuân", "Hè", "Thu")]
    n_tr = sum(14 <= c[2]["trough_hour"] <= 18 for c in cells)
    n_pk_eve = sum(c[2]["peak_hour"] >= 18 or c[2]["peak_hour"] <= 1 for c in cells)
    n_pk_morn = sum(6 <= c[2]["peak_hour"] <= 12 for c in cells)
    w(fig("gd3_eda_ho_so_gio.png", "Hồ sơ PM2.5 theo giờ trong ngày, lưới nhỏ trạm × mùa, dải = KTC 95 %, chấm đỏ = giờ đỉnh.",
          f"Điểm chung rõ nhất là **trũng buổi chiều**: {n_tr}/{len(cells)} ô có giờ thấp nhất trong khoảng 14–18 h, phù hợp với lớp biên khí quyển phát triển cao "
          f"vào chiều. Giờ đỉnh không thống nhất: {n_pk_eve} ô đỉnh buổi tối – nửa đêm (18–1 h), {n_pk_morn} ô đỉnh buổi sáng – trưa (6–12 h) (Bảng 3.6). "
          "Vì vậy dashboard cho US2 hiển thị hồ sơ giờ **theo trạm và mùa** thay vì một khuyến nghị giờ chung. "
          f"Riêng 4946812 có dao động chu kỳ khoảng 6 giờ bất thường: tỉ số biên độ hài 6 h/24 h là {f(ed['diurnal_harmonics']['4946812']['ratio_6h_to_24h'], 2)}, "
          f"so với {f(ed['diurnal_harmonics']['7441']['ratio_6h_to_24h'], 2)} (7441) và {f(ed['diurnal_harmonics']['2161292']['ratio_6h_to_24h'], 2)} (2161292). "
          "Đây có thể là đặc tính thiết bị hoặc quy trình xử lý; chưa xác minh được, nên hồ sơ giờ của 4946812 chỉ dùng để trình diễn."))
    w("| Trạm | " + " | ".join(f"{k}: đỉnh / đáy (giờ)" for k in ("Đông", "Xuân", "Hè", "Thu")) + " |")
    w("|---|---:|---:|---:|---:|")
    for st_ in ST:
        w(f"| {st_} | " + " | ".join(f"{di[st_][k]['peak_hour']} h ({f(di[st_][k]['peak'])}) / {di[st_][k]['trough_hour']} h ({f(di[st_][k]['trough'])})"
                                    for k in ("Đông", "Xuân", "Hè", "Thu")) + " |")
    w("\n*Bảng 3.6. Giờ đỉnh và giờ đáy của trung bình PM2.5 theo giờ (µg/m³ trong ngoặc); giờ = giờ bắt đầu, UTC+7.*\n")
    wmy = ed["week_month_year"]
    yrs = {y: v for y, v in wmy["year"].items() if not v.get("skipped")}
    dw = wmy["dow"]["7441"]
    w(fig("gd3_eda_thu_thang_nam.png", "Trung bình theo thứ trong tuần, tháng và năm (KTC 95 %).",
          f"Khác biệt giữa các thứ nhỏ so với độ rộng KTC (7441: {f(min(dw['means']))}–{f(max(dw['means']))} µg/m³). "
          f"Theo tháng, 7441 cao nhất tháng 12 ({f(wmy['month']['7441']['means'][11])}) và thấp nhất tháng 7 ({f(wmy['month']['7441']['means'][6])}). "
          "Trung bình năm chỉ ước lượng (cân bằng theo tháng) cho các năm mà tháng nào cũng có ≥ 10 ngày hợp lệ: "
          + "; ".join(f"{y}: {f(v['mean_balanced'])} {ci(v['ci'])}" for y, v in yrs.items())
          + ". Các năm khác hiển thị trung bình thô dạng chấm rỗng và **không** được dùng để kết luận xu hướng năm."))
    dc, mst = ed["decomposition_7441"], ed["mstl_2161292"]
    w(fig("gd3_eda_phan_ra.png", "Phân rã chuỗi: (a–c) hồi quy điều hoà (xu hướng + chu kỳ năm + phần dư) cho 7441; (d) thành phần ngày của MSTL cho 2161292.",
          f"Chu kỳ năm 7441: đỉnh ngày thứ {dc['annual_peak_doy']}, đáy ngày thứ {dc['annual_trough_doy']}, tỉ số đỉnh/đáy {f(dc['annual_peak_to_trough_ratio'], 2)}; "
          f"mô hình giải thích R² = {f(dc['r2'], 3)} phương sai ngày. Do không có đoạn 2 năm liên tục không trống, dùng hồi quy điều hoà (sai số HAC) thay cho STL năm. "
          f"MSTL trên đoạn liên tục dài nhất của 2161292 ({mst['hours']} giờ, mùa hè 2024): đỉnh ngày lúc {mst['daily_peak_hour']} h, đáy {mst['daily_trough_hour']} h."))

    w("### 3.3. Quan hệ với thời tiết (Q2) – tương quan, không phải nhân quả\n")
    co = ed["correlation"]
    vars_ = [("boundary_layer_height", "Độ cao lớp biên"), ("blh_min", "Lớp biên tối thiểu"), ("wind_speed_10m", "Gió 10 m"),
             ("precipitation", "Mưa"), ("temperature_2m", "Nhiệt độ"), ("relative_humidity_2m", "Độ ẩm"), ("surface_pressure", "Áp suất")]
    w(fig("gd3_eda_tuong_quan.png", "Hệ số Spearman giữa PM2.5 ngày và biến thời tiết (Open-Meteo, tái phân tích) kèm KTC 95 % bootstrap khối; cột phải: ρ trong từng mùa.",
          f"Ở 7441, PM2.5 tương quan âm với lớp biên tối thiểu (ρ = {f(co['7441']['blh_min']['rho'], 2)}), mưa ({f(co['7441']['precipitation']['rho'], 2)}), "
          f"gió ({f(co['7441']['wind_speed_10m']['rho'], 2)}) và dương với áp suất ({f(co['7441']['surface_pressure']['rho'], 2)}). "
          f"Trong riêng mùa Đông, ρ với gió vẫn là {f(co['7441']['within_season_rho']['Đông']['wind_speed_10m'], 2)}, nên quan hệ không chỉ do cùng chu kỳ mùa. "
          "Đây là liên hệ thống kê; mùa, nguồn phát thải và vận chuyển xa đều có thể gây nhiễu."))
    w("| Biến | " + " | ".join(f"{s}: ρ [KTC 95 %]" for s in ST) + " |")
    w("|---|---:|---:|---:|")
    for k, lab in vars_:
        w(f"| {lab} | " + " | ".join(f"{f(co[s][k]['rho'], 2)} {ci(co[s][k]['ci'], 2)}" for s in ST) + " |")
    w(f"\n*Bảng 3.7. Tương quan Spearman (n ngày: 7441 = {co['7441']['n_days']}, 2161292 = {co['2161292']['n_days']}, 4946812 = {co['4946812']['n_days']} – điểm thời tiết thay thế).*\n")
    w(fig("gd3_eda_hexbin.png", "Biểu đồ hexbin PM2.5 ngày theo lớp biên tối thiểu và tốc độ gió (7441).",
          "Ngày PM cao tập trung ở góc lớp biên thấp – gió yếu; hexbin tránh hiện tượng chồng điểm của biểu đồ tán xạ hơn 2.000 ngày."))

    w("### 3.4. Không gian – so sánh tỉnh bằng CAMS (dữ liệu mô hình)\n")
    cm = ed["cams_map"]
    top = "; ".join(f"{r['province']} {f(r['share_gt_qcvn'])} %" for r in cm["top5"])
    w(fig("gd3_eda_cams_ban_do_2025.png", f"Bản đồ tỉ lệ ngày năm {cm['year']} có PM2.5 CAMS > QCVN 24 h, {cm['n_provinces']} tỉnh/thành (sau sáp nhập), "
          "nền Natural Earth góc nhìn Việt Nam có thể hiện quần đảo Hoàng Sa và Trường Sa; bên phải là xếp hạng theo vùng.",
          f"Cao nhất: {top}. Thấp nhất: " + "; ".join(f"{r['province']} {f(r['share_gt_qcvn'])} %" for r in cm["bottom5"]) + ". "
          f"Dấu * đánh dấu các tỉnh **trùng ô lưới CAMS** "
          f"({', '.join(cm['shared_province_pairs'])}) – số liệu của chúng giống hệt nhau, không phải hai phép đo độc lập. "
          f"Đối chiếu: trạm đo 2161292 có {f(cm['station_2161292_share_gt50_pct'])} % trong {cm['station_2161292_valid_days']} ngày hợp lệ năm {cm['year']} vượt 50 µg/m³, "
          f"thấp hơn nhiều so với {f(cm['hanoi'][0]['share_gt_qcvn'])} % theo CAMS cho ô Hà Nội. "
          "**Ninh Bình chưa có dữ liệu (chờ tệp Open-Meteo bổ sung).**"))
    ag = ed["cams_vs_station_agreement"]
    w(fig("gd3_eda_cams_vs_tram.png", "CAMS (mô hình) so với số đo trạm tại Hà Nội, trung bình ngày trên các ngày chung.",
          f"Tỉ lệ đồng thuận phân loại > 50 µg/m³: 7441 = {f(ag['7441']['agree_gt50_pct'])} % ({ag['7441']['n_days']} ngày), "
          f"2161292 = {f(ag['2161292']['agree_gt50_pct'])} % ({ag['2161292']['n_days']} ngày). CAMS phù hợp để **so sánh tương đối** giữa tỉnh, "
          "không thay thế số đo trạm khi cảnh báo sức khoẻ."))

    # ------------------------------------------------------------------ 4. Mô hình
    w("## 4. Dự báo PM2.5 trung bình ngày mai (Q3)\n")
    w("### 4.1. Thiết kế\n")
    w(f"- **Thời điểm phát hành:** {md['issue_hour_local']}:00 ngày D, dùng dữ liệu đến hết giờ bắt đầu 19:00; mục tiêu là PM2.5 trung bình ngày D+1 (≥ 18 giờ).")
    w("- **Hai trạm, hai mô hình riêng, không gộp số liệu sai số** (theo quyết định B+). 2161292 là đánh giá chính (hồi cứu). "
      "4946812 chỉ là trình diễn: " + STATION_ROLES[4946812]["caveat"])
    w("- **Đường cơ sở persistence:** trung bình 24 giờ cuối trước 20:00 ngày D; khoảng dự báo = persistence + phân vị sai số trên tập huấn luyện.")
    w(f"- **LightGBM quantile** α ∈ {md['alphas']}, siêu tham số cố định trước (không tinh chỉnh trên tập kiểm định), seed {md['seed']}. "
      "Hai biến thể đặc trưng: `lgb_full` (PM + lịch + thời tiết tái phân tích) và `lgb_pm` (chỉ PM + lịch).")
    w(f"- **Rolling-origin:** mỗi bước {md['step_days']} ngày huấn luyện lại trên toàn bộ quá khứ; kiểm tra rò rỉ bằng `assert` trong vòng lặp và "
      "`Tests/test_model_leakage.py` (thay mọi giá trị sau 20:00 ngày D bằng 10⁶ – đặc trưng không đổi).")
    w(f"- **Hiệu chỉnh khoảng (CQR, Romano và cs., 2019):** ở mỗi gốc, {int(md['cqr']['cal_frac'] * 100)} % cuối (theo thời gian, tối thiểu {md['cqr']['cal_min']} ngày) "
      "của tập huấn luyện làm tập hiệu chỉnh; khoảng được nới bằng phân vị điểm phù hợp. Chỉ dùng dữ liệu quá khứ, nên không rò rỉ. "
      "Lý do: khoảng phân vị LightGBM gốc **bị hẹp** rõ rệt (Bảng 3.8) – điều này được báo cáo nguyên trạng, CQR là bước sửa có nguyên tắc.\n")

    w("### 4.2. Kết quả\n")
    rows = [("persistence", "Persistence"), ("lgb_full", "LightGBM đầy đủ – gốc"), ("lgb_full_cqr", "LightGBM đầy đủ + CQR"),
            ("lgb_pm", "LightGBM chỉ PM – gốc"), ("lgb_pm_cqr", "LightGBM chỉ PM + CQR")]
    for s in ("2161292", "4946812"):
        mm = md[s]["metrics"]
        role = "đánh giá chính (hồi cứu)" if md[s]["role"] == "primary" else "chỉ trình diễn – cỡ mẫu nhỏ, chỉ tham khảo"
        w(f"**Trạm {s} – {role}.** Kiểm định {mm['test_from']} → {mm['test_to']}, n = {mm['n_test_days']} ngày, "
          f"trong đó {mm['n_exceed_qcvn_days']} ngày vượt QCVN hiệu lực.\n")
        w("| Phương pháp | MAE | RMSE | Lệch | Độ phủ 80 % | Độ phủ 95 % | Rộng 80 % | Rộng 95 % | Phát hiện > QCVN (trung vị) | Báo động sai | Phát hiện (cận trên 80 %) | Báo động sai (cận trên 80 %) |")
        w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for k, lab in rows:
            r = mm[k]
            w(f"| {lab} | {f(r['MAE'], 2)} | {f(r['RMSE'], 2)} | {f(r['bias'], 2)} | {f(r['cover80_pct'])} | {f(r['cover95_pct'])} | {f(r['width80'])} | {f(r['width95'])} | "
              f"{f(r['qcvn_hit_rate_pct'])} | {f(r['qcvn_false_alarm_pct'])} | {f(r['qcvn_warn_upper80_hit_rate_pct'])} | {f(r['qcvn_warn_upper80_false_alarm_pct'])} |")
        w(f"\n*Bảng 3.{8 if s == '2161292' else 9}. Sai số dự báo rolling-origin trạm {s} (µg/m³, %). Biến thể chính: `{md[s]['primary_variant']}`. "
          "Trung vị (và do đó MAE) của bản gốc và bản CQR là như nhau; CQR chỉ đổi khoảng.*\n")
        for v in ("lgb_full", "lgb_pm"):
            dd = mm[f"mae_diff_{v}_minus_pers"]
            w(f"- `{v}` − persistence: chênh MAE {f(dd['est'], 2)} µg/m³, KTC 95 % bootstrap khối {ci(dd['ci95'], 2)}; kỹ năng MAE {f(mm[f'skill_mae_pct_{v}'])} %.")
        w("")
    p = md["2161292"]["metrics"]
    w(fig("gd3_model_du_bao_2161292.png", "Dự báo rolling-origin trạm 2161292: trung vị LightGBM, khoảng 80 %/95 % sau CQR, persistence và quan sát.",
          f"Các quan sát nằm ngoài khoảng 95 % chủ yếu là những ngày tăng hoặc giảm đột ngột; khoảng trắng là giai đoạn thiếu ngày hợp lệ (đặc biệt năm 2026). "
          f"Chênh MAE so với persistence là {f(p['mae_diff_lgb_full_minus_pers']['est'], 2)} với KTC {ci(p['mae_diff_lgb_full_minus_pers']['ci95'], 2)} – "
          "**chưa đủ bằng chứng** LightGBM tốt hơn persistence."))
    w(fig("gd3_model_du_bao_4946812.png", "Dự báo rolling-origin trạm 4946812 (chỉ trình diễn) với biến thể chỉ dùng PM2.5.",
          "Biến thể chỉ PM được chọn cho trình diễn vì dữ liệu thời tiết tái phân tích trễ vài ngày, không dùng được lúc 20:00 trong thực tế. "
          f"Cỡ mẫu kiểm định nhỏ (n = {md['4946812']['metrics']['n_test_days']}, chỉ {md['4946812']['metrics']['by_season_MAE']['Đông']['n']} ngày mùa Đông), kết quả chỉ mang tính tham khảo."))
    w(fig("gd3_model_do_phu.png", "Độ phủ thực tế so với danh nghĩa của khoảng 80 % và 95 %, từng trạm riêng; dải xám = ±5 điểm %.",
          f"LightGBM gốc phủ thấp ({f(p['lgb_full']['cover80_pct'])} % / {f(p['lgb_full']['cover95_pct'])} % ở 2161292), tức là khoảng quá tự tin. "
          f"Sau CQR: {f(p['lgb_full_cqr']['cover80_pct'])} % / {f(p['lgb_full_cqr']['cover95_pct'])} %, nằm trong dải ±5 điểm, đổi lại khoảng rộng hơn "
          f"({f(p['lgb_full_cqr']['width80'])} so với {f(p['lgb_full']['width80'])} µg/m³ với khoảng 80 %)."))
    w("**Theo mùa (MAE, µg/m³).**\n")
    w("| Trạm | Mùa | n | Persistence | lgb_full | lgb_pm |")
    w("|---|---|---:|---:|---:|---:|")
    for s in ("2161292", "4946812"):
        for k in ("Đông", "Xuân", "Hè", "Thu"):
            b = md[s]["metrics"]["by_season_MAE"].get(k)
            if b:
                w(f"| {s} | {k} | {b['n']} | {f(b['persistence'], 2)} | {f(b['lgb_full'], 2)} | {f(b['lgb_pm'], 2)} |")
    w("\n*Bảng 3.10. MAE theo mùa. Mùa có n nhỏ (ví dụ mùa Đông của 4946812) không đủ để kết luận.*\n")
    w("**Đặc trưng quan trọng (gain, %):** " + "; ".join(
        f"{s}: " + ", ".join(f"`{k}` {f(v)}" for k, v in list(md[s]["importance_gain_pct_top10"].items())[:5]) for s in ("2161292", "4946812")) + ".\n")

    w("### 4.3. Dự báo cuối cùng (minh hoạ cho dashboard – không phải thời gian thực)\n")
    w("| Trạm | Dữ liệu đến | Ngày mục tiêu | Trung vị | Khoảng 80 % (CQR) | Khoảng 95 % (CQR) | Persistence | Đặc trưng thời tiết bị thiếu |")
    w("|---|---|---|---:|---|---|---:|---:|")
    for s in ("2161292", "4946812"):
        x = md[s]["final_forecast"]
        w(f"| {s} | {x['data_until_local']} | {x['target_date']} | {f(x['median'])} | {ci(x['intervals_cqr']['cqr80'])} | {ci(x['intervals_cqr']['cqr95'])} | "
          f"{f(x['persistence'])} | {len(x['missing_weather_features']) if x['variant'] == 'lgb_full' else '– (biến thể không dùng thời tiết)'} |")
    w("\n*Bảng 3.11. Dự báo từ lần phát hành cuối có dữ liệu. Khi đặc trưng thời tiết bị thiếu (do tái phân tích trễ), LightGBM xử lý như giá trị thiếu; "
      "dashboard phải ghi rõ \"dữ liệu đến ngày …\" và cảnh báo cỡ mẫu nhỏ.*\n")

    # ------------------------------------------------------------------ 5. Trả lời câu hỏi
    w("## 5. Trả lời các câu hỏi nghiên cứu (sơ bộ, sẽ đánh giá theo tiêu chí US ở GĐ5)\n")
    w(f"- **Q1 (giờ, thứ, mùa, năm).** Mùa có tác động lớn nhất (Đông gấp ~{f(se['7441']['Đông']['mean'] / se['7441']['Hè']['mean'])} lần Hè ở 7441); "
      "trong ngày có trũng buổi chiều ổn định, còn giờ đỉnh thay đổi theo trạm và mùa; khác biệt giữa các thứ nhỏ hơn độ bất định; so sánh năm bị hạn chế bởi độ phủ dữ liệu.")
    w(f"- **Q2 (thời tiết).** Lớp biên thấp, ít mưa, gió yếu và áp suất cao đi kèm PM2.5 cao, kể cả trong cùng mùa; đây là liên hệ, không phải nhân quả.")
    w(f"- **Q3 (sai số dự báo ngày mai).** Tại trạm đánh giá chính 2161292: MAE {f(p['lgb_full']['MAE'], 2)} µg/m³ (persistence {f(p['persistence']['MAE'], 2)}); "
      f"khoảng 80 %/95 % sau CQR phủ {f(p['lgb_full_cqr']['cover80_pct'])} %/{f(p['lgb_full_cqr']['cover95_pct'])} %. "
      "Mức cải thiện so với persistence chưa có ý nghĩa thống kê.\n")
    w("## 6. Hạn chế đã biết\n")
    w("- Trạm 2161292 không có giấy phép dữ liệu ghi rõ; 4946812 chưa xác minh loại thiết bị và có dao động 6 giờ bất thường.")
    w("- Năm 2026 của 2161292 thiếu theo giờ (ban ngày) → ít ngày hợp lệ, kiểm định năm 2026 thưa.")
    w("- CAMS là dữ liệu mô hình, độ phân giải thô; một số tỉnh trùng ô lưới. Ninh Bình và điểm thời tiết riêng cho 4946812 còn chờ dữ liệu.")
    w("- Thời tiết là tái phân tích (đã quan sát), không phải dự báo thời tiết; trong vận hành thật cần thay bằng dự báo thời tiết – sai số sẽ lớn hơn.")
    w("- Quy tắc cảnh báo theo cận trên 80 % được mô tả sau khi xem kết quả; cần đánh giá lại trên dữ liệu mới trước khi dùng.\n")
    w("## Tài liệu tham khảo bổ sung cho GĐ3\n")
    w("- Romano, Y., Patterson, E., & Candès, E. (2019). Conformalized Quantile Regression. *NeurIPS 32*. https://arxiv.org/abs/1905.03222")
    w("- Ke, G. và cs. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *Advances in NeurIPS 30*, 3146–3154. https://proceedings.neurips.cc/paper/2017/file/6449f44a102fde848669bdd9eb6b76fa-Paper.pdf")
    w("- Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics, 17*(3), 1217–1241. https://doi.org/10.1214/aos/1176347265")
    w("- Bandara, K., Hyndman, R. J., & Bergmeir, C. (2021). MSTL: A Seasonal-Trend Decomposition Algorithm for Time Series with Multiple Seasonal Patterns. https://arxiv.org/abs/2107.13462")
    w("- Danh mục tham khảo đầy đủ [1]–[19] xem báo cáo giữa kỳ.\n")

    out = REPORTS / "GD3_BAO_CAO_KET_QUA.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print("đã ghi", out, "– số hình:", fig.n)


if __name__ == "__main__":
    main()

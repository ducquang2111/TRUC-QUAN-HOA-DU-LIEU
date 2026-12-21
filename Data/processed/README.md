# Data/processed – dữ liệu và kết quả phân tích

Gồm 29 tệp gốc trong snapshot: 8 Parquet, 14 JSON, 5 CSV, 1 GeoJSON và 1 XML. Không tính README này. Các thông số dưới đây lấy từ README_DATA và JSON kết quả. Không có checkpoint mô hình LightGBM riêng trong thư mục; mô hình được gọi huấn luyện lại trong `Source/model.py`.

## Parquet

| Tệp | Dòng | Cột | Mô tả |
|---|---:|---:|---|
| [pm25_hourly.parquet](pm25_hourly.parquet) | 111.387 | 18 | PM2.5 giờ 3 trạm; cờ chất lượng, nội suy riêng, UTC+7 |
| [pm25_daily.parquet](pm25_daily.parquet) | 4.644 | 20 | Trung bình ngày từ giờ quan sát, n_hours, valid, ngưỡng, mùa và vai trò |
| [weather_hourly.parquet](weather_hourly.parquet) | 1.371.840 | 18 | Thời tiết theo giờ, point_id, metadata |
| [weather_daily.parquet](weather_daily.parquet) | 57.125 | 15 | Thống kê thời tiết ngày, vector gió, blh_min |
| [cams_hourly.parquet](cams_hourly.parquet) | 1.339.800 | 13 | PM2.5/PM10 theo giờ từ mô hình CAMS, ô lưới |
| [cams_daily.parquet](cams_daily.parquet) | 55.685 | 22 | Mô hình CAMS vào ngày đủ giờ, tỉnh/vùng và mức vượt |
| [forecast_rolling_2161292.parquet](forecast_rolling_2161292.parquet) | 439 | 28 | Rolling-origin trạm chính hồi cứu |
| [forecast_rolling_4946812.parquet](forecast_rolling_4946812.parquet) | 233 | 28 | Rolling-origin trạm trình diễn |

## JSON/CSV/GeoJSON/XML – danh mục đầy đủ

| Giai đoạn | Tệp | Vai trò |
|---|---|---|
| GĐ1 | [gd1_quality_summary.json](gd1_quality_summary.json) | Chất lượng trạm và dữ liệu thời tiết/CAMS, n_raw_rows_total |
| GĐ1 | [GD1_sang_loc_tram_2161306_4946812.json](GD1_sang_loc_tram_2161306_4946812.json) | Sàng lọc hai trạm bổ sung theo tiêu chí |
| GĐ1 | [gd1_grid_cells_cams.csv](gd1_grid_cells_cams.csv) | Điểm và nhóm ô lưới CAMS |
| GĐ1 | [gd1_grid_cells_weather.csv](gd1_grid_cells_weather.csv) | Điểm và nhóm ô lưới thời tiết |
| GĐ1 | [gd1_cams_vs_station.csv](gd1_cams_vs_station.csv) | So sánh CAMS với đo thực tế theo ngày chung |
| GĐ2 | [gd2_numbers.json](gd2_numbers.json) | Tổng hợp thống kê cho báo cáo và slide giữa kỳ |
| GĐ3 | [basemap_vn_region.geojson](basemap_vn_region.geojson) | Bản đồ vùng đã xử lý cho trực quan |
| GĐ3 | [gd3_clean_summary.json](gd3_clean_summary.json) | Số dòng, thiếu, nội suy, ngày hợp lệ và cờ chất lượng |
| GĐ3 | [gd3_missing.json](gd3_missing.json) | Cơ chế thiếu, thí nghiệm che giả và sai số |
| GĐ3 | [gd3_masking_summary.csv](gd3_masking_summary.csv) | Bảng đánh giá từng phương pháp lấp theo trạm và độ dài gap |
| GĐ3 | [gd3_eda.json](gd3_eda.json) | Phân phối, mùa, giờ, phân rã, tương quan, CAMS |
| GĐ3 | [gd3_cams_rank_2025.csv](gd3_cams_rank_2025.csv) | Xếp hạng điểm mô hình năm 2025 |
| GĐ3 | [gd3_model.json](gd3_model.json) | Tham số, variant, sai số, độ phủ, dự báo cuối theo từng trạm |
| GĐ4 | [gd4_accessibility.json](gd4_accessibility.json) | Màu, ΔE, L* grayscale, phương pháp mô phỏng |
| GĐ5 | [gd5_integrity_before.json](gd5_integrity_before.json) | Kiểm tra raw trước pipeline trong lần chạy được ghi nhận |
| GĐ5 | [gd5_integrity.json](gd5_integrity.json) | Kiểm tra raw sau pipeline |
| GĐ5 | [gd5_numbers.json](gd5_numbers.json) | Tổng hợp nguồn số liệu cuối kỳ, User Story, sensitivity và kiểm thử |
| GĐ5 | [gd5_requirements.json](gd5_requirements.json) | 47 yêu cầu; 45 đạt, 2 đạt một phần trong lần chạy được ghi nhận |
| GĐ5 | [gd5_docx_refs.json](gd5_docx_refs.json) | Tham chiếu hình/bảng DOCX |
| GĐ5 | [gd5_latex.json](gd5_latex.json) | Thông tin sinh báo cáo/slide LaTeX |
| GĐ5 | [pytest_report.xml](pytest_report.xml) | JUnit lưu 18 kiểm thử đạt, không failure/error |

Mọi ngày/ngưỡng, cờ và thang đo xem [data dictionary](../data_dictionary/README.md). Kết quả forecast và yêu cầu là snapshot lịch sử, không phải lần huấn luyện mới; mã tái lập xem [Source](../../Source/README.md).

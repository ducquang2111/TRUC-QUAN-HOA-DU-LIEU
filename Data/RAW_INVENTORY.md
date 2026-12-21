# Kiểm kê Data/raw – không ghi README vào thư mục raw

Kiểm tra ngày 21/12/2026: tất cả 5.104 tệp raw khớp SHA-256 tham chiếu. Giữ chú giải ở đây để không làm thay đổi tập raw đã băm.

## OpenAQ

```text
raw/openaq/
├── manifest_2161292.csv
├── manifest_2161306.csv
├── manifest_4946812.csv
├── manifest_7441.csv
└── locationid=<id>/year=<yyyy>/month=<mm>/location-<id>-<yyyymmdd>.csv.gz
```

| Nhánh | Số CSV.gz | Số dòng mọi chất | Vai trò |
|---|---:|---:|---|
| locationid=7441 | 2.578 | 59.387 | Mô tả lịch sử |
| locationid=2161292 | 899 | 77.650 | Đánh giá hồi cứu (17.533 bản ghi PM2.5 theo README_DATA) |
| locationid=4946812 | 518 | 670.059 | Demo (127.756 bản ghi PM2.5 theo README_DATA) |
| locationid=2161306 | 703 | 44.362 | Bị loại |
| Tổng | 4.698 | 851.458 | Chưa lọc chất |

Các nhánh có cấu trúc năm/tháng/CSV gzip từng ngày. Mỗi manifest có khoá S3, kích cỡ, ETag, ngày sửa, SHA-256 và thời điểm tải. Cột gốc: location_id, sensors_id, location, datetime, lat, lon, parameter, units, value. PM2.5 là một trong các parameter. Đọc thời gian theo offset, xử lý mã thiếu −999/−9999; không ghi đè tệp gốc.

## Open-Meteo

| Nhánh | Tệp | Nội dung |
|---|---:|---|
| [openmeteo/geocoding/](raw/openmeteo/geocoding/) | 35 | 34 phản hồi JSON gzip và points.csv (35 điểm dùng thực tế), ánh xạ point_id/tỉnh/vùng/toạ độ |
| [openmeteo/weather/](raw/openmeteo/weather/) | 179 | JSON gzip theo điểm–năm, 1.371.840 giờ, nhiệt độ, RH, dew point, mưa, áp suất, gió, mây, bức xạ, lớp biên |
| [openmeteo/cams/](raw/openmeteo/cams/) | 175 | JSON gzip theo điểm–năm, 1.339.800 giờ, pm2_5, pm10 mô hình; độ phân giải CAMS global thô |

Mỗi tệp phản hồi có `hourly` và metadata/tham số yêu cầu khi phù hợp; dữ liệu giờ UTC. Các điểm tỉnh có thể trùng ô lưới, và số liệu CAMS không đại diện số đo tại địa phương.

## Bản đồ nền và cách ly

| Nhánh | Tệp | Nội dung |
|---|---:|---|
| [basemap/](raw/basemap/) | 2 | GeoJSON Natural Earth và manifest.csv |
| [_quarantine/](raw/_quarantine/) | 11 | 1 README gốc, 5 JSON weather và 5 JSON CAMS sai vị trí Ninh Bình; không đưa vào phân tích |

Xem [README cách ly gốc](raw/_quarantine/README.md) và [README_DATA](README_DATA.md).

## Phân phối tệp

Tổng: OpenAQ 4.702 tệp (4 manifest); Open-Meteo 389 tệp; bản đồ 2 tệp; cách ly 11 tệp. Tổng 5.104. Kiểm kê đã giải nén/đếm dòng của toàn bộ CSV.gz, phân tích JSON.gz, so SHA-256 từng tệp; không phát hiện khác hash so với tham chiếu.

# Dữ liệu thô bị cách ly (không dùng trong phân tích)

| Thư mục | Lý do | Phát hiện bởi | Ngày |
|---|---|---|---|
| `openmeteo_weather_NBH_sai_vi_tri/` | Lần geocode đầu chọn "Ninh Bình" (GeoNames 1571966, PPL, admin1 = Đà Nẵng, 15,70°N 108,02°E) – một làng trùng tên, không phải tỉnh lỵ Ninh Bình. Thời tiết tải theo toạ độ sai. | `src/quality_report.py` / kiểm tra thủ công `points.csv` | 2026-12-12 |

Tệp được giữ nguyên nội dung (không sửa), chỉ chuyển chỗ để script tải lại đúng vị trí.
Script geocode đã được sửa: chỉ nhận ứng viên có `feature_code` bắt đầu bằng PPL và `admin1` khớp tên tỉnh mới.
| `openmeteo_cams_NBH_sai_vi_tri/` | Cùng nguyên nhân: lần chạy 13/12/2026 dùng bản script cũ, CAMS của "Ninh Bình" được tải tại 15,70°N 108,02°E (Đà Nẵng). Lần tải lại thời tiết NBH cũng sai vị trí và thay thế các tệp cùng tên trong thư mục cách ly thời tiết. | kiểm tra toạ độ `_request` so với `points.csv` | 2026-12-13 |

# Data – Dữ liệu đồ án PM2.5

Bản dữ liệu đóng gói ngày 16/12/2026. Cấu trúc hiện có 5.139 tệp (không tính .DS_Store và README bổ sung), ~77,5 MB theo kích thước logic. Tệp raw giữ nguyên như tải về, processed là kết quả sinh bởi mã nguồn.

## Cấu trúc

| Mục | Mô tả |
|---|---|
| [raw/](raw/) | 5.104 tệp nguyên gốc, đã kiểm tra SHA-256; xem [kiểm kê chi tiết](RAW_INVENTORY.md) |
| [processed/](processed/README.md) | 29 tệp JSON/CSV/Parquet/GeoJSON/JUnit XML phân tích, mô hình và đánh giá |
| [data_dictionary/](data_dictionary/README.md) | 3 CSV mô tả biến gốc, đã xử lý và dự báo |
| [README_DATA.md](README_DATA.md) | Tài liệu dữ liệu gốc của nhóm, có schema, thời gian bao phủ và thông tin nguồn |
| [raw_checksums_reference.csv](raw_checksums_reference.csv) | 5.104 đường dẫn tương đối trong raw và SHA-256 gốc |
| [SHA256SUMS.txt](SHA256SUMS.txt) | Manifest gói dữ liệu ban đầu; các README mới không thuộc manifest gốc |

## Quy mô dữ liệu gốc

| Nguồn | Số dòng gốc phân tích/thu thập | Định dạng |
|---|---:|---|
| OpenAQ (4 trạm, tất cả chất) | 851.458 | 4.698 CSV gzip + 4 manifest |
| Open-Meteo Historical Weather | 1.371.840 | 179 JSON gzip |
| Open-Meteo Air Quality/CAMS | 1.339.800 | 175 JSON gzip |
| **Tổng** | **3.563.098** | Không gồm tệp cách ly, địa lý, manifest |

OpenAQ có 4 trạm đo ở Hà Nội; 3 trạm sử dụng theo vai trò khác nhau, 2161306 bị loại. Tổng dòng OpenAQ không phải tất cả là PM2.5; lọc `parameter == "pm25"` trước khi diễn giải. Thời tiết và CAMS gồm 35 điểm (33 tỉnh lỵ + 2 điểm trạm); danh mục 34 tỉnh nhưng Ninh Bình thiếu dữ liệu phù hợp do tra toạ độ nhầm, không đánh giá thành 34/34.

## Quy tắc lưu trữ và kiểm tra

- Không chỉnh, thêm README hay đổi tên bất kỳ tệp nào **bên trong raw/**; cấu trúc ngày/tháng có ý nghĩa đối với các manifest và công cụ tải. Mọi chú giải cho nhánh raw được đặt ở [RAW_INVENTORY.md](RAW_INVENTORY.md) bên ngoài raw.
- Dữ liệu gốc là UTC đối với Open-Meteo; OpenAQ ghi mốc kết thúc giờ, chuyển xử lý sang UTC+7 theo giờ bắt đầu. Bảng giờ/ngày xem từ điển.
- Không dùng tệp `_quarantine` để tính PM2.5 Ninh Bình. CAMS là **dữ liệu mô hình**, không phải đo đạc. Không suy diễn ngưỡng đo tương đương ngay cả khi có cùng giá trị.
- 5.104/5.104 tệp raw đã được đọc băm lại và khớp `raw_checksums_reference.csv` trong kiểm kê; không sửa dữ liệu.

Ví dụ đọc kết quả:

```python
import pandas as pd
df = pd.read_parquet("Data/processed/pm25_daily.parquet")
valid = df[df["valid"]]
print(valid.groupby("station")["pm25_mean"].describe())
```

Cần pandas và pyarrow. Không cần tải mới để đọc snapshot.

## Nguồn và giấy phép

| Nguồn | Theo thông tin ghi nhận trong README_DATA |
|---|---|
| OpenAQ/AWS Data Archive | Phụ thuộc nhà cung cấp; trạm mạng Hà Nội chưa ghi giấy phép. Kiểm tra quyền tái phân phối trước khi mở public. |
| Open-Meteo (weather) | CC BY 4.0, ghi Open-Meteo và ERA5/Copernicus Climate Change Service |
| Open-Meteo (CAMS) | CC BY 4.0, ghi Open-Meteo và Copernicus Atmosphere Monitoring Service |
| Natural Earth | Public Domain theo tài liệu dữ liệu |

Xem URL và mô tả đầy đủ ở [README_DATA.md](README_DATA.md). Không gán giấy phép MIT hoặc CC BY chung cho tất cả dữ liệu.

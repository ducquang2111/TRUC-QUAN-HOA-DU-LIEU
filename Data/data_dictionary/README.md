# Data dictionary

Từ điển mô tả tên biến, kiểu/thang đo, đơn vị và ý nghĩa để đọc dữ liệu đúng.

| Tệp | Số mục biến | Nội dung |
|---|---:|---|
| [raw_data_dictionary.csv](raw_data_dictionary.csv) | 28 | FIELDS từ nguồn, tên nguồn, loại biến, đơn vị, mô tả |
| [processed_data_dictionary.csv](processed_data_dictionary.csv) | 75 | Biến theo bảng đã xử lý, kiểu dữ liệu/biến, đơn vị, mô tả, % thiếu |
| [forecast_data_dictionary.csv](forecast_data_dictionary.csv) | 28 | Biến cho bảng rolling-origin và định nghĩa các biến dự báo |

Định danh (mã điểm/trạm), thứ tự (mức ngưỡng), khoảng (nhiệt độ), tỉ lệ (nồng độ/tốc độ), thời gian và không gian được phân biệt. Ví dụ: `time` là giờ bắt đầu UTC+7; `date` là ngày lịch Việt Nam; `pm25` không chứa giá trị không hợp lệ, `pm25_interp` chứa các khoảng lấp ≤3 giờ; `pm25_mean` chỉ hiện khi ngày đủ giờ quan sát. Nguồn CAMS có `point_id`, `cell_group` và tỉnh dùng chung ô.

Không suy luận dữ liệu thiếu là 0; giữ đơn vị và nguồn khi dùng kết quả. Mở CSV bằng spreadsheet hoặc pandas; UTF-8 BOM trong các CSV được hỗ trợ bởi `encoding="utf-8-sig"`.

# App – Dashboard PM2.5 Việt Nam

Ứng dụng web tĩnh dùng HTML/CSS, JavaScript và Plotly. Đây là snapshot demo tháng 12/2026 (không phải dữ liệu thời gian thực).

## Chạy

Từ gốc dự án, chạy `python3 -m http.server 8000` và mở **http://localhost:8000/App/**. Có thể mở `index.html` trực tiếp; CDN Plotly 2.35.2 được gọi trước, bản local dùng dự phòng nếu mạng lỗi. Không cần cài Streamlit hay chạy dự báo mới.

## Tệp

| Tệp | Vai trò |
|---|---|
| [index.html](index.html) | HTML, CSS, điều hướng, bộ lọc, vùng chứa biểu đồ và cảnh báo; nạp Plotly, data.js, app.js |
| [app.js](app.js) | Logic lọc, tính chỉ số, xếp hạng, biểu đồ Plotly; hàm renderUS1, renderUS2, renderAbout, route, init |
| [data.js](data.js) | Snapshot đối tượng `window.PM25`: ngày dữ liệu, ngưỡng, vai trò trạm, chuỗi ngày/CAMS, hồ sơ theo mùa, dự báo, sai số, độ phủ, bản đồ nền |
| [vendor/](vendor/README.md) | Thư viện Plotly bản local |
| [App.zip](../App.zip) | Bản đóng gói ở thư mục gốc; bốn tệp chức năng trong zip khớp byte với App hiện tại |

## Các trang

1. **US1 — Quản lý môi trường:** điều khiển năm, mùa, ngưỡng QCVN/WHO, nguồn biểu đồ; số ngày vượt ngưỡng, bản đồ CAMS, xếp hạng tỉnh/vùng, lịch nhiệt và violin. Giữ nhãn dữ liệu mô hình và ghi chú tỉnh cùng ô lưới.
2. **US2 — Y tế trường học:** chọn 2161292 (hồi cứu) hoặc 4946812 (trình diễn); trung vị và khoảng 80%/95%, persistence, mức minh hoạ theo ngưỡng, 72 giờ cuối (giữ khoảng thiếu), hồ sơ giờ theo mùa, MAE theo tháng và biểu đồ độ phủ. Đọc cảnh báo trạm trước khi diễn giải.
3. **Dữ liệu và phương pháp:** nguồn, mốc snapshot, phương pháp xử lý/dự báo, mức tham chiếu, quy ước màu, tỉnh cùng ô lưới.

## Nhóm thực hiện

| Họ và tên | MSSV |
|---|---|
| Nguyễn Quốc Kỳ | 3123580020 |
| Nguyễn Hiếu Ngân | 3123580027 |
| Nguyễn Đức Quang | 3123580037 |
| Trần Đoàn Phương Quyên | 3123580039 |

Giảng viên hướng dẫn — TS. Vũ Ngọc Thanh Sang

## Dòng dữ liệu

`Data/processed` → `Source/dash_data.py` → `Source/build_web.py` → `App/data.js` → `App/app.js` → Plotly.

Thông tin nhóm lấy từ `STUDENT_INFO` trong [Source/config.py](../Source/config.py). Sau khi điều chỉnh cấu hình, chạy `python -m Source.build_web` tại gốc dự án để cập nhật dữ liệu web. Nếu phân phối bản ZIP, đóng gói lại bốn tệp ứng dụng sau khi thay đổi.

Dữ liệu CAMS có 33/34 tỉnh. Các thẻ dự báo có thể đối chiếu với [gd5_numbers.json](../Data/processed/gd5_numbers.json). Mức khuyến nghị phục vụ minh hoạ học thuật.

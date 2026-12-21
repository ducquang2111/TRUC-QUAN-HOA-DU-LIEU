# Chương 2 – Thực hành: Kỹ thuật cơ bản

Tài liệu thực hành học phần, không nằm trong dataset đồ án PM2.5.

## Tệp

- [vietnam_energy_transition.csv](vietnam_energy_transition.csv): **51 dòng dữ liệu** (không tính header). Dữ liệu năng lượng Việt Nam theo năm (country, year, điện theo nguồn, tổng phát điện, CO₂/người, GDP/người).
- [chuong-02-classic-university.qmd](chuong-02-classic-university.qmd): tài liệu Quarto dạng lecture/slides, kèm mã R/ggplot2 và mô tả minh hoạ; có thể xem trong VS Code hoặc render bằng Quarto sau khi cài phụ thuộc.

## Gợi ý thực hành

So sánh cơ cấu và biến động nguồn điện qua thời gian, chọn bar/line phù hợp; chú ý baseline 0. Đây là gợi ý theo chủ đề chương và schema thực tế; không phải tuyên bố nhóm đã hoàn thành bài tập hay kết quả đã chạy.

Đọc CSV trong R bằng `read.csv("vietnam_energy_transition.csv")` khi đang ở thư mục này, hoặc sử dụng pandas/Excel. Xem giấy phép học liệu trước khi phát hành.

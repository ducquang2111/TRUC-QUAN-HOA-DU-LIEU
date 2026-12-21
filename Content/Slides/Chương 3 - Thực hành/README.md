# Chương 3 – Thực hành: Nguyên lý thiết kế thị giác

Tài liệu thực hành học phần, không nằm trong dataset đồ án PM2.5.

## Tệp

- [ecommerce_delivery_vietnam.csv](ecommerce_delivery_vietnam.csv): **2,000 dòng dữ liệu** (không tính header). Đơn hàng, vùng/tỉnh, đơn vị giao, loại sản phẩm, giá trị đơn/phí vận chuyển, cân nặng, số ngày thực tế và cam kết, cờ trễ, rating.
- Thư mục này chỉ có CSV; không có QMD/solution gốc riêng trong bản lưu.

## Gợi ý thực hành

Thiết kế biểu đồ so sánh thời gian giao hàng và tỷ lệ trễ theo nhà vận chuyển/vùng; kiểm tra bố cục, Gestalt, điểm nhấn. Đây là gợi ý theo chủ đề chương và schema thực tế; không phải tuyên bố nhóm đã hoàn thành bài tập hay kết quả đã chạy.

Đọc CSV trong R bằng `read.csv("ecommerce_delivery_vietnam.csv")` khi đang ở thư mục này, hoặc sử dụng pandas/Excel. Xem giấy phép học liệu trước khi phát hành.

# Slides – Sáu chương học và bài thực hành

Tài liệu tham khảo học phần (không phải slide báo cáo đồ án; slide đồ án nằm ở [Slide.pptx](../../Slide.pptx)).

## Slide lý thuyết

| Chương | PDF | Số trang PDF | Nội dung |
|---:|---|---:|---|
| 1 | [Tổng quan](Chu%CC%9Bo%CC%9Bng%201%20-%20To%CC%82%CC%89ng%20quan%20ve%CC%82%CC%80%20tru%CC%9B%CC%A3c%20quan%20ho%CC%81a%20du%CC%9B%CC%83%20lie%CC%A3%CC%82u.pdf) | 49 | Vai trò trực quan hoá, loại dữ liệu, tác vụ phân tích, biểu diễn thông tin và quy trình trực quan hoá. |
| 2 | [Kỹ thuật cơ bản](Chu%CC%9Bo%CC%9Bng%202%20-%20Ky%CC%83%20thua%CC%A3%CC%82t%20tru%CC%9B%CC%A3c%20quan%20ho%CC%81a%20du%CC%9B%CC%83%20lie%CC%A3%CC%82u%20co%CC%9B%20ba%CC%89n.pdf) | 72 | Chọn biểu đồ theo câu hỏi; bar/line, scatter/bubble, mark/channel, expressiveness/effectiveness, phân cấp nhận thức. |
| 3 | [Nguyên lý thiết kế thị giác](Chu%CC%9Bo%CC%9Bng%203%20-%20Nguye%CC%82n%20ly%CC%81%20thie%CC%82%CC%81t%20ke%CC%82%CC%81%20thi%CC%A3%20gia%CC%81c.pdf) | 80 | Thuộc tính tiền chú ý, Gestalt, giảm tải nhận thức, bố cục và thiết kế trực quan. |
| 4 | [Màu sắc](Chu%CC%9Bo%CC%9Bng%204%20-%20Su%CC%9B%CC%89%20du%CC%A3ng%20ma%CC%80u%20sa%CC%86%CC%81c%20trong%20tru%CC%9B%CC%A3c%20quan%20ho%CC%81a.pdf) | 77 | Nhận thức màu, RGB/HSL/HCL, palette định tính/tuần tự/phân kỳ, tương phản và kiểm tra mù màu. |
| 5 | [Thống kê và biến thiên](Chu%CC%9Bo%CC%9Bng%205%20-%20Tru%CC%9B%CC%A3c%20quan%20ho%CC%81a%20du%CC%9B%CC%83%20lie%CC%A3%CC%82u%20tho%CC%82%CC%81ng%20ke%CC%82%20va%CC%80%20bie%CC%82%CC%81n%20thie%CC%82n.pdf) | 88 | Phân phối, biến thiên, histogram/boxplot/violin, biểu diễn độ bất định và khoảng tin cậy. |
| 6 | [EDA](Chu%CC%9Bo%CC%9Bng%206%20-%20Pha%CC%82n%20ti%CC%81ch%20kha%CC%81m%20pha%CC%81%20du%CC%9B%CC%83%20lie%CC%A3%CC%82u.pdf) | 85 | Phân tích khám phá, thiếu dữ liệu, biểu đồ thời gian và không gian; phương pháp khám phá quan hệ trong dữ liệu. |

## Thực hành tại từng chương

| Chương | CSV | Số dòng | Tài liệu |
|---:|---|---:|---|
| 2 | [vietnam_energy_transition.csv](Chu%CC%9Bo%CC%9Bng%202%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/vietnam_energy_transition.csv) | 51 | [QMD](Chu%CC%9Bo%CC%9Bng%202%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/chuong-02-classic-university.qmd) |
| 3 | [ecommerce_delivery_vietnam.csv](Chu%CC%9Bo%CC%9Bng%203%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/ecommerce_delivery_vietnam.csv) | 2,000 | [README](Chu%CC%9Bo%CC%9Bng%203%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/README.md) |
| 4 | [vietnam_air_climate.csv](Chu%CC%9Bo%CC%9Bng%204%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/vietnam_air_climate.csv) | 216 | [QMD](Chu%CC%9Bo%CC%9Bng%204%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/chuong-04-classic-university.qmd) |
| 5 | [data_science_salaries.csv](Chu%CC%9Bo%CC%9Bng%205%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/data_science_salaries.csv) | 3,755 | [QMD](Chu%CC%9Bo%CC%9Bng%205%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/chuong-05-classic-university.qmd) |
| 6 | [vietnam_provinces_development.csv](Chu%CC%9Bo%CC%9Bng%206%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/vietnam_provinces_development.csv) | 63 | [QMD](Chu%CC%9Bo%CC%9Bng%206%20-%20Thu%CC%9B%CC%A3c%20ha%CC%80nh/chuong-06-classic-university.qmd) |

Các QMD có mã R/ggplot2 minh hoạ lý thuyết và hoạt động thực hành; một số dữ liệu nhúng trực tiếp trong tài liệu và một số được đọc từ CSV. Có thể mở QMD như văn bản bằng VS Code, hoặc cài R, Quarto, các packages ghi trong QMD rồi dùng `quarto render <file.qmd>`. Chưa render các bài giảng trong snapshot này. Chương 3 chỉ có CSV trong thư mục thực hành; không tự bịa solution.

Tổng 5 CSV có 6.085 dòng (không tính header). Các tập dữ liệu học phần độc lập với đồ án PM2.5, cần ghi nguồn/quyền sử dụng.

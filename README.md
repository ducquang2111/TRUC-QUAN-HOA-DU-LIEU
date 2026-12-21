# TRỰC QUAN HOÁ DỮ LIỆU | DATA VISUALIZATION

## Đồ án: Trực quan hoá và dự báo ngắn hạn PM2.5 tại Việt Nam

**Hỗ trợ quản lý môi trường và cảnh báo sức khoẻ cộng đồng**

Đồ án học phần Trực quan hoá dữ liệu – Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn. Dự án xây dựng quy trình phân tích dữ liệu PM2.5 công khai, trực quan hoá biến động theo thời gian/không gian và dự báo nồng độ trung bình ngày kế tiếp có khoảng bất định. Sản phẩm là dashboard tương tác hỗ trợ hai mục tiêu khác nhau: so sánh ô nhiễm cho cán bộ môi trường và xem dự báo cho chuyên viên y tế trường học.

| Thông tin | Nội dung |
|---|---|
| Trường | Trường Đại học Sài Gòn |
| Ngành/lớp | Khoa học dữ liệu – DDU1231 |
| Giảng viên hướng dẫn | TS. Vũ Ngọc Thanh Sang |
| Năm | 2026 |
| Quy mô dữ liệu thô | 3.563.098 dòng; 5.104 tệp |
| Sản phẩm | Dashboard web tĩnh, báo cáo tổng kết, slide, mã nguồn, dữ liệu và tài liệu học phần |

**Mở nhanh:** [Dashboard](App/index.html) · [Hướng dẫn dashboard](App/README.md) · [Báo cáo tổng kết (PDF)](Report.pdf) · [Slide đồ án (PPTX)](Slide.pptx) · [Mã nguồn](Source/README.md) · [Dữ liệu](Data/README.md) · [Tài liệu học phần](Content/README.md) · [Hướng dẫn GitHub](GITHUB_SETUP.md)

> Đây là đồ án học thuật sử dụng bản dữ liệu tĩnh tháng 12/2026, **không phải hệ thống quan trắc hay cảnh báo thời gian thực**. Các mức khuyến nghị trong dashboard chỉ là quy tắc minh hoạ, không thay thế thông tin chính thức hoặc hướng dẫn chuyên môn.

## 1. Thành viên

| Họ và tên | MSSV |
|---|---|
| Nguyễn Quốc Kỳ | 3123580020 |
| Nguyễn Hiếu Ngân | 3123580027 |
| Nguyễn Đức Quang | 3123580037 |
| Trần Đoàn Phương Quyên | 3123580039 |

## 2. Bối cảnh, bài toán và mục tiêu

Các chuỗi PM2.5 thực tế có thời điểm thiếu quan sát, độ phân giải không đồng nhất và biến động theo mùa, giờ trong ngày. Người quản lý cần so sánh địa điểm/thời kỳ; người vận hành cần biết mức bất định của dự báo thay vì một con số đơn lẻ. Vì vậy, đồ án kết hợp trực quan hoá dữ liệu, thống kê và dự báo chuỗi thời gian để đưa các kết quả có thể giải thích vào dashboard.

### Câu hỏi nghiên cứu

1. **Q1 – Thời gian:** PM2.5 thay đổi như thế nào theo giờ, thứ, mùa và năm?
2. **Q2 – Thời tiết:** PM2.5 liên hệ như thế nào với nhiệt độ, độ ẩm, gió, mưa và lớp biên khí quyển? Phân tích tương quan, không suy luận nhân quả.
3. **Q3 – Dự báo:** Sai số khi dự báo trung bình 24 giờ ngày kế tiếp là bao nhiêu và độ phủ của khoảng dự báo có đáp ứng mức danh nghĩa không?

### Hai User Story

| User Story | Nhu cầu | Thiết kế đầu ra |
|---|---|---|
| US1 – Cán bộ quản lý môi trường | So sánh vùng, tỉnh, mùa và năm để ưu tiên nơi/thời điểm can thiệp | Bản đồ điểm CAMS, xếp hạng tỉnh/vùng, lịch nhiệt, violin, bộ lọc ngưỡng |
| US2 – Chuyên viên y tế trường học | Xem diễn biến theo giờ, dự báo ngày D+1 kèm bất định, hỗ trợ cân nhắc hoạt động ngoài trời | Dải dự báo 80%/95%, 72 giờ gần nhất, hồ sơ giờ theo mùa, sai số và độ phủ |

## 3. Dữ liệu và phạm vi

| Nguồn | Dữ liệu | Số dòng dữ liệu gốc |
|---|---|---:|
| OpenAQ | CSV gzip theo ngày tại 4 trạm Hà Nội, gồm nhiều thông số | 851.458 |
| Open-Meteo Historical Weather | 35 điểm × giờ, thời tiết tái phân tích | 1.371.840 |
| Open-Meteo Air Quality / CAMS | 35 điểm × giờ, PM2.5/PM10 mô hình | 1.339.800 |
| **Tổng** | Không cộng các tệp sai vị trí cách ly hoặc bản đồ nền | **3.563.098** |

Nguồn phụ trợ: bản đồ Natural Earth và phản hồi geocoding. OpenAQ có 4.698 tệp CSV gzip gốc; số dòng bao gồm cả các chất ô nhiễm khác, **không phải 851.458 số đo PM2.5 hợp lệ**. Dữ liệu thời tiết/CAMS có 33 tỉnh lỵ và hai điểm trạm; thiếu Ninh Bình do sự cố tra toạ độ ban đầu. CAMS là sản phẩm mô hình lưới ~0,4° và chỉ được dùng khi diễn giải so sánh tương đối, không ghi là số đo tại 33 tỉnh.

| Trạm | Vị trí/nguồn | Vai trò |
|---|---|---|
| 7441 | Đại sứ quán Hoa Kỳ, Hà Nội | Mô tả lịch sử 09/11/2016–09/04/2025, không dùng làm trạm dự báo |
| 2161292 | Số 46 Lưu Quang Vũ | Đánh giá dự báo chính hồi cứu; không đạt C3 do dữ liệu thưa từ 12/2025 |
| 4946812 | Công viên Nhân Chính – Khuất Duy Tiến | Trình diễn; trượt C1/C2, thêm sau sàng lọc, thiết bị chưa xác minh, có dao động ~6 giờ bất thường |
| 2161306 | Minh Khai – Bắc Từ Liêm | Bị loại sau sàng lọc; vẫn lưu dữ liệu gốc |

Không gộp sai số mô hình giữa hai trạm dự báo. Chi tiết phạm vi theo từng tệp, từ điển biến, giấy phép nguồn và checksum: [Data/README.md](Data/README.md), [README_DATA.md](Data/README_DATA.md), [kiểm kê raw](Data/RAW_INVENTORY.md).

## 4. Pipeline triển khai (5 giai đoạn)

```mermaid
flowchart TD
    A["GĐ1: OpenAQ / Open-Meteo / CAMS / bản đồ"] --> B["Kiểm tra chất lượng, vai trò trạm, SHA-256, từ điển dữ liệu"]
    B --> C["GĐ2: Câu hỏi nghiên cứu, User Story, wireframe"]
    B --> D["GĐ3: Làm sạch, chuẩn hoá giờ/ngày, xử lý dữ liệu thiếu"]
    C --> E["GĐ4: Thiết kế trực quan và dashboard"]
    D --> F["EDA: phân phối, mùa vụ, tương quan, không gian"]
    D --> G["Persistence / LightGBM quantile / CQR"]
    F --> E
    G --> E
    E --> H["GĐ5: Đối chiếu yêu cầu, kiểm thử, báo cáo và slide"]
```

### 4.1. Làm sạch và chất lượng

- Chuyển thời gian UTC về UTC+7, xác định giờ bắt đầu của khoảng đo; dữ liệu dưới giờ cần ít nhất 75% số mẫu.
- Mã thiếu −999/−9999, giá trị âm hoặc >1.000 µg/m³ không dùng cho biến phân tích. Chuỗi kẹt ≥4 giờ và điểm ngoại lai Hampel được **gắn cờ**, không mặc nhiên xoá.
- Nội suy tuyến tính chỉ với khoảng trống ≤3 giờ, lưu vào cột riêng và đánh dấu. Trung bình ngày được tính từ giờ **quan sát** nếu có ≥18 giờ, không dùng giờ nội suy để nâng độ phủ.
- So sánh LOCF với nội suy bằng che dữ liệu có chủ đích; trực quan hoá ma trận thiếu, kiểm định theo giờ, hồi quy logistic và phân tích độ nhạy.
- Lưu bảng xử lý thành Parquet; dùng SHA-256 để phát hiện thay đổi dữ liệu gốc.

### 4.2. EDA và trực quan hoá thống kê

- Phân phối (KDE, ECDF, violin), chuỗi thời gian, hồ sơ giờ và thống kê theo mùa/thứ/tháng/năm.
- Hồi quy điều hoà và MSTL để xem thành phần chu kỳ; tương quan Spearman với khoảng tin cậy bootstrap khối, heatmap, hexbin.
- Bootstrap khối 14 ngày (seed 42) phản ánh phụ thuộc theo thời gian thay vì giả định ngày độc lập.
- Xếp hạng CAMS theo phần trăm ngày vượt ngưỡng, phân biệt điểm mô hình với trạm, gộp theo ô lưới khi so sánh vùng.

### 4.3. Mô hình dự báo

- Mục tiêu: trung bình 24 giờ của ngày D+1. Thời điểm phát hành minh hoạ 20:00 ngày D (giờ Việt Nam); đặc trưng giờ chỉ đến hết khoảng 19:00–20:00 ngày D. Không dùng thời tiết thực của D+1.
- **Persistence:** trung bình 24 giờ gần nhất trước phát hành, dùng làm baseline.
- **LightGBM quantile:** năm mức phân vị 0,025; 0,1; 0,5; 0,9; 0,975; 300 cây, learning rate 0,05, 15 lá, seed 42. Hai biến thể: `lgb_full` (PM2.5, lịch, thời tiết quá khứ) và `lgb_pm` (PM2.5, lịch).
- Kiểm định rolling-origin theo cửa sổ mở rộng, huấn luyện lại theo khối 7 ngày. Tập huấn luyện tối thiểu 180 ngày cho 2161292 và 120 ngày cho 4946812.
- **Conformalized Quantile Regression (CQR):** hiệu chỉnh khoảng phân vị từ dữ liệu quá khứ gần nhất (25%, ít nhất 40 mẫu theo cấu hình) để khoảng 80%/95% đạt độ phủ gần danh nghĩa.
- Đánh giá MAE, RMSE, độ lệch, độ phủ và độ rộng khoảng; bootstrap khối cho chênh MAE so với persistence.

## 5. Kết quả chính

### 5.1. Kết quả mô tả

| Chỉ số | 7441 | 2161292 | 4946812 |
|---|---:|---:|---:|
| Ngày hợp lệ (≥18 giờ) | 2.080 | 661 | 372 |
| Trung vị PM2.5 ngày (µg/m³) | 37,6 | 27,0 | 28,0 |
| % ngày vượt 50 µg/m³ | 31,3% | 15,4% | 12,9% |
| % ngày vượt mức WHO 24h theo dự án | 95,8% | 87,3% | 94,6% |

Tại 7441, trung bình mùa Đông 61,9 µg/m³ (KTC 95% [56,9; 67,0]) so với mùa Hè 27,1 µg/m³ ([24,9; 29,4]), xấp xỉ 2,3 lần. Tương quan Spearman tại 7441 với lớp biên khí quyển tối thiểu, lượng mưa và tốc độ gió lần lượt −0,53; −0,50; −0,39. Đây là liên hệ thống kê, không khẳng định nguyên nhân.

Xếp hạng CAMS năm 2025: Hưng Yên 56,4%, Phú Thọ 55,6%, Hà Nội/Bắc Ninh cùng ô lưới 45,2% ngày vượt ngưỡng được dự án sử dụng. Không diễn giải các tỉ lệ mô hình như tỉ lệ đo thực tế.

Nguồn: [gd3_eda.json](Data/processed/gd3_eda.json), [gd3_clean_summary.json](Data/processed/gd3_clean_summary.json), [gd3_cams_rank_2025.csv](Data/processed/gd3_cams_rank_2025.csv).

### 5.2. Kết quả dự báo – số liệu từ snapshot

| Chỉ số | 2161292: chính, hồi cứu (lgb_full) | 4946812: chỉ demo (lgb_pm) |
|---|---:|---:|
| Số ngày kiểm định | 439 | 233 |
| MAE persistence (µg/m³) | 10,04 | 8,23 |
| MAE LightGBM (µg/m³) | 9,36 | 8,03 |
| RMSE LightGBM (µg/m³) | 12,85 | 11,05 |
| Chênh MAE (KTC 95%) | −0,69 [−1,74; 0,30] | −0,20 [−1,37; 0,96] |
| Độ phủ 80% gốc → CQR | 57,4% → 80,9% | 59,7% → 82,8% |
| Độ phủ 95% gốc → CQR | 81,3% → 96,1% | 84,1% → 97,0% |

**Diễn giải:** hai KTC của chênh MAE đều chứa 0. Đồ án ghi nhận điểm ước lượng MAE thấp hơn baseline, nhưng chưa đủ bằng chứng thống kê khẳng định mô hình vượt trội. CQR cải thiện độ phủ bằng khoảng rộng hơn. Kết quả demo không dùng thay kết quả chính.

| Dự báo lịch sử minh hoạ | Ngày mục tiêu | Trung vị | Khoảng 80% | Khoảng 95% |
|---|---|---:|---|---|
| 2161292 | 09/12/2026 | 34,4 | [19,6; 52,4] | [6,8; 70,3] |
| 4946812 | 10/12/2026 | 53,4 | [33,4; 59,8] | [13,2; 82,6] |

Đơn vị µg/m³. Đây là kết quả lưu trong bản dữ liệu tĩnh, không phải dự báo cho ngày mai hiện tại. Ở ví dụ 2161292, 10 đặc trưng thời tiết không có sẵn ở thời điểm phát hành cuối; biến thể chỉ PM2.5 dùng ở trạm demo nhằm hạn chế phụ thuộc thời tiết tái phân tích trễ.

Nguồn: [gd3_model.json](Data/processed/gd3_model.json), [gd5_numbers.json](Data/processed/gd5_numbers.json).

## 6. Dashboard và cách chạy demo

Dashboard hiện có là **HTML/CSS/JavaScript + Plotly**, không cần API hay huấn luyện lại để xem. Mở terminal tại gốc dự án:

```bash
python3 -m http.server 8000
```

Truy cập **http://localhost:8000/App/**. Hoặc mở trực tiếp `App/index.html` trong trình duyệt; Plotly có bản dự phòng cục bộ.

- Trang Quản lý môi trường: lọc năm 2022–2026, mùa, ngưỡng; xem bản đồ, xếp hạng tỉnh/vùng, lịch nhiệt và phân phối.
- Trang Y tế trường học: chọn trạm, xem khoảng dự báo, độ tin cậy, đồ thị giờ, mức minh hoạ theo ngưỡng.
- Trang Dữ liệu và phương pháp: nguồn, giới hạn, các tỉnh cùng ô lưới, phương pháp, giải thích màu.

Thiết kế dùng nền trung tính, điểm nhấn màu, nhãn trực tiếp, hình dạng/nét/hoa văn để không chỉ mã hoá bằng màu; vận dụng nguyên lý Gestalt, thuộc tính tiền chú ý và tỉ lệ dữ liệu–mực. Các mô phỏng thị giác đã có trong kết quả, chưa thử với người dùng mù màu thật. [Hướng dẫn chi tiết](App/README.md).

## 7. Công nghệ

| Lớp | Công cụ |
|---|---|
| Thu thập/ETL | Python, requests, pandas, NumPy, gzip/CSV/JSON, Parquet |
| Thống kê | SciPy, statsmodels, bootstrap khối |
| Machine Learning | LightGBM quantile, persistence, CQR |
| Trực quan hoá | Matplotlib, Plotly, HTML/CSS/JavaScript, Graphviz |
| Khả năng tiếp cận | colorspacious, Pillow |
| Tài liệu thực nghiệm | nbformat, nbclient; docx-js, PptxGenJS; báo cáo PDF |
| Tài liệu học phần | PDF, Office, R/ggplot2, Quarto (QMD) |

## 8. Cấu trúc repository

```text
Data Visualization/
├── App/                       # Dashboard web tĩnh có thể mở trực tiếp
│   ├── index.html
│   ├── app.js
│   ├── data.js
│   └── vendor/plotly.min.js
├── Content/                   # Đề cương, đề bài, slide, bài thực hành học phần
│   └── Slides/
├── Data/                      # Snapshot dữ liệu đồ án
│   ├── raw/                   # Dữ liệu gốc (không sửa)
│   ├── processed/             # Kết quả sinh ra
│   └── data_dictionary/       # Định nghĩa biến
├── Source/                    # Mã nguồn 5 giai đoạn
│   └── vendor/
├── App.zip                    # Bản đóng gói dashboard
├── Report.pdf                 # Báo cáo tổng kết 60 trang
├── Slide.pptx                 # Bộ 28 slide: Hạ độ cao qua lớp bụi
└── README.md
```

| Mục | Tài liệu |
|---|---|
| App | [Cách vận hành và chức năng từng tệp](App/README.md) |
| Source | [Danh mục toàn bộ mô-đun, phụ thuộc, quy trình](Source/README.md) |
| Data | [Nguồn, schema, file kết quả và giấy phép](Data/README.md) |
| Content | [Đề cương, chương học và bài thực hành](Content/README.md) |

## 9. Kiểm chứng và tình trạng tái lập

Theo `Report.pdf`, `gd5_numbers.json` và `pytest_report.xml`: 18/18 kiểm thử đã qua ở lần chạy ghi nhận, 45/47 yêu cầu đạt, 2/47 đạt một phần; hai tiêu chí cần kiểm thử người dùng thực chưa thực hiện. Kiểm kê bản dữ liệu hiện tại: 5.104/5.104 tệp raw khớp SHA-256 tham chiếu. Các con số kiểm thử là kết quả lịch sử, **không phải lần chạy mới trên repository này**.

### Môi trường và cách chạy

Để xem dashboard, mở [App/index.html](App/index.html) sau khi tải dự án. Trang **Dữ liệu và phương pháp** hiển thị danh sách thành viên, MSSV và giảng viên.

Để tạo lại dữ liệu web từ các bảng có sẵn, mở Terminal tại thư mục chứa `Source/`, `App/` và `Data/`. Ví dụ trên macOS với Python 3.12 đã cài đặt

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m Source.build_web
```

Lệnh cuối ghi lại `App/data.js`. Cấu hình chung ở [Source/config.py](Source/config.py). Các thư mục đầu ra gồm `Figures/`, `Reports/` và `Notebooks/`. Xem [requirements.txt](requirements.txt) và [hướng dẫn chạy từng phần](Source/README.md).

Quy trình `python -m Source.run_all` cần bộ kiểm thử gốc trong `Tests/` và nhật ký `Reports/NHAT_KY_QUYET_DINH.md`. Bản này thiếu hai đầu vào đó nên lệnh sẽ dừng trước khi thay đổi kết quả. Các mô-đun dựng LaTeX không đi kèm. Giữ một bản sao trước khi chạy các bước có ghi dữ liệu.

## 10. Hạn chế và hướng phát triển

- Trạm đo thực tế chỉ ở Hà Nội; CAMS còn thiếu Ninh Bình và có tỉnh dùng chung ô lưới. Không dùng mô hình CAMS làm cảnh báo địa phương.
- Dữ liệu thiếu không đồng đều; độ dài chuỗi không đồng nghĩa số năm đủ phủ. Không suy ra xu thế nhiều năm chỉ từ trung bình thô.
- Chưa xác minh thiết bị/dao động chu kỳ ở trạm demo; kết quả hồi cứu không đảm bảo hiệu quả vận hành.
- Khoảng dự báo được hiệu chỉnh nhưng cảnh báo minh hoạ vẫn có báo sai; chưa kiểm thử với người dùng thật và chưa có xác nhận chuyên môn y tế.
- Hướng phát triển: bổ sung dữ liệu đúng toạ độ Ninh Bình và trạm ngoài Hà Nội, dự báo thời tiết lưu trữ, kiểm định ngoài mẫu dài hơn, thử dashboard với người dùng thực, hoàn thiện gói tái lập.

## 11. Nguồn, quyền sử dụng và trích dẫn

- [OpenAQ AWS Open Data](https://registry.opendata.aws/openaq/) và [OpenAQ archive docs](https://docs.openaq.org/aws/about): quyền sử dụng phụ thuộc nhà cung cấp.
- [Open-Meteo Historical Weather](https://open-meteo.com/en/docs/historical-weather-api), ERA5/Copernicus Climate Change Service; [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api), CAMS. Theo hồ sơ dữ liệu, cần ghi nguồn CC BY 4.0.
- [Natural Earth](https://www.naturalearthdata.com/): bản đồ dữ liệu nền (Public Domain theo hồ sơ).
- Nguồn phương pháp và ngưỡng PM2.5 được liệt kê trong tài liệu tham khảo của [Report.pdf](Report.pdf). Các ngưỡng trong code là ngưỡng giả định tham chiếu của snapshot, gồm QCVN 24h 50 đến hết 2025, 45 từ 2026, WHO 15 µg/m³. Báo cáo lưu ý sự khác biệt µg/Nm³ và µg/m³.

Không có giấy phép chung cho toàn repository trong bản thư mục đã kiểm tra. Tài liệu học phần và dữ liệu bên thứ ba không mặc nhiên thuộc quyền phát hành lại của nhóm; cần đối chiếu giấy phép, xin phép trước khi đặt repository công khai. Đồ án được ghi nhận theo tên đầy đủ của nhóm.

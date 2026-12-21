# TRỰC QUAN HÓA DỮ LIỆU | DATA VISUALIZATION

## Trực quan hóa và dự báo ngắn hạn PM₂.₅ tại Việt Nam

**Đồ án học phần Trực quan hóa dữ liệu – Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn (SGU), năm 2026**  
**Chủ đề:** Hỗ trợ quản lý môi trường và cảnh báo sức khỏe cộng đồng bằng phân tích dữ liệu, dự báo và dashboard tương tác.

[![Python](https://img.shields.io/badge/Python-Data%20Analysis-3776AB?logo=python&logoColor=white)](requirements.txt) [![LightGBM](https://img.shields.io/badge/ML-LightGBM-2F855A)](Source/model.py) [![Plotly](https://img.shields.io/badge/Visualization-Plotly-3F4F75?logo=plotly&logoColor=white)](App/) [![Status](https://img.shields.io/badge/Status-Academic%20Project-blue)](Report.pdf)

**Xem nhanh:** [Dashboard](App/index.html) · [Báo cáo](Report.pdf) · [Slide](Slide.pptx) · [Mã nguồn](Source/) · [Dữ liệu](Data/) · [Hướng dẫn chạy](#11-cài-đặt-và-chạy-demo)

> **Lưu ý:** Đây là bản dữ liệu và kết quả **tĩnh của tháng 12/2026**, không phải trạm quan trắc trực tuyến hay hệ thống cảnh báo y tế thời gian thực. Số liệu CAMS là **ước tính từ mô hình**, không phải phép đo PM₂.₅ tại từng tỉnh.

---

## Mục lục

1. [Giới thiệu dự án](#1-giới-thiệu-dự-án)
2. [Bài toán và câu hỏi nghiên cứu](#2-bài-toán-và-câu-hỏi-nghiên-cứu)
3. [Người dùng và sản phẩm](#3-người-dùng-và-sản-phẩm)
4. [Dữ liệu và phạm vi nghiên cứu](#4-dữ-liệu-và-phạm-vi-nghiên-cứu)
5. [Kiến trúc và quy trình](#5-kiến-trúc-và-quy-trình)
6. [Tiền xử lý và phân tích](#6-tiền-xử-lý-và-phân-tích)
7. [Mô hình dự báo và bất định](#7-mô-hình-dự-báo-và-bất-định)
8. [Kết quả thực nghiệm](#8-kết-quả-thực-nghiệm)
9. [Dashboard và trải nghiệm người dùng](#9-dashboard-và-trải-nghiệm-người-dùng)
10. [Cấu trúc repository](#10-cấu-trúc-repository)
11. [Cài đặt và chạy demo](#11-cài-đặt-và-chạy-demo)
12. [Đánh giá, giới hạn và hướng phát triển](#12-đánh-giá-giới-hạn-và-hướng-phát-triển)
13. [Nhóm thực hiện](#13-nhóm-thực-hiện)
14. [Nguồn dữ liệu và tài liệu](#14-nguồn-dữ-liệu-và-tài-liệu)

---

## 1. Giới thiệu dự án

PM₂.₅ là hạt bụi có đường kính khí động học không lớn hơn 2,5 µm. Diễn biến nồng độ PM₂.₅ chịu ảnh hưởng của thời tiết, mùa vụ, địa điểm và tính sẵn có của dữ liệu đo. Việc chỉ hiển thị một con số trung bình dễ che khuất những khoảng thiếu quan trắc, khác biệt giữa trạm và mức độ không chắc chắn của dự báo.

Đồ án xây dựng một chuỗi xử lý dữ liệu từ thu thập và kiểm tra chất lượng đến **phân tích khám phá (EDA), mô hình dự báo PM₂.₅ trung bình ngày kế tiếp (D+1), hiệu chỉnh khoảng dự báo và dashboard tương tác**. Thay vì chỉ chạy mô hình, nhóm đặt trọng tâm vào khả năng diễn giải kết quả và ghi rõ giới hạn của từng nguồn dữ liệu.

| Thuộc tính | Thông tin |
|---|---|
| Học phần | Trực quan hóa dữ liệu |
| Trường | Trường Đại học Sài Gòn (SGU) |
| Khoa / ngành | Khoa Toán – Ứng dụng / Khoa học dữ liệu |
| Giảng viên | **TS. Vũ Ngọc Thanh Sang** |
| Đề tài | Trực quan hóa và dự báo ngắn hạn PM₂.₅ tại Việt Nam |
| Dữ liệu thô trong snapshot | **3.563.098 dòng** |
| Phương pháp dự báo | Persistence, LightGBM Quantile Regression, Conformalized Quantile Regression (CQR) |
| Giao diện | HTML, CSS, JavaScript, Plotly |
| Sản phẩm | Dashboard, mã nguồn, dữ liệu, báo cáo PDF, slide PPTX |

## 2. Bài toán và câu hỏi nghiên cứu

**Input → Process → Output**

- **Input:** chuỗi quan trắc PM₂.₅ tại trạm, thời tiết tái phân tích, chất lượng không khí mô hình CAMS, ranh giới bản đồ.
- **Process:** kiểm tra tính toàn vẹn → lọc/làm sạch và chuẩn hóa thời gian → phân tích thống kê → tạo đặc trưng theo quá khứ → dự báo và hiệu chỉnh bất định.
- **Output:** bảng và biểu đồ giải thích biến động PM₂.₅; dự báo D+1 có khoảng 80%/95%; dashboard theo hai nhóm người dùng.

### Ba câu hỏi nghiên cứu

| Mã | Câu hỏi | Hướng giải quyết |
|---|---|---|
| **Q1** | PM₂.₅ thay đổi như thế nào theo giờ, ngày, mùa và năm? | Phân phối, chuỗi thời gian, hồ sơ giờ, so sánh mùa, khoảng tin cậy |
| **Q2** | PM₂.₅ có mối liên hệ thống kê nào với các điều kiện khí tượng? | Spearman, trực quan đa biến, bootstrap khối; không suy luận nhân quả |
| **Q3** | Có thể dự báo trung bình PM₂.₅ ngày tiếp theo với sai số và độ phủ khoảng dự báo nào? | Persistence vs LightGBM quantile, rolling-origin, CQR, MAE/RMSE/coverage |

## 3. Người dùng và sản phẩm

| | **US1 – Cán bộ quản lý môi trường** | **US2 – Chuyên viên y tế trường học** |
|---|---|---|
| Nhu cầu | So sánh địa phương, năm, mùa; nhận diện giai đoạn đáng chú ý | Xem diễn biến gần đây và dự báo D+1 cùng bất định |
| Trực quan chính | Bản đồ CAMS, bảng xếp hạng, lịch nhiệt, phân phối | Chuỗi giờ, dự báo trung vị, khoảng 80%/95%, biểu đồ sai số |
| Lưu ý | CAMS là dữ liệu mô hình; có các tỉnh dùng chung một ô lưới | Dữ liệu có thể cũ/thiếu; không dùng làm cảnh báo y tế chính thức |

Dashboard cũng có trang **Dữ liệu và phương pháp** trình bày nguồn gốc dữ liệu, mô hình, hạn chế và thông tin nhóm.

## 4. Dữ liệu và phạm vi nghiên cứu

### 4.1. Nguồn và quy mô

| Nguồn | Nội dung | Số dòng gốc |
|---|---|---:|
| **OpenAQ** | CSV gzip theo ngày ở bốn trạm Hà Nội, nhiều loại chất ô nhiễm | 851.458 |
| **Open-Meteo Historical Weather** | Thời tiết tái phân tích theo giờ tại 35 điểm | 1.371.840 |
| **Open-Meteo Air Quality / CAMS** | PM₂.₅/PM₁₀ từ mô hình theo giờ tại 35 điểm | 1.339.800 |
| **Tổng** | Dữ liệu thô được thống kê trong snapshot | **3.563.098** |

Nguồn bản đồ nền sử dụng **Natural Earth**. Dữ liệu thời tiết/CAMS bao gồm 33 tỉnh lỵ và hai điểm trạm; **Ninh Bình thiếu trong tập CAMS** do sự cố định vị từ giai đoạn thu thập. Trong dữ liệu CAMS, một số địa phương có thể nằm trong cùng ô lưới nên không phải các phép đo độc lập.

**Quan trọng:** 851.458 dòng OpenAQ không đồng nghĩa với 851.458 quan trắc PM₂.₅ hợp lệ vì tệp gốc gồm nhiều chất ô nhiễm. Dữ liệu gốc và dẫn xuất được lưu tách biệt trong [`Data/`](Data/).

### 4.2. Các trạm được nghiên cứu

| Mã trạm | Vai trò trong dự án | Ghi chú |
|---|---|---|
| `7441` | Phân tích lịch sử | Đại sứ quán Hoa Kỳ tại Hà Nội, giai đoạn 2016–2025; không dùng để đánh giá dự báo |
| `2161292` | **Trạm đánh giá dự báo chính** | 46 Lưu Quang Vũ; kết quả hồi cứu; chuỗi về cuối có dữ liệu thưa |
| `4946812` | **Trạm minh họa (demo)** | Công viên Nhân Chính – Khuất Duy Tiến; chưa xác minh thiết bị và có dao động bất thường |
| `2161306` | Không chọn cho dự báo | Minh Khai – Bắc Từ Liêm; giữ dữ liệu gốc phục vụ truy nguyên |

Các trạm có mục đích phân tích khác nhau; không gộp chỉ số dự báo giữa trạm chính và trạm demo để rút ra kết luận chung.

**Xem thêm:** [Nguồn và schema dữ liệu](Data/README.md) · [Kiểm kê dữ liệu gốc](Data/RAW_INVENTORY.md) · [Dữ liệu sau xử lý](Data/processed/README.md).

## 5. Kiến trúc và quy trình

```mermaid
flowchart TD
    A["GĐ1 – Thu thập: OpenAQ / Open-Meteo / CAMS / Natural Earth"] --> B["Toàn vẹn SHA-256 + đánh giá chất lượng"]
    B --> C["GĐ2 – Xác định câu hỏi, User Story, wireframe"]
    B --> D["GĐ3 – Làm sạch / chuẩn hóa / dữ liệu thiếu"]
    D --> E["EDA + phân tích khí tượng / không gian"]
    D --> F["Persistence + LightGBM Quantile + CQR"]
    C --> G["GĐ4 – Thiết kế và xây dashboard Plotly"]
    E --> G
    F --> G
    G --> H["GĐ5 – Đối chiếu yêu cầu, kiểm thử, báo cáo, slide"]
```

| Giai đoạn | Trọng tâm | Tệp mã nguồn tiêu biểu |
|---|---|---|
| **1 – Dữ liệu** | Tải và kiểm tra OpenAQ, khí tượng, CAMS, bản đồ, từ điển biến | [`download_openaq.py`](Source/download_openaq.py), [`download_openmeteo.py`](Source/download_openmeteo.py), [`quality_report.py`](Source/quality_report.py) |
| **2 – Thiết kế** | User Story, wireframe, số liệu báo cáo giữa kỳ | [`figures_gd2.py`](Source/figures_gd2.py), [`gd2_numbers.py`](Source/gd2_numbers.py) |
| **3 – Phân tích và mô hình** | Làm sạch, missingness, EDA, LightGBM và CQR | [`clean.py`](Source/clean.py), [`missing.py`](Source/missing.py), [`eda.py`](Source/eda.py), [`model.py`](Source/model.py) |
| **4 – Dashboard** | Chuẩn bị dữ liệu web, biểu đồ, kiểm tra màu sắc | [`dash_data.py`](Source/dash_data.py), [`dash_figs.py`](Source/dash_figs.py), [`build_web.py`](Source/build_web.py) |
| **5 – Hoàn thiện** | Kiểm tra toàn vẹn, nghiệm thu, báo cáo, đóng gói | [`integrity.py`](Source/integrity.py), [`requirements_check.py`](Source/requirements_check.py), [`package_release.py`](Source/package_release.py) |

## 6. Tiền xử lý và phân tích

### 6.1. Quy tắc tiền xử lý

- Chuẩn hóa giờ về **UTC+7**, giữ thông tin thời gian gốc để đối chiếu.
- Nhận diện mã thiếu (`−999`, `−9999`), giá trị âm và giá trị quá lớn so với phạm vi hợp lý.
- Gắn cờ chuỗi số đo lặp bất thường và điểm ngoại lai Hampel, thay vì xóa không giải thích.
- Chỉ nội suy tuyến tính khoảng trống **tối đa 3 giờ**, ghi lại giá trị nội suy ở cột riêng.
- Một ngày cần **ít nhất 18 giờ quan sát** để tính thống kê ngày; không dùng giờ nội suy để làm giả độ phủ.
- So sánh nội suy tuyến tính với LOCF và phân tích độ nhạy đối với dữ liệu thiếu.

### 6.2. Phân tích khám phá (EDA)

Nhóm xem xét phân phối PM₂.₅ (KDE, ECDF, violin), xu hướng và mùa vụ, chuỗi thời gian, biểu đồ theo giờ/ngày, tương quan khí tượng (Spearman, heatmap, hexbin) và sự khác biệt giữa dữ liệu trạm với ô lưới CAMS. Khoảng tin cậy sử dụng **moving-block bootstrap** (khối 14 ngày, seed 42) để giảm tác động của phụ thuộc thời gian trong ước lượng.

Các kết quả trực quan và bảng đã lưu có thể đối chiếu trong [`Data/processed/`](Data/processed/) và [báo cáo cuối kỳ](Report.pdf).

## 7. Mô hình dự báo và bất định

### 7.1. Thiết lập

Bài toán dự báo **trung bình PM₂.₅ của ngày D+1**, với thời điểm phát hành minh họa **20:00 ngày D (UTC+7)**. Đặc trưng được xây dựng chỉ từ dữ liệu có trước thời điểm phát hành để hạn chế rò rỉ dữ liệu tương lai.

- **Persistence:** dự báo từ mức PM₂.₅ 24 giờ gần nhất, dùng làm baseline.
- **LightGBM Quantile Regression:** dự đoán các phân vị `0.025`, `0.1`, `0.5`, `0.9`, `0.975` để dựng trung vị và khoảng dự báo. Cấu hình ghi nhận: 300 cây, learning rate 0,05, 15 lá, seed 42.
- **Hai biến thể:** `lgb_full` (PM₂.₅ + lịch + khí tượng quá khứ) và `lgb_pm` (PM₂.₅ + lịch).
- **Rolling-origin:** kiểm thử theo trục thời gian, mở rộng tập huấn luyện và cập nhật định kỳ.
- **CQR:** dùng sai số hiệu chỉnh từ tập quá khứ để điều chỉnh khoảng dự báo 80% và 95%.

### 7.2. Chỉ số đánh giá

| Chỉ số | Ý nghĩa |
|---|---|
| MAE | Sai số tuyệt đối trung bình (µg/m³) |
| RMSE | Căn sai số bình phương trung bình (µg/m³) |
| Độ lệch (bias) | Hướng sai số dự báo |
| Coverage 80%/95% | Tỷ lệ thực tế nằm trong khoảng dự báo |
| Interval width | Độ rộng trung bình khoảng dự báo |

Chênh lệch MAE giữa LightGBM và persistence được báo cáo cùng **khoảng tin cậy bootstrap**, giúp phân biệt cải thiện về mặt điểm ước lượng với bằng chứng thống kê.

## 8. Kết quả thực nghiệm

> Các con số dưới đây lấy từ snapshot kết quả có trong repository (`gd3_eda.json`, `gd3_model.json`, `gd5_numbers.json`); không phải số đo hay lần huấn luyện được cập nhật theo thời gian thực.

### 8.1. Thống kê PM₂.₅ theo trạm

| Chỉ số | 7441 | 2161292 | 4946812 |
|---|---:|---:|---:|
| Số ngày hợp lệ (≥18 giờ) | 2.080 | 661 | 372 |
| Trung vị PM₂.₅ trung bình ngày (µg/m³) | 37,6 | 27,0 | 28,0 |
| Ngày vượt 50 µg/m³ | 31,3% | 15,4% | 12,9% |
| Ngày vượt mức WHO 24h theo hồ sơ dự án | 95,8% | 87,3% | 94,6% |

Trong tập mô tả của trạm `7441`, PM₂.₅ trung bình mùa Đông 61,9 µg/m³ (KTC 95%: 56,9–67,0), mùa Hè 27,1 µg/m³ (24,9–29,4): khoảng **2,3 lần**. Tương quan Spearman với chiều cao lớp biên, lượng mưa, tốc độ gió lần lượt khoảng **−0,53**, **−0,50**, **−0,39**. Đây là mối liên hệ thống kê, **không chứng minh quan hệ nhân quả**.

### 8.2. So sánh mô hình trên dữ liệu hồi cứu

| Chỉ số | `2161292` – trạm chính (`lgb_full`) | `4946812` – trạm demo (`lgb_pm`) |
|---|---:|---:|
| Số ngày kiểm định | 439 | 233 |
| MAE persistence (µg/m³) | 10,04 | 8,23 |
| MAE LightGBM (µg/m³) | **9,36** | **8,03** |
| RMSE LightGBM (µg/m³) | 12,85 | 11,05 |
| Chênh MAE và KTC 95% | −0,69 [−1,74; 0,30] | −0,20 [−1,37; 0,96] |
| Coverage 80%: gốc → CQR | 57,4% → **80,9%** | 59,7% → **82,8%** |
| Coverage 95%: gốc → CQR | 81,3% → **96,1%** | 84,1% → **97,0%** |

**Nhận xét:** LightGBM có MAE điểm ước lượng thấp hơn persistence ở cả hai trạm, nhưng khoảng tin cậy cho chênh lệch **đều chứa 0**; chưa đủ bằng chứng để khẳng định cải thiện có ý nghĩa thống kê. CQR đưa coverage gần mức danh nghĩa hơn, với đánh đổi là khoảng dự báo rộng hơn. **Trạm demo không thay thế trạm đánh giá chính.**

### 8.3. Minh họa thẻ dự báo được lưu

| Trạm | Ngày mục tiêu trong snapshot | Trung vị (µg/m³) | Khoảng 80% | Khoảng 95% |
|---|---|---:|---|---|
| `2161292` | 09/12/2026 | 34,4 | [19,6; 52,4] | [6,8; 70,3] |
| `4946812` | 10/12/2026 | 53,4 | [33,4; 59,8] | [13,2; 82,6] |

Các ngày trên là **kết quả lịch sử minh họa** trong bộ snapshot, không phải dự báo cho ngày mai hiện tại.

## 9. Dashboard và trải nghiệm người dùng

Dashboard gồm các thành phần: **trang quản lý môi trường**, **trang y tế trường học**, và **trang dữ liệu/phương pháp**. Giao diện hiển thị bản đồ, phân phối, xu hướng, số liệu gần nhất, cảnh báo về dữ liệu thiếu, khoảng dự báo, biểu đồ sai số và độ phủ.

Về thiết kế, nhóm sử dụng nhãn trực tiếp, độ tương phản, nét/kiểu hình bên cạnh màu sắc; khảo sát mô phỏng một số dạng thiếu nhận biết màu. **Chưa có thử nghiệm chính thức với người dùng mù màu thực tế.**

Mở [App/index.html](App/index.html) hoặc chạy HTTP server như hướng dẫn bên dưới. [Xem README chi tiết của Dashboard](App/README.md).

## 10. Cấu trúc repository

Cấu trúc dưới đây dựa trên **repository cá nhân đã đăng lên GitHub**, với tên thư mục thực tế (`App`, `Content`, `Data`, `Source`) – không phải cấu trúc giả định `src`, `web`, `reports`.

```text
Data Visualization/
├── App/                    # Dashboard HTML/CSS/JavaScript + Plotly
│   ├── index.html
│   ├── app.js
│   ├── data.js
│   └── vendor/
├── Content/                # Đề cương, slide, tài liệu học phần
│   └── Slides/
├── Data/                   # Dữ liệu nguồn và kết quả
│   ├── raw/                # Dữ liệu gốc, có manifest/checksum
│   ├── processed/          # Parquet, CSV, JSON phân tích và mô hình
│   └── data_dictionary/    # Mô tả biến
├── Source/                 # Mã nguồn pipeline Python / JS
│   ├── config.py
│   ├── clean.py
│   ├── eda.py
│   ├── model.py
│   ├── build_web.py
│   └── ...
├── App.zip                 # Bản đóng gói dashboard
├── Report.pdf              # Báo cáo cuối kỳ (60 trang)
├── Slide.pptx              # Slide thuyết trình (28 trang)
├── requirements.txt        # Thư viện Python
├── GITHUB_SETUP.md         # Hướng dẫn GitHub
├── .gitignore
└── README.md               # Tài liệu tổng quan (tệp này)
```

**README theo từng thư mục:** [App](App/README.md) · [Source](Source/README.md) · [Data](Data/README.md) · [Content](Content/README.md).

## 11. Cài đặt và chạy demo

### 11.1. Chạy Dashboard (không cần cài thư viện Python)

```bash
# Clone repository
 git clone https://github.com/ducquang2111/TRUC-QUAN-HOA-DU-LIEU.git
 cd TRUC-QUAN-HOA-DU-LIEU

# Khởi chạy web server tĩnh
python3 -m http.server 8000
```

Mở **http://localhost:8000/App/**. Có thể mở trực tiếp `App/index.html`, nhưng HTTP server thuận tiện hơn để tải tài nguyên local. Dashboard dùng snapshot `App/data.js`, **không cần chạy lại mô hình**.

### 11.2. Môi trường Python để tái tạo dữ liệu Dashboard

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m Source.build_web
```

Lệnh cuối đọc dữ liệu dẫn xuất sẵn có và **ghi lại `App/data.js`**. Nên tạo bản sao trước khi chạy nếu muốn giữ nguyên snapshot công bố.

### 11.3. Các tác vụ dữ liệu (chỉ thực hiện khi đã có bản sao)

```bash
python -m Source.integrity --before
python -m Source.quality_report
python -m Source.data_dictionary
python -m Source.clean
python -m Source.missing
python -m Source.eda
python -m Source.model
```

Tác vụ này có thể tạo/ghi đè tệp phân tích. Lệnh tổng `python -m Source.run_all` hiện yêu cầu `Tests/test_*.py` và `Reports/NHAT_KY_QUYET_DINH.md` chưa có trong snapshot, nên **không nên mô tả là pipeline một lệnh chạy trọn vẹn**. Xem [`Source/README.md`](Source/README.md) để biết phụ thuộc và hướng dẫn từng phần.

## 12. Đánh giá, giới hạn và hướng phát triển

**Theo các kết quả kiểm thử được lưu** trong báo cáo và tệp dữ liệu: 18/18 test đạt ở lần chạy ghi nhận; 45/47 yêu cầu hoàn thành, 2/47 hoàn thành một phần. Đây là **kết quả lịch sử**, không phải kiểm thử CI mới chạy trên GitHub.

**Giới hạn:** số trạm quan trắc thực thuộc phạm vi Hà Nội, chưa đủ để suy rộng cho cả Việt Nam; dữ liệu CAMS có ô lưới chung và thiếu một địa phương; một trạm demo chưa được xác minh thiết bị; dữ liệu bị thiếu/gián đoạn; kết quả dự báo chỉ mang tính hồi cứu và một số khoảng tin cậy sai số bao gồm 0. Các quy tắc so ngưỡng theo snapshot có mục đích học thuật, không phải chỉ dẫn y tế cá nhân.

**Hướng phát triển:** bổ sung trạm ngoài Hà Nội, cập nhật CAMS theo tọa độ đã kiểm chứng, bổ sung dữ liệu dự báo khí tượng sẵn tại thời điểm phát hành, mở rộng kiểm định theo thời gian/trạm, tái tạo bộ test và nhật ký quyết định, thử nghiệm dashboard với người dùng thực tế.

## 13. Nhóm thực hiện

| Họ tên | Mã số sinh viên |
|---|---|
| **Nguyễn Quốc Kỳ** | `3123580020` |
| **Nguyễn Hiếu Ngân** | `3123580027` |
| **Nguyễn Đức Quang** | `3123580037` |
| **Trần Đoàn Phương Quyên** | `3123580039` |

**Giảng viên hướng dẫn:** TS. Vũ Ngọc Thanh Sang.  
**Đơn vị:** Khoa Toán – Ứng dụng, Trường Đại học Sài Gòn.

## 14. Nguồn dữ liệu và tài liệu

- [OpenAQ](https://openaq.org/) – dữ liệu quan trắc; các điều kiện sử dụng lại phụ thuộc bên cung cấp.
- [Open-Meteo Historical Weather](https://open-meteo.com/en/docs/historical-weather-api) – dữ liệu khí tượng và thông tin nguồn tái phân tích.
- [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) – dữ liệu CAMS.
- [Natural Earth](https://www.naturalearthdata.com/) – dữ liệu bản đồ nền.
- [Báo cáo học thuật](Report.pdf) – phương pháp và nguồn trích dẫn chi tiết.

**Quyền sử dụng:** việc công bố repository không đồng nghĩa các tài liệu học phần hoặc dữ liệu bên thứ ba có cùng giấy phép; cần tuân thủ điều kiện sử dụng của từng nguồn. Không tuyên bố giấy phép chung cho repository nếu chưa có `LICENSE`.

---

**Repository cá nhân:** [ducquang2111/TRUC-QUAN-HOA-DU-LIEU](https://github.com/ducquang2111/TRUC-QUAN-HOA-DU-LIEU)  
*Bài tập/đồ án học thuật – Data Visualization, SGU, 2026.*

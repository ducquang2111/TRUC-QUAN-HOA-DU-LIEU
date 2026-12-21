# Source – Mã nguồn đồ án PM2.5

Mã Python dùng package `Source`. Chạy lệnh từ thư mục gốc chứa `Source/`, `App/` và `Data/`. Các trình tạo báo cáo dùng Node.js. Đường dẫn được xác định từ vị trí mã nguồn nên vẫn dùng được khi di chuyển dự án.

## GĐ1 – Thu thập, kiểm tra và tài liệu dữ liệu

| Tệp | Chức năng / đầu ra thiết kế |
|---|---|
| [config.py](config.py) | Cấu hình nguồn, URL, 34 tỉnh, vai trò trạm, ngưỡng, UTC+7, seed, thành viên và đường dẫn |
| [download_openaq.py](download_openaq.py) | Liệt kê/tải AWS Open Data CSV gzip theo location ID; manifest key, size, ETag, SHA-256; hỗ trợ --dry-run, --loc |
| [download_openmeteo.py](download_openmeteo.py) | Geocode, tải weather/CAMS theo năm, lưu JSON gzip và _request, xử lý rate limit; kiểm tra admin1 và toạ độ |
| [download_basemap.py](download_basemap.py) | Natural Earth, manifest hash, giữ nguồn bản đồ |
| [quality_report.py](quality_report.py) | Đọc raw, thống kê PM2.5, giờ/ngày hợp lệ, sàng lọc C1–C3, ô lưới, khoảng cách và sai khác CAMS/trạm; JSON/CSV, báo cáo và hình GĐ1 |
| [data_dictionary.py](data_dictionary.py) | Từ điển biến gốc, đọc đơn vị trực tiếp từ nguồn; raw_data_dictionary.csv |

## GĐ2 – Thiết kế giữa kỳ

| Tệp | Chức năng / đầu ra thiết kế |
|---|---|
| [figures_gd2.py](figures_gd2.py) | Sơ đồ Graphviz, timeline 4 trạm, wireframe US1/US2 (không mang số liệu trong ô minh hoạ) |
| [gd2_numbers.py](gd2_numbers.py) | Tổng hợp dữ liệu GĐ1 thành gd2_numbers.json cho báo cáo/slide |
| [build_midterm_docx.js](build_midterm_docx.js) | Sinh báo cáo giữa kỳ bằng docx-js, đọc số liệu JSON/hình |
| [build_midterm_pptx.js](build_midterm_pptx.js) | Sinh slide giữa kỳ bằng PptxGenJS, React, React Icons, Sharp; theme/layout/section |

## GĐ3 – Tiền xử lý, thống kê và mô hình

| Tệp | Chức năng / đầu ra thiết kế |
|---|---|
| [clean.py](clean.py) | Tạo pm25/weather/cams hourly/daily; station_hourly, daily_from_hourly, interp_short; cờ chất lượng và từ điển |
| [missing.py](missing.py) | Ma trận thiếu; chi bình phương, logistic, Mann–Whitney, che giả, so sánh LOCF/tuyến tính, gd3_missing.json và masking summary |
| [uncertainty.py](uncertainty.py) | Moving-block bootstrap giữ tương quan trong khối, khoảng tin cậy phân vị với seed cố định |
| [eda.py](eda.py) | Phân phối, chuỗi, giờ/thứ/mùa, điều hoà/MSTL, Spearman, hexbin, CAMS, gd3_eda.json và hình |
| [model.py](model.py) | build_features, rolling_origin, persistence, LightGBM quantile, cqr_adjust, metrics; dự báo theo từng trạm, hai Parquet và gd3_model.json |
| [report_gd3.py](report_gd3.py) | Tổng hợp JSON/CSV thành báo cáo Markdown kết quả GĐ3 |
| [build_notebooks.py](build_notebooks.py) | Sinh/chạy notebook giải thích pipeline GĐ3 qua nbformat/nbclient; không có notebook gốc trong thư mục hiện tại |

## GĐ4 – Dashboard, màu sắc, đánh giá thị giác

| Tệp | Chức năng / đầu ra thiết kế |
|---|---|
| [style.py](style.py) | Bảng màu HSL, kiểu hình, ngưỡng, màu nhấn |
| [dash_data.py](dash_data.py) | Đọc Parquet/JSON, các phép lọc, KPI, xếp hạng vùng theo ô lưới, hồ sơ giờ, forecast card, mức minh hoạ, sai số và độ phủ |
| [dash_figs.py](dash_figs.py) | Hàm Plotly tạo map, rank, heatmap, violin, forecast, profile, errors, coverage |
| [build_web.py](build_web.py) | Đóng gói đối tượng dữ liệu dashboard vào App/data.js |
| [screenshots.py](screenshots.py) | Playwright và Chrome/Chromium chụp ba trang web tĩnh cùng hai trạng thái trạm ở trang dự báo |
| [accessibility.py](accessibility.py) | HSL, L* thang xám, mô phỏng thiếu sắc giác, ΔE CAM02-UCS và tương phản, JSON/hình |
| [report_gd4.py](report_gd4.py) | Sinh báo cáo Markdown GĐ4 từ dash_data và kết quả accessibility |
| [report.css](report.css) | CSS cho báo cáo HTML sinh bằng Pandoc |

## GĐ5 – Kiểm chứng và sản phẩm cuối

| Tệp | Chức năng / đầu ra thiết kế |
|---|---|
| [integrity.py](integrity.py) | Tính SHA-256 của raw, đối chiếu manifest/ảnh chụp tham chiếu, JSON trước/sau |
| [figures_gd5.py](figures_gd5.py) | Sơ đồ pipeline hoàn chỉnh, hình trước/sau sửa thiết kế (histogram, trung bình năm) |
| [gd5_numbers.py](gd5_numbers.py) | Gom số liệu GĐ2–4, độ nhạy, pytest, integrity, User Story thành gd5_numbers.json |
| [requirements_check.py](requirements_check.py) | Kiểm tra tồn tại tệp, nội dung, JSON, pytest; bảng đối chiếu yêu cầu |
| [build_final_docx.js](build_final_docx.js) | Sinh báo cáo cuối kỳ DOCX từ JSON và hình |
| [build_qa.py](build_qa.py) | Sinh 20 câu hỏi bảo vệ và đáp án từ kết quả |
| [run_all.py](run_all.py) | Điều phối pipeline và fingerprint tái lập, ghi nhật ký; --clean xoá kết quả sinh tự động |
| [package_release.py](package_release.py) | Sinh hai ZIP nguồn/dữ liệu chung thư mục gốc pm25vn; tạo README và thống kê đóng gói |
| [`__init__.py`](__init__.py) | Khai báo package (tệp rỗng) |
| [vendor/apply_theme.js](vendor/README.md) | Helper áp theme Office cho PPTX do PptxGenJS tạo |

## Cài đặt

Mở Terminal tại thư mục gốc. Trên macOS với Python 3.12, chạy

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

[requirements.txt](../requirements.txt) khai báo các thư viện Python theo khoảng phiên bản đề xuất. Chưa có tệp khóa phiên bản từ môi trường huấn luyện ban đầu. Nếu LightGBM trên macOS báo thiếu `libomp.dylib`, cài OpenMP bằng `brew install libomp`.

| Tác vụ bổ sung | Công cụ cần có |
|---|---|
| Vẽ sơ đồ | Graphviz với lệnh `dot` trong PATH |
| Tạo DOCX, PPTX | Node.js 18 trở lên và `npm install --no-save docx pptxgenjs react react-dom react-icons sharp` |
| Chụp dashboard | `python -m playwright install chromium` hoặc đặt `CHROME_PATH` tới trình duyệt đã cài |
| Xuất HTML từ Markdown | Pandoc |

## Chạy từng phần

| Lệnh tại gốc | Kết quả |
|---|---|
| `python -m http.server 8000 --bind 127.0.0.1 --directory App` | Mở http://127.0.0.1:8000/ để xem dashboard |
| `python -m Source.build_web` | Đọc Parquet và JSON hiện có, ghi đè `App/data.js` với thông tin nhóm trong cấu hình |
| `python -m Source.screenshots` | Chụp trang web tĩnh và ghi ảnh vào `Figures/` |
| `python -m Source.integrity --before` | Đối chiếu raw với manifest, ghi kết quả kiểm tra vào `Data/processed/` |
| `python -m Source.report_gd3` và `python -m Source.report_gd4` | Sinh Markdown từ các số liệu đã lưu, các hình minh hoạ cần được dựng riêng |
| `python -m Source.package_release` | Tạo hai gói ZIP mã nguồn và dữ liệu trong `dist/` |

Theo dõi trình tự xử lý trên một bản sao vì các lệnh dưới đây ghi đè kết quả đã có. Từ dữ liệu gốc và bản đồ nền đi kèm, chạy lần lượt

```bash
python -m Source.quality_report
python -m Source.quality_report --loc 2161306 4946812
python -m Source.data_dictionary
python -m Source.clean
python -m Source.missing
python -m Source.eda
python -m Source.model
python -m Source.build_web
```

Để chạy `python -m Source.build_notebooks`, cần có các hình và kết quả GĐ3. Các đầu ra dùng tên `Figures/`, `Reports/`, `Notebooks/`. Thư mục danh mục biến là `Data/data_dictionary/`.

## Giới hạn của lần chạy đầy đủ

`Source.run_all` kiểm tra `Tests/test_*.py` và `Reports/NHAT_KY_QUYET_DINH.md` trước khi ghi dữ liệu. Thiếu các đầu vào này, lệnh dừng và giữ nguyên kết quả hiện có. Tuỳ chọn `--clean` có thể xóa các kết quả đã sinh khi đủ điều kiện chạy. Gói không kèm bộ tạo LaTeX hoặc ứng dụng Streamlit gốc. Các kiểm thử và tiêu chí học phần đã lưu phản ánh lần chạy gốc.

[Thông tin nhóm](../README.md) · [Dashboard](../App/README.md) · [Kết quả phân tích](../Data/processed/README.md)

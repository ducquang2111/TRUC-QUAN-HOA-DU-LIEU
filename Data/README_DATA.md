# PM2.5 Việt Nam – Gói dữ liệu

**Đề tài:** Trực quan hoá và dự báo ngắn hạn PM2.5 tại Việt Nam · **GVHD:** TS. Vũ Ngọc Thanh Sang
**Nhóm:** Nguyễn Quốc Kỳ (3123580020), Nguyễn Hiếu Ngân (3123580027), Nguyễn Đức Quang (3123580037), Trần Đoàn Phương Quyên (3123580039)
**Đóng gói lúc:** 13:51 16/12/2026

Gói gồm dữ liệu thô tải từ nguồn công khai (giữ nguyên, không sửa), dữ liệu đã xử lý do mã nguồn sinh ra, và từ điển dữ liệu.
Tổng số dòng dữ liệu thô: **3.563.098**. Giải nén cùng chỗ với gói mã nguồn (cả hai có thư mục gốc `pm25vn/`).

## 1. Cấu trúc

```
pm25vn/data/
├── raw/                         dữ liệu thô, giữ nguyên như khi tải về
│   ├── openaq/                  số đo PM2.5 tại trạm (OpenAQ)
│   ├── openmeteo/weather/       thời tiết tái phân tích (Open-Meteo)
│   ├── openmeteo/cams/          PM2.5 CAMS – DỮ LIỆU MÔ HÌNH (Open-Meteo Air Quality)
│   ├── openmeteo/geocoding/     toạ độ điểm yêu cầu (tỉnh lỵ, trạm)
│   ├── basemap/                 bản đồ nền Natural Earth
│   └── _quarantine/             tệp bị cách ly (sai toạ độ), không dùng
├── processed/                   dữ liệu đã làm sạch và kết quả phân tích (sinh từ mã)
├── data_dictionary/             từ điển dữ liệu thô, đã xử lý, dự báo
├── raw_checksums_reference.csv  SHA-256 tham chiếu của từng tệp thô
├── SHA256SUMS.txt               SHA-256 của mọi tệp trong gói này
└── README_DATA.md               tệp này
```

## 2. Dữ liệu thô (`data/raw`)

5.104 tệp, 44,9 MB.

| Thư mục | Số tệp | Dung lượng |
|---|---:|---:|
| `data/raw/openaq/` | 4.702 | 7,0 MB |
| `data/raw/openmeteo/weather/` | 179 | 17,3 MB |
| `data/raw/openmeteo/cams/` | 175 | 7,3 MB |
| `data/raw/openmeteo/geocoding/` | 35 | 21,2 KB |
| `data/raw/basemap/` | 2 | 12,6 MB |
| `data/raw/_quarantine/` | 11 | 696,3 KB |

### 2.1. OpenAQ – số đo PM2.5 tại trạm

- **Nguồn:** kho lưu trữ công khai OpenAQ trên AWS Open Data, `s3://openaq-data-archive/records/csv.gz/locationid=<id>/year=<yyyy>/month=<mm>/location-<id>-<yyyymmdd>.csv.gz` (https://registry.opendata.aws/openaq/, https://docs.openaq.org/aws/about).
- **Định dạng:** CSV nén gzip, mỗi tệp một ngày; cột: `location_id, sensors_id, location, datetime, lat, lon, parameter, units, value`.
- **Thời gian:** `datetime` ghi mốc **kết thúc** giờ kèm độ lệch múi giờ; bước làm sạch đổi sang UTC+7 và đánh chỉ số theo giờ bắt đầu.
- **Mã thiếu:** giá trị `-999` hoặc `-9999` trong cột `value` là mã thiếu, không phải số đo.
- **Manifest:** `openaq/manifest_<id>.csv` ghi khoá S3, kích thước, ETag, ngày sửa đổi, SHA-256 và thời điểm tải của từng tệp.

| Trạm | Tên trong nguồn | Khoảng thời gian (UTC+7) | Số tệp | Số bản ghi | Bước gốc | Mã thiếu |
|---|---|---|---:|---:|---|---|
| 2161292 | Chi cục Bảo vệ Môi trường-2131268; Số 46, phố Lưu Quang Vũ-2131268 | 2024-01-29 → 2026-12-08 | 899 | 17.533 | 60 phút | -9999 |
| 2161306 | (bị loại sau sàng lọc GĐ1) | xem `GD1_sang_loc_tram_2161306_4946812.json` | 703 | – | – | – |
| 4946812 | Công viên Nhân Chính - Khuất Duy Tiến-4916745; Công viên hồ điều hòa Nhân Chính, Khuất Duy Tiến-4916745 | 2025-07-03 → 2026-12-09 | 518 | 127.756 | 5 phút | – |
| 7441 | Hanoi-7441; US Diplomatic Post: Hanoi-7441 | 2016-11-09 → 2025-04-09 | 2.578 | 59.387 | 60 phút | -999 |

Vai trò: 7441 mô tả lịch sử; 2161292 đánh giá dự báo chính (hồi cứu); 4946812 chỉ trình diễn (không đạt C1, C2, thêm sau khi xem dữ liệu, thiết bị chưa xác minh); 2161306 bị loại.

### 2.2. Open-Meteo – thời tiết tái phân tích

- **Nguồn:** Open-Meteo Historical Weather API (tái phân tích ERA5 và các mô hình liên quan), https://open-meteo.com/en/docs/historical-weather-api.
- **Tệp:** `openmeteo/weather/<điểm>_<năm>.json.gz`, JSON nguyên bản của API kèm khối `_request` ghi tham số yêu cầu.
- **Biến (theo giờ, UTC):** temperature_2m, relative_humidity_2m, dew_point_2m, precipitation, surface_pressure, wind_speed_10m, wind_direction_10m, cloud_cover, shortwave_radiation, boundary_layer_height.
- **Phạm vi:** 35 điểm, 2016-11-09 → 2026-12-06 (UTC), 1.371.840 dòng điểm × giờ.

### 2.3. Open-Meteo Air Quality – PM2.5 CAMS (**dữ liệu mô hình**)

- **Nguồn:** Open-Meteo Air Quality API, mô hình Copernicus Atmosphere Monitoring Service (CAMS global), https://open-meteo.com/en/docs/air-quality-api.
- **Tệp:** `openmeteo/cams/<điểm>_<năm>.json.gz`; biến `pm2_5`, `pm10` theo giờ (UTC).
- **Phạm vi:** 35 điểm, 2022-08-01 → 2026-12-12 (UTC), 1.339.800 dòng điểm × giờ.
- **Lưu ý:** đây là giá trị mô phỏng trên lưới thô, không phải số đo. Một số tỉnh dùng chung ô lưới. Đồ án chỉ dùng CAMS để xếp hạng tương đối giữa các tỉnh.

### 2.4. Điểm yêu cầu (`openmeteo/geocoding/points.csv`)

| Mã điểm | Loại | Tỉnh/thành | Vùng | Vĩ độ | Kinh độ |
|---|---|---|---|---:|---:|
| HNI | province_seat | Hà Nội | Đồng bằng sông Hồng | 21.0245 | 105.8412 |
| HUE | province_seat | Huế | Bắc Trung Bộ & DH miền Trung | 16.4619 | 107.5955 |
| LCU | province_seat | Lai Châu | Trung du & miền núi phía Bắc | 22.3964 | 103.4582 |
| DBN | province_seat | Điện Biên | Trung du & miền núi phía Bắc | 21.3860 | 103.0230 |
| SLA | province_seat | Sơn La | Trung du & miền núi phía Bắc | 21.3256 | 103.9188 |
| LSN | province_seat | Lạng Sơn | Trung du & miền núi phía Bắc | 21.8526 | 106.7610 |
| QNH | province_seat | Quảng Ninh | Đồng bằng sông Hồng | 20.9505 | 107.0734 |
| THA | province_seat | Thanh Hóa | Bắc Trung Bộ & DH miền Trung | 19.8000 | 105.7667 |
| NAN | province_seat | Nghệ An | Bắc Trung Bộ & DH miền Trung | 18.6734 | 105.6923 |
| HTH | province_seat | Hà Tĩnh | Bắc Trung Bộ & DH miền Trung | 18.3428 | 105.9057 |
| CBG | province_seat | Cao Bằng | Trung du & miền núi phía Bắc | 22.6657 | 106.2579 |
| TQG | province_seat | Tuyên Quang | Trung du & miền núi phía Bắc | 21.8236 | 105.2142 |
| LCI | province_seat | Lào Cai | Trung du & miền núi phía Bắc | 21.7229 | 104.9113 |
| TNN | province_seat | Thái Nguyên | Trung du & miền núi phía Bắc | 21.5942 | 105.8482 |
| PTO | province_seat | Phú Thọ | Trung du & miền núi phía Bắc | 21.3227 | 105.4020 |
| BNH | province_seat | Bắc Ninh | Đồng bằng sông Hồng | 21.2731 | 106.1946 |
| HYN | province_seat | Hưng Yên | Đồng bằng sông Hồng | 20.6464 | 106.0511 |
| HPG | province_seat | Hải Phòng | Đồng bằng sông Hồng | 20.8648 | 106.6834 |
| QTI | province_seat | Quảng Trị | Bắc Trung Bộ & DH miền Trung | 17.4688 | 106.6223 |
| DNG | province_seat | Đà Nẵng | Bắc Trung Bộ & DH miền Trung | 16.0678 | 108.2208 |
| QNI | province_seat | Quảng Ngãi | Bắc Trung Bộ & DH miền Trung | 15.1205 | 108.7923 |
| GLI | province_seat | Gia Lai | Tây Nguyên | 13.7765 | 109.2237 |
| KHA | province_seat | Khánh Hòa | Bắc Trung Bộ & DH miền Trung | 12.2451 | 109.1943 |
| LDG | province_seat | Lâm Đồng | Tây Nguyên | 11.9465 | 108.4419 |
| DLK | province_seat | Đắk Lắk | Tây Nguyên | 12.6675 | 108.0378 |
| HCM | province_seat | TP. Hồ Chí Minh | Đông Nam Bộ | 10.8230 | 106.6296 |
| DNI | province_seat | Đồng Nai | Đông Nam Bộ | 10.9447 | 106.8243 |
| TNH | province_seat | Tây Ninh | Đông Nam Bộ | 10.5359 | 106.4137 |
| CTO | province_seat | Cần Thơ | Đồng bằng sông Cửu Long | 10.0371 | 105.7883 |
| VLG | province_seat | Vĩnh Long | Đồng bằng sông Cửu Long | 10.2537 | 105.9722 |
| DTP | province_seat | Đồng Tháp | Đồng bằng sông Cửu Long | 10.3600 | 106.3600 |
| CMU | province_seat | Cà Mau | Đồng bằng sông Cửu Long | 9.1768 | 105.1524 |
| AGG | province_seat | An Giang | Đồng bằng sông Cửu Long | 10.0124 | 105.0809 |
| OAQ7441 | openaq_station | Hà Nội | Đồng bằng sông Hồng | 21.0219 | 105.8188 |
| OAQ2161292 | openaq_station | Hà Nội | Đồng bằng sông Hồng | 21.0152 | 105.7999 |

Danh sách tỉnh theo đơn vị hành chính sau sắp xếp từ 01/07/2025. **Còn thiếu Ninh Bình:** lần tra toạ độ đầu chọn nhầm một địa danh trùng tên ở Đà Nẵng (15,70°N; 108,02°E); các tệp tải theo toạ độ sai được cách ly trong `_quarantine/` (xem `_quarantine/README.md`). Toạ độ đúng (OpenStreetMap node 369486919: 20,2545°N; 105,9765°E) đã có trong `src/config.py`; chạy `tai_bo_sung_ninh_binh.bat` để tải bổ sung.

### 2.5. Bản đồ nền

`basemap/ne_10m_admin_0_countries_vnm.geojson`: Natural Earth 1:10m, góc nhìn Việt Nam (thể hiện Hoàng Sa, Trường Sa); manifest ghi URL và SHA-256.

## 3. Dữ liệu đã xử lý (`data/processed`)

Sinh lại được bằng `run_all.sh --clean` từ `data/raw`. Bảng Parquet:

| Tệp | Số dòng | Số cột | Khoảng thời gian | Dung lượng |
|---|---:|---:|---|---:|
| `cams_daily.parquet` | 55.685 | 22 | 05/08/2022 → 12/12/2026 | 258,0 KB |
| `cams_hourly.parquet` | 1.339.800 | 13 | 01/08/2022 → 13/12/2026 | 6,6 MB |
| `forecast_rolling_2161292.parquet` | 439 | 28 | 22/09/2024 → 08/12/2026 | 117,5 KB |
| `forecast_rolling_4946812.parquet` | 233 | 28 | 21/03/2026 → 09/12/2026 | 71,8 KB |
| `pm25_daily.parquet` | 4.644 | 20 | 09/11/2016 → 09/12/2026 | 130,5 KB |
| `pm25_hourly.parquet` | 111.387 | 18 | 09/11/2016 → 09/12/2026 | 1,6 MB |
| `weather_daily.parquet` | 57.125 | 15 | 10/11/2016 → 06/12/2026 | 2,1 MB |
| `weather_hourly.parquet` | 1.371.840 | 18 | 09/11/2016 → 07/12/2026 | 16,4 MB |

Các tệp kết quả khác (JSON/CSV/GeoJSON): `GD1_sang_loc_tram_2161306_4946812.json`, `basemap_vn_region.geojson`, `gd1_cams_vs_station.csv`, `gd1_grid_cells_cams.csv`, `gd1_grid_cells_weather.csv`, `gd1_quality_summary.json`, `gd2_numbers.json`, `gd3_cams_rank_2025.csv`, `gd3_clean_summary.json`, `gd3_eda.json`, `gd3_masking_summary.csv`, `gd3_missing.json`, `gd3_model.json`, `gd4_accessibility.json`, `gd5_docx_refs.json`, `gd5_integrity.json`, `gd5_integrity_before.json`, `gd5_latex.json`, `gd5_numbers.json`, `gd5_requirements.json`, `pytest_report.xml`.
Trong đó `gd2_numbers.json`, `gd5_numbers.json` là nguồn của mọi con số trong báo cáo và slide; `gd3_*.json` là kết quả EDA, dữ liệu thiếu và mô hình; `gd5_requirements.json` là bảng đối chiếu yêu cầu; `gd5_integrity*.json` là kết quả kiểm tra toàn vẹn dữ liệu thô.

### 3.1. Từ điển dữ liệu đã xử lý

Nguồn: `data_dictionary/processed_data_dictionary.csv` (dữ liệu thô: `raw_data_dictionary.csv`; bảng dự báo: `forecast_data_dictionary.csv`).

#### `pm25_hourly`

| Biến | Kiểu dữ liệu | Thang đo | Đơn vị | Mô tả | % thiếu |
|---|---|---|---|---|---:|
| `station` | int64 | định danh | – | Mã trạm OpenAQ | 0.0 |
| `time` | datetime64[ns, Asia/Ho_Chi_Minh] | thời gian | giờ, UTC+7 | Giờ BẮT ĐẦU của khoảng đo 1 giờ | 0.0 |
| `n_records` | int64 | tỉ lệ | bản ghi | Số bản ghi gốc trong giờ | 0.0 |
| `n_code` | int64 | tỉ lệ | bản ghi | Số bản ghi là mã thiếu −999/−9999 | 0.0 |
| `n_neg` | int64 | tỉ lệ | bản ghi | Số bản ghi âm thật | 0.0 |
| `pm25_raw_mean` | float64 | tỉ lệ | µg/m³ | Giá trị giờ trước khi loại (trung vị/TB mẫu hợp lệ) | 27.65 |
| `n_valid_samples` | int64 | tỉ lệ | mẫu | Số mẫu hợp lệ trong giờ | 0.0 |
| `flag_missing_code` | bool | định danh (nhị phân) | – | Giờ chỉ có mã thiếu | 0.0 |
| `flag_negative` | bool | định danh (nhị phân) | – | Giờ chỉ có giá trị âm | 0.0 |
| `flag_incomplete` | bool | định danh (nhị phân) | – | Dữ liệu dưới giờ không đủ ≥ 75 % mẫu | 0.0 |
| `flag_implausible` | bool | định danh (nhị phân) | – | > 1000 µg/m³ | 0.0 |
| `pm25` | float64 | tỉ lệ | µg/m³ | PM2.5 giờ dùng cho phân tích (đã loại mã thiếu, âm, phi lý) | 29.46 |
| `flag_stuck` | bool | định danh (nhị phân) | – | Thuộc chuỗi ≥ 4 giờ cùng giá trị (chỉ đánh dấu) | 0.0 |
| `flag_hampel` | bool | định danh (nhị phân) | – | Ngoại lai Hampel 24 giờ, k = 6 (chỉ đánh dấu) | 0.0 |
| `gap_len_h` | int64 | tỉ lệ | giờ | Độ dài khoảng trống chứa giờ này | 0.0 |
| `pm25_interp` | float64 | tỉ lệ | µg/m³ | pm25 + nội suy tuyến tính khoảng trống ≤ 3 giờ | 26.68 |
| `flag_interpolated` | bool | định danh (nhị phân) | – | Giá trị được nội suy | 0.0 |
| `native_step_min` | float64 | tỉ lệ | phút | Bước ghi gốc của trạm | 0.0 |

#### `pm25_daily`

| Biến | Kiểu dữ liệu | Thang đo | Đơn vị | Mô tả | % thiếu |
|---|---|---|---|---|---:|
| `date` | datetime64[ns] | thời gian | ngày, UTC+7 | Ngày lịch Việt Nam | 0.0 |
| `n_hours` | int64 | tỉ lệ | giờ | Số giờ có dữ liệu trong ngày | 0.0 |
| `pm25_obs_mean` | float64 | tỉ lệ | µg/m³ | TB giờ quan sát trong ngày (mọi n_hours) | 20.31 |
| `pm25_max_h` | float64 | tỉ lệ | µg/m³ | Giá trị giờ lớn nhất trong ngày | 20.31 |
| `n_flag_hampel` | float64 | tỉ lệ | giờ | Số giờ có cờ Hampel | 20.31 |
| `n_flag_stuck` | float64 | tỉ lệ | giờ | Số giờ có cờ kẹt | 20.31 |
| `pm25_mean_excl_flagged` | float64 | tỉ lệ | µg/m³ | TB ngày khi loại thêm giờ có cờ (phân tích độ nhạy) | 33.38 |
| `station` | int64 | định danh | – | Mã trạm OpenAQ | 0.0 |
| `valid` | bool | định danh (nhị phân) | – | Ngày có ≥ 18 giờ | 0.0 |
| `pm25_mean` | float64 | tỉ lệ | µg/m³ | TB 24 giờ – chỉ khi valid | 32.97 |
| `year` | int32 | thời gian | năm | Năm | 0.0 |
| `month` | int32 | thời gian | tháng | Tháng | 0.0 |
| `season` | category | định danh (chu kỳ) | – | Đông (12–2), Xuân (3–5), Hè (6–8), Thu (9–11) | 0.0 |
| `dow` | category | thứ tự (chu kỳ) | – | Thứ trong tuần | 0.0 |
| `qcvn_limit` | float64 | tỉ lệ | µg/m³ | Ngưỡng QCVN 24 giờ có hiệu lực ngày đó (50; 45 từ 2026) | 0.0 |
| `exceed_qcvn` | object | định danh (nhị phân) | – | Vượt ngưỡng QCVN có hiệu lực | 32.97 |
| `exceed_qcvn50` | object | định danh (nhị phân) | – | Vượt 50 µg/m³ (so sánh các năm) | 32.97 |
| `exceed_who` | object | định danh (nhị phân) | – | Vượt WHO 15 µg/m³ | 32.97 |
| `muc_nguong` | category | thứ tự | – | ≤ WHO < WHO–QCVN < > QCVN | 32.97 |
| `role` | object | định danh | – | Vai trò trạm theo phương án B+ (primary/demo/descriptive) | 0.0 |

#### `weather_daily`

| Biến | Kiểu dữ liệu | Thang đo | Đơn vị | Mô tả | % thiếu |
|---|---|---|---|---|---:|
| `point_id` | object | định danh | – | Mã điểm Open-Meteo | 0.0 |
| `date` | datetime64[ns] | thời gian | ngày, UTC+7 | Ngày lịch Việt Nam | 0.0 |
| `temperature_2m` | float64 | khoảng | °C | Nhiệt độ 2 m (TB ngày) | 0.0 |
| `relative_humidity_2m` | float64 | tỉ lệ | % | Độ ẩm tương đối (TB ngày) | 0.0 |
| `dew_point_2m` | float64 | khoảng | °C | Điểm sương | 0.0 |
| `precipitation` | float64 | tỉ lệ | mm | Tổng mưa ngày | 0.0 |
| `surface_pressure` | float64 | tỉ lệ | hPa | Áp suất bề mặt | 0.0 |
| `wind_speed_10m` | float64 | tỉ lệ | km/h | Tốc độ gió 10 m (TB vô hướng) | 0.0 |
| `cloud_cover` | float64 | tỉ lệ | % | Mây | 0.0 |
| `shortwave_radiation` | float64 | tỉ lệ | W/m² | Bức xạ sóng ngắn | 0.0 |
| `boundary_layer_height` | float64 | tỉ lệ | m | Độ cao lớp biên (TB ngày) | 11.04 |
| `blh_min` | float64 | tỉ lệ | m | Độ cao lớp biên nhỏ nhất trong ngày | 11.04 |
| `wind_u` | float64 | khoảng | km/h | Thành phần gió Đông–Tây (TB vectơ) | 0.0 |
| `wind_v` | float64 | khoảng | km/h | Thành phần gió Bắc–Nam (TB vectơ) | 0.0 |
| `n_hours` | int64 | tỉ lệ | giờ | Số giờ có dữ liệu trong ngày | 0.0 |

#### `cams_daily`

| Biến | Kiểu dữ liệu | Thang đo | Đơn vị | Mô tả | % thiếu |
|---|---|---|---|---|---:|
| `point_id` | object | định danh | – | Mã điểm Open-Meteo | 0.0 |
| `date` | datetime64[ns] | thời gian | ngày, UTC+7 | Ngày lịch Việt Nam | 0.0 |
| `cams_pm25` | float64 | tỉ lệ | µg/m³ | PM2.5 CAMS TB ngày – DỮ LIỆU MÔ HÌNH | 0.0 |
| `n_hours` | int64 | tỉ lệ | giờ | Số giờ có dữ liệu trong ngày | 0.0 |
| `province` | object | định danh | – | Tỉnh/thành (sau 01/07/2025) | 0.0 |
| `region` | object | định danh | – | Vùng | 0.0 |
| `kind` | object | định danh | – | province_seat | openaq_station | 0.0 |
| `lat` | float64 | không gian | độ | Vĩ độ | 0.0 |
| `lon` | float64 | không gian | độ | Kinh độ | 0.0 |
| `cell_group` | int64 | định danh | – | Nhóm ô CAMS (chuỗi trùng hệt) | 0.0 |
| `shared_cell` | bool | định danh (nhị phân) | – | Điểm dùng chung ô CAMS | 0.0 |
| `shares_with_province` | object | định danh | – | Tỉnh dùng chung ô | 77.14 |
| `year` | int32 | thời gian | năm | Năm | 0.0 |
| `month` | int32 | thời gian | tháng | Tháng | 0.0 |
| `season` | category | định danh (chu kỳ) | – | Đông (12–2), Xuân (3–5), Hè (6–8), Thu (9–11) | 0.0 |
| `dow` | category | thứ tự (chu kỳ) | – | Thứ trong tuần | 0.0 |
| `qcvn_limit` | float64 | tỉ lệ | µg/m³ | Ngưỡng QCVN 24 giờ có hiệu lực ngày đó (50; 45 từ 2026) | 0.0 |
| `exceed_qcvn` | bool | định danh (nhị phân) | – | Vượt ngưỡng QCVN có hiệu lực | 0.0 |
| `exceed_qcvn50` | bool | định danh (nhị phân) | – | Vượt 50 µg/m³ (so sánh các năm) | 0.0 |
| `exceed_who` | bool | định danh (nhị phân) | – | Vượt WHO 15 µg/m³ | 0.0 |
| `muc_nguong` | category | thứ tự | – | ≤ WHO < WHO–QCVN < > QCVN | 0.0 |
| `source` | object | định danh | – | Nguồn – luôn ghi 'mô hình' cho CAMS | 0.0 |

## 4. Kiểm tra toàn vẹn

- `raw_checksums_reference.csv` chứa SHA-256 của 5.104 tệp trong `data/raw`, chụp lúc tải. Lệnh `python -m src.integrity --after` so lại toàn bộ.
- `SHA256SUMS.txt` chứa SHA-256 của mọi tệp trong gói này. Kiểm tra trên Linux/macOS: `cd pm25vn && sha256sum -c data/SHA256SUMS.txt`.

## 5. Giấy phép và trích dẫn nguồn

| Nguồn | Giấy phép | Ghi nguồn |
|---|---|---|
| OpenAQ (AWS Open Data) | tuỳ nhà cung cấp dữ liệu (theo OpenAQ registry); các trạm thuộc mạng Hà Nội không ghi giấy phép | OpenAQ, https://openaq.org |
| Open-Meteo Historical Weather | CC BY 4.0 | Open-Meteo.com; ERA5 (Copernicus Climate Change Service) |
| Open-Meteo Air Quality (CAMS) | CC BY 4.0 | Open-Meteo.com; Copernicus Atmosphere Monitoring Service |
| Natural Earth | Public Domain | Natural Earth, https://www.naturalearthdata.com |

## 6. Lưu ý khi dùng

- Thời gian trong `data/processed` là UTC+7 (giờ Việt Nam); trong `data/raw/openmeteo` là UTC.
- Dữ liệu là tĩnh, không phải thời gian thực: số đo mới nhất ngày 2026-12-08 (trạm 2161292), 2026-12-09 (trạm 4946812).
- Ngưỡng QCVN 24 giờ: 50 µg/m³ đến 31/12/2025, 45 µg/m³ từ 01/01/2026; WHO 2021: 15 µg/m³.

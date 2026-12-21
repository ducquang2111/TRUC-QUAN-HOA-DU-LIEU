"""Cấu hình chung của đồ án PM2.5 Việt Nam.

Mọi ngưỡng/nguồn đều kèm đường dẫn để kiểm tra lại. Không chứa số liệu đo.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Source"
DATA = ROOT / "Data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
DICTIONARY = DATA / "data_dictionary"
APP = ROOT / "App"
FIGURES = ROOT / "Figures"
REPORTS = ROOT / "Reports"
NOTEBOOKS = ROOT / "Notebooks"
TESTS = ROOT / "Tests"

SEED = 42
LOCAL_TZ = "Asia/Ho_Chi_Minh"  # UTC+7, không có giờ mùa hè

# ---------------------------------------------------------------------------
# OpenAQ – kho lưu trữ công khai trên AWS Open Data
# Tài liệu: https://docs.openaq.org/aws/about
# Registry : https://registry.opendata.aws/openaq/  (License: "Varies, depends on data provider")
# ---------------------------------------------------------------------------
OPENAQ_BUCKET_URL = "https://openaq-data-archive.s3.amazonaws.com"
OPENAQ_PREFIX = "records/csv.gz/locationid={loc}/"
OPENAQ_STATIONS = {
    7441: "Hanoi (ĐSQ Hoa Kỳ) – AirNow; 10/11/2016–09/04/2025; dữ liệu giờ",
    2161292: "Số 46, phố Lưu Quang Vũ – Hanoi Air Quality Monitoring Network; từ 29/01/2024; dữ liệu giờ",
    4946812: "Công viên Nhân Chính – Khuất Duy Tiến – Hanoi Air Quality Monitoring Network; từ 03/07/2025; mẫu 5 phút",
}
# Đã sàng lọc và LOẠI (GĐ1): 2161306 Minh Khai – Bắc Từ Liêm (trượt C1, C2, C3).

# Vai trò trạm – phương án B+ (duyệt 13/12/2026). Code GĐ3–4 PHẢI đọc từ đây:
#  - mỗi trạm một mô hình riêng; sai số KHÔNG gộp giữa các trạm;
#  - mọi nơi hiển thị trạm "demo" phải kèm `caveat`.
STATION_ROLES = {
    2161292: {"role": "primary", "label": "Đánh giá dự báo chính (hồi cứu)",
              "caveat": "Trượt C3 (dữ liệu thưa từ 12/2025) – chỉ đánh giá hồi cứu."},
    4946812: {"role": "demo", "label": "Trình diễn dự báo hiện hành",
              "caveat": ("Trạm KHÔNG đạt C1, C2; được thêm SAU KHI xem dữ liệu; loại thiết bị chưa xác minh "
                         "(OpenAQ: Reference grade; aqicn: hậu tố KK); hồ sơ giờ có dao động chu kỳ ~6 giờ bất thường (GĐ3). "
                         "Cỡ mẫu nhỏ – sai số chỉ mang tính tham khảo.")},
    7441: {"role": "descriptive", "label": "Phân tích mô tả lịch sử 2016–2025",
           "caveat": "Ngừng dữ liệu 09/04/2025."},
}
# Ngưỡng sàng lọc trạm – giữ nguyên trong mọi báo cáo, không điều chỉnh sau khi xem dữ liệu.
SCREEN_C1_MIN_PAIRS = 365
SCREEN_C2_MIN_DAYS_PER_MONTH = 10
SCREEN_C3_MIN_SHARE_RECENT = 0.5
SCREEN_C3_WINDOW_DAYS = 180

# ---------------------------------------------------------------------------
# Open-Meteo
#  - Thời tiết lịch sử (ERA5/ERA5-Land...): https://open-meteo.com/en/docs/historical-weather-api
#  - Chất lượng không khí CAMS: https://open-meteo.com/en/docs/air-quality-api
#    CAMS global: 0,4° (~45 km); tài liệu ghi bước 3 giờ nhưng API trả giá trị MỖI GIỜ (kiểm tra GĐ1);
#    từ 08/2022 => DỮ LIỆU MÔ HÌNH, không phải đo đạc.
#  - Giấy phép: CC BY 4.0; phải ghi nguồn Open-Meteo và CAMS.
# ---------------------------------------------------------------------------
OM_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OM_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OM_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

WEATHER_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
    "shortwave_radiation",
    "boundary_layer_height",  # nếu API không hỗ trợ, script sẽ ghi log và bỏ biến này
]
CAMS_VARS = ["pm2_5", "pm10"]
CAMS_START = "2022-08-01"  # theo tài liệu Open-Meteo; sẽ kiểm tra lại bằng dữ liệu thực tải về
WEATHER_START = "2015-01-01"  # sẽ cắt theo thời gian phủ thực tế của trạm OpenAQ

# ---------------------------------------------------------------------------
# 34 đơn vị hành chính cấp tỉnh theo Nghị quyết 202/2025/QH15 (hiệu lực từ 01/07/2025).
# "seat_query": tên đô thị đặt trung tâm hành chính – dùng để geocode (GeoNames qua
# Open-Meteo). Toạ độ KHÔNG gõ tay; được lấy tự động và lưu phản hồi gốc vào Data/raw.
# Nguồn danh sách & tỉnh lỵ: https://www.sggp.org.vn/...-post790508.html ;
# văn bản gốc: https://vbpl.vn/TW/Lists/vbpq/Attachments/179501/202_2025_QH15_648951.doc
# region: vùng kinh tế - xã hội (dùng để so sánh theo khu vực – User Story 1)
# ---------------------------------------------------------------------------
PROVINCES = [
    # (id, tên đơn vị, tỉnh lỵ để geocode – chuỗi hoặc tuple các tên thử lần lượt, vùng)
    # Ứng viên chỉ được nhận khi admin1 (GeoNames) khớp tên tỉnh mới – tránh lỗi trùng tên địa danh.
    ("HNI", "Hà Nội", "Hà Nội", "Đồng bằng sông Hồng"),
    ("HUE", "Huế", "Huế", "Bắc Trung Bộ & DH miền Trung"),
    ("LCU", "Lai Châu", "Lai Châu", "Trung du & miền núi phía Bắc"),
    ("DBN", "Điện Biên", "Điện Biên Phủ", "Trung du & miền núi phía Bắc"),
    ("SLA", "Sơn La", "Sơn La", "Trung du & miền núi phía Bắc"),
    ("LSN", "Lạng Sơn", "Lạng Sơn", "Trung du & miền núi phía Bắc"),
    ("QNH", "Quảng Ninh", "Hạ Long", "Đồng bằng sông Hồng"),
    ("THA", "Thanh Hóa", "Thanh Hóa", "Bắc Trung Bộ & DH miền Trung"),
    ("NAN", "Nghệ An", "Vinh", "Bắc Trung Bộ & DH miền Trung"),
    ("HTH", "Hà Tĩnh", "Hà Tĩnh", "Bắc Trung Bộ & DH miền Trung"),
    ("CBG", "Cao Bằng", "Cao Bằng", "Trung du & miền núi phía Bắc"),
    ("TQG", "Tuyên Quang", "Tuyên Quang", "Trung du & miền núi phía Bắc"),
    ("LCI", "Lào Cai", "Yên Bái", "Trung du & miền núi phía Bắc"),
    ("TNN", "Thái Nguyên", "Thái Nguyên", "Trung du & miền núi phía Bắc"),
    ("PTO", "Phú Thọ", "Việt Trì", "Trung du & miền núi phía Bắc"),
    ("BNH", "Bắc Ninh", "Bắc Giang", "Đồng bằng sông Hồng"),
    ("HYN", "Hưng Yên", "Hưng Yên", "Đồng bằng sông Hồng"),
    ("HPG", "Hải Phòng", "Hải Phòng", "Đồng bằng sông Hồng"),
    ("NBH", "Ninh Bình", ("Ninh Bình", "Thành Phố Ninh Bình", "Hoa Lư"), "Đồng bằng sông Hồng"),   # toạ độ cố định: FIXED_SEATS
    ("QTI", "Quảng Trị", "Đồng Hới", "Bắc Trung Bộ & DH miền Trung"),
    ("DNG", "Đà Nẵng", "Đà Nẵng", "Bắc Trung Bộ & DH miền Trung"),
    ("QNI", "Quảng Ngãi", "Quảng Ngãi", "Bắc Trung Bộ & DH miền Trung"),
    ("GLI", "Gia Lai", "Quy Nhơn", "Tây Nguyên"),
    ("KHA", "Khánh Hòa", "Nha Trang", "Bắc Trung Bộ & DH miền Trung"),
    ("LDG", "Lâm Đồng", "Đà Lạt", "Tây Nguyên"),
    ("DLK", "Đắk Lắk", "Buôn Ma Thuột", "Tây Nguyên"),
    ("HCM", "TP. Hồ Chí Minh", "Ho Chi Minh City", "Đông Nam Bộ"),
    ("DNI", "Đồng Nai", "Biên Hòa", "Đông Nam Bộ"),
    ("TNH", "Tây Ninh", "Tân An", "Đông Nam Bộ"),
    ("CTO", "Cần Thơ", "Cần Thơ", "Đồng bằng sông Cửu Long"),
    ("VLG", "Vĩnh Long", "Vĩnh Long", "Đồng bằng sông Cửu Long"),
    ("DTP", "Đồng Tháp", "Mỹ Tho", "Đồng bằng sông Cửu Long"),
    ("CMU", "Cà Mau", "Cà Mau", "Đồng bằng sông Cửu Long"),
    ("AGG", "An Giang", "Rạch Giá", "Đồng bằng sông Cửu Long"),
]
assert len(PROVINCES) == 34

# ---------------------------------------------------------------------------
# Ngưỡng PM2.5 trung bình 24 giờ (µg/m³)
# QCVN 05:2023/BTNMT, Bảng 1 (ban hành kèm Thông tư 01/2023/TT-BTNMT ngày 13/03/2023):
#   PM2.5 TB 24h = 50; 45 (*) "áp dụng từ ngày 01 tháng 01 năm 2026"; TB năm = 25.
#   Văn bản: https://tnmt.langson.gov.vn/upload/105376/20240404/01-btnmt-qc05_22dbf.pdf
#   Lưu ý đơn vị trong QCVN là µg/Nm³ (điều kiện chuẩn) – dữ liệu trạm/CAMS ở µg/m³
#   điều kiện thực; khác biệt được nêu trong phần hạn chế.
# WHO Global AQG 2021: PM2.5 TB 24h = 15; TB năm = 5.
# ---------------------------------------------------------------------------
QCVN_24H_BEFORE_2026 = 50.0
QCVN_24H_FROM_2026 = 45.0
QCVN_SWITCH_DATE = "2026-01-01"
QCVN_ANNUAL = 25.0
WHO_24H = 15.0
WHO_ANNUAL = 5.0

MIN_HOURS_PER_DAY = 18  # trung bình ngày chỉ hợp lệ khi >= 18 giờ có dữ liệu
MAX_INTERP_GAP_H = 3    # chỉ nội suy khoảng trống <= 3 giờ


def qcvn_24h_limit(date) -> float:
    """Ngưỡng QCVN 24h áp dụng cho ngày `date` (Timestamp/str, giờ địa phương)."""
    import pandas as pd

    return QCVN_24H_FROM_2026 if pd.Timestamp(date) >= pd.Timestamp(QCVN_SWITCH_DATE) else QCVN_24H_BEFORE_2026


# Tỉnh lỵ dùng TOẠ ĐỘ CỐ ĐỊNH thay vì geocode (tên trùng với địa danh tỉnh khác làm geocode chọn nhầm).
# Ninh Bình: GeoNames trả về thôn "Ninh Bình" ở Đà Nẵng (15,70; 108,02). Toạ độ dưới đây là nút OpenStreetMap 369486919
# "Ninh Bình" (place=city, admin_centre của Tỉnh Ninh Bình) – https://www.openstreetmap.org/node/369486919
FIXED_SEATS = {"NBH": {"lat": 20.2545, "lon": 105.9765, "source": "OpenStreetMap node 369486919 (admin_centre Tỉnh Ninh Bình)"}}

# Thông tin nhóm (trang bìa báo cáo, slide, dashboard). Sửa ở đây rồi chạy lại run_all.
STUDENTS = [("Nguyễn Quốc Kỳ", "3123580020"), ("Nguyễn Hiếu Ngân", "3123580027"),
            ("Nguyễn Đức Quang", "3123580037"), ("Trần Đoàn Phương Quyên", "3123580039")]
LECTURER = "TS. Vũ Ngọc Thanh Sang"
STUDENT_NAME = ", ".join(n for n, _ in STUDENTS)
STUDENT_ID = ", ".join(i for _, i in STUDENTS)
STUDENT_INFO = {"name": STUDENT_NAME, "id": STUDENT_ID, "members": [{"name": n, "id": i} for n, i in STUDENTS], "lecturer": LECTURER}

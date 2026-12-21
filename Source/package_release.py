"""Đóng gói bản nộp thành HAI tệp zip: mã nguồn và dữ liệu, mỗi gói có README chi tiết.

    python -m Source.package_release            # -> dist/PM25VN_MaNguon.zip, dist/PM25VN_DuLieu.zip

Cả hai gói có chung thư mục gốc `pm25vn/`: giải nén cả hai vào cùng một chỗ là được dự án đầy đủ.
Mọi con số trong hai README (số tệp, dung lượng, số dòng, khoảng thời gian, SHA-256) được tính từ chính các tệp lúc đóng gói.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

from Source.config import DATA, LECTURER, ROOT, STUDENTS
from Source.run_all import FINAL, steps

DIST = ROOT / "dist"
TOP = "pm25vn"
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".ipynb_checkpoints"}
# Gói mã nguồn chỉ gồm phần chạy (xử lý, mô hình, dashboard, kiểm thử); không kèm phần dựng LaTeX.
LATEX_ONLY = {"Source/build_latex.py", "Source/build_latex_report.py", "Source/build_latex_slides.py", "Source/latex_common.py",
              "Source/build_seminar.py", "Source/seminar_data.py"}
LATEX_DIRS = ("Source/assets/fonts/",)

SOURCE_FILES = ["README.md", "GITHUB_SETUP.md", "CAU_HOI_BAO_VE.md", "requirements.txt",
                "package.json", "package-lock.json", "Reports/NHAT_KY_QUYET_DINH.md",
                "Reports/GD1_KE_HOACH.md", "Reports/GD1_DOI_CHIEU_DE_BAI.md", "Content/Final Project.docx"]
SOURCE_DIRS = ["Source", "Tests", "App", "Notebooks"]
DATA_ITEMS = ["Data/README.md", "Data/RAW_INVENTORY.md", "Data/raw", "Data/processed", "Data/data_dictionary", "Data/raw_checksums_reference.csv"]

MODULES = {
    "config.py": "Cấu hình chung: trạm, tỉnh, ngưỡng WHO/QCVN, tiêu chí C1–C3, vai trò trạm, seed, thông tin nhóm.",
    "download_openaq.py": "Tải số đo PM2.5 từ kho lưu trữ công khai OpenAQ trên AWS, ghi manifest kèm SHA-256.",
    "download_openmeteo.py": "Tra toạ độ tỉnh lỵ, tải thời tiết tái phân tích và PM2.5 CAMS (mô hình) từ Open-Meteo.",
    "download_basemap.py": "Tải bản đồ nền Natural Earth (góc nhìn Việt Nam) và kiểm tra SHA-256.",
    "integrity.py": "Kiểm tra Data/raw không bị sửa: so mọi tệp với Data/raw_checksums_reference.csv.",
    "quality_report.py": "Báo cáo chất lượng dữ liệu thô của từng trạm (GĐ1).",
    "data_dictionary.py": "Sinh từ điển dữ liệu thô, đã xử lý và dự báo.",
    "clean.py": "Làm sạch: đổi giờ về UTC+7, tách mã thiếu, gắn cờ Hampel và cờ kẹt, tính trung bình ngày (≥ 18 giờ).",
    "missing.py": "Phân tích dữ liệu thiếu: kiểm định cơ chế, thí nghiệm che giả so sánh cách lấp.",
    "uncertainty.py": "Bootstrap khối chuyển động (ℓ = 14 ngày, B = 1000) dùng chung cho mọi khoảng tin cậy.",
    "eda.py": "Phân tích khám phá: phân phối, mùa, giờ, thứ, tháng, năm, phân rã chuỗi, tương quan thời tiết, CAMS.",
    "model.py": "Dự báo D+1: persistence, LightGBM phân vị, kiểm định rolling-origin, hiệu chỉnh CQR.",
    "accessibility.py": "Mô phỏng thang xám và ba dạng mù màu, tính ΔE và độ tương phản.",
    "style.py": "Bảng màu HSL và kiểu vẽ dùng chung cho mọi hình.",
    "dash_data.py": "Lớp dữ liệu của dashboard (không phụ thuộc giao diện, có kiểm thử).",
    "dash_figs.py": "Lớp hình vẽ Plotly của dashboard.",
    "build_web.py": "Xuất App/data.js cho dashboard web tĩnh.",
    "screenshots.py": "Chụp màn hình dashboard bằng Playwright + Chrome.",
    "figures_gd2.py": "Hình cho báo cáo giữa kỳ.",
    "figures_gd5.py": "Hình bổ sung cho báo cáo tổng kết (quy trình, trước/sau).",
    "gd2_numbers.py": "Gom số liệu cho báo cáo giữa kỳ (Data/processed/gd2_numbers.json).",
    "gd5_numbers.py": "Gom số liệu cho báo cáo tổng kết (Data/processed/gd5_numbers.json).",
    "report_gd3.py": "Báo cáo Markdown kết quả GĐ3.",
    "report_gd4.py": "Báo cáo Markdown dashboard GĐ4.",
    "build_notebooks.py": "Sinh notebook GĐ3.",
    "build_qa.py": "Sinh bộ câu hỏi bảo vệ (CAU_HOI_BAO_VE.md).",
    "requirements_check.py": "Bảng đối chiếu yêu cầu – vị trí đáp ứng – trạng thái, chấm tự động.",
    "build_midterm_docx.js": "Báo cáo giữa kỳ .docx (docx-js).",
    "build_midterm_pptx.js": "Slide giữa kỳ .pptx (pptxgenjs).",
    "build_final_docx.js": "Báo cáo cuối kỳ .docx (docx-js).",
    "latex_common.py": "Hàm dùng chung cho LaTeX: định dạng số kiểu Việt, bảng, hình, tài liệu tham khảo, chèn «biểu thức».",
    "build_latex_report.py": "Mã nguồn LaTeX của báo cáo tổng kết.",
    "build_latex_slides.py": "Mã nguồn Beamer của slide thuyết minh.",
    "build_latex.py": "Chuẩn bị hình, sinh .tex và biên dịch XeLaTeX báo cáo + slide thuyết minh.",
    "seminar_data.py": "Xuất dữ liệu CSV cho các biểu đồ pgfplots của slide báo cáo đồ án.",
    "build_seminar.py": "Slide báo cáo đồ án \"Hạ độ cao qua lớp bụi\" (Beamer + pgfplots), xuất PDF và PPTX.",
    "run_all.py": "Chạy lại toàn bộ dự án từ Data/raw, so dấu vân tay kết quả với lần chạy trước.",
    "package_release.py": "Đóng gói hai tệp zip mã nguồn và dữ liệu (tệp này).",
}
TESTS = {
    "test_clean_logic.py": "quy tắc làm sạch: mã thiếu, giờ bắt đầu, ngưỡng 18 giờ",
    "test_quality_logic.py": "các phép đếm trong báo cáo chất lượng",
    "test_station_roles.py": "vai trò trạm và điều kiện B+ (4946812 chỉ trình diễn, không gộp sai số)",
    "test_cams_logic.py": "nhận diện tỉnh dùng chung ô lưới CAMS",
    "test_model_leakage.py": "chống rò rỉ: đặc trưng không đổi khi thay dữ liệu sau 20:00 bằng 10^6",
    "test_dashboard.py": "lớp dữ liệu dashboard",
    "test_web_logic.py": "logic lọc của dashboard web khớp với Python",
}


def size_h(n: float) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024
    return f"{n:.1f} TB"


def vi(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def files_under(p: Path):
    if p.is_file():
        yield p
        return
    for f in sorted(p.rglob("*")):
        if f.is_file() and f.name != ".DS_Store" and not (set(f.relative_to(ROOT).parts) & SKIP_DIRS):
            yield f


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stat(p: Path) -> tuple[int, int]:
    fs = list(files_under(p))
    return len(fs), sum(f.stat().st_size for f in fs)


def team_lines() -> str:
    return "\n".join(f"| {n} | {i} |" for n, i in STUDENTS)


# ------------------------------------------------------------------ README mã nguồn
def readme_source(src_files: list[Path]) -> str:
    n_py = sum(1 for f in src_files if f.suffix == ".py")
    n_js = sum(1 for f in src_files if f.suffix == ".js" and "App/vendor" not in f.as_posix() and "node_modules" not in f.as_posix())
    loc = 0
    for f in src_files:
        if f.suffix in (".py", ".js") and "vendor" not in f.parts and f.name != "data.js":
            loc += sum(1 for _ in open(f, encoding="utf-8", errors="ignore"))
    mods = "\n".join(f"| `Source/{k}` | {v} |" for k, v in MODULES.items() if (ROOT / "Source" / k).exists() and f"Source/{k}" not in LATEX_ONLY)
    tests = "\n".join(f"| `Tests/{k}` | {v} |" for k, v in TESTS.items() if (ROOT / "Tests" / k).exists())
    def show(cmd):
        out = ["python" if "python" in c else c.replace(str(ROOT) + "/", "") for c in cmd]
        return " ".join(out)
    run_steps = [(n, c) for n, c in steps(True, True) + FINAL if not any(m in " ".join(c) for m in ("Source.build_latex", "Source.build_seminar"))]
    st = "\n".join(f"| {i} | {name} | `{show(cmd)}` |" for i, (name, cmd) in enumerate(run_steps, 1))
    return f"""# PM2.5 Việt Nam – Gói mã nguồn

**Đề tài:** Trực quan hoá và dự báo ngắn hạn PM2.5 tại Việt Nam: hỗ trợ quản lý môi trường và cảnh báo sức khoẻ cộng đồng
**Học phần:** Trực quan hoá dữ liệu, Khoa Toán ứng dụng · **GVHD:** {LECTURER}
**Đóng gói lúc:** {datetime.now().strftime("%H:%M %d/%m/%Y")}

| Thành viên | MSSV |
|---|---|
{team_lines()}

Gói này chứa mã nguồn để **chạy** dự án: tải và làm sạch dữ liệu, phân tích, mô hình dự báo, dashboard, kiểm thử và kịch bản chạy.
Phần dựng báo cáo và slide bằng LaTeX không nằm trong gói này; `run_all` tự bỏ qua các bước đó.
{n_py} tệp Python, {n_js} tệp JavaScript, khoảng {vi(loc)} dòng mã. Dữ liệu nằm trong gói riêng **PM25VN_DuLieu.zip**.

## 1. Ghép hai gói

Cả hai gói đều có thư mục gốc `pm25vn/`. Giải nén cả hai vào **cùng một thư mục cha** để có cấu trúc:

```
pm25vn/
├── Source/            mã nguồn xử lý, mô hình, báo cáo (gói mã nguồn)
├── Tests/          kiểm thử tự động (nếu có)
├── App/            dashboard web tĩnh (gói mã nguồn)
├── Notebooks/      notebook GĐ3 (nếu đã tạo)
├── Reports/        tài liệu viết tay: nhật ký quyết định, kế hoạch, đề bài (gói mã nguồn); kết quả chạy cũng ghi vào đây
└── Data/           dữ liệu thô, đã xử lý, từ điển dữ liệu (gói dữ liệu)
```

## 2. Cài đặt

| Thành phần | Phiên bản | Bắt buộc |
|---|---|---|
| Python | 3.11–3.13 | có |
| Node.js | 18 trở lên | có (báo cáo .docx, slide .pptx) |
| Graphviz (`dot`) | bất kỳ | có (sơ đồ quy trình) |
| Google Chrome / Chromium | bất kỳ | để chụp màn hình dashboard |
| pandoc | bất kỳ | để xuất HTML báo cáo GĐ3, GĐ4 |

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
python -m pip install -r requirements.txt
npm install --no-save docx pptxgenjs react react-dom react-icons sharp
```

Seed ngẫu nhiên cố định trong `Source/config.py`; LightGBM chạy chế độ tất định, một luồng.

## 3. Chạy

| Mục đích | Lệnh |
|---|---|
| Dựng lại dữ liệu web từ Parquet và JSON | `python -m Source.build_web` |
| Mở dashboard web tĩnh | mở `App/index.html` bằng trình duyệt (không cần máy chủ) |
| Chạy kiểm thử | `python -m pytest -q Tests` |
| Kiểm tra dữ liệu thô không bị sửa | `python -m Source.integrity --after` |
| Tải lại dữ liệu từ đầu (cần Internet) | `python -m Source.download_openaq` và `python -m Source.download_openmeteo all` |
| Đóng gói lại hai tệp zip | `python -m Source.package_release` |

`run_all` ghi kết quả vào `Data/processed/`, `Figures/`, `Reports/` và `Notebooks/`, rồi so dấu vân tay SHA-256 của các tệp kết quả khoa học với lần chạy trước (`Reports/GD5_NHAT_KY_CHAY_LAI.md`). Vì gói không kèm LaTeX, bảng đối chiếu yêu cầu sẽ ghi ba mục L1–L3 (bản PDF LaTeX) là chưa có.

## 4. Các bước của `run_all`

Quy trình đầy đủ cần bộ Tests và Reports/NHAT_KY_QUYET_DINH.md gốc. Nếu thiếu, chạy từng mô-đun cần dùng.

| # | Bước | Lệnh |
|---:|---|---|
{st}

## 5. Mô-đun trong `Source/`

| Tệp | Chức năng |
|---|---|
{mods}

Thư mục phụ: `Source/vendor/` (tiện ích áp theme .pptx).

## 6. Kiểm thử

| Tệp | Kiểm tra |
|---|---|
{tests}

## 7. Dashboard

- `App/`: bản web tĩnh dùng Plotly.js (CDN, dự phòng `App/vendor/plotly.min.js`). `App/data.js` là dữ liệu đã tổng hợp do `Source/build_web.py` sinh ra; logic lọc được kiểm thử khớp với Python.

## 8. Quy ước bắt buộc của đồ án

- Không sửa `Data/raw`; dữ liệu đã làm sạch ghi vào `Data/processed`.
- Thời gian theo UTC+7, mỗi giờ đánh chỉ số theo giờ **bắt đầu** của khoảng đo.
- PM2.5 CAMS là **dữ liệu mô hình**, luôn được gắn nhãn như vậy.
- Trạm 2161292 là trạm đánh giá dự báo chính (hồi cứu); trạm 4946812 chỉ để trình diễn (không đạt C1, C2, thêm sau khi xem dữ liệu, thiết bị chưa xác minh); hai mô hình riêng, không gộp sai số.
- Mọi con số trong báo cáo, slide do mã sinh ra từ `Data/processed/*.json`.
- Chưa thực hiện kiểm thử với người dùng; báo cáo chỉ kèm kịch bản và phiếu.
"""


# ------------------------------------------------------------------ README dữ liệu
def readme_data() -> str:
    q = json.loads((DATA / "processed" / "gd1_quality_summary.json").read_text(encoding="utf-8"))
    N2 = json.loads((DATA / "processed" / "gd2_numbers.json").read_text(encoding="utf-8"))
    raw = DATA / "raw"
    parts = []
    for sub in ["openaq", "openmeteo/weather", "openmeteo/cams", "openmeteo/geocoding", "basemap", "_quarantine"]:
        n, b = stat(raw / sub)
        parts.append(f"| `Data/raw/{sub}/` | {vi(n)} | {size_h(b)} |")
    n_raw, b_raw = stat(raw)
    st_rows = []
    for loc in sorted((raw / "openaq").glob("locationid=*")):
        sid = loc.name.split("=")[1]
        n, b = stat(loc)
        info = q["openaq"].get(sid, {})
        if info:
            st_rows.append(f"| {sid} | {'; '.join(info.get('location_names', []))} | {info['first_local'][:10]} → {info['last_local'][:10]} | "
                           f"{vi(n)} | {vi(info['n_records'])} | {int(info['native_step_minutes'])} phút | {', '.join(str(int(x)) for x in info.get('sentinel_values_seen', [])) or '–'} |")
        else:
            st_rows.append(f"| {sid} | (bị loại sau sàng lọc GĐ1) | xem `GD1_sang_loc_tram_2161306_4946812.json` | {vi(n)} | – | – | – |")
    pts = pd.read_csv(raw / "openmeteo" / "geocoding" / "points.csv")
    pt_rows = "\n".join(f"| {r.point_id} | {r.kind} | {r.province} | {r.region} | {r.lat:.4f} | {r.lon:.4f} |" for r in pts.itertuples())
    w, c = q["openmeteo"]["weather"], q["openmeteo"]["cams"]
    wvars = ", ".join(k for k in w["units"] if k != "time")
    proc_rows = []
    for f in sorted((DATA / "processed").glob("*.parquet")):
        d = pd.read_parquet(f)
        tcol = next((x for x in ("time", "date", "target_date") if x in d.columns), None)
        rng = f"{pd.to_datetime(d[tcol]).min():%d/%m/%Y} → {pd.to_datetime(d[tcol]).max():%d/%m/%Y}" if tcol else "–"
        proc_rows.append(f"| `{f.name}` | {vi(len(d))} | {len(d.columns)} | {rng} | {size_h(f.stat().st_size)} |")
    other = [f"`{f.name}`" for f in sorted((DATA / "processed").iterdir()) if f.suffix != ".parquet"]
    dd = pd.read_csv(DATA / "data_dictionary" / "processed_data_dictionary.csv", encoding="utf-8-sig")
    dict_tables = []
    for tbl, g in dd.groupby("bang", sort=False):
        rows = "\n".join(f"| `{r.bien}` | {r.kieu_du_lieu} | {r.kieu_bien} | {r.don_vi} | {r.mo_ta} | {r._7} |" for r in g.itertuples())
        dict_tables.append(f"#### `{tbl}`\n\n| Biến | Kiểu dữ liệu | Thang đo | Đơn vị | Mô tả | % thiếu |\n|---|---|---|---|---|---:|\n{rows}\n")
    ref_n = sum(1 for _ in open(DATA / "raw_checksums_reference.csv", encoding="utf-8")) - 1
    return f"""# PM2.5 Việt Nam – Gói dữ liệu

**Đề tài:** Trực quan hoá và dự báo ngắn hạn PM2.5 tại Việt Nam · **GVHD:** {LECTURER}
**Nhóm:** {", ".join(f"{n} ({i})" for n, i in STUDENTS)}
**Đóng gói lúc:** {datetime.now().strftime("%H:%M %d/%m/%Y")}

Gói gồm dữ liệu thô tải từ nguồn công khai (giữ nguyên, không sửa), dữ liệu đã xử lý do mã nguồn sinh ra, và từ điển dữ liệu.
Tổng số dòng dữ liệu thô: **{vi(N2["raw_rows_total"])}**. Giải nén cùng chỗ với gói mã nguồn (cả hai có thư mục gốc `pm25vn/`).

## 1. Cấu trúc

```
pm25vn/Data/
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

## 2. Dữ liệu thô (`Data/raw`)

{vi(n_raw)} tệp, {size_h(b_raw)}.

| Thư mục | Số tệp | Dung lượng |
|---|---:|---:|
{chr(10).join(parts)}

### 2.1. OpenAQ – số đo PM2.5 tại trạm

- **Nguồn:** kho lưu trữ công khai OpenAQ trên AWS Open Data, `s3://openaq-data-archive/records/csv.gz/locationid=<id>/year=<yyyy>/month=<mm>/location-<id>-<yyyymmdd>.csv.gz` (https://registry.opendata.aws/openaq/, https://docs.openaq.org/aws/about).
- **Định dạng:** CSV nén gzip, mỗi tệp một ngày; cột: `location_id, sensors_id, location, datetime, lat, lon, parameter, units, value`.
- **Thời gian:** `datetime` ghi mốc **kết thúc** giờ kèm độ lệch múi giờ; bước làm sạch đổi sang UTC+7 và đánh chỉ số theo giờ bắt đầu.
- **Mã thiếu:** giá trị `-999` hoặc `-9999` trong cột `value` là mã thiếu, không phải số đo.
- **Manifest:** `openaq/manifest_<id>.csv` ghi khoá S3, kích thước, ETag, ngày sửa đổi, SHA-256 và thời điểm tải của từng tệp.

| Trạm | Tên trong nguồn | Khoảng thời gian (UTC+7) | Số tệp | Số bản ghi | Bước gốc | Mã thiếu |
|---|---|---|---:|---:|---|---|
{chr(10).join(st_rows)}

Vai trò: 7441 mô tả lịch sử; 2161292 đánh giá dự báo chính (hồi cứu); 4946812 chỉ trình diễn (không đạt C1, C2, thêm sau khi xem dữ liệu, thiết bị chưa xác minh); 2161306 bị loại.

### 2.2. Open-Meteo – thời tiết tái phân tích

- **Nguồn:** Open-Meteo Historical Weather API (tái phân tích ERA5 và các mô hình liên quan), https://open-meteo.com/en/docs/historical-weather-api.
- **Tệp:** `openmeteo/weather/<điểm>_<năm>.json.gz`, JSON nguyên bản của API kèm khối `_request` ghi tham số yêu cầu.
- **Biến (theo giờ, UTC):** {wvars}.
- **Phạm vi:** {w["n_points"]} điểm, {w["time_min_utc"][:10]} → {w["time_max_utc"][:10]} (UTC), {vi(w["n_rows"])} dòng điểm × giờ.

### 2.3. Open-Meteo Air Quality – PM2.5 CAMS (**dữ liệu mô hình**)

- **Nguồn:** Open-Meteo Air Quality API, mô hình Copernicus Atmosphere Monitoring Service (CAMS global), https://open-meteo.com/en/docs/air-quality-api.
- **Tệp:** `openmeteo/cams/<điểm>_<năm>.json.gz`; biến `pm2_5`, `pm10` theo giờ (UTC).
- **Phạm vi:** {c["n_points"]} điểm, {c["time_min_utc"][:10]} → {c["time_max_utc"][:10]} (UTC), {vi(c["n_rows"])} dòng điểm × giờ.
- **Lưu ý:** đây là giá trị mô phỏng trên lưới thô, không phải số đo. Một số tỉnh dùng chung ô lưới. Đồ án chỉ dùng CAMS để xếp hạng tương đối giữa các tỉnh.

### 2.4. Điểm yêu cầu (`openmeteo/geocoding/points.csv`)

| Mã điểm | Loại | Tỉnh/thành | Vùng | Vĩ độ | Kinh độ |
|---|---|---|---|---:|---:|
{pt_rows}

Danh sách tỉnh theo đơn vị hành chính sau sắp xếp từ 01/07/2025. **Còn thiếu Ninh Bình:** lần tra toạ độ đầu chọn nhầm một địa danh trùng tên ở Đà Nẵng (15,70°N; 108,02°E); các tệp tải theo toạ độ sai được cách ly trong `_quarantine/` (xem `_quarantine/README.md`). Toạ độ đúng (OpenStreetMap node 369486919: 20,2545°N; 105,9765°E) đã có trong `Source/config.py`; xem `Source/download_openmeteo.py` để kiểm tra các điểm trước khi tải bổ sung.

### 2.5. Bản đồ nền

`basemap/ne_10m_admin_0_countries_vnm.geojson`: Natural Earth 1:10m, góc nhìn Việt Nam (thể hiện Hoàng Sa, Trường Sa); manifest ghi URL và SHA-256.

## 3. Dữ liệu đã xử lý (`Data/processed`)

Các bảng dưới đây được tổng hợp từ dữ liệu và kết quả đi kèm. Bảng Parquet:

| Tệp | Số dòng | Số cột | Khoảng thời gian | Dung lượng |
|---|---:|---:|---|---:|
{chr(10).join(proc_rows)}

Các tệp kết quả khác (JSON/CSV/GeoJSON): {", ".join(other)}.
Trong đó `gd2_numbers.json`, `gd5_numbers.json` là nguồn của mọi con số trong báo cáo và slide; `gd3_*.json` là kết quả EDA, dữ liệu thiếu và mô hình; `gd5_requirements.json` là bảng đối chiếu yêu cầu; `gd5_integrity*.json` là kết quả kiểm tra toàn vẹn dữ liệu thô.

### 3.1. Từ điển dữ liệu đã xử lý

Nguồn: `data_dictionary/processed_data_dictionary.csv` (dữ liệu thô: `raw_data_dictionary.csv`; bảng dự báo: `forecast_data_dictionary.csv`).

{chr(10).join(dict_tables)}
## 4. Kiểm tra toàn vẹn

- `raw_checksums_reference.csv` chứa SHA-256 của {vi(ref_n)} tệp trong `Data/raw`, chụp lúc tải. Lệnh `python -m Source.integrity --after` so lại toàn bộ.
- `SHA256SUMS.txt` chứa SHA-256 của mọi tệp trong gói này. Kiểm tra trên Linux/macOS: `cd pm25vn && sha256sum -c Data/SHA256SUMS.txt`.

## 5. Giấy phép và trích dẫn nguồn

| Nguồn | Giấy phép | Ghi nguồn |
|---|---|---|
| OpenAQ (AWS Open Data) | tuỳ nhà cung cấp dữ liệu (theo OpenAQ registry); các trạm thuộc mạng Hà Nội không ghi giấy phép | OpenAQ, https://openaq.org |
| Open-Meteo Historical Weather | CC BY 4.0 | Open-Meteo.com; ERA5 (Copernicus Climate Change Service) |
| Open-Meteo Air Quality (CAMS) | CC BY 4.0 | Open-Meteo.com; Copernicus Atmosphere Monitoring Service |
| Natural Earth | Public Domain | Natural Earth, https://www.naturalearthdata.com |

## 6. Lưu ý khi dùng

- Thời gian trong `Data/processed` là UTC+7 (giờ Việt Nam); trong `Data/raw/openmeteo` là UTC.
- Dữ liệu là tĩnh, không phải thời gian thực: số đo mới nhất ngày {N2["stations"]["2161292"]["last"][:10]} (trạm 2161292), {N2["stations"]["4946812"]["last"][:10]} (trạm 4946812).
- Ngưỡng QCVN 24 giờ: 50 µg/m³ đến 31/12/2025, 45 µg/m³ từ 01/01/2026; WHO 2021: 15 µg/m³.
"""


def add(zf: zipfile.ZipFile, f: Path, arc: str) -> None:
    zf.write(f, arc)


def build() -> dict:
    DIST.mkdir(exist_ok=True)
    out = {}
    # ---- mã nguồn
    src_files = []
    for name in SOURCE_FILES:
        p = ROOT / name
        if p.exists():
            src_files.append(p)
    for d in SOURCE_DIRS:
        src_files += list(files_under(ROOT / d))
    src_files = [f for f in src_files if f.relative_to(ROOT).as_posix() not in LATEX_ONLY
                 and not f.relative_to(ROOT).as_posix().startswith(LATEX_DIRS)]
    zp = DIST / "PM25VN_MaNguon.zip"
    zp.unlink(missing_ok=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr(f"{TOP}/README_MA_NGUON.md", readme_source(src_files))
        for f in src_files:
            add(zf, f, f"{TOP}/{f.relative_to(ROOT).as_posix()}")
    out["source"] = {"zip": str(zp), "files": len(src_files) + 1, "bytes": zp.stat().st_size}
    # ---- dữ liệu
    data_files = []
    for it in DATA_ITEMS:
        if (ROOT / it).exists():
            data_files += list(files_under(ROOT / it))
    sums = "\n".join(f"{sha256(f)}  {f.relative_to(ROOT).as_posix()}" for f in data_files) + "\n"
    zd = DIST / "PM25VN_DuLieu.zip"
    zd.unlink(missing_ok=True)
    with zipfile.ZipFile(zd, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr(f"{TOP}/Data/README_DATA.md", readme_data())
        zf.writestr(f"{TOP}/Data/SHA256SUMS.txt", sums)
        for f in data_files:
            add(zf, f, f"{TOP}/{f.relative_to(ROOT).as_posix()}")
    out["data"] = {"zip": str(zd), "files": len(data_files) + 2, "bytes": zd.stat().st_size}
    return out


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=1))

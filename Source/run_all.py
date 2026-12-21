"""GĐ5 – chạy lại TOÀN BỘ dự án từ dữ liệu thô (không tải lại), đo thời gian, so sánh kết quả với lần trước.

    python -m Source.run_all            # chạy lại, ghi đè kết quả
    python -m Source.run_all --clean    # XOÁ Data/processed, Figures, báo cáo sinh tự động rồi dựng lại từ đầu
Dừng ngay khi một bước lỗi. Nhật ký: Reports/GD5_NHAT_KY_CHAY_LAI.md
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from Source.config import APP, DATA, FIGURES, NOTEBOOKS, PROCESSED, REPORTS, ROOT, TESTS

PY = sys.executable
GENERATED_REPORTS = ["BaoCao_TongKet_PM25.pdf", "Slide_ThuyetMinh_PM25.pdf", "latex_source.zip", "GD1_bao_cao_chat_luong_du_lieu.md", "GD1_sang_loc_tram_2161306_4946812.md", "BaoCao_GiuaKy_PM25.docx",
                     "Slide_GiuaKy_PM25.pptx", "GD3_BAO_CAO_KET_QUA.md", "GD3_BAO_CAO_KET_QUA.html", "GD4_BAO_CAO_DASHBOARD.md",
                     "GD4_BAO_CAO_DASHBOARD.html", "BaoCao_CuoiKy_PM25.docx", "BANG_DOI_CHIEU_YEU_CAU.md"]
# kết quả khoa học dùng để so sánh tái lập (bỏ các trường thời điểm chạy)
FINGERPRINT = ["gd2_numbers.json", "gd3_clean_summary.json", "gd3_missing.json", "gd3_eda.json", "gd3_model.json",
               "gd4_accessibility.json", "gd3_masking_summary.csv", "gd3_cams_rank_2025.csv"]
PREV = DATA / "_ket_qua_lan_truoc"
VOLATILE = {"generated_from", "generated_at", "checked_at", "C", "C_keys", "student"}   # C_keys ghi ngày chạy; student: tên SV   # C: chứa ngày chạy trong nhãn C3


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k not in VOLATILE}
    if isinstance(o, list):
        return [_strip(x) for x in o]
    return o


def fingerprint() -> dict:
    out = {}
    for f in FINGERPRINT:
        p = PROCESSED / f
        if not p.exists():
            continue
        data = json.dumps(_strip(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True).encode() if f.endswith(".json") else p.read_bytes()
        out[f] = hashlib.sha256(data).hexdigest()[:16]
    return out


def steps(has_chrome: bool, has_pandoc: bool) -> list[tuple[str, list[str]]]:
    m = lambda mod, *a: [PY, "-m", mod, *a]  # noqa: E731
    s = [("Kiểm tra toàn vẹn Data/raw (trước)", m("Source.integrity", "--before")),
         ("GĐ1 – báo cáo chất lượng 4 trạm", m("Source.quality_report")),
         ("GĐ1 – sàng lọc 2161306, 4946812", m("Source.quality_report", "--loc", "2161306", "4946812")),
         ("GĐ1 – từ điển dữ liệu thô", m("Source.data_dictionary")),
         ("GĐ2 – hình giữa kỳ", m("Source.figures_gd2")),
         ("GĐ2 – số liệu giữa kỳ", m("Source.gd2_numbers")),
         ("GĐ2 – báo cáo giữa kỳ .docx", ["node", "Source/build_midterm_docx.js"]),
         ("GĐ2 – slide giữa kỳ .pptx", ["node", "Source/build_midterm_pptx.js"]),
         ("GĐ3 – bản đồ nền (kiểm tra SHA-256)", m("Source.download_basemap")),
         ("GĐ3 – làm sạch", m("Source.clean")),
         ("GĐ3 – dữ liệu thiếu", m("Source.missing")),
         ("GĐ3 – EDA", m("Source.eda")),
         ("GĐ3 – mô hình dự báo", m("Source.model")),
         ("GĐ3 – báo cáo", m("Source.report_gd3")),
         ("GĐ3 – notebook", m("Source.build_notebooks"))]
    s.append(("GĐ4 – dữ liệu cho dashboard web (App/data.js)", m("Source.build_web")))
    if has_chrome and (APP / "index.html").is_file():
        s.append(("GĐ4 – chụp màn hình dashboard", m("Source.screenshots")))
    s += [("GĐ4 – mô phỏng xám/mù màu", m("Source.accessibility")),
          ("GĐ4 – báo cáo", m("Source.report_gd4")),
          ("GĐ5 – hình bổ sung", m("Source.figures_gd5")),
          ("Kiểm thử tự động", m("pytest", "-q", "-p", "no:warnings", TESTS.name, f"--junitxml={PROCESSED / 'pytest_report.xml'}")),
          ("Kiểm tra toàn vẹn Data/raw (sau)", m("Source.integrity", "--after")),
          ("GĐ5 – gom số liệu", m("Source.gd5_numbers")),
          ("GĐ5 – 20 câu hỏi bảo vệ", m("Source.build_qa"))]
    if has_pandoc:
        s += [("HTML báo cáo GĐ3", ["pandoc", "Reports/GD3_BAO_CAO_KET_QUA.md", "-o", "Reports/GD3_BAO_CAO_KET_QUA.html", "--standalone",
                                    "--embed-resources", "--resource-path=Reports", "-c", "Source/report.css", "--metadata", "pagetitle=GĐ3 PM2.5"]),
              ("HTML báo cáo GĐ4", ["pandoc", "Reports/GD4_BAO_CAO_DASHBOARD.md", "-o", "Reports/GD4_BAO_CAO_DASHBOARD.html", "--standalone",
                                    "--embed-resources", "--resource-path=Reports", "-c", "Source/report.css", "--metadata", "pagetitle=GĐ4 PM2.5"])]
    return s


FINAL = [("Đối chiếu yêu cầu (lượt 1)", [PY, "-m", "Source.requirements_check"]),
         ("Báo cáo cuối kỳ .docx (lượt 1 – đánh số)", ["node", "Source/build_final_docx.js"]),
         ("Báo cáo cuối kỳ .docx (lượt 2)", ["node", "Source/build_final_docx.js"]),
         ("LaTeX: báo cáo tổng kết + slide (lượt 1)", [PY, "-W", "ignore", "-m", "Source.build_latex"]),
         ("Đối chiếu yêu cầu (lượt 2)", [PY, "-m", "Source.requirements_check"]),
         ("Báo cáo cuối kỳ .docx (bản cuối)", ["node", "Source/build_final_docx.js"]),
         ("LaTeX: báo cáo tổng kết + slide (bản cuối)", [PY, "-W", "ignore", "-m", "Source.build_latex"]),
        ("LaTeX: slide báo cáo đồ án \"Hạ độ cao qua lớp bụi\" (PDF + PPTX)", [PY, "-W", "ignore", "-m", "Source.build_seminar"])]


def _available(cmd) -> bool:
    """Bước gọi một mô-đun/tệp không có trong gói (vd. gói mã nguồn không kèm LaTeX) thì bỏ qua."""
    if "-m" in cmd:
        mod = cmd[cmd.index("-m") + 1]
        if mod.startswith("Source."):
            return (ROOT / (mod.replace(".", "/") + ".py")).exists()
    if cmd and cmd[0] == "node":
        return (ROOT / cmd[1]).exists()
    return True


def run(name, cmd, log):
    if not _available(cmd):
        log.append({"step": name, "seconds": 0.0, "ok": True, "last_line": "bỏ qua: mô-đun không có trong gói"})
        print(f"[BỎ QUA] {name} (mô-đun không có trong gói)", flush=True)
        return
    t0 = time.time()
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.time() - t0
    ok = r.returncode == 0 or (cmd[-1].endswith("build_final_docx.js") and r.returncode == 3 and "lượt 1" in name)
    tail = (r.stdout.strip().splitlines() or [""])[-1][:160]
    log.append({"step": name, "seconds": round(dt, 1), "ok": ok, "last_line": tail})
    print(f"[{'OK' if ok else 'LỖI'}] {name} ({dt:.1f} s) {tail}", flush=True)
    if not ok:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"Dừng: bước '{name}' lỗi")


def _paths(x, y, p=""):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in sorted(set(x) | set(y)):
            if k not in x or k not in y:
                yield p + "/" + k
            else:
                yield from _paths(x[k], y[k], p + "/" + k)
    elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
        for i, (u, v) in enumerate(zip(x, y)):
            yield from _paths(u, v, f"{p}[{i}]")
    elif x != y:
        yield p


def explain(f: str) -> str:
    if not f.endswith(".json") or not (PREV / f).exists():
        return ""
    a = _strip(json.loads((PREV / f).read_text(encoding="utf-8")))
    b = _strip(json.loads((PROCESSED / f).read_text(encoding="utf-8")))
    ps = list(_paths(a, b))
    return f"{f}: khác ở {', '.join(ps[:5])}" + (" …" if len(ps) > 5 else "")


def write_log(log, before, after, clean, started):
    same = [f for f in before if after.get(f) == before[f]]
    diff = [f for f in before if f in after and after[f] != before[f]]
    L = ["# Nhật ký chạy lại toàn bộ dự án (GĐ5)\n",
         f"- Bắt đầu: {started}; kết thúc: {datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(timespec='seconds')}",
         f"- Chế độ: {'--clean (xoá Data/processed, Figures, báo cáo sinh tự động rồi dựng lại)' if clean else 'ghi đè'}; không tải lại dữ liệu.",
         f"- Tổng thời gian: {sum(x['seconds'] for x in log):.0f} giây; {sum(x['ok'] for x in log)}/{len(log)} bước thành công.\n",
         "| # | Bước | Thời gian (s) | Kết quả | Dòng cuối của đầu ra |", "|---:|---|---:|---|---|"]
    for i, x in enumerate(log, 1):
        L.append(f"| {i} | {x['step']} | {x['seconds']} | {'OK' if x['ok'] else 'LỖI'} | {x['last_line'].replace('|', '/')} |")
    L += ["\n## Tái lập: so sánh kết quả khoa học với lần chạy trước\n",
          "Dấu vân tay SHA-256 (16 ký tự đầu) của nội dung, đã bỏ các trường thời điểm chạy.\n",
          "| Tệp | Trước | Sau | Trùng khớp |", "|---|---|---|---|"]
    for f in FINGERPRINT:
        L.append(f"| {f} | {before.get(f, '–')} | {after.get(f, '–')} | {'✔' if f in same else ('✘' if f in diff else '–')} |")
    L.append(f"\n**Kết luận:** {len(same)}/{len(before)} tệp kết quả trùng khớp hoàn toàn với lần chạy trước"
             + (f"; khác: {', '.join(diff)}." if diff else "."))
    for f in diff:
        L.append(f"- {explain(f)}")
    (REPORTS / "GD5_NHAT_KY_CHAY_LAI.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    clean = "--clean" in sys.argv
    started = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(timespec="seconds")
    # Tránh xoá hay ghi đè kết quả nếu thiếu đầu vào của quy trình đầy đủ.
    missing = []
    if not any(TESTS.glob("test_*.py")):
        missing.append("Tests/test_*.py")
    if not (REPORTS / "NHAT_KY_QUYET_DINH.md").is_file():
        missing.append("Reports/NHAT_KY_QUYET_DINH.md")
    if missing:
        raise SystemExit("Thiếu đầu vào cho run_all: " + ", ".join(missing)
                         + ". Chưa thay đổi tệp. Dùng python -m Source.build_web để tạo lại dữ liệu web.")
    before = fingerprint()
    PREV.mkdir(parents=True, exist_ok=True)
    for f in FINGERPRINT:                       # giữ bản lần trước để chỉ ra KHÁC Ở ĐÂU nếu có
        if (PROCESSED / f).exists():
            shutil.copy2(PROCESSED / f, PREV / f)
    if clean:
        shutil.rmtree(PROCESSED, ignore_errors=True)
        for p in FIGURES.glob("gd*.png"):
            p.unlink()
        for f in GENERATED_REPORTS:
            (REPORTS / f).unlink(missing_ok=True)
        for p in NOTEBOOKS.glob("*.ipynb"):
            p.unlink()
        (ROOT / "CAU_HOI_BAO_VE.md").unlink(missing_ok=True)
        shutil.rmtree(REPORTS / "latex", ignore_errors=True)
        PROCESSED.mkdir(parents=True)
        print("Đã xoá kết quả cũ; dựng lại từ Data/raw.")
    has_chrome = any(shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser", "chrome")) or bool(__import__("os").environ.get("CHROME_PATH"))
    log = []
    for name, cmd in steps(has_chrome, bool(shutil.which("pandoc"))):
        run(name, cmd, log)
    write_log(log, before, fingerprint(), clean, started)        # cần có trước khi đối chiếu yêu cầu
    for name, cmd in FINAL:
        run(name, cmd, log)
    write_log(log, before, fingerprint(), clean, started)
    print("Xong. Nhật ký: Reports/GD5_NHAT_KY_CHAY_LAI.md")


if __name__ == "__main__":
    main()

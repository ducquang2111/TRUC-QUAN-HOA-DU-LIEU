"""Chụp các trang của dashboard tĩnh từ App/index.html bằng Playwright.

Chạy python -m Source.screenshots sau khi đã tạo App/data.js.
Nếu chưa có Chrome, cài Chromium bằng python -m playwright install chromium.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

from Source.config import APP, FIGURES

SHOTS = [
    ("gd4_trang1_us1.png", "quan-ly", None, "#fig-map .main-svg"),
    ("gd4_trang2_us2_2161292.png", "truong-hoc", "2161292", "#fig-fc .main-svg"),
    ("gd4_trang2_us2_4946812.png", "truong-hoc", "4946812", "#fig-fc .main-svg"),
    ("gd4_trang3_ve_du_lieu.png", "du-lieu", None, "#team-members tr"),
]


def _chrome() -> str | None:
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if path := shutil.which(name):
            return path
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return str(mac) if mac.is_file() else None


def main() -> list[str]:
    index = APP / "index.html"
    for path in (index, APP / "data.js", APP / "app.js", APP / "vendor/plotly.min.js"):
        if not path.is_file():
            raise FileNotFoundError(path)
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=_chrome())
        try:
            for filename, tab, station, selector in SHOTS:
                page = browser.new_page(viewport={"width": 1500, "height": 1000})
                # Dùng bản Plotly cục bộ để chụp cả khi không có kết nối mạng.
                page.route("https://cdn.plot.ly/**", lambda route: route.abort())
                page.goto(index.as_uri() + "#" + tab)
                if station:
                    page.select_option("#f-st2", station)
                page.wait_for_selector(selector)
                page.evaluate("document.fonts.ready")
                page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
                page.screenshot(path=str(FIGURES / filename), full_page=True)
                page.close()
                out.append(filename)
        finally:
            browser.close()
    print("Đã chụp", out)
    return out


if __name__ == "__main__":
    main()

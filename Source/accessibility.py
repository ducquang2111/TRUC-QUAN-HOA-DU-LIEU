"""GĐ4 – bằng chứng khả năng tiếp cận: bảng màu HSL, in đen trắng, mô phỏng mù màu.

- Mô phỏng thiếu sắc giác bằng mô hình Machado, Oliveira & Fernandes (2009) qua thư viện colorspacious
  (không gian "sRGB1+CVD", mức nặng 100 = lưỡng sắc hoàn toàn).
- Thang xám: độ sáng L* của CIELab (colorspacious) – giống bản in đen trắng hơn trung bình RGB.
- Tương phản chữ/nền theo công thức WCAG 2.x; khác biệt màu theo ΔE trong CAM02-UCS.
Đầu ra: Figures/gd4_bang_mau_hsl.png, Figures/gd4_mo_phong_*.png, Data/processed/gd4_accessibility.json
Chạy:  python -m Source.accessibility   (sau python -m Source.screenshots)
"""
from __future__ import annotations

import itertools
import json

import matplotlib.pyplot as plt
import numpy as np
from colorspacious import cspace_convert, deltaE
from PIL import Image

from Source.config import FIGURES, PROCESSED
from Source.style import C, HSL, LEVEL_COLORS, LEVEL_LABELS, hsl, setup

SIMS = {"Gốc": None, "Thang xám (L*)": "gray", "Mù đỏ (protanopia)": "protanomaly",
        "Mù lục (deuteranopia)": "deuteranomaly", "Mù lam (tritanopia)": "tritanomaly"}
ROLES = {"ink": "chữ, dữ liệu chính", "dark": "chữ phụ", "mid": "trục, đường phụ", "light": "thanh không chọn",
         "pale": "nền vùng, dải bất định", "accent": "điểm nhấn / vượt QCVN / tỉnh đang chọn",
         "accent_soft": "nhấn nhạt", "model": "dữ liệu mô hình / persistence"}


def hex2rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=float) / 255


def simulate(rgb: np.ndarray, kind: str | None) -> np.ndarray:
    if kind is None:
        return rgb
    if kind == "gray":
        L = cspace_convert(rgb, "sRGB1", "CIELab")[..., 0]
        lab = np.stack([L, np.zeros_like(L), np.zeros_like(L)], axis=-1)
        return np.clip(cspace_convert(lab, "CIELab", "sRGB1"), 0, 1)
    space = {"name": "sRGB1+CVD", "cvd_type": kind, "severity": 100}
    return np.clip(cspace_convert(rgb, space, "sRGB1"), 0, 1)


def wcag_contrast(a: np.ndarray, b: np.ndarray) -> float:
    def lum(c):
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def palette_report() -> dict:
    colors = {k: C[k] for k in ROLES}
    colors.update({f"level{i}": c for i, c in enumerate(LEVEL_COLORS)})
    white = np.ones(3)
    rows = {}
    for k, hx in colors.items():
        rgb = hex2rgb(hx)
        rows[k] = {"hex": hx, "hsl": list(HSL[k]) if k in HSL else None,
                   "L_star": round(float(cspace_convert(rgb, "sRGB1", "CIELab")[0]), 1),
                   "contrast_vs_white": round(wcag_contrast(rgb, white), 2)}
    # các cặp phải phân biệt được: mức thứ tự, nhấn vs xám, mô hình vs xám
    pairs = [("level0", "level1"), ("level1", "level2"), ("level0", "level2"), ("accent", "light"), ("accent", "ink"),
             ("accent", "mid"), ("model", "mid"), ("model", "ink"), ("accent", "model")]
    de = {}
    for sname, kind in SIMS.items():
        de[sname] = {}
        for a, b in pairs:
            ca = simulate(hex2rgb(colors[a]), kind)
            cb = simulate(hex2rgb(colors[b]), kind)
            de[sname][f"{a}~{b}"] = round(float(deltaE(ca, cb, input_space="sRGB1")), 1)
    gray_L = {k: round(float(cspace_convert(simulate(hex2rgb(colors[k]), "gray"), "sRGB1", "CIELab")[0]), 1) for k in colors}
    return {"colors": rows, "deltaE_CAM02UCS": de, "gray_L_star": gray_L,
            "method": "Machado et al. (2009) qua colorspacious 1.1.2, severity 100; ΔE CAM02-UCS; thang xám = L* CIELab"}


def fig_palette(rep: dict) -> str:
    setup()
    keys = list(ROLES) + ["level0", "level1", "level2"]
    labels = [f"{k}  {rep['colors'][k]['hex']}" + (f"  HSL{tuple(rep['colors'][k]['hsl'])}" if rep['colors'][k]['hsl'] else "")
              for k in keys]
    roles = [ROLES[k] if k in ROLES else f"mức {LEVEL_LABELS[int(k[-1])]}" for k in keys]
    fig, ax = plt.subplots(figsize=(11.5, 0.42 * len(keys) + 1.4))
    for j, (sname, kind) in enumerate(SIMS.items()):
        for i, k in enumerate(keys):
            rgb = simulate(hex2rgb(rep["colors"][k]["hex"]), kind)
            ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.85, color=rgb, ec=C["light"], lw=0.5))
        ax.text(j + 0.46, 1.0, sname.replace(" (", "\n("), ha="center", va="bottom", fontsize=8, fontweight="bold")
    for i, k in enumerate(keys):
        ax.text(-0.1, -i + 0.42, labels[i], ha="right", va="center", fontsize=7.5, family="DejaVu Sans Mono")
        ax.text(len(SIMS) + 0.05, -i + 0.55, roles[i], ha="left", va="center", fontsize=7.5)
        ax.text(len(SIMS) + 0.05, -i + 0.22, f"L* = {rep['colors'][k]['L_star']} · tương phản/nền trắng {rep['colors'][k]['contrast_vs_white']}:1",
                ha="left", va="center", fontsize=6.8, color=C["mid"])
    ax.set_xlim(-3.3, len(SIMS) + 2.6); ax.set_ylim(-len(keys) + 0.7, 1.9); ax.axis("off")
    ax.set_title("Bảng màu HSL của dashboard: gốc, thang xám (in đen trắng) và mô phỏng ba dạng mù màu (Machado và cs., 2009)",
                 fontsize=10, loc="left")
    out = FIGURES / "gd4_bang_mau_hsl.png"
    fig.savefig(out); plt.close(fig)
    return out.name


def fig_screens(names: list[str]) -> list[str]:
    outs = []
    for nm in names:
        src = FIGURES / nm
        if not src.exists():
            continue
        im = Image.open(src).convert("RGB")
        im = im.crop((360, 0, im.width, im.height))                 # bỏ thanh bên
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        arr = np.asarray(im, dtype=float) / 255
        panels = [(s, (simulate(arr, k) * 255).astype(np.uint8)) for s, k in SIMS.items()]
        w, h = im.width, im.height
        ncol = 3
        nrow = -(-len(panels) // ncol)
        canvas = Image.new("RGB", (ncol * w + 20 * (ncol - 1), nrow * (h + 44)), "white")
        from PIL import ImageDraw, ImageFont
        dr = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
        except OSError:
            font = ImageFont.load_default()
        for i, (s, a) in enumerate(panels):
            x, y = (i % ncol) * (w + 20), (i // ncol) * (h + 44)
            canvas.paste(Image.fromarray(a), (x, y + 40))
            dr.text((x + 4, y + 8), s, fill=(20, 20, 20), font=font)
        out = FIGURES / nm.replace("gd4_", "gd4_mo_phong_")
        canvas.save(out)
        outs.append(out.name)
    return outs


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rep = palette_report()
    rep["palette_figure"] = fig_palette(rep)
    rep["screen_figures"] = fig_screens(["gd4_trang1_us1.png", "gd4_trang2_us2_2161292.png"])
    (PROCESSED / "gd4_accessibility.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("gray_L_star", "deltaE_CAM02UCS")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

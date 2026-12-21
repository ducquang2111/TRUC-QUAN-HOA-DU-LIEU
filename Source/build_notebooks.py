"""Tạo và chạy notebook GĐ3 (Notebooks/GD3_lam_sach_EDA_mo_hinh.ipynb).

Notebook gọi lại các mô-đun trong Source/ (không chép logic), đọc kết quả JSON/Parquet và hiển thị hình.
Đặt RUN_PIPELINE = True trong ô đầu để chạy lại toàn bộ GĐ3 từ dữ liệu thô (≈ 3–5 phút).
Chạy:  python -m Source.build_notebooks
"""
from __future__ import annotations

import nbformat as nbf
from nbclient import NotebookClient

from Source.config import NOTEBOOKS

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

CELLS = [
    md("# GĐ3 – Làm sạch, dữ liệu thiếu, EDA và mô hình dự báo PM2.5\n\n"
       "Notebook này **không chứa logic riêng**: mọi bước đều gọi mô-đun trong `Source/` để kết quả trùng khớp với báo cáo "
       "`Reports/GD3_BAO_CAO_KET_QUA.md`. Dữ liệu tỉnh từ CAMS là **dữ liệu mô hình**, không phải số đo."),
    code("import os, sys, json\n"
         "ROOT = os.path.abspath('..') if os.path.basename(os.getcwd()) == 'Notebooks' else os.getcwd()\n"
         "sys.path.insert(0, ROOT); os.chdir(ROOT)\n"
         "import pandas as pd\n"
         "from IPython.display import Image, display, Markdown\n"
         "RUN_PIPELINE = False   # True: chạy lại clean → missing → eda → model từ Data/raw\n"
         "pd.set_option('display.max_columns', 30)"),
    code("if RUN_PIPELINE:\n"
         "    from Source import clean, missing, eda, model, report_gd3\n"
         "    clean.main(); missing.main(); eda.main(); model.main(); report_gd3.main()"),
    md("## 1. Làm sạch"),
    code("cl = json.load(open('Data/processed/gd3_clean_summary.json', encoding='utf-8'))\n"
         "pd.DataFrame(cl['stations']).T"),
    code("h = pd.read_parquet('Data/processed/pm25_hourly.parquet')\n"
         "flags = [c for c in h.columns if c.startswith('flag_')]\n"
         "h.groupby('station')[flags].sum()"),
    md("## 2. Dữ liệu thiếu"),
    code("for f in ['gd3_missing_matrix.png', 'gd3_missing_by_hour.png', 'gd3_missing_masking.png']:\n"
         "    display(Image(filename='Figures/' + f, width=900))"),
    code("ms = json.load(open('Data/processed/gd3_missing.json', encoding='utf-8'))\n"
         "pd.DataFrame({s: {'% giờ thiếu': v['pct_missing_hours'], 'p χ² theo giờ': v['chi2_hour_all']['p'],\n"
         "                  'OR gió': v['logit_short_gaps']['wind_speed_10m']['OR'], 'p gió': v['logit_short_gaps']['wind_speed_10m']['p']}\n"
         "              for s, v in ms['mechanism'].items()}).T"),
    code("pd.read_csv('Data/processed/gd3_masking_summary.csv').pivot_table(index=['station', 'L'], columns='method', values='MAE').round(2)"),
    md("## 3. EDA"),
    code("for f in ['gd3_eda_phan_phoi.png', 'gd3_eda_chuoi_thoi_gian.png', 'gd3_eda_mua_violin.png', 'gd3_eda_ho_so_gio.png',\n"
         "          'gd3_eda_thu_thang_nam.png', 'gd3_eda_phan_ra.png', 'gd3_eda_tuong_quan.png', 'gd3_eda_hexbin.png',\n"
         "          'gd3_eda_cams_ban_do_2025.png', 'gd3_eda_cams_vs_tram.png']:\n"
         "    display(Markdown(f'**{f}**')); display(Image(filename='Figures/' + f, width=900))"),
    code("ed = json.load(open('Data/processed/gd3_eda.json', encoding='utf-8'))\n"
         "pd.DataFrame(ed['distribution']).T"),
    code("pd.read_csv('Data/processed/gd3_cams_rank_2025.csv').head(10)   # CAMS – dữ liệu mô hình"),
    md("## 4. Mô hình dự báo (hai trạm riêng, không gộp sai số)"),
    code("mdl = json.load(open('Data/processed/gd3_model.json', encoding='utf-8'))\n"
         "for s in ['2161292', '4946812']:\n"
         "    display(Markdown(f\"**Trạm {s} – vai trò: {mdl[s]['role']}**  \\n{mdl[s]['caveat']}\"))\n"
         "    display(pd.DataFrame({k: v for k, v in mdl[s]['metrics'].items() if isinstance(v, dict) and 'MAE' in v}).T"
         "[['MAE', 'RMSE', 'cover80_pct', 'cover95_pct', 'width80', 'width95']])"),
    code("for f in ['gd3_model_du_bao_2161292.png', 'gd3_model_du_bao_4946812.png', 'gd3_model_do_phu.png']:\n"
         "    display(Image(filename='Figures/' + f, width=900))"),
    code("pd.DataFrame({s: mdl[s]['final_forecast'] for s in ['2161292', '4946812']})"),
]


def main() -> None:
    nb = nbf.v4.new_notebook(cells=CELLS, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    out = NOTEBOOKS / "GD3_lam_sach_EDA_mo_hinh.ipynb"
    out.parent.mkdir(exist_ok=True)
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(out.parent)}}).execute()
    nbf.write(nb, out)
    print("đã ghi", out)


if __name__ == "__main__":
    main()

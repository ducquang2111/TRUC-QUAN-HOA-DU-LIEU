// Báo cáo CUỐI KỲ (GĐ5) – dựng bằng docx-js 9.8.1.
// Mọi con số đọc từ JSON do code sinh ra: gd2_numbers.json, gd3_*.json, gd4_accessibility.json,
// gd5_numbers.json, gd5_requirements.json. Không có số gõ tay.
// Chạy: node Source/build_final_docx.js  ->  Reports/BaoCao_CuoiKy_PM25.docx   (nhóm 4 SV)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, PageBreak, TableOfContents, Footer, PageNumber, LevelFormat,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
fs.mkdirSync(path.join(ROOT, "Reports"), { recursive: true });
const J = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, "Data/processed", f), "utf8"));
const N2 = J("gd2_numbers.json"), CL = J("gd3_clean_summary.json"), MS = J("gd3_missing.json"), ED = J("gd3_eda.json");
const MD = J("gd3_model.json"), AC = J("gd4_accessibility.json"), N5 = J("gd5_numbers.json"), RQ = J("gd5_requirements.json");
const S2 = N2.stations, T = N2.thresholds;
const FIG = (f) => path.join(ROOT, "Figures", f);

// ------------------------------------------------------------------ định dạng số kiểu Việt Nam
const vn = (x, nd = 1) => (x === null || x === undefined || Number.isNaN(Number(x))) ? "–"
  : Number(x).toLocaleString("de-DE", { minimumFractionDigits: nd, maximumFractionDigits: nd }).replace(/^-/, "−");
const vi = (x) => vn(x, 0);
const d = (iso) => String(iso).slice(0, 10).split("-").reverse().join("/");
const ci = (c, nd = 1) => `[${vn(c[0], nd)}; ${vn(c[1], nd)}]`;
const pv = (p) => (p < 1e-3 ? Number(p).toExponential(1).replace(".", ",").replace("e-", "×10^−") : vn(p, 3));

// ------------------------------------------------------------------ helpers trình bày
const FONT = "Times New Roman", BODY = 26, W = 9071;
const R = (t, o = {}) => new TextRun({ text: String(t), font: FONT, size: BODY, ...o });
function P(parts, o = {}) {
  const children = (Array.isArray(parts) ? parts : [parts]).map((x) => (typeof x === "string" ? R(x) : x));
  return new Paragraph({ children, alignment: AlignmentType.JUSTIFIED, spacing: { after: 100, line: 312 }, ...o });
}
const B = (t) => R(t, { bold: true });
const I = (t) => R(t, { italics: true });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: t, font: FONT })] });
const bullet = (parts, lvl = 0) => P(parts, { numbering: { reference: "bul", level: lvl }, spacing: { after: 60, line: 300 } });
const numbered = (parts, ref = "num") => P(parts, { numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 300 } });

let figNo = 0, tabNo = 0;
const figIdx = {}, tabIdx = {};
// Đánh số tham chiếu chéo: lượt 1 ghi bảng ánh xạ, lượt 2 dùng lại (run_all chạy builder hai lần; kiểm "??" ở cuối).
const MAPF = path.join(ROOT, "Data/processed/gd5_docx_refs.json");
const PREV = fs.existsSync(MAPF) ? JSON.parse(fs.readFileSync(MAPF, "utf8")) : { fig: {}, tab: {} };
const fr = (k) => String(PREV.fig[k] || "??"), tr = (k) => String(PREV.tab[k] || "??");
function figure(file, caption, comment, widthPx = 600, key = null) {
  const buf = fs.readFileSync(FIG(file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  let wd = widthPx, ht = Math.round(widthPx * h / w);
  if (ht > 820) { ht = 820; wd = Math.round(820 * w / h); }
  figNo += 1; if (key) figIdx[key] = figNo;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: wd, height: ht },
        altText: { title: `Hình ${figNo}`, description: caption, name: file } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, keepNext: true,
      children: [R(`Hình ${figNo}. `, { bold: true, size: 24 }), R(caption, { italics: true, size: 24 })] }),
    P([B("Nhận xét: "), ...(Array.isArray(comment) ? comment : [comment])]),
  ];
}
const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(header, rows, widths, caption, opts = {}) {
  const sum = widths.reduce((a, b) => a + b, 0);
  const scaled = widths.map((x) => Math.round((x * W) / sum));
  scaled[scaled.length - 1] += W - scaled.reduce((a, b) => a + b, 0);
  const cell = (txt, i, head, shade) => new TableCell({
    borders, width: { size: scaled[i], type: WidthType.DXA },
    shading: head ? { fill: "D9D9D9", type: ShadingType.CLEAR, color: "auto" } : shade ? { fill: shade, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 80, right: 80 },
    children: String(txt).split("\n").map((line) => new Paragraph({ spacing: { after: 0, line: 252 },
      children: [R(line, { size: opts.size || 21, bold: head })] })),
  });
  tabNo += 1; if (opts.key) tabIdx[opts.key] = tabNo;
  return [
    new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
      children: [R(`Bảng ${tabNo}. `, { bold: true, size: 24 }), R(caption, { italics: true, size: 24 })] }),
    new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: scaled,
      rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true)) }),
        ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false, opts.shade && opts.shade(r))) }))] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}
function callout(label, parts) {
  const dash = { style: BorderStyle.DASHED, size: 8, color: "000000" };
  return new Paragraph({
    spacing: { before: 120, after: 160, line: 300 },
    shading: { fill: "EDEDED", type: ShadingType.CLEAR, color: "auto" },
    border: { top: { ...dash, space: 4 }, bottom: { ...dash, space: 4 }, left: { ...dash, space: 6 }, right: { ...dash, space: 6 } },
    children: [R(label + " ", { bold: true, size: 24 }), ...(Array.isArray(parts) ? parts : [parts]).map((x) => (typeof x === "string" ? R(x, { size: 24 }) : x))],
  });
}
const NOTE = (p) => callout("ⓘ Lưu ý –", p);
const WAIT = (p) => callout("⏳ Còn thiếu dữ liệu –", p);
const NOTDONE = (p) => callout("✘ Chưa thực hiện –", p);
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });

// ------------------------------------------------------------------ số liệu dẫn xuất
const M = (st) => MD[String(st)].metrics;
const V = (st) => MD[String(st)].primary_variant;
const m292 = M(2161292), m812 = M(4946812), v292 = V(2161292), v812 = V(4946812);
const ff292 = MD["2161292"].final_forecast, ff812 = MD["4946812"].final_forecast;
const se = ED.season, di = ED.diurnal, co = ED.correlation, dist = ED.distribution, wmy = ED.week_month_year;
const mech = MS.mechanism;
const yrs = Object.entries(wmy.year).filter(([, v]) => !v.skipped);
const AK = N5.answer_key, DU = N5.data_until, TS = N5.tests, IN = N5.integrity;
const rq = (code) => RQ.find((r) => r.code === code);
const cvAll = (st) => N2.cams_vs_station.find((r) => r.station === st && r.period === "toàn bộ");
const cvCom = (st) => N2.cams_vs_station.find((r) => r.station === st && r.period === "ngày chung hai trạm");
const masking = (st, L, meth) => N5.masking.find((r) => r.station === st && r.L === L && r.method === meth);
const STs = ["7441", "2161292", "4946812"];
const seasons = ["Đông", "Xuân", "Hè", "Thu"];
const cells = STs.flatMap((s) => seasons.map((k) => di[s][k]));
const nTrough = cells.filter((c) => c.trough_hour >= 14 && c.trough_hour <= 18).length;
const deMin = (pair) => Math.min(...Object.values(AC.deltaE_CAM02UCS).map((x) => x[pair]));
const weak = Object.entries(AC.deltaE_CAM02UCS).flatMap(([s, x]) => Object.entries(x).filter(([, v]) => v < 10).map(([p, v]) => `${p.replace("~", " – ")} (${s}: ΔE = ${vn(v)})`));
const reqCount = RQ.reduce((a, r) => { a[r.status] = (a[r.status] || 0) + 1; return a; }, {});

// ================================================================== NỘI DUNG
const cover = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [R("KHOA TOÁN ỨNG DỤNG", { bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1300 }, children: [R("Học phần: Trực quan hoá dữ liệu")] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("BÁO CÁO CUỐI KỲ", { bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [R("TRỰC QUAN HOÁ VÀ DỰ BÁO NGẮN HẠN PM2.5 TẠI VIỆT NAM:", { bold: true, size: 30 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1300 }, children: [R("HỖ TRỢ QUẢN LÝ MÔI TRƯỜNG VÀ CẢNH BÁO SỨC KHOẺ CỘNG ĐỒNG", { bold: true, size: 30 })] }),
  ...["Giảng viên hướng dẫn: " + N5.student.lecturer, "Nhóm sinh viên thực hiện:", ...N5.student.members.map(m => "    " + m.name + " – MSSV " + m.id), "Hình thức: nhóm " + N5.student.members.length + " sinh viên"].map((t, i, a) =>
    new Paragraph({ indent: { left: 2600 }, spacing: { after: i === a.length - 1 ? 1500 : 80 }, children: [R(t)] })),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [R("Tháng 12/2026")] }),
  pageBreak(),
];

const front = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("MỤC LỤC", { bold: true, size: 28 })] }),
  new TableOfContents("Mục lục", { hyperlink: true, headingStyleRange: "1-2" }),
  P(I("(Mục lục là trường tự động: khi Word hỏi cập nhật trường, chọn Yes; hoặc chuột phải vào mục lục → Update Field.)"), { alignment: AlignmentType.LEFT }),
  pageBreak(),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("TÓM TẮT", { bold: true, size: 28 })] }),
  P([`Đồ án xây dựng một quy trình tái lập được, đi từ dữ liệu thô công khai đến một dashboard trực quan hoá PM2.5 phục vụ hai nhóm người dùng: cán bộ quản lý môi trường (so sánh theo vùng, mùa, năm) và chuyên viên y tế trường học (diễn biến theo giờ và dự báo ngày mai kèm khoảng bất định). Dữ liệu gồm ${vi(N2.raw_rows_total)} dòng thô từ OpenAQ (số đo tại bốn trạm Hà Nội), Open-Meteo (thời tiết tái phân tích) và CAMS (PM2.5 mô hình cho ${N5.provinces_with_cams}/34 tỉnh, thành).`]),
  P([`Kết quả chính: (i) mùa là yếu tố khác biệt lớn nhất – tại trạm 7441, trung bình mùa Đông ${vn(se["7441"]["Đông"].mean)} µg/m³ ${ci(se["7441"]["Đông"].ci)}, khoảng ${vn(se["7441"]["Đông"].mean / se["7441"]["Hè"].mean)} lần mùa Hè; ${vn(dist["7441"].share_days_gt_50_pct)} % số ngày hợp lệ vượt 50 µg/m³ và ${vn(dist["7441"].share_days_gt_who_pct)} % vượt mức WHO 15 µg/m³. (ii) PM2.5 cao đi kèm lớp biên khí quyển thấp, ít mưa, gió yếu (Spearman ρ = ${vn(co["7441"].blh_min.rho, 2)}; ${vn(co["7441"].precipitation.rho, 2)}; ${vn(co["7441"].wind_speed_10m.rho, 2)}) – là liên hệ, không phải nhân quả. (iii) Dự báo trung bình ngày D+1 tại trạm đánh giá chính 2161292 (kiểm định hồi cứu rolling-origin, n = ${m292.n_test_days} ngày): MAE LightGBM ${vn(m292[v292].MAE, 2)} µg/m³ so với persistence ${vn(m292.persistence.MAE, 2)}; chênh lệch ${vn(m292["mae_diff_" + v292 + "_minus_pers"].est, 2)} với khoảng tin cậy 95 % ${ci(m292["mae_diff_" + v292 + "_minus_pers"].ci95, 2)} chứa 0, nên chưa đủ bằng chứng mô hình tốt hơn. Khoảng phân vị LightGBM gốc quá hẹp (độ phủ ${vn(m292[v292].cover80_pct)} % cho khoảng 80 %); sau hiệu chỉnh CQR đạt ${vn(m292[v292 + "_cqr"].cover80_pct)} % và ${vn(m292[v292 + "_cqr"].cover95_pct)} %.`]),
  P([`Đánh giá theo tiêu chí chấp nhận đặt trước: các tiêu chí đo được bằng dữ liệu và kiểm thử tự động phần lớn đạt; tiêu chí đủ 34 tỉnh còn thiếu Ninh Bình; hai tiêu chí cần kiểm thử với người dùng thật `, B("chưa được thực hiện"), ` – báo cáo chỉ cung cấp kịch bản, phiếu và đáp án tham chiếu (Phụ lục A).`]),
  P([B("Từ khoá: "), "PM2.5, trực quan hoá dữ liệu, dữ liệu thiếu, bootstrap khối, LightGBM quantile, conformal quantile regression, dashboard, khả năng tiếp cận màu."]),
  pageBreak(),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("QUY ƯỚC TRÌNH BÀY", { bold: true, size: 28 })] }),
  bullet([B("Nguồn số liệu: "), `mọi con số được sinh tự động từ mã nguồn (Data/processed/gd5_numbers.json tạo lúc ${N5.generated_at.replace("T", " ")} và các tệp gd2–gd4); không có số gõ tay. Seed ngẫu nhiên cố định = ${N5.seed}.`]),
  bullet([B("Thời gian: "), "mọi mốc quy về giờ Việt Nam (UTC+7). Một giờ được đánh chỉ số theo giờ BẮT ĐẦU của khoảng đo (OpenAQ ghi theo giờ kết thúc). Ngày viết dd/mm/yyyy."]),
  bullet([B("Đo đạc và mô hình: "), "PM2.5 tại trạm OpenAQ là SỐ ĐO; PM2.5 CAMS là DỮ LIỆU MÔ HÌNH và luôn được ghi rõ như vậy."]),
  bullet([B("Dấu thập phân: "), "dấu phẩy; KTC = khoảng tin cậy; TB = trung bình."]),
  bullet([B("Khối ⓘ Lưu ý / ⏳ Còn thiếu dữ liệu / ✘ Chưa thực hiện: "), "đánh dấu hạn chế, phần dữ liệu chưa có, và phần việc chưa làm – không được hiểu là kết quả."]),
  pageBreak(),
];

// ------------------------------------------------------------------ Chương 1
const ch1 = [
  H1("Chương 1. Giới thiệu"),
  H2("1.1. Lĩnh vực và vấn đề thực tế"),
  P(["Ô nhiễm không khí là một rủi ro sức khoẻ môi trường hàng đầu. Theo Tổ chức Y tế Thế giới (WHO), ô nhiễm không khí ngoài trời ước tính gây 4,2 triệu ca tử vong sớm trên toàn cầu năm 2019, và 99 % dân số thế giới khi đó sống ở nơi chưa đạt mức khuyến nghị của WHO [1]. Bụi mịn PM2.5 được xác định là nguyên nhân gây bệnh tim mạch, hô hấp và ung thư [1]."]),
  P([`Tại Hà Nội, chuỗi đo PM2.5 dài nhất trên kho dữ liệu công khai OpenAQ là trạm Đại sứ quán Hoa Kỳ (mã 7441), từ ${d(S2["7441"].first)} đến ${d(S2["7441"].last)}; AirNow ngừng công bố dữ liệu các trạm đại sứ quán từ 04/03/2025 [9]. Sau khi làm sạch, trung vị PM2.5 trung bình ngày của trạm này là ${vn(dist["7441"].daily_median)} µg/m³, và ${vn(dist["7441"].share_days_gt_who_pct)} % số ngày hợp lệ vượt mức hướng dẫn 24 giờ của WHO.`]),
  P("Hai nhóm người dùng cần thông tin PM2.5 theo cách khác nhau. Cơ quan quản lý môi trường cần so sánh giữa khu vực, mùa, năm để ưu tiên nơi và thời điểm can thiệp. Nhà trường cần diễn biến theo giờ và dự báo ngày hôm sau để sắp xếp hoạt động ngoài trời cho học sinh. Đồ án xây dựng một sản phẩm trực quan hoá phục vụ cả hai nhóm."),
  H2("1.2. Ngưỡng tham chiếu"),
  ...table(["Văn bản", "PM2.5 TB 24 giờ (µg/m³)", "PM2.5 TB năm (µg/m³)", "Ghi chú"], [
    ["QCVN 05:2023/BTNMT [3]", `${vi(T.qcvn_before)} (đến 31/12/2025)\n${vi(T.qcvn_from_2026)} (từ 01/01/2026)`, vi(T.qcvn_annual), "Đơn vị quy chuẩn µg/Nm³; dữ liệu trạm và CAMS là µg/m³ ở điều kiện thực."],
    ["WHO AQG 2021 [2]", vi(T.who_24h), vi(T.who_annual), "Mức khuyến nghị, không có tính pháp lý."],
  ], [2400, 2200, 1600, 3400], "Ngưỡng PM2.5 (đã đối chiếu văn bản gốc)", { key: "thr" }),
  P("Số ngày vượt chuẩn được tính theo ngưỡng có hiệu lực ở NGÀY được xét (hàm qcvn_24h_limit trong Source/config.py). Khi so sánh nhiều năm, báo cáo nêu thêm tỉ lệ ngày > 50 µg/m³ để giữ một thước đo nhất quán."),
  H2("1.3. Câu hỏi nghiên cứu"),
  numbered([B("Q1. "), "PM2.5 biến động thế nào theo giờ trong ngày, thứ trong tuần, mùa và năm?"]),
  numbered([B("Q2. "), "Các biến thời tiết liên hệ ra sao với PM2.5 (mô tả, không kết luận nhân quả)?"]),
  numbered([B("Q3. "), "Dự báo PM2.5 trung bình ngày mai sai số bao nhiêu, và khoảng dự báo có đáng tin không?"]),
  H2("1.4. Hai User Story và tiêu chí chấp nhận"),
  ...table(["", "User Story 1", "User Story 2"], [
    ["Phát biểu", "Là cán bộ quản lý môi trường, tôi muốn so sánh PM2.5 và số ngày vượt chuẩn theo khu vực, mùa, năm để ưu tiên nơi và thời điểm can thiệp.",
      "Là chuyên viên y tế trường học, tôi muốn xem PM2.5 theo giờ và dự báo ngày mai kèm khoảng bất định để quyết định hoạt động ngoài trời."],
    ["Cấp quyết định", "Quản lý / chiến lược (năm, mùa, vùng)", "Vận hành (giờ, ngày mai)"],
    ["Câu hỏi", "Q1 (mùa, năm), Q2", "Q1 (giờ), Q3"],
    ["Tiêu chí chấp nhận (đặt ở GĐ2, trước khi có kết quả)",
      "(a) Số ngày vượt QCVN/WHO đủ 34 tỉnh theo năm, mùa.\n(b) 100 % biểu đồ CAMS có nhãn \"mô hình\" và cờ tỉnh dùng chung ô.\n(c) Người dùng trả lời 3 câu hỏi mẫu, mỗi câu ≤ 3 thao tác lọc.",
      "(a) MAE LightGBM < persistence (2161292, hồi cứu) kèm KTC bootstrap của chênh lệch.\n(b) Độ phủ khoảng 80 %/95 % lệch danh nghĩa ≤ ±5 điểm %.\n(c) Luôn hiển thị \"dữ liệu đến ngày …\" và cảnh báo trạm.\n(d) Người dùng xác định khoảng dự báo có vượt QCVN không trong ≤ 30 giây."],
  ], [1700, 3700, 3700], "Hai User Story và tiêu chí chấp nhận", { size: 20, key: "us" }),
  H2("1.5. Phạm vi và cấu trúc báo cáo"),
  P("Trong phạm vi: số đo PM2.5 tại các trạm OpenAQ ở Hà Nội; thời tiết tái phân tích tại vị trí trạm và tỉnh lỵ; PM2.5 mô hình CAMS cho các tỉnh, thành sau sắp xếp đơn vị hành chính [8]. Ngoài phạm vi: suy luận nhân quả, phân bổ nguồn thải, dự báo xa hơn một ngày, vận hành thời gian thực."),
  P("Chương 2 trình bày dữ liệu; Chương 3 quy trình; Chương 4 nguyên tắc thiết kế và màu (đề bài mục 1.3, 2.1); Chương 5 phân phối và bất định (2.2); Chương 6 dữ liệu thiếu; Chương 7 chuỗi thời gian và không gian (2.3); Chương 8 mô hình dự báo; Chương 9 dashboard; Chương 10 đánh giá theo User Story; Chương 11–12 hạn chế và hướng phát triển."),
];

// ------------------------------------------------------------------ Chương 2
const roleVi = { primary: "Đánh giá dự báo chính (hồi cứu)", demo: "Chỉ trình diễn", descriptive: "Mô tả lịch sử", rejected: "Đã loại" };
const stationRows = ["7441", "2161292", "4946812", "2161306"].map((k) => {
  const s = S2[k];
  return [`${k}\n${s.name}`, `${d(s.first)} – ${d(s.last)}`, s.step_min >= 60 ? "1 giờ" : `${vi(s.step_min)} phút`,
    `${vi(s.valid_days)} / ${vi(s.calendar_days)}`, vi(s.pairs), s.C.map((x) => x.replace("→", "–")).join("\n"), roleVi[s.role] || "Đã loại"];
});
const ch2 = [
  H1("Chương 2. Dữ liệu"),
  H2("2.1. Nguồn dữ liệu"),
  P([`Đồ án chỉ dùng dữ liệu thật, công khai, kiểm tra lại được. Dữ liệu được tải bằng script và lưu nguyên trạng trong Data/raw. Tổng cộng ${vi(N2.raw_rows_total)} dòng thô, vượt xa mức tối thiểu 1.000 dòng của đề bài.`]),
  ...table(["Nguồn", "Nội dung", "Loại", "Phạm vi (UTC)", "Giấy phép"], [
    ["OpenAQ archive (AWS) [4][5]", `PM2.5 và chất khác, 4 trạm Hà Nội; ${vi(N2.openaq_files_total)} tệp`, "ĐO ĐẠC", "11/2016 – 12/2026", "7441: phạm vi công cộng (Hoa Kỳ); trạm mạng Hà Nội: không ghi giấy phép"],
    ["Open-Meteo Historical Weather [6]", "10 biến thời tiết theo giờ, 35 điểm", "Tái phân tích", `${d(N2.weather.time_min_utc)} – ${d(N2.weather.time_max_utc)}`, "CC BY 4.0"],
    ["Open-Meteo Air Quality – CAMS [7]", "PM2.5, PM10 theo giờ, 35 điểm", "MÔ HÌNH", `${d(N2.cams.time_min_utc)} – ${d(N2.cams.time_max_utc)}`, "CC BY 4.0; ghi nguồn CAMS"],
    ["Natural Earth [24]", "Ranh giới quốc gia, góc nhìn Việt Nam", "Ranh giới", "–", "Public Domain"],
  ], [2000, 2600, 1000, 1700, 2300], "Nguồn dữ liệu", { size: 20 }),
  WAIT([`CAMS và thời tiết mới có ${N5.provinces_with_cams}/34 tỉnh; còn thiếu ${N5.provinces_missing.join(", ")} (lần geocode đầu chọn nhầm địa danh trùng tên ở Đà Nẵng; tệp sai vị trí đã được cách ly, không dùng). Thời tiết riêng tại vị trí trạm 4946812 cũng chưa có; tạm dùng điểm trạm 2161292 cách khoảng 1,4 km.`]),
  H2("2.2. Trạm đo và vai trò"),
  P([`Ba tiêu chí sàng lọc được đặt cố định trước khi tải hai trạm ứng viên: C1 – ≥ ${T.C1} cặp ngày liên tiếp (D, D+1) đều hợp lệ; C2 – mỗi tháng 1–12 có ≥ ${T.C2} ngày hợp lệ (gộp các năm); C3 – ≥ ${vi(T.C3 * 100)} % ngày hợp lệ trong khoảng 6 tháng gần nhất. Ngày hợp lệ: có ≥ ${T.min_hours_day} giờ dùng được.`]),
  ...table(["Trạm", "Thời gian phủ", "Bước gốc", "Ngày hợp lệ / ngày lịch", "Cặp (D, D+1)", "C1 · C2 · C3", "Vai trò"], stationRows,
    [1700, 1350, 700, 1000, 750, 2700, 1100], "Sàng lọc các trạm OpenAQ tại Hà Nội", { size: 18 }),
  ...figure("gd2_h2_ngay_hop_le.png", "Dòng thời gian ngày hợp lệ (≥ 18 giờ dữ liệu) của bốn trạm.",
    "Không trạm nào vừa có chuỗi dài vừa có dữ liệu hiện hành tốt. Vì vậy mỗi trạm được giao một vai trò riêng (phương án B+), và sai số dự báo của các trạm không bao giờ được gộp.", 600),
  NOTE(["Trạm 4946812 ", B("không đạt C1, C2"), ", được thêm ", B("sau khi đã xem dữ liệu"), ", ", B("loại thiết bị chưa xác minh"), ` (OpenAQ ghi "Reference grade", aqicn gắn hậu tố "(KK)" [10]), và hồ sơ giờ có dao động chu kỳ ~6 giờ bất thường. Trạm này chỉ dùng để trình diễn; ngưỡng C1–C3 được giữ nguyên, không nới.`]),
  H2("2.3. Chất lượng dữ liệu thô và toàn vẹn"),
  bullet([B("Mã thiếu lẫn trong giá trị đo: "), `−999 ở 7441 (${vi(S2["7441"].sentinels)} bản ghi), −9999 ở 2161292 (${vi(S2["2161292"].sentinels)} bản ghi) – được tách khỏi ${vi(S2["7441"].negatives)} giá trị âm thật của 7441.`]),
  bullet([B("Quy ước giờ: "), "OpenAQ ghi mốc kết thúc giờ (mốc 03:00 = dữ liệu 02:00–02:59) [4]; đồ án đánh chỉ số theo giờ bắt đầu. Sửa lỗi này làm số cặp của 2161292 đổi từ 603 thành 601, kết luận C1–C3 không đổi (nhật ký quyết định)."]),
  bullet([B("Độ phân giải: "), "trạm 4946812 ghi mẫu 5 phút, được quy về trung bình giờ khi có ≥ 9/12 mẫu."]),
  bullet([B("Toàn vẹn Data/raw: "), `kiểm tra SHA-256 cho ${vi(IN ? IN.n_files_raw : 0)} tệp – khớp manifest tải về và không tệp nào bị sửa, thêm hay mất sau khi chạy lại toàn bộ quy trình (Source/integrity.py).`]),
  H2("2.4. PM2.5 CAMS – dữ liệu mô hình"),
  P([`CAMS được dùng để so sánh giữa tỉnh vì ngoài Hà Nội không có trạm đo công khai đủ dài. Tọa độ ô lưới API trả về đã được làm tròn, nên "trùng ô" được xác định bằng chuỗi PM2.5 trùng hệt. Các nhóm dùng chung ô: ${N2.cams_shared_groups.map((g) => g.join(" – ")).join("; ")}.`]),
  ...table(["Trạm", "Giai đoạn", "Số ngày", "TB đo", "TB CAMS", "Lệch (CAMS − đo)", "MAE", "r"],
    N2.cams_vs_station.map((r) => [String(r.station), r.period, vi(r.n_days), vn(r.mean_station), vn(r.mean_cams), vn(r.bias_cams_minus_station), vn(r.MAE), vn(r.pearson_r, 2)]),
    [800, 1700, 800, 800, 900, 1200, 800, 700], "Đối chiếu CAMS (mô hình) với số đo tại Hà Nội, trung bình ngày (µg/m³)", { size: 20 }),
  P([`CAMS bám biến động ngày (r ≈ ${vn(Math.min(cvCom(7441).pearson_r, cvCom(2161292).pearson_r), 2)}–${vn(Math.max(cvCom(7441).pearson_r, cvCom(2161292).pearson_r), 2)}) nhưng lệch mức tuyệt đối ngược chiều giữa hai trạm (${vn(cvCom(7441).bias_cams_minus_station)} và ${vn(cvCom(2161292).bias_cams_minus_station)} µg/m³ trên cùng ${cvCom(7441).n_days} ngày). Kết luận: CAMS chỉ dùng cho xếp hạng tương đối giữa tỉnh, không dùng để cảnh báo sức khoẻ.`]),
  H2("2.5. Phân loại dữ liệu"),
  P([`Từ điển dữ liệu đã xử lý (Data/data_dictionary/processed_data_dictionary.csv) có ${Object.values(N5.dict_counts).reduce((a, b) => a + b, 0)} biến, phân theo thang đo đề bài yêu cầu: ${Object.entries(N5.dict_counts).map(([k, v]) => `${k}: ${v}`).join("; ")}. Bảng ${tr("dict")} trích hai bảng dùng nhiều nhất.`]),
  ...table(["Bảng", "Biến", "Kiểu biến", "Đơn vị", "Mô tả"],
    N5.dict_processed.filter((r) => !String(r.bien).startsWith("n_flag")).map((r) => [r.bang, r.bien, r.kieu_bien, r.don_vi, r.mo_ta]),
    [1300, 1800, 1500, 1100, 3400], "Từ điển dữ liệu (trích): pm25_daily và cams_daily", { size: 17, key: "dict" }),
];

// ------------------------------------------------------------------ Chương 3
const ch3 = [
  H1("Chương 3. Quy trình xử lý"),
  ...figure("gd5_quy_trinh.png", "Quy trình hoàn chỉnh từ dữ liệu thô đến đánh giá, ghi tên mô-đun thực hiện từng bước.",
    "Quy trình một chiều; mỗi bước ghi kết quả ra tệp nên có thể chạy lại bằng một lệnh (python -m Source.run_all). Dữ liệu thô không bao giờ bị sửa; bất thường chỉ được gắn cờ. EDA, mô hình và dashboard dùng chung một bộ dữ liệu đã xử lý nên số liệu nhất quán giữa báo cáo và dashboard.", 560),
  H2("3.1. Làm sạch"),
  ...table(["Quy tắc", "Cách làm", "Lý do"], [
    ["Mã thiếu, âm, > 1.000 µg/m³", "Gắn cờ, loại khỏi giá trị dùng được", "Không phải số đo hợp lệ"],
    ["Kẹt (≥ 4 giờ bằng nhau), Hampel (24 giờ, k = 6)", "CHỈ gắn cờ, không xoá", "Đề cương yêu cầu không tự xoá; có thể là đỉnh thật"],
    ["Trung bình ngày", "Chỉ khi ≥ 18 giờ quan sát thật", "Tránh ngày lệch do thiếu giờ"],
    ["Nội suy", "Tuyến tính, chỉ khoảng trống ≤ 3 giờ nằm giữa 2 quan sát; cột riêng pm25_interp", "Sai số che giả tăng theo độ dài (Chương 6)"],
    ["Mức ngưỡng", "Biến thứ tự ≤ WHO < WHO–QCVN < > QCVN theo ngưỡng của ngày", "Phục vụ màu theo độ sáng"],
  ], [2600, 3600, 2900], "Quy tắc làm sạch (Source/clean.py)", { size: 20 }),
  ...table(["Trạm", "Giờ trong khoảng", "Giờ có số đo", "Giờ nội suy", "Ngày hợp lệ", "Cờ Hampel", "Cờ kẹt"],
    STs.map((s) => [s, vi(CL.stations[s].hours), vi(CL.stations[s].obs_hours), vi(CL.stations[s].interp_hours), vi(CL.stations[s].valid_days), vi(CL.stations[s].hampel), vi(CL.stations[s].stuck)]),
    [900, 1300, 1300, 1100, 1100, 1000, 900], "Kết quả làm sạch theo trạm", { size: 20 }),
  P([B("Phân tích độ nhạy cờ chất lượng. "), `Vì giờ bị cờ Hampel/kẹt không bị xoá, báo cáo kiểm tra lại khi loại chúng: ở 7441, tỉ lệ ngày > 50 µg/m³ đổi từ ${vn(N5.sensitivity["7441"].share_gt50)} % thành ${vn(N5.sensitivity["7441"].share_gt50_excl)} %, trung bình từ ${vn(N5.sensitivity["7441"].mean, 2)} thành ${vn(N5.sensitivity["7441"].mean_excl, 2)} µg/m³; ở 2161292 từ ${vn(N5.sensitivity["2161292"].share_gt50)} % thành ${vn(N5.sensitivity["2161292"].share_gt50_excl)} %. Kết luận không phụ thuộc vào việc giữ hay loại các giờ bị cờ.`]),
  H2("3.2. Chống rò rỉ dữ liệu trong dự báo"),
  P(`Dự báo phát hành lúc ${MD.issue_hour_local}:00 ngày D cho TB ngày D+1 và chỉ dùng thông tin có trước thời điểm đó: PM2.5 đến hết giờ bắt đầu 19:00, thời tiết tái phân tích đến cùng mốc, biến lịch. Kiểm định rolling-origin: mỗi bước ${MD.step_days} ngày huấn luyện lại trên toàn bộ quá khứ và dự báo ${MD.step_days} ngày kế tiếp. Có hai lớp bảo vệ: (1) câu lệnh assert trong vòng lặp bảo đảm mọi ngày mục tiêu của tập huấn luyện ≤ ngày phát hành sớm nhất của tập kiểm định; (2) kiểm thử Tests/test_model_leakage.py thay mọi giá trị sau 20:00 ngày D bằng 10⁶ và khẳng định đặc trưng không đổi.`),
  H2("3.3. Tái lập"),
  bullet([`Môi trường: Python 3.11–3.13, phiên bản thư viện ghim trong requirements.txt; Node.js cho .docx/.pptx (package.json). Seed = ${N5.seed}; LightGBM chạy deterministic, một luồng.`]),
  bullet([`Kiểm thử tự động: ${TS.tests} kiểm thử, ${TS.failures} lỗi, ${TS.errors} sự cố (thời gian ${vn(TS.time_s)} giây) – xem Phụ lục C.`]),
  bullet(["Chạy lại từ đầu: python -m Source.run_all – không tải lại dữ liệu, dựng lại mọi bảng, hình, báo cáo, slide; nhật ký ở Reports/GD5_NHAT_KY_CHAY_LAI.md."]),
];

// ------------------------------------------------------------------ Chương 4
const ch4 = [
  H1("Chương 4. Thiết kế trực quan và màu sắc"),
  H2("4.1. Chọn biểu đồ theo câu hỏi"),
  ...table(["Câu hỏi của người dùng", "Nhóm", "Biểu đồ đã dùng", "Lý do (nguyên tắc chọn)", "Phương án loại bỏ"], [
    ["US1: Tỉnh/vùng nào nhiều ngày vượt ngưỡng nhất?", "So sánh", "Thanh ngang sắp xếp giảm dần, có đường Hà Nội thực đo", "Độ dài trên trục chung là kênh chính xác nhất [13]; đọc được 33 nhãn", "Biểu đồ tròn"],
    ["US1: Phân bố không gian?", "Không gian", "Bản đồ điểm theo tỉnh lỵ (kích thước + độ đậm)", "CAMS là giá trị tại một điểm, tô cả tỉnh sẽ ngụ ý độ phủ không có; tỉnh lớn không chiếm ưu thế thị giác", "Choropleth"],
    ["US1: Tháng/năm nào nhiều ngày vượt?", "Thời gian", "Lịch nhiệt tháng × năm, thang xám; ô < 10 ngày để trống", "Thấy cùng lúc nhịp mùa và năm; không che dữ liệu thiếu", "Nhiều đường chồng"],
    ["US1: Mùa nào biến động mạnh?", "Phân phối", "Violin + trung vị + TB và KTC bootstrap", "Thấy hình dạng, đuôi và độ bất định", "Cột trung bình"],
    ["US2: Ngày mai thế nào, chắc đến đâu?", "Bất định", "Thanh khoảng (trung vị, 80 %, 95 %) trên nền mức ngưỡng", "Thấy ngay khoảng có chạm ngưỡng; kèm câu trả lời bằng chữ", "Một con số"],
    ["US2: Hôm nay theo giờ?", "Thời gian", "Đường 72 giờ, không nối qua khoảng trống", "Không che dữ liệu thiếu", "Cột theo giờ"],
    ["US2: Giờ nào thấp nhất?", "Chu kỳ", "Hồ sơ giờ (trung vị + IQR) theo mùa, tô khung 3 giờ thấp nhất", "Chọn khung giờ hoạt động", "Heatmap giờ × ngày"],
    ["US2: Mô hình tin được đến đâu?", "So sánh", "Chấm MAE theo tháng; độ phủ thực tế vs danh nghĩa", "Minh bạch theo từng trạm", "Một chỉ số gộp"],
  ], [2100, 900, 2200, 2700, 1200], "Câu hỏi → biểu đồ → lý do", { size: 18 }),
  H2("4.2. Tỉ lệ dữ liệu – mực và tránh rác thị giác"),
  P(`Theo Tufte [11], mỗi giọt mực nên mang thông tin. Mọi hình của đồ án: bỏ khung bốn phía, lưới đậm, hiệu ứng 3D, nền màu, chú giải thừa; nhãn đặt trực tiếp cạnh dữ liệu khi được; chỉ một màu nhấn. Bảng ${tr("errors")} liệt kê các lỗi thiết kế thực tế đã gặp trong quá trình làm và cách sửa.`),
  ...table(["Lỗi đã gặp", "Biểu hiện", "Cách sửa"], [
    ["Histogram bin quá nhỏ trên dữ liệu làm tròn", `Răng cưa giả (Hình ${fr("truoc")}a)`, `Mật độ hạt nhân trên thang log (Hình ${fr("truoc")}b)`],
    ["Trung bình năm thô khi năm thiếu tháng", "2016 chỉ có 2 tháng mùa đông nên TB cao bất thường", `Chỉ ước lượng năm đủ 12 tháng × ≥ 10 ngày, TB cân bằng theo tháng + KTC (Hình ${fr("truoc")}d)`],
    ["12 đường hồ sơ giờ chồng lên nhau", "Không phân biệt được trạm/mùa", "Lưới nhỏ (small multiples) trạm × mùa"],
    ["Trục tung kép (MSTL)", "Ngụ ý so sánh hai thang không cùng đơn vị", "Bỏ trục kép, chỉ giữ thành phần ngày"],
    ["Nối đường qua khoảng trống", "Che dữ liệu thiếu, gợi ý giá trị không có", "Ngắt đường (connectgaps = False), ô trống trên lịch nhiệt"],
    ["Cận dưới khoảng dự báo âm", "Vô nghĩa vật lý", "Cắt tại 0 (không đổi độ phủ vì y ≥ 0)"],
    ["Chú thích đè dữ liệu", "Nhãn ngưỡng đè lên đường dữ liệu", "Đưa vào tiêu đề phụ"],
    ["Bản đồ phụ thuộc CDN", "Plotly geo tải topojson từ Internet", "Vẽ GeoJSON trên trục Descartes, chạy offline"],
  ], [2700, 3100, 3300], "Lỗi thiết kế đã gặp và cách sửa", { size: 19, key: "errors" }),
  ...figure("gd5_truoc_sau.png", "Trước và sau khi sửa hai lỗi thiết kế (dữ liệu trạm 7441).",
    "Hình (a) cho thấy răng cưa do phần lớn giá trị là số nguyên, không phải đặc điểm của phân phối. Hình (c) cho thấy trung bình năm thô phụ thuộc mạnh vào số tháng có dữ liệu – nếu vẽ như vậy, người xem sẽ kết luận sai về xu hướng. Bản sửa chỉ ước lượng những năm có đủ dữ liệu và hiển thị bất định.", 600, "truoc"),
  H2("4.3. Thuộc tính tiền chú ý và Gestalt"),
  ...table(["Nguyên lý", "Áp dụng trong dashboard", "Vị trí"], [
    ["Màu (hue) – một điểm nhấn", "Đỏ đậm H355 S72 L38 chỉ cho đối tượng đang chọn / vượt QCVN", "Thanh tỉnh đang chọn; trung vị dự báo"],
    ["Độ sáng", "Thang xám đơn sắc cho mức độ; đọc được khi in đen trắng", "Lịch nhiệt, nền mức ngưỡng"],
    ["Vị trí, độ dài", "Đại lượng chính mã hoá bằng vị trí/độ dài trên trục chung", "Xếp hạng, khoảng dự báo, MAE"],
    ["Hình dạng, kiểu nét, hoa văn", "Mô hình: gạch chéo/nét đứt; persistence: vòng rỗng; LightGBM: chấm đặc", "Mọi biểu đồ có CAMS/mô hình"],
    ["Độ đậm viền", "Viền đậm cho panel trả lời trực tiếp User Story", "Xếp hạng (US1), dự báo (US2)"],
    ["Gestalt – gần nhau", "KPI một hàng; bộ lọc đầu trang", "Trang 1"],
    ["Gestalt – vùng chung", "Khung nét đứt cho dữ liệu mô hình và cảnh báo trạm", "Bản đồ CAMS; cảnh báo trạm"],
    ["Gestalt – liên tục", "Đường ngưỡng xuyên suốt; chuỗi không nối qua khoảng trống", "Biểu đồ giờ"],
    ["Gestalt – kết nối", "Bấm điểm trên bản đồ hoặc thanh xếp hạng (hoặc dùng ô chọn) thì tỉnh đó tô đỏ đồng thời ở cả hai khung", "Trang 1"],
    ["Gestalt – hình và nền", "Nền trắng, dữ liệu tối; vùng bất định xám nhạt", "Toàn dashboard"],
  ], [2300, 4300, 2500], "Thuộc tính tiền chú ý và nguyên lý Gestalt đã áp dụng [12]", { size: 19 }),
  H2("4.4. Bảng màu HSL, in đen trắng và người mù màu"),
  P("Mọi màu được định nghĩa trong hệ HSL (Source/style.py): các màu trung tính cùng sắc độ H = 210°, độ bão hoà thấp và chỉ khác độ sáng L; một màu nhấn đỏ đậm; một màu xanh-xám cho dữ liệu mô hình. Cách xây dựng này bảo đảm thứ tự mức độ được mã hoá bằng độ sáng – kênh vẫn còn khi in xám và với người mù màu [14]."),
  ...figure("gd4_bang_mau_hsl.png", "Bảng màu HSL ở dạng gốc, thang xám L* và mô phỏng ba dạng thiếu sắc giác (Machado và cs., 2009 [22]).",
    `Ba mức thứ tự có L* lần lượt ${AC.gray_L_star.level0}, ${AC.gray_L_star.level1}, ${AC.gray_L_star.level2} nên vẫn phân biệt khi in xám. Màu nhấn có tương phản ${vn(AC.colors.accent.contrast_vs_white, 2)}:1 với nền trắng, vượt mức 4,5:1 của WCAG 2.1 cho chữ thường [23].`, 600),
  ...table(["Cặp màu", ...Object.keys(AC.deltaE_CAM02UCS)],
    Object.keys(AC.deltaE_CAM02UCS["Gốc"]).map((p) => [p.replace("~", " – "), ...Object.values(AC.deltaE_CAM02UCS).map((x) => vn(x[p]))]),
    [2000, 1300, 1400, 1500, 1500, 1400], "Khác biệt màu ΔE (CAM02-UCS) giữa các cặp cần phân biệt", { size: 19 }),
  P([`Cặp yếu (ΔE < 10): ${weak.join("; ")}. Vì vậy không có thông tin nào chỉ mã hoá bằng màu: dữ liệu mô hình luôn có thêm hoa văn/nét đứt và chữ "mô hình"; persistence và LightGBM khác nhau về hình dạng điểm và kiểu nét. Hình ${fr("sim1")}–${fr("sim2")} (Chương 9) là ảnh chụp dashboard thật dưới năm điều kiện thị giác.`]),
  NOTE("Kết quả màu là mô phỏng bằng mô hình tính toán; chưa kiểm tra với người mù màu thật."),
];

// ------------------------------------------------------------------ Chương 5
const ch5 = [
  H1("Chương 5. Phân phối và bất định"),
  H2("5.1. Phân phối PM2.5"),
  ...figure("gd3_eda_phan_phoi.png", "Mật độ hạt nhân PM2.5 giờ (thang log10) và ECDF của trung bình ngày theo trạm.",
    `Phân phối lệch phải (độ lệch giờ: ${STs.map((s) => `${s} = ${vn(dist[s].skew_hourly, 2)}`).join(", ")}), nên trung vị và ECDF mô tả tốt hơn trung bình. ECDF cho đọc trực tiếp tỉ lệ ngày vượt ngưỡng.`, 600, "dist"),
  ...table(["Trạm", "Số giờ", "Trung vị giờ", "P95 giờ", "Số ngày", "Trung vị ngày", "% ngày > 50", "% > QCVN hiệu lực", "% > WHO"],
    STs.map((s) => { const x = dist[s]; return [s, vi(x.n_hours), vn(x.hourly_median), vn(x.hourly_p95), vi(x.n_days), vn(x.daily_median), vn(x.share_days_gt_50_pct), vn(x.share_days_gt_qcvn_effective_pct), vn(x.share_days_gt_who_pct)]; }),
    [800, 900, 900, 800, 800, 1000, 900, 1100, 900], "Thống kê phân phối (thời kỳ mỗi trạm khác nhau – không so sánh trực tiếp mức tuyệt đối)", { size: 19 }),
  ...figure("gd3_eda_mua_violin.png", "Phân phối trung bình ngày theo mùa: violin, trung bình kèm KTC 95 % bootstrap khối 14 ngày, trung vị.",
    `Ở 7441, mùa Đông ${vn(se["7441"]["Đông"].mean)} ${ci(se["7441"]["Đông"].ci)} µg/m³ so với mùa Hè ${vn(se["7441"]["Hè"].mean)} ${ci(se["7441"]["Hè"].ci)}; hai khoảng không giao nhau. Mùa Đông cũng có đuôi phải dài nhất (khoảng tứ phân vị ${vn(AK.q3_iqr_by_season_7441["Đông"])} µg/m³ so với ${vn(AK.q3_iqr_by_season_7441["Hè"])} mùa Hè).`, 600),
  ...table(["Trạm", ...seasons.map((k) => `${k}: TB [KTC 95 %] (n)`)],
    STs.map((s) => [s, ...seasons.map((k) => `${vn(se[s][k].mean)} ${ci(se[s][k].ci)} (${se[s][k].n_days})`)]),
    [900, 2050, 2050, 2050, 2050], "Trung bình theo mùa (Đông = T12–2, Xuân = T3–5, Hè = T6–8, Thu = T9–11)", { size: 19, key: "season" }),
  H2("5.2. Phương pháp khoảng tin cậy: bootstrap khối"),
  P(`Chuỗi PM2.5 ngày tự tương quan mạnh (ngày ô nhiễm thường liền nhau), nên bootstrap thông thường – lấy mẫu từng ngày độc lập – sẽ cho khoảng tin cậy quá hẹp. Đồ án dùng bootstrap khối chuyển động [16]: lấy lại các khối 14 ngày liên tiếp, B = 1.000 lần, seed ${N5.seed}, lấy phân vị 2,5 % và 97,5 % của thống kê. Cùng hàm (Source/uncertainty.py) được dùng cho trung bình mùa, trung bình năm, hệ số Spearman, tỉ lệ ngày vượt và chênh lệch MAE giữa hai mô hình.`),
  H2("5.3. Bất định của dự báo"),
  P(`Mô hình phát hành năm phân vị (2,5 %, 10 %, 50 %, 90 %, 97,5 %) để tạo khoảng 80 % và 95 %. Một khoảng chỉ có ích khi độ phủ thực tế gần mức danh nghĩa, nên đồ án đo độ phủ trên toàn bộ tập kiểm định hồi cứu (Chương 8) và hiển thị trên dashboard dạng thanh khoảng trên nền các mức ngưỡng (Hình ${fr("us2")}).`),
];

// ------------------------------------------------------------------ Chương 6
const maskRow = (st) => [st, ...[1, 2, 3, 4, 6].map((L) => `${vn(masking(Number(st), L, "tuyến tính").MAE, 2)} / ${vn(masking(Number(st), L, "giữ giá trị trước (LOCF)").MAE, 2)}`)];
const ch6 = [
  H1("Chương 6. Dữ liệu thiếu"),
  ...figure("gd3_missing_matrix.png", "Ma trận thiếu ngày × giờ: đen = có số đo, đỏ = nội suy (≤ 3 giờ), trắng = thiếu.",
    `Thiếu không phân bố đều: 7441 có những đợt mất nhiều tháng (năm 2022 thiếu ${vn(mech["7441"].missing_by_year_pct["2022"])} % số giờ); 2161292 năm 2026 thiếu theo dải ngang ban ngày (${vn(mech["2161292"].missing_by_year_pct["2026"])} % số giờ); 4946812 có nhiều khoảng trống ngắn trước tháng 3/2026.`, 600),
  ...figure("gd3_missing_by_hour.png", "Tỉ lệ giờ thiếu theo giờ trong ngày.",
    `Ở 2161292, tỉ lệ thiếu dao động ${vn(mech["2161292"].missing_by_hour_minmax_pct[0])}–${vn(mech["2161292"].missing_by_hour_minmax_pct[1])} % theo giờ (χ² = ${vn(mech["2161292"].chi2_hour_all.chi2)}, p = ${pv(mech["2161292"].chi2_hour_all.p)}): thiếu phụ thuộc giờ, không phải thiếu hoàn toàn ngẫu nhiên.`, 520),
  H2("6.1. Cơ chế thiếu"),
  P("Theo phân loại của Rubin [26], dữ liệu có thể thiếu hoàn toàn ngẫu nhiên (MCAR), ngẫu nhiên có điều kiện theo biến quan sát (MAR) hoặc không ngẫu nhiên (MNAR). Đồ án dùng ba kiểm định gián tiếp."),
  ...table(["Trạm", "% giờ thiếu", "χ² theo giờ (p)", "OR gió/giờ thiếu ngắn [KTC 95 %]", "p gió", "Trung vị PM trước trống / toàn chuỗi", "p Mann–Whitney"],
    STs.map((s) => { const x = mech[s], lw = x.logit_short_gaps.wind_speed_10m; return [s, vn(x.pct_missing_hours), pv(x.chi2_hour_all.p), `${vn(lw.OR, 3)} ${ci(lw.CI95, 3)}`, pv(lw.p), `${vn(x.pm25_before_gap_median)} / ${vn(x.pm25_overall_median)}`, pv(x.mannwhitney_before_gap_vs_all_p)]; }),
    [800, 900, 1200, 2000, 800, 1700, 1100], "Kiểm định cơ chế thiếu (hồi quy logistic có hiệu ứng tháng, sai số chuẩn cụm theo ngày)", { size: 19 }),
  P(`Diễn giải thận trọng: ở 7441 khoảng trống ngắn gắn yếu với gió và xảy ra khi PM thấp hơn trung vị chung → phù hợp MAR. Ở 2161292, thiếu ban ngày (khi PM thường thấp) làm TB ngày năm 2026 có nguy cơ lệch lên; quy tắc ≥ 18 giờ loại các ngày này thay vì tính TB lệch. Không thể loại trừ MNAR bằng dữ liệu hiện có.`),
  H2("6.2. Phương án xử lý và đánh giá bằng che giả"),
  ...figure("gd3_missing_masking.png", "MAE khi lấp khoảng trống dài L giờ bằng nội suy tuyến tính và LOCF (1.500 khoảng/độ dài/trạm, KTC 95 %).",
    "Nội suy tuyến tính tốt hơn LOCF ở mọi độ dài và mọi trạm; sai số tăng theo L. Đây là căn cứ chọn ngưỡng nội suy ≤ 3 giờ, và căn cứ để không dùng giá trị nội suy khi tính trung bình ngày.", 560),
  ...table(["Trạm", "L = 1", "L = 2", "L = 3", "L = 4", "L = 6"], STs.map(maskRow), [900, 1640, 1640, 1640, 1640, 1640],
    "MAE che giả (µg/m³): tuyến tính / LOCF", { size: 19 }),
];

// ------------------------------------------------------------------ Chương 7
const ch7 = [
  H1("Chương 7. Chuỗi thời gian và dữ liệu không gian"),
  H2("7.1. Q1 – Biến động theo thời gian"),
  ...figure("gd3_eda_chuoi_thoi_gian.png", "Chuỗi PM2.5 trung bình ngày theo trạm; đường bậc thang là ngưỡng QCVN theo ngày.",
    "Chu kỳ năm rõ (cao mùa đông, thấp mùa hè); các đoạn trống trùng với ma trận thiếu. Không nối đường qua khoảng trống.", 600),
  ...figure("gd3_eda_ho_so_gio.png", "Hồ sơ giờ trong ngày, lưới nhỏ trạm × mùa, dải KTC 95 %.",
    `Điểm chung nhất quán là trũng buổi chiều: ${nTrough}/12 ô có giờ thấp nhất trong 14–18 h, phù hợp với lớp biên phát triển cao vào chiều. Giờ đỉnh thay đổi theo trạm và mùa, nên dashboard hiển thị hồ sơ theo trạm và mùa thay vì một khuyến nghị giờ chung. Riêng 4946812 có tỉ số biên độ hài 6 giờ/24 giờ ${vn(ED.diurnal_harmonics["4946812"].ratio_6h_to_24h, 2)} so với ${vn(ED.diurnal_harmonics["7441"].ratio_6h_to_24h, 2)}–${vn(ED.diurnal_harmonics["2161292"].ratio_6h_to_24h, 2)} ở hai trạm kia – bất thường chưa giải thích được.`, 600),
  ...table(["Trạm", ...seasons.map((k) => `${k}: đỉnh / đáy`)],
    STs.map((s) => [s, ...seasons.map((k) => `${di[s][k].peak_hour} h (${vn(di[s][k].peak)}) / ${di[s][k].trough_hour} h (${vn(di[s][k].trough)})`)]),
    [900, 2050, 2050, 2050, 2050], "Giờ đỉnh và giờ đáy (giờ bắt đầu, UTC+7; µg/m³ trong ngoặc)", { size: 19 }),
  ...figure("gd3_eda_thu_thang_nam.png", "Trung bình theo thứ, tháng và năm kèm KTC 95 %.",
    `Khác biệt giữa các thứ nhỏ so với KTC (7441: ${vn(Math.min(...wmy.dow["7441"].means))}–${vn(Math.max(...wmy.dow["7441"].means))} µg/m³). Theo tháng, 7441 cao nhất tháng 12 (${vn(wmy.month["7441"].means[11])}) và thấp nhất tháng 7 (${vn(wmy.month["7441"].means[6])}). Chỉ ${yrs.length} năm đủ điều kiện ước lượng trung bình năm: ${yrs.map(([y, v]) => `${y}: ${vn(v.mean_balanced)} ${ci(v.ci)}`).join("; ")} – không đủ để kết luận xu hướng nhiều năm.`, 600, "dowmonth"),
  ...figure("gd3_eda_phan_ra.png", "Phân rã: hồi quy điều hoà (xu hướng + chu kỳ năm + phần dư) cho 7441; thành phần ngày của MSTL cho 2161292.",
    `Kế hoạch giữa kỳ dự kiến STL [17], nhưng không có đoạn 2 năm liên tục không trống, nên chu kỳ năm được ước lượng bằng hồi quy điều hoà với sai số HAC Newey–West [27]: đỉnh ngày thứ ${ED.decomposition_7441.annual_peak_doy}, đáy ngày thứ ${ED.decomposition_7441.annual_trough_doy}, tỉ số đỉnh/đáy ${vn(ED.decomposition_7441.annual_peak_to_trough_ratio, 2)}, R² = ${vn(ED.decomposition_7441.r2, 3)}. MSTL [21] áp dụng cho đoạn liên tục dài nhất của 2161292 (${vi(ED.mstl_2161292.hours)} giờ, mùa hè 2024).`, 600),
  H2("7.2. Q2 – Liên hệ với thời tiết"),
  ...figure("gd3_eda_tuong_quan.png", "Hệ số Spearman giữa PM2.5 ngày và biến thời tiết, KTC 95 % bootstrap khối; ρ trong từng mùa.",
    `Ở 7441: lớp biên tối thiểu ρ = ${vn(co["7441"].blh_min.rho, 2)} ${ci(co["7441"].blh_min.ci, 2)}, mưa ${vn(co["7441"].precipitation.rho, 2)}, áp suất ${vn(co["7441"].surface_pressure.rho, 2)}, gió ${vn(co["7441"].wind_speed_10m.rho, 2)}. Riêng mùa Đông, ρ với gió vẫn là ${vn(co["7441"].within_season_rho["Đông"].wind_speed_10m, 2)}, nên quan hệ không chỉ do cùng chu kỳ mùa. Đây là liên hệ thống kê; nguồn phát thải và vận chuyển xa có thể gây nhiễu.`, 600),
  ...figure("gd3_eda_hexbin.png", "Hexbin PM2.5 ngày theo lớp biên tối thiểu và tốc độ gió (7441).",
    "Ngày PM cao tập trung ở góc lớp biên thấp – gió yếu. Hexbin thay biểu đồ tán xạ để tránh chồng điểm khi có hơn 2.000 ngày.", 600),
  H2("7.3. Không gian – so sánh tỉnh (CAMS, dữ liệu mô hình)"),
  ...figure("gd3_eda_cams_ban_do_2025.png", `Tỉ lệ ngày năm 2025 có PM2.5 CAMS > QCVN, ${N5.provinces_with_cams} tỉnh/thành, bản đồ có quần đảo Hoàng Sa và Trường Sa.`,
    `Cao nhất: ${N5.rank2025_top5.map((r) => `${r.province} ${vn(r.share)} %`).join("; ")}. Theo vùng (mỗi ô lưới tính một lần): ${N5.rank2025_regions.map((r) => `${r.region} ${vn(r.share)} %`).join("; ")}. Hà Nội và Bắc Ninh dùng chung một ô nên có số liệu giống hệt.`, 600),
  ...figure("gd3_eda_cams_vs_tram.png", "CAMS (mô hình) so với số đo trạm tại Hà Nội trên các ngày chung.",
    `Đồng thuận phân loại > 50 µg/m³: 7441 ${vn(ED.cams_vs_station_agreement["7441"].agree_gt50_pct)} %, 2161292 ${vn(ED.cams_vs_station_agreement["2161292"].agree_gt50_pct)} %. Năm 2025, trạm 2161292 đo được ${vn(ED.cams_map.station_2161292_share_gt50_pct)} % ngày vượt 50 µg/m³ trong khi CAMS cho ô Hà Nội là ${vn(ED.cams_map.hanoi[0].share_gt_qcvn)} %.`, 520),
  WAIT("Ninh Bình chưa có trên bản đồ và bảng xếp hạng (chờ dữ liệu Open-Meteo)."),
];

// ------------------------------------------------------------------ Chương 8
const rowsM = (m, v) => [["Persistence", m.persistence], ["LightGBM – gốc", m[v]], ["LightGBM + CQR (hiển thị)", m[v + "_cqr"]],
  [`Biến thể khác (${v === "lgb_full" ? "lgb_pm" : "lgb_full"}) + CQR`, m[(v === "lgb_full" ? "lgb_pm" : "lgb_full") + "_cqr"]]]
  .map(([n, r]) => [n, vn(r.MAE, 2), vn(r.RMSE, 2), vn(r.bias, 2), vn(r.cover80_pct), vn(r.cover95_pct), vn(r.width80), vn(r.width95), vn(r.qcvn_warn_upper80_hit_rate_pct), vn(r.qcvn_warn_upper80_false_alarm_pct)]);
const mHead = ["Phương pháp", "MAE", "RMSE", "Lệch", "Phủ 80 %", "Phủ 95 %", "Rộng 80", "Rộng 95", "Phát hiện vượt (cận trên 80 %)", "Báo động sai"];
const mW = [2200, 650, 650, 650, 750, 750, 750, 750, 1100, 900];
const ch8 = [
  H1("Chương 8. Mô hình dự báo PM2.5 ngày mai (Q3)"),
  H2("8.1. Thiết kế"),
  bullet([B("Mục tiêu: "), "PM2.5 trung bình ngày D+1 (≥ 18 giờ), phát hành 20:00 ngày D."]),
  bullet([B("Đường cơ sở persistence: "), "TB 24 giờ cuối trước 20:00 ngày D; khoảng dự báo = persistence + phân vị sai số trên tập huấn luyện."]),
  bullet([B("LightGBM quantile [15]: "), `α ∈ {${MD.alphas.join("; ").replace(/\./g, ",")}}, siêu tham số cố định trước khi kiểm định (learning rate 0,05; 300 cây; 15 lá), không tinh chỉnh trên tập kiểm định. Hai biến thể đặc trưng: lgb_full (PM + lịch + thời tiết tái phân tích) và lgb_pm (chỉ PM + lịch).`]),
  bullet([B("Hiệu chỉnh khoảng CQR [20]: "), `ở mỗi gốc, ${vi(MD.cqr.cal_frac * 100)} % cuối của tập huấn luyện (≥ ${MD.cqr.cal_min} ngày) làm tập hiệu chỉnh; khoảng được nới/thu bằng phân vị điểm phù hợp max(lo − y, y − hi). Chỉ dùng dữ liệu quá khứ.`]),
  bullet([B("Hai trạm, hai mô hình, không gộp số liệu sai số: "), `2161292 (đánh giá chính, biến thể ${v292}); 4946812 (chỉ trình diễn, biến thể ${v812} vì thời tiết tái phân tích công bố trễ – bản tải về chỉ có đến ${DU.weather} – nên lúc 20:00 không có).`]),
  H2("8.2. Kết quả trạm đánh giá chính 2161292 (hồi cứu)"),
  ...table(mHead, rowsM(m292, v292), mW, `Sai số rolling-origin trạm 2161292, ${d(m292.test_from)} – ${d(m292.test_to)}, n = ${m292.n_test_days} ngày (${m292.n_exceed_qcvn_days} ngày vượt QCVN); µg/m³ và %`, { size: 18, key: "m292" }),
  P([`Chênh MAE (LightGBM − persistence) = ${vn(m292["mae_diff_" + v292 + "_minus_pers"].est, 2)} µg/m³, KTC 95 % bootstrap khối ${ci(m292["mae_diff_" + v292 + "_minus_pers"].ci95, 2)}; kỹ năng MAE ${vn(m292["skill_mae_pct_" + v292])} %. `, B("KTC chứa 0 nên chưa đủ bằng chứng LightGBM tốt hơn persistence."), ` Khoảng LightGBM gốc quá tự tin (độ phủ ${vn(m292[v292].cover80_pct)} % / ${vn(m292[v292].cover95_pct)} %); sau CQR là ${vn(m292[v292 + "_cqr"].cover80_pct)} % / ${vn(m292[v292 + "_cqr"].cover95_pct)} %, đổi lại khoảng 80 % rộng ${vn(m292[v292 + "_cqr"].width80)} thay vì ${vn(m292[v292].width80)} µg/m³.`]),
  ...figure("gd3_model_du_bao_2161292.png", "Dự báo rolling-origin trạm 2161292: trung vị, khoảng 80 %/95 % (CQR), persistence, quan sát.",
    "Các quan sát ngoài khoảng 95 % chủ yếu là ngày tăng hoặc giảm đột ngột; khoảng trắng là giai đoạn thiếu ngày hợp lệ.", 600),
  ...table(["Mùa", "n", "Persistence", "lgb_full", "lgb_pm"], seasons.filter((k) => m292.by_season_MAE[k]).map((k) => { const b = m292.by_season_MAE[k]; return [k, String(b.n), vn(b.persistence, 2), vn(b.lgb_full, 2), vn(b.lgb_pm, 2)]; }),
    [1800, 1000, 2100, 2100, 2100], "MAE theo mùa, trạm 2161292 (µg/m³)", { size: 20 }),
  P(`Đặc trưng quan trọng nhất (gain): ${Object.entries(MD["2161292"].importance_gain_pct_top10).slice(0, 6).map(([k, v]) => `${k} ${vn(v)} %`).join(", ")}. Các đặc trưng PM gần nhất chiếm ưu thế, phù hợp với việc persistence đã là một đường cơ sở mạnh.`),
  H2("8.3. Trạm trình diễn 4946812"),
  NOTE(`Trạm KHÔNG đạt C1, C2; được thêm SAU KHI xem dữ liệu; loại thiết bị chưa xác minh. Cỡ mẫu kiểm định nhỏ (${m812.n_test_days} ngày, ${m812.n_exceed_qcvn_days} ngày vượt QCVN, chỉ ${m812.by_season_MAE["Đông"] ? m812.by_season_MAE["Đông"].n : 0} ngày mùa Đông) – kết quả chỉ mang tính tham khảo, không gộp với trạm 2161292.`),
  ...table(mHead, rowsM(m812, v812), mW, `Sai số rolling-origin trạm 4946812, ${d(m812.test_from)} – ${d(m812.test_to)}, n = ${m812.n_test_days} ngày`, { size: 18 }),
  ...figure("gd3_model_du_bao_4946812.png", "Dự báo rolling-origin trạm 4946812 (chỉ trình diễn), biến thể chỉ dùng PM2.5.",
    `Chênh MAE ${vn(m812["mae_diff_" + v812 + "_minus_pers"].est, 2)} ${ci(m812["mae_diff_" + v812 + "_minus_pers"].ci95, 2)} – cũng chưa có ý nghĩa thống kê.`, 600),
  H2("8.4. Hiệu chỉnh độ phủ"),
  ...figure("gd3_model_do_phu.png", "Độ phủ thực tế so với danh nghĩa của khoảng 80 % và 95 %, từng trạm riêng; dải xám = ±5 điểm %.",
    "Phân vị LightGBM gốc nằm xa dưới đường chéo (quá tự tin). CQR đưa độ phủ về dải ±5 điểm % ở cả hai trạm. Persistence với phân vị sai số thực nghiệm cũng gần danh nghĩa – một kết quả đáng chú ý: phương pháp đơn giản có thể đáng tin về bất định không kém.", 560),
  H2("8.5. Dự báo minh hoạ cuối cùng"),
  ...table(["Trạm", "Phát hành", "Ngày mục tiêu", "Trung vị", "80 % (CQR)", "95 % (CQR)", "Persistence", "Ngưỡng QCVN"],
    [["2161292", ff292.issue_time_local, d(ff292.target_date), vn(ff292.median), ci(ff292.intervals_cqr.cqr80), ci(ff292.intervals_cqr.cqr95), vn(ff292.persistence), vi(N5.forecast_cards["2161292"].limit)],
      ["4946812", ff812.issue_time_local, d(ff812.target_date), vn(ff812.median), ci(ff812.intervals_cqr.cqr80), ci(ff812.intervals_cqr.cqr95), vn(ff812.persistence), vi(N5.forecast_cards["4946812"].limit)]],
    [900, 1500, 1200, 900, 1300, 1300, 1000, 1000], "Dự báo từ lần phát hành cuối có dữ liệu (không phải thời gian thực)", { size: 19 }),
  P(`Ở lần phát hành cuối của 2161292, ${ff292.missing_weather_features.length} đặc trưng thời tiết bị thiếu (tái phân tích chưa có) và được LightGBM xử lý như giá trị thiếu – thêm một lý do để không trình bày đây là dự báo vận hành.`),
];

// ------------------------------------------------------------------ Chương 9
const c292 = N5.forecast_cards["2161292"];
const ch9 = [
  H1("Chương 9. Dashboard"),
  P("Dashboard web phục vụ hai User Story. Source/dash_data.py và Source/build_web.py tổng hợp dữ liệu cho App/data.js. App/app.js vẽ biểu đồ Plotly và xử lý tương tác trong App/index.html."),
  ...figure("gd4_trang1_us1.png", "Trang 1 – Quản lý môi trường (US1), năm 2025, ngưỡng QCVN.",
    "Bộ lọc năm, mùa, ngưỡng, nguồn ở đầu trang; bốn thẻ KPI của trạm đo; bản đồ CAMS trong khung nét đứt (dữ liệu mô hình); xếp hạng là panel viền đậm (kênh so sánh chính) có đường chấm tỉ lệ Hà Nội THỰC ĐO; lịch nhiệt và violin ở hàng dưới. KPI \"TB năm\" hiện \"chưa đủ dữ liệu\" khi có tháng < 10 ngày hợp lệ thay vì đưa ra số lệch.", 560),
  ...figure("gd4_trang2_us2_2161292.png", "Trang 2 – Y tế trường học (US2), trạm 2161292.",
    `Dự báo cho ${d(c292.target)}: trung vị ${vn(c292.median)}, khoảng 80 % ${vn(c292.lo80)}–${vn(c292.hi80)} µg/m³ chạm ngưỡng ${vi(c292.limit)} → mức "${AK.q4_level}". Câu trả lời "có vượt QCVN không" được viết thành chữ ngay dưới hình; dòng ghi chú nói rõ ngày mục tiêu không phải "ngày mai" theo lịch hôm nay.`, 560, "us2"),
  ...figure("gd4_trang2_us2_4946812.png", "Trang 2 khi chọn trạm 4946812 (chỉ trình diễn).",
    "Khung cảnh báo nét đứt lấy nội dung từ cấu hình (STATION_ROLES) nên không thể bị bỏ sót; có thêm cảnh báo cỡ mẫu.", 560),
  H2("9.1. Mức khuyến nghị"),
  P([`Quy tắc minh hoạ: "Bình thường" khi cận trên khoảng 80 % ≤ QCVN; "Hạn chế hoạt động gắng sức kéo dài" khi trung vị ≤ QCVN < cận trên 80 %; "Chuyển hoạt động gắng sức vào trong nhà" khi trung vị > QCVN. Hồi cứu tại 2161292, quy tắc "cận trên 80 % > QCVN" phát hiện ${vn(c292.rule_hit)} % số ngày vượt thật nhưng ${vn(c292.rule_fa)} % số lần cảnh báo là báo động sai.`]),
  NOTE("Quy tắc được đặt sau khi xem kết quả hồi cứu; nội dung khuyến nghị cần chuyên môn y tế xác nhận trước khi sử dụng. Dashboard ghi rõ điều này ngay dưới panel."),
  H2("9.2. Bằng chứng khả năng tiếp cận màu trên dashboard thật"),
  ...figure("gd4_mo_phong_trang1_us1.png", "Trang 1 dưới năm điều kiện: gốc, thang xám, mù đỏ, mù lục, mù lam.",
    "Thanh tỉnh đang chọn vẫn nổi bật trong cả năm điều kiện vì tối hơn rõ rệt các thanh khác (khác độ sáng, không chỉ khác sắc độ).", 560, "sim1"),
  ...figure("gd4_mo_phong_trang2_us2_2161292.png", "Trang 2 dưới năm điều kiện thị giác.",
    "Mức khuyến nghị đang áp dụng dùng nền đen chữ trắng và mũi tên ▶; trung vị dự báo là vòng tròn rỗng – đọc được trong mọi điều kiện.", 560, "sim2"),
];

// ------------------------------------------------------------------ Chương 10
const ev = N5.us_evaluation;
const ch10 = [
  H1("Chương 10. Đánh giá mức đáp ứng theo User Story"),
  P("Mỗi tiêu chí được đặt ở giai đoạn 2, trước khi có kết quả, và được đo bằng dữ liệu hoặc kiểm thử tự động. Tiêu chí cần người dùng thật được ghi \"Chưa kiểm chứng\" – đồ án không tự nhận đã khảo sát người dùng."),
  ...table(["Mã", "Tiêu chí", "Giá trị đo được", "Trạng thái", "Bằng chứng"], ev.map((e) => [e.id, e.criterion, e.measure, e.status, e.evidence]),
    [800, 2300, 3300, 1400, 1300], "Đánh giá theo tiêu chí chấp nhận", { size: 18, key: "eval",
      shade: (r) => (r[3].startsWith("Chưa") ? "F2F2F2" : undefined) }),
  H2("10.1. User Story 1 – cán bộ quản lý môi trường"),
  P([B("Đáp ứng được: "), `so sánh theo khu vực (33 tỉnh, 6 vùng), mùa (4 mùa + cả năm), năm (2016–2026 cho trạm đo, 2022–2026 cho CAMS), cả hai ngưỡng QCVN/WHO. Kết quả gợi ý thứ tự ưu tiên: vùng ${N5.rank2025_regions[0].region} (${vn(N5.rank2025_regions[0].share)} % ngày vượt QCVN theo CAMS năm 2025) và ${N5.rank2025_regions[1].region} (${vn(N5.rank2025_regions[1].share)} %), mùa Đông (Bảng ${tr("season")}), tháng 12–1 (Hình ${fr("dowmonth")}).`]),
  P([B("Giới hạn: "), "xếp hạng tỉnh dựa trên dữ liệu mô hình CAMS có độ lệch ngược chiều so với hai trạm Hà Nội; thiếu Ninh Bình; không có trạm đo ngoài Hà Nội để kiểm chứng."]),
  H2("10.2. User Story 2 – chuyên viên y tế trường học"),
  P([B("Đáp ứng được: "), `PM2.5 theo giờ (72 giờ cuối, hồ sơ giờ theo mùa với khung 3 giờ thấp nhất), dự báo ngày mai với khoảng 80 %/95 % có độ phủ đạt tiêu chí ±5 điểm % sau CQR, mức khuyến nghị 3 bậc, cảnh báo trạm và "dữ liệu đến ngày".`]),
  P([B("Giới hạn: "), `độ chính xác điểm chưa hơn persistence có ý nghĩa; khoảng 80 % rộng khoảng ${vn(m292[v292 + "_cqr"].width80)} µg/m³ nên thường chạm ngưỡng – quy tắc cảnh báo nhạy nhưng nhiều báo động sai; dữ liệu không thời gian thực.`]),
  H2("10.3. Kế hoạch kiểm chứng phần chưa thực hiện"),
  NOTDONE("Kiểm thử với người dùng (US1(c), US2(d)). Phụ lục A cung cấp kịch bản 5 nhiệm vụ, đáp án tham chiếu tính từ dữ liệu, phiếu SUS [19] và bảng ghi kết quả để sinh viên tự thực hiện. Báo cáo này không chứa bất kỳ kết quả khảo sát nào."),
];

// ------------------------------------------------------------------ Chương 11–12 + kết luận
const ch11 = [
  H1("Chương 11. Hạn chế"),
  numbered([B("Dữ liệu trạm: "), "chỉ có trạm ở Hà Nội; 7441 ngừng 04/2025; 2161292 thưa từ 12/2025 và thiếu theo giờ ban ngày năm 2026; 4946812 chưa xác minh thiết bị và có dao động 6 giờ bất thường; trạm mạng Hà Nội không ghi giấy phép dữ liệu."], "num2"),
  numbered([B("CAMS: "), "là dữ liệu mô hình, độ phân giải thô, một số tỉnh dùng chung ô; lệch so với số đo theo hai chiều khác nhau; thiếu Ninh Bình."], "num2"),
  numbered([B("Thống kê mô tả: "), "chỉ 2 năm đủ điều kiện ước lượng trung bình năm; tương quan thời tiết không phải nhân quả; cơ chế thiếu chỉ kiểm định gián tiếp, không loại trừ MNAR."], "num2"),
  numbered([B("Mô hình: "), "dùng thời tiết tái phân tích (đã quan sát) thay cho dự báo thời tiết – sai số vận hành thật sẽ lớn hơn; chưa hơn persistence có ý nghĩa; một bộ siêu tham số cố định; quy tắc cảnh báo đặt sau khi xem kết quả."], "num2"),
  numbered([B("Đánh giá: "), "chưa kiểm thử với người dùng; khả năng tiếp cận màu mới ở mức mô phỏng."], "num2"),
  numbered([B("Quyết định sau khi xem dữ liệu: "), "chọn 4946812, CQR, biến thể lgb_pm, quy tắc khuyến nghị – đều được ghi trong nhật ký (Phụ lục B) và báo cáo cả phương án gốc."], "num2"),
  H1("Chương 12. Hướng phát triển"),
  bullet([B("Dữ liệu: "), "bổ sung Ninh Bình và thời tiết tại vị trí 4946812; thêm trạm ngoài Hà Nội (TP. Hồ Chí Minh, các tỉnh phía Bắc) để kiểm chứng CAMS; liên hệ nhà cung cấp để xác minh thiết bị và giấy phép."]),
  bullet([B("Mô hình: "), "thay thời tiết tái phân tích bằng dự báo thời tiết (Open-Meteo Forecast) để đánh giá đúng điều kiện vận hành; hiệu chỉnh CAMS theo số đo (bias correction) và dùng CAMS dự báo làm đặc trưng; dự báo nhiều ngày; CQR thích nghi theo mùa."]),
  bullet([B("Dashboard: "), "lọc vùng bằng cách khoanh trên bản đồ; cập nhật tự động hằng ngày kèm kiểm tra độ trễ; xuất báo cáo PDF cho nhà trường."]),
  bullet([B("Đánh giá: "), "thực hiện kiểm thử người dùng theo Phụ lục A (3–5 người mỗi vai trò), đo SUS; kiểm tra màu với người mù màu thật; xây dựng nội dung khuyến nghị cùng chuyên gia y tế."]),
  H1("Kết luận"),
  P(`Đồ án đã xây dựng một quy trình tái lập được từ ${vi(N2.raw_rows_total)} dòng dữ liệu thô công khai đến dashboard hai trang cho hai User Story, với ${TS.tests} kiểm thử tự động và kiểm tra toàn vẹn dữ liệu thô. Về nội dung, PM2.5 tại Hà Nội vượt mức WHO ở phần lớn số ngày, cao nhất vào mùa Đông và trong điều kiện lớp biên thấp, gió yếu. Dự báo ngày mai bằng LightGBM chưa vượt trội persistence; giá trị chính của phần mô hình nằm ở khoảng dự báo đã hiệu chỉnh và cách trình bày bất định cho người ra quyết định. Các hạn chế về dữ liệu và phần đánh giá với người dùng thật được nêu rõ để người đọc tự đánh giá mức tin cậy.`),
];

// ------------------------------------------------------------------ tài liệu tham khảo
const refs = [
  "[1] World Health Organization (2024). Ambient (outdoor) air quality and health – Fact sheet. https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health",
  "[2] World Health Organization (2021). WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. https://iris.who.int/handle/10665/345329",
  "[3] Bộ Tài nguyên và Môi trường (2023). QCVN 05:2023/BTNMT – Quy chuẩn kỹ thuật quốc gia về chất lượng không khí (kèm Thông tư 01/2023/TT-BTNMT). https://tnmt.langson.gov.vn/upload/105376/20240404/01-btnmt-qc05_22dbf.pdf",
  "[4] OpenAQ. OpenAQ on AWS: https://docs.openaq.org/aws/about ; Dates and datetimes: https://docs.openaq.org/using-the-api/dates-datetimes",
  "[5] OpenAQ Explorer – trạm 7441, 2161292, 2161306, 4946812. https://explore.openaq.org/locations/7441",
  "[6] Open-Meteo. Historical Weather API. https://open-meteo.com/en/docs/historical-weather-api",
  "[7] Open-Meteo. Air Quality API (Copernicus Atmosphere Monitoring Service – CAMS). https://open-meteo.com/en/docs/air-quality-api",
  "[8] Quốc hội (2025). Nghị quyết 202/2025/QH15 về sắp xếp đơn vị hành chính cấp tỉnh. https://vbpl.vn/TW/Lists/vbpq/Attachments/179501/202_2025_QH15_648951.doc",
  "[9] Eos (2025). Bài viết về việc AirNow ngừng công bố dữ liệu quan trắc tại các đại sứ quán Hoa Kỳ. https://eos.org/?p=233407",
  "[10] aqicn.org. AirNet Sensor Data Quality Validation – Hà Nội: Công viên Nhân Chính - Khuất Duy Tiến (KK). https://aqicn.org/station/validation/@477292/",
  "[11] Tufte, E. R. (2001). The Visual Display of Quantitative Information (2nd ed.). Graphics Press.",
  "[12] Ware, C. (2012). Information Visualization: Perception for Design (3rd ed.). Morgan Kaufmann.",
  "[13] Munzner, T. (2014). Visualization Analysis and Design. CRC Press.",
  "[14] Okabe, M., & Ito, K. (2008). Color Universal Design (CUD). https://jfly.uni-koeln.de/color/",
  "[15] Ke, G. et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in NeurIPS 30, 3146–3154. https://proceedings.neurips.cc/paper/2017/file/6449f44a102fde848669bdd9eb6b76fa-Paper.pdf",
  "[16] Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. The Annals of Statistics, 17(3), 1217–1241. https://doi.org/10.1214/aos/1176347265",
  "[17] Cleveland, R. B., Cleveland, W. S., McRae, J. E., & Terpenning, I. (1990). STL: A seasonal-trend decomposition procedure based on loess. Journal of Official Statistics, 6(1), 3–73.",
  "[18] Hyndman, R. J., & Athanasopoulos, G. (2021). Forecasting: Principles and Practice (3rd ed.). OTexts. https://otexts.com/fpp3/",
  "[19] Brooke, J. (1996). SUS: A \"quick and dirty\" usability scale. In Usability Evaluation in Industry (pp. 189–194). Taylor & Francis.",
  "[20] Romano, Y., Patterson, E., & Candès, E. (2019). Conformalized Quantile Regression. Advances in NeurIPS 32. https://arxiv.org/abs/1905.03222",
  "[21] Bandara, K., Hyndman, R. J., & Bergmeir, C. (2021). MSTL: A Seasonal-Trend Decomposition Algorithm for Time Series with Multiple Seasonal Patterns. https://arxiv.org/abs/2107.13462",
  "[22] Machado, G. M., Oliveira, M. M., & Fernandes, L. A. F. (2009). A physiologically-based model for simulation of color vision deficiency. IEEE TVCG, 15(6), 1291–1298. https://doi.org/10.1109/TVCG.2009.113",
  "[23] W3C (2018). Web Content Accessibility Guidelines (WCAG) 2.1 – Contrast (Minimum). https://www.w3.org/TR/WCAG21/#contrast-minimum",
  "[24] Natural Earth. Admin 0 – Countries, point-of-view Vietnam (ne_10m_admin_0_countries_vnm). https://github.com/nvkelso/natural-earth-vector",
  "[25] Smith, N. J. colorspacious 1.1.2 (thư viện mô phỏng màu). https://github.com/njsmith/colorspacious",
  "[26] Rubin, D. B. (1976). Inference and missing data. Biometrika, 63(3), 581–592. https://doi.org/10.1093/biomet/63.3.581",
  "[27] Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. Econometrica, 55(3), 703–708. https://ideas.repec.org/a/ecm/emetrp/v55y1987i3p703-08.html",
];
const refSec = [H1("Tài liệu tham khảo"), ...refs.map((r) => P(r, { alignment: AlignmentType.LEFT, indent: { left: 567, hanging: 567 }, spacing: { after: 80, line: 276 } }))];

// ------------------------------------------------------------------ phụ lục
const appA = [
  H1("Phụ lục A. Kịch bản kiểm thử người dùng (để nhóm tự thực hiện)"),
  NOTDONE("Đồ án KHÔNG tự nhận đã khảo sát người dùng. Phụ lục này chỉ gồm kịch bản, đáp án tham chiếu và biểu mẫu trống."),
  P([B("Đối tượng: "), "3–5 người cho mỗi vai trò. Mỗi buổi khoảng 20 phút; ghi thời gian, số thao tác lọc, đúng/sai. Người hướng dẫn không gợi ý."]),
  ...table(["#", "Nhiệm vụ", "US", "Đáp án tham chiếu (tính từ dữ liệu)", "Đo"], [
    ["1", "Tỉnh nào nhiều ngày vượt QCVN nhất năm 2025 theo CAMS? Đây là số đo hay mô hình?", "US1", `${AK.q1_top_province_2025} (${vn(AK.q1_top_share)} %); dữ liệu MÔ HÌNH`, "Đúng/sai; số thao tác (mục tiêu ≤ 3)"],
    ["2", `Tháng nào năm ${AK.q2_year} có nhiều ngày vượt QCVN nhất tại trạm ${AK.q2_station}?`, "US1", `Tháng ${AK.q2_month_most_exceed} (${AK.q2_days} ngày)`, "Đúng/sai; số thao tác"],
    ["3", "Mùa nào PM2.5 biến động mạnh nhất (trạm 7441)?", "US1", `Đông (IQR ${vn(AK.q3_iqr_by_season_7441["Đông"])} µg/m³)`, "Đúng/sai; thời gian"],
    ["4", `Khoảng dự báo cho ngày ${d(AK.q4_target)} tại trạm ${AK.q4_station} có chạm QCVN không? Quyết định với tiết thể dục ngoài trời?`, "US2", `Có (cận trên 80 % = ${vn(AK.q4_hi80)} > ${vi(AK.q4_limit)}); mức "${AK.q4_level}"`, "Thời gian (mục tiêu ≤ 30 giây)"],
    ["5", "Dữ liệu cập nhật đến ngày nào? Trạm đang xem có hạn chế gì?", "US2", `${AK.q5_data_until}; trượt C3, chỉ đánh giá hồi cứu`, "Nhận ra banner và cảnh báo"],
  ], [400, 3200, 600, 3000, 1900], "Nhiệm vụ kiểm thử và đáp án tham chiếu", { size: 18 }),
  ...table(["Người tham gia", "Vai trò", "NV1 đúng / thao tác", "NV2", "NV3", "NV4 thời gian (giây)", "NV5", "SUS (0–100)"],
    [1, 2, 3, 4, 5].map((i) => [`P${i}`, "", "", "", "", "", "", ""]), [1300, 1200, 1300, 1000, 1000, 1300, 1000, 1000],
    "Biểu mẫu ghi kết quả (để trống – chưa thực hiện)", { size: 19 }),
  P([B("Phiếu sau kiểm thử: "), "thang SUS 10 câu [19] và 2 câu mở: (1) điều gì khó hiểu nhất? (2) cần thêm thông tin gì để ra quyết định?"]),
];
const logRows = fs.readFileSync(path.join(ROOT, "Reports/NHAT_KY_QUYET_DINH.md"), "utf8").split("\n")
  .filter((l) => /^\|\s*\d{2}\/\d{2}\/\d{4}/.test(l)).map((l) => l.split("|").slice(1, -1).map((c) => c.trim().replace(/\*\*/g, "").replace(/`/g, "")));
const appB = [
  H1("Phụ lục B. Nhật ký quyết định phương pháp"),
  P("Trích nguyên văn từ Reports/NHAT_KY_QUYET_DINH.md. Cột cuối cho biết quyết định có được đưa ra sau khi đã xem dữ liệu hay không – để người đánh giá thấy rõ mức độ phụ thuộc vào dữ liệu."),
  ...table(["Ngày", "Quyết định", "Căn cứ", "Ai quyết", "Sau khi xem dữ liệu?"], logRows, [1000, 3600, 2500, 1000, 1000], "Nhật ký quyết định", { size: 17 }),
];
const appC = [
  H1("Phụ lục C. Bảng đối chiếu yêu cầu – vị trí đáp ứng – trạng thái"),
  P(`Sinh tự động bởi Source/requirements_check.py; trạng thái "Đạt" chỉ khi mọi phép kiểm tự động (tệp tồn tại, nội dung, kiểm thử pytest, điều kiện số) đều qua. Tổng hợp: ${Object.entries(reqCount).map(([k, v]) => `${k}: ${v}`).join("; ")} trên ${RQ.length} yêu cầu.`),
  ...table(["Mã", "Yêu cầu", "Vị trí đáp ứng", "Trạng thái", "Ghi chú"], RQ.map((r) => [`${r.group === "Đề bài" ? "ĐB " : r.group === "Đề cương" ? "ĐC " : "BS "}${r.code}`, r.requirement, r.where, r.status, r.note]),
    [800, 3200, 2600, 1100, 1400], "Đối chiếu yêu cầu (ĐB = đề bài Final_Project.docx; ĐC = đề cương đồ án)", { size: 16,
      shade: (r) => (r[3] !== "Đạt" ? "EDEDED" : undefined) }),
  P([B("Kiểm thử tự động: "), `${TS.tests} kiểm thử, ${TS.failures} thất bại: ${TS.cases.join("; ")}.`]),
];
const appD = [
  H1("Phụ lục D. Hướng dẫn chạy lại và cấu trúc sản phẩm"),
  numbered("Cài Python 3.11–3.13, Node.js 18+, Graphviz (lệnh dot), Google Chrome (chỉ để chụp màn hình).", "num3"),
  numbered("Giải nén dự án; tạo môi trường: python -m venv .venv; kích hoạt; pip install -r requirements.txt; npm install --no-save docx pptxgenjs react react-dom react-icons sharp.", "num3"),
  numbered("Tải dữ liệu (chỉ khi chưa có Data/raw): python -m Source.download_openaq và python -m Source.download_openmeteo all.", "num3"),
  numbered("Chạy lại toàn bộ từ dữ liệu thô: python -m Source.run_all → dựng lại Data/processed, Figures, báo cáo giữa kỳ, cuối kỳ, slide, câu hỏi bảo vệ, bảng đối chiếu.", "num3"),
  numbered("Mở dashboard: mở App/index.html.", "num3"),
  ...table(["Thư mục / tệp", "Nội dung"], [
    ["Data/raw", "Dữ liệu gốc – không chỉnh sửa; manifest SHA-256"], ["Data/processed", "Bảng sạch (parquet), kết quả JSON, dự báo"],
    ["Data/data_dictionary", "Từ điển dữ liệu thô, đã xử lý, dự báo"], ["Source/", "Mã nguồn Python và JS"], ["Notebooks/", "Notebook GĐ3 đã chạy"],
    ["App/index.html", "Dashboard web tĩnh"], ["Figures/", "Mọi hình (gd1–gd5)"], ["Reports/", "Báo cáo giữa kỳ, cuối kỳ, slide, báo cáo từng giai đoạn, nhật ký"],
    ["Reports/latex/", "Mã nguồn LaTeX: báo cáo tổng kết và slide thuyết minh (PDF tương ứng trong Reports/)"], ["Tests/", `${TS.tests} kiểm thử tự động`], ["README.md, CAU_HOI_BAO_VE.md", "Hướng dẫn; 20 câu hỏi bảo vệ"],
  ], [3000, 6100], "Cấu trúc sản phẩm", { size: 20 }),
];

// ------------------------------------------------------------------ document
const hstyle = (size, before, after, lvl, pb = false) => ({ run: { font: FONT, size, bold: true, color: "000000" },
  paragraph: { spacing: { before, after }, keepNext: true, keepLines: true, outlineLevel: lvl, pageBreakBefore: pb } });
const numCfg = (ref) => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] });
const doc = new Document({
  creator: "Nhóm " + N5.student.name, title: "Báo cáo cuối kỳ – PM2.5 Việt Nam", description: "Đồ án Trực quan hoá dữ liệu",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(30, 360, 200, 0, true) },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(27, 240, 120, 1) },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(26, 200, 100, 2) },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } },
      { level: 1, format: LevelFormat.BULLET, text: "+", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1134, hanging: 283 } } } }] },
    numCfg("num"), numCfg("num2"), numCfg("num3"),
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })] })] }) },
    children: [...cover, ...front, ...ch1, ...ch2, ...ch3, ...ch4, ...ch5, ...ch6, ...ch7, ...ch8, ...ch9, ...ch10, ...ch11, ...refSec, ...appA, ...appB, ...appC, ...appD],
  }],
});
const out = path.join(ROOT, "Reports", "BaoCao_CuoiKy_PM25.docx");
fs.writeFileSync(MAPF, JSON.stringify({ fig: figIdx, tab: tabIdx }));
const unresolved = JSON.stringify(PREV) !== JSON.stringify({ fig: figIdx, tab: tabIdx });
Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(out, buf);
  console.log("->", path.relative(ROOT, out), `(${figNo} hình, ${tabNo} bảng)`, unresolved ? "– tham chiếu chéo đã thay đổi: HÃY CHẠY LẠI LẦN 2" : "– tham chiếu chéo ổn định");
  if (unresolved) process.exitCode = 3;
});

// Báo cáo giữa kỳ (GĐ2) – dựng bằng docx-js.
// Mọi con số đọc từ Data/processed/gd2_numbers.json (sinh bởi python -m Source.gd2_numbers).
// Chạy: node Source/build_midterm_docx.js  ->  Reports/BaoCao_GiuaKy_PM25.docx
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, PageBreak, TableOfContents, Footer, PageNumber,
  LevelFormat, PageOrientation,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
fs.mkdirSync(path.join(ROOT, "Reports"), { recursive: true });
const N = JSON.parse(fs.readFileSync(path.join(ROOT, "Data/processed/gd2_numbers.json"), "utf8"));
const F = N.fmt, S = N.stations, T = N.thresholds;
const FIG = (f) => path.join(ROOT, "Figures", f);
const vn = (x, nd = 1) => Number(x).toLocaleString("de-DE", { minimumFractionDigits: nd, maximumFractionDigits: nd });
const d = (iso) => iso.split("-").reverse().join("/"); // yyyy-mm-dd -> dd/mm/yyyy

const FONT = "Times New Roman";
const BODY = 26; // 13 pt
const W = 9071;  // độ rộng vùng chữ A4 với lề trái 3 cm, phải 2 cm (DXA)

// ------------------------------------------------------------------ helpers
const R = (t, o = {}) => new TextRun({ text: t, font: FONT, size: BODY, ...o });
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
const numbered = (parts) => P(parts, { numbering: { reference: "num", level: 0 }, spacing: { after: 60, line: 300 } });

let figNo = 0, tabNo = 0;
function figure(file, caption, comment, widthPx = 600) {
  const buf = fs.readFileSync(FIG(file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  figNo += 1;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) },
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
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: String(txt).split("\n").map((line) => new Paragraph({ spacing: { after: 0, line: 260 },
      children: [R(line, { size: opts.size || 22, bold: head })] })),
  });
  tabNo += 1;
  return [
    new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
      children: [R(`Bảng ${tabNo}. `, { bold: true, size: 24 }), R(caption, { italics: true, size: 24 })] }),
    new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: scaled,
      rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true)) }),
        ...rows.map((r) => new TableRow({ children: r.map((c, i) => cell(c, i, false, opts.shade && opts.shade(r))) }))] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}
// khối đánh dấu phần chờ dữ liệu / chú ý – viền đứt + nền xám nhạt (in đen trắng vẫn nhận ra)
function callout(label, parts) {
  return new Paragraph({
    spacing: { before: 120, after: 160, line: 300 },
    shading: { fill: "EDEDED", type: ShadingType.CLEAR, color: "auto" },
    border: { top: { style: BorderStyle.DASHED, size: 8, color: "000000", space: 4 },
      bottom: { style: BorderStyle.DASHED, size: 8, color: "000000", space: 4 },
      left: { style: BorderStyle.DASHED, size: 8, color: "000000", space: 6 },
      right: { style: BorderStyle.DASHED, size: 8, color: "000000", space: 6 } },
    children: [R(label + " ", { bold: true, size: 24 }), ...(Array.isArray(parts) ? parts : [parts]).map((x) => (typeof x === "string" ? R(x, { size: 24 }) : x))],
  });
}
const WAIT = (parts) => callout("⏳ CHỜ DỮ LIỆU –", parts);
const NOTE = (parts) => callout("ⓘ Lưu ý –", parts);

// ------------------------------------------------------------------ số liệu dẫn xuất
const s7441 = S["7441"], s292 = S["2161292"], s306 = S["2161306"], s812 = S["4946812"];
const cv = N.cams_vs_station;
const cvc = (loc) => cv.find((r) => r.station === loc && r.period === "ngày chung hai trạm");
const cvAll = (loc) => cv.find((r) => r.station === loc && r.period === "toàn bộ");
const groupsTxt = N.cams_shared_groups.map((g) => g.join(" – ")).join("; ");
const provGroups = N.cams_shared_groups.filter((g) => g.filter((x) => !x.startsWith("trạm")).length >= 2);
const roleVi = { primary: "Đánh giá dự báo chính (hồi cứu)", demo: "Chỉ trình diễn", descriptive: "Mô tả lịch sử", rejected: "Đã loại" };
const cRes = (s) => s.C.map((x) => x.replace("→", "–"));

// ------------------------------------------------------------------ nội dung
const cover = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 60 }, children: [R("KHOA TOÁN ỨNG DỤNG", { bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1400 }, children: [R("Học phần: Trực quan hoá dữ liệu", {})] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("BÁO CÁO GIỮA KỲ", { bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [R("TRỰC QUAN HOÁ VÀ DỰ BÁO NGẮN HẠN PM2.5 TẠI VIỆT NAM:", { bold: true, size: 30 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1400 }, children: [R("HỖ TRỢ QUẢN LÝ MÔI TRƯỜNG VÀ CẢNH BÁO SỨC KHOẺ CỘNG ĐỒNG", { bold: true, size: 30 })] }),
  new Paragraph({ alignment: AlignmentType.LEFT, indent: { left: 2600 }, spacing: { after: 80 }, children: [R("Giảng viên hướng dẫn: " + N.student.lecturer)] }),
  new Paragraph({ alignment: AlignmentType.LEFT, indent: { left: 2600 }, spacing: { after: 80 }, children: [R("Nhóm sinh viên thực hiện:")] }),
  new Paragraph({ alignment: AlignmentType.LEFT, indent: { left: 2600 }, spacing: { after: 80 }, children: [R(N.student.members.map(m => m.name + " (" + m.id + ")").join("; "))] }),
  new Paragraph({ alignment: AlignmentType.LEFT, indent: { left: 2600 }, spacing: { after: 1600 }, children: [R("Hình thức: nhóm " + N.student.members.length + " sinh viên")] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [R("Tháng 12/2026")] }),
  new Paragraph({ children: [new PageBreak()] }),
];

const front = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("MỤC LỤC", { bold: true, size: 28 })] }),
  new TableOfContents("Mục lục", { hyperlink: true, headingStyleRange: "1-2" }),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [R("QUY ƯỚC TRÌNH BÀY", { bold: true, size: 28 })] }),
  bullet([B("Nguồn số liệu: "), `mọi con số trong báo cáo được sinh tự động từ mã nguồn (tệp Data/processed/gd2_numbers.json, tạo lúc ${N.generated_from.slice(0, 16).replace("T", " ")}); không có số gõ tay.`]),
  bullet([B("Giờ: "), "mọi mốc thời gian quy về giờ Việt Nam (UTC+7). Ngày được viết dd/mm/yyyy."]),
  bullet([B("Đo đạc và mô hình: "), "PM2.5 tại trạm OpenAQ là số đo; PM2.5 CAMS là DỮ LIỆU MÔ HÌNH và luôn được ghi rõ như vậy ở mọi nơi sử dụng."]),
  bullet([B("Khối "), B("⏳ CHỜ DỮ LIỆU"), ": nội dung phụ thuộc phần dữ liệu chưa tải xong (Open-Meteo cho Ninh Bình và cho vị trí trạm 4946812); sẽ cập nhật khi có dữ liệu."]),
  bullet([B("Khối "), B("ⓘ Lưu ý"), ": điểm hạn chế hoặc quyết định cần người đọc chú ý."]),
  bullet([B("Kết quả phân tích (EDA, mô hình) "), "thuộc giai đoạn 3 và chưa có trong báo cáo này; báo cáo giữa kỳ chỉ trình bày bài toán, dữ liệu, quy trình, User Story và thiết kế."]),
  new Paragraph({ children: [new PageBreak()] }),
];

const ch1 = [
  H1("Chương 1. Bối cảnh và bài toán"),
  H2("1.1. Lĩnh vực và vấn đề thực tế"),
  P(["Ô nhiễm không khí là một rủi ro sức khoẻ môi trường hàng đầu. Theo Tổ chức Y tế Thế giới (WHO), ô nhiễm không khí ngoài trời ước tính gây 4,2 triệu ca tử vong sớm trên toàn cầu năm 2019, và 99 % dân số thế giới khi đó sống ở nơi chưa đạt mức khuyến nghị của WHO [1]. Bụi mịn được WHO xác định là nguyên nhân gây bệnh tim mạch, hô hấp và ung thư [1]."]),
  P([`Tại Hà Nội, chuỗi đo PM2.5 dài nhất có trên kho dữ liệu công khai OpenAQ là trạm Đại sứ quán Hoa Kỳ (mã 7441), có số liệu từ ${d(s7441.first)} đến ${d(s7441.last)}; AirNow ngừng công bố dữ liệu của các trạm đại sứ quán từ 04/03/2025 [9]. Trung bình các giờ dùng được của trạm này là ${F["7441"].mean_hourly} µg/m³ (thống kê sơ bộ trên dữ liệu thô đã loại mã thiếu; sẽ kiểm chứng lại sau bước làm sạch ở giai đoạn 3), cao gấp nhiều lần mức hướng dẫn trung bình năm ${vn(T.who_annual, 0)} µg/m³ của WHO [2] và mức ${vn(T.qcvn_annual, 0)} µg/m³ của QCVN 05:2023/BTNMT [3]. Phép so sánh này chỉ mang tính định hướng: trung bình theo giờ không phải trung bình năm theo định nghĩa của quy chuẩn.`]),
  P(["Hai nhóm người dùng cần thông tin PM2.5 theo những cách khác nhau. Cơ quan quản lý môi trường cần so sánh giữa các khu vực, các mùa, các năm để ưu tiên nơi và thời điểm can thiệp. Nhà trường cần biết diễn biến theo giờ và dự báo cho ngày hôm sau để sắp xếp hoạt động ngoài trời cho học sinh. Đồ án xây dựng một sản phẩm trực quan hoá phục vụ cả hai nhóm này."]),
  H2("1.2. Ngưỡng tham chiếu"),
  ...table(["Văn bản", "PM2.5 trung bình 24 giờ (µg/m³)", "PM2.5 trung bình năm (µg/m³)", "Ghi chú"], [
    ["QCVN 05:2023/BTNMT [3]", `${vn(T.qcvn_before, 0)} (đến 31/12/2025)\n${vn(T.qcvn_from_2026, 0)} (từ 01/01/2026)`, vn(T.qcvn_annual, 0), "Đơn vị quy chuẩn là µg/Nm³ (điều kiện tiêu chuẩn); dữ liệu trạm và CAMS là µg/m³ ở điều kiện thực."],
    ["WHO AQG 2021 [2]", vn(T.who_24h, 0), vn(T.who_annual, 0), "Mức khuyến nghị, không có tính pháp lý."],
  ], [2400, 2200, 1600, 3400], "Ngưỡng PM2.5 dùng trong đồ án (đã đối chiếu văn bản gốc)"),
  NOTE(`Ngưỡng QCVN 24 giờ thay đổi ngay trong chuỗi dữ liệu (50 → 45 µg/m³ từ 01/01/2026). Số ngày vượt chuẩn sẽ được tính theo ngưỡng có hiệu lực ở từng ngày, đồng thời báo cáo thêm theo cả hai ngưỡng để so sánh các năm một cách nhất quán.`),
  H2("1.3. Mục tiêu và câu hỏi nghiên cứu"),
  P("Mục tiêu của đồ án là xây dựng quy trình tái lập được, đi từ dữ liệu thô công khai đến một dashboard trả lời ba câu hỏi sau:"),
  numbered([B("Q1. "), "PM2.5 biến động thế nào theo giờ trong ngày, thứ trong tuần, mùa và năm?"]),
  numbered([B("Q2. "), "Các biến thời tiết liên hệ ra sao với PM2.5? Phần này chỉ mô tả mối liên hệ, không kết luận nhân quả."]),
  numbered([B("Q3. "), "Dự báo PM2.5 trung bình ngày mai sai số bao nhiêu, và khoảng dự báo có đáng tin không?"]),
  P(["Phạm vi gồm: số đo tại các trạm OpenAQ ở Hà Nội, thời tiết tái phân tích tại vị trí trạm và tỉnh lỵ, và PM2.5 mô hình CAMS cho 34 tỉnh, thành phố (theo Nghị quyết 202/2025/QH15 [8]). Ngoài phạm vi: suy luận nhân quả, phân bổ nguồn thải, và dự báo xa hơn một ngày."]),
];

const stationRows = ["7441", "2161292", "4946812", "2161306"].map((k) => {
  const s = S[k];
  return [`${k}\n${s.name}`, `${d(s.first)} – ${d(s.last)}`, s.step_min >= 60 ? "1 giờ" : `${vn(s.step_min, 0)} phút`,
    `${F[k].valid_days} / ${F[k].calendar_days}`, F[k].pairs, cRes(s).join("\n"), roleVi[s.role]];
});

const ch2 = [
  H1("Chương 2. Dữ liệu"),
  H2("2.1. Nguồn dữ liệu"),
  P(["Đồ án chỉ dùng dữ liệu thật, công khai và có thể kiểm tra lại. Dữ liệu được tải bằng script và lưu nguyên trạng trong thư mục Data/raw, kèm danh mục tệp có mã băm SHA-256 để kiểm tra toàn vẹn. ", `Tổng cộng có ${F.raw_rows_total} dòng dữ liệu thô (gồm cả trạm đã loại), vượt xa mức tối thiểu 1.000 dòng mà đề bài yêu cầu.`]),
  ...table(["Nguồn", "Nội dung", "Loại", "Phạm vi thời gian (UTC)", "Số dòng", "Giấy phép"], [
    ["OpenAQ archive (AWS) [4][5]", "PM2.5 và các chất khác tại 4 trạm Hà Nội", "ĐO ĐẠC", "2016 – 12/2026", vn(Object.values(S).reduce((a, s) => a + s.rows_all, 0), 0), "Theo nhà cung cấp: 7441 US Public Domain; các trạm mạng Hà Nội không ghi giấy phép"],
    ["Open-Meteo Historical Weather [6]", "10 biến thời tiết theo giờ", "Tái phân tích", `${N.weather.time_min_utc.slice(0, 10)} – ${N.weather.time_max_utc.slice(0, 10)}`, F.weather_rows, "CC BY 4.0"],
    ["Open-Meteo Air Quality – CAMS global [7]", "PM2.5, PM10 cho tỉnh lỵ và vị trí trạm", "MÔ HÌNH", `${N.cams.time_min_utc.slice(0, 10)} – ${N.cams.time_max_utc.slice(0, 10)}`, F.cams_rows, "CC BY 4.0; ghi nguồn CAMS"],
  ], [1900, 2000, 1000, 1700, 1100, 2000], "Nguồn dữ liệu", { size: 20 }),
  WAIT([`Open-Meteo hiện có ${N.provinces_with_cams}/34 tỉnh; còn thiếu ${N.provinces_missing.join(", ")}. Lần geocode đầu chọn nhầm một địa danh trùng tên ở Đà Nẵng, nên ${N.quarantined_files} tệp tải theo toạ độ sai đã được cách ly (giữ nguyên nội dung, không dùng). Cũng chưa có thời tiết và CAMS tại vị trí trạm 4946812. Script đã sửa (bản GĐ1-v4) sẽ tải lại hai phần này.`]),
  H2("2.2. Trạm đo và vai trò trong đồ án"),
  P([`Các trạm được đánh giá bằng ba tiêu chí cố định, đặt ra trước khi tải hai trạm ứng viên: C1 – có ít nhất ${T.C1} cặp ngày liên tiếp (D, D+1) đều hợp lệ; C2 – mỗi tháng từ 1 đến 12 có ít nhất ${T.C2} ngày hợp lệ (gộp các năm); C3 – ít nhất ${vn(T.C3 * 100, 0)} % số ngày hợp lệ trong khoảng 6 tháng gần nhất. Một ngày được coi là hợp lệ khi có ít nhất ${T.min_hours_day} giờ dữ liệu dùng được.`]),
  ...table(["Trạm", "Thời gian phủ", "Bước gốc", "Ngày hợp lệ / số ngày", "Cặp (D, D+1)", "Kết quả C1 · C2 · C3", "Vai trò"], stationRows,
    [1700, 1350, 700, 1000, 750, 2700, 1100], "Đánh giá các trạm OpenAQ tại Hà Nội", { size: 18 }),
  ...figure("gd2_h2_ngay_hop_le.png", "Dòng thời gian ngày hợp lệ (≥ 18 giờ dữ liệu) của bốn trạm OpenAQ tại Hà Nội.",
    [`Trạm 7441 có chuỗi dài nhất nhưng ngừng từ ${d(s7441.last)}. Trạm 2161292 đầy đủ trong 2024–2025 rồi thưa hẳn từ tháng 12/2025. Trạm 4946812 bắt đầu từ ${d(s812.first)} và chỉ ổn định từ tháng 2/2026. Không có trạm nào vừa có chuỗi dài vừa có dữ liệu hiện hành tốt. Vì vậy mỗi trạm được giao một vai trò riêng và không ghép các chuỗi với nhau.`]),
  P([B("Quyết định (phương án B+, nhóm duyệt ngày 13/12/2026). "), `Trạm 2161292 là trạm đánh giá dự báo chính. Trạm này đạt C1, C2 nhưng trượt C3, nên chỉ được đánh giá hồi cứu. Trạm 4946812 chỉ dùng để trình diễn "dự báo ngày mai" với dữ liệu hiện hành. Hai trạm có hai mô hình riêng; sai số của chúng không bao giờ được gộp. Ngưỡng C1–C3 được giữ nguyên, không điều chỉnh. Trạm 2161306 bị loại vì trượt cả ba tiêu chí và có giá trị lên tới ${F["2161306"].max_hourly} µg/m³.`]),
  NOTE([`Trạm 4946812 `, B("không đạt C1, C2"), ` (${F["4946812"].pairs} cặp; tháng 1 mới có rất ít ngày hợp lệ). Trạm được thêm `, B("sau khi đã xem dữ liệu"), `, và `, B("loại thiết bị chưa xác minh"), `: OpenAQ xếp là "Reference grade – Government Monitor", nhưng aqicn gắn hậu tố "(KK)" và đưa trạm vào dịch vụ kiểm định cảm biến [10]. Mọi sai số của trạm này chỉ mang tính tham khảo vì cỡ mẫu nhỏ.`]),
  H2("2.3. Chất lượng dữ liệu thô (kết quả giai đoạn 1)"),
  bullet([B("Mã thiếu dữ liệu nằm lẫn trong giá trị đo: "), `trạm 7441 dùng mã −999 (${F["7441"].sentinels} bản ghi), trạm 2161292 dùng mã −9999 (${F["2161292"].sentinels} bản ghi). Các mã này được đếm và đánh dấu riêng, tách khỏi ${F["7441"].negatives} giá trị âm thật của 7441. Nếu coi mã thiếu là số đo, độ phủ và giá trị trung bình sẽ bị sai lệch nặng.`]),
  bullet([B("Toàn vẹn và trùng lặp: "), `${F.openaq_files_total} tệp OpenAQ khớp SHA-256 với danh mục tệp; không có bản ghi trùng hoặc xung đột ở cả bốn trạm. Mọi mốc thời gian trong tệp gốc mang độ lệch +07:00.`]),
  bullet([B("Quy ước thời gian: "), "OpenAQ dùng chuẩn \"kết thúc giờ\": mốc 03:00 là dữ liệu từ 02:00 đến 02:59 [4]. Chuỗi giờ được đánh chỉ số theo giờ bắt đầu, nên một ngày gồm các giờ từ 00:00–01:00 đến 23:00–24:00 theo giờ Việt Nam."]),
  bullet([B("Độ phân giải khác nhau: "), `trạm 4946812 ghi mẫu 5 phút (${F["4946812"].records_pm25} bản ghi PM2.5). Dữ liệu này được quy về trung bình giờ, với điều kiện mỗi giờ có ít nhất 9/12 mẫu.`]),
  bullet([B("Khoảng trống: "), `khoảng trống dài nhất là ${vn(s7441.longest_gap_h, 0)} giờ ở trạm 7441 và ${vn(s292.longest_gap_h, 0)} giờ ở trạm 2161292. Chỉ khoảng trống ≤ ${T.max_interp_h} giờ mới được phép nội suy (giai đoạn 3).`]),
  bullet([B("Thời tiết: "), `biến độ cao lớp biên trống trong ${N.weather.boundary_layer_height_missing_span_utc.map((x) => d(x.slice(0, 10))).join(" – ")} ở mọi điểm (khoảng trống phía nguồn). Nhiệt độ điểm sương âm là hợp lệ về mặt vật lý.`]),
  H2("2.4. PM2.5 CAMS – dữ liệu mô hình"),
  P([`CAMS được dùng để so sánh giữa các tỉnh, vì ngoài Hà Nội không có trạm đo công khai đủ dài. Có hai phát hiện ảnh hưởng tới cách trình bày. Thứ nhất, toạ độ ô lưới mà API trả về đã được làm tròn, không cho biết đúng ô mô hình. Do đó tiêu chí "trùng ô" được xác định bằng chuỗi PM2.5 trùng hệt nhau. Theo tiêu chí này, ${N.cams.n_points} điểm thuộc ${N.cams.n_cells} ô khác nhau, và các nhóm dùng chung ô là: ${groupsTxt}. Thứ hai, ranh giới ô đi qua khoảng kinh độ 105,8°E, nên hai trạm Hà Nội tuy chỉ cách nhau ${vn(N.distance_7441_2161292_km, 1)} km lại thuộc hai ô khác nhau.`]),
  ...table(["Trạm", "Giai đoạn", "Số ngày", "TB đo", "TB CAMS", "Lệch (CAMS − đo)", "MAE", "RMSE", "r Pearson"],
    cv.map((r) => [String(r.station), r.period, String(r.n_days), vn(r.mean_station), vn(r.mean_cams), vn(r.bias_cams_minus_station), vn(r.MAE), vn(r.RMSE), vn(r.pearson_r, 2)]),
    [800, 1500, 700, 700, 800, 1100, 700, 700, 800], "Đối chiếu PM2.5 CAMS (mô hình) với số đo tại Hà Nội theo trung bình ngày (µg/m³)", { size: 20 }),
  P([`Trên ${cvc(7441).n_days} ngày cả hai trạm cùng có số đo (${d(cvc(7441).from)} – ${d(cvc(7441).to)}), CAMS theo được biến động ngày với hệ số tương quan khoảng ${vn(cvc(7441).pearson_r, 2)}–${vn(cvc(2161292).pearson_r, 2)}. Tuy nhiên, mức tuyệt đối lệch ngược chiều nhau giữa hai trạm: ${vn(cvc(7441).bias_cams_minus_station)} µg/m³ ở trạm 7441 và +${vn(cvc(2161292).bias_cams_minus_station)} µg/m³ ở trạm 2161292. Hệ quả cho thiết kế: so sánh CAMS giữa các tỉnh chỉ được trình bày như `, B("thứ hạng tương đối của mô hình"), `, không trình bày như số ngày vượt chuẩn thực đo. ${provGroups.length} cặp tỉnh dùng chung ô CAMS sẽ được gắn cờ "không phân biệt được" trên mọi biểu đồ so sánh tỉnh.`]),
  WAIT(["Nhóm tỉnh dùng chung ô có thể thay đổi khi có dữ liệu Ninh Bình. Phép đối chiếu CAMS với trạm 4946812 sẽ được bổ sung khi tải xong CAMS tại vị trí trạm này."]),
  H2("2.5. Phân loại dữ liệu"),
  P("Bảng 5 phân loại các biến thô theo thang đo mà đề bài yêu cầu. Đơn vị đo được đọc trực tiếp từ tệp gốc. Hướng gió là biến khoảng có tính chu kỳ, nên sẽ được mã hoá sin/cos. Dữ liệu thô không có biến thứ tự, vì vậy giai đoạn 3 sẽ tạo các biến dẫn xuất có thứ tự để phục vụ trực quan hoá (các dòng có ghi \"dự kiến\")."),
  ...table(["Nguồn", "Biến", "Kiểu biến", "Đơn vị", "Mô tả"],
    [...N.data_dictionary.map((r) => [r.nguon, r.bien, r.kieu_bien, r.don_vi, r.mo_ta]),
      ["dẫn xuất (dự kiến)", "muc_nguong", "thứ tự", "–", "Mức ngày: ≤ WHO 15 < ≤ QCVN < vượt QCVN"],
      ["dẫn xuất (dự kiến)", "mua", "định danh (chu kỳ)", "–", "Mùa khô lạnh / chuyển tiếp / mưa (định nghĩa theo tháng, chốt ở GĐ3)"],
      ["dẫn xuất (dự kiến)", "gio, thu", "thời gian (chu kỳ)", "giờ / thứ", "Giờ trong ngày, thứ trong tuần theo UTC+7"],
      ["dẫn xuất (dự kiến)", "pm25_ngay", "tỉ lệ", "µg/m³", `Trung bình 24 giờ, chỉ tính khi ≥ ${T.min_hours_day} giờ`],
    ], [1300, 1900, 1400, 1100, 3400], "Từ điển dữ liệu (rút gọn) và kiểu biến", { size: 19 }),
];

const ch3 = [
  H1("Chương 3. Quy trình xử lý và trực quan hoá"),
  ...figure("gd2_h1_quy_trinh.png", "Quy trình từ dữ liệu thô đến sản phẩm. Khối nền xám đậm: đã xong (giai đoạn 1); khối viền đứt: dữ liệu mô hình.",
    "Quy trình đi một chiều, mỗi bước ghi kết quả ra tệp nên có thể chạy lại từ đầu bằng một lệnh. Dữ liệu thô không bao giờ bị sửa; mọi bất thường chỉ được đánh dấu bằng cờ. Hai nhánh EDA và dự báo dùng chung một bộ dữ liệu đã xử lý, nên số liệu trên dashboard nhất quán với báo cáo.", 620),
  ...table(["Bước", "Xử lý chính", "Đầu ra", "GĐ", "Trạng thái"], [
    ["Tải dữ liệu", "Tải từ S3 không cần tài khoản; Open-Meteo theo năm, tự thử lại khi bị giới hạn", "Data/raw + manifest SHA-256", "1", "Xong (trừ Ninh Bình, điểm 4946812)"],
    ["Kiểm tra chất lượng", "Mã thiếu, giá trị âm, kẹt ≥ 4 giờ, Hampel 24 giờ, > 1000 µg/m³, khoảng trống, ngày hợp lệ", "Báo cáo chất lượng, hình độ phủ", "1", "Xong"],
    ["Làm sạch", "Chuyển về UTC+7; quy dữ liệu 5 phút về giờ; gắn cờ (không xoá); trung bình ngày khi ≥ 18 giờ", "Data/processed", "3", "Chưa làm"],
    ["Dữ liệu thiếu", "Ma trận thiếu; phân tích cơ chế thiếu; nội suy ≤ 3 giờ; che dữ liệu nhân tạo để đo sai số nội suy", "Hình + bảng sai số", "3", "Chưa làm"],
    ["EDA", "Histogram, ECDF, violin; chuỗi thời gian; phân rã STL [17]; tương quan Spearman; bản đồ", "Hình có đánh số", "3", "Chưa làm"],
    ["Bất định", "Block bootstrap [16] cho khoảng tin cậy của trung bình và số ngày vượt chuẩn", "Khoảng tin cậy 95 %", "3", "Chưa làm"],
    ["Dự báo D+1", "Persistence vs LightGBM quantile [15]; kiểm định rolling-origin [18]; mỗi trạm một mô hình", "MAE, RMSE, độ phủ khoảng 80/95 %", "3", "Chưa làm"],
    ["Dashboard", "HTML/JavaScript + Plotly; hai trang cho hai User Story", "App/index.html", "4", "Chưa làm"],
  ], [1400, 3700, 1900, 500, 1600], "Các bước xử lý", { size: 20 }),
  H2("3.1. Nguyên tắc chống rò rỉ dữ liệu trong dự báo"),
  P("Dự báo được phát hành lúc 20:00 ngày D cho PM2.5 trung bình 24 giờ của ngày D+1. Mô hình chỉ dùng thông tin đã có tại thời điểm phát hành, gồm PM2.5 và thời tiết tái phân tích đến 20:00 ngày D. Mô hình không dùng thời tiết thực của ngày D+1, vì đó là thông tin tương lai. Kiểm định theo kiểu rolling-origin: tại mỗi mốc, mô hình chỉ được huấn luyện trên dữ liệu trước mốc rồi dự báo ngày kế tiếp. Các chỉ số báo cáo gồm MAE, RMSE, và độ phủ thực tế của khoảng 80 % và 95 % so với mức danh nghĩa, tính riêng cho từng trạm."),
];

const ch4 = [
  H1("Chương 4. User Story"),
  P("Hai User Story đại diện cho hai cấp người dùng trong cùng bài toán: cấp quản lý và chiến lược (US1), và cấp vận hành (US2). Cả hai viết theo cấu trúc đề bài yêu cầu: \"Là [vai trò], tôi muốn [thao tác/góc nhìn dữ liệu] để [mục tiêu]\"."),
  ...table(["", "User Story 1", "User Story 2"], [
    ["Phát biểu", "Là cán bộ quản lý môi trường, tôi muốn so sánh PM2.5 và số ngày vượt chuẩn theo khu vực, mùa, năm để ưu tiên nơi và thời điểm can thiệp.",
      "Là chuyên viên y tế trường học, tôi muốn xem PM2.5 theo giờ và dự báo ngày mai kèm khoảng bất định để quyết định hoạt động ngoài trời."],
    ["Cấp", "Quản lý / chiến lược (nhìn theo năm, mùa, vùng)", "Vận hành (nhìn theo giờ, ngày mai)"],
    ["Quyết định hỗ trợ", "Chọn tỉnh/vùng và mùa ưu tiên kiểm soát", "Giữ, rút ngắn hay chuyển hoạt động ngoài trời vào trong nhà"],
    ["Câu hỏi nghiên cứu", "Q1 (mùa, năm), Q2", "Q1 (giờ), Q3"],
    ["Dữ liệu", "Trạm đo Hà Nội (7441, 2161292); CAMS 34 tỉnh (mô hình)", "2161292 (hồi cứu); 4946812 (trình diễn)"],
    ["Tiêu chí chấp nhận (đo được, đánh giá ở GĐ5)",
      "(a) Hiển thị số ngày vượt QCVN/WHO cho đủ 34 tỉnh theo năm và mùa.\n(b) 100 % biểu đồ dùng CAMS có nhãn \"mô hình\" và cờ tỉnh dùng chung ô.\n(c) Trong kiểm thử, người dùng trả lời 3 câu hỏi mẫu, mỗi câu ≤ 3 thao tác lọc.",
      "(a) Trên dữ liệu hồi cứu 2161292, MAE của LightGBM thấp hơn persistence, kèm khoảng tin cậy bootstrap của chênh lệch.\n(b) Độ phủ thực tế của khoảng 80 %/95 % lệch mức danh nghĩa không quá ±5 điểm %.\n(c) Luôn hiển thị \"dữ liệu đến ngày …\" và cảnh báo trạm.\n(d) Trong kiểm thử, người dùng xác định được khoảng dự báo có vượt QCVN không trong ≤ 30 giây."],
  ], [1700, 3700, 3700], "Hai User Story và tiêu chí chấp nhận", { size: 20 }),
  NOTE("Chưa khảo sát người dùng thật. Phụ lục A là kịch bản và phiếu kiểm thử để nhóm tự thực hiện ở giai đoạn 5. Các tiêu chí ở Bảng 7 là mục tiêu đặt trước, chưa phải kết quả."),
  WAIT("Tiêu chí US1(a) yêu cầu đủ 34 tỉnh. Hiện còn thiếu Ninh Bình."),
];

const ch5 = [
  H1("Chương 5. Lựa chọn biểu đồ"),
  P("Biểu đồ được chọn theo nhiệm vụ của người xem trước, rồi mới đến dạng dữ liệu (so sánh, phân phối, tương quan, thời gian, không gian). Kênh mã hoá ưu tiên là vị trí trên trục chung, sau đó đến độ dài, vì đây là các kênh được đọc chính xác nhất cho dữ liệu định lượng [13]. Màu chỉ dùng để nhấn mạnh hoặc để biểu diễn mức có thứ tự."),
  ...table(["Câu hỏi của người dùng", "Nhóm", "Biểu đồ chọn", "Lý do", "Phương án đã loại"], [
    ["US1: Tỉnh/vùng nào nhiều ngày vượt ngưỡng nhất?", "So sánh", "Thanh ngang sắp xếp giảm dần", "So độ dài trên trục chung; đọc được 34 nhãn tỉnh", "Biểu đồ tròn: không so được nhiều hạng mục"],
    ["US1: Mức ô nhiễm phân bố theo không gian ra sao?", "Không gian", "Bản đồ 34 tỉnh (có Hoàng Sa, Trường Sa), gạch chéo các tỉnh dùng chung ô", "Cho thấy cụm vùng; liên kết với biểu đồ thanh", "Choropleth làm kênh so sánh chính: tỉnh diện tích lớn chiếm ưu thế thị giác"],
    ["US1: Tháng/năm nào nhiều ngày vượt chuẩn?", "Thời gian", "Lịch nhiệt tháng × năm, thang xám đơn sắc", "Thấy cùng lúc nhịp mùa và xu hướng năm", "Nhiều đường chồng nhau: rối khi có nhiều năm"],
    ["US1: Mùa nào biến động mạnh?", "Phân phối", "Violin + trung vị + khoảng tin cậy bootstrap", "Thấy hình dạng phân phối và độ bất định", "Cột trung bình: che mất phân phối và đuôi"],
    ["US2: Ngày mai thế nào, chắc chắn đến đâu?", "Bất định", "Khoảng dự báo (trung vị, 80 %, 95 %) trên nền các mức ngưỡng", "Thấy ngay khoảng có chạm ngưỡng hay không", "Chỉ một con số: che mất bất định"],
    ["US2: Hôm nay diễn biến theo giờ?", "Thời gian", "Đường 72 giờ, có đường ngưỡng, khoảng trống không nối", "Đọc xu hướng gần nhất; không che dữ liệu thiếu", "Cột theo giờ: nhiều mực, khó đọc xu hướng"],
    ["US2: Giờ nào trong ngày thấp nhất?", "Chu kỳ", "Hồ sơ giờ (trung vị + IQR) theo mùa", "Chọn khung giờ hoạt động", "Heatmap giờ × ngày: khó cho người dùng vận hành"],
    ["US2: Mô hình tin được đến đâu?", "So sánh", "MAE/RMSE theo tháng so với persistence; độ phủ thực tế so với danh nghĩa", "Đánh giá độ tin cậy minh bạch, riêng từng trạm", "Một chỉ số gộp: che khác biệt giữa trạm và mùa"],
    ["EDA (Q1): Phân phối PM2.5", "Phân phối", "Histogram, ECDF có vạch ngưỡng", "ECDF cho đọc trực tiếp tỉ lệ thời gian vượt ngưỡng", "Chỉ dùng bảng thống kê"],
    ["EDA (Q2): Thời tiết – PM2.5", "Tương quan", "Hexbin/scatter + ma trận Spearman", "Dữ liệu dày; quan hệ không tuyến tính", "Pearson đơn lẻ: nhạy với ngoại lai"],
    ["EDA: Dữ liệu thiếu", "Thời gian", "Ma trận thiếu giờ × ngày; dòng thời gian ngày hợp lệ (Hình 1)", "Thấy cơ chế thiếu theo khối", "Chỉ nêu phần trăm thiếu"],
  ], [2100, 900, 2000, 2200, 1900], "Lựa chọn biểu đồ theo nhiệm vụ", { size: 19 }),
];

const ch6 = [
  H1("Chương 6. Phác thảo bố cục dashboard (wireframe)"),
  P("Dashboard có hai trang ứng với hai User Story. Mọi trang có chung thanh tiêu đề \"DỮ LIỆU ĐẾN NGÀY …\", lấy tự động từ ngày cuối có dữ liệu hợp lệ, để người xem không hiểu nhầm đây là dữ liệu thời gian thực. Thông tin quan trọng nhất đặt ở trên cùng bên trái, theo hướng đọc chữ Z."),
  ...figure("gd2_h3_wireframe_us1.png", "Wireframe trang 1 – Quản lý môi trường (User Story 1).",
    "Hàng KPI trả lời nhanh câu hỏi \"năm nay tệ hơn hay tốt hơn\". Biểu đồ xếp hạng có viền đậm vì là kênh so sánh chính. Bản đồ có viền đứt và nhãn \"dữ liệu mô hình\" để phân biệt với số đo. Trong biểu đồ xếp hạng, đường chấm thể hiện mức Hà Nội thực đo, nhắc người xem về độ lệch của CAMS.", 610),
  ...figure("gd2_h4_wireframe_us2.png", "Wireframe trang 2 – Y tế trường học (User Story 2).",
    "Dự báo ngày mai và mức khuyến nghị nằm ở hàng đầu vì đó là quyết định người dùng cần đưa ra. Cảnh báo trạm đặt trong khung đứt, nội dung lấy từ cấu hình, nên không thể bị bỏ sót khi chọn trạm 4946812. Phần độ tin cậy mô hình đặt ở cuối trang và luôn tách riêng từng trạm.", 610),
  WAIT("Bản đồ trang 1 cần đủ 34 tỉnh (thiếu Ninh Bình). Nguồn ranh giới thể hiện đủ Hoàng Sa và Trường Sa sẽ được chốt ở giai đoạn 3."),
];

const ch7 = [
  H1("Chương 7. Thuộc tính tiền chú ý và nguyên lý Gestalt"),
  P("Mọi biểu đồ theo nguyên tắc tối đa hoá tỉ lệ dữ liệu – mực: bỏ khung, lưới đậm, hiệu ứng 3D và màu trang trí không mang thông tin [11]. Thuộc tính tiền chú ý là những đặc điểm thị giác được nhận ra trước khi người xem tập trung chú ý, như màu, độ sáng, kích thước, hướng và hình dạng [12]. Đồ án dùng chúng tiết chế: mỗi biểu đồ chỉ có một điểm nhấn, để điểm nhấn thực sự nổi bật."),
  ...table(["Nguyên lý", "Phương án áp dụng", "Vị trí"], [
    ["Màu sắc (hue) – điểm nhấn", "Chỉ một màu nhấn (đỏ đậm) cho đối tượng đang chọn; mọi thứ khác dùng thang xám", "Thanh tỉnh đang chọn; điểm trung vị dự báo"],
    ["Độ sáng (lightness)", "Thang đơn sắc tăng dần cho mức độ, đọc được khi in đen trắng", "Lịch nhiệt; nền các mức ngưỡng"],
    ["Vị trí, độ dài", "Biểu diễn đại lượng chính bằng vị trí/độ dài trên trục chung", "Xếp hạng, khoảng dự báo, MAE"],
    ["Hình dạng, kiểu nét", "Số đo: nét liền; mô hình CAMS: nét đứt và hoa văn – không chỉ dựa vào màu", "Mọi biểu đồ có CAMS"],
    ["Độ đậm viền", "Viền đậm cho panel trả lời trực tiếp User Story", "Xếp hạng (US1), dự báo (US2)"],
    ["Gestalt – gần nhau", "Gom KPI thành một hàng, bộ lọc ở đầu trang", "Hàng KPI, thanh lọc"],
    ["Gestalt – tương đồng", "Cùng kiểu nét/màu cho cùng loại nguồn trên mọi biểu đồ", "Toàn dashboard"],
    ["Gestalt – vùng chung", "Panel bo góc; cảnh báo trong khung đứt", "Cảnh báo trạm, nhãn mô hình"],
    ["Gestalt – liên tục", "Đường ngưỡng ngang xuyên suốt; chuỗi thời gian không nối qua khoảng trống", "Biểu đồ giờ, hồ sơ giờ"],
    ["Gestalt – kết nối", "Chọn tỉnh trên bản đồ thì tỉnh đó được tô sáng ở biểu đồ xếp hạng", "Trang 1"],
    ["Gestalt – hình và nền", "Nền trắng, dữ liệu tối; vùng ngưỡng nền xám nhạt", "Toàn dashboard"],
  ], [2200, 4600, 2300], "Phương án áp dụng thuộc tính tiền chú ý và nguyên lý Gestalt", { size: 20 }),
  P([B("Định hướng màu (kiểm chứng ở giai đoạn 4). "), "Bảng màu xây dựng theo hệ HSL. Màu trung tính dùng S = 0 %, chỉ thay đổi L. Có đúng một màu nhấn đỏ đậm (H ≈ 355°, L thấp), để vẫn tối khi in xám. Thang tuần tự dùng một sắc độ, chỉ thay đổi L. Ở giai đoạn 4 sẽ kèm ảnh mô phỏng in đen trắng và mô phỏng các dạng mù màu đỏ – lục, theo khuyến nghị thiết kế màu phổ quát [14]. Mọi thông tin mã hoá bằng màu đều có kênh dự phòng (nhãn, vị trí hoặc kiểu nét)."]),
];

const ch8 = [
  H1("Chương 8. Kế hoạch tiếp theo và các phần chờ dữ liệu"),
  ...table(["Hạng mục", "Phụ thuộc", "Giai đoạn", "Trạng thái"], [
    ["Open-Meteo (CAMS, thời tiết) cho Ninh Bình", "Chạy lại script GĐ1-v4", "1", "⏳ Chờ dữ liệu"],
    ["Thời tiết và CAMS tại vị trí trạm 4946812", "Chạy lại script GĐ1-v4", "1", "⏳ Chờ dữ liệu"],
    ["Làm sạch, dữ liệu thiếu, EDA, bất định, mô hình", "Dữ liệu OpenAQ (đã đủ)", "3", "Sẵn sàng bắt đầu"],
    ["So sánh 34 tỉnh, bản đồ", "Ninh Bình; nguồn ranh giới có Hoàng Sa, Trường Sa", "3", "⏳ Chờ dữ liệu"],
    ["Dashboard web", "GĐ3", "4", "Chưa làm"],
    ["Bảng màu HSL + ảnh mô phỏng mù màu, in xám", "GĐ4", "4", "Chưa làm"],
    ["Kiểm thử với người dùng (Phụ lục A)", "Dashboard; nhóm tự thực hiện", "5", "Chưa làm"],
    ["Báo cáo cuối kỳ, đánh giá theo User Story", "GĐ3–4", "5", "Chưa làm"],
  ], [3600, 3000, 1000, 1500], "Kế hoạch và trạng thái", { size: 21 }),
  H2("Rủi ro chính"),
  bullet([B("Dữ liệu hiện hành mỏng: "), "dữ liệu 2026 của trạm đánh giá chính rất thưa. Đã giảm thiểu bằng phương án B+ và ghi rõ hạn chế."]),
  bullet([B("CAMS lệch so với số đo: "), "chỉ dùng CAMS cho xếp hạng tương đối; luôn nêu độ lệch đo được tại Hà Nội."]),
  bullet([B("Quyết định đưa ra sau khi xem dữ liệu: "), "được ghi đủ trong nhật ký quyết định (Phụ lục B) để minh bạch khi bảo vệ."]),
];

const refs = [
  "[1] World Health Organization (2024). Ambient (outdoor) air quality and health – Fact sheet, 24/10/2024. https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health",
  "[2] World Health Organization (2021). WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. Geneva: WHO. https://iris.who.int/handle/10665/345329",
  "[3] Bộ Tài nguyên và Môi trường (2023). QCVN 05:2023/BTNMT – Quy chuẩn kỹ thuật quốc gia về chất lượng không khí (ban hành kèm Thông tư 01/2023/TT-BTNMT). https://tnmt.langson.gov.vn/upload/105376/20240404/01-btnmt-qc05_22dbf.pdf",
  "[4] OpenAQ. OpenAQ on AWS – tài liệu kho lưu trữ. https://docs.openaq.org/aws/about ; Dates and datetimes: https://docs.openaq.org/using-the-api/dates-datetimes ; Registry of Open Data on AWS: https://registry.opendata.aws/openaq/",
  "[5] OpenAQ Explorer – trang trạm 7441, 2161292, 2161306, 4946812. https://explore.openaq.org/locations/7441 (tương tự với các mã còn lại)",
  "[6] Open-Meteo. Historical Weather API. https://open-meteo.com/en/docs/historical-weather-api",
  "[7] Open-Meteo. Air Quality API (Copernicus Atmosphere Monitoring Service – CAMS). https://open-meteo.com/en/docs/air-quality-api",
  "[8] Quốc hội (2025). Nghị quyết 202/2025/QH15 về việc sắp xếp đơn vị hành chính cấp tỉnh. https://vbpl.vn/TW/Lists/vbpq/Attachments/179501/202_2025_QH15_648951.doc",
  "[9] Eos (2025). Bài viết về việc AirNow ngừng công bố dữ liệu quan trắc tại các đại sứ quán Hoa Kỳ (04/03/2025). https://eos.org/?p=233407",
  "[10] aqicn.org. AirNet Sensor Data Quality Validation – Hà Nội: Công viên Nhân Chính - Khuất Duy Tiến (KK). https://aqicn.org/station/validation/@477292/",
  "[11] Tufte, E. R. (2001). The Visual Display of Quantitative Information (2nd ed.). Cheshire, CT: Graphics Press.",
  "[12] Ware, C. (2012). Information Visualization: Perception for Design (3rd ed.). Waltham, MA: Morgan Kaufmann.",
  "[13] Munzner, T. (2014). Visualization Analysis and Design. Boca Raton, FL: CRC Press.",
  "[14] Okabe, M., & Ito, K. (2008). Color Universal Design (CUD): How to make figures and presentations that are friendly to colorblind people. https://jfly.uni-koeln.de/color/",
  "[15] Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems 30.",
  "[16] Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. The Annals of Statistics, 17(3), 1217–1241.",
  "[17] Cleveland, R. B., Cleveland, W. S., McRae, J. E., & Terpenning, I. (1990). STL: A seasonal-trend decomposition procedure based on loess. Journal of Official Statistics, 6(1), 3–73.",
  "[18] Hyndman, R. J., & Athanasopoulos, G. (2021). Forecasting: Principles and Practice (3rd ed.). Melbourne: OTexts. https://otexts.com/fpp3/",
  "[19] Brooke, J. (1996). SUS: A \"quick and dirty\" usability scale. In P. W. Jordan et al. (Eds.), Usability Evaluation in Industry (pp. 189–194). London: Taylor & Francis.",
];
const refSec = [H1("Tài liệu tham khảo"), ...refs.map((r) => P(r, { alignment: AlignmentType.LEFT, indent: { left: 567, hanging: 567 }, spacing: { after: 80, line: 276 } }))];

const appA = [
  H1("Phụ lục A. Kịch bản và phiếu kiểm thử với người dùng"),
  NOTE("Đây là kịch bản để nhóm tự thực hiện ở giai đoạn 5. Đồ án KHÔNG tự nhận đã khảo sát người dùng."),
  P([B("Đối tượng: "), "3–5 người cho mỗi vai trò (người đóng vai cán bộ môi trường; người đóng vai chuyên viên y tế trường học). Mỗi buổi khoảng 20 phút. Ghi thời gian và số thao tác cho từng nhiệm vụ."]),
  ...table(["#", "Nhiệm vụ", "US", "Đo"], [
    ["1", "Cho biết tỉnh có nhiều ngày vượt ngưỡng nhất năm được chọn (theo CAMS) và cho biết đây là số đo hay mô hình.", "US1", "Đúng/sai; số thao tác lọc; nhận ra nhãn mô hình"],
    ["2", "Cho biết tháng có nhiều ngày vượt QCVN nhất tại Hà Nội trong một năm cho trước.", "US1", "Đúng/sai; số thao tác"],
    ["3", "So sánh độ biến động PM2.5 giữa mùa khô lạnh và mùa mưa.", "US1", "Đúng/sai; thời gian"],
    ["4", "Khoảng dự báo ngày mai có vượt QCVN không? Bạn quyết định thế nào với tiết thể dục ngoài trời?", "US2", "Thời gian (mục tiêu ≤ 30 giây); diễn giải khoảng"],
    ["5", "Dữ liệu trên dashboard cập nhật đến ngày nào? Trạm đang xem có hạn chế gì?", "US2", "Nhận ra \"dữ liệu đến ngày\" và cảnh báo trạm"],
  ], [500, 5300, 700, 2600], "Nhiệm vụ kiểm thử", { size: 20 }),
  P([B("Phiếu sau kiểm thử: "), "thang SUS 10 câu [19] (điểm 0–100) và 2 câu mở: (1) điều gì khó hiểu nhất? (2) bạn cần thêm thông tin gì để ra quyết định?"]),
];
const appB = [
  H1("Phụ lục B. Nhật ký quyết định phương pháp (tóm tắt)"),
  ...table(["Ngày", "Quyết định", "Đưa ra sau khi xem dữ liệu?"], [
    ["12/12/2026", "Mô hình riêng từng trạm, không nối chuỗi các trạm", "Có (biết thời gian phủ)"],
    ["12/12/2026", "−999/−9999 là mã thiếu, tách khỏi giá trị âm thật", "Có"],
    ["12/12/2026", "Đặt tiêu chí C1–C3 trước khi tải hai trạm ứng viên", "Có với 2161292; trước với ứng viên"],
    ["13/12/2026", "\"Trùng ô CAMS\" xác định bằng chuỗi giá trị trùng hệt", "Có"],
    ["13/12/2026", "Quy dữ liệu 5 phút về giờ (≥ 9/12 mẫu)", "Có"],
    ["13/12/2026", "Loại trạm 2161306 (trượt C1–C3)", "Theo tiêu chí"],
    ["13/12/2026", "Phương án B+: 2161292 đánh giá chính; 4946812 chỉ trình diễn; không gộp sai số; giữ nguyên ngưỡng", "Có"],
    ["13/12/2026", "Áp dụng quy ước \"kết thúc giờ\" của OpenAQ (mốc 03:00 = 02:00–02:59); chạy lại GĐ1, kết luận C1–C3 không đổi", "Có (sửa lỗi)"],
  ], [1400, 5900, 1800], "Nhật ký quyết định (bản đầy đủ: Reports/NHAT_KY_QUYET_DINH.md)", { size: 20 }),
];

// ------------------------------------------------------------------ document
const hstyle = (size, before, after) => ({ run: { font: FONT, size, bold: true, color: "000000" }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true } });
const doc = new Document({
  creator: "Nhóm " + N.student.name, title: "Báo cáo giữa kỳ – PM2.5 Việt Nam", description: "Đồ án Trực quan hoá dữ liệu",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(30, 360, 200), paragraph: { spacing: { before: 360, after: 200 }, keepNext: true, keepLines: true, outlineLevel: 0, pageBreakBefore: true } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(27, 240, 120), paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...hstyle(26, 200, 100), paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } },
      { level: 1, format: LevelFormat.BULLET, text: "+", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1134, hanging: 283 } } } }] },
    { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })] })] }) },
    children: [...cover, ...front, ...ch1, ...ch2, ...ch3, ...ch4, ...ch5, ...ch6, ...ch7, ...ch8, ...refSec, ...appA, ...appB],
  }],
});

const out = path.join(ROOT, "Reports", "BaoCao_GiuaKy_PM25.docx");
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log("->", path.relative(ROOT, out), `(${figNo} hình, ${tabNo} bảng)`); });

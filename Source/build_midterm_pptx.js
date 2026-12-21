// Slide giữa kỳ (GĐ2) – pptxgenjs, bộ slide có cấu trúc (theme + layout + section).
// Mọi con số đọc từ Data/processed/gd2_numbers.json. Chạy: node Source/build_midterm_pptx.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");

const SKILL = process.env.PPTX_SKILL_DIR || "";
const ROOT = path.resolve(__dirname, "..");
fs.mkdirSync(path.join(ROOT, "Reports"), { recursive: true });
const N = JSON.parse(fs.readFileSync(path.join(ROOT, "Data/processed/gd2_numbers.json"), "utf8"));
const F = N.fmt, S = N.stations, T = N.thresholds;
const vn = (x, nd = 1) => Number(x).toLocaleString("de-DE", { minimumFractionDigits: nd, maximumFractionDigits: nd });
const d = (iso) => iso.split("-").reverse().join("/");

const THEME = {
  name: "PM25 Khoi Bui",
  headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1F1F1F", lt1: "FFFFFF", dk2: "2E3440", lt2: "EEF0F2",
    accent1: "B2182B", accent2: "5B6770", accent3: "8C96A0", accent4: "D9DDE1", accent5: "4A5D6B", accent6: "7A1020",
    hlink: "1F5F8B", folHlink: "5B4E8B" },
};
const HEX = THEME.colors;

async function icon(name, color = "FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
  pres.title = "Báo cáo giữa kỳ – PM2.5 Việt Nam";
  pres.author = "Nhóm " + N.student.name;
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const FOOT = "PM2.5 Việt Nam · Báo cáo giữa kỳ · Nhóm 4 SV";

  // ------------------------------------------------------------------ layouts
  pres.defineSlideMaster({ title: "TITLE_DARK", background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: "Cambria" }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.0, fontSize: 18, color: C.accent4, valign: "top", align: "left" }, text: "" } },
    ] });
  pres.defineSlideMaster({ title: "SECTION", background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.6, w: 11.7, h: 1.2, fontSize: 40, bold: true, color: C.background1, align: "left", fontFace: "Cambria" }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.9, w: 11.7, h: 0.9, fontSize: 18, color: C.accent4, align: "left" }, text: "" } },
    ], slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3 } });
  pres.defineSlideMaster({ title: "CONTENT", background: { color: C.background1 },
    margin: [0.5, 0.5, 0.6, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 12.3, h: 0.85, fontSize: 32, bold: true, color: C.text2, valign: "middle", fontFace: "Cambria" }, text: "" } },
      { text: { text: FOOT, options: { x: 0.5, y: 6.95, w: 8, h: 0.3, fontSize: 10, color: C.accent3, fontFace: "Calibri" } } },
    ], slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3 } });

  // ------------------------------------------------------------------ helpers
  const txt = (slide, t, o) => slide.addText(t, { isTextBox: true, fontFace: "Calibri", color: C.text1, fontSize: 14, valign: "top", margin: 0.05, ...o });
  const card = (slide, x, y, w, h, name, fill = C.background2) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: name });
  const pending = (slide, x, y, w, h, t) => {
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: C.background1 }, line: { color: C.text2, width: 1.25, dashType: "dash" }, objectName: "cho-du-lieu" });
    txt(slide, [{ text: "⏳ CHỜ DỮ LIỆU  ", options: { bold: true } }, { text: t }], { x: x + 0.15, y: y + 0.08, w: w - 0.3, h: h - 0.16, fontSize: 13, valign: "middle" });
  };
  const iconCircle = async (slide, x, y, dia, name, fill = C.text2) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: dia, h: dia, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: "icon-nen-" + name });
    slide.addImage({ data: await icon(name), x: x + dia * 0.25, y: y + dia * 0.25, w: dia * 0.5, h: dia * 0.5, altText: name });
  };
  const img = (f) => path.join(ROOT, "Figures", f);
  const imgSize = (f) => { const b = fs.readFileSync(img(f)); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
  const fit = (f, x, y, w, h) => { const [iw, ih] = imgSize(f); const r = Math.min(w / iw, h / ih); return { x: x + (w - iw * r) / 2, y: y + (h - ih * r) / 2, w: iw * r, h: ih * r }; };

  const s7441 = S["7441"], s292 = S["2161292"], s812 = S["4946812"], s306 = S["2161306"];
  const cvc = (loc) => N.cams_vs_station.find((r) => r.station === loc && r.period === "ngày chung hai trạm");

  // ================================================================== 1. Mở đầu
  pres.addSection({ title: "Mở đầu" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Mở đầu" });
  s.addText("Trực quan hoá và dự báo ngắn hạn PM2.5 tại Việt Nam", { placeholder: "title" });
  s.addText("Hỗ trợ quản lý môi trường và cảnh báo sức khoẻ cộng đồng · Báo cáo giữa kỳ", { placeholder: "body" });
  txt(s, "Học phần Trực quan hoá dữ liệu · Khoa Toán ứng dụng · GVHD: " + N.student.lecturer + " · Tháng 12/2026\nNhóm: " + N.student.members.map(m => m.name + " (" + m.id + ")").join(" · "),
    { x: 0.8, y: 5.6, w: 11.7, h: 0.8, fontSize: 14, color: C.accent3 });
  s.addNotes("Giới thiệu đề tài, phạm vi giữa kỳ: bài toán, dữ liệu, quy trình, hai User Story, lựa chọn biểu đồ, wireframe. Kết quả EDA và mô hình thuộc giai đoạn 3.");

  // 2. Bối cảnh – số lớn
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Mở đầu" });
  s.addText("Bụi mịn là rủi ro sức khoẻ hàng đầu", { placeholder: "title" });
  const stats = [
    ["4,2 triệu", "ca tử vong sớm do ô nhiễm không khí ngoài trời, toàn cầu năm 2019 [WHO 2024]"],
    ["99 %", "dân số thế giới năm 2019 sống ở nơi chưa đạt mức khuyến nghị của WHO [WHO 2024]"],
    [`${F["7441"].mean_hourly} µg/m³`, `TB các giờ dùng được, trạm ĐSQ Hoa Kỳ – Hà Nội, ${s7441.first.slice(0, 4)}–${s7441.last.slice(0, 4)} (sơ bộ; WHO năm: ${vn(T.who_annual, 0)}, QCVN năm: ${vn(T.qcvn_annual, 0)})`],
  ];
  stats.forEach(([big, small], i) => {
    const x = 0.5 + i * 4.15;
    card(s, x, 1.55, 3.95, 3.6, "the-so-lieu-" + i, i === 2 ? C.text2 : C.background2);
    txt(s, big, { x: x + 0.25, y: 1.9, w: 3.45, h: 1.4, fontSize: i === 2 ? 44 : 54, bold: true, fontFace: "Cambria", color: i === 2 ? C.background1 : C.accent1, valign: "middle" });
    txt(s, small, { x: x + 0.25, y: 3.4, w: 3.45, h: 1.6, fontSize: 17, color: i === 2 ? C.accent4 : C.text1 });
  });
  txt(s, "WHO: bụi mịn gây bệnh tim mạch, hô hấp và ung thư. Số liệu Hà Nội là thống kê sơ bộ trên dữ liệu thô đã loại mã thiếu; trung bình theo giờ không phải trung bình năm theo quy chuẩn.",
    { x: 0.5, y: 5.5, w: 12.3, h: 0.9, fontSize: 15, color: C.accent2, italic: true });
  s.addNotes("Nguồn: WHO fact sheet Ambient (outdoor) air quality and health, 24/10/2024. Con số Hà Nội tính từ code (gd2_numbers.json).");

  // 3. Bài toán – hai nhóm người dùng + 3 câu hỏi
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Mở đầu" });
  s.addText("Hai nhóm người dùng, ba câu hỏi", { placeholder: "title" });
  const users = [["FaUserTie", "Cán bộ quản lý môi trường", "So sánh khu vực, mùa, năm → ưu tiên nơi và thời điểm can thiệp"],
    ["FaSchool", "Chuyên viên y tế trường học", "PM2.5 theo giờ + dự báo ngày mai có khoảng bất định → quyết định hoạt động ngoài trời"]];
  for (const [i, [ic, t1, t2]] of users.entries()) {
    const y = 1.55 + i * 2.1;
    card(s, 0.5, y, 5.9, 1.85, "the-nguoi-dung-" + i);
    await iconCircle(s, 0.75, y + 0.45, 0.95, ic);
    txt(s, t1, { x: 1.95, y: y + 0.3, w: 4.3, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    txt(s, t2, { x: 1.95, y: y + 0.8, w: 4.3, h: 0.95, fontSize: 14 });
  }
  const qs = [["Q1", "PM2.5 biến động thế nào theo giờ, thứ, mùa, năm?"], ["Q2", "Thời tiết liên hệ ra sao với PM2.5? (không kết luận nhân quả)"],
    ["Q3", "Dự báo ngày mai sai số bao nhiêu? Khoảng dự báo có đáng tin?"]];
  qs.forEach(([q, t], i) => {
    const y = 1.55 + i * 1.4;
    txt(s, q, { x: 6.9, y, w: 0.9, h: 1.1, fontSize: 36, bold: true, fontFace: "Cambria", color: C.accent1, valign: "middle" });
    txt(s, t, { x: 7.9, y, w: 4.9, h: 1.1, fontSize: 16, valign: "middle" });
  });
  txt(s, "Ngoài phạm vi: suy luận nhân quả, phân bổ nguồn thải, dự báo xa hơn 1 ngày.", { x: 6.9, y: 5.85, w: 5.9, h: 0.5, fontSize: 13, italic: true, color: C.accent2 });
  s.addNotes("Hai vai trò ở hai cấp: quản lý/chiến lược và vận hành, đúng yêu cầu 1.2 của đề bài.");

  // 4. Ngưỡng
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Mở đầu" });
  s.addText("Ngưỡng tham chiếu PM2.5", { placeholder: "title" });
  const th = { fill: { color: C.text2 }, color: C.background1, bold: true, fontSize: 15, fontFace: "Calibri" };
  const tc = { fontSize: 15, fontFace: "Calibri", color: C.text1 };
  s.addTable([
    [{ text: "Văn bản", options: th }, { text: "TB 24 giờ (µg/m³)", options: th }, { text: "TB năm (µg/m³)", options: th }, { text: "Ghi chú", options: th }],
    [{ text: "QCVN 05:2023/BTNMT", options: tc }, { text: `${vn(T.qcvn_before, 0)} đến 31/12/2025\n${vn(T.qcvn_from_2026, 0)} từ 01/01/2026`, options: { ...tc, bold: true } }, { text: vn(T.qcvn_annual, 0), options: tc }, { text: "Đơn vị µg/Nm³ (điều kiện tiêu chuẩn)", options: tc }],
    [{ text: "WHO AQG 2021", options: tc }, { text: vn(T.who_24h, 0), options: { ...tc, bold: true } }, { text: vn(T.who_annual, 0), options: tc }, { text: "Khuyến nghị, không có tính pháp lý", options: tc }],
  ], { x: 0.5, y: 1.6, w: 12.3, colW: [3.0, 3.3, 2.2, 3.8], border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: [0.55, 0.9, 0.7], valign: "middle" });
  card(s, 0.5, 4.4, 12.3, 1.6, "the-luu-y-nguong");
  await iconCircle(s, 0.75, 4.72, 0.95, "FaExclamationTriangle", C.accent1);
  txt(s, "Ngưỡng QCVN đổi giữa chuỗi dữ liệu → số ngày vượt chuẩn tính theo ngưỡng có hiệu lực từng ngày, và báo cáo thêm theo cả hai ngưỡng để so sánh các năm nhất quán.",
    { x: 1.95, y: 4.6, w: 10.6, h: 1.2, fontSize: 16, valign: "middle" });
  s.addNotes("Đã đối chiếu văn bản gốc QCVN 05:2023/BTNMT (Bảng 1) và WHO AQG 2021.");

  // ================================================================== Dữ liệu
  pres.addSection({ title: "Dữ liệu" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Dữ liệu" });
  s.addText("Dữ liệu", { placeholder: "title" });
  s.addText(`${F.raw_rows_total} dòng dữ liệu thô từ 3 nguồn công khai · mọi con số sinh ra từ code`, { placeholder: "body" });

  // 6. Ba nguồn
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("Ba nguồn công khai, hai bản chất khác nhau", { placeholder: "title" });
  const srcs = [
    ["FaBroadcastTower", "OpenAQ archive", "ĐO ĐẠC", `4 trạm Hà Nội · ${vn(Object.values(S).reduce((a, x) => a + x.rows_all, 0), 0)} dòng`, "Tải ẩn danh từ S3; kiểm tra SHA-256 từng tệp", C.text2],
    ["FaCloudSun", "Open-Meteo – thời tiết", "TÁI PHÂN TÍCH", `${N.weather.n_points} điểm · ${F.weather_rows} dòng`, "10 biến theo giờ: nhiệt, ẩm, gió, mưa, lớp biên…", C.accent2],
    ["FaSatellite", "Open-Meteo – CAMS", "MÔ HÌNH", `${N.cams.n_points} điểm · ${F.cams_rows} dòng`, "PM2.5 cho tỉnh lỵ – luôn ghi rõ là dữ liệu mô hình", C.accent3],
  ];
  for (const [i, [ic, t1, tag, t2, t3, col]] of srcs.entries()) {
    const x = 0.5 + i * 4.15;
    card(s, x, 1.55, 3.95, 4.0, "the-nguon-" + i);
    await iconCircle(s, x + 0.3, 1.85, 1.0, ic, col);
    txt(s, tag, { x: x + 1.5, y: 1.95, w: 2.3, h: 0.4, fontSize: 13, bold: true, color: col === C.accent3 ? C.accent2 : col });
    txt(s, t1, { x: x + 1.5, y: 2.35, w: 2.35, h: 0.6, fontSize: 17, bold: true, color: C.text2 });
    txt(s, t2, { x: x + 0.3, y: 3.15, w: 3.4, h: 0.6, fontSize: 16, bold: true });
    txt(s, t3, { x: x + 0.3, y: 3.8, w: 3.4, h: 1.4, fontSize: 14 });
  }
  pending(s, 0.5, 5.8, 12.3, 0.85, `Open-Meteo có ${N.provinces_with_cams}/34 tỉnh (thiếu ${N.provinces_missing.join(", ")}: geocode nhầm, ${N.quarantined_files} tệp đã cách ly) và chưa có điểm trạm 4946812.`);
  s.addNotes("Giấy phép: trạm 7441 US Public Domain; các trạm mạng Hà Nội không ghi giấy phép trên OpenAQ; Open-Meteo CC BY 4.0, ghi nguồn CAMS.");

  // 7. Trạm & dòng thời gian
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("Không trạm nào vừa dài vừa cập nhật", { placeholder: "title" });
  s.addImage({ path: img("gd2_h2_ngay_hop_le.png"), ...fit("gd2_h2_ngay_hop_le.png", 0.9, 1.2, 11.5, 3.95), altText: "Dòng thời gian ngày hợp lệ 4 trạm" });
  const tl = [["7441", `dài nhất, dừng ${d(s7441.last)}`, "Mô tả lịch sử"], ["2161292", "đầy đủ 2024–2025, thưa từ 12/2025", "Đánh giá chính (hồi cứu)"],
    ["4946812", `từ ${d(s812.first)}, ổn định từ 02/2026`, "Chỉ trình diễn"], ["2161306", "thưa suốt chuỗi", "Loại"]];
  tl.forEach(([k, t, r], i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 5.25, 2.95, 1.5, "the-tram-" + k, i === 1 ? C.text2 : C.background2);
    txt(s, [{ text: k + " · ", options: { bold: true } }, { text: r, options: { bold: true, breakLine: true } }, { text: t }],
      { x: x + 0.15, y: 5.33, w: 2.65, h: 1.35, fontSize: 14, color: i === 1 ? C.background1 : C.text1, valign: "middle" });
  });
  s.addNotes("Hình 1 trong báo cáo. Đường đứt: ngưỡng QCVN 24 giờ đổi từ 50 xuống 45 µg/m³ ngày 01/01/2026.");

  // 8. Sàng lọc C1–C3
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("Sàng lọc trạm theo ba tiêu chí cố định", { placeholder: "title" });
  const ok = (v) => v.includes("ĐẠT") ? "Đạt" : "Không";
  const rowFor = (k, role) => {
    const st = S[k]; const c = st.C;
    const cell = (t, bold) => ({ text: t, options: { ...tc, fontSize: 14, bold: !!bold, color: t === "Không" ? C.accent1 : C.text1 } });
    return [cell(k, true), cell(F[k].pairs), cell(ok(c[0])), cell(ok(c[1])), cell(ok(c[2])), cell(role, true)];
  };
  s.addTable([
    ["Trạm", "Cặp (D, D+1)", `C1 ≥ ${T.C1} cặp`, `C2 mọi tháng ≥ ${T.C2} ngày`, `C3 ≥ ${vn(T.C3 * 100, 0)} % ngày 6 tháng gần nhất`, "Vai trò (B+)"].map((t) => ({ text: t, options: { ...th, fontSize: 14 } })),
    rowFor("2161292", "Đánh giá chính (hồi cứu)"), rowFor("4946812", "Chỉ trình diễn"), rowFor("2161306", "Loại"), rowFor("7441", "Mô tả lịch sử"),
  ], { x: 0.5, y: 1.5, w: 12.3, colW: [1.4, 1.6, 1.7, 2.3, 2.6, 2.7], border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: 0.55, valign: "middle" });
  card(s, 0.5, 4.55, 12.3, 1.9, "the-canh-bao-4946812");
  await iconCircle(s, 0.75, 4.95, 1.0, "FaExclamationTriangle", C.accent1);
  txt(s, [
    { text: "4946812 chỉ là phần trình diễn: ", options: { bold: true } },
    { text: `không đạt C1, C2 (${F["4946812"].pairs} cặp); được thêm sau khi xem dữ liệu; loại thiết bị chưa xác minh (OpenAQ: Reference grade; aqicn: hậu tố "KK"). Sai số chỉ tham khảo, không gộp với 2161292. Ngưỡng C1–C3 giữ nguyên.` },
  ], { x: 2.0, y: 4.7, w: 10.6, h: 1.6, fontSize: 15, valign: "middle" });
  s.addNotes("Tiêu chí đặt trước khi tải 2161306 và 4946812. Phương án B+ do nhóm duyệt ngày 13/12/2026; điều kiện được khoá bằng test trong code.");

  // 9. Chất lượng dữ liệu
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("Chất lượng dữ liệu thô: bốn phát hiện", { placeholder: "title" });
  const qf = [
    ["FaFingerprint", "Mã thiếu giả dạng số âm", `−999 (${F["7441"].sentinels} bản ghi, 7441) và −9999 (${F["2161292"].sentinels}, 2161292) – tách khỏi ${F["7441"].negatives} giá trị âm thật`],
    ["FaShieldAlt", "Toàn vẹn", `${F.openaq_files_total} tệp khớp SHA-256; không trùng lặp; mọi mốc thời gian +07:00`],
    ["FaClock", "Độ phân giải khác nhau", `4946812 ghi mẫu 5 phút (${F["4946812"].records_pm25} bản ghi) → trung bình giờ khi đủ ≥ 9/12 mẫu`],
    ["FaRulerHorizontal", "Khoảng trống", `Dài nhất ${vn(s7441.longest_gap_h, 0)} giờ (7441); chỉ nội suy khoảng ≤ ${T.max_interp_h} giờ, có đánh giá sai số`],
  ];
  for (const [i, [ic, t1, t2]] of qf.entries()) {
    const x = 0.5 + (i % 2) * 6.2, y = 1.5 + Math.floor(i / 2) * 2.55;
    card(s, x, y, 6.0, 2.3, "the-chat-luong-" + i);
    await iconCircle(s, x + 0.3, y + 0.35, 0.9, ic);
    txt(s, t1, { x: x + 1.45, y: y + 0.3, w: 4.35, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    txt(s, t2, { x: x + 1.45, y: y + 0.85, w: 4.35, h: 1.3, fontSize: 15 });
  }
  s.addNotes("Mọi bất thường chỉ được đánh dấu bằng cờ, không xoá. Chi tiết: Reports/GD1_bao_cao_chat_luong_du_lieu.md.");

  // 10. CAMS vs đo – chart native
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("CAMS (mô hình) lệch ngược chiều ở hai trạm", { placeholder: "title" });
  const a = cvc(7441), b = cvc(2161292);
  s.addChart(pres.charts.BAR, [
    { name: "Số đo trạm", labels: ["Trạm 7441", "Trạm 2161292"], values: [a.mean_station, b.mean_station] },
    { name: "CAMS (mô hình)", labels: ["Trạm 7441", "Trạm 2161292"], values: [a.mean_cams, b.mean_cams] },
  ], { x: 0.5, y: 1.4, w: 6.6, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [HEX.dk2, HEX.accent3],
    showTitle: true, title: `TB ngày trên ${a.n_days} ngày chung (µg/m³)`, titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 13, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.0",
    showLegend: true, legendPos: "b", legendFontSize: 13, legendFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" } });
  txt(s, [
    { text: "Lệch (CAMS − đo): ", options: { bold: true } }, { text: `${vn(a.bias_cams_minus_station)} ở 7441, +${vn(b.bias_cams_minus_station)} ở 2161292`, options: { breakLine: true } },
    { text: "Tương quan ngày: ", options: { bold: true } }, { text: `r = ${vn(a.pearson_r, 2)} và ${vn(b.pearson_r, 2)}`, options: { breakLine: true } },
    { text: "Ô lưới: ", options: { bold: true } }, { text: `hai trạm cách ${vn(N.distance_7441_2161292_km, 1)} km nhưng thuộc hai ô CAMS khác nhau (ranh giới ~105,8°E)`, options: { breakLine: true } },
    { text: "Tỉnh dùng chung ô: ", options: { bold: true } }, { text: N.cams_shared_groups.filter((g) => g.filter((x) => !x.startsWith("trạm")).length >= 2).map((g) => g.filter((x) => !x.startsWith("trạm")).join("–")).join("; "), options: { breakLine: true } },
    { text: "→ CAMS chỉ dùng cho xếp hạng tương đối giữa tỉnh, có cờ ô chung", options: { bold: true, color: C.accent1 } },
  ], { x: 7.4, y: 1.5, w: 5.4, h: 3.9, fontSize: 15, paraSpaceAfter: 8 });
  pending(s, 7.4, 5.5, 5.4, 0.95, "Nhóm ô có thể đổi khi có Ninh Bình; chưa đối chiếu CAMS với 4946812.");
  s.addNotes(`Giai đoạn chung: ${d(a.from)} – ${d(a.to)}. Tiêu chí trùng ô: chuỗi PM2.5 trùng hệt, vì toạ độ ô API trả về đã làm tròn.`);

  // 11. Phân loại dữ liệu
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dữ liệu" });
  s.addText("Phân loại biến theo thang đo", { placeholder: "title" });
  const kinds = [["Định danh", "location_id, sensors_id, parameter, tỉnh, vùng"], ["Thứ tự", "mức ngày: ≤ WHO < ≤ QCVN < vượt QCVN (dẫn xuất, GĐ3)"],
    ["Khoảng", "nhiệt độ, điểm sương; hướng gió (chu kỳ → sin/cos)"], ["Tỉ lệ", "PM2.5, độ ẩm, mưa, áp suất, gió, bức xạ, lớp biên"],
    ["Thời gian", "datetime (+07:00), giờ trong ngày, thứ, mùa"], ["Không gian", "vĩ độ, kinh độ trạm và tỉnh lỵ (WGS84)"]];
  kinds.forEach(([k, v], i) => {
    const x = 0.5 + (i % 3) * 4.15, y = 1.5 + Math.floor(i / 3) * 2.4;
    card(s, x, y, 3.95, 2.15, "the-kieu-bien-" + i, i === 1 ? C.text2 : C.background2);
    txt(s, k, { x: x + 0.3, y: y + 0.25, w: 3.4, h: 0.55, fontSize: 22, bold: true, fontFace: "Cambria", color: i === 1 ? C.background1 : C.text2 });
    txt(s, v, { x: x + 0.3, y: y + 0.9, w: 3.4, h: 1.1, fontSize: 14, color: i === 1 ? C.accent4 : C.text1 });
  });
  txt(s, "Đơn vị đọc trực tiếp từ tệp gốc: PM2.5 µg/m³ ở mọi trạm và CAMS. Từ điển đầy đủ: Data/data_dictionary/raw_data_dictionary.csv",
    { x: 0.5, y: 6.35, w: 12.3, h: 0.45, fontSize: 12, italic: true, color: C.accent2 });
  s.addNotes("Dữ liệu thô không có biến thứ tự; biến 'mức ngày' được tạo ở GĐ3 để đáp ứng phân loại của đề bài và dùng trên dashboard.");

  // ================================================================== Quy trình & User Story
  pres.addSection({ title: "Quy trình & User Story" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Quy trình & User Story" });
  s.addText("Quy trình từ dữ liệu thô đến dashboard", { placeholder: "title" });
  s.addImage({ path: img("gd2_h1_quy_trinh.png"), ...fit("gd2_h1_quy_trinh.png", 0.5, 1.25, 12.3, 5.55), altText: "Sơ đồ quy trình" });
  s.addNotes("Mỗi bước ghi kết quả ra tệp nên chạy lại từ đầu được. Khối xám đậm: đã xong ở GĐ1.");

  // slide: chống rò rỉ dữ liệu – sơ đồ thời gian bằng shape
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Quy trình & User Story" });
  s.addText("Dự báo ngày mai không dùng thông tin tương lai", { placeholder: "title" });
  const X0 = 0.9, DW = 3.8, Y = 2.3; // mỗi ngày rộng 3,8"
  ["Ngày D−1", "Ngày D", "Ngày D+1"].forEach((t, i) => {
    txt(s, t, { x: X0 + i * DW, y: Y - 0.6, w: DW, h: 0.45, fontSize: 15, bold: true, align: "center", color: C.text2 });
    s.addShape(pres.shapes.LINE, { x: X0 + i * DW, y: Y - 0.15, w: 0, h: 0.75, line: { color: C.accent3, width: 1 }, objectName: "vach-ngay-" + i });
  });
  s.addShape(pres.shapes.LINE, { x: X0 + 3 * DW, y: Y - 0.15, w: 0, h: 0.75, line: { color: C.accent3, width: 1 }, objectName: "vach-ngay-3" });
  const issue = X0 + DW + DW * 20 / 24;
  s.addShape(pres.shapes.RECTANGLE, { x: X0, y: Y, w: issue - X0, h: 0.5, fill: { color: C.text2 }, line: { color: C.text2, width: 0 }, objectName: "khoi-du-lieu-dung" });
  txt(s, "Dùng được: PM2.5 + thời tiết đến 20:00 ngày D", { x: X0 + 0.1, y: Y, w: issue - X0 - 0.2, h: 0.5, fontSize: 14, color: C.background1, valign: "middle", bold: true });
  s.addShape(pres.shapes.RECTANGLE, { x: issue, y: Y, w: X0 + 2 * DW - issue, h: 0.5, fill: { color: C.background2 }, line: { color: C.accent3, width: 0.75, dashType: "dash" }, objectName: "khoi-khong-dung" });
  s.addShape(pres.shapes.RECTANGLE, { x: X0 + 2 * DW, y: Y + 0.65, w: DW, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "khoi-muc-tieu" });
  txt(s, "Mục tiêu: TB 24 giờ ngày D+1", { x: X0 + 2 * DW + 0.1, y: Y + 0.65, w: DW - 0.2, h: 0.5, fontSize: 14, color: C.background1, bold: true, valign: "middle" });
  s.addShape(pres.shapes.LINE, { x: issue, y: Y - 0.3, w: 0, h: 1.9, line: { color: C.accent1, width: 2.25 }, objectName: "moc-phat-hanh" });
  txt(s, "Phát hành 20:00 D", { x: issue - 1.2, y: Y + 1.6, w: 2.4, h: 0.4, fontSize: 14, bold: true, align: "center", color: C.accent1 });
  txt(s, "Ô nét đứt = không dùng: dữ liệu sau 20:00 D và thời tiết thực của ngày D+1 (thông tin tương lai)", { x: X0, y: Y + 0.75, w: issue - X0 - 0.2, h: 0.7, fontSize: 13, italic: true, color: C.accent2 });
  // rolling-origin
  txt(s, "Kiểm định rolling-origin: mốc trượt dần, chỉ huấn luyện trên quá khứ", { x: 0.5, y: 4.55, w: 7.2, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  for (let r = 0; r < 4; r++) {
    const y = 5.05 + r * 0.42, tw = 3.4 + r * 0.6;
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y, w: tw, h: 0.3, fill: { color: C.accent4 }, line: { color: C.accent4, width: 0 }, objectName: "huan-luyen-" + r });
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5 + tw + 0.05, y, w: 0.55, h: 0.3, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: "kiem-tra-" + r });
  }
  txt(s, [{ text: "Huấn luyện", options: { color: C.accent2, bold: true } }, { text: "  ·  " }, { text: "Dự báo 1 ngày", options: { color: C.accent1, bold: true } }],
    { x: 0.5, y: 6.7, w: 6, h: 0.3, fontSize: 12 });
  card(s, 8.1, 4.55, 4.7, 2.2, "the-chi-so");
  txt(s, [{ text: "Chỉ số, riêng từng trạm", options: { bold: true, breakLine: true, color: C.text2 } },
    { text: "Persistence vs LightGBM quantile", options: { bullet: true, breakLine: true } },
    { text: "MAE, RMSE", options: { bullet: true, breakLine: true } },
    { text: "Độ phủ khoảng 80 % và 95 % so với danh nghĩa", options: { bullet: true } }],
    { x: 8.3, y: 4.65, w: 4.3, h: 2.0, fontSize: 15, paraSpaceAfter: 6 });
  s.addNotes("Đây là nguyên tắc bắt buộc của đồ án: mọi đặc trưng phải có sẵn tại thời điểm phát hành dự báo. Hai trạm có hai mô hình riêng; sai số không gộp.");

  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Quy trình & User Story" });
  s.addText("Hai User Story", { placeholder: "title" });
  const us = [
    ["FaUserTie", "US1 · Quản lý / chiến lược", "Là cán bộ quản lý môi trường, tôi muốn so sánh PM2.5 và số ngày vượt chuẩn theo khu vực, mùa, năm để ưu tiên nơi và thời điểm can thiệp.",
      "Đủ 34 tỉnh · 100 % biểu đồ CAMS có nhãn mô hình · 3 câu hỏi mẫu, mỗi câu ≤ 3 thao tác lọc"],
    ["FaSchool", "US2 · Vận hành", "Là chuyên viên y tế trường học, tôi muốn xem PM2.5 theo giờ và dự báo ngày mai kèm khoảng bất định để quyết định hoạt động ngoài trời.",
      "MAE < persistence (2161292) · độ phủ 80/95 % lệch ≤ ±5 điểm % · luôn có “dữ liệu đến ngày” · đọc khoảng dự báo ≤ 30 giây"],
  ];
  for (const [i, [ic, t1, t2, t3]] of us.entries()) {
    const x = 0.5 + i * 6.2;
    card(s, x, 1.45, 6.0, 4.6, "the-user-story-" + i);
    await iconCircle(s, x + 0.3, 1.7, 0.9, ic, i === 0 ? C.text2 : C.accent2);
    txt(s, t1, { x: x + 1.4, y: 1.85, w: 4.4, h: 0.6, fontSize: 19, bold: true, color: C.text2, valign: "middle" });
    txt(s, t2, { x: x + 0.3, y: 2.8, w: 5.4, h: 1.6, fontSize: 16, italic: true });
    txt(s, [{ text: "Tiêu chí chấp nhận (GĐ5): ", options: { bold: true } }, { text: t3 }], { x: x + 0.3, y: 4.5, w: 5.4, h: 1.4, fontSize: 14 });
  }
  txt(s, "Chưa khảo sát người dùng thật – kịch bản và phiếu kiểm thử ở Phụ lục A để nhóm tự thực hiện.", { x: 0.5, y: 6.25, w: 12.3, h: 0.45, fontSize: 12, italic: true, color: C.accent2 });
  s.addNotes("Đúng cấu trúc đề bài: Là [vai trò], tôi muốn [thao tác], để [mục tiêu]. Tiêu chí là mục tiêu đặt trước, chưa phải kết quả.");

  // ================================================================== Thiết kế
  pres.addSection({ title: "Thiết kế" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Thiết kế" });
  s.addText("Chọn biểu đồ theo nhiệm vụ người xem", { placeholder: "title" });
  const ch = [["US1", "Tỉnh nào nhiều ngày vượt ngưỡng?", "Thanh ngang sắp xếp", "Biểu đồ tròn"],
    ["US1", "Phân bố không gian?", "Bản đồ 34 tỉnh, gạch chéo ô chung", "Choropleth làm kênh chính"],
    ["US1", "Tháng/năm nào tệ nhất?", "Lịch nhiệt tháng × năm", "Nhiều đường chồng"],
    ["US1", "Mùa nào biến động?", "Violin + trung vị + CI bootstrap", "Cột trung bình"],
    ["US2", "Ngày mai thế nào, chắc đến đâu?", "Khoảng dự báo 80/95 % trên nền ngưỡng", "Một con số"],
    ["US2", "Hôm nay theo giờ?", "Đường 72 giờ, không nối khoảng trống", "Cột theo giờ"],
    ["US2", "Giờ nào thấp nhất?", "Hồ sơ giờ (trung vị + IQR)", "Heatmap giờ × ngày"],
    ["US2", "Mô hình tin được đến đâu?", "MAE/RMSE vs persistence; độ phủ", "Một chỉ số gộp"]];
  s.addTable([["", "Câu hỏi", "Biểu đồ chọn", "Đã loại"].map((t) => ({ text: t, options: { ...th, fontSize: 14 } })),
    ...ch.map((r) => r.map((t, j) => ({ text: t, options: { ...tc, fontSize: 14, bold: j === 0 || j === 2, color: j === 3 ? C.accent2 : C.text1 } })))],
  { x: 0.5, y: 1.35, w: 12.3, colW: [0.8, 4.0, 4.4, 3.1], border: { type: "solid", pt: 0.75, color: HEX.accent4 }, rowH: 0.56, valign: "middle" });
  s.addNotes("Ưu tiên kênh vị trí và độ dài trên trục chung (Munzner 2014); màu chỉ để nhấn mạnh hoặc biểu diễn mức có thứ tự.");

  for (const [f, title, notes, side] of [
    ["gd2_h3_wireframe_us1.png", "Wireframe trang 1 – Quản lý (US1)", "KPI ở đầu; xếp hạng là panel chính (viền đậm); bản đồ viền đứt + nhãn mô hình; đường chấm = mức Hà Nội thực đo.",
      ["Thanh “dữ liệu đến ngày …” cố định", "Một màu nhấn cho tỉnh đang chọn", "Gạch chéo: tỉnh dùng chung ô CAMS", "Lịch nhiệt thang xám – in được"]],
    ["gd2_h4_wireframe_us2.png", "Wireframe trang 2 – Trường học (US2)", "Dự báo và mức khuyến nghị ở hàng đầu; cảnh báo trạm lấy từ config, không thể bỏ sót; độ tin cậy mô hình tách riêng từng trạm.",
      ["Cảnh báo trạm 4946812 trong khung đứt", "Khoảng 80/95 % trên nền mức ngưỡng", "Khuyến nghị: chữ + vị trí, không chỉ màu", "Sai số riêng từng trạm, kèm số cặp"]],
  ]) {
    s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Thiết kế" });
    s.addText(title, { placeholder: "title" });
    s.addImage({ path: img(f), ...fit(f, 0.5, 1.3, 8.6, 5.5), altText: title });
    txt(s, side.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < side.length - 1 } })), { x: 9.35, y: 1.5, w: 3.5, h: 4.0, fontSize: 15, paraSpaceAfter: 10 });
    if (f.includes("us1")) pending(s, 9.35, 5.5, 3.5, 1.1, "Bản đồ cần Ninh Bình; nguồn ranh giới có Hoàng Sa, Trường Sa chốt ở GĐ3.");
    s.addNotes(notes);
  }

  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Thiết kế" });
  s.addText("Tiền chú ý và Gestalt: dẫn mắt người xem", { placeholder: "title" });
  const pa = [["Màu nhấn duy nhất", "đỏ đậm cho đối tượng đang chọn; còn lại xám"], ["Độ sáng", "thang đơn sắc cho mức độ – đọc được khi in xám"],
    ["Vị trí, độ dài", "đại lượng chính trên trục chung"], ["Kiểu nét", "đo: liền · mô hình: đứt/hoa văn"]];
  const ge = [["Gần nhau", "KPI một hàng, bộ lọc đầu trang"], ["Tương đồng", "cùng nguồn → cùng kiểu nét mọi biểu đồ"],
    ["Vùng chung", "cảnh báo trong khung đứt"], ["Kết nối", "chọn tỉnh trên bản đồ ↔ tô sáng ở xếp hạng"]];
  for (const [col, [head, items, ic]] of [["Thuộc tính tiền chú ý", pa, "FaRegEye"], ["Nguyên lý Gestalt", ge, "FaLayerGroup"]].entries()) {
    const x = 0.5 + col * 6.2;
    await iconCircle(s, x, 1.4, 0.75, ic, col === 0 ? C.accent1 : C.text2);
    txt(s, head, { x: x + 0.95, y: 1.45, w: 5.0, h: 0.65, fontSize: 20, bold: true, color: C.text2, valign: "middle" });
    items.forEach(([k, v], i) => {
      const y = 2.35 + i * 1.05;
      card(s, x, y, 6.0, 0.9, `the-${col}-${i}`);
      txt(s, [{ text: k + ": ", options: { bold: true } }, { text: v }], { x: x + 0.25, y: y + 0.05, w: 5.6, h: 0.8, fontSize: 15, valign: "middle" });
    });
  }
  txt(s, "Màu HSL: trung tính S = 0 %, một màu nhấn H ≈ 355°; kiểm chứng in xám và mô phỏng mù màu ở GĐ4.", { x: 0.5, y: 6.6, w: 12.3, h: 0.35, fontSize: 12, italic: true, color: C.accent2 });
  s.addNotes("Mỗi biểu đồ chỉ một điểm nhấn để điểm nhấn thực sự nổi bật. Mọi thông tin mã hoá màu có kênh dự phòng.");

  // ================================================================== Kế hoạch
  pres.addSection({ title: "Kế hoạch" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Kế hoạch" });
  s.addText("Tiến độ và phần chờ dữ liệu", { placeholder: "title" });
  const gd = [["GĐ1", "Dữ liệu & chất lượng", "Xong*"], ["GĐ2", "Báo cáo + slide giữa kỳ", "Xong"], ["GĐ3", "Làm sạch, EDA, mô hình", "Tiếp theo"], ["GĐ4", "Dashboard + màu HSL", "Chưa"], ["GĐ5", "Báo cáo cuối kỳ, đánh giá US", "Chưa"]];
  gd.forEach(([k, t, st], i) => {
    const x = 0.5 + i * 2.5, done = st.startsWith("Xong");
    s.addShape(pres.shapes.OVAL, { x: x + 0.75, y: 1.5, w: 0.75, h: 0.75, fill: { color: done ? C.text2 : C.background1 }, line: { color: C.text2, width: 1.5 }, objectName: "moc-" + k });
    txt(s, k, { x: x + 0.75, y: 1.5, w: 0.75, h: 0.75, fontSize: 13, bold: true, align: "center", valign: "middle", color: done ? C.background1 : C.text2, margin: 0 });
    if (i < gd.length - 1) s.addShape(pres.shapes.LINE, { x: x + 1.55, y: 1.875, w: 1.65, h: 0, line: { color: C.accent3, width: 1.25 }, objectName: "noi-" + k });
    txt(s, t, { x: x + 0.05, y: 2.4, w: 2.15, h: 0.75, fontSize: 14, align: "center", bold: true });
    txt(s, st, { x: x + 0.05, y: 3.1, w: 2.15, h: 0.4, fontSize: 13, align: "center", color: st === "Tiếp theo" ? C.accent1 : C.accent2 });
  });
  pending(s, 0.5, 3.9, 12.3, 0.8, "* Open-Meteo (CAMS + thời tiết) cho Ninh Bình – chạy lại script bản GĐ1-v4.");
  pending(s, 0.5, 4.85, 12.3, 0.8, "Thời tiết và CAMS tại vị trí trạm 4946812; đối chiếu CAMS với 4946812.");
  pending(s, 0.5, 5.8, 12.3, 0.8, "So sánh và bản đồ đủ 34 tỉnh (cần Ninh Bình + nguồn ranh giới có Hoàng Sa, Trường Sa).");
  s.addNotes("GĐ3 có thể bắt đầu ngay vì dữ liệu OpenAQ đã đủ; các phần CAMS 34 tỉnh sẽ cập nhật khi có Ninh Bình.");

  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Kế hoạch" });
  s.addText("Tài liệu tham khảo chính", { placeholder: "title" });
  const refs = ["WHO (2024). Ambient (outdoor) air quality and health – fact sheet.", "WHO (2021). WHO global air quality guidelines.",
    "Bộ TN&MT (2023). QCVN 05:2023/BTNMT.", "OpenAQ – kho lưu trữ trên AWS; OpenAQ Explorer.", "Open-Meteo – Historical Weather API; Air Quality API (CAMS).",
    "Tufte (2001); Ware (2012); Munzner (2014); Okabe & Ito (2008).", "Ke et al. (2017) LightGBM; Künsch (1989) block bootstrap; Cleveland et al. (1990) STL; Hyndman & Athanasopoulos (2021)."];
  txt(s, refs.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < refs.length - 1 } })), { x: 0.5, y: 1.45, w: 12.3, h: 4.6, fontSize: 18, paraSpaceAfter: 12 });
  txt(s, "Danh mục đầy đủ có đường dẫn: báo cáo giữa kỳ, mục Tài liệu tham khảo.", { x: 0.5, y: 6.2, w: 12.3, h: 0.4, fontSize: 12, italic: true, color: C.accent2 });

  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Kế hoạch" });
  s.addText("Cảm ơn thầy và các bạn đã lắng nghe", { placeholder: "title" });
  s.addText("Hỏi – đáp · Góp ý cho thiết kế dashboard trước giai đoạn 3", { placeholder: "body" });

  const out = path.join(ROOT, "Reports", "Slide_GiuaKy_PM25.pptx");
  await pres.writeFile({ fileName: out });
  // ghi màu theme vào deck (pptxgenjs chỉ ghi phông); bản sao trong Source/vendor để chạy được ở mọi máy
  const { applyTheme } = require(SKILL ? path.join(SKILL, "scripts/apply_theme.js") : path.join(__dirname, "vendor", "apply_theme.js"));
  await applyTheme(out, THEME);
  console.log("->", path.relative(ROOT, out));
})();

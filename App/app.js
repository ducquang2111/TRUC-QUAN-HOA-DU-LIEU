/* Dashboard PM2.5 Việt Nam – bản web tĩnh.
   Phần LOGIC (L.*) là bản chuyển từ Source/dash_data.py và được kiểm thử đối chiếu với Python (Tests/test_web_logic.py).
   Phần HIỂN THỊ dùng Plotly.js; bảng màu trùng Source/style.py (thang xám + một màu nhấn). */
(function (root) {
  "use strict";
  const D = root.PM25;
  const L = {};
  const SEASON_OF = [null, "Đông", "Đông", "Xuân", "Xuân", "Xuân", "Hè", "Hè", "Hè", "Thu", "Thu", "Thu", "Đông"];
  const DAY = 86400000;
  const SWITCH = Date.UTC(2026, 0, 1);

  // ------------------------------------------------------------------ logic
  const cache = {};
  L.records = function (source) {
    if (cache[source]) return cache[source];
    const [kind, key] = source.split(":");
    const ser = kind === "st" ? D.daily[key] : Object.assign({ start: D.cams.start }, D.cams.provinces.find((p) => p.pid === key));
    const [y0, m0, d0] = ser.start.split("-").map(Number);
    const t0 = Date.UTC(y0, m0 - 1, d0);
    const out = [];
    ser.v.forEach((v, i) => {
      if (v === null) return;
      const t = t0 + i * DAY, dt = new Date(t), m = dt.getUTCMonth() + 1;
      const lim = t >= SWITCH ? D.thr.qcvnFrom : D.thr.qcvnBefore;
      out.push({ y: dt.getUTCFullYear(), m, season: SEASON_OF[m], v, exQ: v > lim, exW: v > D.thr.who });
    });
    return (cache[source] = out);
  };
  L.filter = (recs, year, season) => recs.filter((r) => (year == null || r.y === year) && (!season || season === "Cả năm" || r.season === season));
  const ex = (thr) => (thr === "QCVN" ? "exQ" : "exW");
  const share = (recs, thr) => (recs.length ? (100 * recs.filter((r) => r[ex(thr)]).length) / recs.length : NaN);
  const mean = (a) => (a.length ? a.reduce((s, x) => s + x, 0) / a.length : NaN);

  L.years = function () {
    const ys = new Set();
    D.descriptive.forEach((s) => L.records("st:" + s).forEach((r) => ys.add(r.y)));
    L.records("cams:" + D.cams.provinces[0].pid).forEach((r) => ys.add(r.y));
    return [...ys].sort();
  };
  L.defaultStation = function (year) {
    let best = D.descriptive[0], bn = 0;
    D.descriptive.forEach((s) => { const n = L.filter(L.records("st:" + s), year).length; if (n > bn) { bn = n; best = s; } });
    return best;
  };
  L.stationKpis = function (st, year, season, thr) {
    const all = L.records("st:" + st);
    const cur = L.filter(all, year, season), prev = L.filter(all, year - 1, season);
    const yr = L.filter(all, year);
    const perMonth = Array.from({ length: 12 }, (_, i) => yr.filter((r) => r.m === i + 1));
    const annualOk = perMonth.every((a) => a.length >= 10);
    const k = {
      station: st, nValid: cur.length, nQcvn: cur.filter((r) => r.exQ).length, nWho: cur.filter((r) => r.exW).length,
      share: share(cur, thr), prevShare: share(prev, thr), nPrev: prev.length, annualOk,
      annualMean: annualOk ? mean(perMonth.map((a) => mean(a.map((r) => r.v)))) : NaN,
      monthsShort: perMonth.map((a, i) => (a.length < 10 ? i + 1 : 0)).filter(Boolean),
    };
    k.deltaPp = cur.length >= 30 && prev.length >= 30 ? k.share - k.prevShare : NaN;
    return k;
  };
  L.camsRank = function (year, season, thr) {
    const rows = [];
    D.cams.provinces.forEach((p) => {
      const r = L.filter(L.records("cams:" + p.pid), year, season);
      if (!r.length) return;
      const nEx = r.filter((x) => x[ex(thr)]).length;
      rows.push({ pid: p.pid, province: p.name, region: p.region, lat: p.lat, lon: p.lon, cell: p.cell, sharesWith: p.sharesWith, shared: !!p.sharesWith,
        nDays: r.length, nExceed: nEx, mean: mean(r.map((x) => x.v)), share: (100 * nEx) / r.length, label: p.name + (p.sharesWith ? "*" : "") });
    });
    return rows.sort((a, b) => b.share - a.share || b.mean - a.mean);
  };
  L.regionRank = function (rank) {
    const seen = new Set(), g = {};
    rank.forEach((r) => {
      g[r.region] = g[r.region] || { region: r.region, shares: [], nProv: 0 };
      g[r.region].nProv += 1;
      const key = r.region + "|" + r.cell;
      if (!seen.has(key)) { seen.add(key); g[r.region].shares.push(r.share); }
    });
    return Object.values(g).map((x) => ({ region: x.region, share: mean(x.shares), nCells: x.shares.length, nProv: x.nProv })).sort((a, b) => b.share - a.share);
  };
  L.measuredShare = function (st, year, season, thr) { const r = L.filter(L.records("st:" + st), year, season); return [share(r, thr), r.length]; };
  L.heatmap = function (source, thr, season) {
    const recs = L.filter(L.records(source), null, season);
    const years = [...new Set(recs.map((r) => r.y))].sort();
    const k = years.map(() => Array(12).fill(0)), n = years.map(() => Array(12).fill(0));
    recs.forEach((r) => { const i = years.indexOf(r.y); n[i][r.m - 1] += 1; if (r[ex(thr)]) k[i][r.m - 1] += 1; });
    return { years, k, n };
  };
  L.recommendation = (median, hi80, limit) => (median > limit ? 2 : hi80 > limit ? 1 : 0);
  root.PM25Logic = L;
  if (typeof module !== "undefined" && module.exports) { module.exports = L; return; }
  if (typeof document === "undefined") return;

  // ------------------------------------------------------------------ hiển thị
  const COL = { ink: "#202427", dark: "#464c53", mid: "#737a82", light: "#b3b8bc", pale: "#dee0e3", accent: "#a71b27", model: "#4b708b" };
  const GREYS = [[0, "#f1f2f3"], [0.5, "#989ea4"], [1, "#202427"]];
  const FONT = "'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif";
  const $ = (id) => document.getElementById(id);
  const vn = (x, nd = 1) => (x == null || Number.isNaN(x) ? "–" : Number(x).toLocaleString("de-DE", { minimumFractionDigits: nd, maximumFractionDigits: nd }).replace("-", "−"));
  const dmy = (iso) => iso.slice(0, 10).split("-").reverse().join("/");
  const esc = (s) => String(s).replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  const CFG = { displayModeBar: false, responsive: true };
  function base(h, extra) {
    return Object.assign({ height: h, font: { family: FONT, size: 12, color: COL.dark }, paper_bgcolor: "white", plot_bgcolor: "white",
      margin: { l: 44, r: 12, t: 8, b: 36 }, showlegend: false, hoverlabel: { bgcolor: "white", font: { family: FONT } },
      xaxis: { showgrid: false, linecolor: COL.light, ticks: "outside", tickcolor: COL.light, zeroline: false },
      yaxis: { showgrid: false, linecolor: COL.light, ticks: "outside", tickcolor: COL.light, zeroline: false } }, extra || {});
  }
  const bound = new Set();
  const draw = (id, traces, layout) => {
    const r = root.Plotly.react(id, traces, layout, CFG);
    if ((id === "fig-map" || id === "fig-rank") && !bound.has(id) && $(id).on) { $(id).on("plotly_click", (ev) => root.__pickProv && root.__pickProv(ev)); bound.add(id); }
    return r;
  };
  const state = { year: 2025, season: "Cả năm", thr: "QCVN", src: "st", level: "Tỉnh", prov: "Hà Nội", st2: D.forecast[0], season2: null };

  function metricLabel() {
    if (state.thr === "WHO") return `% ngày > WHO ${D.thr.who}`;
    return `% ngày > QCVN 24 h (${state.year >= 2026 ? D.thr.qcvnFrom : D.thr.qcvnBefore})`;
  }
  function kpi(title, value, note, hi) {
    return `<div class="kpi"><div class="t">${title}</div><div class="v${hi ? " hi" : ""}">${value}</div><div class="n">${note}</div></div>`;
  }
  function ringsXY(rings) { const x = [], y = []; rings.forEach((r) => { r.forEach((p) => { x.push(p[0]); y.push(p[1]); }); x.push(null); y.push(null); }); return { x, y }; }

  // ---------------------------------------------------------------- trang 1
  function renderUS1() {
    const { year, season, thr } = state, ml = metricLabel();
    const stn = L.defaultStation(year), k = L.stationKpis(stn, year, season, thr);
    let h = "";
    if (!k.nValid) {
      h = kpi("Trạm đo Hà Nội", "–", `Không trạm đo nào có ngày hợp lệ trong ${season.toLowerCase()} ${year}`).repeat(1);
    } else {
      const sname = `trạm ${stn}` + (stn === 7441 ? " (đã ngừng 09/04/2025)" : "");
      h += kpi(`Ngày vượt QCVN, ${sname}`, `${k.nQcvn} / ${k.nValid}`, `ngày hợp lệ · ${season.toLowerCase()} ${year} · ${vn((100 * k.nQcvn) / k.nValid)} %`, k.nQcvn > 0);
      h += kpi(`Ngày vượt WHO ${D.thr.who}`, `${k.nWho} / ${k.nValid}`, `${vn((100 * k.nWho) / k.nValid)} % ngày hợp lệ`);
      h += k.annualOk
        ? kpi("PM2.5 TB năm so với QCVN năm 25", `${vn(k.annualMean)} µg/m³`, `cân bằng theo tháng · ${k.annualMean > D.thr.annual ? "vượt" : "không vượt"} QCVN năm`, k.annualMean > D.thr.annual)
        : kpi("PM2.5 TB năm so với QCVN năm 25", "chưa đủ dữ liệu", `tháng có dưới 10 ngày hợp lệ: ${k.monthsShort.map((m) => "T" + m).join(", ")}`);
      h += Number.isNaN(k.deltaPp)
        ? kpi("Thay đổi so với năm trước", "–", `cần ≥ 30 ngày hợp lệ mỗi năm (năm trước: ${k.nPrev})`)
        : kpi("Thay đổi so với năm trước", `${k.deltaPp >= 0 ? "+" : ""}${vn(k.deltaPp)} điểm %`, `${ml}: ${vn(k.prevShare)} % → ${vn(k.share)} % (so tỉ lệ, không so số ngày)`, k.deltaPp > 0);
    }
    $("kpis").innerHTML = h;

    const rank = L.camsRank(year, season, thr);
    const empty = !rank.length;
    $("us1-empty").hidden = !empty;
    $("us1-body").hidden = empty;
    if (empty) { $("us1-empty").textContent = `CAMS không có dữ liệu cho ${season.toLowerCase()} ${year} (CAMS bắt đầu 01/08/2022). Hãy chọn năm khác.`; return; }
    const provs = rank.map((r) => r.province).sort((a, b) => a.localeCompare(b, "vi"));
    if (!provs.includes(state.prov)) state.prov = provs.includes("Hà Nội") ? "Hà Nội" : provs[0];
    $("f-prov").innerHTML = provs.map((p) => `<option${p === state.prov ? " selected" : ""}>${esc(p)}</option>`).join("");

    // bản đồ
    const vmax = Math.max(40, ...rank.map((r) => r.share));
    const size = rank.map((r) => 6 + 16 * Math.sqrt(Math.max(r.share, 0) / vmax));
    const o = ringsXY(D.basemap.others), v = ringsXY(D.basemap.vn);
    const sh = rank.map((r, i) => ({ r, i })).filter((x) => x.r.shared), sel = rank.map((r, i) => ({ r, i })).filter((x) => x.r.province === state.prov);
    const mapTraces = [
      { x: o.x, y: o.y, mode: "lines", fill: "toself", fillcolor: COL.pale, line: { color: "white", width: 0.6 }, hoverinfo: "skip" },
      { x: v.x, y: v.y, mode: "lines", fill: "toself", fillcolor: "#f4f5f6", line: { color: COL.mid, width: 0.8 }, hoverinfo: "skip" },
      { x: rank.map((r) => r.lon), y: rank.map((r) => r.lat), mode: "markers", hoverinfo: "text",
        customdata: rank.map((r) => r.province),
        hovertext: rank.map((r) => `<b>${r.province}</b> (${r.region})<br>${ml}: ${vn(r.share)} % (${r.nExceed}/${r.nDays} ngày)<br>PM2.5 TB: ${vn(r.mean)} µg/m³<br><i>CAMS – mô hình</i>` + (r.shared ? `<br>* dùng chung ô lưới với ${r.sharesWith}` : "")),
        marker: { size, color: rank.map((r) => r.share), colorscale: GREYS, cmin: 0, cmax: vmax, line: { color: COL.ink, width: 0.6 }, opacity: 0.95,
          colorbar: { title: { text: "% ngày", side: "top" }, thickness: 10, len: 0.4, x: 0.97, y: 0.3, ticksuffix: " %" } } },
      { x: sh.map((s) => s.r.lon), y: sh.map((s) => s.r.lat), mode: "markers+text", text: sh.map(() => "*"), textposition: "top right", textfont: { size: 15, color: COL.ink }, hoverinfo: "skip",
        marker: { size: sh.map((s) => size[s.i] + 9), symbol: "circle-open", color: COL.ink, line: { width: 1 } } },
      { x: sel.map((s) => s.r.lon), y: sel.map((s) => s.r.lat), mode: "markers+text", text: sel.map((s) => s.r.province), textposition: "middle left", textfont: { color: COL.accent, size: 12 }, hoverinfo: "skip",
        marker: { size: sel.map((s) => size[s.i] + 7), symbol: "circle-open", color: COL.accent, line: { width: 2.5 } } },
    ];
    const boxes = [["QĐ. Hoàng Sa<br>(Việt Nam)", 111.95, 17.75, [110.9, 113.0, 15.6, 17.3]], ["QĐ. Trường Sa<br>(Việt Nam)", 114.25, 12.25, [111.5, 117.0, 7.6, 11.6]]];
    const mapW = $("fig-map").clientWidth || 560;
    draw("fig-map", mapTraces, base(Math.round(Math.min(700, mapW * 1.04)), { margin: { l: 0, r: 0, t: 0, b: 0 },
      xaxis: { range: [101.5, 118.0], visible: false, fixedrange: true }, yaxis: { range: [7.3, 23.6], visible: false, scaleanchor: "x", scaleratio: 1 / Math.cos((16 * Math.PI) / 180), fixedrange: true },
      shapes: boxes.map((b) => ({ type: "rect", x0: b[3][0], x1: b[3][1], y0: b[3][2], y1: b[3][3], line: { color: COL.mid, width: 0.8, dash: "dash" } })),
      annotations: boxes.map((b) => ({ x: b[1], y: b[2], text: b[0], showarrow: false, font: { size: 10, color: COL.dark } })) }));
    const missing = D.allProvinces.filter((p) => !rank.some((r) => r.province === p));
    $("map-note").textContent = `${rank.length}/34 tỉnh, thành. Chưa có dữ liệu: ${missing.join(", ") || "–"} (chờ tải bổ sung). Mỗi điểm đặt tại trụ sở tỉnh; giá trị là của ô lưới CAMS chứa điểm đó. Nền: Natural Earth, góc nhìn Việt Nam.`;

    // xếp hạng
    const byRegion = state.level === "Vùng";
    const data = (byRegion ? L.regionRank(rank) : rank).slice().reverse();
    const [ms, mn] = k.nValid ? L.measuredShare(stn, year, season, thr) : [NaN, 0];
    const showMeas = mn >= 30;
    $("rank-title").textContent = (byRegion ? "Xếp hạng vùng" : "Xếp hạng tỉnh") + `: ${ml} · CAMS (mô hình)`;
    $("rank-sub").textContent = byRegion ? "Mỗi ô lưới CAMS chỉ tính một lần trong vùng · thanh gạch chéo = dữ liệu mô hình" : "* = dùng chung ô lưới CAMS với tỉnh khác · thanh gạch chéo = dữ liệu mô hình · bấm vào thanh để chọn tỉnh";
    const xmax = Math.max(5, Math.max(...data.map((r) => r.share), showMeas ? ms : 0) * 1.18);
    draw("fig-rank", [{ type: "bar", orientation: "h", x: data.map((r) => r.share), y: data.map((r) => (byRegion ? r.region : r.label)),
      marker: { color: data.map((r) => (!byRegion && r.province === state.prov ? COL.accent : COL.light)), pattern: { shape: "/", fgcolor: "white", size: 7, solidity: 0.3, fillmode: "overlay" } },
      customdata: byRegion ? undefined : data.map((r) => r.province),
      text: data.map((r) => vn(r.share) + " %"), textposition: "outside", cliponaxis: false, textfont: { size: 10, color: COL.dark }, hoverinfo: "text",
      hovertext: data.map((r) => (byRegion ? `<b>${r.region}</b><br>${vn(r.share)} % (TB ${r.nCells} ô lưới / ${r.nProv} tỉnh)` : `<b>${r.label}</b><br>${vn(r.share)} % (${r.nExceed}/${r.nDays} ngày)`)) }],
      base(Math.max(280, 21 * data.length + 70), { margin: { l: byRegion ? 190 : 120, r: 40, t: 6, b: 30 }, xaxis: { range: [0, xmax], ticksuffix: " %", showgrid: false, linecolor: COL.light, fixedrange: true },
        yaxis: { ticks: "", tickfont: { size: 11 }, fixedrange: true, automargin: true },
        shapes: showMeas ? [{ type: "line", x0: ms, x1: ms, yref: "paper", y0: 0, y1: 1, line: { color: COL.ink, width: 1.4, dash: "dot" } }] : [] }));
    const bias = D.bias.map((b) => `trạm ${b.station}: ${b.bias > 0 ? "+" : ""}${vn(b.bias)} µg/m³ (${b.n} ngày)`).join("; ");
    $("rank-note").innerHTML = (showMeas ? `<b>Đường chấm:</b> tỉ lệ THỰC ĐO tại Hà Nội (trạm ${stn}) cùng kỳ = <b>${vn(ms)} %</b> trên ${mn} ngày hợp lệ. ` : "Không vẽ mức Hà Nội thực đo: trạm có dưới 30 ngày hợp lệ trong lựa chọn này. ")
      + `Độ lệch TB ngày CAMS − trạm đo (ô CAMS chứa trạm): ${bias}.`;

    // lịch nhiệt + violin
    const isModel = state.src === "cams";
    const source = isModel ? "cams:" + rank.find((r) => r.province === state.prov).pid : "st:" + stn;
    const slabel = isModel ? `CAMS (mô hình), ${state.prov}` : `trạm đo ${stn}`;
    const hm = L.heatmap(source, thr, season);
    const z = hm.k.map((row, i) => row.map((kk, j) => (hm.n[i][j] >= 10 ? (100 * kk) / hm.n[i][j] : null)));
    const txt = hm.k.map((row, i) => row.map((kk, j) => (hm.n[i][j] >= 10 ? `${kk}/${hm.n[i][j]}` : "")));
    $("heat-title").textContent = `Lịch nhiệt tháng × năm: ${ml} · ${slabel}`;
    $("heat-sub").textContent = (isModel ? "CAMS: DỮ LIỆU MÔ HÌNH · " : "Số đo trạm · ") + "ô ghi số ngày vượt / số ngày hợp lệ · ô trống = dưới 10 ngày hợp lệ, không đủ để so sánh";
    draw("fig-heat", [{ type: "heatmap", z, x: Array.from({ length: 12 }, (_, i) => "T" + (i + 1)), y: hm.years.map(String), colorscale: GREYS, zmin: 0, zmax: 100, text: txt,
      texttemplate: ($("fig-heat").clientWidth || 600) >= 520 ? "%{text}" : "", textfont: { size: 9 }, xgap: 2, ygap: 2, hovertemplate: "Năm %{y}, %{x}: %{z:.0f} % (%{text} ngày)<extra></extra>", hoverongaps: false,
      colorbar: { title: "% ngày", thickness: 10, ticksuffix: " %" } }],
      base(Math.max(220, 34 * hm.years.length + 70), { margin: { l: 44, r: 10, t: 6, b: 28 }, yaxis: { autorange: "reversed", type: "category", ticks: "", fixedrange: true }, xaxis: { ticks: "", fixedrange: true } }));

    const all = L.records(source), stats = D.seasonStats[source];
    $("vio-title").textContent = `Phân phối PM2.5 ngày theo mùa · ${slabel}`;
    $("vio-sub").textContent = (isModel ? "CAMS: DỮ LIỆU MÔ HÌNH (nền xanh xám) · " : "") + "chấm đen = trung bình + KTC 95 % (bootstrap khối 14 ngày) · gạch đỏ = trung vị · mọi năm có dữ liệu";
    const vt = D.seasons.map((s) => ({ type: "violin", x: all.filter((r) => r.season === s).map(() => s), y: all.filter((r) => r.season === s).map((r) => r.v), name: s,
      line: { color: isModel ? COL.model : COL.mid, width: 1 }, fillcolor: isModel ? "#dee7ed" : COL.pale, opacity: 1, points: false, spanmode: "hard", width: 0.8, hoverinfo: "skip" }));
    const okS = stats.filter((s) => s.mean != null);
    vt.push({ x: okS.map((s) => s.season), y: okS.map((s) => s.mean), mode: "markers", marker: { color: COL.ink, size: 8 }, hoverinfo: "text",
      error_y: { type: "data", symmetric: false, array: okS.map((s) => s.hi - s.mean), arrayminus: okS.map((s) => s.mean - s.lo), color: COL.ink, thickness: 1.5, width: 6 },
      hovertext: okS.map((s) => `${s.season}: TB ${vn(s.mean)} [${vn(s.lo)}; ${vn(s.hi)}] · trung vị ${vn(s.median)} · n = ${s.n}`) });
    vt.push({ x: stats.map((s) => s.season), y: stats.map((s) => s.median), mode: "markers", marker: { symbol: "line-ew", size: 26, line: { color: COL.accent, width: 2 } }, hoverinfo: "skip" });
    draw("fig-vio", vt, base(340, { yaxis: { title: "µg/m³ (TB ngày)", rangemode: "tozero", showgrid: false, linecolor: COL.light, fixedrange: true },
      xaxis: { categoryorder: "array", categoryarray: D.seasons, linecolor: COL.light, fixedrange: true },
      shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: D.thr.who, y1: D.thr.who, line: { color: COL.mid, width: 0.8, dash: "dot" } }],
      annotations: [{ xref: "paper", x: 0, y: D.thr.who, text: "WHO " + D.thr.who, showarrow: false, xanchor: "left", yanchor: "bottom", font: { size: 9, color: COL.mid } }] }));
  }

  // ---------------------------------------------------------------- trang 2
  function renderUS2() {
    const st = state.st2, u = D.us2[st], c = u.card;
    $("banner2").innerHTML = `<b>DỮ LIỆU ĐẾN NGÀY ${u.untilDate}</b> (giờ đo cuối ${u.untilDt}, trạm ${st})<br><b>Không phải thời gian thực.</b> Dự báo dựng lại từ dữ liệu lưu trữ OpenAQ.`;
    let warn = c.caveat;
    if (c.role !== "primary") warn += ` Cỡ mẫu kiểm định nhỏ: ${c.n_test} ngày, ${c.n_exceed} ngày vượt QCVN.`;
    $("caveat").innerHTML = `<b>⚠ Cảnh báo trạm ${st}</b> · ${esc(c.label)}: ${esc(warn)}`;

    const top = Math.max(c.hi95 * 1.12, c.limit * 1.6);
    const bands = [[0, c.who, "#ced1d4", `≤ WHO ${c.who}`], [c.who, c.limit, "#aeb2b7", `WHO – QCVN ${c.limit}`], [c.limit, top, "#7b858e", `> QCVN ${c.limit}`]];
    $("fc-title").textContent = `Dự báo PM2.5 trung bình 24 giờ ngày ${dmy(c.target)} · trạm ${st}`;
    $("fc-sub").textContent = `Phát hành ${c.issue} · vòng đỏ = trung vị · thanh đậm = khoảng 80 % · đường mảnh = khoảng 95 % (đã hiệu chỉnh CQR)`;
    draw("fig-fc", [
      { x: [c.lo95, c.hi95], y: [0.5, 0.5], mode: "lines", line: { color: COL.ink, width: 2 }, hoverinfo: "text", hovertext: `95 %: ${vn(c.lo95)}–${vn(c.hi95)} µg/m³` },
      { x: [c.lo80, c.hi80], y: [0.5, 0.5], mode: "lines", line: { color: COL.ink, width: 14 }, hoverinfo: "text", hovertext: `80 %: ${vn(c.lo80)}–${vn(c.hi80)} µg/m³` },
      { x: [c.median], y: [0.5], mode: "markers", marker: { size: 20, color: "white", line: { color: COL.accent, width: 4 } }, hoverinfo: "text", hovertext: `Trung vị ${vn(c.median)} µg/m³` },
      { x: [c.persistence], y: [0.82], mode: "markers+text", text: ["persistence"], textposition: "middle right", textfont: { size: 10, color: COL.dark }, marker: { symbol: "triangle-down", size: 10, color: COL.model },
        hoverinfo: "text", hovertext: `Persistence (TB 24 giờ trước 20:00): ${vn(c.persistence)}` },
    ], base(200, { margin: { l: 8, r: 8, t: 4, b: 34 }, xaxis: { range: [0, top], title: "µg/m³", showline: false, showgrid: false, fixedrange: true }, yaxis: { range: [-0.25, 1], visible: false, fixedrange: true },
      shapes: bands.map((b) => ({ type: "rect", x0: b[0], x1: b[1], y0: 0, y1: 1, fillcolor: b[2], line: { width: 0 }, layer: "below" })),
      annotations: bands.map((b) => ({ x: (b[0] + b[1]) / 2, y: -0.02, text: b[3], showarrow: false, yanchor: "top", font: { size: 11, color: COL.ink } }))
        .concat([[c.lo95, vn(c.lo95)], [c.lo80, vn(c.lo80)], [c.median, `<b>${vn(c.median)}</b>`], [c.hi80, vn(c.hi80)], [c.hi95, vn(c.hi95)]].map((a) => ({ x: a[0], y: 0.2, text: a[1], showarrow: false, font: { size: 10, color: COL.ink } }))) }));
    const touch = c.hi80 > c.limit;
    $("fc-answer").innerHTML = `<b>Khoảng 80 % ${touch ? "có chạm" : "không chạm"} ngưỡng QCVN ${c.limit} µg/m³</b> (80 %: ${vn(c.lo80)}–${vn(c.hi80)}; 95 %: ${vn(c.lo95)}–${vn(c.hi95)}; trung vị ${vn(c.median)} µg/m³).`;
    const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Ho_Chi_Minh" }).format(new Date());
    const lag = Math.round((Date.parse(today) - Date.parse(c.target)) / DAY);
    $("fc-note").textContent = `Ngày mục tiêu ${dmy(c.target)} là ngày sau ngày dữ liệu cuối` + (lag > 0 ? `, đã qua ${lag} ngày so với hôm nay` : "") + ', không phải "ngày mai" theo lịch hôm nay.'
      + (c.missing_wx ? ` ${c.missing_wx} đặc trưng thời tiết bị thiếu ở lần phát hành này (tái phân tích chưa có); mô hình xử lý như giá trị thiếu.` : "");
    $("rec").innerHTML = D.recLevels.map((r, i) => `<div class="rec${i === c.level ? " on" : ""}">${i === c.level ? "▶ " : ""}${i + 1}. ${esc(r[0])}<div class="d">${esc(r[1])}</div></div>`).join("");
    $("rec-note").textContent = `${D.recRule} Hồi cứu trạm ${st}: quy tắc "cận trên 80 % > QCVN" phát hiện ${vn(c.rule_hit)} % số ngày vượt thật, nhưng ${vn(c.rule_fa)} % số lần cảnh báo là báo động sai.`;

    // 72 giờ
    const t0 = Date.parse(u.last72.start + ":00Z"), xs = u.last72.v.map((_, i) => new Date(t0 + i * 3600000).toISOString().slice(0, 16));
    const miss = u.last72.v.filter((x) => x == null).length;
    $("h72-title").textContent = `PM2.5 theo giờ, 72 giờ cuối có dữ liệu · trạm ${st}`;
    $("h72-sub").innerHTML = `Khoảng trống không nối (${miss}/72 giờ thiếu) · UTC+7, mỗi điểm là giờ bắt đầu · <span class="acc">nét đứt = QCVN 24 giờ (${c.limit}): tham chiếu cho TB ngày, không phải ngưỡng giờ</span>`;
    draw("fig-h72", [{ x: xs, y: u.last72.v, mode: "lines+markers", connectgaps: false, line: { color: COL.ink, width: 1.6 }, marker: { size: 3, color: COL.ink }, hovertemplate: "%{x|%H:00 %d/%m}: %{y:.1f} µg/m³<extra></extra>" }],
      base(270, { yaxis: { title: "µg/m³", rangemode: "tozero", showgrid: false, linecolor: COL.light, fixedrange: true }, xaxis: { tickformat: "%H:00<br>%d/%m", showgrid: false, linecolor: COL.light, fixedrange: true },
        shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: c.limit, y1: c.limit, line: { color: COL.accent, width: 1, dash: "dash" } }] }));

    // hồ sơ giờ
    const cur = SEASON_OF[Number(c.target.slice(5, 7))];
    if (!state.season2) state.season2 = cur;
    document.querySelectorAll("#f-season2 button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === state.season2));
    const p = u.profiles[state.season2], hrs = Array.from({ length: 24 }, (_, i) => i);
    $("prof-title").textContent = `Hồ sơ giờ trong ngày · mùa: ${state.season2}`;
    $("prof-sub").innerHTML = `Đường = trung vị, dải = khoảng tứ phân vị · ${p.nDays} ngày có số đo · <span class="acc">vùng đỏ nhạt = 3 giờ thấp nhất trong 6–18 giờ: ${p.win[0]}:00–${p.win[1]}:00</span>`
      + (st === 4946812 ? "<br>Trạm này có dao động khoảng 6 giờ bất thường, chưa xác minh (xem cảnh báo)." : "");
    draw("fig-prof", [
      { x: hrs.concat(hrs.slice().reverse()), y: p.q75.concat(p.q25.slice().reverse()), fill: "toself", fillcolor: COL.pale, line: { width: 0 }, hoverinfo: "skip" },
      { x: hrs, y: p.median, mode: "lines", line: { color: COL.ink, width: 2 }, hovertemplate: "%{x}:00, trung vị %{y:.1f} µg/m³<extra></extra>" },
    ], base(270, { xaxis: { title: "giờ (bắt đầu, UTC+7)", dtick: 3, range: [-0.5, 23.5], showgrid: false, linecolor: COL.light, fixedrange: true }, yaxis: { title: "µg/m³", rangemode: "tozero", showgrid: false, linecolor: COL.light, fixedrange: true },
      shapes: [{ type: "rect", x0: p.win[0] - 0.5, x1: p.win[1] - 0.5, yref: "paper", y0: 0, y1: 1, fillcolor: "#e6999f", opacity: 0.35, line: { width: 0 } }] }));

    // độ tin cậy
    $("rel-head").innerHTML = `<b>Độ tin cậy mô hình, riêng trạm ${st}</b> (không gộp với trạm khác) · kiểm định rolling-origin ${dmy(c.test_from)} → ${dmy(c.test_to)}, n = ${c.n_test} ngày`;
    const mo = u.monthly;
    draw("fig-mae", [
      { x: mo.map((m) => m.m), y: mo.map((m) => m.pers), mode: "markers", name: "persistence", marker: { symbol: "circle-open", size: 9, color: COL.model, line: { width: 2 } }, customdata: mo.map((m) => m.n), hovertemplate: "%{x|%m/%Y} persistence: %{y:.1f} (n = %{customdata})<extra></extra>" },
      ...[[(m) => m.n >= 10, "LightGBM", COL.ink], [(m) => m.n < 10, "LightGBM, tháng dưới 10 ngày", COL.light]].map(([f, name, color]) => ({ x: mo.filter(f).map((m) => m.m), y: mo.filter(f).map((m) => m.model), mode: "markers", name,
        marker: { size: 8, color }, customdata: mo.filter(f).map((m) => m.n), hovertemplate: "%{x|%m/%Y} LightGBM: %{y:.1f} (n = %{customdata})<extra></extra>" })),
    ], base(280, { showlegend: true, legend: { orientation: "h", y: -0.18, x: 0 }, margin: { l: 44, r: 12, t: 8, b: 50 }, yaxis: { title: "MAE (µg/m³)", rangemode: "tozero", showgrid: false, linecolor: COL.light, fixedrange: true },
      xaxis: { tickformat: "%m/%Y", showgrid: false, linecolor: COL.light, fixedrange: true } }));
    const sty = [[COL.model, "square", "dash"], [COL.mid, "circle-open", "dot"], [COL.ink, "circle", "solid"]];
    draw("fig-cov", [
      { x: [75, 100, 100, 75], y: [70, 95, 105, 80], mode: "lines", fill: "toself", fillcolor: COL.pale, line: { width: 0 }, hoverinfo: "skip", showlegend: false },
      { x: [75, 100], y: [75, 100], mode: "lines", line: { color: COL.mid, dash: "dot", width: 1 }, hoverinfo: "skip", showlegend: false },
    ].concat(u.coverage.map((r, i) => ({ x: [80, 95], y: [r.c80, r.c95], mode: i === 2 ? "lines+markers+text" : "lines+markers", name: r.name, text: [vn(r.c80), vn(r.c95)], textposition: "middle right", textfont: { size: 9 },
      line: { color: sty[i][0], dash: sty[i][2], width: 1.6 }, marker: { symbol: sty[i][1], size: 9, color: sty[i][0], line: { width: 2, color: sty[i][0] } }, hovertemplate: "%{y:.1f} %<extra>" + r.name + "</extra>" }))),
      base(350, { showlegend: true, legend: { orientation: "v", x: 0, y: -0.16, yanchor: "top", font: { size: 10 } }, margin: { l: 48, r: 30, t: 8, b: 118 },
        xaxis: { range: [75, 100], tickvals: [80, 95], ticksuffix: " %", showgrid: false, linecolor: COL.light, fixedrange: true }, yaxis: { range: [50, 100], title: "độ phủ thực tế (%)", showgrid: false, linecolor: COL.light, fixedrange: true } }));
    const dd = c.mae_diff, sig = dd.ci95[1] < 0;
    $("rel-note").innerHTML = `MAE LightGBM ${vn(c.mae, 2)} so với persistence ${vn(c.mae_pers, 2)} µg/m³; chênh ${vn(dd.est, 2)} [KTC 95 % bootstrap khối ${vn(dd.ci95[0], 2)}; ${vn(dd.ci95[1], 2)}] → <b>${sig ? "LightGBM tốt hơn có ý nghĩa" : "chưa đủ bằng chứng LightGBM tốt hơn persistence"}</b>. Độ phủ khoảng hiển thị (CQR): 80 % → ${vn(c.cover80)} %, 95 % → ${vn(c.cover95)} %. Chấm nhạt ở biểu đồ bên trái: tháng có dưới 10 ngày kiểm định.`;
  }

  // ---------------------------------------------------------------- trang 3 + điều hướng
  function renderAbout() {
    const u = D.until;
    $("about-until").innerHTML = `Bản lưu trữ tĩnh: trạm 7441 đến ${u["7441"]} (đã ngừng), trạm 2161292 đến ${u["2161292"]}, trạm 4946812 đến ${u["4946812"]}, CAMS đến ${u.cams}; thời tiết tái phân tích đến ${u.weather}. Tệp dữ liệu của trang này tạo lúc ${D.generated}.`;
    const pairs = [...new Set(D.cams.provinces.filter((p) => p.sharesWith).map((p) => [p.name, p.sharesWith].sort((a, b) => a.localeCompare(b, "vi")).join(" – ")))].sort((a, b) => a.localeCompare(b, "vi"));
    $("about-shared").textContent = pairs.join("; ") + ".";
  }
  const PAGES = { "quan-ly": renderUS1, "truong-hoc": renderUS2, "du-lieu": renderAbout };
  function route() {
    const h = (location.hash || "").replace("#", "");
    const page = PAGES[h] ? h : "quan-ly";
    document.querySelectorAll("main > section").forEach((s) => { s.hidden = s.id !== "page-" + page; });
    document.querySelectorAll("nav a").forEach((a) => a.setAttribute("aria-current", a.getAttribute("href") === "#" + page ? "page" : "false"));
    PAGES[page]();
  }
  function seg(id, key, values, render) {
    $(id).innerHTML = values.map((v) => `<button type="button" data-v="${esc(v[0])}" aria-pressed="${state[key] === v[0]}">${esc(v[1])}</button>`).join("");
    $(id).addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      state[key] = b.dataset.v;
      $(id).querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      render();
    });
  }
  function init() {
    if (!root.Plotly) { $("noplotly").hidden = false; return; }
    const u = D.until, years = L.years();
    const student = D.student || {};
    const team = Array.isArray(student.members) ? student.members : [];
    if (team.length) {
      $("brand-sub").textContent = "Trực quan hoá dữ liệu · Nhóm " + team.length + " sinh viên · Dữ liệu tĩnh";
      $("team-lecturer").textContent = "Giảng viên hướng dẫn — " + student.lecturer;
      $("team-members").replaceChildren(...team.map((member) => {
        const row = document.createElement("tr");
        for (const field of [member.name, member.id]) {
          const cell = document.createElement("td");
          cell.textContent = field;
          row.appendChild(cell);
        }
        return row;
      }));
      $("team-info").hidden = false;
    }
    if (!years.includes(state.year)) state.year = years[years.length - 1];
    $("banner1").innerHTML = `<b>DỮ LIỆU ĐẾN NGÀY</b> · trạm 7441: ${u["7441"]} (đã ngừng) · trạm 2161292: ${u["2161292"]} · CAMS (mô hình): ${u.cams}<br><b>Không phải thời gian thực.</b> Ngày vượt chuẩn tính trên trung bình ngày có ít nhất 18 giờ đo.`;
    $("f-year").innerHTML = years.map((y) => `<option${y === state.year ? " selected" : ""}>${y}</option>`).join("");
    $("f-season").innerHTML = ["Cả năm"].concat(D.seasons).map((s) => `<option>${s}</option>`).join("");
    $("f-year").addEventListener("change", (e) => { state.year = Number(e.target.value); renderUS1(); });
    $("f-season").addEventListener("change", (e) => { state.season = e.target.value; renderUS1(); });
    $("f-prov").addEventListener("change", (e) => { state.prov = e.target.value; renderUS1(); });
    seg("f-thr", "thr", [["QCVN", "QCVN"], ["WHO", "WHO"]], renderUS1);
    seg("f-src", "src", [["st", "Trạm đo Hà Nội"], ["cams", "CAMS (mô hình)"]], renderUS1);
    seg("f-level", "level", [["Tỉnh", "Tỉnh"], ["Vùng", "Vùng"]], renderUS1);
    $("f-st2").innerHTML = D.forecast.map((s) => `<option value="${s}">${s} · ${D.stations[s].role === "primary" ? "hồi cứu (đánh giá chính)" : "trình diễn"}</option>`).join("");
    $("f-st2").addEventListener("change", (e) => { state.st2 = Number(e.target.value); state.season2 = null; renderUS2(); });
    seg("f-season2", "season2", ["Cả năm"].concat(D.seasons).map((s) => [s, s]), renderUS2);
    // Gestalt "kết nối": bấm điểm trên bản đồ hoặc thanh xếp hạng -> tỉnh đó được chọn ở mọi khung
    const pick = (ev) => {
      const pt = (ev && ev.points || []).find((q) => typeof q.customdata === "string");
      if (pt && pt.customdata !== state.prov) { state.prov = pt.customdata; renderUS1(); }
    };
    root.__pickProv = pick;
    root.addEventListener("hashchange", route);
    let timer = null, lastW = root.innerWidth;
    root.addEventListener("resize", () => { if (root.innerWidth === lastW) return; lastW = root.innerWidth; clearTimeout(timer); timer = setTimeout(route, 200); });
    route();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);

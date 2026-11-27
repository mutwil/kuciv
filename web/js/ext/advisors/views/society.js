// Nobels & Facts advisor ("University Chronicler"):
// 10 Official University of Copenhagen Nobel Laureates (1903–2022), 12 Fascinating KU & Copenhagen Facts,
// live om.ku.dk 2025 Student/Staff/Grant breakdown, and interactive 68-neighbourhood Copenhagen leaderboards!
import { esc, fin, el as mk } from "../core/util.js";
import { money, pct, int, count3 } from "../core/fmt.js";
import { shareBar } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, mapPicker, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { focusPoint } from "../core/frame.js";

const CPH_BOARDS = [
  { id: "bike_to_ku", label: "Bike to KU", lens: "bike_to_ku", dir: "asc", fmt: (v) => `${v.toFixed(1)} min`, note: "Fastest cycling time (min) to the nearest of KU's 4 main campuses." },
  { id: "metro_walk", label: "Metro Walk", lens: "metro_walk", dir: "asc", fmt: (v) => `${v.toFixed(1)} min`, note: "Walking time (min) to the nearest of 81 Copenhagen Metro / S-tog stations." },
  { id: "harbour_bath", label: "Harbour Bath", lens: "harbour_bath", dir: "asc", fmt: (v) => `${v.toFixed(1)} min`, note: "Cycling time (min) to the nearest of 18 official Copenhagen Harbour Baths." },
  { id: "small_flats", label: "Flats <60 m²", lens: "small_flats", dir: "desc", fmt: (v) => pct(v, 1), note: "Share of apartments under 60 m² (KBHKort rode GIS — student quarters!)." },
  { id: "sqm_per_person", label: "m² / person", lens: "sqm_per_person", dir: "desc", fmt: (v) => `${v.toFixed(1)} m²`, note: "Mean residential floor area per person (KBHKort rode GIS)." },
  { id: "tree_canopy", label: "Tree Canopy", lens: "tree_canopy", dir: "desc", fmt: (v) => pct(v, 1), note: "2024 tree canopy share (Københavns Kommune orthophoto + 10m WorldCover)." },
  { id: "low_income", label: "Student/Low %", lens: "low_income", dir: "desc", fmt: (v) => pct(v, 1), note: "Share in low-income bracket (strongly traces SU-funded student belts)." },
  { id: "elevation", label: "Elevation", lens: "elevation", dir: "desc", fmt: (v) => `${int(v)} m`, note: "Mean elevation above sea level (Copernicus GLO-30 DEM — Valby & Bellahøj hills!)." },
];

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const soc = await app.loadData("society").catch(() => null);
  const { metros, counties } = data.levels;

  if (!soc) {
    el.insertAdjacentHTML("beforeend", `<p class="adv-empty pad">society.json is not built.</p>`);
    return {};
  }

  const ku = soc.ku_2025 || {};
  const nobels = soc.nobels || [];

  // --- Headline tiles ---
  el.insertAdjacentHTML("beforeend", tiles([
    { label: "KU Nobel Prizes", value: `${nobels.length}`, sub: "1903 Finsen → 2022 Meldal", color: "#e8c55a" },
    { label: "Enrolled (2025)", value: int(ku.students_total || 36758), sub: `${int(ku.intl_full_degree || 4369)} intl + ${int(ku.exchange_in || 2215)} exchange`, color: "#7aaef5" },
    { label: "Turnover (2025)", value: money(ku.turnover_dkk || 11.56e9), sub: `${money(ku.ext_grants_dkk || 4.19e9)} external grants`, color: "#87c959" },
  ]));

  // --- Map picker ---
  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const hasL = (id) => app.lensById?.has(id);
  mapPicker(ctx, mapRow, {
    value: hasL("ku_campus") ? "ku_campus" : "terrain",
    options: [
      ...(hasL("ku_campus") ? [{ value: "ku_campus", label: "KU Campuses", lens: () => "ku_campus" }] : []),
      ...(hasL("bike_to_ku") ? [{ value: "bike_to_ku", label: "Bike to KU", lens: () => "bike_to_ku" }] : []),
      ...(hasL("small_flats") ? [{ value: "small_flats", label: "Flats <60m²", lens: () => "small_flats" }] : []),
      ...(hasL("harbour_bath") ? [{ value: "harbour_bath", label: "Baths", lens: () => "harbour_bath" }] : []),
      ...(hasL("tree_canopy") ? [{ value: "tree_canopy", label: "Canopy", lens: () => "tree_canopy" }] : []),
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  // --- Section 1: 12 Fascinating University of Copenhagen & Copenhagen Facts ---
  const facts = soc.facts || [];
  if (facts.length) {
    const fSec = section(el, {
      title: "Fascinating KU & Copenhagen",
      kicker: "12 real stories from 1479 to 2025",
      note: "Hover any card to pinpoint it on the map; click to switch to its lens and fly straight to that campus or landmark.",
    });
    const grid = mk("div", "adv-facts");
    fSec.appendChild(grid);
    grid.innerHTML = facts.map((f, i) => `
      <button type="button" class="adv-fact-card" data-fi="${i}">
        <span class="adv-fact-top"><span class="adv-fact-tag">${esc(f.tag)}</span><span class="adv-fact-src">${esc(f.source)}</span></span>
        <b class="adv-fact-stat">${esc(f.stat)}</b>
        <span class="adv-fact-title">${esc(f.title)}</span>
        <span class="adv-fact-detail">${esc(f.detail)}</span>
      </button>
    `).join("");

    grid.addEventListener("pointerover", (e) => {
      const b = e.target.closest("[data-fi]");
      if (!b) return;
      const f = facts[+b.dataset.fi];
      const mr = f.city_id ? metros.byKey.get(f.city_id) : null;
      link.hover(mr ? rowsHighlight(metros, [mr], { dim: true, label: f.title }) : (f.cell != null ? { cells: new Set([f.cell]), label: f.title } : null));
    });
    grid.addEventListener("pointerleave", () => link.hover(null));
    grid.addEventListener("click", (e) => {
      const b = e.target.closest("[data-fi]");
      if (!b) return;
      const f = facts[+b.dataset.fi];
      if (f.lens && hasL(f.lens)) ctx.setLens(f.lens);
      if (fin(f.x) && fin(f.y)) focusPoint(app, f.x, f.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.0)));
    });
  }

  // --- Section 2: 10 Official KU Nobel Laureates (1903–2022) ---
  if (nobels.length) {
    const nSec = section(el, {
      title: `10 University of Copenhagen Nobel Laureates`,
      kicker: "Physics · Chemistry · Physiology or Medicine (1903–2022)",
      note: "From Niels Bohr's quantum atom on Blegdamsvej and August Krogh's insulin legacy to Morten Meldal's 2022 Click Chemistry prize at HCØ.",
    });
    const fieldCol = { Physics: "#4f9ad6", Chemistry: "#e0b54c", Medicine: "#e07655" };
    const nGrid = mk("div", "adv-facts");
    nGrid.style.gridTemplateColumns = "1fr";
    nSec.appendChild(nGrid);
    nGrid.innerHTML = nobels.map((nb, i) => `
      <button type="button" class="adv-fact-card" data-nb="${i}">
        <span class="adv-fact-top"><span class="adv-fact-tag" style="color:${fieldCol[nb.field] || "#ecd08e"}">${nb.year} · ${esc(nb.field)}</span><span class="adv-fact-src">${esc(nb.campus)}</span></span>
        <span class="adv-fact-title">🏅 ${esc(nb.name)}</span>
        <span class="adv-fact-detail">${esc(nb.achievement)}</span>
      </button>
    `).join("");
    nGrid.addEventListener("click", (e) => {
      const b = e.target.closest("[data-nb]");
      if (!b) return;
      const nb = nobels[+b.dataset.nb];
      const target = /NBI|Bohr|Mottelson/i.test(nb.campus + nb.name) ? "ku-nbi" : /HCØ|Meldal/i.test(nb.campus + nb.name) ? "ku-north" : "ku-city";
      const m = metros.byKey.get(target);
      if (m) metros.focus(m);
    });
  }

  // --- Section 3: KU 2025 Community Breakdown (om.ku.dk) ---
  if (ku.students_total) {
    const kSec = section(el, {
      title: "KU 2025 Students & Staff (om.ku.dk)",
      kicker: `${int(ku.students_total)} students · ${int(ku.total_fte)} FTE staff`,
    });
    kSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Enrolled degree students (${int(ku.students_total)})</h4>`);
    shareBar(kSec, {
      parts: [
        { key: "bsc", label: "Bachelor (BSc/BA)", value: ku.students_bsc || 20260, color: "#4f9ad6", text: int(ku.students_bsc) },
        { key: "msc", label: "Master (MSc/MA)", value: ku.students_msc || 16498, color: "#c95b7a", text: int(ku.students_msc) },
      ],
    });
    kSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Full-time staff FTE (${int(ku.total_fte)})</h4>`);
    shareBar(kSec, {
      parts: [
        { key: "vip", label: "VIP Researchers & Faculty", value: ku.vip_fte || 5830, color: "#e0b54c", text: `${int(ku.vip_fte)} FTE` },
        { key: "tap", label: "TAP Technical & Admin", value: ku.tap_fte || 4501, color: "#6aa84f", text: `${int(ku.tap_fte)} FTE` },
        { key: "dvip", label: "DVIP Part-Time Lecturers", value: ku.dvip_fte || 407, color: "#9a7bc9", text: `${int(ku.dvip_fte)} FTE` },
      ],
    });
  }

  // --- Section 4: Copenhagen Neighbourhood Leaderboards (68 Kvarterer + Frederiksberg) ---
  let boardTable = null;
  if (counties) {
    const bSec = section(el, {
      title: "Copenhagen Neighbourhood Leaderboards",
      kicker: "All 67 Copenhagen kvarterer + Frederiksberg",
      note: "Compare bike reach to KU, Metro walking time, Harbour Baths, student small flats (<60 m²), living space & 2024 tree canopy.",
    });
    let activeBoard = CPH_BOARDS[0].id;
    const bCtrl = mk("div", "adv-row");
    bSec.appendChild(bCtrl);
    const bNote = mk("p", "adv-note");
    bSec.appendChild(bNote);
    const bHost = mk("div");
    bSec.appendChild(bHost);

    segmented(bCtrl, {
      label: "Metric", value: activeBoard,
      options: CPH_BOARDS.map((b) => ({ value: b.id, label: b.label })),
      onChange: (v) => { activeBoard = v; drawBoard(); },
    });
    const mapBtn = mk("button", "adv-mini");
    mapBtn.type = "button";
    mapBtn.textContent = "Show on map";
    mapBtn.addEventListener("click", () => {
      const b = CPH_BOARDS.find((x) => x.id === activeBoard);
      if (b && hasL(b.lens)) ctx.setLens(b.lens);
    });
    bCtrl.appendChild(mapBtn);

    function drawBoard() {
      const b = CPH_BOARDS.find((x) => x.id === activeBoard) || CPH_BOARDS[0];
      bNote.textContent = b.note;
      const rows = counties.rows.filter((r) => fin(r.v[b.id]));
      const vmax = Math.max(1e-6, ...rows.map((r) => r.v[b.id] || 0));
      if (boardTable) { boardTable.destroy(); boardTable = null; }
      bHost.innerHTML = "";
      boardTable = createTable(bHost, {
        caption: `${b.label} by Copenhagen neighbourhood`, rank: true, maxHeight: 240, search: "Search Nørrebro, Frederiksberg, Islands Brygge…",
        rows,
        columns: [
          { key: "name", label: "Neighbourhood", align: "l", width: "minmax(0,1.7fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
          { key: b.id, label: b.label, value: (r) => r.v[b.id], text: (r) => b.fmt(r.v[b.id]), bar: { max: vmax, color: "rgba(201,164,92,.36)" } },
        ],
        sort: { key: b.id, dir: b.dir },
        onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
        onClick: (r) => {
          if (hasL(b.lens)) ctx.setLens(b.lens);
          counties.focus(r);
        },
      });
    }
    drawBoard();
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["ku_official", "cph_gis", "ku_sites"], [
    "KU 2025 official student, staff & financial tables scraped live from om.ku.dk/tal-og-fakta/.",
    "Copenhagen sub-district housing size, <60 m² flat shares, low-income shares, Metro stations & 18 harbour baths come live from KBHKort WFS (wfs-kbhkort.kk.dk).",
  ]));

  return {
    onMapHover(h) {
      const c = h.cell >= 0 && counties ? counties.rowAtCell(h.cell) : null;
      boardTable?.setHot(c ? c.key : null, false);
    },
  };
}

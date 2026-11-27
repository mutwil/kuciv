// The Almanac: what every number means and exactly where it comes from (kuciv — University of Copenhagen).
import { resolveTables } from "../terrain.js";
import { esc } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = { energy: "District Heating, Offshore Wind & Green Labs", mineral: "Seawater Cooling & Climate Sponge" };

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = {
    "About this map": () => `
      ${h2("pedia", "📖", "About kuciv")}
      <p>This is the real <b>University of Copenhagen (Københavns Universitet, est. 1479)</b> zoomed right into <b>Greater Copenhagen &amp; Frederiksberg</b>, drawn like a 4X strategy map. Nothing is invented: every campus, building, NNF centre, Metro line, lens and statistic comes from live public Danish and international datasets listed under <i>Sources</i>.</p>
      <h4>How it's built</h4>
      <p>Copenhagen's 10 official city districts (<i>bydele</i>), Frederiksberg Kommune, The Lakes (<i>Søerne</i>), canals, parks and Øresund Strait are projected (Albers equal-area conic centred on 12.56°E, 55.68°N) into ${data.world.grid.cols}×${data.world.grid.rows} hexes — each <b>${(data.world.grid.radius * 2 * 1000).toFixed(0)} m corner to corner</b>! Elevation comes from Copernicus GLO-30 30 m DEM, land cover from full 10 m ESA WorldCover Sentinel-2, and urban housing/transit/tree canopy from live City of Copenhagen KBHKort WFS.</p>
      <p><b>4 Main KU Campuses</b> (<b>City Campus · 1479 ★</b>, <b>North Campus</b>, <b>Frederiksberg Campus</b>, <b>South Campus KUA</b>) anchor 18 clickable campus precincts &amp; academic hubs (Panum &amp; Mærsk Tower, Niels Bohr &amp; HCØ, PLEN &amp; CPSC, CSS, Biocenter &amp; DIKU, Rigshospitalet, Botanical Garden, Black Diamond, CBS, ITU &amp; Carlsberg Byen).</p>
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click any KU campus banner to open Campus View · click any neighbourhood to open its district · / or ⌘K to search · L to cycle 21 lenses · ? for shortcuts · Esc to close.</p>`,
    Yields: () => `
      ${h2("y-production", "⚗️", "Academic Yields")}
      <p>Strategy-game yields mapped onto real 2025 University of Copenhagen figures from <b>om.ku.dk</b> (36,758 enrolled degree students, 10,738 FTE staff, 11.56B kr. turnover, 4.19B kr. external grants) and <b>OpenAlex</b> (325,465 KU works, 12.93M citations, h=993).</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>`,
    Districts: () => `
      ${h2("terrain", "🗺️", "11 Districts & 68 Neighbourhoods")}
      <p>Click any Copenhagen or Frederiksberg land hex to inspect its district. The map covers all <b>10 official Københavns Kommune bydele</b> (Indre By, Østerbro, Nørrebro, Vesterbro-Kongens Enghave, Valby, Vanløse, Brønshøj-Husum, Bispebjerg, Amager Øst, Amager Vest) plus <b>Frederiksberg Kommune</b> — subdivided into <b>68 neighbourhoods</b> (67 <i>kvarterer</i> + Frederiksberg).</p>`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain & Lakes")}
      <p>Copernicus GLO-30 30 m radar elevation resolves Copenhagen's glacial moraine hills — Valby Bakke, Frederiksberg Bakke, Bispebjerg &amp; Bellahøj — while exact KBHKort WFS lake polygons carve out <i>Søerne</i> (The Lakes), Kastellet moats, Frederiksberg Have canals &amp; Utterslev Mose.</p>
      <h4>${icon("l-forest", "🌳", { size: 16 })} Land cover (ESA WorldCover 10m)</h4>
      ${hasCover ? `<table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>` : ""}
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water &amp; Canals</h4>
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>Beyond the city borders</h4>
      <p class="muted">Neighbouring municipalities (Gentofte/Lyngby/DTU north, Rødovre/RUC west, Tårnby/Kastrup Airport south) and Øresund Strait toward Malmö appear under affectionate Carta Marina fog of war.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "21 KU & Copenhagen Lenses")}
      <p>Lenses recolour every 92m hex by real KU &amp; City of Copenhagen datasets (${esc(data.lenses.vintage)}), including 396 live Københavns Kommune socioeconomic <i>roder</i>, 81 Metro/S-tog stations, 18 official Harbour Baths and 2024 orthophoto tree canopy.</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">Scale: ${esc(l.scale)}, ${l.domain[0].toLocaleString()}–${l.domain[1].toLocaleString()} ${esc(l.unit)}${l.source ? " · " + esc(srcName(l.source)) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⚡", "Sustainability & Energy")}<p class="muted">No resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⚡", "Green Energy, Cooling & Sponge City")}
      <p>Maps Copenhagen's woodchip district heating (Amagerværket BIO4), CopenHill waste-to-energy ski slope, Middelgrunden 40 MW offshore wind turbines, HOFOR seawater cooling, BIOFOS Lynetten clean-harbour treatment &amp; KU green lab buildings. Press <b>R</b> to toggle.</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit ? `<br><span class="muted">${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">Source: ${esc(srcName(t.source))}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", "Sources & Provenance")}
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">homepage</a></span></p>
        <table>${(s.files || []).map((f) => `<tr><td><code>${esc(f.file || f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(2)} MB</td></tr>`).join("")}</table>`).join("")}`,
  };

  const show = (name) => {
    if (name === "States" || name === "Provinces" || name === "Regions") name = "Districts";
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">Almanac</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
  nav.onclick = (e) => { const b = e.target.closest("button[data-page]"); if (b) show(b.dataset.page); };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => { if (e.target === modal || e.target.closest("[data-close]")) close(); };
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About this map") {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() { return !modal.hidden; },
  };
}

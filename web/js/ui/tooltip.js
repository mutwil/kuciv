import { esc, int, popShort, compact } from "../format.js";
import { formatLensValue } from "./lenses.js";
import { glyph } from "./icon.js";
import { FOREIGN } from "../world.js";

const el = () => document.getElementById("tooltip");

const nameOf = (table, id) => table.find((t) => t.id === id)?.name;

const NORTH_DTU_QUIPS = [
  "Gentofte & Lyngby (Hic Svnt DTU) — Northward lie engineering dragons, robots, rockets & far too many graphing calculators.",
  "Hellerup / Gentofte — Quiet coastal villas & the S-tog route toward DTU Lyngby (15 km north of KU North Campus).",
  "Gladsaxe / Søborg — Beyond Bispebjerg: ring roads, cycling headwinds & Novo Nordisk's Bagsværd headquarters.",
];
const WEST_RUC_QUIPS = [
  "Rødovre / Glostrup (Hic Svnt RUC) — Westward toward Roskilde University: group work, 1970s theory & Viking ships.",
  "Vestegnen — Suburban cycle superhighways leading straight back to Frederiksberg Campus (20 min downhill!).",
];
const SOUTH_KASTRUP_QUIPS = [
  "Tårnby & Kastrup (CPH Airport) — 15 minutes on Metro M2 from Nørreport: escape November rain or fly to conferences!",
  "Amager South — Flat polders, brisk Øresund gusts & the rail bridge across to Malmö, Sweden.",
];

function foreignQuip(w, i) {
  const x = w.grid.cx(i), y = w.grid.cy(i);
  const H = w.height || 12, W = w.width || 12;
  const pool = y < H * 0.32 ? NORTH_DTU_QUIPS : y > H * 0.68 ? SOUTH_KASTRUP_QUIPS : x < W * 0.35 ? WEST_RUC_QUIPS : NORTH_DTU_QUIPS;
  const k = Math.abs(Math.floor(x * 2) * 7 + Math.floor(y * 2) * 13) % pool.length;
  return pool[k];
}

export function showCellTooltip(mx, my, w, i, lens, showResources = true) {
  const raw = w.raw;
  const lines = [];
  const city = w.cityByCell.get(i);
  if (city) lines.push(`<b>${esc(city.name)}</b> <span class="muted">· ${popShort(city.population)} campus community</span>`);

  const wt = w.water[i];
  if (wt) {
    const depth = raw.elev[i] < 0 ? ` <span class="muted">· ${int(-raw.elev[i])} m</span>` : "";
    lines.push(`<b>${esc(nameOf(w.tables.water, wt) || "Water")}</b>${depth}`);
  } else {
    const cover = w.cover[i] > 0 ? nameOf(w.tables.cover, w.cover[i]) : null;
    const relief = w.relief[i] > 0 ? nameOf(w.tables.relief, w.relief[i]) : null;
    const terrain = [cover, relief].filter(Boolean).join(" · ") || (relief ?? "Land");
    lines.push(`<b>${esc(terrain)}</b> <span class="muted">· ${int(raw.elev[i])} m</span>`);
  }
  const o = raw.owner[i];
  if (o >= 0) {
    const county = raw.county[i] >= 0 ? raw.counties[raw.county[i]].name + ", " : "";
    lines.push(`${esc(county)}${esc(raw.states[o].name)}`);
    if (lens) lines.push(`${glyph(lens, 13)} ${esc(lens.name)}: <b>${formatLensValue(lens, lens.values[i])}</b>`);
  } else if (o === FOREIGN) {
    lines.push(`<span class="muted">${esc(foreignQuip(w, i))}</span>`);
  }
  const res = showResources && w.resources?.byCell.get(i);
  if (res) {
    for (const it of res.slice(0, 4)) {
      const t = w.resources.typeById.get(it.type);
      const num = it.value == null ? "" : Math.abs(it.value) < 1e6 ? int(it.value) : compact(it.value);
      const val = num ? ` · ${num}${t.unit ? " " + esc(t.unit) : ""}` : "";
      const kind = it.name && it.name !== t.name ? ` <span class="muted">· ${esc(t.name)}${val}</span>` : `<span class="muted">${val}</span>`;
      lines.push(`<span style="color:${esc(t.color || "#efe4c6")}">${glyph(t, 13)}</span> ${esc(it.name || t.name)}${kind}`);
    }
    if (res.length > 4) lines.push(`<span class="muted">+${res.length - 4} more</span>`);
  }
  if (city) lines.push(`<span class="muted">Click to open Campus View</span>`);
  else if (o >= 0) lines.push(`<span class="muted">Click to open ${esc(raw.states[o].name)}</span>`);
  show(mx, my, lines.join("<br>"));
}

export function showHtmlTooltip(mx, my, content) {
  if (content == null || content === "") return hideTooltip();
  const html = typeof content === "string" ? content : esc(content.text ?? "");
  show(mx, my, html);
}

export function showCityTooltip(mx, my, city) {
  show(mx, my, `<b>${esc(city.full)}</b><br><span class="muted">${esc(city.metro_station || "")}${city.bike_frue_min != null ? ` · 🚲 ${city.bike_frue_min} min from Frue Plads` : ""}<br>Click to open Campus View</span>`);
}

function show(mx, my, html) {
  const t = el();
  t.innerHTML = html;
  t.hidden = false;
  const r = t.getBoundingClientRect();
  t.style.left = Math.max(4, Math.min(window.innerWidth - r.width - 8, mx + 16)) + "px";
  t.style.top = Math.max(4, Math.min(window.innerHeight - r.height - 8, my + 16)) + "px";
}

export function hideTooltip() {
  el().hidden = true;
}

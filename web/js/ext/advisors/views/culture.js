// Campuses & Baths advisor ("Keeper of Campuses"):
// 33 KU & Copenhagen Wonders (10 KU Buildings, 6 NNF Centres, 8 Landmarks/Museums, 6 Parks & Gardens, 3 Harbour Baths)
// + Copenhagen Cloudburst & Baltic Storm Surge history (2011–2024).
import { esc, fin, el as mk } from "../core/util.js";
import { int, money, count3 } from "../core/fmt.js";
import { barList, shareBar } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, mapPicker, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { frameBox, focusPoint } from "../core/frame.js";

const KIND = {
  university: { label: "KU Buildings", color: "#c94a38" },
  nnf_center: { label: "NNF Centres", color: "#4a86d6" },
  natural: { label: "Parks & Gardens", color: "#6aa84f" },
  harbour_bath: { label: "Harbour Baths", color: "#2fa4b8" },
  landmark: { label: "Landmarks", color: "#e0b54c" },
};
const kindGroup = (k) => (k === "coastal" || k === "recreation" ? "natural" : k);
const RULE_TITLE = {
  ku_campus: "KU Flagship Campus Buildings (1479–2017)",
  nnf_center: "NNF & Flagship Research Centres",
  landmark: "KU Museums, Libraries & Copenhagen Landmarks",
  park_bath: "Botanical Gardens, Parks & Harbour Baths",
};
const DIS_COLOR = { hurricane: "#4f9ad6", flood: "#2fa4b8", fire: "#e8774a", severe_storm: "#9a7bc9", winter: "#c9dcef", other: "#e0b54c" };

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const disastersP = app.loadData("disasters").catch(() => null);
  const won = await app.loadData("wonders");
  const { states: stLevel } = data.levels;
  const hasL = (id) => app.lensById?.has(id);

  const wonders = (won?.wonders || []).map((w) => ({ ...w, key: w.id }));
  const byKind = (k) => wonders.filter((w) => kindGroup(w.kind) === k).length;
  const tileEl = mk("div");
  el.appendChild(tileEl);
  const drawTiles = (dis) => {
    tileEl.innerHTML = tiles([
      { label: "KU & CPH Wonders", value: int(wonders.length), sub: `${byKind("university")} KU bldgs · ${byKind("nnf_center")} NNF · ${byKind("natural")} parks · ${byKind("harbour_bath")} baths`, color: "#e0b54c" },
      { label: "Park & Bath visits", value: count3(won?.national?.park_visits || 21e6), sub: "Botanical, Fælledparken & baths", color: "#6aa84f" },
      dis?.noaa?.national
        ? { label: "Cloudbursts / Surges", value: int(dis.noaa.national.events), sub: `${dis.noaa.years?.join("–") || ""} · ${money(dis.noaa.national.cost_usd)}`, color: "#4f9ad6" }
        : { label: "KU Main Campuses", value: "4", sub: "City (1479) · North · FRB · South" },
    ]);
  };
  drawTiles(null);

  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const picker = mapPicker(ctx, mapRow, {
    value: "terrain",
    options: [
      { value: "terrain", label: "Terrain", lens: () => null },
      ...(hasL("ku_campus") ? [{ value: "ku_campus", label: "KU Campuses", lens: () => "ku_campus" }] : []),
      ...(hasL("harbour_bath") ? [{ value: "harbour_bath", label: "Harbour Baths", lens: () => "harbour_bath" }] : []),
      ...(hasL("tree_canopy") ? [{ value: "tree_canopy", label: "Tree Canopy", lens: () => "tree_canopy" }] : []),
      ...(hasL("disasters") ? [{ value: "dis", label: "Cloudbursts", lens: () => "disasters" }] : []),
    ],
  });

  // --- Wonders Directory ---
  let wonderBars = [];
  const bubbles = ctx.bubbles("wonders", {
    rMax: 9, minR: 9, alpha: 0.32,
    tip: (b) => `<b>${esc(b.it.name)}</b><br>${esc(KIND[kindGroup(b.it.kind)]?.label || b.it.kind)} · ${esc(metricText(b.it))}`,
    onHover: (b) => { for (const w of wonderBars) w.setHot(b ? b.key : null); },
    onClick: (b) => flyTo(b.it),
  });

  if (won && wonders.length) {
    const wBody = section(el, {
      title: "KU Buildings, NNF Centres, Gardens & Baths",
      kicker: "33 street-level Copenhagen & KU sites",
      note: "Filter by category, hover to pinpoint on the map, or click any landmark to fly straight down to street level.",
    });
    let kind = "all";
    segmented(wBody, {
      label: "Kind", value: kind,
      options: [{ value: "all", label: "All" }, ...Object.entries(KIND).filter(([k]) => byKind(k)).map(([k, v]) => ({ value: k, label: v.label }))],
      onChange: (v) => { kind = v; drawWonders(); },
    });
    const wHost = mk("div");
    wBody.appendChild(wHost);
    function drawWonders() {
      wHost.innerHTML = "";
      wonderBars = [];
      const vis = wonders.filter((w) => kind === "all" || kindGroup(w.kind) === kind);
      for (const rule of won.rules || []) {
        const list = vis.filter((w) => w.rule === rule.id);
        if (!list.length) continue;
        wHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${esc(RULE_TITLE[rule.id] || rule.id)}</h4><p class="adv-note adv-rule">${esc(rule.text)}</p>`);
        const host = mk("div");
        wHost.appendChild(host);
        const val = (w) => (w.kind === "university" ? w.metrics?.rd_usd : w.kind === "nnf_center" ? w.metrics?.grant_dkk : w.metrics?.visits || null);
        wonderBars.push(barList(host, {
          rank: false, compact: true, ariaLabel: RULE_TITLE[rule.id] || rule.id,
          rows: list.map((w) => ({ key: w.key, label: w.short || w.name, full: w.listed_as || w.name, sub: w.state, value: val(w), text: metricText(w), color: KIND[kindGroup(w.kind)]?.color })),
          onHover: (r) => {
            const w = r ? wonders.find((x) => x.key === r.key) : null;
            link.hover(w ? { cells: new Set(w.cells && w.cells.length ? w.cells : w.cell != null ? [w.cell] : []), label: w.short || w.name } : null);
            bubbles.setHot(w ? w.key : null);
          },
          onClick: (r) => flyTo(wonders.find((x) => x.key === r.key)),
        }));
      }
      bubbles.set(vis.filter((w) => fin(w.x) && fin(w.y)).map((w) => ({ key: w.key, x: w.x, y: w.y, value: 1, color: KIND[kindGroup(w.kind)]?.color || "#ccc", it: w })), { vMax: 1 });
    }
    drawWonders();
  }

  // --- Harbour Baths spotlight ---
  const baths = won?.harbour_baths || [];
  if (baths.length) {
    const bBody = section(el, {
      title: "Copenhagen Harbour Baths",
      kicker: "Swim straight after KU lectures · 18 official zones",
      note: "Thanks to BIOFOS Lynetten wastewater upgrades, Copenhagen's harbour water is clean enough to swim in every day — Islands Brygge Harbour Bath is a 6-minute walk from South Campus (KUA)!",
    });
    const grid = mk("div", "adv-facts");
    grid.style.gridTemplateColumns = "1fr";
    bBody.appendChild(grid);
    grid.innerHTML = baths.map((b, i) => `
      <button type="button" class="adv-fact-card" data-bt="${i}">
        <span class="adv-fact-top"><span class="adv-fact-tag" style="color:${KIND.harbour_bath.color}">🏊 Harbour Bath</span><span class="adv-fact-src">${count3(b.visits)} dips/yr</span></span>
        <span class="adv-fact-title">${esc(b.name)}</span>
        <span class="adv-fact-detail">${esc(b.detail)}</span>
      </button>
    `).join("");
    grid.addEventListener("click", (e) => {
      const b = e.target.closest("[data-bt]");
      if (b) flyTo(baths[+b.dataset.bt]);
    });
  }

  // --- Cloudbursts & Storm Surges ---
  const dSec = section(el, { title: "Cloudbursts & Baltic Storm Surges", kicker: "DMI · Københavns Kommune (2011–2024)" });
  dSec.innerHTML = `<p class="adv-loading">Loading climate history…</p>`;
  const srcEl = mk("div");
  el.appendChild(srcEl);
  srcEl.innerHTML = sourcesHtml(data, ["ku_sites", "cph_gis"], [
    "KU campus buildings, NNF centres & Copenhagen parks/harbour baths come from University of Copenhagen, NNF & KBHKort WFS.",
    "Cloudburst & Baltic storm surge events reflect DMI & Københavns Kommune Cloudburst Management Plan records (led by July 2, 2011 150 mm).",
  ]);

  disastersP.then((dis) => {
    if (!el.isConnected) return;
    drawTiles(dis);
    if (!dis) { dSec.innerHTML = `<p class="adv-empty">disasters.json not built.</p>`; return; }
    dSec.innerHTML = "";
    const fema = dis.fema || {}, noaa = dis.noaa || {};
    dSec.insertAdjacentHTML("beforeend", `<p class="adv-callout adv-caveat">${esc(fema.rule || "")}</p>`);
    const types = fema.types || [];
    const nat = {};
    for (const s of Object.values(fema.states || {})) for (const [k, v] of Object.entries(s.by_type || {})) nat[k] = (nat[k] || 0) + (v || 0);
    shareBar(dSec, {
      parts: types.map((t) => ({ key: t.id, label: t.name, value: nat[t.id] || 0, color: DIS_COLOR[t.id] || "#999", text: int(nat[t.id] || 0) })),
      onClick: () => hasL("disasters") && picker.set("dis"),
    });
    const worst = noaa.national?.costliest || [];
    if (worst.length) {
      dSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Historic Copenhagen climate events</h4><ol class="adv-olist">${worst.map((e) => `<li><b>${esc(e.name)}</b> <span class="sub">${esc(e.begin)} · ${money(e.cost_usd)}</span></li>`).join("")}</ol>`);
    }
  });

  function flyTo(w) {
    if (!w) return;
    if (w.cells && w.cells.length > 3) {
      const b = app.highlightBounds({ cells: new Set(w.cells) });
      if (b) return frameBox(app, b, { pad: 60 });
    }
    focusPoint(app, w.x, w.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.5)));
  }

  return {
    onMapHover(h) {
      if (h.item?.kind === "wonder") for (const w of wonderBars) w.setHot(h.item.data?.id ?? null);
    },
    onMapClick(ev) {
      if (ev.item?.kind !== "wonder") return false;
      flyTo(wonders.find((w) => w.id === ev.item.data?.id));
      return true;
    },
  };
}

function metricText(w) {
  const m = w.metrics || {};
  if (w.kind === "university") return fin(m.rd_usd) ? `${money(m.rd_usd)}` : `est. ${m.year || ""}`;
  if (w.kind === "nnf_center") return fin(m.grant_dkk) ? `${money(m.grant_dkk)} grant` : "NNF centre";
  if (w.kind === "harbour_bath") return fin(m.visits) ? `${count3(m.visits)} dips/yr` : "harbour bath";
  if (kindGroup(w.kind) === "natural") return fin(m.visits) ? `${count3(m.visits)} visits` : "park";
  return m.designated ? `since ${m.designated}` : "landmark";
}

// People advisor: population, growth, density, age and immigration.
import { esc, fin, colorScale, robustDomain, RAMPS } from "../core/util.js";
import { pct, int, signedPct, count3, fmtShort, fmtValue } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, mapPicker, frameBtn, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { growthLens } from "../core/lenses.js";

const METRO_MIN = 1000;

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { states, metros, counties } = data.levels;
  const yrs = n.growth_years || [];

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "KU Students", value: count3(n.population), sub: `${count3(n.employed)} FTE staff · om.ku.dk` },
    { label: "CPH + FRB Residents", value: count3(n.total_population || 773000), sub: "11 urban districts" },
    { label: "KU Hubs", value: int(metros.rows.length), sub: counties ? `${int(counties.rows.length)} neighbourhoods` : "" },
  ]));

  const mapRow = document.createElement("div");
  mapRow.className = "adv-sec adv-mapsec";
  el.appendChild(mapRow);
  const lensOpt = (value, label, id) => ({ value, label, lens: () => id });
  const picker = mapPicker(ctx, mapRow, {
    value: counties ? "bike_to_ku" : "terrain",
    options: [
      ...(counties ? [lensOpt("bike_to_ku", "Bike to KU", "bike_to_ku"), lensOpt("density", "Density", "density"), lensOpt("no_edu", "No higher edu", "no_edu"), lensOpt("non_west", "Non-Western", "non_west")] : []),
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  if (counties) {
    const bikeRows = counties.rows.filter((r) => fin(r.v.bike_to_ku));
    const closest = topBy(bikeRows, (r) => r.v.bike_to_ku, { n: 8, asc: true });
    const furthest = topBy(bikeRows, (r) => r.v.bike_to_ku, { n: 8 });
    const gBody = section(el, { title: "Cycling reach to KU campuses", note: `Cycling time (min at 15 km/h) from each Copenhagen neighbourhood to the nearest of KU's 4 main campuses.` });
    const maxB = Math.max(...furthest.map((x) => x.v), 25);
    const mk = (list, tone) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: `${x.r.sub} · ${count3(x.r.v.population)}`, value: x.v, text: `${x.v.toFixed(1)} min`, tone, row: x.r }));
    const opts = {
      max: maxB,
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r.row]) : null),
      onClick: (r) => counties.focus(r.row),
    };
    gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Closest neighbourhoods to KU (≤ 5 min bike!)</h4>`);
    barList(gBody, { ...opts, rows: mk(closest, "good"), ariaLabel: "Closest neighbourhoods to KU" });
    gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Outer Copenhagen neighbourhoods</h4>`);
    barList(gBody, { ...opts, rows: mk(furthest, "bad"), ariaLabel: "Outer neighbourhoods" });
  }

  if (!counties) return {};

  const dBody = section(el, { title: "Urban density across Copenhagen", note: "Copenhagen & Frederiksberg neighbourhoods by residents per km² (log scale). Hover a bar to highlight matching kvarterer." });
  const dCtl = document.createElement("div");
  dCtl.className = "adv-row";
  dBody.appendChild(dCtl);
  let weighted = false, pinnedBin = null;
  segmented(dCtl, { label: "Count", value: "counties", options: [{ value: "counties", label: "Neighbourhoods" }, { value: "people", label: "People" }], onChange: (v) => { weighted = v === "people"; drawHist(); } });
  const dLens = document.createElement("button");
  dLens.type = "button"; dLens.className = "adv-mini"; dLens.textContent = "Colour the map by density";
  dLens.addEventListener("click", () => picker.set("density"));
  dCtl.appendChild(dLens);
  const histHost = document.createElement("div");
  dBody.appendChild(histHost);
  const binInfo = document.createElement("div");
  binInfo.className = "adv-brushinfo";
  dBody.appendChild(binInfo);
  let hist = null;
  const cphDensity = counties.rows.reduce((a, r) => a + (r.v.population || 0), 0) / Math.max(1, counties.rows.reduce((a, r) => a + (r.v.land_km2 || 0), 0));
  const cByKey = counties.byKey;
  const densRamp = RAMPS.heat;
  function drawHist() {
    histHost.innerHTML = "";
    const vals = counties.rows.map((r) => ({ key: r.key, v: r.v.density, w: r.v.population }));
    hist = histogram(histHost, {
      values: vals, log: true, bins: 18, domain: [1500, 30000], weighted, height: 130,
      fmt: (v) => fmtShort("float", v), unitLabel: "neighbourhoods", weightFmt: (w) => `${count3(w)} people`,
      label: "Histogram of neighbourhood density",
      colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: densRamp })(t),
      markers: [{ v: cphDensity, label: "CPH+FRB avg" }],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => cByKey.get(k)), { dim: true }) : null),
      onClick: (bin) => {
        pinnedBin = pinnedBin === bin.i ? null : bin.i;
        const rows = pinnedBin != null ? bin.keys.map((k) => cByKey.get(k)) : [];
        link.base(rows.length ? rowsHighlight(counties, rows, { dim: true }) : null, { frame: rows.length > 1 });
        binInfo.innerHTML = rows.length ? `<b>${int(rows.length)}</b> neighbourhoods · ${count3(rows.reduce((a, r) => a + (r.v.population || 0), 0))} residents ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
      },
    });
  }
  binInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { pinnedBin = null; link.base(null); binInfo.innerHTML = ""; } });
  drawHist();

  const aBody = section(el, { title: "Distance to KU vs education", note: "Each dot is a Copenhagen neighbourhood: cycling minutes to nearest KU campus across, share without post-secondary qualification up (KBHKort SOK), colour = density." });
  const dDom = robustDomain(counties.rows.map((r) => r.v.density), 0.02, true) || [3000, 22000];
  const dColor = colorScale({ type: "seq", domain: dDom, log: true, ramp: RAMPS.heat });
  const big = topBy(counties.rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key);
  const scatter = createScatter(aBody, {
    height: 280,
    points: counties.rows.filter((r) => fin(r.v.bike_to_ku) && fin(r.v.no_edu)).map((r) => ({ key: r.key, x: r.v.bike_to_ku, y: r.v.no_edu, s: r.v.population, c: r.v.density, label: r.name, sub: r.sub, row: r })),
    x: { label: "Bike to nearest KU campus (min)", fmt: (v) => `${v.toFixed(0)}m` },
    y: { label: "No post-secondary edu", fmt: (v) => fmtShort("pct", v) },
    size: { label: "Residents", fmt: count3, max: 14, min: 1.8 },
    color: (c) => dColor(c), colorLabel: "Density", colorFmt: (v) => `${fmtValue("float", v)} /km²`,
    labels: big,
    onHover: (p) => link.hover(p ? rowsHighlight(counties, [p.row]) : null),
    onClick: (p) => counties.focus(p.row),
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: dDom, log: true, fmt: (v) => fmtShort("float", v), label: "People per km²" }));

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["cph_gis", "ku_official"], [
    "Sub-district education, workforce & origin indicators come live from Københavns Kommune SOK rode WFS (396 roder).",
    "KU enrolled students (36,758) & staff FTE (10,738) come live from om.ku.dk/tal-og-fakta/ (2025).",
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      hist?.setHot(r ? hist.binOf(r.v.density)?.i ?? null : null);
    },
    onEscape() {
      if (pinnedBin != null) { pinnedBin = null; link.base(null); binInfo.innerHTML = ""; return true; }
      return false;
    },
  };
}

function medianOf(rows, k) {
  const s = rows.map((r) => r.v[k]).filter(fin).sort((a, b) => a - b);
  return s.length ? s[Math.floor(s.length / 2)] : null;
}

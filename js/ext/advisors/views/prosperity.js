// Student Housing & Living Space advisor ("Housing Steward"):
// Live KBHKort rode GIS across 68 Copenhagen & Frederiksberg neighbourhoods:
// <60 m² student flat belts, living space (m²/person), low-income/SU quarters & apartment prices (kr./m²)!
import { esc, fin, colorScale, RAMPS } from "../core/util.js";
import { money, dollars, pct, int, count3, fmtShort } from "../core/fmt.js";
import { histogram, rampLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, lensButton, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { counties } = data.levels;

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "CPH Disposable Inc.", value: dollars(n.median_income), sub: "per person / yr (DST)" },
    { label: "CPH Flat Price", value: money(n.home_value), sub: "avg owner-occupied flat" },
    { label: "KU Rent Cost (2025)", value: "1.43B kr.", sub: "om.ku.dk campus buildings" },
  ]));

  if (!counties) return {};

  const aBody = section(el, {
    title: "Student flat belts (<60 m²) vs living space",
    note: "Each dot is a Copenhagen or Frederiksberg neighbourhood: mean living space (m²/person) across, share of compact <60 m² flats up (KBHKort WFS), colour = low-income / SU student share.",
  });
  const aCtl = document.createElement("div");
  aCtl.className = "adv-row";
  aBody.appendChild(aCtl);
  for (const [id, label] of [["small_flats", "Flats <60 m² lens"], ["sqm_per_person", "m² / person lens"], ["low_income", "Student / low-income lens"]]) {
    const b = lensButton(app, id, label);
    if (b) aCtl.appendChild(b);
  }

  const rows = counties.rows.filter((r) => fin(r.v.sqm_per_person) && fin(r.v.small_flats));
  const liColor = colorScale({ type: "seq", domain: [0.06, 0.28], ramp: RAMPS.heat });
  const scatter = createScatter(aBody, {
    height: 290,
    points: rows.map((r) => ({ key: r.key, x: r.v.sqm_per_person, y: r.v.small_flats, s: r.v.population, c: r.v.low_income ?? 0.14, label: r.name, sub: r.sub, row: r })),
    x: { label: "Mean living space (m² / person)", fmt: (v) => `${v.toFixed(0)} m²` },
    y: { label: "Flats under 60 m²", fmt: (v) => fmtShort("pct", v) },
    size: { label: "Residents", fmt: count3, max: 13, min: 2 },
    color: (c) => liColor(c), colorLabel: "Low-income / student %", colorFmt: (v) => pct(v),
    labels: topBy(rows, (r) => r.v.small_flats, { n: 6 }).map((x) => x.r.key),
    onHover: (p) => { link.hover(p ? rowsHighlight(counties, [p.row]) : null); tbl.setHot(p ? p.key : null, false); },
    onClick: (p) => counties.focus(p.row),
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: [0.06, 0.28], fmt: (v) => fmtShort("pct", v), label: "Low-income / student household share" }));

  const hBody = section(el, { title: "Compact flat share (<60 m²) by neighbourhood", note: "Highlights Nørrebro, Vesterbro, Nordvest & Amager student housing belts surrounding KU." });
  const hist = histogram(hBody, {
    values: rows.map((r) => ({ key: r.key, v: r.v.small_flats })), bins: 18, domain: [0, 0.65], height: 112,
    fmt: (v) => fmtShort("pct", v), unitLabel: "neighbourhoods", label: "Histogram of <60 m² flat share",
    colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: RAMPS.seq })(t),
    onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => counties.byKey.get(k)), { dim: true }) : null),
  });
  const tbl = createTable(hBody, {
    caption: "Copenhagen housing & student flats", rank: true, maxHeight: 260, search: "Search Nørrebro, Frederiksberg, Amager…",
    rows,
    columns: [
      { key: "name", label: "Neighbourhood", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
      { key: "small_flats", label: "<60 m² %", value: (r) => r.v.small_flats, text: (r) => pct(r.v.small_flats), bar: { max: 0.65, color: "rgba(74,134,214,.38)" } },
      { key: "sqm_per_person", label: "m²/pers", value: (r) => r.v.sqm_per_person, text: (r) => `${r.v.sqm_per_person.toFixed(1)}` },
      { key: "home_value", label: "kr./m²", value: (r) => r.v.home_value, text: (r) => money(r.v.home_value) },
    ],
    sort: { key: "small_flats", dir: "desc" },
    onHover: (r) => { link.hover(r ? rowsHighlight(counties, [r]) : null); scatter.setHot(r ? r.key : null); },
    onClick: (r) => counties.focus(r),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["cph_gis", "ku_official"], [
    "Residential floor space per person, <60 m² apartment shares & low-income shares come live from Københavns Kommune SOK rode GIS (396 roder).",
    "Copenhagen & Frederiksberg income baselines come from Statistics Denmark (INDKP101 / EJDFOE1).",
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      tbl.setHot(r ? r.key : null, false);
      hist.setHot(r ? hist.binOf(r.v.small_flats)?.i ?? null : null);
    },
  };
}

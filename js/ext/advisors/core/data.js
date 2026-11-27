// The advisors' data model: three "levels" (states, metros, counties) of rows with typed fields, plus the links
// between rows and the hex map (row → highlight, cell → row). Built once from app.data (counties.json optional).
//
//   level = {id, label, noun, rows: [row], fields: [field], field(key), value(row, key),
//            highlight(rows, opts) → app.state.highlight, rowAtCell(cell) → row | null, focus(row), byKey: Map}
//   row   = {key, name, sub, level, ref, v: {fieldKey: value}}
//   field = {key, label, format, unit, higher_is, source, description, lens?, group, derived?}
import { fin, ratio } from "./util.js";
import { frameBox } from "./frame.js";

const COUNTY_LENS = {
  density: "density", bike_to_ku: "bike_to_ku", metro_walk: "metro_walk", harbour_bath: "harbour_bath",
  ku_research: "ku_research", nnf_funding: "nnf_funding", sqm_per_person: "sqm_per_person",
  small_flats: "small_flats", low_income: "low_income", no_edu: "no_edu",
  income: "income", home_value: "home", tree_canopy: "tree_canopy", elevation: "elevation", disasters: "disasters",
};
const ROLLUP = [
  "density", "bike_to_ku", "metro_walk", "harbour_bath", "sqm_per_person",
  "small_flats", "low_income", "no_edu", "tree_canopy", "elevation",
];
const APPROX = new Set(["bike_to_ku", "metro_walk", "sqm_per_person", "elevation"]);
// County counts summed to states and metros, with their share recomputed from the implied denominators
// (count ÷ share = the county's base population), so the area's share is exact, not a mean of county shares.
const SUMS = [["veterans", "veterans_pct"], ["armed_forces", "armed_forces_pct"]];
const LAND_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"];
export const LAND_LABEL = {
  forest: "Forest", crop: "Cropland", pasture: "Pasture & hay", grass: "Grassland", shrub: "Scrub & desert", wetland: "Wetland", developed: "Built-up",
};
export const LAND_COLOR = {
  forest: "#3f7a3a", crop: "#d2c457", pasture: "#93b852", grass: "#b9b06a", shrub: "#c9a874", wetland: "#4f9a86", developed: "#9a8f9e",
};
export { LAND_KEYS };

export function buildData(app) {
  const { cities = [], states = [], nation = {}, counties, resources, sources = [] } = app.data;
  const w = app.w;
  const grid = w.grid;
  const owner = w.raw.owner;
  const countyOf = w.raw.county || [];
  const n = grid.size;

  // --- cell indexes ---------------------------------------------------------------------------------------------
  const stateCells = new Map();
  const countyCells = new Map();
  for (let i = 0; i < n; i++) {
    const o = owner[i];
    if (!(o >= 0)) continue;
    if (!stateCells.has(o)) stateCells.set(o, []);
    stateCells.get(o).push(i);
    const c = countyOf[i];
    if (c >= 0) {
      if (!countyCells.has(c)) countyCells.set(c, []);
      countyCells.get(c).push(i);
    }
  }
  // cell → metro: footprints, smaller metros first so a bigger metro's majority wins; then every city's own cell.
  const cellMetro = new Map();
  for (let k = cities.length - 1; k >= 0; k--) for (const cell of cities[k].footprint || []) cellMetro.set(cell, cities[k]);
  for (const c of cities) if (c.cell != null) cellMetro.set(c.cell, c);

  const srcTitle = new Map(sources.map((s) => [s.id, s]));
  const nat = nation.nation || {};
  const vintage = nation.vintage || "University of Copenhagen 2025 (om.ku.dk)";
  const countyVintage = counties?.vintage || "KBHKort GIS WFS (2024–2026)";

  // --- fields ---------------------------------------------------------------------------------------------------
  const F = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "University", derived: !!o.derived });
  const econFields = (src) => [
    F("population", "Community / Res.", "int", { unit: "people", source: src, group: "People", description: `Campus community (students + PhDs + staff) or district residents (${vintage}).`, lens: "density" }),
    F("growth", "Growth", "signed", { unit: "annual change", higher_is: "neutral", source: "ku_official", group: "People", description: `Annual change ${(nat.growth_years || []).join("–")} (om.ku.dk).` }),
    F("gdp", "Budget / Turnover", "money", { unit: "kr. per year", source: "ku_official", description: `${nation.gdp_vintage || "KU 2025 Accounts"}: annual budget & grants in DKK (kr.).` }),
    F("gdp_pc", "Budget / person", "usd", { unit: "kr. per person", higher_is: "good", source: "ku_official", description: "Annual budget ÷ campus community." }),
    F("median_income", "Disposable income", "usd", { unit: "kr./yr", higher_is: "good", source: src, group: "Housing", description: `Estimated municipal disposable income in kr. (DST Copenhagen / Frederiksberg).`, lens: "income" }),
    F("home_value", "Flat price / home", "usd", { unit: "kr.", source: "ku_official", group: "Housing", description: `Copenhagen / Frederiksberg housing price context (kr.).`, lens: "home" }),
    F("affordability", "Home ÷ income", "ratio", { unit: "years of income", higher_is: "bad", group: "Housing", description: "Home value ÷ annual disposable income.", derived: true }),
    F("unemployment", "Unemployment", "pct", { unit: "rate", higher_is: "bad", source: "ku_official", description: `Local labour market context.` }),
    F("employed", "Staff / FTE", "int", { unit: "FTE staff", source: src, description: `Academic (VIP/DVIP) & technical/admin (TAP) staff FTE.` }),
    ...(nation.yields || []).filter((y) => y.unit !== "usd" && y.unit !== "DKK").map((y) => F(`y_${y.key}`, `${y.label}`, "int", { unit: y.unit || "count", source: src, group: "Yields", description: y.description })),
  ];
  const rollupFields = () => counties ? [...ROLLUP.map((k) => {
    const f = counties.fields.find((x) => x.key === k);
    if (!f) return null;
    const approx = APPROX.has(k);
    return F(k, f.label + (approx ? " ≈" : ""), f.format, {
      unit: f.unit, higher_is: f.higher_is, source: f.source || "acs_5yr", group: groupOf(k), lens: COUNTY_LENS[k],
      description: k === "density" ? `Residents ÷ land area, summed over member counties (${countyVintage}).`
        : `${f.description} Rolled up from counties as a population-weighted mean${approx ? " (an approximation: not the area's own figure)" : ""}${f.source === "acs_5yr" || !f.source ? ` (${countyVintage})` : ""}.`,
      derived: true,
    });
  }), ...SUMS.flatMap(([n, p]) => {
    const fn = counties.fields.find((x) => x.key === n), fp = counties.fields.find((x) => x.key === p);
    if (!fn || !fp) return [];
    return [
      F(n, fn.label, fn.format, { unit: fn.unit, source: fn.source, group: groupOf(n), description: `${fn.description} Summed over member counties (${countyVintage}).`, derived: true }),
      F(p, fp.label, fp.format, { unit: fp.unit, source: fp.source, group: groupOf(p), lens: COUNTY_LENS[p], description: `${fp.description} Summed counts over member counties ÷ their summed base populations (${countyVintage}).`, derived: true }),
    ];
  })].filter(Boolean) : [];

  // --- roll-ups from counties -------------------------------------------------------------------------------------
  const roll = { states: new Map(), metros: new Map() };
  const cRows = [];
  if (counties) {
    const col = Object.fromEntries(counties.columns.map((k, j) => [k, j]));
    counties.rows.forEach((r, i) => cRows.push({ r, i }));
    const add = (map, key, r) => {
      if (key == null) return;
      let a = map.get(key);
      if (!a) map.set(key, (a = { pop: 0, land: 0, s: {}, wt: {}, n: {}, d: {}, dn: {}, dp: {}, zp: {} }));
      const pop = r[col.population];
      if (fin(pop)) a.pop += pop;
      if (fin(r[col.land_km2])) a.land += r[col.land_km2];
      for (const k of ROLLUP) {
        if (k === "density") continue;
        const v = r[col[k]];
        if (fin(v) && fin(pop) && pop > 0) {
          a.s[k] = (a.s[k] || 0) + v * pop;
          a.wt[k] = (a.wt[k] || 0) + pop;
        }
      }
      for (const [n, p] of SUMS) {
        if (col[n] == null) continue;
        const c = r[col[n]], s = col[p] != null ? r[col[p]] : null;
        if (!fin(c)) continue;
        a.n[n] = (a.n[n] || 0) + c;
        // A county with a zero count (share 0) has no implied base: it is estimated from its population at the
        // base-to-population ratio of the other counties (if every county is zero the share stays null, not 0).
        if (fin(s) && s > 0) {
          a.d[n] = (a.d[n] || 0) + c / s;
          a.dn[n] = (a.dn[n] || 0) + c;
          if (fin(pop)) a.dp[n] = (a.dp[n] || 0) + pop;
        } else if (c === 0 && fin(pop)) a.zp[n] = (a.zp[n] || 0) + pop;
      }
    };
    for (const { r } of cRows) {
      add(roll.states, r[col.state], r);
      add(roll.metros, r[col.cbsa], r);
    }
  }
  const rolled = (map, key) => {
    const a = map.get(key);
    const out = {};
    if (!a) return out;
    out.density = a.land > 0 ? a.pop / a.land : null;
    out.land_km2 = a.land || null;
    for (const k of ROLLUP) if (k !== "density") out[k] = a.wt[k] ? a.s[k] / a.wt[k] : null;
    for (const [n, p] of SUMS) {
      out[n] = a.n[n] ?? null;
      const zeroBase = a.zp[n] && a.dp[n] ? (a.zp[n] * a.d[n]) / a.dp[n] : 0;
      out[p] = a.d[n] > 0 ? a.dn[n] / (a.d[n] + zeroBase) : null;
    }
    return out;
  };

  const econValues = (o) => ({
    population: o.population ?? null,
    growth: o.growth ?? null,
    gdp: o.gdp ?? o.yields?.gold ?? null,
    gdp_pc: ratio(o.gdp ?? o.yields?.gold, o.population),
    median_income: o.median_income ?? null,
    median_rent: o.median_rent ?? null,
    home_value: o.home_value ?? null,
    affordability: ratio(o.home_value, o.median_income),
    rent_burden: o.rent_burden ?? null,
    unemployment: o.unemployment ?? null,
    employed: o.employed ?? null,
    ...Object.fromEntries((nation.yields || []).filter((y) => y.unit !== "usd").map((y) => [`y_${y.key}`, o.yields?.[y.key] ?? null])),
  });

  // --- resources by place ---------------------------------------------------------------------------------------
  const items = resources?.items || [];
  const typeById = new Map((resources?.types || []).map((t) => [t.id, t]));
  const mwByMetro = new Map();
  items.forEach((it) => {
    if (typeById.get(it.type)?.unit !== "MW" || !fin(it.value) || !it.cbsa) return;
    mwByMetro.set(it.cbsa, (mwByMetro.get(it.cbsa) || 0) + it.value);
  });

  // --- states ---------------------------------------------------------------------------------------------------
  const stateRows = (Array.isArray(states) ? states : []).map((s, idx) => ({
    key: s.abbr, name: s.name, sub: s.abbr, level: "states", ref: idx,
    v: {
      name: s.name, abbr: s.abbr, ...econValues(s), ...rolled(roll.states, s.abbr),
      ...Object.fromEntries(LAND_KEYS.map((k) => [`land_${k}`, s.land?.[k] ?? null])),
      energy_mw: s.energy ? s.energy.total : null,
    },
  }));
  const landFields = LAND_KEYS.map((k) => F(`land_${k}`, LAND_LABEL[k], "pct", { unit: "share of land", source: "worldcover", group: "Land", description: `Share of land in ${LAND_LABEL[k].toLowerCase()} (ESA WorldCover 2021).`, lens: k === "forest" ? "forest" : k === "wetland" ? "wetland" : k === "developed" ? "developed" : null }));
  const energyField = F("energy_mw", "Mapped energy", "mw", { unit: "MW of mapped sites", source: "ku_sites", group: "Energy", description: "Capacity of mapped Copenhagen CHP, wind & cooling sites (HOFOR / Middelgrunden)." });
  const states_ = makeLevel({
    id: "states", label: "Districts", noun: "district",
    rows: stateRows,
    fields: [F("name", "District", "text", { group: "Name" }), ...econFields("cph_gis"), ...rollupFields(), F("land_km2", "Land area", "km2", { unit: "km²", source: "cph_gis", group: "Land", derived: true }), ...landFields, energyField],
    highlight: (rows) => ({ states: new Set(rows.map((r) => r.ref)) }),
    rowAtCell: (cell, byKey) => (owner[cell] >= 0 ? stateRows[owner[cell]] || null : null),
    focus: (row) => app.selectState(row.ref, { fly: true }),
    cellsOf: (row) => stateCells.get(row.ref) || [],
  });

  // --- metros (KU Campuses & Precincts!) ------------------------------------------------------------------------
  const metroRows = cities.map((c) => ({
    key: c.id, name: c.name, sub: (c.states || []).join("–"), level: "metros", ref: c,
    v: {
      name: c.name, states: (c.states || []).join("–"), kind: c.campus === "partner" ? "Partner" : c.campus === "city_life" ? "Quarter" : "KU Campus",
      ...econValues(c), ...rolled(roll.metros, c.id), energy_mw: mwByMetro.get(c.id) ?? 0,
    },
  }));
  const metroByCity = new Map(metroRows.map((r) => [r.ref, r]));
  const metros = makeLevel({
    id: "metros", label: "Campuses", noun: "campus",
    rows: metroRows,
    fields: [F("name", "Campus / Hub", "text", { group: "Name" }), F("states", "District", "text", { group: "Name" }), F("kind", "Type", "text", { group: "Name", description: "KU main campus, precinct or academic partner." }), ...econFields("ku_official"), ...rollupFields(), F("land_km2", "Land area", "km2", { unit: "km²", source: "cph_gis", group: "Land", derived: true }), energyField],
    highlight: (rows, o = {}) => {
      const cells = new Set();
      for (const r of rows) for (const c of r.ref.footprint || [r.ref.cell]) cells.add(c);
      return { cells, cities: rows.length <= (o.ringMax ?? 30) ? new Set(rows.map((r) => r.key)) : undefined };
    },
    rowAtCell: (cell) => { const c = cellMetro.get(cell); return c ? metroByCity.get(c) : null; },
    focus: (row) => app.selectCity(row.ref, { fly: true }),
    cellsOf: (row) => row.ref.footprint || [row.ref.cell],
  });

  // --- counties (68 Copenhagen Kvarterer + Frederiksberg!) ------------------------------------------------------
  let counties_ = null;
  if (counties) {
    const cols = counties.columns;
    const cityName = new Map(cities.map((c) => [c.id, c.name]));
    const countyRows = cRows.map(({ r, i }) => {
      const v = {};
      cols.forEach((k, j) => (v[k] = r[j]));
      v.metro = v.cbsa ? cityName.get(v.cbsa) || null : null;
      return { key: v.geoid, name: shortCounty(v.name), full: v.name, sub: v.state, level: "counties", ref: i, v };
    });
    const worldIdx = new Map((w.raw.counties || []).map((c, k) => [c.geoid, k]));
    for (const row of countyRows) row.ref = worldIdx.get(row.key) ?? row.ref;
    const rowByWorld = new Map(countyRows.map((r) => [r.ref, r]));
    const cellsOfRow = (r) => countyCells.get(r.ref) || (Number.isInteger(r.v.cell) ? [r.v.cell] : []);
    const fields = counties.fields.filter((f) => f.key !== "cbsa" && f.key !== "geoid" && f.key !== "cell").map((f) => ({
      ...F(f.key, f.key === "name" ? "Neighbourhood" : f.label, f.format, { unit: f.unit, higher_is: f.higher_is, source: f.source, description: f.description, lens: COUNTY_LENS[f.key], group: groupOf(f.key) }),
    }));
    fields.splice(2, 0, F("metro", "Nearest KU Hub", "text", { group: "Name", description: "Nearest KU campus or partner precinct." }));
    counties_ = makeLevel({
      id: "counties", label: "Neighbourhoods", noun: "neighbourhood",
      rows: countyRows, fields,
      highlight: (rows) => {
        const cells = new Set();
        for (const r of rows) for (const c of cellsOfRow(r)) cells.add(c);
        return { cells };
      },
      rowAtCell: (cell) => (countyOf[cell] >= 0 ? rowByWorld.get(countyOf[cell]) || null : null),
      focus: (row) => {
        let cells = cellsOfRow(row);
        // A county smaller than a hex owns no cell: frame its metro instead, or open its state.
        if (!cells.length && row.v.cbsa) cells = cities.find((c) => c.id === row.v.cbsa)?.footprint || [];
        if (!cells.length) return app.selectState(row.v.state, { fly: true });
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        for (const c of cells) {
          const x = grid.cx(c), y = grid.cy(c);
          x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
        }
        const R = grid.R * 5;
        frameBox(app, { x0: x0 - R, y0: y0 - R, x1: x1 + R, y1: y1 + R }, { pad: 24 });
      },
      cellsOf: (row) => cellsOfRow(row),
    });
  }

  const countiesOffMap = counties_ ? counties_.rows.filter((r) => !counties_.cellsOf(r).length).length : 0; // no hex, not even a stand-in
  return {
    app, nation, nat, vintage, countyVintage, countiesOffMap,
    levels: { states: states_, metros, counties: counties_ },
    stateCells, countyCells, cellMetro, metroByCity,
    items, typeById,
    source: (id) => srcTitle.get(id) || null,
  };
}

/** "Los Angeles County" → "Los Angeles Co.", "Orleans Parish" → "Orleans Par." (tables and chart labels). */
export function shortCounty(name) {
  return String(name || "").replace(/ County$/, " Co.").replace(/ Parish$/, " Par.");
}

function groupOf(k) {
  if (["population", "density", "median_age", "first_mother_age", "foreign_born", "growth"].includes(k)) return "People";
  if (["income", "home_value", "poverty", "tax_rate", "church_tax", "homeownership", "uninsured"].includes(k)) return "Prosperity";
  if (["bachelors", "phd_per_1k", "sci_works_per_1k", "broadband"].includes(k)) return "Knowledge";
  if (["crime_rate", "violent_crime", "bike_theft", "burglary_rate", "fraud_rate"].includes(k)) return "Crime & safety";
  if (["commute", "summer_houses", "library_visits", "voter_turnout"].includes(k)) return "Daily life";
  if (["green_kw_pc", "energy_mw"].includes(k)) return "Energy";
  if (["forest", "crop", "pasture", "developed", "land_km2"].includes(k)) return "Land";
  if (["name", "state", "metro"].includes(k)) return "Name";
  if (["faith", "faith_tradition"].includes(k)) return "Faith";
  if (["amenities", "mhlth", "loneliness", "life_exp"].includes(k)) return "Wellbeing";
  if (["disasters"].includes(k)) return "Hazards";
  if (["veterans", "veterans_pct", "armed_forces", "armed_forces_pct"].includes(k)) return "Military";
  return "Other";
}

function makeLevel(def) {
  const fieldByKey = new Map(def.fields.map((f) => [f.key, f]));
  const byKey = new Map(def.rows.map((r) => [r.key, r]));
  return {
    ...def,
    byKey,
    field: (k) => fieldByKey.get(k) || null,
    value: (row, k) => row.v[k] ?? null,
    numericFields: () => def.fields.filter((f) => f.format !== "text"),
    /** Add fields after the fact (optional files that load on demand); a key already present is skipped. */
    addFields(list) {
      for (const f of list) {
        if (fieldByKey.has(f.key)) continue;
        def.fields.push(f);
        fieldByKey.set(f.key, f);
      }
    },
  };
}

// --- fields from files that load on demand ------------------------------------------------------------------------
// extendData(data, names) loads the named files (military, districts, citizens) through app.loadData and adds their
// columns to the levels once per data model. Missing files (null) add nothing. Returns the loaded files by name.
const F4 = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "Other", derived: !!o.derived });

export async function extendData(data, names) {
  const app = data.app;
  const files = Object.fromEntries(await Promise.all(names.map(async (n) => [n, await app.loadData(n).catch(() => null)])));
  data.extended ??= new Set();
  for (const n of names) {
    if (data.extended.has(n) || !files[n]) continue;
    data.extended.add(n);
    try {
      if (n === "military") extendMilitary(data, files[n]);
      if (n === "districts") extendDistricts(data, files[n]);
      if (n === "citizens") extendCitizens(data, files[n]);
    } catch (err) {
      console.error(`advisors: could not add the ${n} columns`, err);
    }
  }
  return files;
}

function extendMilitary(data, mil) {
  const { states, metros } = data.levels;
  const v = mil.vintage || {};
  const instBy = (k) => {
    const m = new Map();
    for (const it of mil.installations || []) if (it[k]) m.set(it[k], (m.get(it[k]) || 0) + 1);
    return m;
  };
  const byState = instBy("state"), byMetro = instBy("cbsa");
  const src = { personnel: "ku_sites", spending: "ku_sites" };
  states.addFields([
    F4("mil_active", "Active Defence staff", "int", { unit: "people, by district", source: src.personnel, group: "History", description: `Copenhagen-stationed Defence HQ & Academy personnel (${v.personnel || "Forsvaret"}).` }),
    F4("mil_guard_reserve", "Home Guard", "int", { unit: "people", source: src.personnel, group: "History", description: `Copenhagen Home Guard & reservists.` }),
    F4("mil_civilian", "Civilian staff", "int", { unit: "people", source: src.personnel, group: "History", description: `Civilian Defence staff.` }),
    F4("def_spending", "Garrison budget", "money", { unit: "kr. per year", source: src.spending, group: "History", description: `Estimated Copenhagen garrison & academy spending (kr.).` }),
    F4("def_per_resident", "Defence kr. / resident", "usd", { unit: "kr. per resident", source: src.spending, group: "History", description: `Estimated garrison budget ÷ residents.` }),
    F4("def_pct_gdp", "Defence share", "pct", { unit: "share", source: src.spending, group: "History", description: `Estimated share of district output.` }),
    F4("installations", "Forts & academies", "int", { unit: "sites", source: "ku_sites", group: "History", description: `Historic fortifications & Defence Academies in the district.` }),
  ]);
  for (const r of states.rows) {
    const s = mil.states?.[r.key];
    const p = s?.personnel, sp = s?.spending;
    Object.assign(r.v, {
      mil_active: p?.active?.total ?? null, mil_guard_reserve: p?.guard_reserve?.total ?? null, mil_civilian: p?.civilian?.total ?? null,
      def_spending: sp?.total ?? null, def_per_resident: sp?.per_resident ?? null, def_pct_gdp: sp?.pct_gdp ?? null,
      installations: s ? byState.get(r.key) || 0 : null,
    });
  }
  metros.addFields([
    F4("encampment", "Citadel", "text", { source: "ku_sites", group: "History", description: `Historic fortification or academy near this hub.` }),
    F4("installations", "Forts & academies", "int", { unit: "sites", source: "ku_sites", group: "History", description: `Historic Defence sites near this campus.` }),
  ]);
  for (const r of metros.rows) {
    const c = mil.cities?.[r.key];
    r.v.encampment = c ? (c.tier === "fortress" ? "Citadel" : "Academy") + (c.naval ? " (naval)" : "") : null;
    r.v.installations = byMetro.get(r.key) || 0;
  }
}

function extendDistricts(data, d) {
  const { metros } = data.levels;
  const cat = new Map((d.catalog || []).map((c) => [c.id, c]));
  const vint = d.vintage || "KU 2025 Faculties";
  metros.addFields([
    F4("city_type", "Campus badge", "text", { source: "ku_official", group: "Districts", description: `The campus's leading academic specialisation (${vint}).` }),
    F4("districts", "Academic districts", "text", { source: "ku_official", group: "Districts", description: `Academic clusters at this campus. ${d.rule?.text || ""}` }),
    F4("n_districts", "Number of districts", "int", { source: "ku_official", group: "Districts", description: "How many academic clusters stand out here." }),
    F4("qcew_jobs", "Staff FTE", "int", { unit: "FTE staff", source: "ku_official", group: "Districts", description: `Academic & technical staff FTE at this campus.` }),
    F4("qcew_pay", "Avg staff pay", "usd", { unit: "kr. per year", source: "ku_official", group: "Districts", description: `Estimated average annual staff salary (kr.).` }),
    F4("top_industry", "Top academic field", "text", { source: "ku_official", group: "Districts", description: "Academic sector with highest location quotient vs KU overall." }),
    F4("top_lq", "Its location quotient", "lq", { unit: "× KU share", source: "ku_official", group: "Districts", description: "Location quotient of the leading discipline relative to KU overall." }),
  ]);
  for (const r of metros.rows) {
    const c = d.cities?.[r.key];
    const top = c?.top?.[0];
    Object.assign(r.v, {
      city_type: c?.badge?.label ?? null,
      districts: c ? (c.districts || []).map((x) => cat.get(x.id)?.name || x.id).join(", ") || null : null,
      n_districts: c ? (c.districts || []).length : null,
      qcew_jobs: c?.emp ?? null, qcew_pay: c?.avg_pay ?? null,
      top_industry: top ? `${d.industries?.[top.naics]?.title || top.naics}` : null,
      top_lq: top?.lq ?? null,
    });
  }
}

const CZ = [
  ["workforce", "student_bsc", "BSc students"], ["workforce", "student_msc", "MSc students"],
  ["workforce", "phd", "PhD fellows"], ["workforce", "vip", "VIP researchers"], ["workforce", "tap", "TAP staff"],
  ["commute", "bike", "Bicycle commute"], ["commute", "metro", "Metro & S-tog"],
  ["nativity", "danish", "Danish"], ["nativity", "eu", "EU / EEA"], ["nativity", "non_eu", "Non-EU Intl"],
];
function extendCitizens(data, cz) {
  const { metros } = data.levels;
  const vint = cz.vintage || "om.ku.dk 2025";
  const label = new Map(Object.entries(cz.groups || {}).flatMap(([row, list]) => list.map((g) => [`${row}.${g.key}`, g.label])));
  const rowDesc = cz.rows || {};
  const grp = { workforce: "Campus roles", commute: "Commute", nativity: "International" };
  metros.addFields([
    ...CZ.map(([row, key, lbl]) => F4(`cz_${key}`, lbl, "pct", {
      unit: `share of ${(rowDesc[row] || row).toLowerCase()}`, source: "ku_official", group: grp[row],
      description: `${label.get(`${row}.${key}`) || lbl} (${vint}).`,
    })),
    F4("cz_median_age", "Median age", "years", { unit: "years", source: "ku_official", group: "Campus roles", description: `Typical campus community median age.` }),
    F4("cz_degree", "BSc+ / Academic", "pct", { unit: "share", source: "ku_official", group: "Campus roles", description: `Share with higher education / academic affiliation.` }),
    F4("cz_specialist", "Standout group", "text", { source: "ku_official", group: "Campus roles", description: `Most over-represented campus group relative to KU overall.` }),
  ]);
  for (const r of metros.rows) {
    const c = cz.cities?.[r.key];
    for (const [row, key] of CZ) r.v[`cz_${key}`] = c?.[row]?.shares?.[key] ?? null;
    r.v.cz_median_age = c?.age?.median ?? null;
    r.v.cz_degree = c?.education?.bachelors_plus ?? null;
    const sp = (c?.specialists || []).find((s) => s.ratio >= 1);
    r.v.cz_specialist = sp ? `${label.get(`${sp.row}.${sp.key}`) || sp.key} ×${sp.ratio.toFixed(1)}` : null;
  }
}

/** The highlight for a set of rows of one level, with defaults (gold outline, other land dimmed when asked). */
export function rowsHighlight(level, rows, opts = {}) {
  if (!level || !rows || !rows.length) return null;
  const one = rows.length === 1 ? rows[0] : null;
  const label = opts.label ?? (one ? (one.level === "states" ? one.name : `${one.full || one.name}${one.sub ? `, ${one.sub}` : ""}`) : "");
  return { ...level.highlight(rows, opts), dimOthers: !!opts.dim, color: opts.color, label };
}

// Science & NNF advisor ("Dean of Research"):
// 6 KU Faculties, OpenAlex University of Copenhagen (325K works, 12.93M cites, h=993),
// 2025 External Research Grants (4.19B kr.) & the 8-tier NNF Funding Ladder (Emerging / Ascending / Distinguished + CPR/CBMR/reNEW/NQCP),
// plus Top 40 Greater Copenhagen research institutions mapped with interactive bubbles!
import { esc, fin, el as mk } from "../core/util.js";
import { money, pct, int, count3 } from "../core/fmt.js";
import { barList, shareBar } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, mapPicker, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { focusPoint } from "../core/frame.js";

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const sciData = await app.loadData("science").catch(() => null);
  const { metros } = data.levels;
  const sn = sciData?.national || {};

  // --- Headline tiles ---
  el.insertAdjacentHTML("beforeend", tiles([
    { label: "KU OpenAlex", value: `${count3(sn.works_total || 325465)}`, sub: `${count3(sn.citations_total || 12930000)} cites · h=${int(sn.h_index || 993)}`, color: "#7aaef5" },
    { label: "External grants", value: money(sn.ext_grants_dkk || 4.19e9), sub: `${money(sn.dk_private_grants_dkk || 2.49e9)} Danish foundations`, color: "#e8c55a" },
    { label: "Research staff", value: `${int(sn.vip_fte || 5830)} VIP`, sub: `+ ${int(sn.phds_total || 3052)} PhD fellows · 6 faculties`, color: "#87c959" },
  ]));

  // --- Map lens picker ---
  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const hasL = (id) => app.lensById?.has(id);
  mapPicker(ctx, mapRow, {
    value: hasL("nnf_funding") ? "nnf_funding" : "terrain",
    options: [
      ...(hasL("nnf_funding") ? [{ value: "nnf_funding", label: "NNF Grants", lens: () => "nnf_funding" }] : []),
      ...(hasL("ku_research") ? [{ value: "ku_research", label: "KU Research", lens: () => "ku_research" }] : []),
      ...(hasL("ku_campus") ? [{ value: "ku_campus", label: "KU Campuses", lens: () => "ku_campus" }] : []),
      ...(hasL("no_edu") ? [{ value: "no_edu", label: "Education", lens: () => "no_edu" }] : []),
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  // --- Section 1: KU's 6 Official Faculties ---
  const faculties = sciData?.faculties || [];
  if (faculties.length) {
    const fBody = section(el, {
      title: "KU's 6 Faculties (2025)",
      kicker: "36,758 degree students · 10,738 FTE · 11.56B kr.",
      note: "Each faculty anchors one or more of KU's 4 Copenhagen campuses. Hover or click a faculty to highlight its campuses.",
    });
    const campusIdByName = { "North Campus": "ku-north", "City Campus": "ku-city", "Frederiksberg Campus": "ku-frederiksberg", "South Campus": "ku-south" };
    const shortName = {
      SCIENCE: "Science (SCIENCE)", SUND: "Health & Med (SUND)", HUM: "Humanities (HUM)",
      SAMF: "Social Sci (SAMF)", JUR: "Law (JUR)", TEOL: "Theology (TEOL)",
    };
    const fRows = faculties.map((f) => ({
      key: f.id, label: shortName[f.id] || f.name, full: `${f.name} — ${f.flagships}`,
      sub: `${(f.students / 1000).toFixed(1)}K stud · ${int(f.phds)} PhDs`,
      value: f.budget_mdkk, text: `${int(f.budget_mdkk)}M kr.`, color: f.color, f,
    }));
    barList(fBody, {
      rank: true, ariaLabel: "KU Faculties by annual budget", rows: fRows,
      onHover: (r) => {
        if (!r) return link.hover(null);
        const rows = (r.f.campuses || []).map((cn) => metros.byKey.get(campusIdByName[cn])).filter(Boolean);
        link.hover(rows.length ? rowsHighlight(metros, rows, { dim: true, label: r.f.name }) : null);
      },
      onClick: (r) => {
        const cid = campusIdByName[r.f.campuses?.[0]];
        const m = cid ? metros.byKey.get(cid) : null;
        if (m) metros.focus(m);
      },
    });
    fBody.insertAdjacentHTML("beforeend", faculties.map((f) => `<p class="adv-note" style="margin:4px 0"><i class="dot" style="background:${esc(f.color)}"></i><b>${esc(f.id)}</b> (${esc(f.campuses.join(" / "))}): ${esc(f.flagships)}</p>`).join(""));
  }

  // --- Section 2: External Research Grants & NNF Funding Ladder ---
  const grants = sciData?.grants || [];
  const ladder = sciData?.nnf_ladder || [];
  if (grants.length || ladder.length) {
    const gBody = section(el, {
      title: "NNF Funding Ladder & External Grants",
      kicker: `om.ku.dk 2025: ${money(sn.ext_grants_dkk || 4.19e9)} external research funding`,
      note: "Nearly 60% of KU's external research grants come from Danish private foundations — led by the Novo Nordisk Foundation (NNF), Carlsberg, Lundbeck & Villum Foundations.",
    });
    if (grants.length) {
      gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">2025 External grant sources (om.ku.dk/oekonomi)</h4>`);
      shareBar(gBody, {
        parts: grants.map((g) => ({ key: g.key, label: g.label, value: g.dkk, color: g.color, text: money(g.dkk) })),
      });
    }
    if (ladder.length) {
      gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Novo Nordisk Foundation (NNF) career &amp; centre ladder at KU</h4>`);
      const grid = mk("div", "adv-facts");
      grid.style.gridTemplateColumns = "1fr";
      gBody.appendChild(grid);
      grid.innerHTML = ladder.map((t) => `
        <div class="adv-fact-card" style="cursor:default">
          <span class="adv-fact-top"><span class="adv-fact-tag">${t.dkk_m >= 1000 ? `${(t.dkk_m / 1000).toFixed(1)}B kr.` : `${t.dkk_m.toFixed(0)}M kr.`}</span><span class="adv-fact-src">${t.years}-year horizon</span></span>
          <span class="adv-fact-title">${esc(t.tier)}</span>
          <span class="adv-fact-detail">${esc(t.target)}<br><small>${esc(t.fields)}</small></span>
        </div>
      `).join("");
    }
  }

  // --- Section 3: OpenAlex Greater Copenhagen Research Ecosystem ---
  let instTable = null;
  const typeMeta = new Map((sciData?.types || []).map((t) => [t.type, t]));
  const typeColor = (t) => typeMeta.get(t)?.color || "#7aaef5";
  const typeLabel = (t) => typeMeta.get(t)?.label || t;
  const insts = sciData?.institutions || [];

  if (insts.length) {
    const oBody = section(el, {
      title: "Greater Copenhagen Research Ecosystem",
      kicker: `OpenAlex · Top ${insts.length} CPH & Frederiksberg institutions`,
      note: `University of Copenhagen leads the Nordics with ${int(sn.works_2025 || 16658)} works in 2025 (${sn.oa_pct || 72}% Open Access). Click any row or map bubble to fly straight there.`,
    });
    const flyInst = (it) => {
      if (!it || !fin(it.x) || !fin(it.y)) return;
      focusPoint(app, it.x, it.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.0)));
    };
    const sciBubbles = ctx.bubbles("science", {
      rMax: 18, minR: 3.5, alpha: 0.36,
      tip: (b) => `<b>${esc(b.it.name)}</b><br>${esc(typeLabel(b.it.type))} · ${esc(b.it.city)}<br><b>${int(b.it.works)}</b> works · <b>${count3(b.it.citations)}</b> citations · h-index <b>${int(b.it.h_index)}</b>`,
      onHover: (b) => { instTable?.setHot(b ? b.key : null, false); },
      onClick: (b) => flyInst(b.it),
    });
    const vMax = Math.max(1, ...insts.map((x) => x.works));
    sciBubbles.set(insts.map((x) => ({ key: x.id, x: x.x, y: x.y, value: x.works, color: typeColor(x.type), it: x })), { vMax });

    instTable = createTable(oBody, {
      caption: "Greater Copenhagen research institutions (OpenAlex)", rank: true, maxHeight: 260, search: "Search KU, Rigshospitalet, CBS, ITU, Carlsberg…",
      rowKey: (r) => r.id, rows: insts,
      columns: [
        { key: "name", label: "Institution", align: "l", width: "minmax(0,1.9fr)", value: (r) => r.name, html: (r) => `<i class="dot" style="background:${esc(typeColor(r.type))}"></i>${esc(r.name)}` },
        { key: "works", label: "Papers", value: (r) => r.works, text: (r) => count3(r.works), bar: { max: vMax, color: "rgba(74,134,214,.38)" } },
        { key: "citations", label: "Citations", value: (r) => r.citations, text: (r) => count3(r.citations) },
        { key: "h_index", label: "h-idx", value: (r) => r.h_index, text: (r) => int(r.h_index), hideBelow: 390 },
      ],
      sort: { key: "works", dir: "desc" },
      onHover: (r) => sciBubbles.setHot(r ? r.id : null),
      onClick: (r) => flyInst(r),
    });

    const byYr = sciData.by_year || [];
    if (byYr.length) {
      oBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">University of Copenhagen annual publications (${byYr[0].year}–${byYr.at(-1).year})</h4>`);
      oBody.appendChild(yearColumns(byYr, (y) => y.works, (y) => `${y.year}: ${int(y.works)} KU published works`, "#4a86d6"));
    }

    const flds = sciData.top_fields || [];
    if (flds.length) {
      oBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Leading research fields (OpenAlex Denmark/CPH)</h4>`);
      const fHost = mk("div");
      oBody.appendChild(fHost);
      barList(fHost, {
        rank: true, compact: true, ariaLabel: "Top research fields",
        rows: flds.slice(0, 10).map((f, i) => ({
          key: String(i), label: f.field || f.name, sub: pct(f.share, 1), value: f.works, text: count3(f.works), color: "#5fa8e0",
        })),
      });
    }
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["ku_official", "ku_sites"], [
    "KU 2025 students (36,758), FTE staff (10,738), turnover (11.56B kr.) & external grants (4.19B kr.) come live from om.ku.dk/tal-og-fakta/.",
    "OpenAlex (CC0) bibliometrics reflect University of Copenhagen (I124055696: 325,465 works, 12.93M citations, h=993) and neighbouring Copenhagen research hubs.",
    "NNF Investigator tiers (Emerging / Ascending / Distinguished) & major KU centres (CPR, CBMR, reNEW, NQCP) reflect Novo Nordisk Foundation published programmes.",
  ]));

  return {};
}

function yearColumns(items, val, label, color) {
  const W = 400, H = 108, m = { l: 4, r: 4, t: 10, b: 18 };
  const max = Math.max(1, ...items.map(val));
  const bw = (W - m.l - m.r) / items.length;
  const div = mk("div", "adv-hist adv-cols-chart");
  const first = items[0]?.year, last = items.at(-1)?.year;
  div.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="none" role="img" aria-label="Annual KU publications">
    ${items.map((it, i) => {
      const v = val(it);
      const h = (v / max) * (H - m.t - m.b);
      return `<g class="bin"><rect class="hit" x="${(m.l + i * bw).toFixed(2)}" y="${m.t}" width="${bw.toFixed(2)}" height="${H - m.t - m.b}"/><rect class="bar" x="${(m.l + i * bw + 1.5).toFixed(2)}" y="${(H - m.b - h).toFixed(2)}" width="${Math.max(2, bw - 3).toFixed(2)}" height="${h.toFixed(2)}" fill="${esc(color)}"/><title>${esc(label(it))}</title></g>`;
    }).join("")}
    <line x1="${m.l}" x2="${W - m.r}" y1="${H - m.b + 0.5}" y2="${H - m.b + 0.5}" class="axis"/>
    <text x="${m.l}" y="${H - 5}" class="tick">${first ?? ""}</text>
    <text x="${W - m.r}" y="${H - 5}" text-anchor="end" class="tick">${last ?? ""}</text>
    <text x="${m.l + 2}" y="${m.t + 8}" class="tick">${esc(count3(max))} peak</text>
  </svg>`;
  return div;
}

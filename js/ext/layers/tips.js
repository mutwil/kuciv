// Hover tooltips for kuciv's map-art layers (Cycle Superhighways, Metro/S-tog, Harbour Bus, KU Buildings, NNF Centres & Harbour Baths).
import { esc, compact, int } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n) => (n == null || !Number.isFinite(n) ? "–" : compact(n));

function dkk(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e9) return `${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)}B kr.`;
  if (a >= 1e6) return `${(n / 1e6).toFixed(0)}M kr.`;
  return `${int(n)} kr.`;
}

const HUB_NAME = { L: "Primary Metro / S-tog Gateway", M: "Campus Metro Interchange", S: "Local Station", N: "Stop" };

export const tips = {
  port(p) {
    return [
      `<b>${esc(p.name)}</b> ${muted(esc(p.state || ""))}`,
      `${esc(p.type || "Harbour Bus Pier")} · ~<b>${num(p.tons)}</b> annual riders`,
      muted("Movia Electric Harbour Bus (991/992) connecting Copenhagen's waterfront & KU libraries."),
    ].join("<br>");
  },
  airport(a) {
    return [
      `<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc(a.city || ""))}`,
      esc(HUB_NAME[a.hub] || "Metro / S-tog Interchange"),
      a.enplanements != null ? `~<b>${num(Math.round(a.enplanements / 365))}</b> daily commuters (${num(a.enplanements)}/yr)` : "",
      muted("Copenhagen Metro (M1–M4) & DSB S-tog campus gateway."),
    ].filter(Boolean).join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "Historic fortification";
    return [
      `<b>${esc(f.name)}</b> ${muted(esc(f.state || ""))}`,
      `${esc(name)} · ${f.tier === "major" ? "Historic Citadel / Academy" : "Barracks / Sea Fort"}`,
      muted("Royal Danish Defence & Copenhagen historic fortification heritage."),
    ].join("<br>");
  },
  range(r) {
    return `<b>${esc(r.name)}</b><br>${muted("Restricted area.")}`;
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || "KU Wonder";
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc(x.state || ""))}`];
    if (x.kind === "university") {
      lines.push(`🏛️ ${esc(k)}${mt.year ? ` · est. ${esc(mt.year)}` : ""}${mt.rd_usd ? ` · ~<b>${dkk(mt.rd_usd)}</b> budget` : ""}`);
    } else if (x.kind === "nnf_center") {
      lines.push(`🧬 <b>${esc(k)}</b>${mt.grant_dkk ? ` · <b>${dkk(mt.grant_dkk)}</b> flagship grant` : ""}`);
    } else if (x.kind === "harbour_bath") {
      lines.push(`🏊 <b>Copenhagen Harbour Bath</b>${mt.visits ? ` · ~${num(mt.visits)} annual dips` : ""}`);
    } else if (x.kind === "natural") {
      lines.push(`🌳 ${esc(k)}${mt.visits ? ` · ${num(mt.visits)} annual visits` : ""}`);
    } else {
      lines.push(`⭐ ${esc(k)}${mt.designated ? ` · since ${esc(mt.designated)}` : ""}`);
    }
    if (x.listed_as || mt.detail) lines.push(esc(x.listed_as || mt.detail));
    return lines.join("<br>");
  },
  route(rt) {
    const r = rt.route;
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const modes = Object.entries(r.modes || {}).filter(([, v]) => v >= 0.05).sort((p, q) => q[1] - p[1])
      .map(([k, v]) => `${esc(k === "truck" ? "Bicycle" : k === "rail" ? "Metro / S-tog" : MODE_STYLE[k]?.label || k)} ${Math.round(v * 100)}%`).join(" · ");
    return [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`campus corridor #${esc(r.rank)}`)}`,
      `~<b>${num(r.tons_k * 1e3)}</b> daily KU bike &amp; Metro trips · ${r.dist_km} km`,
      modes,
      r.detail ? muted(esc(r.detail)) : "",
    ].filter(Boolean).join("<br>");
  },
};

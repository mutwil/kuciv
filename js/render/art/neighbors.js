// Antique Carta Marina / Civ-style folklore illustrations over Greater Copenhagen's edges & Øresund Strait:
//   - North (Gentofte / Lyngby direction): DTU Engineering Dragon ("Robots, Rockets & Too Many Calculators") & Hellerup Sailboat
//   - West (Rødovre / Roskilde direction): RUC Viking Longship ("Group Work & 1970s Theory")
//   - South (Tårnby / Kastrup Airport): Conference Jet ("CPH KASTRUP — Escape November Rain · M2 15 min")
//   - East (Øresund Strait open water): Gilded Compass Rose & Øresund Sea Serpent ("25 min to Malmö & Cheap Swedish Candy")
//
// Placed strictly on verified foreign/neighbour land (owner === -2) and open Øresund water (water === 1)
// — never overlaps a single KU campus or Copenhagen/Frederiksberg hex!
import { hash01 } from "../../hex.js";
import { smoothstep } from "../../color.js";
import { FOREIGN, LABEL_FONT } from "../../world.js";

const TAU = Math.PI * 2;
const RAD = Math.PI / 180;
const RE = 6371.0088;
const INK = "rgba(14, 10, 6, 0.85)";
const GOLD = "#ecd08e";
const PARCHMENT = "#f3e2b8";

function makeProjector(p) {
  if (!p) return null;
  const p1 = p.lat1 * RAD, p2 = p.lat2 * RAD, p0 = p.lat0 * RAD, lon0 = p.lon0 * RAD;
  const n = (Math.sin(p1) + Math.sin(p2)) / 2;
  const c = Math.cos(p1) ** 2 + 2 * n * Math.sin(p1);
  const rho0 = (RE * Math.sqrt(c - 2 * n * Math.sin(p0))) / n;
  return (lon, lat) => {
    const rho = (RE * Math.sqrt(Math.max(0, c - 2 * n * Math.sin(lat * RAD)))) / n;
    const th = n * (lon * RAD - lon0);
    return [rho * Math.sin(th) - p.min_x + p.margin, p.max_y - (rho0 - rho * Math.cos(th)) + p.margin];
  };
}

let cachedProj = null, cachedRef = null;
function projOf(w) {
  const p = w?.raw?.projection;
  if (!p) return null;
  if (p !== cachedRef) { cachedRef = p; cachedProj = makeProjector(p); }
  return cachedProj;
}

export function drawNeighborFolklore(ctx, vp, w, { Rpx, s, lens, cells } = {}) {
  if (!w?.raw || Rpx < 2.2) return;
  const toXY = projOf(w);
  if (!toXY) return;
  const baseAlpha = lens ? 0.64 : 0.94;
  // Scale factor in world km proportional to hex radius (R = 0.092 km)
  const U = w.grid.R / 2.2;

  ctx.save();
  // 1. Subtle mossy Nordic pine tufts on peripheral neighbour municipality hexes (owner === -2)
  if (cells && Rpx >= 3.2) {
    drawForeignMoss(ctx, w, cells, Rpx, baseAlpha * (lens ? 0.45 : 0.8));
  }

  const vis = (x, y, pad = 2.5) => x + pad >= vp.x0 && x - pad <= vp.x1 && y + pad >= vp.y0 && y - pad <= vp.y1;

  // 2. Open Øresund Strait Carta Marina art (verified water === 1)
  ctx.globalAlpha = baseAlpha * 0.86;
  {
    const [cx, cy] = toXY(12.642, 55.721);
    if (vis(cx, cy)) drawCompassRose(ctx, cx, cy, 18 * U);
  }
  {
    const [sx, sy] = toXY(12.642, 55.702);
    if (vis(sx, sy)) {
      drawSeaSerpent(ctx, sx, sy, 1.0 * U);
      drawCartouche(ctx, sx, sy + 14 * U, "ØRESUND STRAIT", "25 min to Malmö & Cheap Candy", Rpx, s, 0.78);
    }
  }

  ctx.globalAlpha = baseAlpha;

  // 3. NORTH — Gentofte / Lyngby / DTU direction (verified owner === -2)
  {
    const [x, y] = toXY(12.535, 55.730);
    if (vis(x, y)) {
      drawDtuDragon(ctx, x, y, 1.0 * U);
      drawCartouche(ctx, x, y + 18 * U, "HIC SVNT DTU", "Robots, Rockets & Calculators", Rpx, s, 0.88);
    }
  }
  {
    const [x, y] = toXY(12.582, 55.730);
    if (vis(x, y)) {
      drawSailboat(ctx, x, y, 0.92 * U);
      drawCartouche(ctx, x, y + 14 * U, "HELLERUP / GENTOFTE", "Coastal Villas & S-tog North", Rpx, s, 0.72);
    }
  }

  // 4. SOUTHWEST — Hvidovre / Rødovre / RUC direction (verified owner === -2)
  {
    const [x, y] = toXY(12.478, 55.646);
    if (vis(x, y)) {
      drawVikingShip(ctx, x, y, 0.96 * U);
      drawCartouche(ctx, x, y + 16 * U, "HIC SVNT RUC", "Group Work & 1970s Theory", Rpx, s, 0.82);
    }
  }

  // 5. SOUTHEAST — Øresund airspace off Amager / CPH Kastrup Airport (verified water === 1, clear of bottom HUD)
  {
    const [x, y] = toXY(12.642, 55.656);
    if (vis(x, y)) {
      drawConferenceJet(ctx, x, y, 0.98 * U);
      drawCartouche(ctx, x, y + 15 * U, "CPH KASTRUP", "Escape November Rain · M2 15 min", Rpx, s, 0.8);
    }
  }

  ctx.restore();
}

function drawForeignMoss(ctx, w, cells, Rpx, alpha) {
  const { grid } = w;
  const owner = w.raw.owner;
  const R = grid.R;
  const detail = smoothstep(4, 11, Rpx);

  ctx.save();
  ctx.globalAlpha = alpha;
  for (const i of cells) {
    if (owner[i] !== FOREIGN) continue;
    const h0 = hash01(i, 31);
    if (h0 > 0.52) continue;
    const cx = grid.cx(i), cy = grid.cy(i);
    const ox = (hash01(i, 32) - 0.5) * R * 0.9;
    const oy = (hash01(i, 33) - 0.5) * R * 0.8;
    const mx = cx + ox, my = cy + oy;
    const sc = (0.5 + hash01(i, 34) * 0.55) * R * 0.36;

    const hue = hash01(i, 35);
    ctx.fillStyle = hue > 0.5 ? "#26442c" : "#2f4e2a";
    ctx.beginPath();
    ctx.ellipse(mx, my + sc * 0.25, sc * 1.35, sc * 0.58, 0, 0, TAU);
    ctx.fill();

    ctx.fillStyle = hue > 0.5 ? "#4a7842" : "#5c8540";
    ctx.beginPath();
    ctx.arc(mx - sc * 0.48, my + sc * 0.08, sc * 0.58, Math.PI, 0);
    ctx.arc(mx + sc * 0.05, my - sc * 0.1, sc * 0.72, Math.PI, 0);
    ctx.arc(mx + sc * 0.58, my + sc * 0.1, sc * 0.5, Math.PI, 0);
    ctx.closePath();
    ctx.fill();

    if (detail > 0.35 && h0 < 0.14) {
      ctx.fillStyle = "#d95b38";
      ctx.beginPath();
      ctx.arc(mx + sc * 0.8, my - sc * 0.25, sc * 0.3, Math.PI, 0);
      ctx.closePath();
      ctx.fill();
    }
  }
  ctx.restore();
}

function drawDtuDragon(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  drawMossRock(ctx, 1, 9, 21, 6.5);

  // Far brass-geared wing
  ctx.fillStyle = "#5a4638";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.0;
  ctx.beginPath();
  ctx.moveTo(-2, -2); ctx.quadraticCurveTo(6, -20, 18, -17); ctx.quadraticCurveTo(14, -9, 15, -4); ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Sinuous crimson-bronze tail (DTU crimson!)
  ctx.strokeStyle = INK; ctx.lineWidth = 4.5;
  ctx.beginPath(); ctx.moveTo(4, 4); ctx.bezierCurveTo(16, 7, 23, 2, 20, -4); ctx.stroke();
  ctx.strokeStyle = "#992626"; ctx.lineWidth = 2.8; ctx.stroke();

  // Body
  ctx.fillStyle = "#ad3434"; ctx.strokeStyle = INK; ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(-11, -6); ctx.bezierCurveTo(-9, -13, -2, -11, 0, -3);
  ctx.bezierCurveTo(5, -2, 10, 2, 8, 7); ctx.bezierCurveTo(4, 9, -4, 8, -7, 4); ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Near wing
  ctx.fillStyle = "#c98b3a";
  ctx.beginPath();
  ctx.moveTo(0, -1); ctx.quadraticCurveTo(10, -21, 24, -14); ctx.quadraticCurveTo(18, -7, 19, 0); ctx.quadraticCurveTo(12, -4, 4, 2); ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Dragon head + tiny nerdy spectacles!
  ctx.fillStyle = "#b83b3b";
  ctx.beginPath(); ctx.moveTo(-10, -8); ctx.lineTo(-19, -6); ctx.lineTo(-17.5, -3); ctx.lineTo(-11, -3.5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.strokeStyle = GOLD; ctx.lineWidth = 1.1;
  ctx.beginPath(); ctx.arc(-14.5, -6.2, 1.9, 0, TAU); ctx.stroke();

  // Tiny rocket plume breath
  const fg = ctx.createLinearGradient(-19, -4.5, -34, -3);
  fg.addColorStop(0, "rgba(255, 242, 150, 0.95)");
  fg.addColorStop(0.55, "rgba(235, 130, 40, 0.85)");
  fg.addColorStop(1, "rgba(220, 70, 30, 0)");
  ctx.fillStyle = fg;
  ctx.beginPath();
  ctx.moveTo(-18.5, -5); ctx.quadraticCurveTo(-26, -9, -33, -5.5); ctx.quadraticCurveTo(-27, -4, -34, -1); ctx.quadraticCurveTo(-25, -1, -18.5, -4); ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawVikingShip(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  drawMossRock(ctx, 0, 7, 18, 5.5);

  // Viking longship hull
  ctx.fillStyle = "#7a4e2a"; ctx.strokeStyle = INK; ctx.lineWidth = 1.0;
  ctx.beginPath();
  ctx.moveTo(-15, 0); ctx.quadraticCurveTo(-13, 6, 0, 6); ctx.quadraticCurveTo(13, 6, 15, 0);
  ctx.quadraticCurveTo(16, -6, 13, -8); ctx.lineTo(11, -5); ctx.quadraticCurveTo(8, 1, -8, 1);
  ctx.lineTo(-11, -5); ctx.quadraticCurveTo(-14, -6, -15, 0); ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Mast & red/cream striped Viking sail
  ctx.strokeStyle = "#4d3219"; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.moveTo(0, 2); ctx.lineTo(0, -14); ctx.stroke();
  ctx.fillStyle = "#f2e6c9"; ctx.strokeStyle = INK; ctx.lineWidth = 0.9;
  ctx.beginPath();
  ctx.moveTo(-8, -12); ctx.quadraticCurveTo(0, -14, 8, -12);
  ctx.quadraticCurveTo(10, -6, 7, -1); ctx.quadraticCurveTo(0, -2, -7, -1); ctx.quadraticCurveTo(-6, -6, -8, -12); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#b8322c";
  ctx.fillRect(-3.5, -12.5, 3, 11);
  ctx.fillRect(2.5, -12.2, 3, 10.5);
  ctx.restore();
}

function drawConferenceJet(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  drawMossRock(ctx, 0, 7, 17, 5);
  // Swept silver airliner taking off southward
  ctx.rotate(0.22);
  ctx.fillStyle = "#e8e4d8"; ctx.strokeStyle = INK; ctx.lineWidth = 1.0;
  ctx.beginPath();
  ctx.moveTo(15, 0); ctx.lineTo(-10, -2.5); ctx.lineTo(-14, -7); ctx.lineTo(-16, -7); ctx.lineTo(-13, -1.5);
  ctx.lineTo(-15, 0); ctx.lineTo(-13, 1.5); ctx.lineTo(-16, 7); ctx.lineTo(-14, 7); ctx.lineTo(-10, 2.5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  // Wings
  ctx.fillStyle = "#4f86c6";
  ctx.beginPath();
  ctx.moveTo(3, -1.5); ctx.lineTo(-5, -13); ctx.lineTo(-8, -12); ctx.lineTo(-3, -1.5); ctx.closePath();
  ctx.moveTo(3, 1.5); ctx.lineTo(-5, 13); ctx.lineTo(-8, 12); ctx.lineTo(-3, 1.5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.restore();
}

function drawSailboat(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  drawMossRock(ctx, 0, 6, 13, 4);
  ctx.fillStyle = "#f2eee2"; ctx.strokeStyle = INK; ctx.lineWidth = 0.9;
  ctx.beginPath(); ctx.moveTo(-9, 2); ctx.lineTo(9, 2); ctx.lineTo(6, 5.5); ctx.lineTo(-7, 5.5); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#fbf6e8";
  ctx.beginPath(); ctx.moveTo(0, 1); ctx.lineTo(0, -13); ctx.lineTo(9, 1); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#d9534f";
  ctx.beginPath(); ctx.moveTo(-1, 1); ctx.lineTo(-1, -10); ctx.lineTo(-7, 1); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.restore();
}

function drawSeaSerpent(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round"; ctx.lineCap = "round";

  ctx.strokeStyle = "rgba(185, 215, 232, 0.42)"; ctx.lineWidth = 0.85;
  for (const [rx, ry, rw] of [[-11, 6, 9], [2, 7.2, 10], [14, 6, 8]]) {
    ctx.beginPath(); ctx.ellipse(rx, ry, rw, 2.1, 0, 0, TAU); ctx.stroke();
  }
  const arch = (ax, ay, r, h) => {
    ctx.fillStyle = "#4d8a7e"; ctx.strokeStyle = INK; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(ax, ay, r, Math.PI, 0); ctx.lineTo(ax + r - h, ay);
    ctx.arc(ax, ay, Math.max(1, r - h), 0, Math.PI, true); ctx.closePath();
    ctx.fill(); ctx.stroke();
  };
  arch(14, 5.5, 5.6, 2.6);
  arch(2, 6.4, 7.2, 3.2);

  ctx.fillStyle = "#5ba08f"; ctx.strokeStyle = INK; ctx.lineWidth = 1.0;
  ctx.beginPath();
  ctx.moveTo(-7, 6); ctx.quadraticCurveTo(-12, -7, -18, -7.5);
  ctx.lineTo(-22.5, -4.5); ctx.lineTo(-17, -2.5); ctx.quadraticCurveTo(-13, -1, -12, 6); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = GOLD;
  ctx.beginPath(); ctx.moveTo(-15, -7.5); ctx.lineTo(-13, -12.5); ctx.lineTo(-11.5, -5.5); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#ffe98a";
  ctx.beginPath(); ctx.arc(-17.5, -5.6, 0.9, 0, TAU); ctx.fill();
  ctx.restore();
}

function drawCompassRose(ctx, x, y, r = 18) {
  ctx.save();
  ctx.translate(x, y);
  ctx.strokeStyle = "rgba(236, 208, 142, 0.48)";
  ctx.lineWidth = r * 0.045;
  ctx.beginPath(); ctx.arc(0, 0, r * 0.72, 0, TAU); ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.62, 0, TAU); ctx.stroke();
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4 - Math.PI / 2;
    const len = k % 2 === 0 ? r : r * 0.62;
    const hw = k % 2 === 0 ? r * 0.16 : r * 0.1;
    const ca = Math.cos(a), sa = Math.sin(a);
    const px = -sa * hw, py = ca * hw;
    ctx.fillStyle = k === 0 ? "#ecd08e" : "rgba(236, 208, 142, 0.72)";
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(ca * len, sa * len); ctx.lineTo(px, py); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "rgba(92, 72, 38, 0.78)";
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(ca * len, sa * len); ctx.lineTo(-px, -py); ctx.closePath(); ctx.fill();
  }
  ctx.fillStyle = PARCHMENT;
  ctx.font = `700 ${Math.max(1, r * 0.34).toFixed(2)}px ${LABEL_FONT}`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText("N", 0, -r * 1.18);
  ctx.restore();
}

function drawMossRock(ctx, x, y, rx, ry) {
  ctx.fillStyle = "rgba(18, 28, 14, 0.45)";
  ctx.beginPath(); ctx.ellipse(x, y + ry * 0.25, rx * 1.06, ry * 0.9, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#45633a";
  ctx.beginPath(); ctx.ellipse(x, y, rx, ry * 0.78, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#668a48";
  ctx.beginPath(); ctx.ellipse(x - rx * 0.12, y - ry * 0.2, rx * 0.68, ry * 0.45, 0, 0, TAU); ctx.fill();
}

function drawCartouche(ctx, x, y, title, sub, Rpx, s, size = 1) {
  const pxScale = 1 / Math.max(0.001, s);
  const titlePx = Math.max(8, Math.min(13.5, 11.2 * size * smoothstep(2.4, 8, Rpx)));
  const subPx = Math.max(7, titlePx * 0.78);
  if (titlePx < 7.5) return;

  ctx.save();
  ctx.translate(x, y);
  ctx.scale(pxScale, pxScale);
  ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineJoin = "round";

  ctx.font = `700 ${titlePx.toFixed(1)}px ${LABEL_FONT}`;
  ctx.lineWidth = 3.2; ctx.strokeStyle = "rgba(12, 16, 18, 0.88)";
  ctx.strokeText(title, 0, 0);
  ctx.fillStyle = PARCHMENT;
  ctx.fillText(title, 0, 0);

  if (sub && Rpx >= 4.2) {
    ctx.font = `italic 600 ${subPx.toFixed(1)}px ${LABEL_FONT}`;
    ctx.lineWidth = 3.0; ctx.strokeStyle = "rgba(8, 12, 16, 0.94)";
    ctx.strokeText(sub, 0, titlePx * 1.12);
    ctx.fillStyle = "rgba(244, 232, 198, 0.98)";
    ctx.fillText(sub, 0, titlePx * 1.12);
  }
  ctx.restore();
}

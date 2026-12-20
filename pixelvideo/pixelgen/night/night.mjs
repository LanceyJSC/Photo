// D-Day, "paras" line 0: "Behind Utah Beach, more than thirteen thousand American paratroopers jumped in the dark.
// Cloud and anti-aircraft fire broke up the formations..." Night over the Cotentin bocage, seen from the ground:
// C-47s of the troop carrier groups pass right to left in broken formations under a bright moon (the landings were timed
// for a bright moon, per the "stagg" scene), sticks of paratroopers leave the port-side cargo door and their canopies
// open below; light flak and tracer climb from the hedgerows.
// C-47 profile proportions from US Army Air Forces photos of C-47s marked for D-Day (Commons "C47-m2-438tcg-rafgc.jpg",
// "94tcs-c471.jpg"): the black and white invasion stripes around the rear fuselage, the cargo door ahead of them.
// Pinhole camera on the ground: a point at distance d (m) and height h (m) is at x = CX + X*F/d, y = HOR - h*F/d.
import { canvas, fbm, hash, clamp, smooth, band, ramp, mix, bt, cli } from '../lib.mjs';

export const W = 480, H = 270;
const HOR = 252, F = 300, CX = 240;
const SKY = ramp(7, 226, 0.3, 0.07, 0.34, 20);
const CLOUD = ramp(6, 222, 0.14, 0.16, 0.6, 14);
const BODY = ramp(4, 220, 0.12, 0.08, 0.3, 10);       // olive drab reads as blue-grey by moonlight
const STRIPE = ramp(3, 215, 0.06, 0.32, 0.62, 6);
const CANOPY = ramp(4, 58, 0.1, 0.14, 0.5, 18);
const GROUND = ramp(4, 222, 0.22, 0.03, 0.12, 10);
const TRACER = [[255, 238, 170], [255, 176, 80], [220, 92, 40]];
const MOON = [400, 50];

// ---------------------------------------------------------------- sky, moon, clouds
function sky(cv, t) {
  const { put } = cv;
  for (let y = 0; y < HOR; y++) for (let x = 0; x < W; x++) {
    const dm = Math.hypot(x - MOON[0], (y - MOON[1]) * 1.1);
    let v = 0.15 + (y / HOR) * 0.35 + 0.5 * Math.exp(-dm / 70);
    let c = SKY[band(clamp(v), 7, x, y, 0.35)];
    // two cloud decks drifting slowly: lit on the side toward the moon, dark beneath
    for (const [k, sp, sc, th] of [[0, 1.2, 0.006, 0.55], [1, 2.4, 0.01, 0.58]]) {
      const n = fbm(x * sc + t * sp * 0.004, y * sc * 2.6 + k * 7, 5, 51 + k * 4);
      if (n > th) {
        const n2 = fbm((x + (MOON[0] - x) * 0.012) * sc + t * sp * 0.004, (y - 2) * sc * 2.6 + k * 7, 5, 51 + k * 4);
        const lit = clamp((n2 - n) * 14 + 0.45 + 0.4 * Math.exp(-dm / 90) - (y / HOR) * 0.25);
        const dens = smooth(th, th + 0.1, n);
        c = mix(c, CLOUD[band(lit, 6, x, y, 0.35)], dens * (k ? 0.95 : 0.8));
      }
    }
    put(x, y, c);
  }
  // the moon, nearly full, with a soft halo already in the sky ramp
  for (let y = -8; y <= 8; y++) for (let x = -8; x <= 8; x++) {
    const r = Math.hypot(x, y); if (r > 7.6) continue;
    const mare = fbm((x + 9) * 0.25, (y + 9) * 0.25, 3, 61) > 0.58;
    cv.put(MOON[0] + x, MOON[1] + y, r > 6.8 ? [196, 204, 214] : mare ? [205, 210, 214] : [232, 236, 236]);
  }
  // a thin cloud band across the moon's lower edge
  for (let y = MOON[1] + 3; y < MOON[1] + 7; y++) for (let x = MOON[0] - 18; x < MOON[0] + 20; x++) if (fbm(x * 0.08 + t * 0.02, y * 0.3, 3, 63) > 0.5) cv.blend(x, y, CLOUD[4], 0.7);
}

// ---------------------------------------------------------------- the ground: hedgerow country, a church tower far off
const ridge = (x, k, s) => {
  const base = [246, 252, 260][k], amp = [9, 12, 16][k];
  let h = base - amp * fbm(x * [0.03, 0.045, 0.06][k] + k * 9, k * 3.3, 4, s) - (k === 0 ? 3 : 0);
  // tree crowns along the hedges
  const tr = fbm(x * 0.16 + k * 5, k, 3, s + 1);
  if (tr > 0.55) h -= (tr - 0.55) * [14, 20, 30][k];
  return h;
};
function ground(cv, t, flashes) {
  const { put } = cv;
  for (let k = 0; k < 3; k++) for (let x = 0; x < W; x++) {
    const top = Math.round(ridge(x, k, 71 + k * 3));
    for (let y = top; y < H; y++) {
      const rim = y === top && x > 0 && ridge(x - 1, k, 71 + k * 3) > top - 0.5 ? 1 : 0;   // moonlit crown edges
      let c = GROUND[Math.max(0, 2 - k + (rim ? 1 : 0))];
      for (const f of flashes) { const d = Math.hypot(x - f.x, y - f.y); if (d < 5 && y < f.y + 2) c = mix(c, [255, 190, 110], f.a * (1 - d / 5) * 0.8); }
      put(x, y, c);
    }
  }
  // Sainte-Mere-Eglise style church: a square tower and spire on the far ridge
  const cx = 122, by = Math.round(ridge(cx, 0, 71)) + 1;
  for (let y = by - 24; y < by; y++) for (let x = cx - 3; x <= cx + 3; x++) put(x, y, GROUND[1]);
  for (let i = 0; i < 12; i++) for (let x = cx - Math.max(0, 3 - Math.floor(i / 3)); x <= cx + Math.max(0, 3 - Math.floor(i / 3)); x++) put(x, by - 25 - i, GROUND[1]);
  for (let y = by - 36; y < by - 24; y++) put(cx + 1, y, GROUND[2]);
}

// ---------------------------------------------------------------- the C-47 (side profile, nose to the left)
// u along the length from the nose (0..1), v down from the cabin roof, in fuselage lengths
function c47part(u, v) {
  // fuselage: round nose, cockpit step, long parallel cabin, tail cone sweeping up
  const top = u < 0.1 ? 0.02 + 0.07 * (1 - u / 0.1) ** 2 : u < 0.62 ? 0 : 0.0 + (u - 0.62) * 0.11;
  const bot = u < 0.1 ? 0.13 - 0.05 * (1 - u / 0.1) ** 2.2 : u < 0.55 ? 0.135 : 0.135 - (u - 0.55) * 0.12;
  if (u >= 0.005 && u <= 0.99 && v >= top && v <= bot) {
    if (u > 0.66 && u < 0.8) { const k = Math.floor((u - 0.66) / 0.028); return k % 2 === 0 ? 'stripe' : 'body'; }
    if (u > 0.6 && u < 0.645 && v > 0.03 && v < 0.12) return 'door';
    if (u > 0.06 && u < 0.1 && v > 0.025 && v < 0.05) return 'glass';
    return v < top + 0.012 ? 'rim' : 'body';
  }
  // fin and rudder
  if (u > 0.82 && u < 0.995) { const lead = 0.82 + (0.03 - v) * 0.55; if (v < 0.03 && v > -0.19 && u > lead && !(u > 0.96 && v < -0.17 + (u - 0.96) * 2)) return v < -0.18 ? 'rim' : 'body'; }
  // tailplane, seen nearly edge-on
  if (u > 0.85 && u < 1.0 && Math.abs(v - 0.045) < 0.008) return 'body';
  // wing root and engine nacelle with the propeller disc
  if (u > 0.27 && u < 0.47 && v > 0.115 && v < 0.15 - (u - 0.27) * 0.08) return 'body';
  if (u > 0.2 && u < 0.37 && v > 0.075 && v < 0.155) return u < 0.215 ? 'cowl' : 'body';
  if (Math.abs(u - 0.195) < 0.006 && v > 0.02 && v < 0.21) return 'prop';
  return null;
}
function drawC47(cv, x0, yc, len, t, seed) {
  const { put, blend } = cv;
  const x1 = x0 + len, top = yc - len * 0.21, bot = yc + len * 0.22;
  for (let y = Math.floor(top); y <= Math.ceil(bot); y++) for (let x = Math.floor(x0); x <= Math.ceil(x1); x++) {
    const u = (x + 0.5 - x0) / len, v = (y + 0.5 - yc) / len;
    const p = c47part(u, v); if (!p) continue;
    if (p === 'prop') { if (bt(x, y) < 0.35) blend(x, y, BODY[2], 0.6); continue; }
    const c = p === 'stripe' ? STRIPE[len > 20 && v < 0.03 ? 2 : 1] : p === 'door' ? BODY[0] : p === 'glass' ? BODY[2] : p === 'rim' ? BODY[3] : p === 'cowl' ? BODY[2] : BODY[1];
    put(x, y, c);
  }
  // exhaust glow under the nacelle
  const fl = 0.5 + 0.5 * Math.sin(t * 40 + seed * 7);
  blend(x0 + len * 0.36, yc + len * 0.14, [255, 150, 70], 0.5 + fl * 0.4);
  if (len > 18) blend(x0 + len * 0.37, yc + len * 0.14, [120, 140, 255], 0.35 * fl);
}

// ---------------------------------------------------------------- planes, sticks, canopies
// Everything is measured in plane lengths (19.4 m), so a near plane, its stick and their canopies keep true
// proportions: jump speed about 3.2 lengths/s, canopy 0.44 lengths across (8.5 m), descent 0.27 lengths/s.
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
const PLANES = [];
// [length px, cabin row y, time the nose passes x = 480, jumps?]
[[22, 104, 0.2, 1], [26, 92, 0.5, 1], [18, 118, 0.9, 0], [44, 70, 1.6, 1], [30, 126, 2.4, 1], [16, 140, 3.0, 0],
 [58, 54, 4.4, 1], [24, 112, 5.2, 1], [36, 88, 6.4, 1], [20, 130, 7.0, 1], [50, 76, 8.4, 1], [28, 100, 9.6, 1],
 [17, 146, 10.2, 0], [40, 64, 11.2, 1], [24, 122, 12.4, 1]]
  .forEach(([len, y, tn, j], i) => PLANES.push({ len, y, tn, jump: !!j, seed: i }));
const SPD = 3.2, WINDL = -0.12, SINK = 0.27;
const noseX = (p, t) => W - (t - p.tn) * SPD * p.len;
const MEN = [];
for (const p of PLANES) if (p.jump) for (let i = 0; i < 10; i++) MEN.push({ p, te: p.tn + 0.15 + i * 0.28 + rnd() * 0.06, k: rnd(), dx: rnd() - 0.5 });
function drawMen(cv, t) {
  for (const m of MEN) {
    const a = t - m.te; if (a < 0) continue;
    const L = m.p.len;
    // leave the door (0.62 lengths back from the nose), slow quickly in the slipstream, canopy open at about 1 s
    const xd = noseX(m.p, m.te) + 0.62 * L;
    const x = xd - SPD * L * (1 - Math.exp(-a * 1.8)) / 1.8 + WINDL * L * Math.max(0, a - 1) + m.dx * L * 0.15 * Math.max(0, a - 1);
    const open = smooth(0.7, 1.4, a);
    const y = m.p.y + L * 0.12 + (a < 1.2 ? 0.25 * L * a * a * 1.6 : 0.25 * L * 1.44 * 1.6 + (a - 1.2) * SINK * L * (1 + (1 - open) * 2));
    if (x < -20 || x > W + 20 || y > HOR + 4) continue;
    const r = 0.22 * L * open, man = [16, 18, 22];
    // the man: a dark figure about 0.09 lengths tall
    const mh = Math.max(1, Math.round(0.09 * L));
    for (let q = 0; q < mh; q++) cv.put(x, y + q, man);
    if (L > 34) cv.put(x + 1, y + 1, man);
    if (open > 0.05) {
      const cy = y - Math.max(2, 0.3 * L) * open;
      // rigging lines from the skirt to the shoulders
      const n = Math.round(y - cy);
      for (let q = 1; q < n; q++) { const f = q / n; if ((q + Math.floor(m.k * 3)) % 2 === 0) { cv.blend(x - r * 0.8 * (1 - f), cy + q, CANOPY[1], 0.55); cv.blend(x + r * 0.8 * (1 - f), cy + q, CANOPY[1], 0.55); } }
      // the dome: lit from the moon on the right, the skirt in shadow
      const hh = Math.max(1, Math.round(r * 0.75));
      for (let i = -Math.ceil(r); i <= Math.ceil(r); i++) {
        const e = Math.sqrt(Math.max(0, 1 - (i / Math.max(0.6, r)) ** 2));
        const top = Math.round(e * hh);
        for (let j = 0; j <= top; j++) {
          const lit = 0.35 + (i / Math.max(1, r)) * 0.35 + (j / Math.max(1, hh)) * 0.4 - (j === 0 ? 0.35 : 0);
          cv.put(x + i, cy - j, CANOPY[band(clamp(lit), 4, Math.round(x + i), Math.round(cy - j), 0.4)]);
        }
      }
    }
  }
}

// ---------------------------------------------------------------- flak: tracer streams from the hedges, small bursts
const GUNS = [[60, 247, 0.0], [210, 252, 1.7], [330, 249, 0.6], [445, 250, 2.9]];
function flak(cv, t) {
  const flashes = [];
  for (const [gx, gy, ph] of GUNS) {
    // bursts of a couple of seconds, then a pause; the gun swings after the planes
    const cyc = (t + ph) % 3.4; if (cyc > 2.2) continue;
    const aim = -1.2 + 0.5 * Math.sin((t + ph) * 0.5) + (gx > 240 ? -0.25 : 0.25);
    flashes.push({ x: gx, y: gy, a: 0.5 + 0.5 * Math.sin(t * 50 + gx) });
    for (let k = 0; k < 14; k++) {
      const age = ((cyc * 6 + k / 14) % 1) * 0.95;             // each tracer's age along its flight
      const ang = aim + Math.sin(k * 2.1 + Math.floor(cyc * 9)) * 0.05;
      const dist = age * 300, droop = age * age * 26;
      const x = gx + Math.cos(ang - Math.PI / 2 + 1.57) * 0 + Math.sin(ang) * dist, y = gy - Math.cos(ang) * dist + droop;
      for (let q = 0; q < 9; q++) {
        const xx = x - Math.sin(ang) * q * 1.3, yy = y + Math.cos(ang) * q * 1.3;
        cv.blend(xx, yy, TRACER[Math.min(2, Math.floor(q / 3))], (1 - q / 9) * (1 - age * 0.5));
      }
    }
  }
  // flak bursts: a flash, then a dark puff that spreads and thins
  for (let i = 0; i < 26; i++) {
    const t0 = i * 0.55 + hash(i, 3) * 0.4, a = t - t0; if (a < 0 || a > 2.4) continue;
    const x = 40 + hash(i, 1) * 400, y = 40 + hash(i, 2) * 120;
    if (a < 0.12) { for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) cv.blend(x + dx, y + dy, [255, 236, 180], 1 - Math.abs(dx * dy) * 0.5); continue; }
    const r = 1.5 + a * 2.2;
    for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) for (let dx = -Math.ceil(r); dx <= Math.ceil(r); dx++) {
      const d = Math.hypot(dx, dy * 1.2) / r; if (d > 1) continue;
      if (fbm((x + dx) * 0.4, (y + dy) * 0.4 + i, 2, 81) < 0.35 + d * 0.3) continue;
      cv.blend(x + dx + a * -1.5, y + dy, [30, 30, 36], (1 - a / 2.4) * 0.75 * (1 - d * 0.5));
    }
    if (a < 0.4) cv.blend(x, y, [255, 170, 80], 0.8 * (1 - a / 0.4));
  }
  return flashes;
}

export function render(t) {
  const cv = canvas(W, H);
  sky(cv, t);
  const flashes = flak(cv, t);
  // small (far) planes first
  for (const p of [...PLANES].sort((a, b) => a.len - b.len)) {
    const x0 = noseX(p, t);
    if (x0 > W + 4 || x0 + p.len < -4) continue;
    drawC47(cv, x0, p.y, p.len, t, p.seed);
  }
  drawMen(cv, t);
  ground(cv, t, flashes);
  return cv;
}
if (import.meta.url === `file://${process.argv[1]}`) cli(render, W, H);

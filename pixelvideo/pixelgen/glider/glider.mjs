// D-Day, "pegasus": two pixel shots of Operation Deadstick, 5-6 June 1944.
//  A (t 0-6):    "The first troops into France came by glider, in the dark, without engines." Above moonlit cloud a
//                Horsa on its tow rope; the rope is cast off (the Halifax tugs released the gliders as they crossed the
//                coast at 00:07, at about 7,000 ft) and the glider sinks silently toward the cloud.
//  B (t 100-112): "At sixteen minutes past midnight, the first glider crashed into the barbed wire around the canal
//                bridge." The Horsa comes in low over the field, touches down, skids and stops in the wire; the
//                bascule bridge with its counterweight tower on the right, a sentry on it; the men leave by the door
//                and one sentry fires a flare (Operation Deadstick, Wikipedia, after Ford 2002 and Fowler 2010).
// Horsa side profile traced from the Airspeed AS 51 Horsa three-view drawing (Commons "Horsa drawing.jpg"): glazed
// blunt nose, slab-sided cabin, high wing on the roof, door behind the cockpit, tapering rear fuselage, tall rounded
// fin; invasion stripes on the rear fuselage as in IWM photographs of the Deadstick gliders (Commons "Operation
// Deadstick canal bridge gliders.jpg"). The bridge after IWM B 5288 (Pegasus Bridge, 9 June 1944).
import { canvas, fbm, hash, clamp, smooth, band, ramp, mix, bt, cli } from '../lib.mjs';

export const W = 480, H = 270;
const SKY = ramp(7, 226, 0.3, 0.07, 0.36, 20);
const CLOUD = ramp(6, 222, 0.14, 0.14, 0.62, 14);
const BODY = ramp(5, 214, 0.12, 0.07, 0.36, 10);
const STRIPE = ramp(3, 212, 0.06, 0.34, 0.7, 6);
const GROUND = ramp(5, 150, 0.16, 0.04, 0.2, 18);
const STEEL = ramp(4, 220, 0.08, 0.05, 0.3, 8);
const WATER = ramp(4, 218, 0.3, 0.06, 0.4, 10);
const FLARE = [255, 246, 214];

// ---------------------------------------------------------------- the Horsa, side on: u from the nose (0..1), v down
// from the cabin roof, both in fuselage lengths (20.4 m)
function horsaPart(u, v, dent) {
  // nose: a blunt glazed round, crumpled back by `dent` after the crash
  const n0 = 0.09;
  let top, bot;
  if (u < n0) { const k = clamp((u - dent) / (n0 - dent)), e = Math.sqrt(Math.max(0, 1 - (1 - k) ** 2)); if (u < dent) return null; top = 0.065 - 0.065 * e; bot = 0.065 + 0.065 * e; }
  else if (u < 0.6) { top = 0; bot = 0.13; }
  else if (u < 0.96) { top = (u - 0.6) * 0.03; bot = 0.13 - (u - 0.6) * 0.11; }
  if (top !== undefined && u <= 0.96 && v >= top && v <= bot) {
    if (u > 0.63 && u < 0.78) return Math.floor((u - 0.63) / 0.03) % 2 === 0 ? 'white' : 'black';
    if (u < 0.085 && u > dent + 0.004 && v > top + 0.008 && v < 0.07) return (Math.floor(u / 0.022) + Math.floor(v / 0.03)) % 3 === 0 ? 'frame' : dent > 0 && hash(Math.floor(u * 400), Math.floor(v * 400)) > 0.5 ? 'hole' : 'glass';
    if (u > 0.15 && u < 0.19 && v > 0.04 && v < 0.12) return 'door';
    for (const w of [0.25, 0.28, 0.35, 0.41, 0.47, 0.52]) if (u > w && u < w + 0.014 && v > 0.07 && v < 0.086) return 'win';
    if (v > bot - 0.012) return 'belly';
    return v < top + 0.01 ? 'rim' : 'body';
  }
  // the wing on the roof, seen end on: a thick aerofoil section
  if (u > 0.31 && u < 0.56) { const k = (u - 0.31) / 0.25, th = 0.042 * Math.sqrt(k) * (1 - k) * 1.9; if (v < 0.006 && v > -th) return v < -th + 0.008 ? 'rim' : 'body'; }
  // fin and rudder: leading edge from the roof up to the rounded top, trailing edge down below the fuselage end
  if (u > 0.86 && u <= 1.0) {
    const lead = u < 0.94 ? -(u - 0.86) / 0.08 * 0.13 : -0.13 + ((u - 0.94) / 0.06) ** 2 * 0.05;
    if (v >= lead && v <= (u > 0.94 ? 0.075 : 0.02)) return u > 0.955 ? 'rudder' : v < lead + 0.01 ? 'rim' : 'body';
  }
  // tailplane edge-on at roof height, and its strut
  if (u > 0.87 && u < 0.99 && Math.abs(v + 0.004) < 0.006) return 'body';
  // undercarriage: nose wheel, main wheel under the wing with its struts
  const wheel = (cu, cv, r) => (u - cu) ** 2 + (v - cv) ** 2 < r * r;
  if (wheel(0.1, 0.168, 0.013) || wheel(0.43, 0.165, 0.018)) return 'tyre';
  if ((u > 0.098 && u < 0.103 && v > 0.13 && v < 0.16) || (Math.abs(u - 0.43 + (v - 0.13) * 0.9) < 0.004 && v > 0.12 && v < 0.155)) return 'strut';
  return null;
}
const PC = { body: BODY[2], rim: BODY[3], belly: BODY[1], rudder: BODY[1], door: BODY[0], win: BODY[0], glass: [120, 140, 170], frame: BODY[1], hole: [10, 12, 20], white: STRIPE[2], black: [18, 20, 26], tyre: [16, 16, 20], strut: BODY[1] };
// nose at (nx, ny = roof line at the nose), facing right; pitch in radians (positive = nose down)
function drawHorsa(cv, nx, ny, L, pitch, dent = 0, light = 1) {
  const c = Math.cos(pitch), s = Math.sin(pitch);
  for (let y = Math.floor(ny - L * 0.4); y <= Math.ceil(ny + L * 0.4); y++) for (let x = Math.floor(nx - L * 1.05); x <= Math.ceil(nx + L * 0.05); x++) {
    const dx = nx - (x + 0.5), dy = y + 0.5 - ny;
    // rotate into the glider's frame (nose to the right, so u grows to the left)
    const u = (dx * c + dy * s) / L, v = (-dx * s + dy * c) / L;
    const p = horsaPart(u, v, dent); if (!p) continue;
    let col = PC[p];
    if (light !== 1) col = mix(col, [255, 236, 200], clamp(light - 1) * 0.16);
    cv.put(x, y, col);
  }
}

// ---------------------------------------------------------------- shot A: above the cloud, the tow rope cast off
const MOON_A = [372, 46];
function skyA(cv, t, sink) {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const dm = Math.hypot(x - MOON_A[0], (y - MOON_A[1]) * 1.1);
    let c = SKY[band(clamp(0.12 + (y / H) * 0.3 + 0.55 * Math.exp(-dm / 80)), 7, x, y, 0.35)];
    // the cloud deck below, rising as the glider sinks; lit on top by the moon
    const top = 200 - sink + 10 * fbm(x * 0.012 + t * 0.06, 3, 4, 91);
    if (y > top) {
      const n = fbm(x * 0.02 + t * 0.12, y * 0.05, 5, 93);
      const lit = clamp(0.75 - (y - top) * 0.012 + (n - 0.5) * 0.9 + 0.25 * Math.exp(-Math.abs(x - MOON_A[0]) / 120));
      c = CLOUD[band(lit, 6, x, y, 0.4)];
    }
    // a few wisps passing above
    const w = fbm(x * 0.008 + t * 0.2, y * 0.03, 4, 95);
    if (w > 0.62 && y < top - 20) c = mix(c, CLOUD[3], smooth(0.62, 0.72, w) * 0.6);
    cv.put(x, y, c);
  }
  for (let y = -8; y <= 8; y++) for (let x = -8; x <= 8; x++) {
    const r = Math.hypot(x, y); if (r > 7.6) continue;
    cv.put(MOON_A[0] + x, MOON_A[1] + y, r > 6.8 ? [196, 204, 214] : fbm((x + 9) * 0.25, (y + 9) * 0.25, 3, 61) > 0.58 ? [205, 210, 214] : [232, 236, 236]);
  }
}
function shotA(t) {
  const cv = canvas(W, H);
  const REL = 1.9;                                   // the rope is cast off
  const after = Math.max(0, t - REL);
  const sink = after * after * 4 + after * 6;        // the cloud deck comes up as the glider sinks
  skyA(cv, t, sink);
  const L = 150, pitch = 0.02 + smooth(0, 1.5, after) * 0.07;
  const nx = 300 + Math.sin(t * 1.3) * 2, ny = 118 + Math.sin(t * 0.9) * 1.5;
  // the tow rope from the nose forward and up to the unseen tug; once cast off its end whips away and falls
  const ax = nx + 1, ay = ny + L * 0.05;
  for (let i = 0; i < 260; i++) {
    const k = i / 260;
    let x = ax + k * 220, y = ay - k * 70 + Math.sin(k * 3.14) * 6;
    if (after > 0) { const d = after * 420; x += d; y += after * after * 60 * (1 - k * 0.6) - after * 30 * k; if (k < 0.04) continue; }
    if (x > W || y < 0) break;
    cv.put(x, y, [52, 54, 60]);
  }
  drawHorsa(cv, nx, ny, L, pitch);
  return cv;
}

// ---------------------------------------------------------------- shot B: the landing by the canal bridge
const HOR = 214, MOON_B = [86, 42];
const BR = { x0: 396, tower: [400, 444], deck: 211 };
function skyB(cv, t, glow) {
  for (let y = 0; y < HOR; y++) for (let x = 0; x < W; x++) {
    const dm = Math.hypot(x - MOON_B[0], (y - MOON_B[1]) * 1.1);
    let c = SKY[band(clamp(0.13 + (y / HOR) * 0.33 + 0.5 * Math.exp(-dm / 70) + glow * 0.25), 7, x, y, 0.35)];
    const n = fbm(x * 0.007 + t * 0.003, y * 0.02, 5, 101);
    if (n > 0.56) { const lit = clamp(0.4 + 0.4 * Math.exp(-dm / 100) - (y / HOR) * 0.2 + glow * 0.3); c = mix(c, CLOUD[band(lit, 6, x, y, 0.35)], smooth(0.56, 0.66, n) * 0.8); }
    cv.put(x, y, c);
  }
  for (let y = -7; y <= 7; y++) for (let x = -7; x <= 7; x++) {
    const r = Math.hypot(x, y); if (r > 6.6) continue;
    cv.put(MOON_B[0] + x, MOON_B[1] + y, r > 5.8 ? [196, 204, 214] : fbm((x + 9) * 0.3, (y + 9) * 0.3, 3, 61) > 0.58 ? [205, 210, 214] : [232, 236, 236]);
  }
}
// poplars and hedges along the far side of the field, then the field itself
function landB(cv, t, glow) {
  for (let x = 0; x < W; x++) {
    let h = 5 + 4 * fbm(x * 0.04, 1, 4, 111);
    const clump = fbm(x * 0.035, 2, 3, 113); if (clump > 0.5 && x < 390) h += Math.sqrt(clump - 0.5) * 34 * (0.8 + 0.4 * fbm(x * 0.2, 5, 2, 115));
    const top = Math.round(HOR - h);
    for (let y = top; y < HOR; y++) { const lit = y - top < 2 && fbm(x * 0.3, y * 0.3, 2, 119) > 0.45; cv.put(x, y, GROUND[lit ? 2 : y < top + 6 ? 1 : 0]); }
  }
  for (let y = HOR; y < H; y++) for (let x = 0; x < W; x++) {
    const n = fbm(x * 0.06, y * 0.25, 3, 117);
    const v = clamp(0.35 + (y - HOR) / 90 + (n - 0.5) * 0.5 + glow * 0.3);
    cv.put(x, y, GROUND[band(v * 0.8, 5, x, y, 0.45)]);
  }
}
// the bascule bridge: the counterweight frame on the near bank, the deck across the canal
function bridgeB(cv, glow) {
  const st = (k) => mix(STEEL[k], [255, 240, 200], glow * 0.25);
  // the canal: a band of moonlit water under the deck
  for (let y = BR.deck + 2; y < BR.deck + 12; y++) for (let x = BR.x0 - 6; x < W; x++) cv.put(x, y, WATER[band(clamp(0.28 + (fbm(x * 0.08, y * 0.6, 2, 123) - 0.5) * 0.4 + (Math.abs(x - 440) < 6 ? 0.3 : 0) + glow * 0.3), 4, x, y, 0.4)]);
  // deck and railings
  for (let x = BR.x0; x < W; x++) { cv.put(x, BR.deck, st(2)); cv.put(x, BR.deck + 1, st(1)); if (x % 4 === 0) for (let y = BR.deck - 5; y < BR.deck; y++) cv.put(x, y, st(1)); cv.put(x, BR.deck - 5, st(2)); }
  // the counterweight tower: two lattice side frames and the heavy box on top
  const [t0, t1] = BR.tower;
  for (let y = 150; y < BR.deck; y++) for (let x = t0; x <= t1; x++) {
    const edge = x === t0 || x === t1 || x === t0 + 1 || x === t1 - 1;
    const lat = (x - t0 + y) % 9 === 0 || (t1 - x + y) % 9 === 0;
    if (edge || lat) cv.put(x, y, st(edge ? 1 : 0));
  }
  for (let y = 134; y < 152; y++) for (let x = t0 - 5; x <= t1 + 5; x++) cv.put(x, y, st(y < 136 ? 3 : y < 138 ? 2 : 1));
  for (let x = t0 - 5; x <= t1 + 5; x += 7) cv.put(x, 144, st(3));
}
function wireB(cv, broken) {
  // a barbed wire fence on short posts across the approach to the bridge
  for (let x = 338; x < 392; x++) {
    const hit = broken > 0 && x < 338 + broken * 30;
    for (const h of [3, 6, 9]) {
      const y = 222 - h + (hit ? Math.round(h * 0.5) : 0) + (x % 2 ? 0 : (hash(x, h) > 0.6 ? 1 : 0));
      cv.put(x, y, [60, 62, 70]);
      if ((x + h) % 4 === 0) cv.put(x, y - 1, [90, 92, 100]);
    }
    if (x % 8 === 0) for (let y = 211; y < 223; y++) cv.put(hit ? x + (222 - y) * 0.6 : x, y, [48, 40, 32]);
  }
}
function personB(cv, x, y, run, col = [14, 14, 18]) {
  for (let q = 0; q < 5; q++) cv.put(x, y - q, col);
  cv.put(x, y - 5, col);
  const s = run ? (Math.floor(run * 8) % 2 ? 1 : -1) : 0;
  cv.put(x - s, y + 1, col); cv.put(x + s, y + 1, col);
  if (run) cv.put(x + 1, y - 3, col);
}
const sparkRnd = (i, k) => hash(i * 3.1, k * 7.7, 9);
function shotB(t) {
  const cv = canvas(W, H);
  const L = 140;
  // the flight path: glide in, flare out, touch down at T1, skid, hit the wire at T2
  const T1 = 3.1, T2 = 5.6, TF = 8.4;
  const flare = t > TF ? Math.exp(-((t - TF - 0.6) ** 2) / 4) * smooth(TF, TF + 0.6, t) : 0;
  const glow = flare * 0.9;
  skyB(cv, t, glow);
  landB(cv, t, glow);
  bridgeB(cv, glow);
  let nx, ny, pitch;
  const gy = 224 - 0.181 * L;                                   // roof line when the wheels are on the ground
  if (t < T1) { const k = t / T1; nx = -40 + k * 285; ny = 80 + (gy - 80) * (1 - (1 - k) ** 1.6); pitch = 0.1 * (1 - smooth(0.6, 1, k)); }
  else if (t < T2) { const k = (t - T1) / (T2 - T1); nx = 245 + 95 * (1 - (1 - k) ** 1.7); ny = gy + (k < 0.25 ? -Math.sin(k / 0.25 * Math.PI) * 4 : 0); pitch = -0.01; }
  else { nx = 340 + 4 * smooth(T2, T2 + 0.2, t); ny = gy + 2; pitch = 0.035; }
  const dent = t > T2 ? 0.035 * smooth(T2, T2 + 0.15, t) : 0;
  if (t > 4) { const k = (t - 4) / 8; drawHorsa(cv, 40 + k * 150, 60 + k * 70, 34, 0.12, 0, 1 + glow); }
  wireB(cv, smooth(T2 - 0.1, T2 + 0.3, t));
  drawHorsa(cv, nx, ny, L, pitch, dent, 1 + glow);
  // sparks from the skid while it slides
  if (t > T1 && t < T2 + 0.2) for (let i = 0; i < 26; i++) {
    const a = ((t * 7 + i / 26) % 1), sx = nx - L * 0.44 - a * 30, sy = 224 - a * 10 + a * a * 14;
    if (sparkRnd(i, Math.floor(t * 7)) > 0.5) cv.blend(sx, sy, [255, 210, 120], 1 - a);
  }
  // dust thrown up by the skid and the crash, drifting and settling
  for (let i = 0; i < 90; i++) {
    const t0 = T1 + (i / 90) * (T2 - T1 + 0.6), a = t - t0; if (a < 0 || a > 4) continue;
    const ox = 245 + ((t0 - T1) / (T2 - T1)) * 95 - L * 0.45 + (hash(i, 1) - 0.5) * 30, r = 2 + a * 3;
    const x = ox - a * 6 + (hash(i, 2) - 0.5) * 26, y = 221 - a * 6 - hash(i, 3) * 6;
    for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) if (dx * dx + dy * dy < r * r && fbm((x + dx) * 0.3, (y + dy) * 0.3, 2, 121) > 0.5) cv.blend(x + dx, y + dy, [128, 132, 140], 0.16 * (1 - a / 4));
  }
  // the men leave by the door behind the cockpit and run for the bridge
  if (t > T2 + 0.9) for (let i = 0; i < 9; i++) {
    const a = t - (T2 + 0.9 + i * 0.32); if (a < 0) continue;
    const x = nx - L * 0.17 + a * 18, y = 225 + (i % 3);
    if (x < BR.x0) personB(cv, x, y, a);
    else personB(cv, Math.min(470, x), BR.deck - 1, a);
  }
  // the two sentries on the bridge; one fires a flare
  personB(cv, 452, BR.deck - 1, 0);
  if (t < 7.6) personB(cv, 468, BR.deck - 1, 0); else personB(cv, 468 + (t - 7.6) * 12, BR.deck - 1, t - 7.6);
  if (t > TF) {
    const a = t - TF, fx = 452 - a * 5, fy = BR.deck - 6 - Math.min(a, 1.2) * 110 + Math.max(0, a - 1.2) * 6;
    for (let q = 0; q < Math.min(30, a * 60); q++) cv.blend(452 + (fx - 452) * (1 - q / 30), fy + q * 3.5 * Math.min(1, 1.2 / Math.max(a, 0.1)), [255, 200, 150], 0.4 * (1 - q / 30));
    for (let dy = -14; dy <= 14; dy++) for (let dx = -14; dx <= 14; dx++) { const d = Math.hypot(dx, dy); if (d < 14) cv.blend(fx + dx, fy + dy, d < 2.2 ? FLARE : [255, 214, 150], d < 2.2 ? 1 : 0.28 * (1 - d / 14) ** 1.5 * (0.6 + 0.4 * bt(Math.round(fx + dx), Math.round(fy + dy)))); }
  }
  return cv;
}

export function render(t) { return t >= 100 ? shotB(t - 100) : shotA(t); }
if (import.meta.url === `file://${process.argv[1]}`) cli(render, W, H);

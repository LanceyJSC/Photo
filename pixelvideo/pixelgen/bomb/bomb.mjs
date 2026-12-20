// D-Day, armada line 2: "In the dark, more than two thousand bombers had already struck the coast.
// At first light, the warships opened fire."
// View from a ship's deck ~3.5 km off Omaha Beach, looking south at the bluffs (east = left).
// References: US Navy 80-G-352818 "Omaha Beach seen from the sea, 6 June 1944" (bluff line, spire, hedgerow trees,
// white smoke rolling east along the bluff) and 80-G-352840 "A US Navy destroyer bombards the coast near Pointe du Hoc".
// Runs the downloaded skills' own code: pixelfx (dirt-explosion frames for the shell bursts) and Codixel
// (Smoke columns for the fires, resize for scaling effect frames). Sea and sky from the dawn renderer.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
import { ddSprite } from './dd.mjs';
const require = createRequire(import.meta.url);
const SK = '/tmp/claude-0/s/584133298880/scratchpad/skills';
const P = require(`${SK}/codixel/core/pixel.js`);

export const WW = 640, H = 270, HZ = 132;
const B = JSON.parse(fs.readFileSync(new URL('./bluff.json', import.meta.url)));

// ---------------------------------------------------------------- noise, colour, dither (as dawn.mjs)
const fract = (v) => v - Math.floor(v);
const hash = (x, y, s = 0) => fract(Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453);
const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
const fbm = (x, y, o = 4, s = 0) => { let v = 0, a = 0.5, f = 1, n = 0; for (let i = 0; i < o; i++) { v += a * vnoise(x * f, y * f, s + i * 13); n += a; a *= 0.5; f *= 2; } return v / n; };
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const bt = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
const band = (v, n, x, y, strip = 0.3) => {
  const f = clamp(v) * (n - 1), k = Math.floor(f), r = f - k;
  if (r > 1 - strip / 2 && k < n - 1) return bt(x, y) < (r - (1 - strip / 2)) / strip ? k + 1 : k;
  if (r < strip / 2 && k > 0) return bt(x, y) < (strip / 2 - r) / strip ? k - 1 : k;
  return k;
};
const hsl = (h, s, l) => {
  const a = s * Math.min(l, 1 - l), f = (n) => { const k = (n + h / 30) % 12; return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return [f(0) * 255, f(8) * 255, f(4) * 255].map(Math.round);
};
const ramp = (n, hue, sat, l0, l1, shift = 30, drop = 0.35) => Array.from({ length: n }, (_, i) => {
  const u = n === 1 ? 0.5 : i / (n - 1), h = hue + (u - 0.5) * shift * (hue > 150 && hue < 300 ? -1 : 1);
  return hsl((h + 360) % 360, sat * (1 - drop * Math.abs(u - 0.5) * 2), l0 + (l1 - l0) * u);
});
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

// ---------------------------------------------------------------- palettes (muted, overcast 06:00)
const CLOUD = ramp(6, 214, 0.06, 0.46, 0.8, 14);
const GLOW = ramp(4, 32, 0.22, 0.56, 0.76, 10);   // the sun just up behind cloud, low in the east (left)
const SEA = ramp(8, 204, 0.08, 0.16, 0.68, 20);
const FOAM = ramp(3, 200, 0.06, 0.66, 0.86, 10);
const GRASS = ramp(5, 86, 0.14, 0.17, 0.43, 36);    // bluff face: rough grass and scrub
const SCAR = ramp(4, 40, 0.14, 0.34, 0.6, 18);   // bare sandy-clay slips on the face
const TREE = ramp(4, 110, 0.16, 0.1, 0.3, 40);    // hedgerow trees on the plateau
const SAND = ramp(3, 42, 0.14, 0.5, 0.66, 12);
const SHINGLE = ramp(2, 220, 0.04, 0.3, 0.4, 10);
const SMOKE = ramp(6, 36, 0.05, 0.36, 0.86, 14);  // white-grey smoke of grass fires and HE bursts (photo)
const DUST = ramp(5, 32, 0.09, 0.22, 0.56, 20);    // earth thrown up by a burst

// ---------------------------------------------------------------- optics
const RAD = 0.0004, CAMH = 10, CX = WW / 2, COAST = 3500;
const rowDist = (y) => CAMH / (RAD * Math.max(0.35, y - HZ + 0.5));
const WL = HZ + Math.round(CAMH / (RAD * COAST));   // waterline row at the beach
const BTOP = WL - 3 - 30;                           // bluff edge row (face 30 px, sand 3 px)
const LANDHAZE = 0.3;

function skyCol(x, y) {
  const v = clamp(y / HZ), east = 1 - smooth(0, 380, x), low = smooth(0.55, 1, v);
  const f = clamp(0.25 + v * 0.55) * (CLOUD.length - 1), k = Math.floor(f);
  let c = mix(CLOUD[k], CLOUD[Math.min(CLOUD.length - 1, k + 1)], f - k);
  return mix(c, GLOW[1], east * low * 0.45);
}

// ---------------------------------------------------------------- sea (dawn.mjs model, lower camera)
const FIELDS = [
  [32, 0.45, 0.5, 1], [18, 0.3, -0.5, 2], [10, 0.2, 1.0, 3], [5.5, 0.12, -0.9, 4], [3, 0.07, 0.2, 5], [1.6, 0.04, 0.9, 6], [0.9, 0.022, -0.4, 7],
].map(([L, a, dir, s]) => ({ L, a, s, ca: Math.cos(dir), sa: Math.sin(dir), c: Math.sqrt((9.81 * L) / (2 * Math.PI)) }));
function seaH(X, Z, t, foot) {
  let h = 0;
  for (const F of FIELDS) {
    const att = 1 - smooth(F.L / 3, F.L * 1.1, foot);
    if (att <= 0) continue;
    const al = Z * F.ca + X * F.sa, ac = X * F.ca - Z * F.sa; // wind sea running toward the coast, from the WNW
    h += F.a * att * (fbm((al - F.c * t) / F.L, ac / (F.L * 1.5), 3, F.s * 17) - 0.5) * 2;
  }
  return h;
}
function seaPixel(x, y, t) {
  const z = rowDist(y), X = (x - CX) * RAD * z;
  const fx = RAD * z, fz = (z * z * RAD) / CAMH;
  const ex = Math.max(0.4, fx), ez = Math.max(0.4, fz);
  const sx = (seaH(X + ex, z, t, fz) - seaH(X - ex, z, t, fz)) / (2 * ex);
  const sz = (seaH(X, z + ez, t, fz) - seaH(X, z - ez, t, fz)) / (2 * ez);
  let nx = -sx, ny = 1, nz = -sz; const nl = Math.hypot(nx, ny, nz); nx /= nl; ny /= nl; nz /= nl;
  const th = RAD * Math.max(0.35, y - HZ + 0.5);
  const vy = -Math.sin(th), vz = Math.cos(th);
  const dot = vy * ny + vz * nz, ry = vy - 2 * dot * ny;
  const cosi = clamp(-dot, 0, 1), F = 0.02 + 0.98 * (1 - cosi) ** 5;
  const elev = Math.asin(clamp(ry, -1, 1));
  const skyRow = HZ - clamp(elev / RAD, 0, HZ - 1);
  const sc = skyCol(x, skyRow), body = hsl(198, 0.14, 0.11);
  let col = mix(body, sc, clamp(F * 0.9));
  const far = smooth(4, 30, fz);
  if (far > 0) {
    const st = fbm(X / 14 + t * 0.15, y * 0.85 + z / 40, 3, 41) - 0.5;
    col = mix(col, st > 0 ? sc : body, clamp(Math.abs(st) * 1.1) * 0.28 * far);
  }
  let foam = 0;
  if (fx < 3.5) {
    const cellX = X / 7 + t * 0.2, cellZ = (z + t * 4.5) / Math.max(5, fz * 1.4);
    const ix = Math.floor(cellX), iz = Math.floor(cellZ), q = hash(ix, iz, 77);
    if (q > 0.93) {
      const life = fract(t * 0.25 + hash(ix, iz, 78));
      const cx = ix + 0.5 + (hash(ix, iz, 79) - 0.5) * 0.5, len = 0.25 + life * 0.35;
      const dxc = Math.abs(cellX - cx), dzc = Math.abs(cellZ - iz - 0.5);
      if (dxc < len && dzc < 0.25) foam = (1 - life) ** 1.5 * (1 - dxc / len) * 1.5 * (0.6 + 0.4 * hash(ix, iz, 80));
    }
    foam *= 1 - smooth(1.2, 3.5, fx);
  }
  return { col, foam, z };
}

// ---------------------------------------------------------------- effects from the skills
// pixelfx dirt-explosion, rendered by pixelfx's own renderer (fxdump.mjs -> .bin: w,h,n then RGBA frames)
function loadFx(file) {
  const b = fs.readFileSync(file), w = b.readUInt32LE(0), h = b.readUInt32LE(4), n = b.readUInt32LE(8);
  const frames = [];
  for (let i = 0; i < n; i++) {
    const buf = new P.Buf(w, h), src = b.subarray(12 + i * w * h * 4, 12 + (i + 1) * w * h * 4);
    for (let p = 0; p < w * h; p++) { const a = src[p * 4 + 3]; if (a) buf.px[p] = ((a << 24) | (src[p * 4 + 2] << 16) | (src[p * 4 + 1] << 8) | src[p * 4]) >>> 0; }
    frames.push(buf);
  }
  return { w, h, n, frames };
}
const DIRT = loadFx('/tmp/claude-0/s/584133298880/scratchpad/fx/dirt-explosion.bin');
const DIRT_O = [130, 206];
const scaled = new Map();
function dirtFrame(i, s) { // Codixel resize (area average with alpha), cached per scale
  const key = `${i}:${s}`;
  if (!scaled.has(key)) scaled.set(key, P.resize(DIRT.frames[i], Math.max(1, Math.round(DIRT.w * s)), Math.max(1, Math.round(DIRT.h * s)), { alpha: 0.45 }));
  return scaled.get(key);
}

// Smoke plumes of the fires: rise, then run east (left) on the WNW wind (~4 m/s = ~3 px/s here) and widen.
// Density is billow noise carried with the wind; shaded in flat bands, lit on top, dither only at the edges
// (Codixel P.fbm / P.ditherIndex).
const WIND = 3.2;
export const FIRES = [ // inland fires from the night bombing (the bombs fell behind the bluffs): x, source row, ...
  { x: 176, y: BTOP + 2, rise: 34, r0: 6, k: 0.12, s: 1.0, t0: -300, inland: true },
  { x: 318, y: BTOP + 2, rise: 28, r0: 5, k: 0.11, s: 0.9, t0: -300, inland: true },
  { x: 586, y: BTOP + 2, rise: 26, r0: 5, k: 0.1, s: 0.85, t0: -300, inland: true },
];
function plumeD(f, x, y, t) {
  const age = (f.x - x) / WIND + 0.6;                    // seconds since this smoke left the fire
  if (age < 0 || age > t - f.t0) return 0;
  const front = smooth(0, 1.6, t - f.t0 - age);           // the leading edge of new smoke is soft
  const yc = f.y - 2 - f.rise * (1 - Math.exp(-age / 3)), r = f.r0 + f.k * age * WIND;
  const dy = (y - yc) / r;
  if (dy < -1.6 || dy > 1.6) return 0;
  const near = smooth(0.2, 1.4, age);
  const bill = P.fbm((x + WIND * t) * 0.07, y * 0.1 - t * 0.05, 4, 51);
  const prof = 1 - dy * dy * (0.55 + 0.25 * bill);
  return clamp(prof * 1.25 + (bill - 0.5) * 1.6, 0, 1.2) * f.s * near * front * (1 - smooth(140, 300, age * WIND));
}
function plumeColumn(f, x, y, t) { // the hot column right above the fire before the wind takes it
  const h = (f.y - y) / (f.rise + 4); if (h < 0 || h > 1.1) return 0;
  const dx = (x - f.x + h * h * 4) / (f.r0 + 1 + h * 2);
  const n = P.fbm(x * 0.12, y * 0.12 + t * 0.9, 3, 53);
  return clamp(1 - dx * dx + (n - 0.5) * 1.2 - h * 0.3) * f.s;
}

// shell bursts on the bluff: x, row of impact, scale, time
export const BURSTS = [
  [372, BTOP + 3, 0.24, 6.95], [208, BTOP + 22, 0.24, 7.3], [520, BTOP + 12, 0.28, 7.6],
  [262, BTOP + 6, 0.26, 7.85], [448, BTOP + 20, 0.22, 8.1], [120, BTOP + 10, 0.26, 8.3],
];

const DDZ = 2600, DDL = Math.round(106 / (RAD * DDZ)), DD = ddSprite(DDL), DDX = 300, DDV = 2.4;
// salvos: [mount index, time] -- "opened fire" at scene t 6.86
export const SALVOS = [[0, 6.9], [1, 6.95], [2, 7.15], [3, 7.2], [0, 8.2], [1, 8.25]];

// ---------------------------------------------------------------- frame
export function renderWorld(t, o = {}) {
  const img = new Uint8ClampedArray(WW * H * 3);
  const put = (x, y, c) => { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= WW || y >= H) return; const i = (y * WW + x) * 3; img[i] = c[0]; img[i + 1] = c[1]; img[i + 2] = c[2]; };
  const get = (x, y) => { const i = (y * WW + x) * 3; return [img[i], img[i + 1], img[i + 2]]; };
  const blend = (x, y, c, a) => { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= WW || y >= H || a <= 0) return; put(x, y, mix(get(x, y), c, clamp(a))); };
  const haze = (c, k = LANDHAZE, x = 300) => mix(c, skyCol(x, HZ - 6), k);
  const drawSmoke = (fires, hz) => {
    if (!fires.length) return;
    const dens = new Float32Array(WW * H);
    for (const f of fires) for (let y = 0; y < WL; y++) for (let x = 0; x < WW; x++) {
      const d = plumeD(f, x, y, t);
      if (d > dens[y * WW + x]) dens[y * WW + x] = d;
    }
    for (let y = 1; y < WL - 1; y++) for (let x = 0; x < WW; x++) {
      const d = dens[y * WW + x]; if (d < 0.3) continue;
      const top = d - dens[(y - 3 < 0 ? 0 : y - 3) * WW + x];
      const lum = clamp(0.45 + top * 0.9 + (d - 0.6) * 0.25);
      const c = SMOKE[P.ditherIndex(lum, SMOKE.length, x, y, 0.35)];
      if (d > 0.42 || P.bt(x, y) < (d - 0.3) / 0.12) put(x, y, haze(c, hz));
    }
  };

  // sky: low overcast deck, soft rolls, paler and warmer low in the east
  for (let y = 0; y < WL; y++) for (let x = 0; x < WW; x++) {
    const v = y / HZ, east = 1 - smooth(0, 380, x), low = smooth(0.5, 1, v);
    const n = fbm(x * 0.008 + t * 0.01, y * 0.05, 4, 21), n2 = fbm(x * 0.02 + t * 0.015, y * 0.09, 3, 23);
    let lum = clamp(0.3 + v * 0.62 - (n - 0.5) * 0.36 - (n2 - 0.5) * 0.12 * (1 - v));
    let c = CLOUD[band(lum, CLOUD.length, x, y, 0.4)];
    c = mix(c, GLOW[band(0.2 + east * low * 0.6, GLOW.length, x, y)], east * low * 0.55);
    put(x, y, c);
  }
  drawSmoke(FIRES, 0.3);
  // the fires' glow under the smoke while it is still dark
  const dark = 1 - smooth(3.2, 6.2, t);
  if (dark > 0) for (const f of FIRES) for (let i = -5; i <= 5; i++) for (let k = 0; k < 4; k++) {
    const a = (1 - Math.abs(i) / 6) * (1 - k / 4) * dark * (0.6 + 0.4 * P.fbm(i * 0.5, t * 3, 2, f.x));
    if (P.bt(f.x + i, f.y - k) < a) put(f.x + i, f.y - k, mix([255, 150, 60], [255, 210, 120], k / 4));
  }
  // plateau: hedgerow trees and a church spire (80-G-352818 shows a spire behind the smoke), then the bluff
  for (let x = 0; x < WW; x++) {
    const tr = B.trees_s[x] | 0, bump = Math.round((fbm(x * 0.15, 3, 2, 31) - 0.5) * 4);
    const top = BTOP - Math.max(0, tr + bump) ;
    for (let y = top; y < BTOP; y++) {
      const lit = (fbm(x * 0.25, y * 0.3, 2, 33) - 0.5) + (y - top < 2 ? 0.25 : 0) - (y - top) / 30;
      put(x, y, haze(TREE[band(clamp(0.45 + lit), TREE.length, x, y, 0.3)], LANDHAZE + 0.05));
    }
  }
  // Vierville church: nave roof and a square tower with a spire, behind the first hedgerow (80-G-352818)
  const SP = 132, CH = haze(TREE[0], LANDHAZE + 0.12), CHL = haze(SCAR[1], LANDHAZE + 0.2);
  for (let i = -9; i <= 0; i++) for (let k = 0; k < 4; k++) put(SP + i, BTOP - 7 - k, k === 3 ? CH : CHL);
  for (let i = 0; i < 4; i++) for (let k = 0; k < 9; k++) put(SP + i, BTOP - 7 - k, i === 0 ? CHL : CH);
  for (let k = 0; k < 9; k++) { const w = k < 3 ? 3 : k < 6 ? 2 : 1; for (let i = 0; i < w; i++) put(SP + (k < 3 ? 0 : 1) + i, BTOP - 16 - k, CH); }
  // bluff face: grass with bare slips, mapped from the photo, lit from the low east (left), slope darkens down
  for (let x = 0; x < WW; x++) for (let j = 0; j < 30; j++) {
    const y = BTOP + j, g = B.face[Math.min(29, j)][x] / 255;
    const scar = smooth(0.62, 0.78, g + (fbm(x * 0.2, j * 0.3, 2, 41) - 0.5) * 0.18);
    const gully = fbm(x * 0.07, 7, 3, 43);
    let lum = 0.6 - j / 75 + (fbm(x * 0.05, j * 0.1, 2, 45) - 0.5) * 0.45 + (gully - 0.5) * 0.55 + (j < 2 ? 0.22 : 0) + (g - 0.5) * 0.25;
    let c = GRASS[band(clamp(lum), GRASS.length, x, y, 0.3)];
    if (scar > 0.5) c = SCAR[band(clamp(lum * 0.8 + 0.1), SCAR.length, x, y, 0.3)];
    put(x, y, haze(c));
  }
  for (let x = 0; x < WW; x++) { // shingle bank and sand
    put(x, WL - 3, haze(SHINGLE[hash(x, 1) > 0.5 ? 1 : 0]));
    put(x, WL - 2, haze(SAND[band(0.4 + (hash(x, 2) - 0.5) * 0.4, 3, x, WL - 2)]));
    put(x, WL - 1, haze(SAND[2]));
  }
  // burst sites keep burning: billowing white-grey smoke rolling east (photo 80-G-352818)
  drawSmoke(BURSTS.filter((b) => t > b[3] + 1.0).map(([bx, by, sc, t0]) => ({ x: bx + 6, y: by - 4, rise: 12 * sc / 0.25, r0: 5, k: 0.12, s: 1.05, t0: t0 + 1.0 })), 0.15);
  // shell bursts (pixelfx dirt-explosion), recoloured into the scene: earth below, white-grey smoke above
  // shell bursts: pixelfx dirt-explosion gives the motion (flash, V of earth, billow, settle); its coverage is used
  // as density and shaded in the scene's ramps: dark earth low and in the throw, grey-white smoke above
  if (o.fire !== false) for (const [bx, by, s, t0] of BURSTS) {
    const fi = Math.floor((t - t0) * 30); if (fi < 0 || fi >= DIRT.n) continue;
    const fr = dirtFrame(fi, s), ox = Math.round(bx - DIRT_O[0] * s), oy = Math.round(by - DIRT_O[1] * s);
    const A = (i, j) => (i < 0 || j < 0 || i >= fr.w || j >= fr.h ? 0 : (fr.px[j * fr.w + i] >>> 24) / 255);
    for (let j = 0; j < fr.h; j++) for (let i = 0; i < fr.w; i++) {
      const c = fr.px[j * fr.w + i]; if (!(c >>> 24)) continue;
      const [r, g, b] = P.unpack(c), lum = (r * 0.3 + g * 0.55 + b * 0.15) / 255;
      const X = ox + i, Y = oy + j;
      if (fi < 3 && A(i, j) > 0.3 && Math.hypot(i - DIRT_O[0] * s, (j - DIRT_O[1] * s) * 1.4) < 3 + fi * 1.5) { put(X, Y, fi === 0 ? [255, 250, 228] : [255, 214, 140]); continue; }
      if (r > 200 && g > 120 && b < 140 && r - b > 80) { if (fi < 6) put(X, Y, [236, 170, 96]); continue; }
      const top = A(i, j) - A(i, j - 2), earth = lum < 0.38 || fi < 8;
      const v = clamp(0.42 + top * 0.6 + (P.fbm(X * 0.3, Y * 0.3 + t, 2, 71) - 0.5) * 0.3);
      const nb = A(i - 1, j) + A(i + 1, j) + A(i, j - 1) + A(i, j + 1); if (nb < 1.2) continue; // no lone specks
      const col = earth ? DUST[P.ditherIndex(v * 0.8, DUST.length, X, Y, 0.35)] : SMOKE[P.ditherIndex(v * 0.72, SMOKE.length, X, Y, 0.35)];
      put(X, Y, haze(col, 0.2));
    }
  }
  // sea
  for (let y = WL; y < H; y++) for (let x = 0; x < WW; x++) {
    const s = seaPixel(x, y, t);
    const lum = (s.col[0] * 0.3 + s.col[1] * 0.55 + s.col[2] * 0.15) / 255;
    let c = SEA[band(clamp((lum - 0.06) / 0.55), SEA.length, x, y, 0.28)];
    c = mix(c, s.col, 0.25);
    const fcol = (k) => mix(FOAM[k], c, clamp((s.z - 400) / 2600) * 0.55);
    if (s.foam > 0.55) c = fcol(band(clamp((s.foam - 0.55) * 1.6), FOAM.length, x, y));
    else if (s.foam > 0.3 && bt(x, y) < (s.foam - 0.3) * 4) c = mix(c, fcol(0), 0.6);
    put(x, y, c);
  }
  // surf line along the beach
  for (let x = 0; x < WW; x++) if (hash(x, Math.floor(t * 2), 5) > 0.45) put(x, WL, haze(FOAM[1], 0.25));
  // USS Satterlee-class destroyer 2.6 km out, steaming east (left) at ~5 kn, broadside to the coast
  const dwl = HZ + Math.round(CAMH / (RAD * DDZ)), dx0 = Math.round(DDX - DDV * t), bob = Math.round(Math.sin(t * 1.1) * 0.4);
  const DC = { 1: hsl(214, 0.05, 0.4), 2: hsl(222, 0.1, 0.2), 3: hsl(216, 0.08, 0.16) }, LIT = hsl(210, 0.05, 0.54), dhz = 0.16;
  for (let j = 0; j < DD.h; j++) for (let i = 0; i < DD.w; i++) {
    const v = DD.m[j * DD.w + i]; if (!v) continue;
    const topE = v === 1 && (j === 0 || !DD.m[(j - 1) * DD.w + i]);
    put(dx0 + i, dwl - DD.h + 1 + j + bob, haze(topE ? LIT : DC[v], dhz));
  }
  for (let i = -2; i < DD.w + 6; i++) { // reflection under the hull, bow wave and wake
    if (i >= 0 && i < DD.w && hash(i, Math.floor(t * 4), 3) > 0.4) blend(dx0 + i, dwl + 1 + bob, DC[2], 0.4);
    const bowW = i < 6 ? (6 - i) / 6 : 0, wake = i > DD.w - 4 ? 0.7 : 0;
    if ((bowW > 0 && hash(i, Math.floor(t * 6), 4) < bowW) || (wake && hash(i, Math.floor(t * 5), 6) < 0.5)) put(dx0 + i - 1, dwl + bob, FOAM[1]);
  }
  // gunfire toward the coast (away from us): flash behind the gunhouse, then a brownish cordite puff drifting east
  for (const [gi, tf] of SALVOS) {
    const tt = t - tf; if (tt < 0 || tt > 4) continue;
    const [gx, gy] = DD.guns[gi], fx = dx0 + gx, fy = dwl - DD.h + 1 + gy + bob - 1;
    if (tt < 0.1) { // muzzle blast: ragged, thrown up and away toward the coast; two frames hot, one dull
      const fr = Math.floor(tt * 30), R0 = fr === 0 ? 6 : fr === 1 ? 4 : 2.5;
      for (let dy = -9; dy <= 4; dy++) for (let ddx = -10; ddx <= 10; ddx++) {
        const ang = Math.atan2(dy + 2, ddx * 0.7), rr = Math.hypot(ddx * 0.7, dy + 2);
        const lim = R0 * (0.55 + 0.9 * P.fbm(ang * 1.6 + gi * 3 + fr, tf, 2, 63)) * (dy < -1 ? 1.25 : 0.8);
        if (rr > lim) continue;
        const u = rr / lim;
        put(fx + ddx, fy + dy, fr === 2 ? (u < 0.5 ? [214, 120, 60] : [150, 90, 60]) : u < 0.35 ? [255, 252, 232] : u < 0.7 ? [255, 222, 140] : [246, 150, 64]);
      }
      if (fr < 2) for (let ddx = -14; ddx <= 14; ddx++) if (P.bt(fx + ddx, dwl + 2) < 0.5 - Math.abs(ddx) / 30) blend(fx + ddx, dwl + 2 + (ddx & 1), [255, 220, 150], 0.5);
    }
    if (tt > 2.6) continue;
    const pr = 2.5 + tt * 3.4, pcx = fx - tt * WIND * 1.2 - 2, pcy = fy - 3 - tt * 1.6;
    for (let dy = -Math.ceil(pr); dy <= Math.ceil(pr); dy++) for (let ddx = -Math.ceil(pr * 1.4); ddx <= Math.ceil(pr * 1.4); ddx++) {
      const X = Math.round(pcx + ddx), Y = Math.round(pcy + dy);
      const n = P.fbm(X * 0.2 + t * 0.6, Y * 0.2, 3, 61), q = (ddx / (pr * 1.4)) ** 2 + (dy / pr) ** 2;
      const d = (1 - q) * 1.2 + (n - 0.5) * 1.3 - smooth(0.6, 2.6, tt) * 1.1;
      if (d < 0.2 || Y >= dwl - 1 + (X > dx0 && X < dx0 + DD.w ? 0 : 1)) continue;
      const lum = clamp(0.4 + (dy < 0 ? 0.25 : -0.05) + (n - 0.5) * 0.4);
      const c = mix(SMOKE[P.ditherIndex(lum + 0.1, SMOKE.length, X, Y, 0.35)], [150, 140, 122], 0.15);
      if (P.bt(X, Y) < clamp((d - 0.2) / 0.35) * (1 - tt / 2.6) * 1.6) put(X, Y, c);
    }
  }
  // first light: the whole scene comes up from pre-dawn blue as the narration says "At first light"
  const k = smooth(3.0, 6.3, t);
  if (k < 1) for (let p = 0; p < img.length; p += 3) {
    const r = img[p], g = img[p + 1], b = img[p + 2], hot = r > 230 && g > 120 && b < 170;
    if (hot) continue;
    const f = 0.5 + 0.5 * k;
    img[p] = r * f * (1 - 0.15 * (1 - k)) + 22 * (1 - k); img[p + 1] = g * f + 26 * (1 - k); img[p + 2] = b * f * (1 + 0.1 * (1 - k)) + 40 * (1 - k);
  }
  return img;
}

// ---------------------------------------------------------------- PNG
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc = (b) => { let c = 0xffffffff; for (const v of b) c = CRC[(c ^ v) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (type, data) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
export function png(rgb, w, h, scale = 1) {
  const W2 = w * scale, H2 = h * scale, raw = Buffer.alloc((W2 * 3 + 1) * H2);
  for (let y = 0; y < H2; y++) { raw[y * (W2 * 3 + 1)] = 0; for (let x = 0; x < W2; x++) { const si = ((Math.floor(y / scale)) * w + Math.floor(x / scale)) * 3, di = y * (W2 * 3 + 1) + 1 + x * 3; raw[di] = rgb[si]; raw[di + 1] = rgb[si + 1]; raw[di + 2] = rgb[si + 2]; } }
  const hd = Buffer.alloc(13); hd.writeUInt32BE(W2, 0); hd.writeUInt32BE(H2, 4); hd[8] = 8; hd[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
const arg = process.argv;
if (arg[2] === 'still') fs.writeFileSync(arg[4] ?? 'still.png', png(renderWorld(+arg[3]), WW, H, 2));
if (arg[2] === 'frames') {
  const out = arg[5], a = +arg[3], b = +arg[4]; fs.mkdirSync(out, { recursive: true });
  for (let f = a; f < b; f++) fs.writeFileSync(`${out}/f${String(f).padStart(4, '0')}.png`, png(renderWorld(f / 30), WW, H, 1));
}

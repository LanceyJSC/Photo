// D-Day opening: dawn, 6 June 1944, from the top of the Normandy bluffs looking out to sea.
// Own renderer, following the methods documented by the codixel / pixel-art-studio / pixelfx skills:
// hue-shifted muted ramps, flat bands with dither only in a thin strip at band edges, sea lit from the slope of a
// real wave height field seen in perspective (fresnel + sky reflection), detail faded once smaller than ~2 px,
// motion taken from physics (deep-water dispersion, smoke rise), one light (the dawn, low in the east = right).
import fs from 'node:fs';
import zlib from 'node:zlib';

export const WW = 960, H = 270, HZ = 104; // world width, height, horizon row
const A = JSON.parse(fs.readFileSync(new URL('./assets.json', import.meta.url)));

// ---------------------------------------------------------------- noise, colour, dither
const fract = (v) => v - Math.floor(v);
const hash = (x, y, s = 0) => fract(Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453);
const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
function vnoise(x, y, s) {
  const ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = hash(ix, iy, s), b = hash(ix + 1, iy, s), c = hash(ix, iy + 1, s), d = hash(ix + 1, iy + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
const fbm = (x, y, o = 4, s = 0) => { let v = 0, a = 0.5, f = 1, n = 0; for (let i = 0; i < o; i++) { v += a * vnoise(x * f, y * f, s + i * 13); n += a; a *= 0.5; f *= 2; } return v / n; };
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const bt = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
// flat bands, dither only in a thin strip either side of each band edge
const band = (v, n, x, y, strip = 0.3) => {
  const f = clamp(v) * (n - 1), k = Math.floor(f), fr = f - k;
  return Math.min(n - 1, k + (bt(x, y) < clamp((fr - 0.5) / strip + 0.5) ? 1 : 0));
};
const hsl = (h, s, l) => {
  h = (((h % 360) + 360) % 360) / 60;
  const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs((h % 2) - 1)), m = l - c / 2;
  const [r, g, b] = h < 1 ? [c, x, 0] : h < 2 ? [x, c, 0] : h < 3 ? [0, c, x] : h < 4 ? [0, x, c] : h < 5 ? [x, 0, c] : [c, 0, x];
  return [Math.round((r + m) * 255), Math.round((g + m) * 255), Math.round((b + m) * 255)];
};
// hue-shifted ramp: darks lean cool (240), lights lean warm (60), saturation drops at both ends
const ramp = (n, hue, sat, l0, l1, shift = 30, drop = 0.35) => Array.from({ length: n }, (_, i) => {
  const t = n > 1 ? i / (n - 1) : 0.5, e = Math.abs(2 * t - 1);
  const target = t < 0.5 ? 240 : 60, d = ((target - hue + 540) % 360) - 180;
  return hsl(hue + Math.sign(d) * Math.min(Math.abs(d), shift * e), sat * (1 - drop * e), l0 + (l1 - l0) * t);
});
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

// ---------------------------------------------------------------- palettes (muted: sat 0.1 to 0.3)
const SKY = ramp(7, 218, 0.16, 0.2, 0.58, 20);          // overcast deck, dark top to pale horizon
const GLOW = ramp(4, 28, 0.3, 0.46, 0.7, 12);            // the dawn under the cloud, low in the east
const CLOUD = ramp(6, 222, 0.1, 0.16, 0.5, 18);
const SEA = ramp(8, 198, 0.2, 0.09, 0.56, 26);
const FOAM = ramp(3, 200, 0.08, 0.6, 0.8, 10);
const GRASS = ramp(6, 86, 0.22, 0.08, 0.36, 40);
const EARTH = ramp(5, 32, 0.16, 0.1, 0.36, 26);
const CONC = ramp(6, 44, 0.06, 0.18, 0.56, 16);
const WIRE = [hsl(30, 0.1, 0.1), hsl(30, 0.12, 0.2)];

// ---------------------------------------------------------------- camera / optics
// a long lens on a camera 40 m up on the bluff: 0.00065 rad per pixel
const RAD = 0.00065, CAMH = 40, CX = WW / 2;
const rowDist = (y) => CAMH / (RAD * Math.max(0.35, y - HZ + 0.5)); // metres to the sea at screen row y
const hazeAt = (z) => clamp(z / 15000) ** 0.8 * 0.92;

// sky colour at a row (also what the sea reflects): overcast, warmer and lighter low in the east
function skyCol(x, y) {
  const v = clamp(y / HZ), east = smooth(420, 960, x), low = smooth(0.62, 1, v);
  const lum = clamp(0.18 + v * 0.5);
  const f = lum * (CLOUD.length - 1), k = Math.floor(f);
  let c = mix(CLOUD[k], CLOUD[Math.min(CLOUD.length - 1, k + 1)], f - k);
  c = mix(c, GLOW[1], east * low * 0.6);
  return mix(c, SKY[6], smooth(0.8, 1, v) * 0.35);
}

// ---------------------------------------------------------------- sea: irregular wind sea
// Each field is noise stretched across its direction of travel and moving at deep-water phase speed sqrt(g/k):
// a NW force 4-5 wind sea (dominant waves ~30 m, 1-1.5 m high) plus shorter chop. Slopes are taken over one
// pixel's footprint, so far away they average out instead of aliasing into stripes.
const FIELDS = [
  [32, 0.7, -0.4, 1], [18, 0.4, 0.1, 2], [10, 0.22, -0.8, 3], [5.5, 0.12, 0.5, 4], [3, 0.06, -0.2, 5],
].map(([L, a, dir, s]) => ({ L, a, s, ca: Math.cos(dir), sa: Math.sin(dir), c: Math.sqrt((9.81 * L) / (2 * Math.PI)) }));
function seaH(X, Z, t, foot) {
  let h = 0;
  for (const F of FIELDS) {
    const att = 1 - smooth(F.L / 3, F.L * 1.1, foot);
    if (att <= 0) continue;
    // along = direction of travel (toward the camera, -Z, turned by dir)
    const al = -Z * F.ca + X * F.sa, ac = X * F.ca + Z * F.sa;
    h += F.a * att * (fbm((al + F.c * t) / F.L, ac / (F.L * 2.6), 3, F.s * 17) - 0.5) * 2;
  }
  return h;
}
function seaPixel(x, y, t) {
  const z = rowDist(y), X = (x - CX) * RAD * z;
  const fx = RAD * z, fz = (z * z * RAD) / CAMH; // footprint of one pixel across and along, metres
  const ex = Math.max(0.4, fx), ez = Math.max(0.4, fz);
  const h = seaH(X, z, t, Math.min(fx, fz) * 0.5 + Math.max(fx, fz) * 0.5);
  const sx = (seaH(X + ex, z, t, fz) - seaH(X - ex, z, t, fz)) / (2 * ex);
  const sz = (seaH(X, z + ez, t, fz) - seaH(X, z - ez, t, fz)) / (2 * ez);
  let nx = -sx, ny = 1, nz = -sz; const nl = Math.hypot(nx, ny, nz); nx /= nl; ny /= nl; nz /= nl;
  const th = RAD * Math.max(0.35, y - HZ + 0.5);
  const vy = -Math.sin(th), vz = Math.cos(th);
  const dot = vy * ny + vz * nz;
  const ry = vy - 2 * dot * ny;
  const cosi = clamp(-dot, 0, 1), F = 0.02 + 0.98 * (1 - cosi) ** 5;
  const elev = Math.asin(clamp(ry, -1, 1));
  const skyRow = HZ - clamp(elev / RAD, 0, HZ - 1);
  const sc = skyCol(x, skyRow);
  const body = hsl(200, 0.16, 0.085);
  let col = mix(body, sc, clamp(F * 0.9));
  const far = smooth(4, 30, fz);
  if (far > 0) {
    // crest lines: dashes about 15 m long, so shorter on screen the further they are
    const st = fbm(X / 14 + t * 0.15, y * 0.85 + z / 40, 3, 41) - 0.5;
    col = mix(col, st > 0 ? sc : body, clamp(Math.abs(st) * 1.3) * 0.7 * far * (1 - smooth(5000, 14000, z)));
  }
  // whitecaps (force 4-5: many): short bright dashes along breaking crests, 2-6 m long, drifting with the waves
  let foam = 0;
  if (fx < 3.5) {
    const cellX = X / 7 + t * 0.35, cellZ = (z - t * 4.5) / Math.max(5, fz * 1.4);
    const ix = Math.floor(cellX), iz = Math.floor(cellZ), q = hash(ix, iz, 77);
    if (q > 0.93) {
      const life = fract(t * 0.25 + hash(ix, iz, 78));      // each cap breaks, spreads and fades in ~4 s
      const cx = ix + 0.5 + (hash(ix, iz, 79) - 0.5) * 0.5, len = 0.25 + life * 0.35;
      const dxc = Math.abs(cellX - cx), dzc = Math.abs(cellZ - iz - 0.5);
      if (dxc < len && dzc < 0.25) foam = (1 - life) ** 1.5 * (1 - dxc / len) * 1.5 * (0.6 + 0.4 * hash(ix, iz, 80));
    }
    foam *= 1 - smooth(1.2, 3.5, fx);
  }
  return { col, foam, z };
}

// ---------------------------------------------------------------- clouds: a stratocumulus deck in perspective
function cloudPixel(x, y, t) {
  // a deck 1200 m up: each row sees it at a real distance; rolls 900 m apart, stretched across the wind
  const e = (HZ - y + 0.5) * RAD + 0.0012, D = 1200 / Math.tan(e);
  const Xc = (x - CX) * RAD * D, Zc = D;
  const fz = (D * D * RAD) / 1200;                      // metres of deck in one pixel row
  const u = Xc / 1400 + t * 0.006, v = Zc / 650;
  const detail = 1 - smooth(260, 900, fz);              // rolls fade into flat bands once under ~2 px
  const warp = fbm(u * 0.5, v * 0.5, 2, 3) * 1.2;
  const base = fbm(u + warp, v, 4, 11);
  const flat = fbm(x * 0.006 + t * 0.002, y * 0.09, 3, 17); // distant deck: long soft horizontal bands
  const val = base * detail + flat * (1 - detail);
  const lit = (base - fbm(u + warp + 0.05, v + 0.08, 4, 11)) * detail;
  return { val, lit, detail };
}

// ---------------------------------------------------------------- ships
function maskSprite(src, wpx) {
  const s = src.w / wpx, hpx = Math.max(1, Math.round(src.h / s));
  const m = new Uint8Array(wpx * hpx);
  for (let j = 0; j < hpx; j++) for (let i = 0; i < wpx; i++) {
    let n = 0, c = 0;
    for (let yy = Math.floor(j * s); yy < Math.min(src.h, Math.floor((j + 1) * s)); yy++)
      for (let xx = Math.floor(i * s); xx < Math.min(src.w, Math.floor((i + 1) * s)); xx++) { n++; c += src.m.charCodeAt(yy * src.w + xx) === 49 ? 1 : 0; }
    m[j * wpx + i] = n && c / n > 0.42 ? 1 : 0;
  }
  return { w: wpx, h: hpx, m };
}
// small profiles drawn in code at the size they are seen: transport (Liberty/APA), LST, destroyer
function profile(kind, L) {
  const hh = Math.max(1, Math.round(L * 0.055)), top = Math.round(L * 0.22) + 2, w = L, hgt = hh + top;
  const m = new Uint8Array(w * hgt); const set = (x, y) => { if (x >= 0 && x < w && y >= 0 && y < hgt) m[y * w + x] = 1; };
  const hull = (bowRise) => { for (let x = 0; x < w; x++) { const rise = x > w * 0.85 ? Math.round(bowRise * (x - w * 0.85) / (w * 0.15)) : 0; for (let y = 0; y < hh + rise; y++) set(x, hgt - 1 - y); } };
  const block = (a, b, ht) => { for (let x = Math.round(a * w); x <= Math.round(b * w); x++) for (let y = 0; y < ht; y++) set(x, hgt - 1 - hh - y); };
  const mast = (a, ht) => { const x = Math.round(a * w); for (let y = 0; y < ht; y++) set(x, hgt - 1 - hh - y); };
  if (kind === 'transport') { hull(1); block(0.44, 0.6, Math.max(1, Math.round(L * 0.07))); block(0.5, 0.54, Math.round(L * 0.12)); if (L >= 13) { mast(0.2, Math.round(L * 0.17)); mast(0.34, Math.round(L * 0.15)); mast(0.72, Math.round(L * 0.15)); mast(0.86, Math.round(L * 0.13)); } }
  if (kind === 'lst') { hull(0); block(0.78, 0.97, Math.max(1, Math.round(L * 0.08))); if (L >= 10) mast(0.86, Math.round(L * 0.16)); }
  if (kind === 'dd') { hull(1); block(0.6, 0.75, Math.max(1, Math.round(L * 0.06))); block(0.42, 0.46, Math.round(L * 0.08)); block(0.32, 0.36, Math.round(L * 0.08)); if (L >= 12) mast(0.66, Math.round(L * 0.14)); }
  return { w, h: hgt, m };
}
// a fleet anchored and under way off the coast: distances 5 to 19 km
export function makeFleet() {
  const out = []; let seed = 5;
  const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const pick = () => { const q = r(); return q < 0.38 ? ['transport', 135] : q < 0.62 ? ['lst', 100] : q < 0.82 ? ['lci', 48] : q < 0.94 ? ['dd', 106] : ['bb', 175]; };
  // distance rows from 18 km in to 4 km; each row has slots so hulls overlap only a little
  const rowsZ = [18000, 15500, 13200, 11200, 9500, 8000, 6700, 5600, 4600];
  rowsZ.forEach((z0, ri) => {
    let x = -20 + r() * 30;
    while (x < WW + 20) {
      const [kind, len] = pick(); const z = z0 * (0.94 + r() * 0.12);
      const L = Math.max(4, Math.round(len / (RAD * z)));
      const spr = kind === 'bb' ? maskSprite(A.bb, L) : kind === 'lci' ? maskSprite(A.lci, L) : profile(kind, L);
      const balloon = false;
      if (r() < 0.82) out.push({ kind, z, x: x + L / 2, L, spr, balloon, bob: r() * 6.28, fire: kind === 'bb' || kind === 'dd', fireT: 8.6 + r() * 4.5 });
      x += L * (1.6 + r() * (ri < 3 ? 1.2 : 2.8));
    }
  });
  return out.sort((a, b) => b.z - a.z);
}

// ---------------------------------------------------------------- foreground: bluff top, wire, emplacement, sentry
const GROUND = (x) => 214 + Math.round(6 * fbm(x * 0.012, 0, 3, 5) - 3 + 3 * Math.sin(x * 0.006));
const SENT = A.sentry, SPAL = Object.fromEntries(Object.entries(SENT.pal).map(([k, v]) => [k, hex(v)]));
const SX = 70, SFEET = 212; // sentry on the emplacement roof

// ---------------------------------------------------------------- frame
export function renderWorld(t, fleet, o = {}) {
  const img = new Uint8ClampedArray(WW * H * 3);
  const put = (x, y, c) => { if (x < 0 || y < 0 || x >= WW || y >= H) return; const i = (y * WW + x) * 3; img[i] = c[0]; img[i + 1] = c[1]; img[i + 2] = c[2]; };
  const get = (x, y) => { const i = (y * WW + x) * 3; return [img[i], img[i + 1], img[i + 2]]; };
  const blend = (x, y, c, a) => { if (x < 0 || y < 0 || x >= WW || y >= H || a <= 0) return; put(x, y, mix(get(x, y), c, clamp(a))); };

  // sky: an even overcast deck, low contrast; a paler slot under the cloud in the east
  for (let y = 0; y < HZ; y++) for (let x = 0; x < WW; x++) {
    const v = y / HZ, east = smooth(420, 960, x), low = smooth(0.62, 1, v);
    const cl = cloudPixel(x, y, t);
    // underside of the deck: darker where the cloud is thick, lit edges facing the east
    let lum = 0.18 + v * 0.5 - (cl.val - 0.5) * 0.55 + cl.lit * 3.5 * (0.4 + east);
    lum = clamp(lum);
    let c = CLOUD[band(lum, CLOUD.length, x, y, 0.4)];
    const slot = east * low;                             // dawn light under the cloud base
    c = mix(c, GLOW[band(0.15 + slot * 0.7 + (cl.val - 0.5) * 0.4, GLOW.length, x, y)], slot * 0.75);
    c = mix(c, SKY[6], smooth(0.8, 1, v) * 0.35);
    put(x, y, c);
  }
  // sea
  for (let y = HZ; y < H; y++) for (let x = 0; x < WW; x++) {
    const s = seaPixel(x, y, t);
    const lum = (s.col[0] * 0.3 + s.col[1] * 0.55 + s.col[2] * 0.15) / 255;
    let c = SEA[band(clamp((lum - 0.06) / 0.5), SEA.length, x, y, 0.28)];
    c = mix(c, s.col, 0.25); // keep the dawn warmth of the reflected sky
    const fcol = (k) => mix(FOAM[k], c, clamp((s.z - 400) / 2600) * 0.55);
    if (s.foam > 0.55) c = fcol(band(clamp((s.foam - 0.55) * 1.6), FOAM.length, x, y));
    else if (s.foam > 0.3 && bt(x, y) < (s.foam - 0.3) * 4) c = mix(c, fcol(0), 0.6);
    put(x, y, c);
  }
  // fleet, far to near
  for (const sh of fleet) {
    const wl = HZ + Math.round(CAMH / (RAD * sh.z)) - 0; // waterline row
    const bob = Math.round(Math.sin(t * 0.9 + sh.bob) * 0.4);
    const hz = hazeAt(sh.z);
    const dark = hsl(212, 0.1, 0.1), lite = hsl(212, 0.08, 0.22);
    const hzc = skyCol(sh.x, HZ - 2);
    const x0 = Math.round(sh.x - sh.spr.w / 2), y0 = wl - sh.spr.h + 1 + bob;
    for (let j = 0; j < sh.spr.h; j++) for (let i = 0; i < sh.spr.w; i++) {
      if (!sh.spr.m[j * sh.spr.w + i]) continue;
      const topEdge = j === 0 || !sh.spr.m[(j - 1) * sh.spr.w + i];
      const eastEdge = i === sh.spr.w - 1 || !sh.spr.m[j * sh.spr.w + i + 1];
      const base = topEdge && eastEdge && sh.L > 10 ? lite : dark;
      put(x0 + i, y0 + j, mix(base, hzc, hz));
    }
    // the hull's reflection: a broken dark streak one or two rows under the waterline
    for (let i = 0; i < sh.spr.w; i++) for (let r2 = 1; r2 <= (sh.L > 14 ? 2 : 1); r2++)
      if (hash(i + x0, r2 + Math.floor(t * 3), 9) > 0.35 + r2 * 0.15) blend(x0 + i, wl + r2 + bob, mix(dark, hzc, hz), 0.35);
    if (sh.balloon && sh.L >= 7) {
      const bx = x0 + Math.round(sh.spr.w * 0.5), by = y0 - Math.round(sh.L * 0.45) - 1, bw = Math.max(2, Math.round(sh.L * 0.18));
      for (let i = 0; i < bw; i++) put(bx + i, by, mix(dark, hzc, hz * 0.95));
      if (bw > 2) for (let i = 1; i < bw - 1; i++) put(bx + i, by - 1, mix(dark, hzc, hz * 0.95));
    }
    // naval gunfire after first light: a 2-frame flash, then a slow brown-grey puff (smoke rises ~2 m/s: under 1 px/s here)
    if (o.fire && sh.fire) {
      const period = 7 + (sh.bob * 3) % 5, tt = (((t - sh.fireT) % period) + period) % period;
      if (t > sh.fireT) {
        const mx = x0 + Math.round(sh.spr.w * 0.35), my = wl - Math.max(1, Math.round(sh.L * 0.08));
        if (tt < 0.07) { put(mx, my, [255, 236, 180]); put(mx + 1, my, [255, 214, 140]); put(mx, my - 1, [255, 200, 120]); }
        else if (tt < 0.14) put(mx, my, [235, 170, 90]);
        if (tt < 4.5) {
          const r = 1 + tt * 0.9 * Math.max(1, sh.L / 16), rise = tt * 0.5;
          for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) for (let dx = -Math.ceil(r * 1.6); dx <= Math.ceil(r * 1.6); dx++) {
            const q = (dx / (r * 1.6)) ** 2 + (dy / r) ** 2; if (q > 1) continue;
            const a = (1 - q) * 0.55 * (1 - tt / 4.5);
            const px = mx + dx + Math.round(tt * 0.6), py = Math.round(my - r - rise + dy);
            if (py >= wl) continue;
            blend(px, py, mix(hsl(30, 0.08, 0.42), hzc, hz * 0.7), a > 0.3 ? a : bt(px, py) < a * 2 ? a : 0);
          }
        }
      }
    }
  }
  // foreground bluff top, in the shade of the overcast: low-key, read mostly as shape against the sea
  const blades = (x0, x1, seedOff, front) => {
    for (let x = x0; x < x1; x++) {
      const g = GROUND(x), n = hash(x, 3, seedOff), n2 = hash(x, 7, seedOff);
      if (n < (front ? 0.55 : 0.35)) continue;
      const h = Math.round((front ? 3 : 2) + n2 * (front ? 9 : 6) * (0.4 + fbm(x * 0.05, seedOff, 2, 5)));
      const lean = (hash(x, 11, seedOff) - 0.35) * 0.5 + Math.sin(t * 2.2 + x * 0.09) * 0.25;
      for (let k = 0; k <= h; k++) {
        const u = k / h, px = Math.round(x + lean * h * u * u), py = g + (front ? 3 : 0) - k;
        const lit = k > h * 0.5 && lean > 0.1 ? 2 : 1;
        put(px, py, GRASS[clamp(lit - (front ? 1 : 0), 0, 5)]);
      }
    }
  };
  for (let x = 0; x < WW; x++) {
    const g = GROUND(x);
    for (let y = g; y < H; y++) {
      const dpt = (y - g) / (H - g);
      // big soft tussocks, and inside them vertical blade strokes (grass texture, not blotches)
      const n = fbm(x * 0.03, y * 0.05, 2, 9), blade = fbm(x * 0.9, y * 0.07, 2, 19);
      const lum = clamp(0.26 + (n - 0.5) * 0.3 + (blade - 0.5) * 0.45 - dpt * 0.25 + (y - g < 2 ? 0.1 : 0));
      put(x, y, GRASS[band(lum * 0.75, GRASS.length, x, y, 0.25)]);
    }
  }
  blades(0, WW, 1, false);
  // concertina wire on angle-iron pickets, a little way down the slope, seen against the sea
  for (let x = 120; x < WW; x += 1) {
    const g = GROUND(x), cyc = ((x - 120) % 9) / 9, yy = g - 4 + Math.round(Math.cos(cyc * 6.283) * 3);
    if (hash(x, 5) > 0.25) put(x, yy, WIRE[0]);
    if (hash(x, 6) > 0.6) put(x, yy - 1 + (cyc > 0.5 ? 2 : 0), WIRE[1]);
    if ((x - 120) % 46 === 0) for (let k = -2; k < 9; k++) put(x, g - k + 1, WIRE[0]);
  }
  // the sentry (approved sprite), relit for an overcast dawn: dimmed and cooled, warm rim on the east side
  const rows = SENT.rows, sw = rows[0].length, sh = rows.length;
  const feet = GROUND(SX + 16) + 3;
  for (let j = 0; j < sh; j++) for (let i = 0; i < sw; i++) {
    const ch = rows[j][i]; if (ch === '.') continue;
    let c = SPAL[ch];
    c = mix(c.map((v) => v * 0.6), [46, 54, 66], 0.2);
    const east = i === sw - 1 || rows[j][i + 1] === '.' || rows[j][i + 1] === 'O';
    if (east && ch !== 'O') c = mix(c, GLOW[2], 0.32);
    put(SX + i, feet - sh + 1 + j, c);
  }
  blades(0, WW, 2, true);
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

if (process.argv[2] === 'still') {
  const t = +(process.argv[3] ?? 0), fleet = makeFleet();
  const img = renderWorld(t, fleet, { fire: true });
  fs.writeFileSync(process.argv[4] ?? 'still.png', png(img, WW, H, 2));
  console.log('ships', fleet.length);
}

if (process.argv[2] === 'view') { // a 480x270 window at 4x, as the video will show it
  const t = +(process.argv[3] ?? 0), cx = +(process.argv[4] ?? 0), fleet = makeFleet();
  const img = renderWorld(t, fleet, { fire: true });
  const out = new Uint8ClampedArray(480 * 270 * 3);
  for (let y = 0; y < 270; y++) for (let x = 0; x < 480; x++) for (let k = 0; k < 3; k++) out[(y * 480 + x) * 3 + k] = img[(y * WW + x + cx) * 3 + k];
  fs.writeFileSync(process.argv[5] ?? 'view.png', png(out, 480, 270, 4));
}

if (process.argv[2] === 'frames') { // world frames for the video: frames a..b at 30 fps
  const out = process.argv[5], a = +process.argv[3], b = +process.argv[4], fleet = makeFleet();
  fs.mkdirSync(out, { recursive: true });
  for (let f = a; f < b; f++) fs.writeFileSync(`${out}/f${String(f).padStart(4, '0')}.png`, png(renderWorld(f / 30, fleet, { fire: true }), WW, H, 1));
}

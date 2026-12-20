// Shared pieces for the D-Day scenes: skies, the Channel, ships, landing craft, aircraft, soldiers, beach
// obstacles, smoke and gun flashes. All hand-placed in the 480x270 palette engine; everything that moves is driven
// by a time since the shot began (or a 0..1 progress), never by the absolute film time.
import { Col, Frame, H, W, draw, hash, spr, Sprite } from '../hp/core';

export const none = { lamps: [], veils: [] };
const BAY = [0, 2, 3, 1];
// horizontal colour bands with a short ordered-dither join, for skies and seas
export function bands(f: Frame, x0: number, x1: number, stops: [number, Col][], y1: number) {
  for (let s = 0; s < stops.length; s++) {
    const [ya, k] = stops[s];
    const yb = s + 1 < stops.length ? stops[s + 1][0] : y1;
    const prev = s > 0 ? stops[s - 1][1] : k;
    for (let y = ya; y < yb; y++) for (let x = x0; x < x1; x++) {
      const d = y - ya;
      const b = BAY[(x % 2) + (y % 2) * 2] / 4;
      f.set(x, y, s > 0 && d < 4 && b >= (d + 0.5) / 4 ? prev : k);
    }
  }
}
export const wrap = (x: number, span: number) => ((x % span) + span) % span;

// a long low bank of cloud: flat base, lumpy top, lit from one side
export function cloudBank(f: Frame, x0: number, x1: number, base: number, h: number, seed: number, ks: [Col, Col, Col]) {
  for (let x = x0; x < x1; x++) {
    const top = base - h * (0.45 + 0.3 * Math.sin(x * 0.045 + seed) + 0.25 * Math.sin(x * 0.13 + seed * 1.7));
    for (let y = Math.round(top); y <= base; y++) {
      const u = (y - top) / Math.max(1, base - top);
      let k = u < 0.25 ? ks[2] : u < 0.7 ? ks[1] : ks[0];
      if (u >= 0.2 && u < 0.3 && (x + y) % 2 === 0) k = ks[1];
      if (u >= 0.65 && u < 0.75 && (x + y) % 2 === 0) k = ks[0];
      f.set(x, y, k);
    }
  }
}

// The sea: rows of colour from the horizon down, with short wave crests that drift and blink in rows; crests get
// longer and further apart nearer the viewer.
export function sea(f: Frame, y0: number, y1: number, t: number, o: { ks?: Col[]; crest?: Col; crest2?: Col; chop?: number; seed?: number; x0?: number; x1?: number } = {}) {
  const ks = o.ks ?? ['cs1', 'cs2', 'cs2', 'cs3'];
  const x0 = o.x0 ?? 0, x1 = o.x1 ?? W;
  const chop = o.chop ?? 1;
  for (let y = y0; y < y1; y++) {
    const u = (y - y0) / Math.max(1, y1 - y0);
    const k = ks[Math.min(ks.length - 1, Math.floor(u * ks.length))];
    for (let x = x0; x < x1; x++) f.set(x, y, k);
  }
  // crests
  for (let y = y0 + 1; y < y1; y += 1) {
    const u = (y - y0) / Math.max(1, y1 - y0);
    const gap = 3 + u * 9; // rows of crests get further apart going down
    if ((y - y0) % Math.max(1, Math.round(gap * 0.5)) !== 0) continue;
    const len = Math.max(1, Math.round((1 + u * 7) * chop));
    const spacing = Math.round(14 + u * 40);
    const drift = t * (2 + u * 6);
    const seed = (o.seed ?? 0) + y * 13;
    for (let c = -1; c < (x1 - x0) / spacing + 1; c++) {
      if (hash(c, y, seed) > 0.55 * chop + 0.15) continue;
      const blink = Math.sin(t * 1.3 + hash(c, y, seed + 1) * 6.28);
      if (blink < -0.2) continue;
      const cx = x0 + c * spacing + hash(c, y, seed + 2) * spacing + wrap(drift, spacing);
      const k: Col = blink > 0.6 && u > 0.3 ? (o.crest2 ?? 'fm1') : (o.crest ?? 'cs4');
      for (let i = 0; i < len; i++) f.set(cx + i, y, k);
      if (u > 0.5 && len > 4) f.set(cx + 1, y + 1, o.crest ?? 'cs4');
    }
  }
}

// ---------------------------------------------------------------- ships
// Ship silhouettes from measured-looking profiles: each part is a box [x0, x1, y0, y1] in units of 1/100 of the
// ship's length, y up from the waterline. Lpx is the length on screen; hi marks parts drawn in the lighter tone.
export type ShipKind = 'bb' | 'cr' | 'dd' | 'lst' | 'tr' | 'lct';
type Part = [number, number, number, number, boolean?];
const PROFILES: Record<ShipKind, Part[]> = {
  // a battleship: two turrets forward, bridge tower and tripod mast, one funnel, two turrets aft
  bb: [[2, 100, 0, 5], [0, 4, 1.5, 5], [96, 100, 0, 6.5], [6, 96, 5, 6, true], [70, 77, 6, 9], [77, 87, 7.4, 8.4], [60, 67, 7, 11], [67, 77, 9.2, 10.2],
    [48, 60, 6, 15], [50, 58, 15, 19, true], [52, 56, 19, 24], [53.5, 54.6, 24, 34], [40, 46, 6, 19], [40, 46, 18, 19.5, true], [30, 38, 6, 11], [33.5, 34.5, 11, 22],
    [22, 29, 7, 11], [13, 22, 9.2, 10.2], [12, 19, 6, 9], [3, 12, 7.4, 8.4]],
  // a cruiser: lighter, two funnels
  cr: [[1, 100, 0, 5], [94, 100, 0, 6], [5, 94, 5, 6, true], [72, 78, 6, 9], [78, 87, 7.2, 8.2], [62, 68, 7, 10.5], [68, 76, 8.8, 9.8],
    [50, 60, 6, 15], [53, 57, 15, 22], [54.5, 55.5, 22, 31], [42, 47, 6, 17], [34, 39, 6, 16], [26, 32, 6, 10], [28.5, 29.5, 10, 20], [16, 22, 6, 9], [8, 16, 7.2, 8.2]],
  // a destroyer: low and long, raised forecastle, two raked funnels
  dd: [[0, 100, 0, 6], [55, 100, 6, 8], [80, 86, 8, 11], [86, 94, 9, 10], [62, 72, 8, 15], [62, 72, 14, 16, true], [66.5, 67.5, 16, 30],
    [44, 50, 6, 18], [32, 38, 6, 17], [20, 28, 6, 8, true], [8, 14, 6, 9], [1, 8, 7, 8]],
  // an attack transport: tall hull, a central deck house, masts and landing craft in davits
  tr: [[0, 100, 0, 9], [96, 100, 9, 11], [0, 6, 9, 11], [30, 70, 9, 17], [40, 56, 17, 23], [44, 54, 22, 24, true], [57, 63, 17, 27],
    [19.5, 20.5, 9, 33], [79.5, 80.5, 9, 33], [32, 38, 15, 18, true], [62, 68, 15, 18, true], [24, 28, 9, 12], [84, 88, 9, 12]],
  // a tank landing ship: blunt bow, flat deck with vehicles, bridge and mast right aft
  lst: [[0, 100, 0, 8], [0, 18, 8, 19], [3, 15, 19, 22, true], [8, 9, 22, 32], [24, 36, 8, 11, true], [40, 52, 8, 11], [56, 66, 8, 10.5, true], [70, 84, 8, 11], [93, 100, 8, 10]],
  // a tank landing craft: a low open barge with the wheelhouse aft
  lct: [[0, 100, 0, 10], [0, 22, 10, 22], [4, 18, 22, 26, true], [92, 100, 10, 16]],
};
export function ship(f: Frame, kind: ShipKind, x: number, wl: number, Lpx: number, k: Col = 'sg1', kHi: Col = 'sg2', flip = false) {
  const u = Lpx / 100;
  for (const [x0, x1, y0, y1, hi] of PROFILES[kind]) {
    const a = flip ? x - x1 * u : x + x0 * u, b = flip ? x - x0 * u : x + x1 * u;
    const X0 = Math.round(a), X1 = Math.max(X0 + 1, Math.round(b));
    const Y1 = Math.round(wl - y0 * u), Y0 = Math.min(Y1 - 1, Math.round(wl - y1 * u));
    f.rect(X0, Y0, X1 - X0, Y1 - Y0, hi ? kHi : k);
  }
}
export const SHIP_LEN: Record<ShipKind, number> = { bb: 1, cr: 0.85, dd: 0.62, tr: 0.75, lst: 0.6, lct: 0.3 };

// a landing craft (LCVP, "Higgins boat") seen from astern and a little above: square hull, ramp ahead, a wake;
// heads are the troops packed inside
export function lcvpAstern(f: Frame, cx: number, wl: number, t: number, o: { troops?: Col; s?: number; wake?: boolean } = {}) {
  const s = o.s ?? 1;
  const w = Math.round(14 * s), h = Math.round(6 * s);
  const x = Math.round(cx - w / 2), y = Math.round(wl - h);
  const bob = Math.round(Math.sin(t * 3 + cx) * 0.6 * s);
  // the hull: dark sides, a lighter gunwale, the ramp rising at the far end
  f.rect(x, y + bob, w, h, 'sg1');
  f.hline(x, x + w - 1, y + bob, 'sg3');
  f.rect(x + 1, y + bob - Math.round(3 * s), w - 2, Math.round(3 * s), 'sg2'); // ramp, seen from behind
  f.hline(x + 1, x + w - 2, y + bob - Math.round(3 * s), 'sg3');
  // helmets in rows inside the hull
  const tk = o.troops ?? 'od2';
  for (let r = 0; r < 2; r++) for (let c = 0; c < Math.floor((w - 2) / 2); c++) {
    if (hash(c, r, Math.round(cx)) < 0.2) continue;
    f.set(x + 1 + c * 2, y + bob + 1 + r * Math.max(1, Math.round(2 * s)), tk);
  }
  // coxswain at the back
  f.rect(x + w - Math.round(3 * s), y + bob - 1, Math.max(1, Math.round(2 * s)), 2, 'od1');
  if (o.wake !== false) {
    for (let i = 1; i < 10 * s; i++) {
      const spread = i * 0.45;
      if ((i + Math.floor(t * 8)) % 2 === 0) continue;
      f.set(cx - w / 2 - spread, wl + i * 0.8, 'fm1'); f.set(cx + w / 2 + spread - 1, wl + i * 0.8, 'fm1');
      if (i < 4) f.hline(Math.round(cx - 2), Math.round(cx + 1), Math.round(wl + i), 'fm0');
    }
  }
}

// ---------------------------------------------------------------- beach obstacles
// a Czech hedgehog: three crossed steel angles
export const HEDGEHOG = spr([
  'o.......o',
  '.o.....o.',
  '..o...o..',
  '...ooo...',
  '..ooOoo..',
  '.o..O..o.',
  'o...O...o',
  '....O....',
], { o: 'ir1', O: 'ir2' });
// a log stake leaning seaward with a Teller mine on its tip
export function stake(f: Frame, x: number, y: number, h: number, mine = true) {
  for (let j = 0; j < h; j++) { const xx = x + Math.round(j * 0.35); f.set(xx, y - j, 'wd1'); f.set(xx + 1, y - j, 'wd2'); }
  if (mine) { const xx = x + Math.round(h * 0.35); f.rect(xx - 2, y - h - 1, 5, 2, 'fg0'); f.hline(xx - 1, xx + 1, y - h - 2, 'fg1'); }
}

// ---------------------------------------------------------------- soldiers (side view, 13 px tall)
// helmet shapes: US M1 (round), British Brodie (wide flat brim), German (flared at the back)
const SOLDIER_RUN = [
  ['..hhh...', '.hhhhh..', '..sss...', '..UUU...', '.UUUUUr.', '.UUUU.r.', '..UUU...', '..PPP...', '..P.PP..', '.PP..P..', '.P...PP.', 'bb....b.', '.......b'],
  ['..hhh...', '.hhhhh..', '..sss...', '..UUU...', '.UUUUUr.', '.UUUU.r.', '..UUU...', '..PPP...', '..PPP...', '..PP....', '..P.P...', '..P.P...', '..bb.b..'],
];
const SOLDIER_WADE = ['..hhh...', '.hhhhh..', '..sss...', '.rUUU...', 'r.UUUU..', '..UUUU..', '..UUU...'];
const SOLDIER_CROUCH = ['........', '..hhh...', '.hhhhh..', '..sss...', '.UUUUU..', 'UUUUUUr.', '.UUUU..r', '..PPPP..', '.PP..PP.', 'bb....bb'];
const SOLDIER_STAND = ['..hhh...', '.hhhhh..', '..sss...', '..UUU...', '.UUUUU..', '.U.UUU..', '.r.UUU..', '.r.PPP..', '...P.P..', '...P.P..', '...P.P..', '...P.P..', '..bb.bb.'];
export type Army = 'us' | 'uk' | 'ca' | 'de' | 'para';
const KEYS: Record<Army, Record<string, Col>> = {
  us: { h: 'od2', s: 'skin2', U: 'od3', P: 'od2', r: 'ir1', b: 'wd0' },
  para: { h: 'od2', s: 'skin2', U: 'ws2', P: 'ws1', r: 'ir1', b: 'wd0' },
  uk: { h: 'kh2', s: 'skin2', U: 'kh3', P: 'kh2', r: 'ir1', b: 'wd0' },
  ca: { h: 'kh2', s: 'skin2', U: 'kh3', P: 'kh2', r: 'ir1', b: 'wd0' },
  de: { h: 'fg1', s: 'skin2', U: 'fg2', P: 'fg1', r: 'ir1', b: 'wd0' },
};
const brodie = (rows: string[]) => rows.map((r, i) => (i === 1 ? 'hhhhhhh.' : r));
const cache: Record<string, Sprite> = {};
export function soldier(f: Frame, x: number, y: number, army: Army, pose: 'run0' | 'run1' | 'wade' | 'crouch' | 'stand', flip = false) {
  const key = army + pose;
  if (!cache[key]) {
    let rows = pose === 'run0' ? SOLDIER_RUN[0] : pose === 'run1' ? SOLDIER_RUN[1] : pose === 'wade' ? SOLDIER_WADE : pose === 'crouch' ? SOLDIER_CROUCH : SOLDIER_STAND;
    if (army === 'uk' || army === 'ca') rows = brodie(rows);
    cache[key] = spr(rows, KEYS[army]);
  }
  const sp = cache[key];
  draw(f, sp, Math.round(x - 4), Math.round(y - sp.h + 1), { flip });
}

// ---------------------------------------------------------------- fire and smoke
// a muzzle flash: a bright core and a ragged burst, gone in a few frames
export function flash(f: Frame, x: number, y: number, u: number, r = 4) {
  if (u <= 0 || u >= 1) return;
  const R = r * (1 - u * 0.5);
  for (let j = -R; j <= R; j++) for (let i = -R * 1.6; i <= R * 1.6; i++) {
    const d = Math.hypot(i / 1.6, j) / R;
    if (d > 1) continue;
    f.set(x + i, y + j, d < 0.35 ? 'wm6' : d < 0.7 ? 'wm4' : 'wm3', true);
  }
}
// a drifting smoke puff, thinning out as it rises
export function puff(f: Frame, x: number, y: number, r: number, k: [Col, Col], thin = 0) {
  for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) {
    if (i * i + j * j > r * r) continue;
    if (thin > 0 && hash(Math.round(x + i), Math.round(y + j), 5) < thin) continue;
    f.set(x + i, y + j, j < -r * 0.3 ? k[1] : k[0]);
  }
}
// a column of water thrown up by a shell
export function splash(f: Frame, x: number, wl: number, u: number, h = 16) {
  if (u <= 0 || u >= 1) return;
  const up = Math.sin(u * Math.PI) * h;
  const w = 2 + u * 5;
  for (let j = 0; j < up; j++) {
    const ww = w * (0.4 + 0.6 * (j / Math.max(1, up)));
    for (let i = -ww; i <= ww; i++) if (hash(Math.round(x + i), Math.round(wl - j), Math.floor(u * 6)) > 0.25) f.set(x + i, wl - j, j > up - 3 ? 'fm1' : 'fm0');
  }
}
export { hash, draw, spr };

// ---------------------------------------------------------------- shapes: fill a mask from polygons and ellipses,
// then paint it with a fill, a lit rim on the side facing the light, and a dark outline. Large silhouettes (people
// in close-up, aircraft, ships, tanks) are built this way so their edges stay clean at any size.
export class Mask {
  m = new Uint8Array(W * H);
  poly(pts: [number, number][], v = 1) {
    let y0 = H, y1 = 0;
    for (const [, y] of pts) { y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const xs: number[] = [];
    for (let j = Math.max(0, Math.floor(y0)); j <= Math.min(H - 1, Math.ceil(y1)); j++) {
      const wy = j + 0.5; xs.length = 0;
      for (let i = 0, k = pts.length - 1; i < pts.length; k = i++) {
        const [xa, ya] = pts[k], [xb, yb] = pts[i];
        if ((ya > wy) !== (yb > wy)) xs.push(xa + ((wy - ya) / (yb - ya)) * (xb - xa));
      }
      xs.sort((a, b) => a - b);
      for (let q = 0; q + 1 < xs.length; q += 2)
        for (let i = Math.max(0, Math.ceil(xs[q] - 0.5)); i <= Math.min(W - 1, Math.floor(xs[q + 1] - 0.5)); i++) this.m[j * W + i] = v;
    }
    return this;
  }
  ell(cx: number, cy: number, rx: number, ry: number, v = 1) {
    for (let j = Math.floor(cy - ry); j <= Math.ceil(cy + ry); j++) for (let i = Math.floor(cx - rx); i <= Math.ceil(cx + rx); i++) {
      if (i < 0 || j < 0 || i >= W || j >= H) continue;
      if (((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1) this.m[j * W + i] = v;
    }
    return this;
  }
  rect(x: number, y: number, w: number, h: number, v = 1) {
    for (let j = Math.round(y); j < Math.round(y + h); j++) for (let i = Math.round(x); i < Math.round(x + w); i++) if (i >= 0 && j >= 0 && i < W && j < H) this.m[j * W + i] = v;
    return this;
  }
  line(x0: number, y0: number, x1: number, y1: number, th = 1, v = 1) {
    const n = Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))) + 1;
    for (let s = 0; s <= n; s++) { const x = x0 + ((x1 - x0) * s) / n, y = y0 + ((y1 - y0) * s) / n; this.rect(x - th / 2, y - th / 2, th, th, v); }
    return this;
  }
  has(x: number, y: number) { return x >= 0 && y >= 0 && x < W && y < H && this.m[y * W + x] > 0; }
}
// paint a mask: v=1 cells get `fill`; v=2 cells get `fill2` (a second tone, e.g. a coat over trousers). Cells whose
// neighbour toward the light is empty get `rim`; cells on the far side get `shade`; the edge gets `outline`.
export function paint(f: Frame, mk: Mask, o: { fill: Col; fill2?: Col; rim?: Col; shade?: Col; outline?: Col; light?: [number, number]; emissive?: boolean }) {
  const [lx, ly] = o.light ?? [1, -1];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const v = mk.m[y * W + x];
    if (!v) continue;
    let k: Col = v === 2 && o.fill2 ? o.fill2 : o.fill;
    const lit = !mk.has(x + Math.sign(lx), y) && lx !== 0 || !mk.has(x, y + Math.sign(ly)) && ly !== 0;
    const dark = !mk.has(x - Math.sign(lx), y) && lx !== 0 || !mk.has(x, y - Math.sign(ly)) && ly !== 0;
    if (o.shade && dark) k = o.shade;
    if (o.rim && lit) k = o.rim;
    if (o.outline && (!mk.has(x - 1, y) || !mk.has(x + 1, y) || !mk.has(x, y - 1) || !mk.has(x, y + 1)) && !(o.rim && lit)) k = o.outline;
    f.set(x, y, k, o.emissive);
  }
}
// a thin strip of stratus cloud: a long flattened lens with a lit underside at dawn, broken at the ends
export function stratus(f: Frame, cx: number, cy: number, len: number, th: number, ks: [Col, Col, Col], seed: number) {
  for (let i = -len / 2; i < len / 2; i++) {
    const u = (i + len / 2) / len;
    const h = th * Math.sin(u * Math.PI) ** 0.6 * (0.7 + 0.3 * Math.sin(i * 0.21 + seed) + 0.15 * Math.sin(i * 0.53 + seed * 2));
    if (h < 0.6) continue;
    const top = Math.round(cy - h * 0.6), bot = Math.round(cy + h * 0.4);
    for (let y = top; y <= bot; y++) {
      if ((u < 0.08 || u > 0.92) && (Math.round(cx + i) + y) % 2 === 0) continue;
      const k = y === bot ? ks[2] : y === top ? ks[0] : ks[1];
      f.set(cx + i, y, k);
    }
  }
}

// ---------------------------------------------------------------- daylight pieces
// a fair-weather cumulus: overlapping round lobes, lit on top, a flat grey base
export function cumulus(f: Frame, cx: number, cy: number, s: number, seed: number, ks: [Col, Col, Col] = ['cl0', 'cl1', 'cl2']) {
  const lobes: [number, number, number][] = [];
  const n = 4 + Math.floor(hash(seed, 1, 9) * 3);
  for (let i = 0; i < n; i++) {
    const u = i / (n - 1) - 0.5;
    const r = s * (0.55 + 0.45 * Math.cos(u * 2.4)) * (0.8 + hash(seed, i, 3) * 0.4);
    lobes.push([cx + u * s * 3.2, cy - r * 0.5, r]);
  }
  const base = cy + s * 0.25;
  for (let y = Math.floor(cy - s * 1.8); y <= base; y++) for (let x = Math.floor(cx - s * 2.6); x <= Math.ceil(cx + s * 2.6); x++) {
    let inside = false, top = 0;
    for (const [lx, ly, r] of lobes) { const d = Math.hypot(x - lx, (y - ly) * 1.15); if (d < r) { inside = true; top = Math.max(top, (ly - y) / r); } }
    if (!inside) continue;
    const low = (y - (cy - s * 0.4)) / (s * 0.65);
    let k: Col = top > 0.35 ? ks[2] : low > 0.55 ? ks[0] : ks[1];
    if (k === ks[1] && top > 0.18 && (x + y) % 2 === 0) k = ks[2];
    if (k === ks[0] && low < 0.75 && (x + y) % 2 === 0) k = ks[1];
    f.set(x, y, k);
  }
}
// a broadleaf tree (oak, elm): a trunk and a crown of lobes, darker underneath and on the shaded side
export function tree(f: Frame, x: number, ground: number, h: number, seed: number, ks: [Col, Col, Col, Col] = ['gd0', 'gd1', 'gd2', 'gd3']) {
  const m = new Mask();
  const cr = h * 0.42, cy = ground - h + cr;
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2 + seed;
    m.ell(x + Math.cos(a) * cr * 0.55, cy + Math.sin(a) * cr * 0.4, cr * (0.5 + hash(seed, i, 2) * 0.2), cr * (0.42 + hash(seed, i, 3) * 0.15));
  }
  m.ell(x, cy, cr * 0.7, cr * 0.6);
  f.rect(Math.round(x - 1), Math.round(cy), 3, Math.round(ground - cy), 'wd1'); f.vline(Math.round(x + 1), Math.round(cy), ground, 'wd0');
  for (let y = 0; y < H; y++) for (let xx = 0; xx < W; xx++) {
    if (!m.m[y * W + xx]) continue;
    const u = (y - (cy - cr)) / (cr * 2), v = (xx - (x - cr)) / (cr * 2);
    const l = 1 - u * 0.9 + (0.5 - v) * 0.5 + (hash(xx >> 1, y >> 1, seed) - 0.5) * 0.5;
    f.set(xx, y, l > 0.95 ? ks[3] : l > 0.55 ? ks[2] : l > 0.2 ? ks[1] : ks[0]);
  }
}
// a hedgerow: a long low bank of bushes
export function hedge(f: Frame, x0: number, x1: number, y: number, h: number, seed: number) {
  for (let x = x0; x < x1; x++) {
    const top = y - h * (0.7 + 0.3 * Math.sin(x * 0.3 + seed) * Math.sin(x * 0.11 + seed * 2));
    for (let yy = Math.round(top); yy <= y; yy++) f.set(x, yy, yy - top < 1.5 ? 'gd3' : (hash(x, yy, seed) < 0.3 ? 'gd1' : 'gd2'));
  }
}

// ---------------------------------------------------------------- vehicles (side view, built from shapes)
// An M4 Sherman, facing right, about 44 px long at s=1. Variants: dummy (an inflatable decoy: pale, rounded,
// slightly sagging), dd (a "swimming" Duplex Drive tank with its canvas screen raised), flail (a Crab with its
// rotor of chains in front), bobbin (a Churchill carpet layer with its drum), bridge (an AVRE carrying a small box-
// girder bridge). spin animates flails and tracks.
export function tank(f: Frame, x: number, y: number, o: { s?: number; flip?: boolean; dummy?: number; dd?: number; flail?: number; bobbin?: number; bridge?: boolean; spin?: number; kind?: 'sherman' | 'churchill'; body?: Col; body2?: Col } = {}) {
  const s = o.s ?? 1, d = o.flip ? -1 : 1;
  const X = (a: number) => x + a * s * d, Y = (b: number) => y - b * s;
  const m = new Mask(), tr = new Mask();
  const sag = (o.dummy ?? 0) * 1.5;
  if ((o.kind ?? 'sherman') === 'sherman') {
    // tracks and running gear
    tr.poly([[X(-20), Y(1)], [X(20), Y(1)], [X(23), Y(5)], [X(20), Y(9)], [X(-20), Y(9)], [X(-23), Y(5)]]);
    // hull: sloped front, the sponsons over the tracks
    m.poly([[X(-21), Y(9)], [X(22), Y(9)], [X(18), Y(16 - sag)], [X(-19), Y(16 - sag)]]);
    // turret and gun
    m.poly([[X(-8), Y(16 - sag)], [X(9), Y(16 - sag)], [X(8), Y(22 - sag)], [X(-6), Y(23 - sag)]]);
    m.line(X(9), Y(19 - sag), X(25), Y(19 - sag - (o.dummy ? 1 : 0)), 1.6 * s);
  } else {
    // Churchill: long, boxy, tracks running right round the hull sides
    tr.poly([[X(-24), Y(1)], [X(24), Y(1)], [X(27), Y(10)], [X(24), Y(13)], [X(-24), Y(13)], [X(-27), Y(10)]]);
    m.poly([[X(-20), Y(12)], [X(20), Y(12)], [X(20), Y(17)], [X(-20), Y(17)]]);
    m.poly([[X(-8), Y(17)], [X(7), Y(17)], [X(7), Y(22)], [X(-7), Y(22)]]);
    m.line(X(7), Y(19.5), X(12), Y(19.5), 2.4 * s);
  }
  const body: Col = o.body ?? (o.dummy ? 'od4' : 'od2'), body2: Col = o.body2 ?? (o.dummy ? 'od3' : 'od1');
  paint(f, tr, { fill: o.dummy ? 'od3' : 'ir2', rim: o.dummy ? 'od4' : 'ir3', outline: 'out', light: [0, -1] });
  // road wheels
  if (!o.dummy) for (let i = -3; i <= 3; i++) { const wx = X(i * 6), wy = Y(4); f.rect(Math.round(wx - s), Math.round(wy - s), Math.max(2, Math.round(2 * s)), Math.max(2, Math.round(2 * s)), 'ir1'); }
  paint(f, m, { fill: body, rim: o.dummy ? 'wp1' : 'od3', shade: body2, outline: 'out', light: [d, -1] });
  if (o.dummy) { // seams on the rubber
    for (let i = -16; i < 16; i += 6) f.set(X(i), Y(12), 'od3');
    f.hline(Math.round(Math.min(X(-17), X(17))), Math.round(Math.max(X(-17), X(17))), Math.round(Y(9)), 'od3');
  } else { // the white Allied star on the hull side
    const sx = Math.round(X(-6)), sy = Math.round(Y(12.5));
    f.set(sx, sy - 1, 'wp2'); f.hline(sx - 1, sx + 1, sy, 'wp2'); f.set(sx - 1, sy + 1, 'wp2'); f.set(sx + 1, sy + 1, 'wp2');
  }
  // the DD screen: a canvas wall raised all round the hull on struts, standing up out of the water
  if (o.dd) {
    const hh = 10 * o.dd;
    const scr = new Mask().poly([[X(-22), Y(9)], [X(23), Y(9)], [X(23), Y(9 + hh * 1.3)], [X(-22), Y(9 + hh * 1.3)]]);
    paint(f, scr, { fill: 'ws1', rim: 'ws2', shade: 'ws0', outline: 'out', light: [d, -1] });
    for (let i = -18; i < 20; i += 6) f.vline(Math.round(X(i)), Math.round(Y(9 + hh * 1.3)), Math.round(Y(9)), 'ws0');
  }
  if (o.flail !== undefined) {
    // two arms forward to a spinning drum; chains whirl down to the ground
    const ax = X(34), ay = Y(8);
    f.rect(Math.round(Math.min(X(20), ax)), Math.round(Y(13)), Math.round(Math.abs(ax - X(20))), Math.max(1, Math.round(1.5 * s)), 'od1');
    f.rect(Math.round(ax - 2 * s), Math.round(ay - 2 * s), Math.round(4 * s), Math.round(4 * s), 'ir1');
    for (let c = 0; c < 8; c++) {
      const a = (o.spin ?? 0) * 12 + (c / 8) * Math.PI * 2;
      const L = 7 * s;
      for (let r = 2; r < L; r++) f.set(ax + Math.cos(a) * r * d, ay + Math.sin(a) * r, 'ir2');
    }
  }
  if (o.bobbin !== undefined) {
    // a big drum on arms in front, carpet unrolling ahead of the tracks
    const bx = X(32), by = Y(20);
    const dm = new Mask().ell(bx, by, 6 * s, 6 * s);
    paint(f, dm, { fill: 'ws1', rim: 'ws2', outline: 'out' });
    f.rect(Math.round(Math.min(X(18), bx)), Math.round(Y(16)), Math.round(Math.abs(bx - X(18))), Math.max(1, Math.round(s)), 'ir1');
  }
  if (o.bridge) {
    // a small box-girder bridge carried up front on the AVRE
    const b0 = X(10), b1 = X(48);
    const bm = new Mask().poly([[b0, Y(20)], [b1, Y(14)], [b1, Y(11)], [b0, Y(17)]]);
    paint(f, bm, { fill: 'ir2', rim: 'ir3', outline: 'out' });
    for (let i = 0; i < 9; i++) { const xx = b0 + ((b1 - b0) * i) / 8; f.vline(Math.round(xx), Math.round(Y(19 - i * 0.75)), Math.round(Y(16.5 - i * 0.75)), 'ir1'); }
  }
}
// a 2½-ton GMC truck with a canvas tilt, facing right
export function truck(f: Frame, x: number, y: number, s = 1, flip = false, k: Col = 'od2') {
  const d = flip ? -1 : 1;
  const X = (a: number) => x + a * s * d, Y = (b: number) => y - b * s;
  const m = new Mask();
  m.poly([[X(-18), Y(4)], [X(17), Y(4)], [X(17), Y(12)], [X(12), Y(12)], [X(11), Y(17)], [X(4), Y(17)], [X(4), Y(10)], [X(-18), Y(10)]]);
  m.poly([[X(-18), Y(10)], [X(3), Y(10)], [X(3), Y(18)], [X(-17), Y(19)]]);
  paint(f, m, { fill: k, rim: 'od3', shade: 'od1', outline: 'out', light: [d, -1] });
  f.rect(Math.round(Math.min(X(6), X(10))), Math.round(Y(16)), Math.round(4 * s), Math.round(3 * s), 'gl2');
  for (const wx of [-13, -6, 12]) { const w = new Mask().ell(X(wx), Y(3), 3 * s, 3 * s); paint(f, w, { fill: 'ir1', rim: 'ir2', outline: 'out' }); }
}

// ---------------------------------------------------------------- people at medium size, built from shapes
// A standing or seated figure about h px tall, side-on (facing right unless flip). Clothes, headgear and pose are
// parameters; the face is a profile with an ear and a hairline, no features beyond that.
export type Gear = 'none' | 'cap' | 'peak' | 'm1' | 'brodie' | 'beret' | 'stahl' | 'glengarry';
export function person(f: Frame, x: number, y: number, h: number, o: { coat: Col; coat2?: Col; legs?: Col; skin?: Col; hair?: Col; gear?: Gear; gearK?: Col; pose?: 'stand' | 'walk0' | 'walk1' | 'sit' | 'point' | 'write' | 'look'; flip?: boolean; rim?: Col; long?: boolean; kilt?: Col } ) {
  const s = h / 60, d = o.flip ? -1 : 1;
  const X = (a: number) => x + a * s * d, Y = (b: number) => y - b * s;
  const body = new Mask(), legs = new Mask(), head = new Mask(), gear = new Mask();
  const pose = o.pose ?? 'stand';
  const hip = pose === 'sit' ? 22 : 28;
  // legs
  if (pose === 'sit') {
    legs.line(X(-2), Y(hip), X(12), Y(hip), 6 * s); legs.line(X(12), Y(hip), X(13), Y(0), 5 * s);
  } else {
    const sw = pose === 'walk0' ? 6 : pose === 'walk1' ? -6 : 1.5;
    legs.line(X(-1), Y(hip), X(-1 - sw), Y(1), 5.5 * s); legs.line(X(2), Y(hip), X(2 + sw), Y(1), 5.5 * s);
    legs.rect(X(-1 - sw) - 3 * s, Y(2), 6 * s, 2 * s); legs.rect(X(2 + sw) - 2 * s, Y(2), 6 * s, 2 * s);
  }
  // torso: coat from shoulders to hips (or to the knee for a greatcoat), with the arm
  const bot = o.long ? 14 : hip - 2;
  body.poly([[X(-7), Y(50)], [X(6), Y(50)], [X(8), Y(bot)], [X(-8), Y(bot)]]);
  if (o.kilt) body.poly([[X(-8), Y(hip + 2)], [X(8), Y(hip + 2)], [X(10), Y(hip - 10)], [X(-10), Y(hip - 10)]], 2);
  if (pose === 'point') { body.line(X(4), Y(48), X(20), Y(52), 4 * s); }
  else if (pose === 'write') { body.line(X(3), Y(47), X(10), Y(36), 4 * s); body.line(X(10), Y(36), X(20), Y(34), 3.5 * s); }
  else if (pose === 'look') { body.line(X(3), Y(47), X(10), Y(40), 4 * s); body.line(X(10), Y(40), X(9), Y(53), 3.5 * s); }
  else body.line(X(1), Y(47), X(3), Y(30), 4 * s);
  // head and neck
  head.rect(X(-1.5) - (d < 0 ? 3 * s : 0), Y(53), 3 * s, 4 * s);
  head.ell(X(1), Y(56), 4.2 * s, 4.8 * s);
  head.ell(X(4.5), Y(55), 1.2 * s, 1.2 * s); // nose
  // headgear
  const g = o.gear ?? 'none';
  if (g === 'cap' || g === 'peak') { gear.poly([[X(-4.5), Y(62)], [X(4.5), Y(62.5)], [X(5), Y(59.5)], [X(9), Y(59)], [X(5), Y(58.5)], [X(-4.5), Y(58.5)]]); }
  else if (g === 'm1') { gear.ell(X(0.5), Y(59), 5.8 * s, 4.6 * s); gear.rect(Math.min(X(-5.5), X(6.5)), Y(57.5), 12 * s, 1.5 * s); }
  else if (g === 'brodie') { gear.ell(X(0.5), Y(60.5), 4 * s, 3 * s); gear.rect(Math.min(X(-7), X(8)), Y(58.5), 15 * s, 1.5 * s); }
  else if (g === 'stahl') { gear.ell(X(0), Y(59.5), 5 * s, 4.2 * s); gear.poly([[X(-6), Y(58)], [X(-7), Y(54)], [X(-4), Y(55)], [X(5), Y(57.5)], [X(5), Y(56)]]); }
  else if (g === 'beret') { gear.ell(X(0.5), Y(60.5), 5.5 * s, 2.4 * s); }
  else if (g === 'glengarry') { gear.poly([[X(-5), Y(59)], [X(4), Y(59)], [X(3), Y(63)], [X(-4), Y(62)]]); }
  const rim = o.rim ?? o.coat;
  paint(f, legs, { fill: o.legs ?? o.coat, outline: 'out', rim, light: [d, -1] });
  paint(f, body, { fill: o.coat, fill2: o.kilt, shade: o.coat2, outline: 'out', rim, light: [d, -1] });
  paint(f, head, { fill: o.skin ?? 'skin2', shade: 'skin1', outline: 'out', light: [d, -1] });
  // hair at the back of the head, an ear
  if (g === 'none' || g === 'beret' || g === 'glengarry') for (let j = 0; j < 4 * s; j++) f.hline(Math.round(Math.min(X(-4), X(-1))), Math.round(Math.max(X(-4), X(-1))), Math.round(Y(60) + j), o.hair ?? 'hair1');
  f.set(Math.round(X(-1)), Math.round(Y(55.5)), 'skin1');
  if (g !== 'none') paint(f, gear, { fill: o.gearK ?? 'od2', outline: 'out', rim: o.gearK ?? 'od3', light: [d, -1] });
}

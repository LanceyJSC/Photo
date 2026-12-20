// London in 1888 as a pixel-art map. The river and the open ground are traced from the Ordnance Survey London map,
// surveyed in the 1890s (National Library of Scotland), and every road, boundary and pin is placed from real
// latitude and longitude, so the geography is right even though it is drawn in the channel's pixel style.
import { Col, Frame, H, Lamp, W, steps } from './core';
import { big, bigW } from './font';
import { Scene, clamp01, ease, vignette } from './kit';
import M from '../../public/hp_london.json';

type P = [number, number];
const ROWS = M.rows as string[];
const ROADS = M.roads as unknown as Record<string, P[]>;
const CITY = M.city as unknown as P[];
const EAST = M.east as unknown as P[];
export const LMARK = M.marks as unknown as Record<string, P>;
export const LSITE = M.sites as unknown as Record<'nichols' | 'chapman' | 'stride' | 'eddowes' | 'kelly', P>;
export const L_M_PER_PX = M.mPerPx as number;

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const bay = (x: number, y: number) => BAYER[(y & 3) * 4 + (x & 3)];

function inside(poly: P[], x: number, y: number) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}
// masks are fixed, so work them out once
const CITY_MASK = new Uint8Array(W * H), EAST_MASK = new Uint8Array(W * H), WATER = new Uint8Array(W * H);
for (let y = 0; y < H; y++)
  for (let x = 0; x < W; x++) {
    const i = y * W + x;
    WATER[i] = ROWS[y][x] === 'w' ? 1 : 0;
    if (!WATER[i] && inside(CITY, x + 0.5, y + 0.5)) CITY_MASK[i] = 1;
    if (!WATER[i] && inside(EAST, x + 0.5, y + 0.5)) EAST_MASK[i] = 1;
  }
const water = (x: number, y: number) => x >= 0 && y >= 0 && x < W && y < H && WATER[y * W + x] === 1;

function line(f: Frame, pts: P[], w: number, k: Col, u = 1, dash = 0) {
  // walk the polyline one pixel at a time, drawing a w x w brush; u reveals it from the start
  const seg: number[] = [];
  let total = 0;
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); total += d; }
  let run = 0;
  const lim = total * clamp01(u);
  for (let i = 1; i < pts.length && run < lim; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const n = Math.max(1, Math.ceil(seg[i - 1] * 2));
    for (let s = 0; s <= n; s++) {
      const d = run + (seg[i - 1] * s) / n;
      if (d > lim) break;
      if (dash && Math.floor(d / dash) % 2 === 1) continue;
      const x = Math.round(x0 + ((x1 - x0) * s) / n), y = Math.round(y0 + ((y1 - y0) * s) / n);
      if (dash && water(x, y)) continue;
      const o = Math.floor((w - 1) / 2);
      f.rect(x - o, y - o, w, w, k);
    }
    run += seg[i - 1];
  }
}

export function label(f: Frame, cx: number, y: number, s: string, o: { k?: Col; bg?: Col; sc?: number; a?: number } = {}) {
  const a = o.a ?? 1;
  if (a <= 0) return;
  const sc = o.sc ?? 1;
  const w = bigW(s, sc) + 6 * sc, h = 7 * sc + 6 * sc;
  const x = Math.round(cx - w / 2), yy = Math.round(y);
  // plate with a hard shadow, then the letters
  f.rect(x + sc, yy + sc, w, h, 'ink0');
  f.rect(x, yy, w, h, o.bg ?? 'ink0');
  f.rect(x, yy, w, sc, 'pa2');
  big(f, x + 3 * sc, yy + 3 * sc, s, o.k ?? 'pa5', { s: sc });
}

export function mapPin(f: Frame, x: number, y: number, u: number, n?: number) {
  if (u <= 0) return;
  // drops in: a short fall, then a red marker with a cream rim and a dark shadow dot
  const fall = Math.round((1 - ease(clamp01(u * 1.6))) * 10);
  const X = Math.round(x), Y = Math.round(y);
  f.rect(X - 1, Y, 3, 1, 'ink1');
  const top = Y - 13 - fall;
  const rows = ['..ccccc..', '.crrrrrc.', 'crrrrrrrc', 'crrrrrrrc', 'crrrrrrrc', 'crrrrrrrc', '.crrrrrc.', '..crrrc..', '...crc...', '....c....'];
  rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) if (r[i] !== '.') f.set(X - 4 + i, top + j, r[i] === 'c' ? 'pa5' : 'rd2'); });
  if (n !== undefined) big(f, X - 2, top + 1, String(n), 'pa5');
}

export type LondonOpts = {
  city?: number; east?: number;
  labels?: { thames?: number; westminster?: number; city?: number; eastEnd?: number; parishes?: number };
  pins?: number; numbers?: boolean; roads?: number; marks?: number; sc?: number;
};
export function london(f: Frame, t: number, o: LondonOpts = {}): Scene {
  const city = clamp01(o.city ?? 0), east = clamp01(o.east ?? 0);
  // land, hatched like the engraved original; open ground plain; the river with moving glints
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const i = y * W + x, c = ROWS[y][x];
      let k: Col;
      if (c === 'w') {
        const edge = !water(x - 1, y) || !water(x + 1, y) || !water(x, y - 1) || !water(x, y + 1);
        k = edge ? 'sea1' : 'sea2';
        const g = Math.floor(t * 1.5);
        if (!edge && (x * 7 + y * 31 + g * 13) % 53 < 3 && water(x + 2, y) && water(x - 2, y)) k = 'sea3';
      } else if (c === 'o') k = (x + y) % 4 === 0 && y % 2 === 0 ? 'pa4' : 'pa5';
      else k = (x + y) % 4 === 0 && y % 2 === 0 ? 'pa3' : 'pa4';
      // the boroughs are tinted at half strength, so the streets and the hatching still show through
      // the boroughs fade in, then sit as engraved diagonal hatching so the streets still show through
      if (CITY_MASK[i] && bay(x, y) < city && (x + y) % 3 !== 0) k = 'gold';
      if (EAST_MASK[i] && bay(x, y) < east && (x - y + 900) % 3 !== 0) k = 'ink1';
      f.c[i] = k;
    }
  // the borough edges, dashed
  if (city > 0) line(f, CITY.concat([CITY[0]]), 1, 'goldD', city, 2);
  if (east > 0) line(f, EAST.concat([EAST[0]]), 1, 'ink0', east, 2);
  // the main roads, cream with a darker edge
  const r = o.roads ?? 1;
  if (r > 0) {
    for (const k of Object.keys(ROADS)) line(f, ROADS[k], 4, 'pa2', r);
    for (const k of Object.keys(ROADS)) line(f, ROADS[k], 2, 'pa5', r);
  }
  const sc = o.sc ?? 1;
  // landmarks: St Paul's and the Tower, so the City reads at a glance
  const mk = clamp01(o.marks ?? 0);
  if (mk > 0) {
    const [sx, sy] = LMARK.stpauls;
    const dome = ['...gg...', '..gggg..', '.gggggg.', '.gggggg.', 'ssssssss', 'swswswsw', 'ssssssss'];
    dome.forEach((row, j) => { for (let i = 0; i < row.length; i++) if (row[i] !== '.') f.set(sx - 4 + i, sy - 7 + j, row[i] === 'g' ? 'gold' : row[i] === 'w' ? 'ink0' : 'stn4'); });
    const [px, py] = LMARK.parliament;
    const par = ['.......s.', '.......s.', 's.s.s.sss', 'sssssssss', 'swswswsws', 'sssssssss'];
    par.forEach((row, j) => { for (let i = 0; i < row.length; i++) if (row[i] !== '.') f.set(px - 4 + i, py - 6 + j, row[i] === 'w' ? 'ink0' : 'stn4'); });
    const [tx, ty] = LMARK.tower;
    const tow = ['s..s..s', 'sssssss', 'swsssws', 'sssssss', 'sssssss'];
    tow.forEach((row, j) => { for (let i = 0; i < row.length; i++) if (row[i] !== '.') f.set(tx - 3 + i, ty - 5 + j, row[i] === 'w' ? 'ink0' : 'stn4'); });
  }
  // labels
  const lb = o.labels ?? {};
  if ((lb.thames ?? 0) > 0) big(f, 112, 112, 'THAMES', 'sea4');
  if ((lb.westminster ?? 0) > 0) label(f, LMARK.parliament[0] + 8 + bigW('WESTMINSTER', sc) / 2, LMARK.parliament[1] + 6, 'WESTMINSTER', { sc });
  if ((lb.city ?? 0) > 0) label(f, LMARK.bank[0] - 12, LMARK.bank[1] + 8 + (sc - 1) * 2, 'THE CITY', { sc, k: 'gold' });
  if ((lb.eastEnd ?? 0) > 0) label(f, LMARK.eastend[0] + 10, LMARK.eastend[1] - 12 - 13 * sc, "LONDON'S EAST END", { sc });
  if ((lb.parishes ?? 0) > 0) {
    label(f, LMARK.spitalfields[0] - 2, LMARK.spitalfields[1] - 8 - 13 * sc, 'SPITALFIELDS', { sc });
    label(f, LMARK.whitechapel[0] + 14, LMARK.whitechapel[1] + 16, 'WHITECHAPEL', { sc });
  }
  const pins = o.pins ?? 0;
  (['nichols', 'chapman', 'stride', 'eddowes', 'kelly'] as const).forEach((k, i) => {
    const [x, y] = LSITE[k];
    mapPin(f, x, y, clamp01(pins - i), o.numbers ? i + 1 : undefined);
  });
  const lamps: Lamp[] = [];
  return { lamps, veils: [vignette(0.35)] };
}
void steps;

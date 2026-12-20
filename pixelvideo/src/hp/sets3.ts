// Hand-placed sets, part 3: the suspects board, the 1894 memo, the shawl and the DNA claim, the timeline, a newsboy,
// the story going round the world, and a slum cleared and rebuilt.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, candle, clamp01, cork, desk, ease, glow, hand, paper, pin, print, stamp, string, vignette } from './kit';
import { scrawl } from './sets2';
import { whitechapel, bricks } from './street';
import { LAND, CITIES } from '../px/legacy';

// ---------------------------------------------------------------- the suspects board
const HEAD_SIL = spr([
  '.......oooooo.......',
  '.....oooooooooo.....',
  '....oooooooooooo....',
  '....oooooooooooo....',
  '...oooooooooooooo...',
  '...oooooooooooooo...',
  '...oooooooooooooo...',
  '....oooooooooooo....',
  '....oooooooooooo....',
  '.....oooooooooo.....',
  '......oooooooo......',
  '.......oooooo.......',
  '.......oooooo.......',
  '...oooooooooooooo...',
  '.oooooooooooooooooo.',
  'oooooooooooooooooooo',
  'oooooooooooooooooooo',
  'oooooooooooooooooooo',
], { o: 'ink1' });
const POLE = spr([
  '.kkkkkk.', 'kggggggk', '.kwwwwk.', '.kwrrwk.', '.krrwwk.', '.krwwrk.', '.kwwrrk.', '.kwrrwk.', '.krrwwk.', '.krwwrk.',
  '.kwwrrk.', '.kwrrwk.', '.krrwwk.', '.krwwrk.', '.kwwrrk.', '.kwrrwk.', '.kwwwwk.', 'kggggggk', '.kkkkkk.',
], { k: 'ink0', g: 'gold', w: 'wh2', r: 'rd2' });
const PALETTE = spr([
  '....wwwwwwwww.....',
  '..wwWWWWWWWWWww...',
  '.wWWrrWWbbWWWWWw..',
  'wWWWrrWWbbWWyyWWw.',
  'wWWWWWWWWWWWyyWWw.',
  'wWggWWW..WWWWWWWw.',
  'wWggWWW..WWWwwWWw.',
  '.wWWWWWWWWWw..www.',
  '..wwWWWWWWw.......',
  '....wwwwww........',
], { w: 'wd2', W: 'wd3', r: 'rd2', b: 'sea3', y: 'wm4', g: 'gr3' });
function card(f: Frame, x: number, y: number, w: number, h: number, label: string, icon: (cx: number, cy: number) => void) {
  paper(f, x, y, w, h, { tone: 4 });
  icon(x + Math.round(w / 2), y + Math.round((h - 14) / 2));
  f.rect(x + 4, y + h - 16, w - 8, 12, 'ink0');
  bigC(f, x + w / 2, y + h - 13, label, 'pa5');
  pin(f, x + Math.round(w / 2), y + 3);
}
export function board(f: Frame, t: number, o: { many?: number; q?: number; barber?: number; painter?: number; kos?: number; links?: number } = {}): Scene {
  cork(f);
  // the crowd of small cards: the hundred-odd names put forward over the years
  const N = Math.round((o.many ?? 0) * 110);
  for (let i = 0; i < N; i++) {
    const x = 10 + Math.round(hash(i, 1, 3) * 440), y = 10 + Math.round(hash(i, 2, 3) * 228);
    paper(f, x, y, 16, 20, { tone: 3 + (hash(i, 3, 3) < 0.5 ? 1 : 0) });
    f.rect(x + 6, y + 5, 4, 4, 'ink1'); f.rect(x + 4, y + 10, 8, 6, 'ink1');
    pin(f, x + 8, y + 2, hash(i, 4, 3) > 0.5 ? 'rd' : 'sea');
  }
  const q = ease(o.q ?? 0);
  if (q > 0) {
    paper(f, 195, 52, 90, 92, { tone: 5 });
    const s = 7 - Math.round((1 - q) * 3);
    bigC(f, 240, 98 - Math.round((7 * s) / 2), '?', 'rd2', { s });
    pin(f, 240, 55);
  }
  if ((o.barber ?? 0) > 0) card(f, 40, 40, 90, 104, 'BARBER', (cx, cy) => draw(f, POLE, cx - 8, cy - 19, { s: 2 }));
  if ((o.painter ?? 0) > 0) card(f, 350, 40, 90, 104, 'PAINTER', (cx, cy) => draw(f, PALETTE, cx - 18, cy - 10, { s: 2 }));
  if ((o.kos ?? 0) > 0) card(f, 182, 150, 116, 100, 'KOSMINSKI', (cx, cy) => draw(f, HEAD_SIL, cx - 20, cy - 18, { s: 2 }));
  const L = o.links ?? 0;
  if (L > 0) {
    string(f, 85, 43, 240, 153, clamp01(L * 3));
    string(f, 395, 43, 240, 153, clamp01(L * 3 - 1));
    string(f, 240, 55, 240, 153, clamp01(L * 3 - 2));
  }
  return { lamps: [{ x: 240, y: 30, rx: 400, ry: 280, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- the 1894 memorandum naming three suspects
export function memo(f: Frame, t: number, o: { ring?: number } = {}): Scene {
  desk(f, 0, H, 1);
  paper(f, 70, 8, 340, 258, { tone: 4 });
  // age stains along the edges
  for (let y = 8; y < 266; y++) for (let x = 70; x < 410; x++) {
    const e = Math.min(x - 70, y - 8, 409 - x, 265 - y);
    if (e < 8 && hash(x, y, 98) < 0.5 - e * 0.06) f.set(x, y, 'pa3');
  }
  bigC(f, 240, 20, 'METROPOLITAN POLICE', 'ink0');
  bigC(f, 240, 32, 'CONFIDENTIAL', 'rd2', { s: 1 });
  text(f, 360, 22, '1894', 'ink1');
  f.hline(100, 379, 44, 'ink2');
  hand(f, 100, 54, 270, 6, { k: 'ink1', gap: 8, seed: 2 });
  const names = ['1. DRUITT', '2. KOSMINSKI', '3. OSTROG'];
  names.forEach((n, i) => scrawl(f, 140, 112 + i * 22, n, 'ink0'));
  hand(f, 100, 184, 270, 8, { k: 'ink1', gap: 8, seed: 7 });
  const r = clamp01(o.ring ?? 0);
  if (r > 0) {
    // a red ring drawn round the second name
    const cx = 140 + bigW(names[1]) / 2 + 2, cy = 137, rx = 46, ry = 10;
    const n = Math.round(r * 260);
    for (let i = 0; i < n; i++) {
      const a = -2.6 + (i / 220) * Math.PI * 2;
      const rr = 1 + (i / 260) * 0.08;
      const px = Math.round(cx + Math.cos(a) * rx * rr), py = Math.round(cy + Math.sin(a) * ry * rr);
      f.set(px, py, 'rd2'); f.set(px, py + 1, 'rd1');
    }
  }
  return { lamps: [{ x: 300, y: -20, rx: 420, ry: 320, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- the shawl, the DNA, and the doubt
export function lab(f: Frame, t: number, o: { helix?: number; stamp?: number } = {}): Scene {
  // tiled wall, a long bench
  for (let y = 0; y < 180; y++) for (let x = 0; x < W; x++) f.set(x, y, x % 20 === 0 || y % 20 === 0 ? 'cy1' : 'cy2');
  for (let y = 180; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y < 184 ? 'cy4' : y < 188 ? 'cy3' : 'cy1');
  // monitor with a turning double helix
  const mx = 300, my = 24, mw = 160, mh = 116;
  f.rect(mx, my, mw, mh, 'ink0'); f.rect(mx + 4, my + 4, mw - 8, mh - 8, 'cy0');
  f.rect(mx + mw / 2 - 6, my + mh, 12, 30, 'stn2'); f.rect(mx + mw / 2 - 24, my + mh + 28, 48, 6, 'stn3');
  const hu = clamp01(o.helix ?? 0);
  const len = Math.round(hu * (mw - 24));
  for (let i = 0; i < len; i++) {
    const x = mx + 12 + i;
    const a = i * 0.14 + t * 2;
    const y1 = Math.round(my + mh / 2 + Math.sin(a) * 30), y2 = Math.round(my + mh / 2 - Math.sin(a) * 30);
    const front1 = Math.cos(a) > 0;
    if (i % 8 === 0) for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++) f.set(x, y, (y - Math.min(y1, y2)) < Math.abs(y1 - y2) / 2 ? 'cy3' : 'wm3', true);
    f.set(x, y1, front1 ? 'cy5' : 'cy3', true); f.set(x, y1 + 1, front1 ? 'cy4' : 'cy2', true);
    f.set(x, y2, front1 ? 'cy3' : 'cy5', true); f.set(x, y2 + 1, front1 ? 'cy2' : 'cy4', true);
  }
  text(f, mx + 10, my + 8, 'MATCH?', 'cy4', true);
  // the report on a clipboard
  const rx = 150, ry = 46;
  f.rect(rx - 4, ry - 4, 118, 146, 'wd2'); f.rect(rx + 40, ry - 8, 30, 8, 'stn3');
  paper(f, rx, ry, 110, 138, { tone: 5, shadow: false });
  bigC(f, rx + 55, ry + 10, 'DNA REPORT', 'ink0');
  f.hline(rx + 8, rx + 101, ry + 20, 'ink2');
  print(f, rx + 8, ry + 26, 94, 28, { k: 'ink2', gap: 3, seed: 3 });
  // the shawl in an evidence bag on the bench: brown wool, a border of daisies
  const sx = 24, sy = 196, sw = 150, sh = 52;
  f.rect(sx - 4, sy - 6, sw + 8, sh + 12, 'cy3'); f.rect(sx - 3, sy - 5, sw + 6, sh + 10, 'cy2');
  for (let j = 0; j < sh; j++) for (let i = 0; i < sw; i++) {
    let k: Col = j % 4 === 0 ? 'dg1' : 'dg2';
    const border = j < 9 || j >= sh - 9 || i < 9 || i >= sw - 9;
    if (border) k = 'dg0';
    // little daisies along the border: a plus of petals round a gold eye
    const fx = (i % 12) - 4, fy = ((j < 9 || j >= sh - 9) ? (j < 9 ? j : j - (sh - 9)) : (i < 9 ? i : i - (sw - 9))) - 4;
    if (border && ((j < 9 || j >= sh - 9) ? (Math.abs(fx) + Math.abs(fy) === 1) : false)) k = 'pa5';
    if (border && (j < 9 || j >= sh - 9) && fx === 0 && fy === 0) k = 'wm4';
    if (j === sh - 1 && i % 2 === 0) k = 'dg1';
    f.set(sx + i, sy + j, k);
  }
  f.rect(sx + sw - 30, sy - 4, 28, 12, 'pa5'); text(f, sx + sw - 27, sy - 1, 'EVID', 'rd2');
  for (let i = 0; i < 10; i++) f.set(sx + 6 + i, sy - 2 + Math.round(i * 0.5), 'cy5');
  // the verdict, stamped
  stamp(f, rx + 55, ry + 78, 'DISPUTED', clamp01(o.stamp ?? 0));
  return { lamps: [{ x: 240, y: -10, rx: 400, ry: 300, steps: 1, soft: true }], veils: [glow(380, 82, 70, 0.15, 'cy4'), vignette(0.45)] };
}

// ---------------------------------------------------------------- the timeline: five dates, then nothing
export function timeline(f: Frame, t: number, o: { marks?: number; ext?: number } = {}): Scene {
  desk(f, 0, H, 1);
  paper(f, 14, 40, 452, 190, { tone: 4 });
  const x0 = 40, y = 140, mw = 70; // pixels per month, Aug = 0
  const ext = clamp01(o.ext ?? 0);
  const x1 = x0 + mw * 4 + Math.round(ext * 120);
  for (let x = x0; x <= x1; x++) { f.set(x, y, 'ink0'); f.set(x, y + 1, 'ink1'); }
  const months = ['AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB'];
  months.forEach((m, i) => {
    const x = x0 + i * mw;
    if (x > x1) return;
    f.vline(x, y - 4, y + 5, 'ink0');
    text(f, x + 4, y + 10, m, i < 4 ? 'ink1' : 'ink2');
  });
  big(f, x0, 60, '1888', 'ink0', { s: 2 });
  if (ext > 0.75) big(f, x0 + 5 * mw - 10, 60, '1889', 'ink2', { s: 2 });
  // the five murders as red pins on the line (by day of the season)
  const days = [30, 38, 60, 60, 100]; // days after 1 Aug
  const marks = o.marks ?? 5;
  days.forEach((d, i) => {
    if (i >= marks) return;
    const x = x0 + Math.round((d / 30.5) * mw);
    const up = i === 3 ? 14 : 0;
    for (let j = -3; j <= 3; j++) for (let k = -3; k <= 3; k++) if (j * j + k * k <= 9) f.set(x + j, y - 14 - up + k, j + k > 2 ? 'rd1' : 'rd2');
    f.vline(x, y - 11 - up, y - 1, 'ink1');
  });
  // after Kelly: nothing more, the line runs on into question marks
  if (ext > 0.3) {
    const qx = x0 + mw * 4 + 30;
    for (let i = 0; i < 3; i++) if (ext > 0.4 + i * 0.2) bigC(f, qx + i * 40, y - 30, '?', 'ink2', { s: 2 });
  }
  return { lamps: [{ x: 240, y: 0, rx: 420, ry: 300, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- a newsboy crying the late edition
const BOY = spr([
  '....oooo....',
  '...occcco...',
  '..occccccoo.',
  '...oxsssso..',
  '...oxssseo..',
  '...oxsssso..',
  '....osSso...',
  '...oowwwoo..',
  '..ojjjjjjjo.',
  '..ojjjjjjjo.',
  '.ojjjjjjjjo.',
  '.ojjjjjjjo..',
  '..ojjjjjjjo.',
  '..ojjjjjjjo.',
  '..ojjjbjjjo.',
  '..ojjjjjjjo.',
  '..otttttto..',
  '..otto.otto.',
  '..otto.otto.',
  '..otto.otto.',
  '..osso.osso.',
  '..osso.osso.',
  '..obbo.obbo.',
  '..oooo.oooo.',
], { o: 'out', c: 'tw1', x: 'hair2', s: 'skin2', S: 'skin1', e: 'out', w: 'wh1', j: 'tw2', b: 'ir1', t: 'tw0' });
export function newsboy(f: Frame, t: number): Scene {
  const s = whitechapel(f, t, 300, { walkers: [{ kind: 'm', x0: 300 + 380, v: -10, y: 214 }, { kind: 'w', x0: 300 + 20, v: 8, y: 212 }] });
  const bx = 228, by = 218;
  const wave = Math.floor(t * 3) % 2;
  draw(f, BOY, bx, by - BOY.h + 1);
  // arm raised, a paper held up
  f.vline(bx + 10, by - 30 - wave, by - 20, 'tw2'); f.set(bx + 11, by - 30 - wave, 'skin2');
  paper(f, bx + 6, by - 44 - wave, 16, 13, { tone: 5 });
  f.hline(bx + 8, bx + 19, by - 41 - wave, 'ink0'); print(f, bx + 8, by - 38 - wave, 11, 3, { k: 'ink2' });
  // the placard on its A-board
  const px = 250, py = 172;
  f.rect(px, py, 38, 44, 'wd1');
  paper(f, px + 2, py + 2, 34, 36, { tone: 5, shadow: false });
  text(f, px + 5, py + 5, 'SPECIAL', 'ink0');
  text(f, px + 5, py + 11, 'EDITION', 'ink0');
  bigC(f, px + 19, py + 19, 'EAST', 'rd2');
  bigC(f, px + 19, py + 28, 'END', 'rd2');
  f.vline(px + 2, py + 38, py + 46, 'wd0'); f.vline(px + 35, py + 38, py + 46, 'wd0');
  return s;
}

// ---------------------------------------------------------------- the story goes round the world
const prj = (lon: number, lat: number): [number, number] => [15 + ((lon + 180) / 360) * 450, 26 + ((80 - lat) / 140) * 219];
function inPoly(x: number, y: number, P: [number, number][]) {
  let c = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const [xi, yi] = P[i], [xj, yj] = P[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}
let LANDMASK: Uint8Array | null = null;
export function world(f: Frame, t: number, o: { n?: number } = {}): Scene {
  if (!LANDMASK) {
    LANDMASK = new Uint8Array(W * H);
    const polys = LAND.map((p) => p.map(([a, b]) => prj(a, b)));
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (polys.some((p) => inPoly(x + 0.5, y + 0.5, p))) LANDMASK[y * W + x] = 1;
  }
  const M = LANDMASK;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const land = M[y * W + x];
    let k: Col;
    if (land) {
      const coast = !M[y * W + x - 1] || !M[y * W + x + 1] || !M[(y - 1) * W + x] || !M[(y + 1) * W + x];
      k = coast ? 'pa2' : (x + y) % 5 === 0 ? 'pa3' : 'pa4';
    } else {
      const near = M[y * W + x - 2] || M[y * W + x + 2] || M[(y - 2) * W + x] || M[(y + 2) * W + x];
      k = near ? 'sea3' : (y % 4 === 0 && (x + Math.floor(y / 4) * 3) % 9 < 5) ? 'sea1' : 'sea2';
    }
    f.set(x, y, k);
  }
  // graticule
  for (let lon = -150; lon <= 180; lon += 30) { const [x] = prj(lon, 0); for (let y = 26; y < 245; y += 3) if (!M[y * W + Math.round(x)]) f.set(Math.round(x), y, 'sea3'); }
  const [lx, ly] = prj(-0.1, 51.5);
  const n = o.n ?? 0;
  for (let k = 0; k < CITIES.length; k++) {
    const u = clamp01(n - k);
    if (u <= 0) continue;
    const [name, lon, lat] = CITIES[k];
    const [cx, cy] = prj(lon, lat);
    const m = Math.round(Math.hypot(cx - lx, cy - ly) / 2);
    for (let i = 0; i < Math.round(m * Math.min(1, u * 2)); i++) {
      const s = i / m;
      const bx = lx + (cx - lx) * s, by = ly + (cy - ly) * s - Math.sin(s * Math.PI) * 20;
      if (i % 2 === 0) f.set(Math.round(bx), Math.round(by), 'rd3');
    }
    if (u > 0.5) {
      paper(f, cx - 5, cy - 7, 10, 12, { tone: 5 });
      f.hline(cx - 3, cx + 2, cy - 5, 'ink0'); print(f, cx - 3, cy - 3, 6, 3, { k: 'ink2' });
      const tw = textW(name);
      const tx = Math.max(2, Math.min(W - tw - 2, Math.round(cx - tw / 2)));
      f.rect(tx - 2, cy + 7, tw + 4, 9, 'ink0'); text(f, tx, cy + 9, name, 'pa5');
    }
  }
  for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (i * i + j * j <= 5) f.set(Math.round(lx) + i, Math.round(ly) + j, 'rd3');
  const lw = textW('LONDON');
  f.rect(Math.round(lx) - lw / 2 - 2, Math.round(ly) - 13, lw + 4, 9, 'rd2'); text(f, Math.round(lx) - lw / 2, Math.round(ly) - 11, 'LONDON', 'pa5');
  return { lamps: [], veils: [vignette(0.45)] };
}

// ---------------------------------------------------------------- a rookery cleared, model dwellings built (u: 0 old, 1 new)
function oldHouse(f: Frame, x: number, w: number, top: number, seed: number, sink: number) {
  const base = 220;
  const y0 = top + sink;
  if (y0 >= base) return;
  // a crooked house: walls lean, the roof sags, boards over the windows
  for (let y = y0; y < base; y++) {
    const lean = Math.round((base - y) * (hash(seed, 1, 99) < 0.5 ? -0.04 : 0.05));
    for (let i = 0; i < w; i++) {
      const xx = x + i + lean;
      const course = Math.floor((y - sink) / 3), bx = i + (course % 2) * 3;
      let k: Col = (y - sink) % 3 === 2 || bx % 6 === 5 ? 'brk1' : 'brk2';
      if (hash(Math.floor(bx / 6), course, seed) < 0.1) k = 'stn2';
      f.set(xx, y, k);
    }
  }
  for (let j = 0; j < 12; j++) {
    const yy = y0 - 12 + j;
    if (yy >= base) continue;
    const sag = Math.round(Math.sin((j / 12) * Math.PI) * 2);
    f.hline(x - 2 + Math.max(0, 6 - j) + sag, x + w + 1 - Math.max(0, 6 - j), yy, j === 0 ? 'sla3' : j % 3 === 0 ? 'sla1' : 'sla2');
  }
  for (let r = 0; r < 3; r++) for (let c = 0; c < Math.floor(w / 22); c++) {
    const wx = x + 6 + c * 22, wy = y0 + 10 + r * 34;
    if (wy + 16 >= base) continue;
    f.rect(wx, wy, 11, 16, hash(c, r, seed) < 0.4 ? 'wd2' : 'gl0');
    if (hash(c, r, seed) < 0.4) for (let j = 2; j < 16; j += 4) f.hline(wx, wx + 10, wy + j, 'wd1');
    f.hline(wx - 1, wx + 11, wy + 16, 'stn3');
  }
  // washing on a line
  if (seed % 2 === 0) {
    const ly = y0 + 44;
    if (ly < base) { f.hline(x + 4, x + w - 4, ly, 'stn3'); for (let i = 0; i < 4; i++) f.rect(x + 8 + i * 12, ly + 1, 7, 9, (['wh1', 'sh2', 'wh0', 'sea3'] as Col[])[i]); }
  }
}
function newBlock(f: Frame, rise: number) {
  // a five-storey block of model dwellings, rising behind a frame of scaffolding
  const x0 = 50, x1 = 430, top = 46, base = 220;
  const ytop = Math.round(base - (base - top) * rise);
  if (rise <= 0) return;
  bricks(f, x0, ytop, x1, base, 3, 21);
  for (let fl = 0; fl < 5; fl++) {
    const wy = top + 16 + fl * 34;
    if (wy < ytop) continue;
    f.hline(x0, x1 - 1, wy - 6, 'stn3');
    for (let c = 0; c < 12; c++) { const wx = x0 + 12 + c * 31; f.rect(wx, wy, 12, 20, 'gl1'); f.hline(wx - 1, wx + 12, wy + 20, 'stn4'); f.vline(wx + 6, wy, wy + 19, 'stn3'); f.hline(wx, wx + 11, wy + 9, 'stn3'); }
  }
  if (ytop <= top + 2) {
    f.rect(x0 - 2, top - 6, x1 - x0 + 4, 8, 'stn3'); f.hline(x0 - 2, x1 + 1, top - 6, 'stn4');
    f.rect(200, top + 2, 80, 11, 'stn4');
    bigC(f, 240, top + 4, 'DWELLINGS', 'ink1');
  }
  // scaffold poles while it rises
  if (rise < 1) for (let x = x0 - 6; x <= x1 + 6; x += 38) { f.vline(x, ytop - 10, base - 1, 'wd3'); for (let y = ytop; y < base; y += 34) f.hline(x - 19, x + 19, y, 'wd2'); }
}
export function slum(f: Frame, t: number, o: { u?: number } = {}): Scene {
  const u = clamp01(o.u ?? 0);
  // an overcast day
  for (let y = 0; y < 220; y++) for (let x = 0; x < W; x++) f.set(x, y, y < 60 ? 'stn3' : y < 120 ? 'stn4' : 'stn5');
  for (let i = 0; i < 6; i++) {
    const cx = (i * 97 + t * 4) % 560 - 40, cy = 20 + (i % 3) * 18;
    for (let j = 0; j < 7; j++) f.hline(Math.round(cx + Math.abs(3 - j) * 4), Math.round(cx + 60 - Math.abs(3 - j) * 4), cy + j, 'stn4');
  }
  const sink = u < 0.5 ? Math.round(ease(u / 0.5) * 200) : 999;
  const houses = [[14, 88, 92], [108, 70, 76], [184, 96, 100], [286, 82, 84], [374, 92, 96]];
  if (u < 0.5) houses.forEach(([x, w, top], i) => oldHouse(f, x, w, top, i + 2, sink));
  else newBlock(f, ease((u - 0.5) / 0.5));
  // ground
  for (let y = 220; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y === 220 ? 'cb4' : (x + (y % 2) * 3) % 6 === 0 || y % 4 === 0 ? 'cb2' : 'cb3');
  // dust where the old houses came down
  const dust = u > 0.05 && u < 0.7 ? Math.sin(((u - 0.05) / 0.65) * Math.PI) : 0;
  const veils: Veil[] = [
    { col: 'pa3', alpha: (x, y) => (dust > 0 ? steps(clamp01(1 - Math.abs(y - 200) / 80) * (0.6 + 0.4 * Math.sin(x / 23 + t * 2)) * dust, 4) * 0.8 : 0) },
    vignette(0.35),
  ];
  return { lamps: [], veils };
}

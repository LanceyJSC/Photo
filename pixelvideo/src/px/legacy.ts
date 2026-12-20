// Explainer sets for the suspects and the legacy: the evidence board, the 1894 memo, the shawl and the DNA claim,
// a timeline, a world map, a slum cleared, and a memorial to the five women.
import { H, Px, R, W, hash, sign, signS, signSW, signW } from './engine';
import { card, clamp01, cork, desk, ease, newspaper, paper, pin, print, ring, stamp, string, unknownHead, wallpaper, candle } from './kit';
import { portrait, FIVE } from './portraits';
import { man } from './people';
import { street } from './whitechapel';

// ---------------------------------------------------------------- the evidence board
const barberIcon = (p: Px) => (x: number, y: number) => {
  p.rect(x - 4, y - 14, 8, 28, R.chalk, 5);
  for (let j = 0; j < 28; j++) if (((j + 40) % 8) < 3) p.rect(x - 4 + ((j >> 1) % 2), y - 14 + j, 7, 1, R.red, 4.2);
  p.rect(x - 6, y - 17, 12, 3, R.ink, 2); p.rect(x - 6, y + 14, 12, 3, R.ink, 2);
};
const painterIcon = (p: Px) => (x: number, y: number) => {
  p.disc(x, y, 13, R.wood, 5);
  p.disc(x + 6, y + 5, 3, R.wood, 2.4);
  p.disc(x - 6, y - 5, 2.5, R.red, 4.4); p.disc(x + 1, y - 8, 2.5, R.water, 6); p.disc(x - 8, y + 3, 2.5, R.grass, 5); p.disc(x + 7, y - 3, 2.5, R.glow, 6);
  p.line(x - 14, y + 16, x + 4, y - 2, R.ink, 1, 2);
};
const headIcon = (p: Px) => (x: number, y: number) => unknownHead(p, x, y + 6, 1, R.ink, 1.2);

export function board(p: Px, t: number, o: { many?: number; q?: number; barber?: number; painter?: number; kos?: number; links?: number }) {
  cork(p);
  // a crowd of small cards: the hundred-odd names put forward over the years
  const N = Math.round((o.many ?? 0) * 110);
  for (let i = 0; i < N; i++) {
    const x = 16 + Math.round(hash(i, 1, 3) * 580), y = 16 + Math.round(hash(i, 2, 3) * 300);
    paper(p, x, y, 22, 26, { l: 4.4 + hash(i, 3, 3) * 1.4, seed: i });
    unknownHead(p, x + 11, y + 14, 0.45, R.ink, 2);
    pin(p, x + 11, y + 2, hash(i, 4, 3) > 0.5 ? R.red : R.water);
  }
  const q = ease(o.q ?? 0);
  if (q > 0) {
    const k = 6 + Math.round((1 - q) * 4);
    paper(p, 260, 70, 120, 120, { l: 5.6, seed: 2 });
    signS(p, 320 - Math.round(signSW('?', k) / 2), 130 - Math.round(5 * k / 2), '?', R.red, 4.4, k);
    pin(p, 320, 73);
  }
  if ((o.barber ?? 0) > 0) card(p, 60, 60, 110, 120, 'BARBER', barberIcon(p));
  if ((o.painter ?? 0) > 0) card(p, 470, 60, 110, 120, 'PAINTER', painterIcon(p));
  if ((o.kos ?? 0) > 0) card(p, 250, 200, 140, 116, 'KOSMINSKI', headIcon(p));
  const L = o.links ?? 0;
  if (L > 0) {
    string(p, 115, 64, 320, 204, clamp01(L * 3));
    string(p, 525, 64, 320, 204, clamp01(L * 3 - 1));
    string(p, 320, 74, 320, 204, clamp01(L * 3 - 2));
  }
  p.addLight({ x: 320, y: 60, r: 480, k: 2.8, d0: -1, d1: 2 });
}

// ---------------------------------------------------------------- the 1894 memo
export function memo(p: Px, t: number, o: { ring?: number }) {
  desk(p, t, { lamp: [90, 20], k: 3.4 });
  paper(p, 150, 14, 340, 332, { l: 5.6, seed: 31 });
  sign(p, 320 - Math.round(signW('METROPOLITAN POLICE') / 2), 30, 'METROPOLITAN POLICE', R.ink, 0.8);
  signS(p, 320 - Math.round(signSW('CONFIDENTIAL', 2) / 2), 42, 'CONFIDENTIAL', R.red, 3.6, 2);
  sign(p, 440, 30, '1894', R.ink, 1);
  print(p, 176, 66, 288, 18, { gap: 4, seed: 4, l: 1.8 });
  const names = ['1. M. J. DRUITT', '2. KOSMINSKI', '3. M. OSTROG'];
  names.forEach((n, i) => signS(p, 196, 150 + i * 26, n, R.ink, 0.6, 2));
  print(p, 176, 236, 288, 22, { gap: 4, seed: 7, l: 1.8 });
  const r = o.ring ?? 0;
  if (r > 0) ring(p, 196 + Math.round(signSW('2. KOSMINSKI', 2) / 2), 181, 82, 15, clamp01(r));
}

// ---------------------------------------------------------------- the shawl and the DNA claim (2019)
export function lab(p: Px, t: number, o: { helix?: number; stamp?: number }) {
  // pale lab wall and a steel bench
  for (let y = 0; y < 230; y++) for (let x = 0; x < W; x++) p.set(x, y, R.fog, 3.6 + (x % 80 === 0 ? -0.6 : 0));
  for (let y = 230; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.stone, 5.2 - (y - 230) * 0.012 + (y === 230 ? 1.4 : 0));
  // the shawl laid out on the bench: dark wool with a border of small flowers
  p.d = 0.5;
  const sx = 70, sy = 250, sw = 250, sh = 80;
  p.poly([[sx, sy], [sx + sw, sy - 6], [sx + sw + 12, sy + sh], [sx - 8, sy + sh + 4]], R.shawl, 2.4);
  for (let y = sy; y < sy + sh; y++) for (let x = sx - 6; x < sx + sw + 10; x++) {
    const i = p.get(x, y);
    if (i < 0 || p.ramp[i] !== R.shawl) continue;
    const edge = y < sy + 12 || y > sy + sh - 12;
    if (edge && (x * 7 + y * 3) % 23 === 0) { p.set(x, y, R.water, 6.4); p.set(x + 1, y, R.glow, 6); p.set(x - 1, y, R.water, 6.4); p.set(x, y - 1, R.water, 6.4); p.set(x, y + 1, R.water, 6.4); }
    else if (edge && (x + y) % 5 === 0) p.set(x, y, R.shawl, 3.6);
  }
  // test tubes in a rack
  for (let k = 0; k < 5; k++) { p.rect(380 + k * 16, 180, 8, 44, R.chalk, 4.8); p.rect(380 + k * 16, 204, 8, 20, k % 2 ? R.water : R.grass, 5); }
  p.rect(372, 214, 90, 8, R.iron, 4);
  // a monitor with a turning double helix
  p.rect(480, 92, 132, 92, R.ink, 1); p.rect(486, 98, 120, 80, R.water, 1.6); p.rect(540, 184, 16, 20, R.ink, 1.4); p.rect(520, 204, 56, 6, R.ink, 1.6);
  const hv = o.helix ?? 0;
  if (hv > 0) {
    p.em = true;
    for (let i = 0; i < Math.round(100 * hv); i++) {
      const x = 492 + i * 1.08, a = i * 0.16 + t * 2.4;
      const y1 = 138 + Math.sin(a) * 24, y2 = 138 - Math.sin(a) * 24;
      p.set(Math.round(x), Math.round(y1), R.grass, 6.4); p.set(Math.round(x), Math.round(y2), R.water, 8);
      if (i % 6 === 0) p.line(Math.round(x), Math.round(y1), Math.round(x), Math.round(y2), R.water, 5);
    }
    p.em = false;
  }
  // microscope
  p.rect(390, 120, 10, 50, R.iron, 4); p.rect(372, 166, 48, 8, R.iron, 3); p.rect(396, 110, 22, 12, R.iron, 5); p.rect(402, 172, 24, 6, R.iron, 2.6);
  // the lab report, and the verdict of other experts
  paper(p, 190, 100, 150, 120, { l: 5.8, r: R.chalk, seed: 6 });
  signS(p, 204, 110, 'DNA REPORT', R.ink, 1, 2);
  print(p, 204, 130, 122, 20, { gap: 4, seed: 11, l: 2 });
  stamp(p, 265, 166, 'DISPUTED', clamp01(o.stamp ?? 0), 2);
  p.addLight({ x: 320, y: -40, r: 520, k: 1.6, d0: -1, d1: 2 });
  return { ambient: 0.6 };
}

// ---------------------------------------------------------------- the timeline: five dates, then nothing
const MONTHS = ['AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB'];
export function timeline(p: Px, t: number, o: { marks: number; ext: number }) {
  desk(p, t, { lamp: [320, 0], k: 3 });
  paper(p, 20, 110, 600, 150, { l: 5.4, seed: 9 });
  const x0 = 50, mw = 80; // a month is 80 px; day d of month m sits at x0 + m*mw + d/31*mw
  const lineEnd = x0 + mw * 4 + o.ext * mw * 3;
  for (let x = x0; x < lineEnd; x++) p.rect(x, 184, 1, 3, R.ink, x < x0 + mw * 3.3 ? 1 : 2.6);
  MONTHS.forEach((m, i) => {
    const mx = x0 + i * mw;
    if (i >= 4 && o.ext * 3 < i - 3.2) return;
    p.rect(mx, 178, 2, 14, R.ink, 1.4);
    signS(p, mx + 6, 200, m, R.ink, i < 4 ? 1 : 2.6, 2);
  });
  sign(p, x0, 140, '1888', R.ink, 1.4); sign(p, x0 + 5 * mw, 140, '1889', R.ink, 2.4);
  const dates: [number, number][] = [[0, 31], [1, 8], [1, 30], [1, 30], [3, 9]];
  for (let k = 0; k < 5; k++) {
    const u = clamp01(o.marks - k);
    if (u <= 0) continue;
    const [m, d] = dates[k];
    const x = Math.round(x0 + m * mw + (d / 31) * mw) + (k === 3 ? 6 : 0);
    const r = 3 + ease(u) * 3;
    p.disc(x, 185, r, R.red, 4.4);
    p.set(x - 1, 183, R.red, 6);
  }
  if (o.ext > 0.5) {
    const a = clamp01((o.ext - 0.5) * 3);
    const qx = x0 + mw * 5.5;
    signS(p, qx - 20, 150, '...', R.ink, 2.6 - a * 0.6, 2);
  }
}

// ---------------------------------------------------------------- a news vendor with a placard
export function newsboy(p: Px, t: number) {
  street(p, t, 420 + t * 4, { leaves: 0 });
  // placard on an A-frame
  p.d = 0.25;
  const bx = 300, by = 300;
  p.line(bx, by, bx + 14, by - 70, R.wood, 2, 2); p.line(bx + 56, by, bx + 42, by - 70, R.wood, 2, 2);
  paper(p, bx - 2, by - 78, 60, 62, { l: 5.6, r: R.chalk, seed: 5 });
  sign(p, bx + 4, by - 72, 'SPECIAL', R.ink, 0.6);
  sign(p, bx + 4, by - 64, 'EDITION', R.ink, 0.6);
  signS(p, bx + 3, by - 52, 'EAST', R.red, 4.4, 2);
  signS(p, bx + 3, by - 38, 'END', R.red, 4.4, 2);
  // the vendor, waving a paper
  man(p, 384, 302, { coat: R.tweed, hat: 'cap' }, -1, 0);
  const wave = Math.round(Math.sin(t * 7) * 3);
  paper(p, 360, 236 + wave, 20, 24, { l: 5.8, r: R.chalk, seed: 2 });
  print(p, 363, 242 + wave, 14, 5, { seed: 2 });
  // a bundle at his feet
  for (let k = 0; k < 4; k++) p.rect(396, 290 - k * 4, 26, 4, R.chalk, 4.6 - (k % 2) * 0.8);
}

// ---------------------------------------------------------------- the story going round the world
export const LAND: [number, number][][] = [
  [[-168, 66], [-140, 70], [-95, 72], [-80, 62], [-60, 55], [-52, 47], [-66, 44], [-76, 35], [-81, 25], [-97, 26], [-105, 20], [-95, 16], [-83, 9], [-78, 8], [-86, 15], [-105, 22], [-117, 32], [-124, 40], [-125, 49], [-135, 58], [-150, 60], [-165, 62]],
  [[-55, 60], [-45, 60], [-20, 70], [-20, 80], [-60, 82], [-70, 76]],
  [[-78, 8], [-60, 10], [-50, 0], [-35, -6], [-40, -22], [-48, -28], [-58, -38], [-65, -55], [-72, -50], [-72, -30], [-70, -18], [-80, -5]],
  [[-10, 36], [-9, 43], [-2, 44], [-5, 48], [0, 50], [5, 53], [8, 57], [5, 62], [15, 69], [28, 71], [40, 67], [60, 68], [60, 45], [40, 45], [30, 40], [26, 40], [20, 40], [15, 38], [12, 44], [6, 43], [0, 38]],
  [[-5, 50], [1, 51], [2, 53], [-2, 56], [-3, 58], [-6, 58], [-5, 54], [-4, 51]],
  [[-17, 21], [-10, 30], [-5, 36], [10, 37], [25, 32], [33, 31], [35, 25], [43, 12], [51, 11], [40, -2], [40, -15], [35, -25], [28, -33], [18, -34], [12, -18], [13, -5], [8, 4], [-8, 5], [-15, 11]],
  [[40, 45], [60, 45], [60, 68], [80, 73], [110, 76], [140, 72], [170, 68], [180, 65], [160, 60], [155, 50], [140, 45], [130, 35], [122, 30], [120, 22], [108, 20], [105, 10], [100, 13], [98, 8], [92, 22], [80, 15], [77, 8], [72, 20], [66, 25], [57, 25], [50, 30], [48, 29], [55, 22], [52, 15], [43, 13], [35, 30], [36, 36], [27, 41]],
  [[114, -22], [122, -18], [130, -12], [137, -12], [142, -11], [146, -19], [153, -26], [150, -37], [141, -38], [135, -35], [115, -34]],
  [[130, 31], [136, 34], [141, 41], [140, 36], [135, 33]],
  [[166, -46], [174, -41], [178, -38], [172, -34], [168, -44]],
];
const prj = (lon: number, lat: number): [number, number] => [20 + ((lon + 180) / 360) * 600, 34 + ((80 - lat) / 140) * 292];
export const CITIES: [string, number, number][] = [['NEW YORK', -74, 40.7], ['PARIS', 2.3, 48.9], ['MELBOURNE', 145, -37.8], ['BOMBAY', 72.8, 19], ['CAPE TOWN', 18.4, -33.9], ['SAN FRANCISCO', -122.4, 37.8], ['BUENOS AIRES', -58.4, -34.6]];
export function world(p: Px, t: number, o: { n: number }) {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.water, 2 + ((x + y * 2) % 12 === 0 ? 0.5 : 0) + (y < 8 || y > H - 9 ? -1 : 0));
  for (const poly of LAND) p.poly(poly.map(([a, b]) => prj(a, b)), R.paper, (x: number, y: number) => 4.4 + (hash(x, y, 2) < 0.05 ? -0.6 : 0));
  // graticule
  for (let lon = -150; lon <= 180; lon += 30) for (let y = 34; y < 326; y += 3) { const [x] = prj(lon, 0); p.set(Math.round(x), y, R.water, 3.2); }
  const [lx, ly] = prj(-0.1, 51.5);
  for (let k = 0; k < CITIES.length; k++) {
    const u = clamp01(o.n - k);
    if (u <= 0) continue;
    const [name, lon, lat] = CITIES[k];
    const [cx, cy] = prj(lon, lat);
    // a dotted route from London
    const m = Math.round(Math.hypot(cx - lx, cy - ly) / 3);
    for (let i = 0; i < Math.round(m * Math.min(1, u * 2)); i++) {
      const s = i / m;
      const bx = lx + (cx - lx) * s, by = ly + (cy - ly) * s - Math.sin(s * Math.PI) * 26;
      if (i % 2 === 0) p.set(Math.round(bx), Math.round(by), R.red, 4.6);
    }
    if (u > 0.5) {
      // a tiny newspaper at the city
      paper(p, cx - 7, cy - 9, 14, 17, { l: 6, r: R.chalk, seed: k });
      p.rect(cx - 5, cy - 6, 10, 1, R.ink, 1); print(p, cx - 5, cy - 3, 10, 3, { seed: k });
      sign(p, Math.round(cx - signW(name) / 2), cy + 11, name, R.chalk, 4.6);
    }
  }
  // London
  p.disc(Math.round(lx), Math.round(ly), 3, R.red, 5);
  sign(p, Math.round(lx) - 14, Math.round(ly) - 12, 'LONDON', R.chalk, 5);
}

// ---------------------------------------------------------------- a slum court, cleared and rebuilt (u: 0 old, 1 new)
export function slum(p: Px, t: number, o: { u: number }) {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.fog, 4.4 - y * 0.006);
  const GROUND = 310;
  for (let y = GROUND; y < H; y++) for (let x = 0; x < W; x++) { const row = Math.floor((y - GROUND) / 8), off = row % 2 ? 8 : 0; p.set(x, y, R.cobble, 3 + ((y - GROUND) % 8 === 0 || (x + off) % 16 === 0 ? -0.8 : 0)); }
  const u = o.u;
  const fall = clamp01(u * 2), rise = clamp01(u * 2 - 1);
  // old houses: crooked, patched, washing strung between them; they sink into dust as `fall` rises
  if (fall < 1) {
    for (let k = 0; k < 6; k++) {
      const hx = 10 + k * 106, hw = 96, hh = 150 + Math.round(hash(k, 0, 5) * 60);
      const sink = Math.round(ease(clamp01(fall * 1.6 - k * 0.12)) * (hh + 10));
      const top = GROUND - hh + sink, lean = Math.round((hash(k, 1, 5) - 0.5) * 8);
      p.d = 0.6;
      p.poly([[hx, GROUND], [hx + lean, top], [hx + hw + lean, top + 4], [hx + hw, GROUND]], R.brick2, (x, y) => 2.6 + ((y % 7 === 0) ? -0.6 : 0) + (hash(x >> 3, y >> 2, k) < 0.1 ? -0.7 : 0));
      p.poly([[hx - 4 + lean, top + 2], [hx + hw / 2 + lean, top - 22], [hx + hw + 4 + lean, top + 6]], R.slate, 2);
      for (let wy = top + 22; wy < GROUND - 30; wy += 40) for (let wx = hx + 14; wx < hx + hw - 20; wx += 34) {
        p.rect(wx, wy, 16, 22, R.ink, 1);
        if (hash(wx, wy, 2) > 0.5) p.line(wx, wy, wx + 15, wy + 21, R.chalk, 2.4); // a broken pane boarded over
      }
      if (k < 5 && sink < 30) for (let i = 0; i < 106; i++) {
        const y = top + 60 + Math.round(Math.sin((i / 106) * Math.PI) * 14);
        p.set(hx + hw / 2 + i, y, R.ink, 2);
        if (i % 18 === 6) p.rect(hx + hw / 2 + i - 4, y + 1, 9, 12, [R.chalk, R.water, R.shawl][i % 3], 4);
      }
    }
    // dust
    if (fall > 0) for (let i = 0; i < 400 * Math.sin(fall * Math.PI); i++) {
      const x = Math.round(hash(i, 1, 9) * W), y = GROUND - Math.round(hash(i, 2, 9) * 120 * fall);
      p.set(x, y, R.stone, 5);
    }
  }
  // the new model dwellings: tall, regular, with white bands
  if (rise > 0) {
    const bx = 60, bw = 520, bh = Math.round(ease(rise) * 230);
    p.d = 0.5;
    for (let y = GROUND - bh; y < GROUND; y++) for (let x = bx; x < bx + bw; x++) {
      const band = (GROUND - y) % 46 < 4;
      p.set(x, y, band ? R.chalk : R.brick, band ? 4.4 : 3.4 + ((y % 6 === 0 || (x + (Math.floor(y / 6) % 2) * 6) % 12 === 0) ? -0.6 : 0));
    }
    for (let fy = GROUND - 40; fy > GROUND - bh + 10; fy -= 46) for (let wx = bx + 20; wx < bx + bw - 20; wx += 40) {
      p.rect(wx, fy - 18, 16, 26, R.ink, 1.6); p.rect(wx + 7, fy - 18, 2, 26, R.chalk, 4); p.rect(wx, fy - 6, 16, 2, R.chalk, 4);
    }
    if (rise >= 1) { p.rect(bx - 6, GROUND - bh - 8, bw + 12, 8, R.slate, 2.4); for (let c = 0; c < 6; c++) p.rect(bx + 40 + c * 90, GROUND - bh - 26, 12, 18, R.brick, 3); }
  }
  return { ambient: 1.6 };
}

// ---------------------------------------------------------------- the memorial: five portraits, a candle for each
const NAMES = ['MARY ANN NICHOLS', 'ANNIE CHAPMAN', 'ELIZABETH STRIDE', 'CATHERINE EDDOWES', 'MARY JANE KELLY'];
export function memorial(p: Px, t: number, o: { lit: number; names?: number }) {
  wallpaper(p, 2);
  // shelf
  p.d = 0.4;
  p.rect(0, 300, W, 10, R.wood, 3.2); p.rect(0, 310, W, 4, R.wood, 1.6);
  for (let y = 314; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.wood, 1.2);
  for (let k = 0; k < 5; k++) {
    const cx = 72 + k * 124;
    portrait(p, cx, 64, FIVE[k]);
    const nm = clamp01((o.names ?? 1) - k);
    if (nm > 0) {
      paper(p, cx - 40, 168, 80, 16, { l: 5, r: R.paper, seed: k });
      const n = NAMES[k];
      sign(p, Math.round(cx - signW(n) / 2), 174, n, R.ink, 0.6);
    }
    candle(p, cx, 300, t + k * 1.7, { lit: clamp01(o.lit - k), r: 110, k: 2.4, h: 30 });
  }
  return { ambient: 0.3 };
}

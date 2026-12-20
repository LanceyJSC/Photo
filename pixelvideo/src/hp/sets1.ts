// Hand-placed sets, part 1: the alley, the East End map, the calendar, a lodging house, the fourpence, the river,
// the memorial to the five women, and a doorstep at night.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { MAN_STILL, WOMAN, CONSTABLE, text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, candle, clamp01, desk, ease, glow, hand, paper, pin, vignette, wallpaper } from './kit';
import { bricks, whitechapel } from './street';

const BRK: Col[] = ['brk0', 'brk1', 'brk2', 'brk3', 'brk4', 'brk5', 'brk6'];
const CB: Col[] = ['cb0', 'cb1', 'cb2', 'cb3', 'cb4', 'cb5'];

// ---------------------------------------------------------------- the alley
// One-point perspective: brick walls and setts are mapped from the vanishing point, and every mortar line is found
// where the course number changes from one pixel to the next, so all lines are exactly one pixel wide.
const VX = 240, VY = 140;
const DISS = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const OPEN = { x0: 222, x1: 258, y0: 92, y1: 160 }; // the far mouth of the alley
const SIL = spr([
  '...ooo...',
  '...ooo...',
  '...ooo...',
  '.ooooooo.',
  '...ooo...',
  '...ooo...',
  '..ooooo..',
  '.ooooooo.',
  '.ooooooo.',
  'ooooooooo',
  'ooooooooo',
  'ooooooooo',
  'ooooooooo',
  '.ooooooo.',
  '.ooooooo.',
  '.ooo.ooo.',
  '.oo...oo.',
  '.oo...oo.',
  '.oo...oo.',
  'ooo...ooo',
], { o: 'out' });
const BRACKET = spr([
  'iiiiiiiiiii..',
  '.ii......i...',
  '..ii.....i...',
  '...ii...ooo..',
  '....ii.oWWWo.',
  '.....iioWYWo.',
  '......ioWZWo.',
  '.......oWWWo.',
  '........ooo..',
], { i: 'ir2', o: 'ir1', W: 'wm4', Y: 'wm5', Z: 'wm6' }, 'WYZ');

export function alley(f: Frame, t: number, o: { shadow?: number; fog?: number; gone?: number; lantern?: number } = {}): Scene {
  const fog = o.fog ?? 1;
  // far street seen through the mouth: a lamplit wall in fog
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y < 70 ? 'sky1' : y < 100 ? 'sky2' : 'sky3');
  for (let y = OPEN.y0; y < OPEN.y1; y++) for (let x = OPEN.x0; x < OPEN.x1; x++) f.set(x, y, y > 150 ? 'cb2' : (x + Math.floor(y / 3) * 3) % 6 === 0 || y % 3 === 0 ? 'stn1' : 'stn2');
  f.rect(234, 112, 6, 9, 'wm3', true); f.rect(235, 113, 4, 7, 'wm4', true); f.vline(237, 112, 120, 'wd1');
  // walls
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const left = x < OPEN.x0 + (y < OPEN.y0 ? 0 : 0) && x < VX, right = x >= OPEN.x1 && x >= VX;
      const d = left ? VX - x : right ? x - VX : 0;
      if (!d) continue;
      const v = (y - VY) / d; // height on the wall
      const vTop = -6.2, vBot = (OPEN.y1 - VY) / ((OPEN.x1 - OPEN.x0) / 2);
      const inMouth = x >= OPEN.x0 && x < OPEN.x1;
      if (inMouth) continue;
      if (v < vTop) continue; // sky above the walls
      if (v > vBot) continue; // the floor
      const u = 1 / d; // depth
      const K = 40; // courses per unit of height
      const course = Math.floor(v * K), courseBelow = Math.floor(((y + 1 - VY) / d) * K);
      const jx = left ? x + 1 : x - 1;
      const dn = left ? VX - jx : jx - VX;
      const brick = Math.floor(u * 3300 + (course % 2) * 0.5), brickNext = Math.floor((1 / dn) * 3300 + (course % 2) * 0.5);
      let b = 2;
      const far = d < 70;
      if (far) b = (course !== courseBelow && d > 45 && (x + y) % 2 === 0) ? 1 : 2;
      else if (course !== courseBelow || brick !== brickNext) b = 1;
      else if (hash(brick, course, 81) < 0.08) b = 3;
      else if (hash(brick, course, 81) < 0.14) b = 1;
      // soot rising from the ground and darker further in
      if (u > 0.03) b -= 1;
      if (v > vBot - 0.25 && (x + y) % 2 === 0) b -= 1;
      // the coping along the top of the wall
      if (v < vTop + 0.12) { f.set(x, y, 'stn2'); continue; }
      f.set(x, y, BRK[Math.max(0, b)]);
    }
  // setts on the floor
  for (let y = OPEN.y1; y < H; y++)
    for (let x = 0; x < W; x++) {
      const dy = y - VY;
      const w = (x - VX) / dy;
      const vBot = (OPEN.y1 - VY) / ((OPEN.x1 - OPEN.x0) / 2);
      if (Math.abs(w) > 1 / vBot) continue;
      const row = Math.floor(2600 / dy), rowBelow = Math.floor(2600 / (dy + 1));
      const col = Math.floor(w * 14 + (row % 2) * 0.5), colNext = Math.floor(((x + 1 - VX) / dy) * 14 + (row % 2) * 0.5);
      let k = 2;
      if (dy < 40) k = (row % 3 === 0) ? 1 : 2;
      else if (row !== rowBelow || col !== colNext) k = 0;
      else if (row !== Math.floor(2600 / (dy - 1))) k = 3;
      else if (hash(col, row, 82) < 0.3) k = 1;
      // the gutter down the middle
      if (Math.abs(w) < 0.03) k = Math.max(0, k - 1);
      f.set(x, y, CB[k]);
    }
  // a puddle in the middle distance catching the lamp
  for (let y = 196; y < 210; y++) for (let x = 0; x < W; x++) {
    const d = Math.hypot((x - 226) / 30, (y - 203) / 6.5);
    if (d < 1) f.set(x, y, (y + Math.floor(x / 4)) % 3 === 0 ? 'gl0' : 'gl1');
    if (d < 1 && Math.abs(x - 197) <= 1 && y % 2 === 0) f.set(x, y, 'wm3', true);
  }
  // the lamp on its bracket, half way down on the left
  draw(f, BRACKET, 176, 92);
  const lamps: Lamp[] = [{ x: 186, y: 99, rx: 80, ry: 96, steps: 2, soft: true }];
  // the figure at the end, and its shadow stretching towards us
  const sh = clamp01(o.shadow ?? 0);
  // `gone` dissolves the figure and its shadow into the fog, pixel by pixel in an ordered pattern
  const gone = clamp01(o.gone ?? 0);
  const keep = (x: number, y: number) => DISS[(y & 3) * 4 + (x & 3)] >= gone;
  if (sh > 0) {
    const fy = OPEN.y1 - SIL.h;
    for (let j = 0; j < SIL.h; j++) for (let i = 0; i < SIL.rows[j].length; i++) {
      const ch = SIL.rows[j][i];
      if (ch === '.' || ch === ' ' || !SIL.key[ch] || !keep(VX - 4 + i, fy + j)) continue;
      f.set(VX - 4 + i, fy + j, SIL.key[ch]);
    }
    const len = Math.round(sh * 90);
    for (let j = 0; j < len; j++) {
      const y = OPEN.y1 + j;
      const half = 3 + j * 0.09;
      for (let x = Math.round(VX - half + j * 0.15); x <= Math.round(VX + half + j * 0.15); x++) if (((x + y) % 2 === 0 || j < len - 6) && keep(x, y)) f.set(x, y, 'cb0');
    }
  }
  // a constable's lantern sweeping the empty alley floor from left to right, and back
  const ln = o.lantern ?? 0;
  const extra: Veil[] = [];
  if (ln > 0) {
    const u = 0.5 - 0.5 * Math.cos(Math.min(1, ln) * Math.PI);
    const lx = 150 + u * 190, ly = 212 - Math.sin(u * Math.PI) * 18;
    // the constable carrying it, walking across the alley floor
    const cs = CONSTABLE[Math.floor(ln * 14) % 4];
    const feet = Math.round(ly + 6), cx = Math.round(lx - 13);
    draw(f, cs, cx, feet - cs.h + 1, { flip: u > 0.98 });
    f.rect(Math.round(lx) - 1, feet - 17, 3, 4, 'wm5', true);
    f.set(Math.round(lx), feet - 18, 'ir1');
    lamps.push({ x: lx, y: feet - 14, rx: 58, ry: 34, steps: 3, soft: true });
    extra.push(glow(lx, feet - 15, 22, 0.5));
  }
  const veils: Veil[] = [
    glow(186, 99, 18, 0.5),
    glow(237, 116, 14, 0.3),
    { col: 'fog', alpha: (x, y) => {
      // the alley fills with fog towards the far end: depth follows the corridor's cross-section, a box round the vanishing point
      const vBot = (OPEN.y1 - VY) / ((OPEN.x1 - OPEN.x0) / 2);
      const n = Math.max(Math.abs(x - VX), Math.max(0, y - VY) / vBot);
      return steps((1 - n / 150) * fog, 4) * 0.45;
    } },
    vignette(0.5),
    ...extra,
  ];
  return { lamps, veils };
}

// ---------------------------------------------------------------- the East End map
const ROADS: [number, number, number, number, number][] = [
  [0, 150, 150, 147, 4], [150, 147, 480, 126, 5],   // Whitechapel High St / Road
  [196, 15, 207, 148, 4],                           // Commercial St
  [207, 148, 480, 202, 4],                          // Commercial Rd
  [90, 15, 147, 147, 3],                            // Bishopsgate
  [147, 147, 157, 225, 3],                          // Minories
  [0, 90, 480, 84, 2], [0, 52, 480, 43, 2],
  [255, 15, 264, 135, 2], [315, 15, 322, 129, 2], [390, 15, 394, 126, 2], [450, 15, 453, 124, 2],
  [247, 162, 240, 225, 2], [360, 177, 352, 225, 2], [420, 189, 420, 225, 2],
  [157, 187, 480, 214, 2],
];
export const SITES: { name: string; date: string; x: number; y: number }[] = [
  { name: "BUCK'S ROW", date: '31 AUG', x: 358, y: 99 },
  { name: 'HANBURY ST', date: '8 SEP', x: 225, y: 69 },
  { name: 'BERNER ST', date: '30 SEP', x: 313, y: 187 },
  { name: 'MITRE SQ', date: '30 SEP', x: 126, y: 160 },
  { name: "MILLER'S CT", date: '9 NOV', x: 183, y: 88 },
];
function distSeg(x: number, y: number, r: number[]) {
  const [x0, y0, x1, y1] = r;
  const dx = x1 - x0, dy = y1 - y0;
  const u = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)));
  return Math.hypot(x - (x0 + u * dx), y - (y0 + u * dy));
}
const riverY = (x: number) => 230 + Math.round(Math.sin(x * 0.016) * 7 + x * 0.015);
let ROADMAP: Int8Array | null = null;
function roadmap() {
  if (ROADMAP) return ROADMAP;
  ROADMAP = new Int8Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let road = 99;
    for (const r of ROADS) road = Math.min(road, distSeg(x, y, r) - r[4] / 2);
    // a mesh of narrow streets and courts between the main roads
    const gx = (x + Math.round(Math.sin(y * 0.05) * 3) + Math.floor(hash(Math.floor(y / 19), 3, 89) * 9)) % 19;
    const gy = (y + Math.round(Math.sin(x * 0.04) * 2) + Math.floor(hash(Math.floor(x / 23), 4, 89) * 7)) % 15;
    const minor = (gx === 0 && hash(Math.floor(x / 19), Math.floor(y / 15), 90) < 0.75) || (gy === 0 && hash(Math.floor(x / 23), Math.floor(y / 15), 91) < 0.7);
    ROADMAP[y * W + x] = road < 0 ? 2 : road < 1 ? 1 : minor ? 3 : 0;
  }
  return ROADMAP;
}
export function eastMap(f: Frame, t: number, o: { pins?: number; zones?: number } = {}): Scene {
  const RM = roadmap();
  const z = clamp01(o.zones ?? 0);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const e = Math.min(x, y, W - 1 - x, H - 1 - y);
      let k: Col;
      const ry = riverY(x);
      if (y > ry) {
        k = (y + Math.round(Math.sin(x * 0.09) * 1.5)) % 4 === 0 ? 'sea3' : 'sea4';
        if (y === ry + 1) k = 'sea2';
      } else if (y === ry) k = 'pa2';
      else {
        const r = RM[y * W + x];
        if (r === 2) k = 'pa5';
        else if (r === 1) k = 'pa2';
        else if (r === 3) k = 'pa5';
        else {
          // blocks, hatched; as `zones` rises the City turns gold and Whitechapel sinks into shadow
          const city = x < 115 + y * 0.12;
          k = (x + y) % 4 === 0 ? 'pa3' : 'pa4';
          if (city && x < z * 200) k = (x + y) % 4 === 0 ? 'goldD' : 'pa5';
          else if (!city && x > 180 && x > W - z * 320) k = (x + y) % 4 === 0 ? 'ink1' : 'pa2';
        }
      }
      // worn edges of the old sheet
      if (e < 3) k = 'pa1';
      else if (e < 6 && hash(x, y, 83) < 0.5) k = 'pa2';
      f.set(x, y, k);
    }
  text(f, 20, 24, 'THE CITY', 'ink0');
  const wl = textW('WHITECHAPEL');
  f.rect(286 - 2, 150 - 2, wl + 4, 9, 'pa5'); text(f, 286, 150, 'WHITECHAPEL', 'ink0');
  text(f, 158, 152, 'ALDGATE', 'ink1');
  text(f, 360, 250, 'RIVER THAMES', 'sea1');
  // compass rose
  f.vline(455, 16, 34, 'ink0'); f.hline(450, 460, 25, 'ink1');
  for (let j = 0; j < 4; j++) f.hline(455 - j, 455 + j, 18 + j, 'ink0');
  text(f, 454, 37, 'N', 'ink0');
  // pins drop in one at a time, then their dates
  const n = o.pins ?? 0;
  for (let k = 0; k < SITES.length; k++) {
    const u = clamp01(n - k);
    if (u <= 0) continue;
    const s = SITES[k];
    const drop = Math.round((1 - ease(Math.min(1, u * 2.2))) * -45);
    if (u > 0.3) { f.set(s.x + 1, s.y + 1, 'pa2'); f.set(s.x + 2, s.y + 1, 'pa2'); }
    f.vline(s.x, s.y - 7 + drop, s.y + drop, 'ir3');
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (i * i + j * j <= 5) f.set(s.x + i, s.y - 10 + drop + j, i + j > 1 ? 'rd1' : 'rd2');
    f.set(s.x - 1, s.y - 11 + drop, 'rd3');
    if (u > 0.55) {
      const lw = textW(s.date) + 4;
      const lx = Math.min(W - lw - 3, s.x + 5), ly = s.y - 20;
      f.rect(lx, ly, lw, 9, 'ink0'); text(f, lx + 2, ly + 2, s.date, 'pa5');
    }
  }
  return { lamps: [], veils: [vignette(0.45)] };
}

// ---------------------------------------------------------------- the calendar, August to November 1888
const MONTHS = [['AUG', 7, 31], ['SEP', 8, 30], ['OCT', 9, 31], ['NOV', 10, 30]] as const;
const MARKED: [number, number][] = [[0, 31], [1, 8], [1, 30], [3, 9]];
export function calendar(f: Frame, t: number, o: { marks?: number; span?: number } = {}): Scene {
  wallpaper(f, 0, H, ['mr0', 'mr1', 'mr2']);
  f.hline(0, W - 1, 244, 'wd3'); f.rect(0, 245, W, 25, 'wd1'); f.hline(0, W - 1, 245, 'wd2');
  const cells: Record<string, [number, number]> = {};
  MONTHS.forEach(([name, m, days], i) => {
    const x0 = 12 + i * 116, y0 = 46, w = 108, h = 176;
    paper(f, x0, y0, w, h, { tone: 4 });
    f.rect(x0, y0, w, 18, 'rd1'); f.hline(x0, x0 + w - 1, y0, 'rd2');
    bigC(f, x0 + w / 2, y0 + 6, name + ' 1888', 'pa5');
    pin(f, x0 + w / 2, y0 - 2);
    const dow = 'SMTWTFS';
    for (let d = 0; d < 7; d++) text(f, x0 + 6 + d * 14 + 2, y0 + 24, dow[d], d === 0 ? 'rd2' : 'ink1');
    const first = new Date(Date.UTC(1888, m, 1)).getUTCDay();
    for (let d = 1; d <= days; d++) {
      const c = (first + d - 1) % 7, r = Math.floor((first + d - 1) / 7);
      const cx = x0 + 6 + c * 14, cy = y0 + 38 + r * 22;
      const s = String(d);
      text(f, cx + (s.length === 1 ? 2 : 0), cy, s, c === 0 ? 'rd2' : 'ink1');
      cells[`${i}-${d}`] = [cx + 3, cy + 2];
    }
    for (let r = 0; r < 6; r++) f.hline(x0 + 4, x0 + w - 5, y0 + 34 + r * 22, 'pa3');
  });
  // the five dates ringed in red ink, then the span joining them
  const marks = o.marks ?? 1;
  const span = clamp01(o.span ?? 0);
  const pts = MARKED.map(([m, d]) => cells[`${m}-${d}`]);
  if (span > 0) {
    // a line through the five dates from first to last
    const [ax, ay] = pts[0], [bx, by] = pts[pts.length - 1];
    const n = Math.round(Math.hypot(bx - ax, by - ay));
    for (let i = 0; i < n * span; i++) {
      const s = i / n;
      const y = Math.round(ay + (by - ay) * s - Math.sin(s * Math.PI) * 30);
      f.set(Math.round(ax + (bx - ax) * s), y, 'rd2');
      f.set(Math.round(ax + (bx - ax) * s), y + 1, 'rd1');
    }
    if (span > 0.95) {
      const lab = '10 WEEKS';
      const lw = bigW(lab) + 8;
      f.rect(240 - lw / 2, 230, lw, 13, 'rd2'); bigC(f, 240, 233, lab, 'pa5');
    }
  }
  if (marks > 0)
    pts.forEach(([x, y]) => {
      for (let a = 0; a < 6.3; a += 0.12) {
        const px = Math.round(x + Math.cos(a) * 8), py = Math.round(y + Math.sin(a) * 6);
        f.set(px, py, 'rd2');
      }
    });
  return { lamps: [{ x: 240, y: 20, rx: 420, ry: 300, steps: 1, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- a common lodging house at night
function bed(f: Frame, x: number, y: number, o: { who?: number; blanket?: Col[] } = {}) {
  // x, y: top-left of the bed frame (64 x 22), seen side-on from the foot of the room
  const B = o.blanket ?? ['tw0', 'tw1', 'tw2'];
  // frame and legs
  f.rect(x, y + 10, 64, 6, 'wd2'); f.hline(x, x + 63, y + 10, 'wd3'); f.hline(x, x + 63, y + 15, 'wd0');
  f.rect(x + 1, y + 16, 3, 6, 'wd1'); f.rect(x + 60, y + 16, 3, 6, 'wd1');
  f.rect(x, y - 2, 4, 18, 'wd2'); f.vline(x, y - 2, y + 15, 'wd3'); f.hline(x, x + 3, y - 2, 'wd3');
  // straw mattress, then the blanket over a sleeper
  f.rect(x + 4, y + 6, 59, 4, 'pa2'); f.hline(x + 4, x + 62, y + 6, 'pa3');
  const who = o.who ?? 1;
  if (who) {
    // pillow and a head turned away (hair, a sliver of ear)
    f.rect(x + 5, y + 1, 10, 5, 'pa4'); f.hline(x + 5, x + 14, y + 1, 'pa5');
    const hair: Col = who === 2 ? 'hair2' : 'hair0';
    f.rect(x + 8, y - 2, 6, 5, hair); f.hline(x + 9, x + 12, y - 3, hair); f.set(x + 13, y + 1, 'skin1');
    // body under the blanket: a long low hump with folds
    for (let i = 14; i < 62; i++) {
      const hump = Math.round(3 + Math.sin(((i - 14) / 48) * Math.PI) * 3 + (i > 44 && i < 54 ? 1 : 0));
      for (let j = 0; j < hump + 4; j++) f.set(x + i, y + 9 - hump + j, j === 0 ? B[2] : (i % 9 === 0 && j > 1) ? B[0] : B[1]);
    }
  } else {
    for (let i = 5; i < 62; i++) for (let j = 0; j < 3; j++) f.set(x + i, y + 6 + j, j === 0 ? B[2] : B[1]);
  }
}
export function lodging(f: Frame, t: number, o: { deputy?: number } = {}): Scene {
  // whitewashed brick gone grey with smoke, a high barred window, floorboards
  for (let y = 0; y < 196; y++) for (let x = 0; x < W; x++) {
    const course = Math.floor(y / 4), bx = x + (course % 2) * 4;
    let k: Col = y % 4 === 3 || bx % 8 === 7 ? 'stn1' : 'stn2';
    if (hash(Math.floor(bx / 8), course, 84) < 0.03) k = 'stn3';
    if (y < 30) k = y % 4 === 3 || bx % 8 === 7 ? 'stn0' : 'stn1';
    f.set(x, y, k);
  }
  // the window, moonlight through bars
  f.rect(196, 40, 52, 40, 'stn0');
  f.rect(199, 43, 46, 34, 'sky3', true);
  for (let x = 199; x < 245; x += 6) f.vline(x, 43, 76, 'ir1');
  f.hline(199, 244, 59, 'ir1'); f.hline(194, 249, 80, 'stn3');
  for (let i = 0; i < 6; i++) f.set(212 + i, 48 + i, 'sky4', true);
  // rules board
  paper(f, 340, 46, 86, 52, { tone: 4 });
  bigC(f, 383, 52, 'RULES', 'ink0');
  hand(f, 348, 66, 70, 5, { seed: 4, gap: 5, k: 'ink2' });
  bigC(f, 383, 88 - 1, 'BEDS 4D', 'rd2');
  // a hanging oil lamp
  f.vline(120, 0, 34, 'ir1');
  f.rect(115, 35, 11, 3, 'ir2'); f.rect(116, 38, 9, 6, 'wm4', true); f.rect(118, 39, 5, 4, 'wm6', true); f.rect(115, 44, 11, 2, 'ir2');
  // floorboards
  for (let y = 196; y < H; y++) for (let x = 0; x < W; x++) {
    const row = Math.floor((y - 196) / 6);
    let k: Col = (y - 196) % 6 === 5 ? 'wd0' : 'wd2';
    if ((x + row * 23) % 57 === 0) k = 'wd0';
    if ((y - 196) % 6 === 0 && k !== 'wd0') k = 'wd3';
    f.set(x, y, k);
  }
  f.hline(0, W - 1, 196, 'wd0');
  // back row of beds against the wall, front row nearer
  for (let i = 0; i < 7; i++) bed(f, 6 + i * 68, 164, { who: i === 3 ? 0 : 1 + (i % 2) });
  for (let i = 0; i < 6; i++) bed(f, 30 + i * 74, 214, { who: i === 2 ? 2 : 1, blanket: i % 2 ? ['sh0', 'sh1', 'sh2'] : ['tw0', 'tw1', 'tw2'] });
  // the deputy at the door, lantern up, collecting for the night
  const lamps: Lamp[] = [{ x: 120, y: 42, rx: 260, ry: 200, steps: 2, soft: true }];
  if ((o.deputy ?? 0) > 0) {
    f.rect(436, 110, 40, 90, 'wd0'); f.rect(438, 112, 36, 86, 'ink0');
    const sp = MAN_STILL;
    draw(f, sp, 446, 200 - sp.h, { flip: true });
    f.vline(444, 168, 172, 'ir1');
    f.rect(441, 172, 5, 6, 'wm4', true); f.rect(442, 173, 3, 4, 'wm6', true);
    lamps.push({ x: 443, y: 175, rx: 70, ry: 60, steps: 2 });
  }
  return { lamps, veils: [glow(120, 41, 26, 0.5), glow(443, 175, 18, 0.4), glow(222, 60, 40, 0.18, 'halo2'), vignette(0.5)] };
}

// ---------------------------------------------------------------- the price of a bed: four pennies on a counter
function penny(f: Frame, cx: number, cy: number, r = 20, face = true) {
  for (let y = -r - 1; y <= r + 1; y++) for (let x = -r - 1; x <= r + 1; x++) {
    const d = Math.hypot(x, y);
    if (d > r + 0.5) continue;
    let k: Col = 'dg2';
    if (d > r - 1.5) k = x + y > 0 ? 'dg0' : 'dg3';                    // milled rim
    else if (d > r - 3.5) k = (Math.round(Math.atan2(y, x) * 14) % 2 === 0) ? 'dg3' : 'dg2'; // beading
    else if (x + y < -r * 0.9) k = 'dg3';                               // sheen top-left
    f.set(cx + x, cy + y, k);
  }
  if (!face) return;
  // the old queen's head in profile, raised in the metal
  // the old queen's head in profile, facing left, hair in a bun
  const HEAD = [
    '.....aaaaa.....',
    '...aabbbbbaa...',
    '..abbbbbbbbbaa.',
    '.abbbbbbbbbbbba',
    '.abbbbbbbbbbbba',
    'abbbbbbbbbbbbba',
    '.abbbbbbbbbbbba',
    'abbbbbbbbbbbba.',
    '.abbbbbbbbbbba.',
    '..abbbbbbbbbba.',
    '.abbbbbbbbbba..',
    '..abbbbbbbbba..',
    '....abbbbbba...',
    '....abbbbbbba..',
    '..aabbbbbbbbbaa',
    '.abbbbbbbbbbbbb',
  ];
  draw(f, spr(HEAD, { a: 'dg3', b: 'dg1' }), cx - 8, cy - 9);
}
export function pennies(f: Frame, t: number, o: { n?: number } = {}): Scene {
  desk(f, 0, H, 2);
  // a slate behind with the price chalked on it
  f.rect(300, 26, 150, 80, 'wd1'); f.rect(304, 30, 142, 72, 'stn0');
  bigC(f, 375, 44, 'A BED', 'wh1', { s: 2 });
  bigC(f, 375, 70, 'FOR THE NIGHT', 'wh0');
  const n = o.n ?? 0;
  const spots = [[96, 166], [160, 188], [222, 162], [286, 190]];
  for (let k = 0; k < 4; k++) {
    const u = clamp01(n - k);
    if (u <= 0) continue;
    const [x, y] = spots[k];
    const fall = Math.round((1 - ease(Math.min(1, u * 1.6))) * -120);
    const bounce = u > 0.62 && u < 0.85 ? -Math.round(Math.sin(((u - 0.62) / 0.23) * Math.PI) * 6) : 0;
    if (u > 0.5) for (let i = -22; i <= 22; i++) f.set(x + i + 4, y + 25, 'wd0');
    penny(f, x, y + fall + bounce, 24, k % 2 === 0);
  }
  // "4d" chalked large beside them, once all four are down
  if (n >= 3.9) bigC(f, 390, 162, '4D', 'pa5', { s: 4, shadow: 'wd0' });
  return { lamps: [{ x: 200, y: 60, rx: 380, ry: 260, steps: 1, soft: true }], veils: [vignette(0.45)] };
}

// ---------------------------------------------------------------- the river at night
export function river(f: Frame, t: number, o: { fog?: number } = {}): Scene {
  const fog = clamp01(o.fog ?? 0.2);
  for (let y = 0; y < 120; y++) for (let x = 0; x < W; x++) f.set(x, y, y < 40 ? 'sky1' : y < 80 ? 'sky2' : 'sky3');
  // the far bank: warehouses, cranes and a church
  const ware = [[0, 64, 76], [70, 80, 60], [150, 58, 72], [230, 74, 58], [300, 54, 70], [372, 70, 62], [440, 60, 70]];
  for (const [x0, top, w] of ware) {
    for (let y = top; y < 122; y++) for (let x = x0; x < x0 + w; x++) f.set(x, y, 'far1');
    for (let x = x0; x < x0 + w; x++) f.set(x, top, 'far2');
    // gable and a loading door with a hoist beam
    for (let j = 0; j < 8; j++) f.hline(x0 + Math.round(w / 2) - 8 + j, x0 + Math.round(w / 2) + 8 - j, top - 1 - j, 'far1');
    f.rect(x0 + Math.round(w / 2) - 3, top + 8, 6, 40, 'far0');
    f.hline(x0 + Math.round(w / 2) - 2, x0 + Math.round(w / 2) + 6, top + 6, 'far2');
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) if (hash(x0, r * 3 + c, 85) < 0.22) f.rect(x0 + 6 + c * Math.round(w / 3), top + 12 + r * 16, 3, 4, 'farWin', true);
  }
  // crane
  f.vline(210, 30, 120, 'far0'); f.vline(211, 30, 120, 'far0');
  for (let i = 0; i < 46; i++) f.set(211 + i, 32 + Math.round(i * 0.15), 'far0');
  f.vline(254, 39, 62, 'far0');
  // the water: bands of ripples, lamp and window reflections broken into dashes
  for (let y = 122; y < H; y++) for (let x = 0; x < W; x++) {
    const ph = Math.floor((x + Math.sin(y * 0.7 + t * 1.5) * 4 + y * 3) / 9);
    let k: Col = y < 160 ? 'sea1' : 'sea0';
    if ((y % 3 === 0) && hash(ph, y, 86) < 0.4) k = y < 160 ? 'sea2' : 'sea1';
    f.set(x, y, k);
  }
  for (const [x0, top, w] of ware) for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) if (hash(x0, r * 3 + c, 85) < 0.22) {
    const rx = x0 + 7 + c * Math.round(w / 3);
    for (let y = 124 + r * 4; y < 150 + r * 6; y += 2) if (hash(rx, y + Math.floor(t * 4), 87) < 0.6) f.hline(rx - 1, rx + 1 + (y % 4 === 0 ? 1 : 0), y, 'wm1', );
  }
  // a Thames barge moored, sail furled
  const bx = 70, by = 176;
  for (let i = 0; i < 110; i++) {
    const hgt = 14 - Math.round(Math.max(0, (Math.abs(i - 55) - 40) * 0.5));
    for (let j = 0; j < hgt; j++) f.set(bx + i, by + j - Math.round(Math.max(0, Math.abs(i - 55) - 45) * 0.3), j === 0 ? 'wd3' : j < 3 ? 'wd2' : 'wd1');
  }
  f.vline(bx + 46, by - 92, by, 'wd1'); f.vline(bx + 47, by - 92, by, 'wd2');
  for (let j = 0; j < 70; j++) f.hline(bx + 47, bx + 47 + Math.round(4 + j * 0.25), by - 86 + j, j % 6 === 0 ? 'sh0' : 'sh1');
  for (let i = 0; i < 46; i++) f.set(bx + 47 + i, by - 92 + Math.round(i * 1.9), 'ir2');
  f.rect(bx + 90, by - 6, 6, 6, 'wd1'); f.rect(bx + 91, by - 5, 4, 3, 'wm3', true);
  // the wharf edge in front: heavy timbers, a bollard and a lamp
  for (let y = 236; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y === 236 ? 'stn3' : y < 240 ? 'stn1' : (x % 24 === 0 || y % 8 === 0) ? 'wd0' : 'wd1');
  for (const px of [30, 140, 250, 360, 470]) f.rect(px, 228, 6, 9, 'wd2');
  f.rect(330, 222, 12, 14, 'ir1'); f.rect(328, 220, 16, 3, 'ir2'); f.hline(330, 341, 220, 'ir3');
  for (let i = 0; i < 40; i++) f.set(342 + i, 226 + Math.round(Math.sin((i / 40) * Math.PI) * 5), 'ir2');
  f.vline(420, 168, 235, 'ir1'); f.rect(416, 160, 9, 9, 'ir1'); f.rect(418, 162, 5, 5, 'wm4', true); f.set(420, 164, 'wm6', true);
  for (let y = 238; y < H; y += 2) f.hline(419, 421, y, 'wm2', );
  const lamps: Lamp[] = [{ x: 420, y: 165, rx: 100, ry: 90, steps: 3 }];
  const veils: Veil[] = [
    glow(420, 165, 26, 0.5),
    { col: 'fog', alpha: (x, y) => {
      // long low banks lying along the water, drifting slowly
      const bank = Math.exp(-(((y - 130 - Math.sin((x + t * 8) / 60) * 6) / 34) ** 2));
      const roll = 0.75 + 0.25 * Math.sin((x + t * 12) / 53);
      return steps((0.25 + bank * roll) * fog * 1.1, 4) * 0.9;
    } },
    vignette(0.45),
  ];
  return { lamps, veils };
}

// ---------------------------------------------------------------- the five women, remembered
export const FIVE = [
  { first: 'MARY ANN', last: 'NICHOLS', date: '31 AUG 1888' },
  { first: 'ANNIE', last: 'CHAPMAN', date: '8 SEP 1888' },
  { first: 'ELIZABETH', last: 'STRIDE', date: '30 SEP 1888' },
  { first: 'CATHERINE', last: 'EDDOWES', date: '30 SEP 1888' },
  { first: 'MARY JANE', last: 'KELLY', date: '9 NOV 1888' },
];
const POSY = spr([
  '.v.p.v.',
  'vpvvpvp',
  '.vpvpv.',
  '..ggg..',
  '...g...',
  '..rrr..',
], { v: 'cur2', p: 'pa5', g: 'gr3', r: 'rd2' });
export function memorial(f: Frame, t: number, o: { lit?: number; names?: number } = {}): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, (x % 32 === 0) ? 'ink0' : y % 64 === 63 ? 'ink0' : 'ink1');
  // a shelf along the bottom
  f.rect(0, 206, W, 64, 'wd1'); f.hline(0, W - 1, 206, 'wd3'); f.hline(0, W - 1, 207, 'wd2'); f.hline(0, W - 1, 214, 'wd0');
  const lamps: Lamp[] = [];
  const veils: Veil[] = [];
  const lit = o.lit ?? 0, N = o.names ?? 5;
  FIVE.forEach((p, k) => {
    if (k >= N) return;
    const cx = 48 + k * 96;
    const x0 = cx - 44, y0 = 56;
    // a card in a thin gilt frame
    f.rect(x0 - 3, y0 - 3, 94, 118, 'goldD'); f.hline(x0 - 3, x0 + 90, y0 - 3, 'gold'); f.vline(x0 - 3, y0 - 3, y0 + 114, 'gold');
    paper(f, x0, y0, 88, 112, { tone: 4, shadow: false });
    // a small cross of laurel at the top, then the name and the date
    f.hline(cx - 6, cx + 6, y0 + 12, 'gr2'); f.vline(cx, y0 + 7, y0 + 18, 'gr2');
    for (let i = 0; i < 5; i++) { f.set(cx - 8 + i, y0 + 16 - i, 'gr3'); f.set(cx + 8 - i, y0 + 16 - i, 'gr3'); }
    bigC(f, cx, y0 + 32, p.first, 'ink0');
    bigC(f, cx, y0 + 46, p.last, 'ink0');
    f.hline(cx - 18, cx + 18, y0 + 62, 'pa2');
    const dw = textW(p.date);
    text(f, Math.round(cx - dw / 2), y0 + 70, p.date, 'ink1');
    // candle and a posy below
    const u = clamp01(lit - k);
    lamps.push(...candle(f, cx - 10, 206, t, { lit: u > 0, r: 30 + u * 14, seed: k }).map((L) => ({ ...L, steps: 2, soft: true })));
    if (u > 0) veils.push(glow(cx - 10, 191, 16, 0.5 * u));
    draw(f, POSY, cx + 8, 200);
  });
  veils.push(vignette(0.5));
  return { lamps, veils };
}

// ---------------------------------------------------------------- nowhere to sleep: a doorstep at night
const SITTER = spr([
  '....oooo.........',
  '...oWWWWo........',
  '..oWWWWWWo.......',
  '..oWWWWWsso......',
  '.oWWWWWWsSo......',
  '.oWWWWWWWoo......',
  '.oWWwwwwwWo......',
  'oWwwwwwwwwWoo....',
  'oWwwwwwwwwwwWo...',
  'oWwwwwwwwwhhwo...',
  'oWwwwwwwwkkkkKo..',
  'oWwwwwwkkkkkkkKo.',
  'okkkkkkkkkkkkkKo.',
  'okkkkkkkkkkkkkKKo',
  'okkkkkkkkkkkkkkKo',
  '.oooooooookkkkKKo',
  '.........okkkkKo.',
  '.........okkkkKo.',
  '.........okkkkKo.',
  '.........okkkkKo.',
  '........obbbbbo..',
  '........ooooooo..',
], { o: 'out', W: 'sh1', w: 'sh0', s: 'skin1', S: 'skin0', h: 'skin1', k: 'mr1', K: 'mr2', b: 'ir1' });
export function doorstep(f: Frame, t: number): Scene {
  const sc = whitechapel(f, t, 0);
  // she sits on the step of the lodging house, shawl drawn round
  draw(f, SITTER, 150, 206 - SITTER.h + 2);
  // a little rain
  for (let i = 0; i < 90; i++) {
    const x = Math.floor(hash(i, 1, 88) * W), y0 = (hash(i, 2, 88) * H + t * 160) % H;
    f.set(x - Math.round(y0 * 0.1), Math.round(y0), 'sky4'); f.set(x - Math.round(y0 * 0.1), Math.round(y0) + 1, 'sky3');
  }
  return sc;
}

// Shared pieces for the hand-placed sets: desks, paper, writing, candles, pins, string, stamps, walls.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { text, textW } from './sprites';
import { big, bigW } from './font';

export type Scene = { lamps: Lamp[]; veils: Veil[] };
export const clamp01 = (u: number) => Math.max(0, Math.min(1, u));
export const ease = (u: number) => { u = clamp01(u); return u * u * (3 - 2 * u); };
export const ramp = (T: number, t0: number, d: number) => clamp01((T - t0) / d);

// ---------------------------------------------------------------- surfaces
const WD: Col[] = ['wd0', 'wd1', 'wd2', 'wd3', 'wd4'];
// a wooden desk top: long planks, a dark joint between them, a few grain strokes per plank
export function desk(f: Frame, y0 = 0, y1 = H, base = 1) {
  const plank = 26;
  for (let y = y0; y < y1; y++) {
    const p = Math.floor(y / plank), j = y % plank;
    for (let x = 0; x < W; x++) {
      let b = base + (hash(p, 1, 61) < 0.35 ? -1 : 0);
      if (j === plank - 1) { f.set(x, y, 'wd0'); continue; }
      if (j === 0) b += 1;
      // grain: long thin runs, offset per plank
      const g = Math.floor((x + p * 37) / 3);
      if ((j === 6 || j === 15 || j === 21) && hash(g, p * 7 + j, 62) < 0.55) b -= 1;
      if (j === 10 && hash(g, p, 63) < 0.25) b += 1;
      f.set(x, y, WD[Math.max(0, Math.min(4, b))]);
    }
  }
}
// wallpaper: a damask-like repeating motif drawn by hand, in two tones
const DAMASK = [
  '....a....',
  '...aba...',
  '..ab.ba..',
  '.ab...ba.',
  'ab..a..ba',
  '.ab...ba.',
  '..ab.ba..',
  '...aba...',
  '....a....',
];
export function wallpaper(f: Frame, y0 = 0, y1 = H, ks: [Col, Col, Col] = ['grn0', 'grn1', 'grn2']) {
  for (let y = y0; y < y1; y++)
    for (let x = 0; x < W; x++) {
      const cx = (x + (Math.floor(y / 14) % 2) * 8) % 16, cy = y % 14;
      let k = ks[0];
      if (cx < 9 && cy < 9) {
        const ch = DAMASK[cy][cx];
        if (ch === 'a') k = ks[1];
        if (ch === 'b') k = ks[2];
      }
      if (x % 16 === 15 && y % 2 === 0) k = ks[1];
      f.set(x, y, k);
    }
}
// skirting / dado rail
export function dado(f: Frame, y: number) {
  f.hline(0, W - 1, y, 'wd3'); f.hline(0, W - 1, y + 1, 'wd2'); f.hline(0, W - 1, y + 2, 'wd0');
}
// cork board
export function cork(f: Frame) {
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const h = hash(x, y, 71);
      f.set(x, y, h < 0.18 ? 'dg1' : h > 0.9 ? 'dg3' : 'dg2');
    }
  // frame
  for (let i = 0; i < 6; i++) {
    const k: Col = i === 0 ? 'wd0' : i < 3 ? 'wd3' : i === 5 ? 'wd0' : 'wd2';
    f.hline(i, W - 1 - i, i, k); f.hline(i, W - 1 - i, H - 1 - i, k); f.vline(i, i, H - 1 - i, k); f.vline(W - 1 - i, i, H - 1 - i, k);
  }
}

// ---------------------------------------------------------------- paper
const PA: Col[] = ['pa0', 'pa1', 'pa2', 'pa3', 'pa4', 'pa5'];
// a sheet with a shadow under it; tone 0..5 picks how pale it is
export function paper(f: Frame, x: number, y: number, w: number, h: number, o: { tone?: number; shadow?: boolean; fold?: boolean; torn?: boolean; seed?: number } = {}) {
  const t = o.tone ?? 4;
  x = Math.round(x); y = Math.round(y);
  if (o.shadow !== false) { f.rect(x + 2, y + 2, w, h, 'out'); }
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      if (o.torn && j === h - 1 && hash(i, o.seed ?? 0, 72) < 0.4) continue;
      let k = PA[t];
      if (j === 0 || i === 0) k = PA[Math.min(5, t + 1)];
      if (j === h - 1 || i === w - 1) k = PA[Math.max(0, t - 1)];
      if (o.fold && (j === Math.floor(h / 3) || j === Math.floor((2 * h) / 3))) k = PA[Math.max(0, t - 1)];
      f.set(x + i, y + j, k);
    }
}
// lines of handwriting: short wavy dashes of ink, not letters, so nothing is legible that shouldn't be
export function hand(f: Frame, x: number, y: number, w: number, lines: number, o: { k?: Col; gap?: number; seed?: number; upto?: number } = {}) {
  const k = o.k ?? 'ink1', gap = o.gap ?? 5, seed = o.seed ?? 0;
  const total = lines * w;
  const shown = Math.round((o.upto ?? 1) * total);
  let n = 0;
  for (let r = 0; r < lines; r++) {
    const len = r === lines - 1 ? Math.round(w * (0.4 + hash(r, seed, 73) * 0.3)) : w - Math.floor(hash(r, seed, 74) * 6);
    let i = 0;
    while (i < len) {
      const word = 3 + Math.floor(hash(i, r + seed * 31, 75) * 7);
      for (let q = 0; q < word && i + q < len; q++) {
        if (n++ > shown) return;
        const yy = y + r * gap + ((i + q) % 4 === 1 ? -1 : 0) + (hash(i + q, r, seed) < 0.15 ? 1 : 0);
        f.set(x + i + q, yy, k);
        if (hash(i + q, r, seed + 9) < 0.18) f.set(x + i + q, yy - 1, k);
      }
      i += word + 2;
    }
  }
}
// printed text in columns: dense grey dashes
export function print(f: Frame, x: number, y: number, w: number, lines: number, o: { k?: Col; seed?: number; gap?: number } = {}) {
  const k = o.k ?? 'stn3', gap = o.gap ?? 2;
  for (let r = 0; r < lines; r++) {
    let i = 0;
    while (i < w) {
      const word = 2 + Math.floor(hash(i, r, (o.seed ?? 0) + 76) * 5);
      for (let q = 0; q < word && i + q < w; q++) f.set(x + i + q, y + r * gap, k);
      i += word + 1;
    }
  }
}

// ---------------------------------------------------------------- objects
// a candle in a brass stick; returns the lamp to add
const CANDLE = spr([
  '..ccc..',
  '..cCc..',
  '..cCc..',
  '..cCc..',
  '..cCc..',
  '..cCc..',
  '..cCc..',
  '.ggggg.',
  'gGGGGGg',
  '..gGg..',
  '..gGg..',
  '.ggGgg.',
  'gGGGGGg',
], { c: 'creamD', C: 'cream', g: 'goldD', G: 'gold' });
const FLAME = [
  spr(['.y.', 'yYy', 'yZy', '.Y.'], { y: 'wm3', Y: 'wm5', Z: 'wm6' }, 'yYZ'),
  spr(['..y', '.yY', 'yZy', '.Y.'], { y: 'wm3', Y: 'wm5', Z: 'wm6' }, 'yYZ'),
  spr(['.y.', '.Yy', 'yZy', '.Y.'], { y: 'wm3', Y: 'wm5', Z: 'wm6' }, 'yYZ'),
];
export function candle(f: Frame, x: number, y: number, t: number, o: { r?: number; lit?: boolean; seed?: number } = {}): Lamp[] {
  // x, y: the foot of the stick
  draw(f, CANDLE, x - 3, y - CANDLE.h);
  if (o.lit === false) { f.set(x, y - CANDLE.h - 1, 'ink0'); return []; }
  const fr = FLAME[Math.floor(t * 9 + (o.seed ?? 0)) % 3];
  draw(f, fr, x - 1, y - CANDLE.h - 4);
  const r = (o.r ?? 70) + (hash(Math.floor(t * 8), o.seed ?? 0, 77) < 0.2 ? -3 : 0);
  return [{ x, y: y - CANDLE.h - 2, rx: r, ry: r * 0.85, steps: 3 }];
}
export const glow = (x: number, y: number, r: number, a = 0.5, col: Col = 'fogW'): Veil => ({
  col, alpha: (X, Y) => steps(1 - Math.hypot(X - x, Y - y) / r, 4) * a,
});
// map / board pin with a round head
export function pin(f: Frame, x: number, y: number, k: 'rd' | 'sea' = 'rd') {
  const c: Col[] = k === 'rd' ? ['rd1', 'rd2', 'rd3'] : ['sea2', 'sea3', 'sea4'];
  f.set(x + 1, y + 3, 'out'); f.set(x + 2, y + 3, 'out');
  f.rect(x - 1, y - 1, 3, 3, c[1]); f.set(x - 1, y - 1, c[2]); f.hline(x - 1, x + 1, y + 1, c[0]); f.set(x + 1, y, c[0]);
}
// red string between two points, drawn up to fraction u
export function string(f: Frame, x0: number, y0: number, x1: number, y1: number, u = 1) {
  const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
  for (let i = 0; i <= n * clamp01(u); i++) {
    const s = i / n;
    const sag = Math.sin(s * Math.PI) * Math.min(10, n * 0.06);
    f.set(Math.round(x0 + (x1 - x0) * s), Math.round(y0 + (y1 - y0) * s + sag), 'rd2');
  }
}
// a rubber stamp mark, drawn crooked and slightly broken; s = 0..1 slams it down (scale from big to 1)
export function stamp(f: Frame, cx: number, cy: number, word: string, u: number, k: Col = 'rd2') {
  if (u <= 0) return;
  const s = 2;
  const w = bigW(word, s) + 10, h = 7 * s + 10;
  const x0 = Math.round(cx - w / 2), y0 = Math.round(cy - h / 2);
  const ow = 2;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const edge = i < ow || j < ow || i >= w - ow || j >= h - ow;
    if (edge && hash(i, j, 78) > 0.12) f.set(x0 + i, y0 + j + Math.round((i - w / 2) * -0.06), k);
  }
  const tmp = new Frame();
  big(tmp, 0, 0, word, k, { s });
  for (let j = 0; j < 7 * s; j++) for (let i = 0; i < bigW(word, s); i++) {
    if (!tmp.c[j * W + i] || hash(i, j, 79) < 0.1) continue;
    f.set(x0 + 5 + i, y0 + 5 + j + Math.round((5 + i - w / 2) * -0.06), k);
  }
}
// an envelope seen from the back or front
export function envelope(f: Frame, x: number, y: number, w: number, h: number, o: { addr?: boolean; stampK?: Col } = {}) {
  paper(f, x, y, w, h, { tone: 4 });
  if (o.addr) { hand(f, x + Math.round(w * 0.25), y + Math.round(h * 0.45), Math.round(w * 0.55), 3, { seed: 5 }); }
  // postage stamp and postmark
  f.rect(x + w - 11, y + 3, 8, 9, o.stampK ?? 'rd2'); f.rect(x + w - 10, y + 4, 6, 7, 'rd1');
  for (let a = 0; a < 6.28; a += 0.4) f.set(Math.round(x + w - 15 + Math.cos(a) * 5), Math.round(y + 8 + Math.sin(a) * 5), 'ink2');
}
// a lit oil lamp on a desk (green shade)
export function deskLamp(f: Frame, x: number, y: number): Lamp[] {
  const L = spr([
    '....ggggg....',
    '...gGGGGGg...',
    '..gGGGGGGGg..',
    '.gGGGGGGGGGg.',
    'gggggggggggggg',
    '....yYYYy....',
    '.....yYy.....',
    '......b......',
    '......b......',
    '......b......',
    '.....bBb.....',
    '....bBBBb....',
    '..bbbbbbbbb..',
  ], { g: 'grn1', G: 'grn3', y: 'wm4', Y: 'wm6', b: 'goldD', B: 'gold' }, 'yY');
  draw(f, L, x - 6, y - L.h);
  return [{ x, y: y - 7, rx: 170, ry: 140, steps: 3 }];
}
// a darkening at the edges of the frame, in two flat steps
export const vignette = (a = 0.5): Veil => ({
  col: 'out', alpha: (x, y) => {
    const d = Math.hypot((x - W / 2) / (W * 0.62), (y - H / 2) / (H * 0.66));
    return steps((d - 0.9) / 0.3, 2) * a * 0.8;
  },
});
export { text, textW, big, bigW };

// Props for the explainer shots: a desk seen from above, paper, handwriting, envelopes, a parcel, coins, newspapers,
// a cork board with cards and string. All drawn on the ramps, lit by whatever lamp the shot adds.
import { H, Px, R, Ramp, W, hash, signS, signSW, sign, signW, vnoise } from './engine';

export const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
export const clamp01 = (u: number) => (u < 0 ? 0 : u > 1 ? 1 : u);
export const ramp = (t: number, t0: number, d: number) => clamp01((t - t0) / d);

// wooden desk seen from above, planks running across, an oil lamp off the top-left corner
export function desk(p: Px, t: number, o: { lamp?: [number, number]; k?: number } = {}) {
  p.d = 1;
  for (let y = 0; y < H; y++) {
    const plank = Math.floor(y / 46);
    for (let x = 0; x < W; x++) {
      const g = (vnoise(x * 0.025 + plank * 9, y * 0.45, 3) > 0.7 ? -0.7 : 0) + (hash(0, y, plank) - 0.5) * 0.5 + (hash(x >> 3, y, plank) < 0.03 ? -0.6 : 0);
      const seam = y % 46 === 0 ? -1.6 : y % 46 === 45 ? 0.5 : 0;
      p.set(x, y, R.wood, 2.2 + g + seam);
    }
  }
  const [lx, ly] = o.lamp ?? [70, 30];
  const fl = Math.sin(t * 9) * 0.08 + Math.sin(t * 23) * 0.05;
  p.addLight({ x: lx, y: ly, r: 560, k: (o.k ?? 3.6) + fl, d0: -1, d1: 2 });
}

// a sheet of paper with a soft drop shadow, a fold line and darker edges
export function paper(p: Px, x: number, y: number, w: number, h: number, o: { l?: number; fold?: boolean; r?: Ramp; seed?: number } = {}) {
  x = Math.round(x); y = Math.round(y);
  const r = o.r ?? R.paper, base = o.l ?? 5;
  p.d = 0.5;
  p.rect(x + 3, y + 4, w, h, R.wool, 0.4);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const edge = i < 2 || j < 2 || i >= w - 2 || j >= h - 2 ? -0.7 : 0;
      const spot = hash(x + i, y + j, o.seed ?? 1) < 0.03 ? -0.5 : 0;
      const fold = o.fold && Math.abs(j - (h >> 1)) < 1 ? -0.6 : 0;
      p.set(x + i, y + j, r, base + edge + spot + fold);
    }
}

// handwriting: rows of joined loops, revealed left to right by `u` (0..1 over the whole page)
export function scribble(p: Px, x: number, y: number, w: number, rows: number, o: { r?: Ramp; l?: number; gap?: number; seed?: number; u?: number; amp?: number; th?: number } = {}) {
  const r = o.r ?? R.ink, l = o.l ?? 1, gap = o.gap ?? 11, seed = o.seed ?? 5, amp = o.amp ?? 2.6;
  const total = rows * w;
  let drawn = 0;
  const limit = (o.u ?? 1) * total;
  for (let row = 0; row < rows; row++) {
    const ww = row === rows - 1 ? Math.round(w * (0.45 + hash(row, 0, seed) * 0.3)) : w - Math.round(hash(row, 1, seed) * 12);
    let px = x, py = y + row * gap;
    for (let i = 0; i < ww; i++, drawn++) {
      if (drawn > limit) return;
      const word = Math.floor((i + hash(row, 2, seed) * 20) / 18);
      const inGap = (i + Math.floor(hash(row, word, seed) * 5)) % 18 > 15;
      const yy = y + row * gap - Math.round(Math.abs(Math.sin(i * 0.9 + word * 1.7)) * amp * (0.6 + hash(word, row, seed) * 0.6))
        + (hash(i >> 2, row, seed + word) < 0.12 ? -2 : 0);
      if (!inGap) {
        p.line(px, py, x + i, yy, r, l, o.th ?? 1);
      }
      px = x + i; py = yy;
    }
  }
}

// block of printed lines (newspaper columns, typed memos)
export function print(p: Px, x: number, y: number, w: number, rows: number, o: { gap?: number; l?: number; seed?: number; r?: Ramp } = {}) {
  const gap = o.gap ?? 3;
  for (let j = 0; j < rows; j++) {
    const ww = j % 7 === 6 ? Math.round(w * 0.5) : w;
    for (let i = 0; i < ww; i++) if (hash(x + i, j, o.seed ?? 2) > 0.22 && (i + j * 3) % 9 !== 0) p.set(x + i, y + j * gap, o.r ?? R.ink, o.l ?? 2);
  }
}

export function envelope(p: Px, x: number, y: number, w = 120, h = 74, o: { addr?: string[]; stamp?: boolean; open?: boolean } = {}) {
  paper(p, x, y, w, h, { l: 5.3, seed: 7 });
  // flap seams
  p.line(x + 2, y + 2, x + (w >> 1), y + Math.round(h * 0.55), R.paper, 3.8);
  p.line(x + w - 3, y + 2, x + (w >> 1), y + Math.round(h * 0.55), R.paper, 3.8);
  if (o.stamp !== false) {
    p.rect(x + w - 22, y + 7, 14, 17, R.red, 3.4);
    p.rect(x + w - 20, y + 9, 10, 13, R.red, 4.6);
    for (let i = 0; i < 3; i++) p.line(x + w - 40, y + 10 + i * 4, x + w - 24, y + 10 + i * 4, R.ink, 2.4); // postmark lines
  }
  (o.addr ?? ['CENTRAL NEWS', 'LONDON']).forEach((s, i) => sign(p, x + 16, y + h - 26 + i * 8, s, R.ink, 1.2));
}

// brown-paper parcel tied with string, always closed
export function parcel(p: Px, x: number, y: number, w = 70, h = 56) {
  p.d = 0.5;
  p.rect(x + 4, y + 5, w, h, R.wool, 0.3);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++)
    p.set(x + i, y + j, R.wood, 5.2 + (i < 2 || j < 2 ? 0.8 : 0) + (i >= w - 3 || j >= h - 3 ? -0.9 : 0) + (hash(x + i, y + j, 4) < 0.05 ? -0.5 : 0));
  // string
  for (let j = 0; j < h; j++) { p.set(x + (w >> 1), y + j, R.paper, 6); p.set(x + (w >> 1) + 1, y + j, R.paper, 4.6); }
  for (let i = 0; i < w; i++) { p.set(x + i, y + (h >> 1), R.paper, 6); p.set(x + i, y + (h >> 1) + 1, R.paper, 4.6); }
  // knot
  p.rect(x + (w >> 1) - 2, y + (h >> 1) - 2, 5, 5, R.paper, 5.4);
  p.line(x + (w >> 1) + 2, y + (h >> 1) + 2, x + (w >> 1) + 8, y + (h >> 1) + 9, R.paper, 5);
  p.line(x + (w >> 1) - 2, y + (h >> 1) + 2, x + (w >> 1) - 7, y + (h >> 1) + 10, R.paper, 5);
  sign(p, x + 6, y + 6, 'MR LUSK', R.ink, 1.4);
}

// a big old penny, seen from above
export function penny(p: Px, cx: number, cy: number, rad = 16) {
  p.d = 0.4;
  p.disc(cx + 2, cy + 3, rad, R.wool, 0.4);
  for (let y = -rad; y <= rad; y++)
    for (let x = -rad; x <= rad; x++) {
      const d = Math.hypot(x, y);
      if (d > rad + 0.4) continue;
      const rim = d > rad - 2.2;
      const sh = (-x - y) / rad; // lit from the top-left
      p.set(cx + x, cy + y, R.glow, rim ? 2.6 + sh * 0.9 : 1.6 + sh * 0.7 + (hash(cx + x, cy + y, 9) < 0.1 ? 0.5 : 0));
    }
  // Britannia, very roughly: seated figure and a shield
  p.disc(cx - 1, cy - 5, 2.5, R.glow, 2.8);
  p.rect(cx - 4, cy - 2, 6, 8, R.glow, 2.6);
  p.disc(cx + 4, cy + 3, 3, R.glow, 3);
  p.line(cx + 2, cy - 10, cx + 2, cy + 6, R.glow, 3);
}

// newspaper front page
export function newspaper(p: Px, x: number, y: number, w: number, h: number, head: string, o: { mast?: string; seed?: number } = {}) {
  paper(p, x, y, w, h, { l: 5.4, r: R.chalk, seed: o.seed ?? 3 });
  const mast = o.mast ?? 'THE ILLUSTRATED NEWS';
  sign(p, x + Math.round((w - signW(mast)) / 2), y + 6, mast, R.ink, 0.6);
  p.rect(x + 6, y + 14, w - 12, 1, R.ink, 1);
  const k = signSW(head, 2) <= w - 14 ? 2 : 1;
  signS(p, x + Math.round((w - signSW(head, k)) / 2), y + 19, head, R.ink, 0.4, k);
  const top = y + 22 + 5 * k + 4;
  const cols = Math.max(2, Math.floor((w - 12) / 34));
  const cw = Math.floor((w - 12 - (cols - 1) * 4) / cols);
  for (let c = 0; c < cols; c++) print(p, x + 6 + c * (cw + 4), top, cw, Math.floor((y + h - 6 - top) / 3), { seed: c + (o.seed ?? 0), l: 1.6 });
  // an engraving in the middle column
  if (h > 90) {
    const ix = x + 6 + (cols > 2 ? cw + 4 : 0), iy = top + 6;
    p.rect(ix, iy, cw, 30, R.chalk, 2.2);
    for (let j = 0; j < 30; j += 2) for (let i = 0; i < cw; i++) if ((i + j) % 3 === 0) p.set(ix + i, iy + j, R.ink, 2);
  }
}

// red ring drawn around something, u = how much of it is drawn
export function ring(p: Px, cx: number, cy: number, rx: number, ry: number, u: number, l = 4.6, th = 2) {
  const n = Math.round(u * 120);
  for (let i = 0; i < n; i++) {
    const a = -2.4 + (i / 120) * Math.PI * 2.15;
    const wob = 1 + Math.sin(i * 0.4) * 0.04;
    p.rect(Math.round(cx + Math.cos(a) * rx * wob), Math.round(cy + Math.sin(a) * ry * wob), th, th, R.red, l);
  }
}

// a red X struck through something, u = how far it has been drawn
export function cross(p: Px, cx: number, cy: number, s: number, u: number) {
  const a = clamp01(u * 2), b = clamp01(u * 2 - 1);
  if (a > 0) p.line(cx - s, cy - s, cx - s + 2 * s * a, cy - s + 2 * s * a, R.red, 5, 4);
  if (b > 0) p.line(cx + s, cy - s, cx + s - 2 * s * b, cy - s + 2 * s * b, R.red, 5, 4);
}

// cork board filling the frame
export function cork(p: Px, x0 = 0, y0 = 0, w = W, h = H) {
  p.d = 1;
  for (let y = y0; y < y0 + h; y++)
    for (let x = x0; x < x0 + w; x++) {
      const n = hash(x, y, 21);
      p.set(x, y, R.wood, 3.2 + (n < 0.14 ? -0.8 : n > 0.92 ? 0.7 : 0));
    }
  // frame
  for (let x = x0; x < x0 + w; x++) for (let j = 0; j < 8; j++) { p.set(x, y0 + j, R.wood, 1.5 + (j === 0 ? 1 : 0)); p.set(x, y0 + h - 1 - j, R.wood, 1.2); }
  for (let y = y0; y < y0 + h; y++) for (let i = 0; i < 8; i++) { p.set(x0 + i, y, R.wood, 1.5); p.set(x0 + w - 1 - i, y, R.wood, 1.2); }
}

export function pin(p: Px, x: number, y: number, r: Ramp = R.red) {
  p.d = 0.2;
  p.set(x + 1, y + 2, R.wool, 0.5); p.set(x + 2, y + 2, R.wool, 0.5);
  p.rect(x - 1, y - 1, 3, 3, r, 4); p.set(x - 1, y - 1, r, 6);
}

// index card pinned to the board; draws its own icon via `icon`
export function card(p: Px, x: number, y: number, w: number, h: number, label: string, icon?: (cx: number, cy: number) => void, o: { l?: number; k?: number } = {}) {
  paper(p, x, y, w, h, { l: o.l ?? 5.6, r: R.paper, seed: x + y });
  const k = o.k ?? (signSW(label, 2) <= w - 6 ? 2 : 1);
  if (label) signS(p, x + Math.round((w - signSW(label, k)) / 2), y + h - 6 - 5 * k, label, R.ink, 0.8, k);
  if (icon) icon(x + (w >> 1), y + Math.round((h - 5 * k - 8) / 2));
  pin(p, x + (w >> 1), y + 3);
}

// a sagging red string between two points
export function string(p: Px, x0: number, y0: number, x1: number, y1: number, u = 1) {
  const n = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0)));
  let px = x0, py = y0;
  for (let i = 1; i <= Math.round(n * u); i++) {
    const s = i / n;
    const x = x0 + (x1 - x0) * s, y = y0 + (y1 - y0) * s + Math.sin(s * Math.PI) * n * 0.06;
    p.d = 0.1;
    p.line(px, py, x, y, R.red, 4.4);
    px = x; py = y;
  }
}

// a faceless head-and-shoulders silhouette with a question mark
export function unknownHead(p: Px, cx: number, cy: number, s = 1, ramp: Ramp = R.ink, l = 1) {
  p.disc(cx, cy - 8 * s, 7 * s, ramp, l);
  p.poly([[cx - 14 * s, cy + 12 * s], [cx - 10 * s, cy + 1 * s], [cx + 10 * s, cy + 1 * s], [cx + 14 * s, cy + 12 * s]], ramp, l);
}

// a rubber stamp mark (DISPUTED etc), slammed in when u goes 0 -> 1
export function stamp(p: Px, cx: number, cy: number, text: string, u: number, k = 3) {
  if (u <= 0) return;
  const kk = u < 1 ? k + Math.round((1 - u) * 3) : k;
  const w = signSW(text, kk) + 12, h = 5 * kk + 12;
  const x = Math.round(cx - w / 2), y = Math.round(cy - h / 2);
  p.d = 0;
  for (let i = 0; i < w; i++) for (let j = 0; j < 2; j++) { if (hash(i, j, 3) > 0.15) { p.set(x + i, y + j, R.red, 4.4); p.set(x + i, y + h - 1 - j, R.red, 4.4); } }
  for (let j = 0; j < h; j++) for (let i = 0; i < 2; i++) { if (hash(i, j, 4) > 0.15) { p.set(x + i, y + j, R.red, 4.4); p.set(x + w - 1 - i, y + j, R.red, 4.4); } }
  signS(p, x + 6, y + 6, text, R.red, 4.4, kk);
  // worn ink: knock out a few pixels
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (hash(x + i, y + j, 77) < 0.12) { const q = p.get(x + i, y + j); if (q >= 0 && p.ramp[q] === R.red) p.lvl[q] -= 1.2; }
}

// a hand in a dark sleeve coming in from the lower right, holding a pen whose nib is at (nx, ny)
export function penHand(p: Px, nx: number, ny: number) {
  p.d = 0;
  // sleeve: a shaded tube running off the bottom-right corner
  const ax = nx + 30, ay = ny + 4, bx = nx + 150, by = ny + 120;
  const len = Math.hypot(bx - ax, by - ay), ux = (bx - ax) / len, uy = (by - ay) / len;
  for (let s = 0; s <= len; s += 0.5)
    for (let k = -13; k <= 13; k++) {
      const x = ax + ux * s - uy * k, y = ay + uy * s + ux * k;
      p.set(Math.round(x), Math.round(y), R.wool, 3 - (k > 6 ? 1.2 : 0) + (k < -8 ? 0.8 : 0) + (Math.abs(k) > 12 ? -1.5 : 0));
    }
  // cuff
  for (let k = -12; k <= 12; k++) for (let s = 0; s < 4; s++) p.set(Math.round(ax + ux * s - uy * k), Math.round(ay + uy * s + ux * k), R.chalk, 4.4 - (k > 6 ? 1 : 0));
  // hand
  p.disc(nx + 20, ny - 2, 8, R.skin, 4.4);
  p.disc(nx + 14, ny - 6, 4, R.skin, 4.8);
  p.rect(nx + 8, ny - 3, 7, 3, R.skin, 4.2);
  p.disc(nx + 24, ny + 2, 6, R.skin, 3.6);
  // pen held between the fingers
  p.line(nx, ny, nx + 22, ny - 18, R.ink, 1, 2);
  p.set(nx, ny, R.glow, 5);
}

// candle with a flame and its light
export function candle(p: Px, cx: number, base: number, t: number, o: { h?: number; lit?: number; k?: number; r?: number } = {}) {
  const h = o.h ?? 26, lit = o.lit ?? 1;
  p.d = 0.3;
  p.rect(cx - 4, base - h, 9, h, R.paper, 5.6); p.rect(cx + 3, base - h, 2, h, R.paper, 4.4);
  p.rect(cx - 5, base - 2, 11, 2, R.iron, 3);
  p.set(cx, base - h - 1, R.ink, 1); p.set(cx, base - h - 2, R.ink, 1);
  if (lit <= 0) return;
  const fl = Math.sin(t * 11 + cx) * 0.6 + Math.sin(t * 27 + cx * 3) * 0.4;
  p.em = true;
  const fh = Math.round(7 * lit);
  for (let j = 0; j < fh; j++) {
    const half = j < 2 ? 1 : j < fh - 2 ? 2 : 1;
    for (let i = -half; i < half; i++) p.set(cx + i + 1 + (j > fh - 3 ? Math.round(fl * 0.6) : 0), base - h - 2 - j, R.glow, 8 - j * 0.45 - Math.abs(i) * 0.6);
  }
  p.em = false;
  p.addLight({ x: cx, y: base - h - 5, r: o.r ?? 150, k: (o.k ?? 3.2) * lit + fl * 0.15, d0: -1, d1: 2, halo: 14 * lit });
}

// striped wallpaper filling the frame (a room at night)
export function wallpaper(p: Px, base = 2.2, ramp: Ramp = R.brick2) {
  p.d = 0.6;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, ramp, base + (x % 16 < 2 ? -0.45 : 0));
}

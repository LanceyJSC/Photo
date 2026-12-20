// Chunky pixel engine for the D-Day film, matched to the reference look: a small canvas (320x180, each art pixel is
// 12x12 at 4K), every object outlined in dark brown, flat cel shading in a few tones per material (light band on the
// lit side, shadow band on the far side), bright warm colours, small white glints. No dithering, no noise texture.
export const PW = 320, PH = 180;
export type C = number;
export const hex = (s: string): C => parseInt(s.replace('#', ''), 16);
export const P = (a: string[]) => a.map(hex);
export const rgb = (r: number, g: number, b: number): C => (Math.max(0, Math.min(255, Math.round(r))) << 16) | (Math.max(0, Math.min(255, Math.round(g))) << 8) | Math.max(0, Math.min(255, Math.round(b)));
export const mix = (a: C, b: C, u: number): C => rgb(((a >> 16) & 255) + (((b >> 16) & 255) - ((a >> 16) & 255)) * u, ((a >> 8) & 255) + (((b >> 8) & 255) - ((a >> 8) & 255)) * u, (a & 255) + ((b & 255) - (a & 255)) * u);
export const clamp01 = (u: number) => (u < 0 ? 0 : u > 1 ? 1 : u);
export const hash = (x: number, y: number, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
export const OUT = hex('#26140f'); // the outline colour used everywhere

export class PImg {
  px = new Uint32Array(PW * PH);
  set(x: number, y: number, c: C) { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= PW || y >= PH) return; this.px[y * PW + x] = c; }
  get(x: number, y: number): C { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= PW || y >= PH) return 0; return this.px[y * PW + x]; }
  blend(x: number, y: number, c: C, a: number) { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= PW || y >= PH || a <= 0) return; const i = y * PW + x; this.px[i] = mix(this.px[i], c, Math.min(1, a)); }
  rect(x: number, y: number, w: number, h: number, c: C) { for (let j = Math.round(y); j < Math.round(y + h); j++) for (let i = Math.round(x); i < Math.round(x + w); i++) this.set(i, j, c); }
  hline(x0: number, x1: number, y: number, c: C) { for (let x = Math.round(x0); x <= Math.round(x1); x++) this.set(x, y, c); }
  vline(x: number, y0: number, y1: number, c: C) { for (let y = Math.round(y0); y <= Math.round(y1); y++) this.set(x, y, c); }
  line(x0: number, y0: number, x1: number, y1: number, c: C) {
    const n = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let i = 0; i <= n; i++) this.set(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, c);
  }
  // warm light in a few hard-edged rings
  glow(cx: number, cy: number, r: number, c: C, a: number, rings = 3) {
    for (let y = Math.floor(cy - r); y <= cy + r; y++) for (let x = Math.floor(cx - r); x <= cx + r; x++) {
      const d = Math.hypot(x - cx, y - cy) / r;
      if (d < 1) this.blend(x, y, c, a * Math.ceil((1 - d) * rings) / rings);
    }
  }
}

export type Pt = [number, number];
export class PM {
  m = new Uint8Array(PW * PH);
  x0 = PW; y0 = PH; x1 = -1; y1 = -1;
  setp(i: number, j: number) { i = Math.round(i); j = Math.round(j); if (i < 0 || j < 0 || i >= PW || j >= PH) return; this.m[j * PW + i] = 1; if (i < this.x0) this.x0 = i; if (j < this.y0) this.y0 = j; if (i > this.x1) this.x1 = i; if (j > this.y1) this.y1 = j; }
  has(x: number, y: number) { return x >= 0 && y >= 0 && x < PW && y < PH && this.m[y * PW + x] > 0; }
  poly(pts: Pt[]) {
    let ya = PH, yb = 0;
    for (const [, y] of pts) { ya = Math.min(ya, y); yb = Math.max(yb, y); }
    const xs: number[] = [];
    for (let j = Math.max(0, Math.floor(ya)); j <= Math.min(PH - 1, Math.ceil(yb)); j++) {
      const wy = j + 0.5; xs.length = 0;
      for (let i = 0, k = pts.length - 1; i < pts.length; k = i++) {
        const [xa, y0] = pts[k], [xb, y1] = pts[i];
        if ((y0 > wy) !== (y1 > wy)) xs.push(xa + ((wy - y0) / (y1 - y0)) * (xb - xa));
      }
      xs.sort((a, b) => a - b);
      for (let q = 0; q + 1 < xs.length; q += 2) for (let i = Math.ceil(xs[q] - 0.5); i <= Math.floor(xs[q + 1] - 0.5); i++) this.setp(i, j);
    }
    return this;
  }
  ell(cx: number, cy: number, rx: number, ry: number) {
    for (let j = Math.floor(cy - ry); j <= Math.ceil(cy + ry); j++) for (let i = Math.floor(cx - rx); i <= Math.ceil(cx + rx); i++)
      if (((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1) this.setp(i, j);
    return this;
  }
  rect(x: number, y: number, w: number, h: number) { for (let j = Math.round(y); j < Math.round(y + h); j++) for (let i = Math.round(x); i < Math.round(x + w); i++) this.setp(i, j); return this; }
  tube(x0: number, y0: number, r0: number, x1: number, y1: number, r1: number) {
    const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2) + 1;
    for (let s = 0; s <= n; s++) { const u = s / n; const r = r0 + (r1 - r0) * u; this.ell(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, r, r); }
    return this;
  }
  cut(o: PM) { for (let i = 0; i < this.m.length; i++) if (o.m[i]) this.m[i] = 0; return this; }
}
// smooth outline through points (Catmull-Rom), closed
export function spline(pts: Pt[], n = 5): Pt[] {
  const out: Pt[] = [], N = pts.length, g = (i: number) => pts[(i + N) % N];
  for (let i = 0; i < N; i++) {
    const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    for (let k = 0; k < n; k++) {
      const u = k / n, u2 = u * u, u3 = u2 * u;
      out.push([0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)]);
    }
  }
  return out;
}

// Cel shading the pixel-artist way. tones: [shadow, base, light, highlight?]. The light comes from `from`
// (a step direction, e.g. [-1,-1] = top left): pixels within `lw` steps of the edge facing the light get the light tone
// (the outermost one the highlight), pixels within `sw` steps of the far edge get the shadow tone; the silhouette
// edge is outlined. Optional deep shadow tone (tones[4]) for an extra band right at the far edge.
export type Cel = { tones: C[]; from?: Pt; sw?: number; lw?: number; out?: C | null; hiW?: number; pat?: (x: number, y: number, c: C) => C };
export function cel(img: PImg, m: PM, o: Cel) {
  const [fx, fy] = o.from ?? [-1, -1];
  const sw = o.sw ?? 2, lw = o.lw ?? 1;
  const out = o.out === undefined ? OUT : o.out;
  for (let y = m.y0; y <= m.y1; y++) for (let x = m.x0; x <= m.x1; x++) {
    if (!m.has(x, y)) continue;
    let c = o.tones[1];
    if (out !== null && (!m.has(x - 1, y) || !m.has(x + 1, y) || !m.has(x, y - 1) || !m.has(x, y + 1))) { img.set(x, y, out); continue; }
    let sd = 99, ld = 99;
    for (let k = 1; k <= Math.max(sw, lw) + 1; k++) {
      if (sd === 99 && !m.has(Math.round(x - fx * k), Math.round(y - fy * k))) sd = k;
      if (ld === 99 && !m.has(Math.round(x + fx * k), Math.round(y + fy * k))) ld = k;
    }
    if (sd <= sw) c = o.tones[4] !== undefined && sd <= 1 ? o.tones[4] : o.tones[0];
    else if (ld <= lw + 1) c = o.tones[3] !== undefined && ld <= (o.hiW ?? 1) + 1 ? o.tones[3] : o.tones[2];
    if (o.pat) c = o.pat(x, y, c);
    img.set(x, y, c);
  }
}
export function fill(img: PImg, m: PM, c: C, out: C | null = OUT) {
  for (let y = m.y0; y <= m.y1; y++) for (let x = m.x0; x <= m.x1; x++) {
    if (!m.has(x, y)) continue;
    img.set(x, y, out !== null && (!m.has(x - 1, y) || !m.has(x + 1, y) || !m.has(x, y - 1) || !m.has(x, y + 1)) ? out : c);
  }
}

// tiny 3x5 font
const F3: Record<string, string> = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100',
  G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111',
  M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101',
  S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101',
  Y: '101101010010010', Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001011001111',
  '4': '101101111001001', '5': '111100111001111', '6': '111100111101111', '7': '111001010010010', '8': '111101111101111', '9': '111101111001111',
  '.': '000000000000010', '-': '000000111000000', '!': '010010010000010', ' ': '000000000000000', '&': '010101010101011',
};
export function text3(img: PImg, s: string, x: number, y: number, c: C, sp = 1) {
  let cx = Math.round(x);
  for (const ch of s.toUpperCase()) { const g = F3[ch] ?? F3[' ']; for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') img.set(cx + i, y + j, c); cx += 3 + sp; }
}
export const text3W = (s: string, sp = 1) => s.length * (3 + sp) - sp;
// a big 5x7-ish digit for the tear-off calendar, drawn from a 3x5 glyph at 2x
export function bigText(img: PImg, s: string, x: number, y: number, c: C, k = 2) {
  let cx = Math.round(x);
  for (const ch of s.toUpperCase()) { const g = F3[ch] ?? F3[' ']; for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') for (let a = 0; a < k; a++) for (let b = 0; b < k; b++) img.set(cx + i * k + a, y + j * k + b, c); cx += 4 * k; }
}

// a hand-drawn sprite: rows of characters, each a key into a palette ('.' or ' ' = nothing)
export function sprite(img: PImg, rows: string[], x: number, y: number, pal: Record<string, C>, flip = false) {
  const w = Math.max(...rows.map((r) => r.length));
  rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) { const k = r[i]; if (k === '.' || k === ' ') continue; const c = pal[k]; if (c !== undefined) img.set(x + (flip ? w - 1 - i : i), y + j, c); } });
}

// The detailed pixel engine for D-Day: a 960x540 canvas in full colour (each art pixel is 4x4 at 4K). Shapes are
// filled from masks and shaded from a light direction in a few clean steps, with coloured (not black) outlines,
// small highlights and ordered dithering between steps, the way a pixel artist shades by hand.
export const HW = 960, HH = 540;
export type C = number; // 0xRRGGBB

export const hex = (s: string): C => parseInt(s.replace('#', ''), 16);
export const rgb = (r: number, g: number, b: number): C => (Math.max(0, Math.min(255, Math.round(r))) << 16) | (Math.max(0, Math.min(255, Math.round(g))) << 8) | Math.max(0, Math.min(255, Math.round(b)));
export const R = (c: C) => (c >> 16) & 255, G = (c: C) => (c >> 8) & 255, B = (c: C) => c & 255;
export const mix = (a: C, b: C, u: number): C => rgb(R(a) + (R(b) - R(a)) * u, G(a) + (G(b) - G(a)) * u, B(a) + (B(b) - B(a)) * u);
export const clamp01 = (u: number) => (u < 0 ? 0 : u > 1 ? 1 : u);
export const ease = (u: number) => { const v = clamp01(u); return v * v * (3 - 2 * v); };
export const ramp = (T: number, t0: number, d: number) => clamp01((T - t0) / d);

export const hash = (x: number, y: number, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
// smooth value noise, for clouds, stains and textures
export const noise = (x: number, y: number, s = 0) => {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
};
export const fbm = (x: number, y: number, s = 0, oct = 4) => { let a = 0, w = 0.5, f = 1; for (let i = 0; i < oct; i++) { a += w * noise(x * f, y * f, s + i * 17); f *= 2; w *= 0.5; } return a / (1 - 0.5 ** oct); };
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
export const bayer = (x: number, y: number) => BAYER[(y & 3) * 4 + (x & 3)];
// pick from a list of colours by a 0..1 value, stepping with a dithered edge between neighbours
export const pick = (cs: C[], u: number, x: number, y: number, dither = 0.5) => {
  const v = clamp01(u) * (cs.length - 1);
  let i = Math.floor(v);
  const fr = v - i;
  if (fr > 1 - dither * 0.5 && bayer(x, y) < (fr - (1 - dither * 0.5)) / (dither * 0.5)) i++;
  return cs[Math.min(cs.length - 1, i)];
};

export class Img {
  px = new Uint32Array(HW * HH);
  lamp = new Float32Array(0);
  set(x: number, y: number, c: C) { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= HW || y >= HH) return; this.px[y * HW + x] = c; }
  get(x: number, y: number): C { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= HW || y >= HH) return 0; return this.px[y * HW + x]; }
  blend(x: number, y: number, c: C, a: number) { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= HW || y >= HH || a <= 0) return; const i = y * HW + x; this.px[i] = mix(this.px[i], c, Math.min(1, a)); }
  rect(x: number, y: number, w: number, h: number, c: C) { for (let j = Math.round(y); j < Math.round(y + h); j++) for (let i = Math.round(x); i < Math.round(x + w); i++) this.set(i, j, c); }
  hline(x0: number, x1: number, y: number, c: C) { for (let x = Math.round(x0); x <= Math.round(x1); x++) this.set(x, y, c); }
  vline(x: number, y0: number, y1: number, c: C) { for (let y = Math.round(y0); y <= Math.round(y1); y++) this.set(x, y, c); }
  // a pixel line (Bresenham-like)
  line(x0: number, y0: number, x1: number, y1: number, c: C) {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let i = 0; i <= n; i++) this.set(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, c);
  }
  // a soft light: adds warm colour in a few rings, like a lamp's glow on a wall
  glow(cx: number, cy: number, r: number, c: C, a: number, rings = 4) {
    for (let y = Math.floor(cy - r); y <= cy + r; y++) for (let x = Math.floor(cx - r); x <= cx + r; x++) {
      const d = Math.hypot(x - cx, y - cy) / r;
      if (d >= 1) continue;
      const q = Math.ceil((1 - d) * rings) / rings; // stepped rings
      this.blend(x, y, c, a * q * q);
    }
  }
}

// ---------------------------------------------------------------- masks and shading
export class M {
  m = new Uint8Array(HW * HH);
  x0 = HW; y0 = HH; x1 = 0; y1 = 0;
  private grow(x: number, y: number) { if (x < this.x0) this.x0 = x; if (y < this.y0) this.y0 = y; if (x > this.x1) this.x1 = x; if (y > this.y1) this.y1 = y; }
  setp(i: number, j: number, v = 1) { if (i < 0 || j < 0 || i >= HW || j >= HH) return; this.m[j * HW + i] = v; this.grow(i, j); }
  poly(pts: [number, number][], v = 1) {
    let ya = HH, yb = 0;
    for (const [, y] of pts) { ya = Math.min(ya, y); yb = Math.max(yb, y); }
    const xs: number[] = [];
    for (let j = Math.max(0, Math.floor(ya)); j <= Math.min(HH - 1, Math.ceil(yb)); j++) {
      const wy = j + 0.5; xs.length = 0;
      for (let i = 0, k = pts.length - 1; i < pts.length; k = i++) {
        const [xa, y0] = pts[k], [xb, y1] = pts[i];
        if ((y0 > wy) !== (y1 > wy)) xs.push(xa + ((wy - y0) / (y1 - y0)) * (xb - xa));
      }
      xs.sort((a, b) => a - b);
      for (let q = 0; q + 1 < xs.length; q += 2) for (let i = Math.ceil(xs[q] - 0.5); i <= Math.floor(xs[q + 1] - 0.5); i++) this.setp(i, j, v);
    }
    return this;
  }
  ell(cx: number, cy: number, rx: number, ry: number, v = 1) {
    for (let j = Math.floor(cy - ry); j <= Math.ceil(cy + ry); j++) for (let i = Math.floor(cx - rx); i <= Math.ceil(cx + rx); i++)
      if (((i + 0.5 - cx) / rx) ** 2 + ((j + 0.5 - cy) / ry) ** 2 <= 1) this.setp(i, j, v);
    return this;
  }
  rect(x: number, y: number, w: number, h: number, v = 1) { for (let j = Math.round(y); j < Math.round(y + h); j++) for (let i = Math.round(x); i < Math.round(x + w); i++) this.setp(i, j, v); return this; }
  line(x0: number, y0: number, x1: number, y1: number, th: number, v = 1) {
    const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0)) + 1;
    for (let s = 0; s <= n; s++) this.ell(x0 + ((x1 - x0) * s) / n, y0 + ((y1 - y0) * s) / n, th / 2, th / 2, v);
    return this;
  }
  cut(o: M) { for (let i = 0; i < this.m.length; i++) if (o.m[i]) this.m[i] = 0; return this; }
  has(x: number, y: number) { return x >= 0 && y >= 0 && x < HW && y < HH && this.m[y * HW + x] > 0; }
  // distance (in px, up to cap) from each inside pixel to the nearest outside pixel, over the bounding box
  dist(cap = 24) {
    const { x0, y0, x1, y1 } = this;
    const w = x1 - x0 + 3, h = y1 - y0 + 3;
    const d = new Float32Array(w * h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) d[j * w + i] = this.has(x0 - 1 + i, y0 - 1 + j) ? cap : 0;
    const A = 1, D2 = 1.414;
    for (let j = 1; j < h; j++) for (let i = 1; i < w - 1; i++) { const k = j * w + i; if (!d[k]) continue; d[k] = Math.min(d[k], d[k - 1] + A, d[k - w] + A, d[k - w - 1] + D2, d[k - w + 1] + D2); }
    for (let j = h - 2; j >= 0; j--) for (let i = w - 2; i >= 1; i--) { const k = j * w + i; if (!d[k]) continue; d[k] = Math.min(d[k], d[k + 1] + A, d[k + w] + A, d[k + w + 1] + D2, d[k + w - 1] + D2); }
    return { d, w, h, ox: x0 - 1, oy: y0 - 1 };
  }
}

// Shade a mask as a rounded form: a surface normal is guessed from the distance to the edge (thicker = facing us),
// lit from `light` (x right, y down, z toward the viewer), stepped into the colour ramp (dark to light).
// outline: the darkest ramp colour (or a given one) on the silhouette edge; spec: a highlight colour on the
// brightest pixels; tex: an extra -1..1 term per pixel for cloth folds, grain and dents.
export type Shade = { ramp: C[]; light?: [number, number, number]; round?: number; outline?: C | null; spec?: C; specAt?: number; tex?: (x: number, y: number) => number; dither?: number; flat?: number;
  rim?: { dir: [number, number]; c: C; w?: number; at?: number }; tint?: (x: number, y: number, c: C) => C };
export function shade(img: Img, mk: M, o: Shade) {
  const round = o.round ?? 10;
  const { d, w, h, ox, oy } = mk.dist(round * 2 + 2);
  const [lx, ly, lz] = o.light ?? [-0.5, -0.7, 0.5];
  const ln = Math.hypot(lx, ly, lz);
  const at = (i: number, j: number) => (i < 0 || j < 0 || i >= w || j >= h ? 0 : d[j * w + i]);
  for (let j = 1; j < h - 1; j++) for (let i = 1; i < w - 1; i++) {
    const dv = d[j * w + i];
    if (!dv) continue;
    const x = ox + i, y = oy + j;
    // inward gradient of the distance field = surface normal tilted toward the edge
    const gx = at(i + 1, j) - at(i - 1, j), gy = at(i, j + 1) - at(i, j - 1);
    const e = clamp01(1 - dv / round); // 0 in the middle, 1 at the edge
    const gl = Math.hypot(gx, gy) || 1;
    const nx = (-gx / gl) * e, ny = (-gy / gl) * e, nz = Math.sqrt(Math.max(0, 1 - nx * nx - ny * ny));
    let l = (nx * lx + ny * ly + nz * lz) / ln;
    l = (o.flat ?? 0.35) + (1 - (o.flat ?? 0.35)) * (l * 0.5 + 0.5);
    if (o.tex) l += o.tex(x, y) * 0.18;
    let c = pick(o.ramp, l, x, y, o.dither ?? 0.6);
    if (o.spec && l > (o.specAt ?? 0.93)) c = o.spec;
    if (o.rim && dv <= (o.rim.w ?? 2.5) && dv > 1.01) {
      const rn = (-gx / gl) * o.rim.dir[0] + (-gy / gl) * o.rim.dir[1];
      if (rn > (o.rim.at ?? 0.45)) c = o.rim.c;
    }
    if (o.tint) c = o.tint(x, y, c);
    if (o.outline !== null && dv <= 1.01) c = o.outline ?? o.ramp[0];
    img.set(x, y, c);
  }
}
// fill a mask with one colour (or a function of x, y)
export function fill(img: Img, mk: M, c: C | ((x: number, y: number) => C)) {
  for (let y = mk.y0; y <= mk.y1; y++) for (let x = mk.x0; x <= mk.x1; x++) if (mk.m[y * HW + x]) img.set(x, y, typeof c === 'number' ? c : c(x, y));
}
// a vertical gradient stepped through colours with dithered joins
export function vgrad(img: Img, x0: number, x1: number, y0: number, y1: number, cs: C[], dither = 1) {
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) img.set(x, y, pick(cs, (y - y0) / Math.max(1, y1 - y0 - 1), x, y, dither));
}

// a tiny 3x5 pixel font for labels painted on things (calendar, crates); upper case, digits and a few signs
const F3: Record<string, string> = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100',
  G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111',
  M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101',
  S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101',
  Y: '101101010010010', Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '110001010001110',
  '4': '101101111001001', '5': '111100110001110', '6': '011100111101111', '7': '111001010010010', '8': '111101111101111', '9': '111101111001110',
  '.': '000000000000010', '-': '000000111000000', ':': '000010000010000', '/': '001001010100100', ' ': '000000000000000', '!': '010010010000010',
};
export function text3(img: Img, s: string, x: number, y: number, c: C, sp = 1) {
  let cx = Math.round(x);
  for (const ch of s.toUpperCase()) {
    const g = F3[ch] ?? F3[' '];
    for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') img.set(cx + i, y + j, c);
    cx += 3 + sp;
  }
  return cx - x;
}
export const text3W = (s: string, sp = 1) => s.length * (3 + sp) - sp;

// smooth closed outline through control points (Catmull-Rom), for organic shapes such as bodies and helmets
export type Pt = [number, number];
export function spline(pts: Pt[], n = 6, closed = true): Pt[] {
  const out: Pt[] = [];
  const N = pts.length;
  const g = (i: number) => (closed ? pts[(i + N) % N] : pts[Math.max(0, Math.min(N - 1, i))]);
  for (let i = 0; i < (closed ? N : N - 1); i++) {
    const p0 = g(i - 1), p1 = g(i), p2 = g(i + 1), p3 = g(i + 2);
    for (let k = 0; k < n; k++) {
      const u = k / n, u2 = u * u, u3 = u2 * u;
      out.push([0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)]);
    }
  }
  if (!closed) out.push(pts[N - 1]);
  return out;
}
// a tapered tube from (x0, y0) radius r0 to (x1, y1) radius r1: limbs, straps, barrels
export function tube(m: M, x0: number, y0: number, r0: number, x1: number, y1: number, r1: number) {
  const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0)) + 1;
  for (let s = 0; s <= n; s++) { const u = s / n; const r = r0 + (r1 - r0) * u; m.ell(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, r, r); }
  return m;
}

// A small pixel-art renderer. Every frame is drawn at 640x360 into indexed buffers (colour ramp + shade level),
// then lit, fogged and dithered, and only then turned into RGB. Keeping colours on hand-picked ramps is what makes
// the result read as pixel art rather than a blurry low-resolution picture.

export const W = 640;
export const H = 360;

export type Ramp = number;

const hex = (h: string): [number, number, number] => [
  parseInt(h.slice(1, 3), 16),
  parseInt(h.slice(3, 5), 16),
  parseInt(h.slice(5, 7), 16),
];

// Colour ramps, darkest to lightest. Shadows drift towards blue/violet, lights towards yellow, so a ramp reads warm
// in the lamplight and cold in the shade.
export const RAMPS: Record<string, string[]> = {
  sky: ['#05050d', '#090916', '#0e0f21', '#15172e', '#1d213d', '#272d4d', '#333b5e', '#424b6f'],
  brick: ['#0e070d', '#1c0c14', '#2e131a', '#45201f', '#5f2e25', '#7c3f2c', '#9b5435', '#bb6e41', '#d98f57'],
  brick2: ['#0c090e', '#191217', '#291d1f', '#3c2a26', '#52392e', '#6b4b37', '#866043', '#a27a54', '#bf9768'],
  stone: ['#0b0b12', '#16161f', '#22222c', '#33323b', '#46434b', '#5c5759', '#756e6c', '#918782', '#ada296'],
  slate: ['#05060c', '#0b0e17', '#131824', '#1c2232', '#272f41', '#343d51', '#454f63'],
  iron: ['#040406', '#09090e', '#111118', '#1b1b24', '#272733', '#383845', '#4d4d5c'],
  green: ['#05090a', '#0a1312', '#111e1b', '#1a2c26', '#253d33', '#335242', '#456a53', '#5b8566'],
  wood: ['#0a0607', '#150c0c', '#221411', '#321e16', '#45291c', '#5b3824', '#74492e', '#8e5d3a'],
  glow: ['#2e1209', '#57220d', '#8a3a10', '#bd5a16', '#e57f22', '#f7a63a', '#ffcb62', '#ffe59a', '#fff6d6'],
  skin: ['#190d0f', '#33191a', '#542c25', '#7b4433', '#a05f45', '#c27e5a', '#dea074', '#f2c295'],
  wool: ['#050408', '#0b0910', '#131019', '#1c1823', '#27212f', '#342c3d', '#44394e', '#574962'],
  shawl: ['#100607', '#210b0c', '#371311', '#511f18', '#6e2f20', '#8d422a', '#ad5934', '#c97541'],
  skirt: ['#0a050b', '#160b17', '#241226', '#341b35', '#472546', '#5c3258', '#74416d', '#8e5384'],
  tweed: ['#08070a', '#121014', '#1d1a1e', '#2a2629', '#393334', '#4a4241', '#5d5350', '#726660'],
  cobble: ['#050508', '#0c0c11', '#14141b', '#1d1d26', '#282733', '#343240', '#43404e', '#55505e', '#6a6372'],
  paper: ['#211c14', '#3a3122', '#574a33', '#776647', '#98855c', '#b6a275', '#d2c193', '#ebdeb6'],
  fog: ['#141624', '#1c1f31', '#262a3f', '#31364d', '#3e445c', '#4d546c'],
  red: ['#160406', '#2e080b', '#4c0e10', '#6e1715', '#93241b', '#b93a25', '#d95833'],
  water: ['#04070d', '#081120', '#0d1b30', '#132741', '#1b3553', '#264566', '#355879', '#4a6e8e', '#6a8fab'],
  ink: ['#08080c', '#14131a', '#221f27', '#332e36', '#47404a'],
  grass: ['#060a06', '#0c140b', '#142010', '#1d2e16', '#283e1c', '#355024', '#46652e'],
  chalk: ['#3d3a3a', '#5e5a57', '#878079', '#b0a89c', '#d8d0c0', '#f2ecdc'],
};

export const R: Record<string, Ramp> = {};
const RGB: [number, number, number][][] = [];
Object.keys(RAMPS).forEach((k, i) => {
  R[k] = i;
  RGB.push(RAMPS[k].map(hex));
});
const RLEN = RGB.map((r) => r.length);

// 4x4 ordered-dither thresholds in [0,1)
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
export const bayer = (x: number, y: number) => BAYER[(y & 3) * 4 + (x & 3)];

// deterministic hash noise
export const hash = (x: number, y: number, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
const smooth = (t: number) => t * t * (3 - 2 * t);
export const vnoise = (x: number, y: number, s = 0) => {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = smooth(x - xi), yf = smooth(y - yi);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
};
export const fbm = (x: number, y: number, s = 0) =>
  vnoise(x, y, s) * 0.55 + vnoise(x * 2.1, y * 2.1, s + 7) * 0.3 + vnoise(x * 4.3, y * 4.3, s + 13) * 0.15;

export type Light = {
  x: number; y: number; r: number; k: number; // position, radius, strength (in shade levels)
  d0?: number; d1?: number;                  // depth range it lights
  halo?: number;                              // glow in the air around it
  haloRamp?: Ramp;
};

export class Px {
  ramp = new Uint8Array(W * H);
  lvl = new Float32Array(W * H);
  depth = new Float32Array(W * H);
  flag = new Uint8Array(W * H); // 1 emissive, 2 wet ground, 4 sky
  light = new Float32Array(W * H);
  lights: Light[] = [];
  d = 0;          // current drawing depth (0 near, 1 far)
  em = false;     // drawing emissive pixels
  fl = 0;         // extra flag for drawn pixels
  ox = 0; oy = 0; // drawing offset (parallax)

  set(x: number, y: number, r: Ramp, l: number) {
    x = (x + this.ox) | 0; y = (y + this.oy) | 0;
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    const i = y * W + x;
    this.ramp[i] = r; this.lvl[i] = l; this.depth[i] = this.d;
    this.flag[i] = (this.em ? 1 : 0) | this.fl;
  }
  get(x: number, y: number) {
    x = (x + this.ox) | 0; y = (y + this.oy) | 0;
    if (x < 0 || y < 0 || x >= W || y >= H) return -1;
    return y * W + x;
  }
  rect(x: number, y: number, w: number, h: number, r: Ramp, l: number) {
    x = Math.round(x); y = Math.round(y);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, r, l);
  }
  // vertical gradient between two shade levels, ordered-dithered
  grad(x: number, y: number, w: number, h: number, r: Ramp, l0: number, l1: number) {
    for (let j = 0; j < h; j++) {
      const l = l0 + (l1 - l0) * (j / Math.max(1, h - 1));
      for (let i = 0; i < w; i++) this.set(x + i, y + j, r, l);
    }
  }
  line(x0: number, y0: number, x1: number, y1: number, r: Ramp, l: number, th = 1) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0);
    const sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    for (;;) {
      if (th <= 1) this.set(x0, y0, r, l);
      else this.rect(x0 - (th >> 1), y0 - (th >> 1), th, th, r, l);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  }
  disc(cx: number, cy: number, rad: number, r: Ramp, l: number) {
    for (let y = -Math.ceil(rad); y <= rad; y++)
      for (let x = -Math.ceil(rad); x <= rad; x++)
        if (x * x + y * y <= rad * rad + rad * 0.8) this.set(Math.round(cx) + x, Math.round(cy) + y, r, l);
  }
  // filled polygon, scanline
  poly(pts: [number, number][], r: Ramp, l: number | ((x: number, y: number) => number)) {
    let y0 = Infinity, y1 = -Infinity;
    for (const p of pts) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    for (let y = Math.floor(y0); y <= Math.ceil(y1); y++) {
      const xs: number[] = [];
      for (let i = 0; i < pts.length; i++) {
        const [ax, ay] = pts[i], [bx, by] = pts[(i + 1) % pts.length];
        if ((ay <= y + 0.5 && by > y + 0.5) || (by <= y + 0.5 && ay > y + 0.5))
          xs.push(ax + ((y + 0.5 - ay) / (by - ay)) * (bx - ax));
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2)
        for (let x = Math.round(xs[k]); x < Math.round(xs[k + 1]); x++)
          this.set(x, y, r, typeof l === 'number' ? l : l(x, y));
    }
  }
  addLight(L: Light) {
    this.lights.push({ ...L, x: L.x + this.ox, y: L.y + this.oy });
  }

  // ---------------------------------------------------------------- final passes
  resolve(out: Uint8ClampedArray, o: {
    t: number; ambient?: number; fog?: (x: number, y: number, depth: number) => number;
    wetFrom?: number; // y of the street's top edge: wet pixels below it mirror what is above
  }) {
    const { ramp, lvl, depth, flag, light } = this;
    light.fill(o.ambient ?? 0);
    for (const L of this.lights) {
      const x0 = Math.max(0, Math.floor(L.x - L.r)), x1 = Math.min(W - 1, Math.ceil(L.x + L.r));
      const y0 = Math.max(0, Math.floor(L.y - L.r)), y1 = Math.min(H - 1, Math.ceil(L.y + L.r));
      const d0 = L.d0 ?? -1, d1 = L.d1 ?? 2;
      for (let y = y0; y <= y1; y++)
        for (let x = x0; x <= x1; x++) {
          const i = y * W + x;
          if (depth[i] < d0 || depth[i] > d1) continue;
          const dd = Math.hypot(x - L.x, y - L.y) / L.r;
          if (dd < 1) light[i] += L.k * (1 - dd) * (1 - dd);
        }
    }
    // wet street: copy (darker) the pixel mirrored above the street edge, with a ripple
    if (o.wetFrom !== undefined) {
      const top = o.wetFrom;
      for (let y = top; y < H; y++)
        for (let x = 0; x < W; x++) {
          const i = y * W + x;
          if (!(flag[i] & 2)) continue;
          const my = top - 1 - Math.floor((y - top) * 0.45);
          const rx = x + Math.round(Math.sin(y * 0.9 + o.t * 3) * (1 + (y - top) * 0.03));
          if (my < 0 || rx < 0 || rx >= W) continue;
          const j = my * W + rx;
          const srcL = lvl[j] + light[j];
          const rr = ramp[j];
          const bright = (flag[j] & 1) ? lvl[j] : srcL;
          if (((flag[j] & 1) || srcL > 5) && bright > lvl[i] + light[i] + 0.5) {
            ramp[i] = rr;
            lvl[i] = bright * 0.62;
            light[i] = 0;
            flag[i] |= 8;
          }
        }
    }
    // Light and air are laid on as a few flat, stepped bands of colour (the way pixel artists paint mist and
    // glow), never as a checkerboard of dots: dither reads as noise once the frame is blown up to 4K.
    const step = (a: number, n: number) => Math.floor(Math.min(1, Math.max(0, a)) * n + 0.5) / n;
    const mix = (c: number[], d: number[], a: number) => {
      c[0] += (d[0] - c[0]) * a; c[1] += (d[1] - c[1]) * a; c[2] += (d[2] - c[2]) * a;
    };
    const FOG = RGB[R.fog], GLOW = RGB[R.glow];
    const col = [0, 0, 0];
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++) {
        const i = y * W + x;
        const r = ramp[i];
        const emit = (flag[i] & 1) !== 0;
        const l = emit ? lvl[i] : lvl[i] + light[i];
        const n = RLEN[r];
        let li = Math.round(l);
        li = li < 0 ? 0 : li >= n ? n - 1 : li;
        const c = RGB[r][li];
        col[0] = c[0]; col[1] = c[1]; col[2] = c[2];
        if (!emit) {
          // mist: up to four soft layers, tinted warm where a lamp lights it
          const f = o.fog ? o.fog(x, y, depth[i]) : 0;
          if (f > 0.02) {
            const a = step(f, 4) * 0.62;
            if (a > 0) {
              const lt = light[i];
              const warm = step((lt - 1.4) / 2.6, 3);
              const fc = FOG[Math.min(FOG.length - 1, Math.round(2 + Math.min(3, lt * 0.8)))];
              const gc = GLOW[Math.min(GLOW.length - 1, Math.round(1.5 + Math.min(3, lt * 0.5)))];
              const t3 = [fc[0] + (gc[0] - fc[0]) * warm, fc[1] + (gc[1] - fc[1]) * warm, fc[2] + (gc[2] - fc[2]) * warm];
              mix(col, t3, a);
            }
          }
          // halo: concentric rings of light around each lamp
          for (const L of this.lights) {
            if (!L.halo) continue;
            const dx = x - L.x, dy = y - L.y;
            if (dx * dx + dy * dy > L.halo * L.halo) continue;
            const q = 1 - Math.hypot(dx, dy) / L.halo;
            const a = step(q * q * 1.15, 5) * 0.8;
            if (a <= 0) continue;
            const hr = RGB[L.haloRamp ?? R.glow];
            mix(col, hr[Math.min(hr.length - 1, Math.round(q * (hr.length - 1.5)))], a);
          }
        }
        const k = i * 4;
        out[k] = col[0]; out[k + 1] = col[1]; out[k + 2] = col[2]; out[k + 3] = 255;
      }
  }
}

// ---------------------------------------------------------------- a 3x5 font for signs painted in the world
const F3: Record<string, string> = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111',
  F: '111100110100100', G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010',
  K: '101101110101101', L: '100100100100111', M: '101111111101101', N: '110101101101101', O: '010101101101010',
  P: '110101110100100', Q: '010101101110011', R: '110101110101101', S: '011100010001110', T: '111010010010010',
  U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101', Y: '101101010010010',
  Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '110001010100111',
  '3': '110001010001110', '4': '101101111001001', '5': '111100110001110', '6': '011100111101111',
  '7': '111001010010010', '8': '111101111101111', '9': '111101111001110', ' ': '000000000000000',
  '.': '000000000000010', ',': '000000000010100', "'": '010010000000000', '&': '010101010101011',
  d: '001001011101011', '-': '000000111000000', '?': '110001010000010', '!': '010010010000010', ':': '000010000010000',
  '/': '001001010100100', '+': '000010111010000', '(': '010100100100010', ')': '010001001001010', '#': '101111101111101',
};
export function sign(p: Px, x: number, y: number, s: string, r: Ramp, l: number) {
  let cx = Math.round(x);
  for (const ch of s) {
    const g = F3[ch] ?? F3[ch.toUpperCase()] ?? F3[' '];
    for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') p.set(cx + i, y + j, r, l);
    cx += 4;
  }
  return cx - x;
}
export const signW = (s: string) => s.length * 4 - 1;
// the same letters drawn k art pixels per font pixel, for text that has to read on a phone
export function signS(p: Px, x: number, y: number, s: string, r: Ramp, l: number, k = 2) {
  let cx = Math.round(x);
  for (const ch of s) {
    const g = F3[ch] ?? F3[ch.toUpperCase()] ?? F3[' '];
    for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') p.rect(cx + i * k, y + j * k, k, k, r, l);
    cx += 4 * k;
  }
  return cx - x;
}
export const signSW = (s: string, k = 2) => (s.length * 4 - 1) * k;

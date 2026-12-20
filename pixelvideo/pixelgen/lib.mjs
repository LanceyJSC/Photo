// Shared helpers for the pixel frame renderers: noise, hue-shifted ramps, banded dither, PNG writing, and
// loading pixelfx effect frames dumped by fxdump.mjs. Codixel (MIT) is loaded from the cloned skills folder.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
export const SKILLS = process.env.PIXEL_SKILLS ?? '/tmp/claude-0/s/584133298880/scratchpad/skills';
export const FXDIR = process.env.PIXEL_FX ?? '/tmp/claude-0/s/584133298880/scratchpad/fx';
export const P = require(`${SKILLS}/codixel/core/pixel.js`);

export const fract = (v) => v - Math.floor(v);
export const hash = (x, y, s = 0) => fract(Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453);
export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export const fbm = (x, y, o = 4, s = 0) => { let v = 0, a = 0.5, f = 1, n = 0; for (let i = 0; i < o; i++) { v += a * vnoise(x * f, y * f, s + i * 13); n += a; a *= 0.5; f *= 2; } return v / n; };
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
export const bt = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
export const band = (v, n, x, y, strip = 0.3) => {
  const f = clamp(v) * (n - 1), k = Math.floor(f), r = f - k;
  if (r > 1 - strip / 2 && k < n - 1) return bt(x, y) < (r - (1 - strip / 2)) / strip ? k + 1 : k;
  if (r < strip / 2 && k > 0) return bt(x, y) < (strip / 2 - r) / strip ? k - 1 : k;
  return k;
};
export const hsl = (h, s, l) => {
  const a = s * Math.min(l, 1 - l), f = (n) => { const k = (n + h / 30) % 12; return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return [f(0) * 255, f(8) * 255, f(4) * 255].map(Math.round);
};
export const ramp = (n, hue, sat, l0, l1, shift = 30, drop = 0.35) => Array.from({ length: n }, (_, i) => {
  const u = n === 1 ? 0.5 : i / (n - 1), h = hue + (u - 0.5) * shift * (hue > 150 && hue < 300 ? -1 : 1);
  return hsl((h + 360) % 360, sat * (1 - drop * Math.abs(u - 0.5) * 2), l0 + (l1 - l0) * u);
});
export const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

export function canvas(W, H) {
  const img = new Uint8ClampedArray(W * H * 3);
  const put = (x, y, c) => { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= W || y >= H) return; const i = (y * W + x) * 3; img[i] = c[0]; img[i + 1] = c[1]; img[i + 2] = c[2]; };
  const get = (x, y) => { x = Math.round(x); y = Math.round(y); const i = (y * W + x) * 3; return [img[i], img[i + 1], img[i + 2]]; };
  const blend = (x, y, c, a) => { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= W || y >= H || a <= 0) return; put(x, y, mix(get(x, y), c, clamp(a))); };
  return { img, put, get, blend, W, H };
}

// pixelfx frames from fxdump.mjs (.bin: w, h, n, then RGBA frames) as Codixel Bufs; scaled copies cached
export function loadFx(file) {
  const b = fs.readFileSync(file), w = b.readUInt32LE(0), h = b.readUInt32LE(4), n = b.readUInt32LE(8);
  const frames = [];
  for (let i = 0; i < n; i++) {
    const buf = new P.Buf(w, h), src = b.subarray(12 + i * w * h * 4, 12 + (i + 1) * w * h * 4);
    for (let p = 0; p < w * h; p++) { const a = src[p * 4 + 3]; if (a) buf.px[p] = ((a << 24) | (src[p * 4 + 2] << 16) | (src[p * 4 + 1] << 8) | src[p * 4]) >>> 0; }
    frames.push(buf);
  }
  const cache = new Map();
  const at = (i, s, cut = 0.45) => {
    const k = `${i}:${s}`;
    if (!cache.has(k)) cache.set(k, P.resize(frames[i], Math.max(1, Math.round(w * s)), Math.max(1, Math.round(h * s)), { alpha: cut }));
    return cache.get(k);
  };
  return { w, h, n, frames, at };
}

const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc = (b) => { let c = 0xffffffff; for (const v of b) c = CRC[(c ^ v) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (type, data) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
export function png(rgb, w, h, scale = 1) {
  const W2 = w * scale, H2 = h * scale, raw = Buffer.alloc((W2 * 3 + 1) * H2);
  for (let y = 0; y < H2; y++) { raw[y * (W2 * 3 + 1)] = 0; for (let x = 0; x < W2; x++) { const si = ((Math.floor(y / scale)) * w + Math.floor(x / scale)) * 3, di = y * (W2 * 3 + 1) + 1 + x * 3; raw[di] = rgb[si]; raw[di + 1] = rgb[si + 1]; raw[di + 2] = rgb[si + 2]; } }
  const hd = Buffer.alloc(13); hd.writeUInt32BE(W2, 0); hd.writeUInt32BE(H2, 4); hd[8] = 8; hd[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
// command line: still <t> <out> | frames <a> <b> <dir>  (30 fps), for a render(t) -> {img} function
export function cli(render, W, H) {
  const a = process.argv;
  if (a[2] === 'still') fs.writeFileSync(a[4] ?? 'still.png', png(render(+a[3]).img, W, H, 2));
  if (a[2] === 'frames') { fs.mkdirSync(a[5], { recursive: true }); for (let f = +a[3]; f < +a[4]; f++) fs.writeFileSync(`${a[5]}/f${String(f).padStart(4, '0')}.png`, png(render(f / 30).img, W, H, 1)); }
}

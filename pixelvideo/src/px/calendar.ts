// Four calendar sheets pinned to a wall by candlelight: August to November 1888, the dates circled in red.
import { Px, R, W, H, bayer, hash, sign, signW, fbm } from './engine';

const MONTHS: [string, number, number][] = [['AUGUST', 31, 2], ['SEPTEMBER', 30, 5], ['OCTOBER', 31, 0], ['NOVEMBER', 30, 3]]; // name, days, first weekday (Mon=0)
export const DATES: [number, number][] = [[0, 31], [1, 8], [1, 30], [1, 30], [3, 9]];

function ring(p: Px, cx: number, cy: number, rx: number, ry: number, u: number, l: number) {
  const n = 60;
  for (let s = 0; s < n * u; s++) {
    const a = -Math.PI / 2 + (s / n) * Math.PI * 2.1;
    p.set(Math.round(cx + Math.cos(a) * rx), Math.round(cy + Math.sin(a) * ry), R.red, l);
    p.set(Math.round(cx + Math.cos(a) * (rx + 1)), Math.round(cy + Math.sin(a) * ry), R.red, l - 0.6);
  }
}

export function calendar(p: Px, t: number, o: { marks: number; span: number }) {
  // striped wallpaper, a little faded; the candle does the rest
  p.d = 0.6;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const stripe = x % 16 < 2 ? -0.45 : 0;
    const stain = 0;
    p.set(x, y, R.brick2, 2.2 + stripe + stain - (y > 300 ? (y - 300) * 0.03 : 0));
  }
  const sw = 120, sh = 132, gap = 22;
  const x0 = Math.round((W - (4 * sw + 3 * gap)) / 2), y0 = 88;
  let mark = 0;
  MONTHS.forEach(([name, days, first], m) => {
    const sx = x0 + m * (sw + gap);
    const sy = y0 + (m % 2) * 3;
    p.d = 1.5; // the sheets are painted at their lit value, so the candle's light pool does not band across them
    p.rect(sx + 3, sy + 4, sw, sh, R.wool, 0.5); // shadow
    p.rect(sx, sy, sw, sh, R.paper, 5.7);
    for (let j = 0; j < sh; j++) for (let i = 0; i < sw; i++) if (hash(sx + i, sy + j) < 0.06) p.set(sx + i, sy + j, R.paper, 4.4);
    p.rect(sx, sy, sw, 18, R.red, 3.4);
    p.rect(sx, sy + 17, sw, 1, R.red, 2);
    const title = `${name} 1888`;
    sign(p, sx + Math.round((sw - signW(title)) / 2), sy + 7, title, R.paper, 6.6);
    p.disc(sx + sw / 2, sy - 2, 2, R.iron, 3.6); // pin
    'MTWTFSS'.split('').forEach((d, i) => sign(p, sx + 8 + i * 15, sy + 24, d, R.paper, 2.4));
    for (let d = 1; d <= days; d++) {
      const cell = first + d - 1;
      const cx = sx + 8 + (cell % 7) * 15, cy = sy + 36 + Math.floor(cell / 7) * 17;
      const s = String(d);
      sign(p, cx + (s.length === 1 ? 2 : 0), cy, s, R.wool, 2);
      const hit = DATES.findIndex(([mm, dd]) => mm === m && dd === d);
      if (hit >= 0) {
        const u = Math.max(0, Math.min(1, o.marks * 5 - hit));
        if (u > 0) ring(p, cx + 3.5, cy + 2.5, 7, 6, u, 4.6);
        const u2 = Math.max(0, Math.min(1, o.marks * 5 - 3));
        if (hit === 2 && u2 > 0) ring(p, cx + 3.5, cy + 2.5, 9, 8, u2, 4.2);
        mark++;
      }
    }
  });
  // the ten-week span drawn under the sheets
  if (o.span > 0) {
    const a = x0 + 8 + 4 * 15 + 3, b = x0 + 3 * (sw + gap) + 8 + 4 * 15 + 3;
    const yy = y0 + sh + 26;
    const len = Math.round((b - a) * Math.min(1, o.span));
    p.d = 0.4;
    for (let x = a; x < a + len; x++) { p.set(x, yy, R.glow, 5.2); p.set(x, yy + 1, R.glow, 3.6); }
    p.rect(a, yy - 4, 2, 10, R.glow, 5);
    if (o.span >= 1) p.rect(b, yy - 4, 2, 10, R.glow, 5);
  }
  // a candle on a shelf below
  p.d = 0.3;
  p.rect(0, 318, W, 6, R.wood, 3.4); p.rect(0, 318, W, 1, R.wood, 4.6); p.rect(0, 324, W, 36, R.wood, 1.2);
  const cx = W / 2;
  p.rect(cx - 4, 288, 9, 30, R.paper, 5.8); p.rect(cx + 3, 288, 2, 30, R.paper, 4.6);
  p.em = true;
  const fl = Math.sin(t * 9) * 0.6 + Math.sin(t * 23) * 0.3;
  for (let j = 0; j < 10; j++) {
    const half = j < 6 ? Math.round(j * 0.5) : Math.round((10 - j) * 0.6);
    for (let i = -half; i <= half; i++) p.set(cx + i + (j < 4 ? Math.round(fl * 0.6) : 0), 277 + j, R.glow, 7.6 - Math.abs(i) - j * 0.12);
  }
  p.em = false;
  p.addLight({ x: cx, y: 282, r: 420, k: 4.4 + fl * 0.5, d0: 0, d1: 1, halo: 40 });
}

export const calendarFog = () => (x: number, y: number) => (bayer(x, y) < 0 ? 1 : 0);

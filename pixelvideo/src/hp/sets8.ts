// Daylight country scenes for the women's lives before Whitechapel: a farm in west Sweden (Elizabeth Stride was born
// at Torslanda, near Gothenburg, in 1843) and a Kent hop garden in September 1888 (Catherine Eddowes had just walked
// back to London from the hop-picking). Drawn by hand in the same 480x270 palette engine as the street scenes.
import { Col, Frame, H, W, draw, hash, spr } from './core';
import { MAN, WOMAN } from './sprites';
import { Scene, clamp01, ease } from './kit';

// ---------------------------------------------------------------- shared pieces
// horizontal bands of colour with a one-row checker at each join, so a sky reads as a smooth gradient in flat steps
function bands(f: Frame, x0: number, x1: number, stops: [number, Col][], y1: number) {
  for (let s = 0; s < stops.length; s++) {
    const [ya, k] = stops[s];
    const yb = s + 1 < stops.length ? stops[s + 1][0] : y1;
    const prev = s > 0 ? stops[s - 1][1] : k;
    for (let y = ya; y < yb; y++) for (let x = x0; x < x1; x++) {
      const d = y - ya;
      const bayer = [0, 2, 3, 1][(x % 2) + (y % 2) * 2] / 4;
      const k2 = s > 0 && d < 4 && bayer >= (d + 0.5) / 4 ? prev : k;
      f.set(x, y, k2);
    }
  }
}
// a fair-weather cumulus: overlapping round lobes, lit on top, a flat grey base
function cloud(f: Frame, cx: number, cy: number, s: number, seed: number) {
  const lobes: [number, number, number][] = [];
  const n = 4 + Math.floor(hash(seed, 1, 9) * 3);
  for (let i = 0; i < n; i++) {
    const u = i / (n - 1) - 0.5;
    const r = s * (0.55 + 0.45 * Math.cos(u * 2.4)) * (0.8 + hash(seed, i, 3) * 0.4);
    lobes.push([cx + u * s * 3.2, cy - r * 0.5, r]);
  }
  const base = cy + s * 0.25;
  const x0 = Math.floor(cx - s * 2.6), x1 = Math.ceil(cx + s * 2.6), y0 = Math.floor(cy - s * 1.8);
  for (let y = y0; y <= base; y++) for (let x = x0; x <= x1; x++) {
    let inside = false, top = 0;
    for (const [lx, ly, r] of lobes) {
      const d = Math.hypot(x - lx, (y - ly) * 1.15);
      if (d < r) { inside = true; top = Math.max(top, (ly - y) / r); }
    }
    if (!inside) continue;
    const low = (y - (cy - s * 0.4)) / (s * 0.65);
    let k: Col = top > 0.35 ? 'cl2' : low > 0.55 ? 'cl0' : 'cl1';
    if (k === 'cl1' && top > 0.18 && (x + y) % 2 === 0) k = 'cl2';
    if (k === 'cl0' && low < 0.75 && (x + y) % 2 === 0) k = 'cl1';
    f.set(x, y, k);
  }
}
const wrapX = (x0: number, t: number, v: number) => ((x0 + t * v) % (W + 140) + (W + 140)) % (W + 140) - 70;
// a gentle hill line: sum of sines, filled down to y1
function hills(f: Frame, base: number, amp: number, seed: number, k: Col, y1: number, kTop?: Col) {
  for (let x = 0; x < W; x++) {
    const y = Math.round(base - amp * (0.55 * Math.sin(x * 0.011 + seed) + 0.3 * Math.sin(x * 0.027 + seed * 2.1) + 0.15 * Math.sin(x * 0.06 + seed * 3.7)));
    for (let j = y; j < y1; j++) f.set(x, j, kTop && j === y ? kTop : k);
  }
}
// smoke from a chimney or cowl: a short line of soft puffs leaning with the wind
function smokeDay(f: Frame, x: number, y: number, t: number, seed: number, lean = 1) {
  for (let i = 0; i < 9; i++) {
    const a = ((t * 0.35 + i / 9 + hash(seed, i, 2) * 0.05) % 1);
    const px = x + lean * a * 26 + Math.sin(a * 6 + seed) * 2, py = y - a * 30;
    const r = 1.5 + a * 4;
    for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
      if (k * k + j * j > r * r) continue;
      if (a > 0.6 && (Math.round(px + k) + Math.round(py + j)) % 2 === 0) continue;
      f.set(px + k, py + j, j < -r * 0.3 ? 'wp2' : 'wp1');
    }
  }
}

// ---------------------------------------------------------------- Sweden
const COW = spr([
  '..........oo.....',
  '.ooooooooooWoo...',
  'oBWWBBBWWWBWWo...',
  'oBBWWBBBWWWWWWoo.',
  'oWBBBBWWWBBBWWWWo',
  'oWWBBBBWWWBBBWnno',
  '.oWWWBBWWWWBBo.oo',
  '.oWWWWWWWWWWWo...',
  '.oBo.oBo.oWo.oWo.',
  '.oBo.oBo.oWo.oWo.',
  '.ooo.ooo.ooo.ooo.',
], { o: 'out', W: 'wp2', B: 'fr0', n: 'skin1' });
// a falu-red wooden building: vertical boards, white corner boards and window frames, clay-tile roof
function redHouse(f: Frame, x: number, w: number, wallTop: number, ground: number, roofH: number, o: { windows: number[]; door?: number; porch?: boolean; barn?: boolean; storeys?: number }) {
  // the wall: boards 3 px wide, every board edge a darker line, shaded under the eaves
  for (let y = wallTop; y < ground; y++) for (let i = 0; i < w; i++) {
    let k: Col = i % 3 === 0 ? 'fr1' : 'fr2';
    if (y < wallTop + 3) k = 'fr0';
    else if (y < wallTop + 6 && (i + y) % 2 === 0) k = 'fr1';
    if (i > w - 4 && k === 'fr2') k = 'fr1';
    f.set(x + i, y, k);
  }
  // white corner boards
  if (!o.barn) { f.rect(x, wallTop, 3, ground - wallTop, 'wp2'); f.rect(x + w - 3, wallTop, 3, ground - wallTop, 'wp1'); f.hline(x, x + w - 1, wallTop + 2, 'wp1'); }
  // the roof: overhanging eaves, rows of round clay tiles (or grey boards on the barn), a ridge
  const ov = 5;
  for (let j = 0; j < roofH; j++) {
    const y = wallTop - roofH + j;
    for (let i = -ov; i < w + ov; i++) {
      let k: Col;
      if (o.barn) k = i % 5 === 0 ? 'gt0' : j % 6 === 0 ? 'gt1' : 'gt2';
      else { const row = Math.floor(j / 4); const col = (i + (row % 2) * 3) % 6; k = j % 4 === 3 ? 'tl0' : col === 0 ? 'tl1' : col < 3 ? 'tl3' : 'tl2'; }
      if (j < 2) k = o.barn ? 'gt0' : 'tl1';
      f.set(x + i, y, k);
    }
  }
  f.hline(x - ov, x + w + ov - 1, wallTop, o.barn ? 'gt0' : 'tl0');
  if (!o.barn) f.hline(x - ov, x + w + ov - 1, wallTop + 1, 'wp1');
  // windows: white frames, four dark panes that catch the sky
  for (const wx of o.windows) {
    const wy = wallTop + Math.round((ground - wallTop) * 0.25), ww = 11, wh = 13;
    f.rect(wx - 1, wy - 1, ww + 2, wh + 2, 'wp2');
    f.rect(wx + 1, wy + 1, 4, 5, 'gl2'); f.rect(wx + 6, wy + 1, 4, 5, 'gl2');
    f.rect(wx + 1, wy + 7, 4, 5, 'gl1'); f.rect(wx + 6, wy + 7, 4, 5, 'gl1');
    f.set(wx + 1, wy + 1, 'dsk3'); f.set(wx + 6, wy + 1, 'dsk3'); f.set(wx + 2, wy + 1, 'dsk2');
    f.hline(wx - 2, wx + ww + 1, wy + wh + 1, 'wp1');
  }
  // the door, with a small gabled porch in white
  if (o.door !== undefined) {
    const dx = o.door, dh = Math.min(22, ground - wallTop - 4);
    if (o.barn) {
      f.rect(dx, ground - dh - 8, 28, dh + 8, 'fr1');
      for (let i = 0; i < 28; i += 3) f.vline(dx + i, ground - dh - 8, ground - 1, 'fr0');
      for (let i = 0; i < 28; i++) { f.set(dx + i, ground - dh - 8 + Math.round(i * (dh + 7) / 27), 'wp1'); f.set(dx + 27 - i, ground - dh - 8 + Math.round(i * (dh + 7) / 27), 'wp1'); }
      f.rect(dx - 1, ground - dh - 9, 30, 1, 'wp2'); f.vline(dx + 14, ground - dh - 8, ground - 1, 'wp1');
    } else {
      f.rect(dx - 1, ground - dh - 1, 12, dh + 1, 'wp2'); f.rect(dx + 1, ground - dh + 1, 8, dh - 1, 'grn2');
      f.vline(dx + 5, ground - dh + 1, ground - 1, 'grn1'); f.set(dx + 7, ground - 10, 'gold');
      if (o.porch) {
        for (let j = 0; j < 8; j++) f.hline(dx + 5 - j - 1, dx + 5 + j + 1, ground - dh - 10 + j, j === 7 ? 'wp1' : j === 0 ? 'wp2' : 'tl2');
        f.hline(dx - 4, dx + 14, ground - dh - 3, 'wp2'); f.vline(dx - 3, ground - dh - 3, ground - 1, 'wp2'); f.vline(dx + 13, ground - dh - 3, ground - 1, 'wp1');
        f.rect(dx - 5, ground, 21, 2, 'gt2');
      }
    }
  }
}
// a birch: white trunk with black marks, a light open crown that shivers
function birch(f: Frame, x: number, ground: number, h: number, t: number, seed: number) {
  for (let y = ground - h; y < ground; y++) {
    const lean = Math.round((ground - y) * 0.04 * (hash(seed, 0, 1) - 0.5));
    f.set(x + lean, y, 'wp2'); f.set(x + lean + 1, y, 'wp1'); f.set(x + lean + 2, y, 'wp0');
    if (hash(seed, y, 4) < 0.2) { f.set(x + lean, y, 'ink0'); f.set(x + lean + 1, y, 'ink1'); }
  }
  const cy = ground - h + 6, sway = Math.sin(t * 1.3 + seed) * 1.2;
  for (let j = -26; j < 14; j++) for (let i = -16; i < 18; i++) {
    const d = Math.hypot(i / 15, (j + 6) / 22);
    if (d > 1) continue;
    const r = hash(Math.floor((x + i) / 2), Math.floor((cy + j) / 2), seed);
    if (r < 0.28 + d * 0.3) continue;
    const xx = x + i + Math.round(sway * (1 - (j + 26) / 40));
    const k: Col = j < -10 && i < 4 ? (r > 0.85 ? 'gd5' : 'gd4') : r > 0.8 ? 'gd4' : j > 4 ? 'gd2' : 'gd3';
    f.set(xx, cy + j, k);
  }
}
// smooth west-coast granite: a low dome with pink-grey light on top and dark cracks
function granite(f: Frame, cx: number, ground: number, w: number, h: number, seed: number) {
  for (let i = -w; i <= w; i++) {
    const top = Math.round(ground - h * Math.sqrt(Math.max(0, 1 - (i / w) ** 2)));
    for (let y = top; y < ground; y++) {
      const dy = (y - top) / Math.max(1, ground - top);
      let k: Col = dy < 0.15 ? 'gt3' : dy < 0.5 ? 'gt2' : 'gt1';
      if (i > w * 0.4 && dy > 0.2) k = 'gt1';
      if ((i + y) % 2 === 0 && dy > 0.12 && dy < 0.2) k = 'gt2';
      f.set(cx + i, y, k);
    }
  }
  for (let c = 0; c < 3; c++) {
    let x = cx + Math.round((hash(seed, c, 1) - 0.5) * w), y = ground - Math.round(h * 0.6);
    for (let s = 0; s < h * 0.7; s++) { f.set(x, y, 'gt0'); y += 1; if (hash(seed, c * 50 + s, 2) < 0.4) x += hash(seed, s, 3) < 0.5 ? -1 : 1; }
  }
}
// the slanting split-rail fence of the Swedish countryside (gärdsgård)
function railFence(f: Frame, x0: number, x1: number, y: number) {
  for (let x = x0; x < x1; x += 14) {
    f.vline(x, y - 12, y + 2, 'st0'); f.vline(x + 1, y - 12, y + 2, 'st1');
    f.vline(x + 3, y - 12, y + 2, 'st0');
  }
  for (let x = x0 - 10; x < x1; x += 4) {
    for (let s = 0; s < 16; s++) {
      const px = x + s, py = y - 1 - Math.round(s * 0.62);
      if (px < x0 || px > x1) continue;
      f.set(px, py, s % 5 === 0 ? 'st0' : 'st2'); f.set(px, py + 1, 'st0');
    }
  }
}
// a small steamer on the sea, with its smoke
function steamer(f: Frame, x: number, y: number, t: number) {
  f.rect(x, y - 3, 24, 3, 'ink0'); f.hline(x + 1, x + 22, y, 'ink1');
  f.set(x - 1, y - 3, 'ink0'); f.set(x + 24, y - 3, 'ink0'); f.set(x + 25, y - 4, 'ink0');
  f.rect(x + 7, y - 6, 9, 3, 'wp2'); f.rect(x + 10, y - 11, 3, 5, 'ink0'); f.rect(x + 10, y - 9, 3, 1, 'rd2');
  f.vline(x + 3, y - 13, y - 4, 'ink1'); f.vline(x + 20, y - 12, y - 4, 'ink1');
  for (let i = 0; i < 6; i++) {
    const a = (t * 0.5 + i / 6) % 1;
    const px = Math.round(x + 11 - a * 24), py = Math.round(y - 13 - a * 7);
    f.rect(px, py, 2 + Math.round(a * 3), 2, a > 0.5 ? 'cl0' : 'wp0');
  }
}
export function swedenFarm(f: Frame, t: number, o: { ship?: number } = {}): Scene {
  const horizon = 112;
  // sky and fair-weather clouds drifting in off the sea
  bands(f, 0, W, [[0, 'dsk0'], [26, 'dsk1'], [54, 'dsk2'], [80, 'dsk3'], [100, 'dsk4']], horizon);
  cloud(f, wrapX(70, t, 1.5), 30, 16, 1); cloud(f, wrapX(250, t, 1.2), 52, 11, 2); cloud(f, wrapX(400, t, 1.8), 22, 14, 3); cloud(f, wrapX(520, t, 1.5), 64, 8, 4);
  // the Kattegat: far blue water with glints, skerries and a far headland
  bands(f, 0, W, [[horizon, 'sd2'], [horizon + 6, 'sd1'], [horizon + 14, 'sd0']], 140);
  for (let i = 0; i < 70; i++) {
    const gx = Math.floor(hash(i, 1, 31) * W), gy = horizon + 2 + Math.floor(hash(i, 2, 31) * 22);
    if (hash(i, Math.floor(t * 3), 32) < 0.55) f.hline(gx, gx + 2, gy, gy < horizon + 8 ? 'sd3' : 'sd2');
  }
  for (let x = 0; x < 120; x++) { const y = Math.round(horizon - 6 + x * 0.05 - 3 * Math.sin(x * 0.05)); for (let j = y; j < horizon + 1; j++) f.set(x, j, j === y ? 'hz2' : 'hz1'); }
  [[300, 14, 3], [340, 6, 2], [430, 20, 4]].forEach(([sx, sw, sh]) => { for (let i = -sw; i <= sw; i++) { const top = Math.round(horizon + 1 - sh * Math.sqrt(1 - (i / sw) ** 2)); for (let j = top; j <= horizon + 1; j++) f.set(sx + i, j, j === top ? 'gt2' : 'hz0'); } });
  // the steamer heading out towards the North Sea, and London
  steamer(f, Math.round(392 + clamp01(o.ship ?? t / 12) * 56), horizon + 5, t);
  // the shore and meadow rising towards us
  hills(f, 142, 6, 1.3, 'gd2', H, 'gd3');
  for (let y = 150; y < H; y++) for (let x = 0; x < W; x++) {
    const k = f.get(x, y);
    if (k !== 'gd2') continue;
    const r = hash(Math.floor(x / 3), Math.floor(y / 2), 41);
    if (y > 200) f.set(x, y, r < 0.5 ? 'gd1' : 'gd2');
    else if (r < 0.15) f.set(x, y, 'gd3');
  }
  granite(f, 30, 176, 46, 22, 5); granite(f, 452, 168, 40, 26, 6); granite(f, 395, 182, 18, 8, 7);
  // the farm: barn on the left, the house on the right, a sandy yard between
  const ground = 196;
  for (let y = ground - 2; y < ground + 10; y++) for (let x = 96; x < 340; x++) if (hash(x >> 1, y, 44) < 0.85) f.set(x, y, (x + y) % 5 === 0 ? 'st1' : 'st2');
  redHouse(f, 96, 96, 150, ground, 26, { windows: [], door: 130, barn: true });
  redHouse(f, 208, 116, 158, ground, 30, { windows: [220, 246, 288, 306], door: 266, porch: true });
  // the chimney and its smoke
  f.rect(276, 120, 8, 12, 'wp1'); f.rect(276, 120, 8, 2, 'gt1'); f.rect(282, 122, 2, 10, 'wp0');
  smokeDay(f, 280, 118, t, 3, 1);
  // birches by the house
  birch(f, 346, ground + 4, 58, t, 11); birch(f, 362, ground + 6, 46, t, 12); birch(f, 86, ground + 2, 50, t, 13);
  // two cows grazing in the meadow, heads down, tails flicking
  draw(f, COW, 392, 194); draw(f, COW, 420, 206, { flip: true });
  if (Math.sin(t * 2.3) > 0.6) f.set(392, 197, 'out'); else f.set(393, 196, 'out');
  // the path from the door down to the gate, and the rail fence across the foreground
  for (let y = ground + 2; y < 236; y++) { const cx = 271 - Math.round((y - ground) * 0.6); for (let i = -4 - Math.round((y - ground) * 0.12); i <= 4 + Math.round((y - ground) * 0.12); i++) f.set(cx + i, y, hash(cx + i, y, 45) < 0.2 ? 'st1' : 'st2'); }
  railFence(f, 0, 238, 232); railFence(f, 280, W, 232);
  f.vline(240, 218, 234, 'st0'); f.vline(278, 218, 234, 'st0');
  // grass and wild flowers in front
  for (let i = 0; i < 260; i++) {
    const x = Math.floor(hash(i, 3, 46) * W), y = 236 + Math.floor(hash(i, 4, 46) * 34);
    f.vline(x, y - 2, y, 'gd3'); f.set(x + 1, y - 1, 'gd4');
    if (hash(i, 5, 46) < 0.18) f.set(x, y - 3, hash(i, 6, 46) < 0.5 ? 'wp2' : hash(i, 7, 46) < 0.5 ? 'bY' : 'bLb');
  }
  return { lamps: [], veils: [] };
}

// ---------------------------------------------------------------- Kent
// an oast house: a round brick kiln, a tall cone of tiles, a white wooden cowl turned by the wind
function oast(f: Frame, cx: number, ground: number, t: number, seed: number) {
  const r = 15, kilnTop = ground - 34;
  for (let y = kilnTop; y < ground; y++) for (let i = -r; i <= r; i++) {
    const s = i / r;
    let k: Col = s < -0.5 ? 'kb3' : s < 0.2 ? 'kb2' : s < 0.7 ? 'kb1' : 'kb0';
    if ((y - kilnTop) % 4 === 3 && hash(cx + i, y, seed) < 0.6) k = s < 0.2 ? 'kb1' : 'kb0';
    f.set(cx + i, y, k);
  }
  const coneTop = kilnTop - 34;
  for (let y = coneTop; y < kilnTop; y++) {
    const half = Math.round((y - coneTop) / (kilnTop - coneTop) * (r + 2));
    for (let i = -half; i <= half; i++) {
      const s = half ? i / half : 0;
      let k: Col = s < -0.3 ? 'tl3' : s < 0.4 ? 'tl2' : 'tl1';
      if ((y - coneTop) % 3 === 0) k = 'tl1';
      f.set(cx + i, y, k);
    }
  }
  f.hline(cx - r - 2, cx + r + 2, kilnTop, 'tl0');
  // the cowl
  const cy = coneTop - 2;
  f.rect(cx - 4, cy - 9, 8, 11, 'wp2'); f.rect(cx + 2, cy - 9, 2, 11, 'wp1'); f.rect(cx - 5, cy - 10, 7, 2, 'wp2');
  f.rect(cx - 6, cy - 7, 3, 6, 'wp1'); f.vline(cx, cy - 15, cy - 10, 'ink0');
  const vane = Math.sin(t * 0.7 + seed) > 0 ? 1 : -1; f.hline(cx, cx + vane * 5, cy - 14, 'ink0');
  smokeDay(f, cx - 6, cy - 6, t, seed, -0.6);
}
// a hop bine climbing its string: leaves to either side, pale cones hanging in bunches
function bine(f: Frame, x0: number, y0: number, x1: number, y1: number, sway: number, seed: number, scale: number) {
  const n = y0 - y1;
  for (let s = 0; s <= n; s++) {
    const u = s / n;
    const x = Math.round(x0 + (x1 - x0) * u + Math.sin(u * 3 + seed) * sway * u), y = y0 - s;
    const w = Math.round((2 + 2 * Math.sin(u * 9 + seed)) * scale + 1);
    for (let i = -w; i <= w; i++) {
      const r = hash(x + i, y, seed);
      if (r < 0.25) continue;
      f.set(x + i, y, Math.abs(i) === w ? 'hp1' : r > 0.85 ? 'hp3' : i < 0 ? 'hp2' : 'hp1');
    }
    if (hash(seed, s, 5) < 0.09 * scale && u > 0.25) {
      const cx = x + (hash(seed, s, 6) < 0.5 ? -w - 1 : w);
      f.rect(cx, y, 2, 3, 'hp4'); f.set(cx, y + 3, 'hp3');
    }
  }
}
// one row of the hop garden: poles, the wirework along the top, strings in Vs, and the bines on them
function hopRow(f: Frame, ground: number, top: number, spacing: number, t: number, seed: number, scale: number, xEnd = W, gapFrom = -1, gapTo = -1) {
  const sway = Math.sin(t * 0.9 + seed) * 1.5 * scale;
  for (let x = -spacing; x < xEnd - spacing / 2; x += spacing) {
    const px = x + (seed % 7);
    for (let y = top; y < ground; y++) { f.set(px, y, 'st1'); if (scale > 0.8) f.set(px + 1, y, 'st0'); }
    if (px > gapFrom && px < gapTo) continue;
    bine(f, px + Math.round(spacing * 0.25), ground, px + Math.round(spacing * 0.1), top + 3, sway, seed + px, scale);
    bine(f, px + Math.round(spacing * 0.75), ground, px + Math.round(spacing * 0.9), top + 3, sway, seed + px + 7, scale);
  }
  f.hline(0, xEnd - spacing, top, 'ink2');
}
// a hop bin: a long sack slung in a wooden frame, half full of pale cones
function hopBin(f: Frame, x: number, y: number) {
  for (let i = 0; i < 40; i++) { const sag = Math.round(Math.sin(i / 39 * Math.PI) * 5); f.vline(x + i, y, y + 4 + sag, i % 4 === 0 ? 'st1' : 'st3'); }
  for (let i = 3; i < 37; i++) if (hash(x + i, y, 51) < 0.7) { f.set(x + i, y - 1, 'hp4'); if (hash(x + i, y, 52) < 0.4) f.set(x + i, y - 2, 'hp3'); }
  f.hline(x - 2, x + 41, y, 'st0');
  [[x - 1, 1], [x + 40, -1]].forEach(([lx, d]) => { for (let j = 0; j < 14; j++) { f.set(lx + Math.round(j * 0.3) * d, y + j, 'st0'); f.set(lx - Math.round(j * 0.3) * d, y + j, 'st0'); } });
}
const SACK = spr(['..oo...', '.oSSo..', 'oSSSso.', 'oSSSSso', 'oSsSSso', 'oSSSsso', '.oSSso.', '..ooo..'], { o: 'out', S: 'st2', s: 'st1' });
const BUNDLE = spr(['.oooo.', 'oTTTto', 'oTtTto', 'oTTTto', '.oooo.'], { o: 'out', T: 'tw3', t: 'tw2' });
export function hopGarden(f: Frame, t: number, o: { walk?: number } = {}): Scene {
  const horizon = 118;
  // a hazy September sky over the Weald
  bands(f, 0, W, [[0, 'dsk1'], [28, 'dsk2'], [60, 'dsk3'], [88, 'dsk4'], [108, 'dw4']], horizon);
  cloud(f, wrapX(120, t, 1.2), 36, 13, 21); cloud(f, wrapX(330, t, 1), 24, 17, 22); cloud(f, wrapX(470, t, 1.4), 58, 9, 23);
  // the far downs, then nearer wooded slopes
  hills(f, 112, 7, 4.1, 'hz2', 150); hills(f, 124, 6, 2.2, 'hz1', 150);
  for (let x = 0; x < W; x += 1) { const y = 126 + Math.round(3 * Math.sin(x * 0.05)); const hgt = 4 + Math.round(4 * hash(x >> 3, 1, 53)); for (let j = y - hgt; j < y + 2; j++) if (hash(x, j, 54) > 0.25) f.set(x, j, j < y - hgt + 2 ? 'gd3' : 'gd1'); }
  hills(f, 132, 3, 0.7, 'gd3', H, 'gd4');
  // the oast houses and their white weatherboarded barn
  const og = 170;
  for (let y = og - 26; y < og; y++) for (let x = 356; x < 452; x++) f.set(x, y, (y - og) % 3 === 0 ? 'wp0' : 'wp1');
  for (let j = 0; j < 14; j++) f.hline(352 + j, 455 - j, og - 26 - 14 + j, j === 13 ? 'tl0' : j % 3 === 0 ? 'tl1' : 'tl2');
  f.rect(392, og - 18, 14, 18, 'wd2'); f.rect(370, og - 20, 8, 7, 'gl1'); f.rect(424, og - 20, 8, 7, 'gl1');
  oast(f, 352, og, t, 31); oast(f, 462, og, t, 32);
  // the hop garden: a far row, a middle row, and the near row where the picking has reached
  hopRow(f, 168, 96, 18, t, 2, 0.6, 330);
  for (let x = 0; x < W; x++) for (let y = 168; y < 176; y++) f.set(x, y, (x + y) % 3 ? 'gd2' : 'gd1');
  hopRow(f, 186, 74, 28, t, 5, 0.85, 250);
  for (let x = 0; x < W; x++) for (let y = 186; y < 214; y++) f.set(x, y, hash(x >> 1, y >> 1, 55) < 0.35 ? 'gd1' : 'gd2');
  hopRow(f, 214, 30, 40, t, 9, 1.15, 140);
  // in the open ground: bines pulled down in heaps, the bins, the pickers at work
  for (let i = 0; i < 6; i++) { const hx = 160 + i * 30, hy = 206; for (let j = 0; j < 30; j++) for (let k = -12; k < 12; k++) if (Math.hypot(k / 12, (j - 4) / 5) < 1 && hash(hx + k, hy + j, 56) > 0.3) f.set(hx + k, hy - 4 + j, hash(hx + k, hy + j, 57) > 0.85 ? 'hp4' : 'hp2'); }
  hopBin(f, 178, 196); hopBin(f, 262, 198);
  draw(f, WOMAN[0], 166, 180); draw(f, WOMAN[1], 214, 181, { flip: true });
  draw(f, WOMAN[0], 252, 182); draw(f, MAN[0], 300, 178, { flip: true });
  // the pole-puller's long hooked pole
  for (let j = 0; j < 40; j++) f.set(318 - Math.round(j * 0.35), 190 - j, 'st0');
  // the lane in front, chalky and rutted, with a hedge bank beyond it
  for (let y = 214; y < 222; y++) for (let x = 0; x < W; x++) if (hash(x, y, 58) > 0.3) f.set(x, y, hash(x, y, 59) > 0.5 ? 'gd0' : 'gd1');
  for (let y = 222; y < 252; y++) for (let x = 0; x < W; x++) {
    const rut = Math.abs(y - 232) < 1 || Math.abs(y - 243) < 1;
    f.set(x, y, rut ? 'st1' : hash(x >> 1, y, 60) < 0.12 ? 'st2' : y < 226 ? 'st2' : 'st3');
  }
  for (let y = 252; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, hash(x, y >> 1, 61) < 0.4 ? 'gd1' : 'gd2');
  for (let i = 0; i < 140; i++) { const x = Math.floor(hash(i, 1, 62) * W), y = 254 + Math.floor(hash(i, 2, 62) * 16); f.vline(x, y - 3, y, 'gd3'); }
  // two figures walking home along the lane towards London, bundles on their backs
  const wx = Math.round(330 - ease(clamp01(o.walk ?? t / 14)) * 170), st = Math.floor(t * 4) % 2;
  draw(f, MAN[st], wx + 24, 214);
  draw(f, SACK, wx + 34, 219);
  draw(f, WOMAN[st], wx, 216, { flip: true });
  draw(f, BUNDLE, wx + 9, 226);
  return { lamps: [], veils: [] };
}

// ---------------------------------------------------------------- Windsor
// Windsor Castle from the Thames (the north side): the Round Tower on its mound flying the standard, the long ranges
// and square towers on the chalk, St George's Chapel with its pinnacles to the west, wooded slopes running down to
// the river; on the right the iron arches of Windsor Bridge with a coachman driving a carriage over.
const STONE: Col[] = ['gt3', 'gt2', 'gt1', 'gt0'];
function wallBlock(f: Frame, x: number, w: number, top: number, base: number, o: { battlements?: boolean; windows?: number; shade?: number } = {}) {
  for (let y = top; y < base; y++) for (let i = 0; i < w; i++) {
    let k = STONE[Math.min(3, (o.shade ?? 1) + (i > w - 3 ? 1 : 0))];
    if ((y - top) % 5 === 4 && hash(x + i, y, 71) < 0.5) k = STONE[Math.min(3, (o.shade ?? 1) + 1)];
    f.set(x + i, y, k);
  }
  if (o.battlements !== false) for (let i = 0; i < w; i += 3) f.rect(x + i, top - 2, 2, 2, STONE[o.shade ?? 1]);
  const n = o.windows ?? 0;
  for (let k = 0; k < n; k++) {
    const wx = x + Math.round((k + 0.5) * w / n) - 1;
    for (let row = top + 5; row < base - 5; row += 9) f.rect(wx, row, 2, 4, 'ink1');
  }
}
export function windsorView(f: Frame, t: number, o: { drive?: number } = {}): Scene {
  // an afternoon sky with light cloud
  bands(f, 0, W, [[0, 'dsk1'], [34, 'dsk2'], [70, 'dsk3'], [104, 'dsk4']], 150);
  cloud(f, wrapX(90, t, 1.2), 40, 14, 41); cloud(f, wrapX(300, t, 1), 26, 18, 42); cloud(f, wrapX(440, t, 1.5), 70, 10, 43);
  // the hill the castle stands on, wooded down to the water
  hills(f, 142, 5, 3.3, 'gd2', 200, 'gd3');
  // the castle: long ranges and towers along the crest
  const crest = 128;
  wallBlock(f, 40, 70, crest - 14, crest + 14, { windows: 6, shade: 1 });            // the east range
  wallBlock(f, 34, 14, crest - 30, crest + 14, { windows: 1, shade: 0 });            // a corner tower
  wallBlock(f, 104, 12, crest - 26, crest + 14, { windows: 1, shade: 0 });
  wallBlock(f, 116, 74, crest - 10, crest + 16, { windows: 7, shade: 1 });
  // the Round Tower on its green mound, with the flag tower and the royal standard
  for (let i = -34; i <= 34; i++) { const top = Math.round(crest + 6 - 16 * Math.sqrt(Math.max(0, 1 - (i / 34) ** 2))); for (let y = top; y < crest + 16; y++) f.set(214 + i, y, y === top ? 'gd4' : (i + y) % 7 === 0 ? 'gd2' : 'gd3'); }
  const rt = crest - 52;
  for (let y = rt; y < crest - 6; y++) for (let i = -22; i <= 22; i++) {
    const s = i / 22; let k: Col = s < -0.85 ? 'gt2' : s < -0.35 ? 'gt3' : s < 0.3 ? 'gt2' : s < 0.8 ? 'gt1' : 'gt0';
    if ((y - rt) % 5 === 4 && hash(i, y, 72) < 0.5) k = s < 0.3 ? 'gt1' : 'gt0';
    f.set(214 + i, y + Math.round(2 * (1 - Math.sqrt(1 - s * s))), k);
  }
  for (let i = -21; i <= 21; i += 3) { const s = i / 22; f.rect(214 + i, rt - 3 + Math.round(2 * (1 - Math.sqrt(1 - s * s))), 2, 3, s < 0.3 ? 'gt2' : 'gt1'); }
  [-12, -2, 8].forEach((dx) => { f.rect(214 + dx, rt + 12, 2, 5, 'ink1'); f.rect(214 + dx, rt + 26, 2, 5, 'ink1'); });
  f.rect(222, rt - 16, 9, 14, 'gt2'); f.rect(228, rt - 16, 3, 14, 'gt1'); for (let i = 0; i < 9; i += 3) f.rect(222 + i, rt - 18, 2, 2, 'gt2');
  f.vline(226, rt - 34, rt - 18, 'ink0');
  const wave = Math.floor(t * 3) % 2;
  f.rect(227, rt - 34, 14, 9, 'rd2'); f.rect(234, rt - 34, 7, 4, 'bY'); f.rect(227, rt - 30, 7, 5, 'sea2'); f.set(240, rt - 26 + wave, 'rd2'); f.set(241, rt - 34 + wave, 'dsk2');
  // the ranges west of the Round Tower and St George's Chapel
  wallBlock(f, 246, 60, crest - 8, crest + 16, { windows: 5, shade: 1 });
  wallBlock(f, 300, 16, crest - 22, crest + 16, { windows: 1, shade: 0 });
  const cx0 = 318, cw = 76, ct = crest - 22;
  wallBlock(f, cx0, cw, ct, crest + 16, { battlements: false, shade: 1 });
  for (let i = 4; i < cw - 4; i += 8) { f.rect(cx0 + i, ct + 4, 3, 16, 'gl1'); f.set(cx0 + i + 1, ct + 3, 'gl1'); }
  for (let i = 0; i <= cw; i += 8) { f.rect(cx0 + i - 1, ct - 6, 2, 7, 'gt2'); f.set(cx0 + i - 1, ct - 7, 'gt3'); }
  for (let j = 0; j < 6; j++) f.hline(cx0 + 14 - j * 2, cx0 + cw - 14 + j * 2, ct - 6 + j, j === 0 ? 'gt1' : 'gt0');
  wallBlock(f, 394, 18, crest - 28, crest + 16, { windows: 1, shade: 0 });
  wallBlock(f, 412, 44, crest - 6, crest + 16, { windows: 3, shade: 1 });
  // trees along the slope below the walls
  for (let x = 0; x < W; x++) {
    const top = crest + 12 + Math.round(6 * Math.abs(Math.sin(x * 0.09)) + 4 * hash(x >> 2, 3, 73));
    for (let y = top; y < 200; y++) { const r = hash(x >> 1, y >> 1, 74); f.set(x, y, y < top + 2 ? 'gd3' : r < 0.25 ? 'gd0' : r < 0.7 ? 'gd1' : 'gd2'); }
  }
  // the far bank of the river
  for (let x = 0; x < W; x++) for (let y = 198; y < 204; y++) f.set(x, y, y === 198 ? 'gd3' : 'gd2');
  // the Thames, with the castle's colours broken in the water and a rowing boat
  for (let y = 204; y < H; y++) for (let x = 0; x < W; x++) {
    const ry = 204 - (y - 204) * 1.6;
    const src = ry > 0 ? f.get(x + Math.round(Math.sin(y * 0.8 + t * 2) * 1.5), Math.round(ry - 8)) : null;
    const base: Col = y < 220 ? 'sd2' : y < 246 ? 'sd1' : 'sd0';
    let k: Col = base;
    if (src && (src as string).startsWith('gt') && (x + y) % 2 === 0 && y < 236) k = 'gt1';
    else if (src && (src as string).startsWith('gd') && (x + y) % 3 === 0) k = 'gd1';
    if (hash(x >> 2, y, Math.floor(t * 2)) < 0.03) k = 'sd3';
    f.set(x, y, k);
  }
  const bx = Math.round(60 + (t * 3) % 160);
  f.rect(bx, 238, 26, 3, 'wd3'); f.hline(bx + 2, bx + 23, 241, 'wd1'); f.set(bx - 1, 237, 'wd3'); f.set(bx + 26, 237, 'wd3');
  const stroke = Math.sin(t * 2.4);
  draw(f, ROWER, bx + 8 + Math.round(stroke), 238 - ROWER.h + 1);
  for (let j = 0; j < 12; j++) f.set(bx + 12 + Math.round(stroke * 2) - Math.round(j * (0.7 + stroke * 0.2)), 233 + Math.round(j * 0.6), 'wd4');
  if (stroke > 0) for (let i = 0; i < 5; i++) f.set(bx - 2 - i * 2, 242, 'sd3');
  // Windsor Bridge: three iron arches on stone piers, and the carriage crossing it
  const by = 206, bx0 = 388;
  for (let i = 0; i < 92; i++) f.set(bx0 + i, by, 'ir2');
  f.hline(bx0, bx0 + 91, by - 1, 'ir3'); f.hline(bx0, bx0 + 91, by - 5, 'ir1');
  for (let i = 0; i < 92; i += 4) f.vline(bx0 + i, by - 5, by - 1, 'ir1');
  for (let a = 0; a < 3; a++) {
    const ax = bx0 + 4 + a * 30;
    for (let i = 0; i < 28; i++) { const ay = by + 1 + Math.round(10 * (1 - Math.sin(i / 27 * Math.PI))); f.set(ax + i, ay, 'ir2'); f.set(ax + i, ay + 1, 'ir1'); }
    f.rect(ax - 4, by + 1, 4, 18, 'st2'); f.rect(ax - 4, by + 1, 1, 18, 'st3');
  }
  const kx = Math.round(bx0 + 70 - clamp01(o.drive ?? t / 8) * 60), ky = by - 6;
  // the horse
  draw(f, HORSE, kx - 22, ky - HORSE.h + 1, { flip: true });
  // the carriage: a closed brougham, the coachman up on the box in his top hat
  f.rect(kx, ky - 13, 18, 10, 'ink0'); f.rect(kx + 2, ky - 11, 6, 5, 'gl2'); f.rect(kx + 11, ky - 11, 5, 5, 'gl1');
  f.rect(kx - 4, ky - 9, 5, 2, 'ink0'); f.rect(kx - 3, ky - 17, 4, 7, 'out'); f.rect(kx - 3, ky - 21, 4, 3, 'out'); f.rect(kx - 4, ky - 18, 6, 1, 'out');
  f.set(kx - 2, ky - 15, 'skin2');
  for (const wx of [kx + 3, kx + 15]) { for (let a = 0; a < 6.28; a += 0.4) f.set(Math.round(wx + Math.cos(a) * 3), Math.round(ky - 2 + Math.sin(a) * 3), 'ink0'); f.set(wx, ky - 2, 'gold'); }
  return { lamps: [], veils: [] };
}
const ROWER = spr([
  '..ooo...',
  '.oKKKo..',
  'ooooooo.',
  '..oSso..',
  '..oCCo..',
  '.oCCCCo.',
  '.oCCCCoo',
  '.oCCCSSo',
  '.oCCCo..',
  'ooTTTTo.',
], { o: 'out', K: 'ink0', S: 'skin2', s: 'skin1', C: 'nv2', T: 'tw2' });
const HORSE = spr([
  '...........oo..',
  '..........oHHo.',
  '.........oHHHHo',
  '.oooooooHHHo.oo',
  'oHHHHHHHHHHo...',
  'oHHHHHHHHHHo...',
  'oHoHHHHHHoHo...',
  '.oHo....oHo....',
  '.oHo....oHo....',
  '.ooo....ooo....',
], { o: 'out', H: 'dg1' });

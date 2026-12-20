// Opening shot: inside a German fire-control post at dawn on 6 June 1944, after the one at Longues-sur-Mer. The
// hand-placed sentry at the deep observation slit with his binoculars up; a scissors periscope on the sill; the table with telephone, log book, mug, mess tin, sector map, ashtray,
// stick grenade and torch; crates and cans underneath; a caged lamp, a tear-off calendar at Tuesday 6 June and a
// ship-recognition chart on the wall. Out of the slit: the dawn, the beach obstacles and the fleet along the horizon.
import { SENTRY_BINO, SENTRY_PAL } from './sprites/sentry';
import { C, OUT, P, PH, PImg, PM, PW, Pt, bigText, cel, clamp01, fill, hash, hex, mix, spline, sprite, text3, text3W } from './px';

const H = hex;
export const SENTRY_C: Record<string, C> = Object.fromEntries(Object.entries(SENTRY_PAL).map(([k, v]) => [k, hex(v)]));
// ---------------------------------------------------------------- palette (bright and warm, like the reference)
const WALL = P(['#4e362e', '#64463a', '#7a5848', '#926a56', '#aa7e66']);
export const WOOD = P(['#7a3c1c', '#a05428', '#c47038', '#e2924e', '#f6b470', '#5a2a12']);
const HELM = P(['#3e4e2e', '#5a7040', '#7a9454', '#a8bc78', '#2c3820']);
const TUNIC = P(['#4c5844', '#687862', '#84947c', '#a6b49a', '#384232']);
const COLLAR = P(['#30402e', '#425a3e', '#587254', '#728c68']);
const SKIN = P(['#b4643e', '#e0915e', '#f4b482', '#ffd8b0', '#8a4430']);
const LEATHER = P(['#4c2816', '#6e3e22', '#925832', '#b87c4c']);
const BLACK = P(['#1e1e28', '#33343e', '#4c4e5c', '#8a8c9c']);
const OLIVE = P(['#4a4e28', '#686e3a', '#878e4e', '#adb474', '#363a1c']);
const STEEL = P(['#3c404e', '#5a6072', '#82899c', '#c4ccdc', '#2a2c38']);
const BAKE = P(['#5a2414', '#7e361e', '#a24c2a', '#c8704a', '#3e1a0e']);
const PAPER = P(['#c8ac84', '#e6d0a6', '#f6e8c8', '#fffaea']);
const BRASS = P(['#9a6a1c', '#d09a2a', '#f2c84e', '#fff0a0']);
const WARM = H('#ffc46a'), DAWN = H('#ffb48a'), WHITE = H('#ffffff');

const LAMP: Pt = [68, 16];
const O = { x0: 104, x1: 298, y0: 30, y1: 84 };
const lampD = (x: number, y: number) => Math.hypot((x - LAMP[0]) * 0.85, y - LAMP[1]);

// ---------------------------------------------------------------- outside
export const SKYB = P(['#3e3462', '#54407a', '#704a86', '#925688', '#b86486', '#da7a80', '#f09a80', '#fcbc8a', '#ffd89e']);
// The weather on the morning of 6 June 1944: overcast, low cloud, a strong wind and a choppy sea. Just before sunrise
// the only light is a pale band under the cloud deck along the horizon, brightest towards the north-east.
const DECK = P(['#34364a', '#3e4056', '#4a4a60', '#56566c', '#64627a']);
const GLOW = P(['#86788a', '#a68e92', '#c4a69e', '#dcbeac']);
export function overcast(img: PImg, x0: number, x1: number, y0: number, hz: number, t: number) {
  for (let y = y0; y < hz; y++) for (let x = x0; x < x1; x++) {
    const g = hz - y; // rows above the horizon
    if (g <= 6) {
      const k = Math.round((6 - g) / 6 * 2 + (x - x0) / (x1 - x0) * 1.4 - 0.5);
      img.set(x, y, GLOW[Math.max(0, Math.min(3, k))]);
    } else img.set(x, y, DECK[Math.max(0, Math.min(4, Math.floor((y - y0) / (hz - 6 - y0) * 4.6)))]);
  }
  // a few chunky rolls of cloud low over the horizon, their undersides catching the dawn; flat deck above
  for (let r = 2; r >= 0; r--) {
    const yr = hz - 9 - r * 9, w = 34 + r * 22, h = 2.5 + r * 1.5, span = x1 - x0 + w * 2;
    const n = Math.ceil(span / (w * 1.25));
    for (let i = 0; i < n; i++) {
      const cx = x0 - w + ((i * w * 1.25 + hash(i, r, 21) * w * 0.6 + t * (0.6 + r * 0.25)) % span), cy = yr + Math.round(hash(i, r, 22) * 2);
      const m = new PM().ell(cx, cy, w / 2, h).ell(cx - w * 0.18, cy - h * 0.7, w * 0.24, h).ell(cx + w * 0.16, cy - h * 0.4, w * 0.2, h * 0.9);
      for (let y = Math.max(m.y0, y0); y <= Math.min(m.y1, hz - 3); y++) for (let x = Math.max(m.x0, x0); x <= Math.min(m.x1, x1 - 1); x++) {
        if (!m.has(x, y)) continue;
        const lit = r === 0 ? GLOW[2] : r === 1 ? GLOW[1] : GLOW[0];
        img.set(x, y, !m.has(x, y + 1) ? lit : !m.has(x, y - 1) ? DECK[3 - r] : DECK[2 - r + (r === 0 ? 1 : 0)]);
      }
    }
  }
}
const SEAD = P(['#8a8492', '#6e6e80', '#5a6074', '#4c5468', '#40495c', '#363f52', '#2e3648']);
export function roughSea(img: PImg, x0: number, x1: number, hz: number, y1: number, t: number) {
  for (let y = hz; y < y1; y++) for (let x = x0; x < x1; x++) {
    let k = Math.min(SEAD.length - 1, Math.floor(Math.pow((y - hz) / 3, 0.75)));
    if (y - hz < 3 && x > x0 + (x1 - x0) * 0.55) k = 0; // the dawn band reflected near the horizon
    img.set(x, y, SEAD[k]);
  }
  // whitecaps and the dark troughs behind them, bigger and fewer as they come closer, all drifting with the wind
  for (let y = hz + 2; y < y1; y += 2 + Math.floor((y - hz) / 18)) {
    const u = Math.min(1, (y - hz) / 50), gap = 7 + u * 20, len = 1 + Math.round(u * 4);
    const n = Math.ceil((x1 - x0) / gap) + 2;
    for (let k = 0; k < n; k++) {
      const x = x0 + ((k * gap + hash(k, y, 3) * gap + t * (3 + u * 6)) % (x1 - x0 + gap)) - gap / 2;
      if (hash(k, y, 5) < 0.72) continue; // only a few crests break at any moment
      for (let i = 0; i < len; i++) { img.set(x + i, y, H('#d6d8dc')); if (u > 0.3) img.set(x + i, y + 1, H('#9aa0ac')); }
      for (let i = 0; i < len + 1; i++) img.set(x - 2 + i, y - 1, SEAD[6]);
    }
  }
}
function outside(img: PImg, t: number, fire: boolean) {
  const hz = 62;
  overcast(img, O.x0, O.x1, O.y0, hz, t);
  roughSea(img, O.x0, O.x1, hz, 79, t);
  // the fleet: a line of small hulls along the horizon, bigger ships closer, a battleship firing
  armada(img, hz, t, fire);
  // the post stands on the cliff top, so below the sea there's only the grass of the cliff edge, bent by the wind
  for (let x = O.x0; x < O.x1; x++) {
    const top = 79 + Math.round(Math.sin(x * 0.05) * 1.2 + hash(x, 0, 30) * 0.8);
    for (let y = top; y < O.y1; y++) img.set(x, y, y === top ? H('#6e7e52') : y < top + 2 ? H('#566840') : H('#44542f'));
    if (hash(x, 1, 31) < 0.4) img.set(x + Math.round(Math.sin(t * 2 + x) * 0.6), top - 1, H('#6e7e52'));
  }
}
type Part = [number, number, number, number]; // x0 x1 y0 y1 in % of length, up from the waterline
const PROF: Record<string, Part[]> = {
  bb: [[2, 100, 0, 6], [0, 5, 2, 6], [94, 100, 0, 7], [70, 78, 6, 10], [58, 66, 6, 12], [46, 60, 6, 16], [50, 56, 16, 22], [52, 53.5, 22, 33], [38, 45, 6, 18], [28, 36, 6, 11], [18, 27, 6, 10]],
  cr: [[1, 100, 0, 6], [94, 100, 0, 7], [70, 77, 6, 10], [50, 60, 6, 15], [53, 57, 15, 21], [54.5, 56, 21, 30], [41, 47, 6, 16], [33, 39, 6, 15], [18, 25, 6, 10]],
  dd: [[0, 100, 0, 7], [55, 100, 7, 9], [62, 72, 9, 16], [66, 68, 16, 28], [43, 50, 7, 17], [31, 38, 7, 16], [8, 15, 7, 10]],
  tr: [[0, 100, 0, 10], [30, 70, 10, 18], [42, 56, 18, 25], [19, 21, 10, 32], [79, 81, 10, 32]],
  lst: [[0, 100, 0, 9], [0, 18, 9, 20], [8, 10, 20, 32], [30, 70, 9, 11]],
};
export function shipPx(img: PImg, kind: string, x: number, wl: number, L: number, c: C, top: C, flip = false) {
  const u = L / 100;
  const m = new PM();
  for (const [a0, a1, b0, b1] of PROF[kind]) {
    const xa = flip ? x - a1 * u : x + a0 * u, xb = flip ? x - a0 * u : x + a1 * u;
    m.rect(Math.round(xa), Math.round(wl - b1 * u), Math.max(1, Math.round(xb) - Math.round(xa)), Math.max(1, Math.round(wl - b0 * u) - Math.round(wl - b1 * u)));
  }
  for (let y = m.y0; y <= m.y1; y++) for (let xx = m.x0; xx <= m.x1; xx++) if (m.has(xx, y)) img.set(xx, y, !m.has(xx, y - 1) || !m.has(xx + 1, y) ? top : c);
  return m;
}
const FLEET = (() => {
  const rows = [{ n: 18, L: 7, dy: 0 }, { n: 11, L: 11, dy: 1 }, { n: 6, L: 17, dy: 3 }, { n: 3, L: 26, dy: 6 }];
  const kinds = ['tr', 'lst', 'dd', 'tr', 'cr', 'lst', 'tr'];
  const out: { k: string; x: number; r: number; L: number; f: boolean; dy: number }[] = [];
  rows.forEach((r, ri) => { const span = 210 / r.n; for (let i = 0; i < r.n; i++) out.push({ k: kinds[Math.floor(hash(i, ri, 40) * kinds.length)], x: 100 + i * span + hash(i, ri, 42) * span * 0.4, r: ri, L: r.L * (0.8 + hash(i, ri, 43) * 0.4), f: hash(i, ri, 46) < 0.5, dy: r.dy }); });
  return out;
})();
export function armada(img: PImg, hz: number, t: number, fire: boolean, dx = 0) {
  const tone: [C, C][] = [[H('#4a485c'), H('#5e5a6c')], [H('#3a384c'), H('#5a5466')], [H('#2c2a3e'), H('#6a5e6a')], [H('#201e30'), H('#8a7a80')]];
  for (const s of FLEET) shipPx(img, s.k, s.x + dx - t * (0.15 + s.r * 0.12), hz + s.dy, s.L, tone[s.r][0], tone[s.r][1], s.f);
  // the battleship close in, firing a broadside every few seconds
  const bx = 170 + dx - t * 0.5, wl = hz + 11;
  const m = shipPx(img, 'bb', bx, wl, 52, H('#24243a'), H('#bca6a2'));
  for (let i = 4; i < 50; i += 3) img.set(bx + i, wl - 2, H('#4a4660'));
  img.hline(bx + 2, bx + 50, wl + 1, H('#24364e'));
  const ph = (t + 1.3) % 5.2;
  if (fire && ph < 2.6) {
    const gx = bx + 44, gy = wl - 6;
    if (ph < 0.2) { for (let j = -2; j <= 2; j++) for (let i = 0; i <= 6; i++) if (Math.abs(j) + i * 0.4 < 3) img.set(gx + i, gy + j, Math.abs(j) + i * 0.4 < 1.4 ? H('#fffbe0') : H('#ffb43a')); }
    const a = ph / 2.6;
    for (let k = 0; k < 4; k++) {
      const r = 1.5 + a * 4 + k * 0.6, px = gx + 2 + k * 3 + a * 6, py = gy - a * 5 - k;
      const pm = new PM().ell(px, py, r, r * 0.85);
      for (let y = pm.y0; y <= pm.y1; y++) for (let x = pm.x0; x <= pm.x1; x++) if (pm.has(x, y)) img.set(x, y, !pm.has(x, y + 1) || !pm.has(x - 1, y) ? H('#6a5a6e') : !pm.has(x + 1, y - 1) ? H('#e8b8a0') : H('#a08898'));
    }
  }
  void m;
}

// ---------------------------------------------------------------- the casemate
const inR = (r: { x0: number; x1: number; y0: number; y1: number }, x: number, y: number) => x >= r.x0 && x < r.x1 && y >= r.y0 && y < r.y1;
const grow = (r: { x0: number; x1: number; y0: number; y1: number }, e: number) => ({ x0: r.x0 - e, x1: r.x1 + e, y0: r.y0 - e, y1: r.y1 + e });
// From photos of the Longues-sur-Mer fire-control post (WN48): pale board-formed concrete with the marks of the
// planks, a rusty ribbed steel ceiling, and the observation slit as one long deep letterbox under the roof slab.
export const CON = P(['#5a4c40', '#776652', '#94806a', '#b19c80', '#ccb898']);
export const RUST = P(['#3a1e14', '#5a2e1e', '#7c4228', '#9e5832', '#c07444']);
const W = { x0: 88, x1: 314, y0: 18, y1: 104 }; // the slit's mouth on the inside wall
const FLOOR = 155;
function room(img: PImg, flash: number) {
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) {
    if (inR(W, x, y)) continue;
    const d = lampD(x, y);
    let k = d < 36 ? 4 : d < 70 ? 3 : d < 120 ? 2 : 1;
    if (y >= FLOOR) k = Math.max(0, k - 2);
    // plank marks: a darker line every 6 rows, the board ends staggered along each one
    // plank marks: a darker line every 8 rows; the board ends are few and far between, so it doesn't read as brick
    else if (y % 8 === 0) k = Math.max(0, k - 1);
    else if ((x + Math.floor(y / 8) * 53) % 151 === 0) k = Math.max(0, k - 1);
    if (flash > 0 && x > 80 && y < FLOOR && hash(x, y, 2) < flash) k = Math.min(4, k + 1);
    img.set(x, y, CON[k]);
  }
  // the form-tie holes, in a loose grid
  for (let y = 27; y < FLOOR - 4; y += 24) for (let x = 14; x < PW; x += 36) if (!inR(grow(W, 2), x, y) && hash(x, y, 7) < 0.7) img.set(x, y, OUT);
  // floor edge
  img.hline(0, PW, FLOOR, OUT);
  // the ceiling: ribbed steel, the ribs getting thinner towards the far wall
  const ribs = [[0, 5], [5, 9], [9, 12], [12, 14]];
  for (const [r0, r1] of ribs) for (let y = r0; y < r1; y++) for (let x = 0; x < PW; x++) {
    const lit = lampD(x, y) < 40 ? 1 : 0;
    const c = y === r0 ? RUST[3 + lit] : y === r1 - 1 ? RUST[0] : RUST[1 + lit];
    img.set(x, y, hash(Math.floor(x / 3), y, 12) < 0.06 ? RUST[0] : c);
  }
  img.hline(0, PW, 14, OUT);
  // the slit: one deep bevel from the inside wall to the opening. Top: the underside of the roof slab, in shadow.
  // Bottom: the sill, lit by the sky. Sides: the cheeks, the left one catching the dawn.
  for (let y = W.y0; y < W.y1; y++) for (let x = W.x0; x < W.x1; x++) {
    if (inR(O, x, y)) continue;
    const st = (y - W.y0) / (O.y0 - W.y0), sb = (W.y1 - 1 - y) / (W.y1 - O.y1), sl = (x - W.x0) / (O.x0 - W.x0), sr = (W.x1 - 1 - x) / (W.x1 - O.x1);
    const m = Math.min(st, sb, sl, sr);
    let c: C;
    if (m === st) c = st > 0.55 ? H('#3e3230') : H('#4e3e38');
    else if (m === sb) c = sb > 0.6 ? H('#dcc0a4') : sb > 0.3 ? H('#c4a68c') : H('#a88a74');
    else if (m === sl) c = H('#b4927c');
    else c = H('#6a5248');
    // plank marks on the slab underside, running out towards the sea
    if (m === st && (x - 6) % 14 === 0) c = H('#352a28');
    img.set(x, y, c);
  }
  for (let x = W.x0; x < W.x1; x++) { img.set(x, W.y0, OUT); img.set(x, W.y1 - 1, OUT); }
  for (let y = W.y0; y < W.y1; y++) { img.set(W.x0, y, OUT); img.set(W.x1 - 1, y, OUT); }
  for (let x = O.x0; x < O.x1; x++) { img.set(x, O.y0 - 1, OUT); img.set(x, O.y1, OUT); }
  for (let y = O.y0; y < O.y1; y++) { img.set(O.x0 - 1, y, OUT); img.set(O.x1, y, OUT); }
  // the corner edges of the bevel
  for (const [ax, ay, bx, by] of [[W.x0, W.y0, O.x0 - 1, O.y0 - 1], [W.x1 - 1, W.y0, O.x1, O.y0 - 1], [W.x0, W.y1 - 1, O.x0 - 1, O.y1], [W.x1 - 1, W.y1 - 1, O.x1, O.y1]]) img.line(ax, ay, bx, by, OUT);
  // cracks
  const crack = (x: number, y: number, n: number, s: number) => { let px = x; for (let i = 0; i < n; i++) { img.set(px, y + i, OUT); if (hash(i, s, 1) < 0.35) px += hash(i, s, 2) < 0.5 ? 1 : -1; } };
  crack(60, 18, 14, 1); crack(316, 16, 40, 2); crack(30, 116, 18, 3);
}

// ---------------------------------------------------------------- the lamp, the calendar, the chart, crates, rifle
function lamp(img: PImg, t: number) {
  const sway = Math.round(Math.sin(t * 0.9) * 0.6);
  img.glow(LAMP[0] + sway, LAMP[1] + 3, 64, WARM, 0.22, 4);
  img.glow(LAMP[0] + sway, LAMP[1] + 3, 18, H('#fff0c0'), 0.35, 3);
  img.vline(LAMP[0], 15, LAMP[1] - 2, OUT);
  const x = LAMP[0] + sway, y = LAMP[1];
  img.rect(x - 2, y - 2, 5, 2, BAKE[1]); img.hline(x - 2, x + 2, y - 3, OUT);
  const bulb = new PM().ell(x + 0.5, y + 3, 3, 3.5); fill(img, bulb, H('#fff4c8'), H('#c88a3a'));
  img.set(x - 1, y + 2, WHITE); img.set(x, y + 1, WHITE);
  for (const dx of [-3, 0, 3]) img.vline(x + dx + (dx > 0 ? 1 : 0), y, y + 6, OUT);
  img.hline(x - 2, x + 3, y + 7, OUT);
}
export function calendar(img: PImg, x = 8, y = 16) {
  // a tear-off calendar showing Tuesday, the 6th of June 1944
  const w = 34, h = 42;
  img.rect(x + 1, y + 1, w, h, WALL[0]);
  const m = new PM().rect(x, y, w, h); fill(img, m, PAPER[2]);
  img.rect(x + 1, y + 1, w - 2, 7, H('#c03a2c')); img.hline(x + 1, x + w - 2, y + 8, OUT);
  text3(img, '1944', x + w / 2 - text3W('1944') / 2, y + 2, PAPER[3]);
  bigText(img, '6', x + w / 2 - 4, y + 11, OUT, 3);
  text3(img, 'JUNI', x + w / 2 - text3W('JUNI') / 2, y + 28, OUT);
  text3(img, 'DIENSTAG', x + w / 2 - text3W('DIENSTAG') / 2, y + 35, H('#c03a2c'));
  // the stubs of the torn-off days at the top, and the nail
  for (let i = 2; i < w - 2; i += 2) img.set(x + i, y - 1, PAPER[1]);
  img.set(x + w / 2, y - 2, STEEL[3]); img.set(x + w / 2, y - 1, OUT);
}
export function chart(img: PImg, x = 8, y = 66) {
  // ship recognition: battleship, cruiser, destroyer, landing ship
  const w = 34, h = 44;
  img.rect(x + 1, y + 1, w, h, WALL[0]);
  const m = new PM().rect(x, y, w, h); fill(img, m, PAPER[1]);
  img.rect(x + 1, y + 1, w - 2, 6, H('#3a4a6a'));
  text3(img, 'FEIND', x + w / 2 - text3W('FEIND') / 2, y + 1, PAPER[3]);
  (['bb', 'cr', 'dd', 'lst'] as const).forEach((k, i) => { const wl = y + 15 + i * 9; shipPx(img, k, x + 5, wl, 24, H('#2e2a3a'), H('#2e2a3a')); img.hline(x + 3, x + w - 4, wl + 1, PAPER[0]); });
  img.set(x + w / 2, y, H('#d03a2a')); img.set(x + w / 2 + 1, y, H('#d03a2a'));
}
function crates(img: PImg) {
  for (const [cx, cy, w, h, s] of [[2, 180, 46, 18, '7.9MM'], [6, 162, 38, 15, 'PATR.']] as [number, number, number, number, string][]) {
    const m = new PM().rect(cx, cy - h, w, h); cel(img, m, { tones: WOOD, sw: 2, lw: 1 });
    img.hline(cx + 1, cx + w - 2, cy - Math.round(h / 2), WOOD[5]);
    for (const ex of [cx + 3, cx + w - 5]) { img.vline(ex, cy - h + 1, cy - 2, WOOD[5]); img.vline(ex + 1, cy - h + 1, cy - 2, WOOD[4]); }
    text3(img, s, cx + w / 2 - text3W(s) / 2, cy - h + 3, H('#5a2a12'));
  }
}
function rifle(img: PImg) {
  const st = new PM().poly([[306, 180], [313, 180], [312, 146], [309, 134], [307, 134], [305, 146]]); cel(img, st, { tones: WOOD, sw: 1, lw: 1 });
  const b = new PM().rect(307, 86, 2, 49); cel(img, b, { tones: STEEL, sw: 0, lw: 0 });
  img.set(304, 142, STEEL[2]); img.set(303, 142, STEEL[3]); img.line(310, 98, 313, 160, LEATHER[0]);
}

// ---------------------------------------------------------------- the scissors periscope on the sill
// A Scherenfernrohr seen from behind, its two tubes raised upright (Bundesarchiv Bild 183-E11275 and 101I-577-1917-12A):
// domed tube heads, a collar half way, the bridge with the two eyecups facing the room, on a short post clamped to the sill.
const SCOPE = [
  '..OOO.....OOO..',
  '.OcbbO...OcbbO.',
  ...Array(8).fill('.ObcaO...ObcaO.'),
  '.OaaaO...OaaaO.',
  ...Array(8).fill('.ObcaO...ObcaO.'),
  'OOOOOOOOOOOOOOO',
  'ObbcbbbbbbbcbbO',
  'ObeeebbbbbeeebO',
  'ObeeebbbbbeeebO',
  'OaaaaaaaaaaaaaO',
  'OOOOOOOOOOOOOOO',
  ...Array(5).fill('......ObO......'),
  '....OOOOOOO....',
  '....OaaaaaO....',
];
const SCOPE_PAL: Record<string, C> = { O: OUT, a: H('#2e3428'), b: H('#465040'), c: H('#66725a'), e: H('#16120e') };
function scope(img: PImg) { sprite(img, SCOPE, 264, 68, SCOPE_PAL); }

// ---------------------------------------------------------------- the table and its things
const TOP = { y0: 115, y1: 137, x0: 110 };
function table(img: PImg) {
  for (let y = TOP.y0; y < TOP.y1; y++) for (let x = TOP.x0; x < PW; x++) {
    const p = y - TOP.y0, row = p < 4 ? 0 : p < 9 ? 1 : p < 15 ? 2 : 3;
    let c = WOOD[[1, 2, 2, 3][row]];
    if (p === 4 || p === 9 || p === 15) c = WOOD[0];
    else if (hash(Math.floor(x / 7) + row * 50, row, 6) < 0.25 && (x + row * 3) % 7 < 4 && p !== 0) c = WOOD[[0, 1, 1, 2][row]];
    if (lampD(x, y) < 100 && c === WOOD[3]) c = WOOD[4];
    img.set(x, y, c);
  }
  img.hline(TOP.x0, PW, TOP.y0, OUT);
  for (let y = TOP.y1; y < TOP.y1 + 5; y++) for (let x = TOP.x0; x < PW; x++) img.set(x, y, y === TOP.y1 ? WOOD[4] : y === TOP.y1 + 4 ? OUT : WOOD[1]);
  img.vline(TOP.x0, TOP.y0, TOP.y1 + 4, OUT);
  // underneath in shadow, then the floor
  for (let y = TOP.y1 + 5; y < PH; y++) for (let x = TOP.x0 + 1; x < PW; x++) img.set(x, y, y === FLOOR ? OUT : y > FLOOR ? H('#3a3028') : CON[0]);
  for (const lx of [114, 306]) { const lg = new PM().rect(lx, TOP.y1 + 5, 5, 168 - TOP.y1 - 4); cel(img, lg, { tones: WOOD, sw: 1, lw: 1 }); }
}
function shadowUnder(img: PImg, x0: number, x1: number, y: number) { for (let x = x0; x <= x1; x++) img.set(x, y, mix(img.get(x, y), OUT, 0.5)); }
export function ammoCan(img: PImg, x: number, y: number, w: number, h: number, dim = false) {
  shadowUnder(img, x + 1, x + w, y);
  const m = new PM().rect(x, y - h, w, h);
  cel(img, m, { tones: dim ? OLIVE.map((c) => mix(c, OUT, 0.35)) : OLIVE, sw: 2, lw: 1 });
  img.hline(x + 1, x + w - 2, y - h + 2, OUT);
  img.rect(x + w / 2 - 3, y - h - 1, 6, 1, STEEL[2]); img.set(x + w / 2 - 3, y - h - 1, STEEL[3]);
  img.hline(x + 3, x + w - 4, y - h / 2, dim ? H('#7a7a52') : H('#d8d49a'));
}
export function phone(img: PImg, x: number, y: number) {
  shadowUnder(img, x + 1, x + 23, y);
  const m = new PM().rect(x, y - 10, 23, 10); cel(img, m, { tones: BAKE, sw: 2, lw: 1 });
  img.hline(x + 1, x + 21, y - 4, BAKE[4]);
  img.rect(x + 8, y - 8, 6, 3, BRASS[2]); img.set(x + 8, y - 8, BRASS[3]);
  const hs = new PM().tube(x + 4, y - 12, 1.3, x + 18, y - 12, 1.3).ell(x + 3, y - 12, 2.5, 2).ell(x + 19, y - 12, 2.5, 2);
  cel(img, hs, { tones: BLACK, sw: 1, lw: 1 });
  img.set(x + 4, y - 13, BLACK[3]);
  img.line(x + 23, y - 6, x + 26, y - 4, OUT); img.set(x + 26, y - 3, BAKE[3]);
  // the cord to the junction box on the wall
  img.line(x + 24, y - 8, x + 32, y - 14, OUT); img.line(x + 32, y - 14, x + 32, y - 20, OUT);
  const jb = new PM().rect(x + 28, y - 27, 9, 7); cel(img, jb, { tones: BAKE, sw: 1, lw: 1 });
}
export function logbook(img: PImg, x: number, y: number) {
  shadowUnder(img, x, x + 26, y + 1);
  const m = new PM().poly([[x - 1, y - 8], [x + 26, y - 8], [x + 27, y + 1], [x - 2, y + 1]]); fill(img, m, H('#5a2a1a'));
  for (const px of [x, x + 13]) { const pg = new PM().rect(px, y - 7, 12, 7); fill(img, pg, PAPER[2], null); for (let r = 0; r < 3; r++) img.hline(px + 1, px + 10 - (r === 2 ? 4 : 0), y - 6 + r * 2, H('#7a8aa8')); }
  img.vline(x + 12, y - 7, y - 1, PAPER[0]);
  img.line(x + 15, y - 1, x + 29, y - 5, BRASS[2]); img.set(x + 29, y - 5, OUT); img.set(x + 15, y, BRASS[0]);
}
export function mug(img: PImg, x: number, y: number, t: number) {
  shadowUnder(img, x - 1, x + 7, y);
  const m = new PM().rect(x, y - 8, 7, 8); cel(img, m, { tones: P(['#4e6a52', '#6e9070', '#94b892', '#c8e2c0']), sw: 2, lw: 1 });
  img.hline(x + 1, x + 5, y - 7, H('#3a2414'));
  img.set(x + 7, y - 6, OUT); img.set(x + 8, y - 5, OUT); img.set(x + 8, y - 4, OUT); img.set(x + 7, y - 3, OUT);
  for (let k = 0; k < 2; k++) for (let j = 0; j < 9; j++) {
    const a = (t * 0.5 + k * 0.5) % 1, yy = y - 9 - j - Math.round(a * 4), xx = x + 2 + k * 3 + Math.round(Math.sin(j * 0.7 + t * 2 + k * 2));
    if (j < 8 - a * 6) img.blend(xx, yy, WHITE, 0.55 - j * 0.05);
  }
}
function messtin(img: PImg, x: number, y: number) {
  shadowUnder(img, x, x + 15, y);
  const m = new PM().poly([[x, y - 6], [x + 14, y - 6], [x + 15, y - 2], [x + 13, y], [x + 1, y], [x - 1, y - 2]]); cel(img, m, { tones: OLIVE, sw: 2, lw: 1 });
  const br = new PM().ell(x + 6, y - 7, 4, 2.5); cel(img, br, { tones: P(['#9a5420', '#c87a34', '#eaa45a', '#ffd08a']), sw: 1, lw: 1 });
  img.rect(x + 15, y - 5, 4, 1, STEEL[1]);
}
export function sectorMap(img: PImg, x: number, y: number) {
  const m = new PM().poly([[x, y - 10], [x + 40, y - 11], [x + 42, y + 1], [x - 2, y + 2]]); fill(img, m, PAPER[2]);
  for (let i = 1; i < 40; i++) img.set(x + i, y - 5 + Math.round(Math.sin(i * 0.25) * 1.2), H('#3a4a6a'));
  for (let i = 2; i < 40; i += 3) img.set(x + i, y - 8, H('#8aa0c8'));
  for (let a = -0.9; a <= 0.9; a += 0.15) img.set(x + 20 + Math.sin(a) * 9, y - 1 - Math.cos(a) * 6, H('#d03a2a'));
  img.set(x + 20, y - 1, OUT); img.set(x + 21, y - 1, OUT);
  text3(img, 'WN62', x + 2, y - 3, H('#3a2a22'), 0);
  img.line(x + 30, y, x + 39, y - 3, H('#d03a2a')); img.set(x + 30, y, H('#7a1a10'));
}
function ashtray(img: PImg, x: number, y: number, t: number) {
  const m = new PM().ell(x, y - 1.5, 5, 2); cel(img, m, { tones: STEEL, sw: 1, lw: 1 });
  img.hline(x - 2, x + 2, y - 2, STEEL[0]);
  img.line(x, y - 2, x + 6, y - 3, PAPER[3]); img.set(x + 6, y - 3, H('#ff6a1a'));
  for (let j = 0; j < 10; j++) { const xx = x + 7 + Math.round(Math.sin(j * 0.6 + t * 1.5) * (j / 5)), yy = y - 4 - j; img.blend(xx, yy, H('#e8e4f0'), 0.5 - j * 0.04); }
}
export function stickGrenade(img: PImg, x: number, y: number) {
  shadowUnder(img, x, x + 26, y + 1);
  const st = new PM().rect(x + 9, y - 3, 16, 3); cel(img, st, { tones: WOOD, sw: 1, lw: 1 });
  const hd = new PM().rect(x, y - 5, 10, 6); cel(img, hd, { tones: OLIVE, sw: 2, lw: 1 });
  img.set(x + 2, y - 4, OLIVE[3]); img.rect(x + 25, y - 3, 2, 3, STEEL[2]);
}
export function torch(img: PImg, x: number, y: number) {
  shadowUnder(img, x, x + 10, y);
  const m = new PM().rect(x, y - 11, 10, 11); cel(img, m, { tones: OLIVE.map((c) => mix(c, OUT, 0.3)), sw: 2, lw: 1 });
  const l = new PM().ell(x + 5, y - 5, 3, 3); fill(img, l, H('#fff4c0'), STEEL[0]); img.set(x + 4, y - 6, WHITE);
  img.set(x + 2, y - 12, H('#d03a2a')); img.set(x + 7, y - 12, H('#3aa04a'));
}
export function binoCase(img: PImg, x: number, y: number) {
  shadowUnder(img, x, x + 10, y);
  const m = new PM().rect(x, y - 9, 10, 9); cel(img, m, { tones: LEATHER, sw: 2, lw: 1 });
  img.hline(x, x + 9, y - 7, OUT); img.set(x + 5, y - 5, BRASS[2]);
}
function grenadeCrate(img: PImg, x: number, y: number) {
  const lid = new PM().poly([[x + 2, y - 15], [x + 38, y - 15], [x + 37, y - 25], [x + 3, y - 25]]); cel(img, lid, { tones: WOOD.map((c) => mix(c, OUT, 0.45)), sw: 1, lw: 1 });
  for (let i = 0; i < 6; i++) { const g = new PM().rect(x + 3 + i * 6, y - 18, 5, 4); cel(img, g, { tones: OLIVE.map((c) => mix(c, OUT, 0.3)), sw: 1, lw: 1 }); }
  const m = new PM().rect(x, y - 15, 40, 15); cel(img, m, { tones: WOOD.map((c) => mix(c, OUT, 0.3)), sw: 2, lw: 1 });
  img.hline(x + 1, x + 38, y - 8, mix(WOOD[5], OUT, 0.3));
  text3(img, '24 STG', x + 20 - text3W('24 STG') / 2, y - 14, H('#c8a070'));
}
export function jerrycan(img: PImg, x: number, y: number) {
  const m = new PM().rect(x, y - 22, 16, 22); cel(img, m, { tones: OLIVE.map((c) => mix(c, OUT, 0.3)), sw: 2, lw: 1 });
  img.line(x + 3, y - 19, x + 12, y - 3, mix(OLIVE[3], OUT, 0.3)); img.line(x + 12, y - 19, x + 3, y - 3, mix(OLIVE[3], OUT, 0.3));
  for (let i = 0; i < 3; i++) { img.rect(x + 2 + i * 4, y - 25, 3, 3, OUT); img.set(x + 3 + i * 4, y - 24, mix(OLIVE[1], OUT, 0.3)); }
}

// ---------------------------------------------------------------- the picture
export type PxLookoutOpts = { fire?: boolean; noMan?: boolean };
export function lookoutPX(img: PImg, t: number, o: PxLookoutOpts = {}) {
  const fire = o.fire ?? true;
  const ph = (t + 1.3) % 5.2;
  const flash = fire && ph < 0.4 ? (0.4 - ph) * 0.6 : 0;
  outside(img, t, fire);
  room(img, flash);
  lamp(img, t);
  calendar(img);
  chart(img);
  crates(img);
  rifle(img);
  table(img);
  scope(img);
  ammoCan(img, 124, 118, 20, 13);
  binoCase(img, 168, 120);
  phone(img, 184, 122);
  logbook(img, 232, 120);
  mug(img, 268, 121, t);
  messtin(img, 284, 122);
  sectorMap(img, 146, 134);
  ashtray(img, 200, 134, t);
  stickGrenade(img, 216, 134);
  torch(img, 252, 135);
  grenadeCrate(img, 132, 168);
  ammoCan(img, 186, 168, 20, 13, true);
  ammoCan(img, 210, 168, 20, 13, true);
  jerrycan(img, 252, 168);
  if (!o.noMan) sprite(img, SENTRY_BINO, 70, FLOOR - SENTRY_BINO.length, SENTRY_C);
  // dust drifting in the lamp light
  for (let k = 0; k < 10; k++) {
    const x = LAMP[0] - 40 + ((k * 23 + t * 2) % 80), y = 12 + ((k * 17 + t * 1.2) % 60);
    if (lampD(x, y) < 50) img.blend(x, y, H('#fff0c0'), 0.7);
  }
  void clamp01; void PW;
}

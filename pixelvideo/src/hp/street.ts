// Test scene: a Whitechapel street at night, drawn into the 480x270 hand-placed frame.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { CONSTABLE, DOOR, LAMP, MAN, MAN_STILL, WINDOW_BLIND, WINDOW_DARK, WINDOW_LIT, WOMAN, text, textW } from './sprites';

const BRK: Col[] = ['brk0', 'brk1', 'brk2', 'brk3', 'brk4', 'brk5', 'brk6'];
const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
export const PAVE = 206; // foot of the house walls

// ---------------------------------------------------------------- sky
export function sky(f: Frame, t: number, camX: number) {
  const bands: [number, Col][] = [[0, 'sky0'], [34, 'sky1'], [66, 'sky2'], [92, 'sky3'], [114, 'sky4']];
  for (let y = 0; y < 150; y++) {
    let b = 0;
    for (let i = 0; i < bands.length; i++) if (y >= bands[i][0]) b = i;
    for (let x = 0; x < W; x++) {
      let k = bands[b][1];
      // the single checkered row where one band meets the next
      // a three-row ordered blend where one band meets the next (25%, 50%, 75%)
      if (b + 1 < bands.length) {
        const r = y - (bands[b + 1][0] - 3);
        const B4 = [[0, 2], [3, 1]][y % 2][x % 2];
        if (r >= 0 && B4 < r + 1) k = bands[b + 1][1];
      }
      f.c[y * W + x] = k;
    }
  }
  // stars: fixed, a few twinkle as a plus shape
  for (let i = 0; i < 46; i++) {
    const x = Math.floor(hash(i, 1, 7) * 560 - camX * 0.05) % W, y = Math.floor(hash(i, 2, 7) * 80);
    if (x < 0) continue;
    const tw = hash(i, Math.floor(t * 2 + i), 3) < 0.12;
    f.set(x, y, hash(i, 3, 7) < 0.4 ? 'star' : 'sky4', true);
    if (i % 9 === 0 && !tw) { f.set(x - 1, y, 'sky3', true); f.set(x + 1, y, 'sky3', true); f.set(x, y - 1, 'sky3', true); f.set(x, y + 1, 'sky3', true); }
  }
  // moon with its craters; the dark limb is on the lower left
  const mx = 424 - (camX % 1000) * 0.08, my = 26;
  for (let y = -11; y <= 11; y++)
    for (let x = -11; x <= 11; x++) {
      const d = Math.hypot(x, y);
      if (d > 10.6) continue;
      let k: Col = 'moon';
      if (Math.hypot(x + 3.2, y - 3.2) > 11.2) k = 'moonS';
      if (Math.hypot(x + 5, y - 5) > 13.4) k = 'moonD';
      f.set(mx + x, my + y, k, true);
    }
  for (const [cx, cy] of [[2, -4], [3, -3], [-3, 1], [-2, 1], [-3, 2], [4, 3], [1, 5], [-6, -2]] as const) f.set(mx + cx, my + cy, 'moonS', true);
  // two long thin clouds drifting across the moon; the edges nearest the moon are silvered
  const cloud = (cx: number, cy: number, len: number) => {
    const rows = [[len * 0.25, len * 0.6], [0, len], [len * 0.15, len * 0.85]];
    rows.forEach(([a, b], j) => {
      for (let x = Math.round(a); x < b; x++) {
        const X = Math.round(cx + x), Y = cy + j;
        const near = Math.hypot(X - mx, Y - my) < 26;
        f.set(X, Y, j === 0 ? (near ? 'halo2' : 'sky4') : near ? 'halo1' : 'sky3', true);
      }
    });
  };
  cloud(330 + t * 2.2 - camX * 0.1, 44, 70);
  cloud(420 + t * 1.4 - camX * 0.1, 26, 46);
  cloud(40 + t * 1.8 - camX * 0.1, 58, 90);
  cloud(190 + t * 1.2 - camX * 0.1, 18, 60);
}

// ---------------------------------------------------------------- the far skyline and the church spire
export function skyline(f: Frame, camX: number) {
  const ox = -camX * 0.35;
  // back row of roofs, chimneys and a church
  const far = (x0: number, x1: number, y: number, k: Col) => { for (let x = x0; x < x1; x++) f.vline(Math.round(x + ox), y, 149, k); };
  for (let i = Math.floor((camX * 0.35 - 60) / 34); i < Math.floor((camX * 0.35 + 520) / 34); i++) {
    const x = i * 34 + Math.floor(hash(i, 4) * 8);
    const w = 22 + Math.floor(hash(i, 9) * 24), y = 100 + Math.floor(hash(i, 8) * 14);
    far(x, x + w, y, 'far1');
    // ridge and a chimney or two
    if (hash(i, 7) < 0.7) { const c = x + 3 + Math.floor(hash(i, 6) * (w - 8)); far(c, c + 4, y - 6, 'far1'); far(c + 1, c + 2, y - 8, 'far1'); }
    for (let k = 0; k < 2; k++) if (hash(i, 10 + k) < 0.35) f.set(Math.round(x + ox + 3 + hash(i, 12 + k) * (w - 6)), y + 5 + k * 6, 'farWin', true);
  }
  // a tall church on the left: tower, two stages, needle spire
  const sx = 150 + ox;
  const col: Col = 'far1';
  for (let y = 70; y < 150; y++) f.hline(Math.round(sx - 9), Math.round(sx + 9), y, col);
  for (let y = 56; y < 70; y++) f.hline(Math.round(sx - 7), Math.round(sx + 7), y, col);
  for (let y = 46; y < 56; y++) f.hline(Math.round(sx - 5), Math.round(sx + 5), y, col);
  for (let y = 8; y < 46; y++) { const hw = Math.floor((y - 8) / 9); f.hline(Math.round(sx - hw), Math.round(sx + hw), y, col); }
  f.set(sx, 6, col); f.set(sx, 5, col); f.hline(Math.round(sx - 1), Math.round(sx + 1), 6, col);
  // moonlit right-hand edges
  for (let y = 70; y < 150; y++) f.set(sx + 9, y, 'far2');
  for (let y = 56; y < 70; y++) f.set(sx + 7, y, 'far2');
  for (let y = 46; y < 56; y++) f.set(sx + 5, y, 'far2');
  for (let y = 17; y < 46; y++) f.set(sx + Math.floor((y - 8) / 9), y, 'far2');
  // clock face and belfry openings
  for (const [cx, cy] of [[0, 62], [-1, 62], [1, 62], [0, 61], [0, 63]] as const) f.set(sx + cx, cy, 'far2');
  for (const dx of [-5, -2, 2, 5]) { f.vline(sx + dx, 76, 82, 'far0'); }
  // a nearer row, darker, cutting across the base of the tower
  const ox2 = -camX * 0.55;
  for (let i = Math.floor((camX * 0.55 - 80) / 46); i < Math.floor((camX * 0.55 + 540) / 46); i++) {
    const x = i * 46 + Math.floor(hash(i, 4, 2) * 10);
    const w = 30 + Math.floor(hash(i + 40, 9) * 30), y = 112 + Math.floor(hash(i + 40, 8) * 12);
    for (let xx = x; xx < x + w; xx++) f.vline(Math.round(xx + ox2), y, 149, 'far0');
    // a sloping roof edge on some
    if (hash(i, 5) < 0.5) for (let k = 0; k < 6; k++) f.hline(Math.round(x + ox2 + k), Math.round(x + ox2 + w - 1 - k), y - 1 - k, 'far0');
    if (hash(i, 7) < 0.5) { const c = Math.round(x + ox2 + 4 + hash(i, 6) * (w - 10)); for (let k = 0; k < 4; k++) f.vline(c + k, y - 13, y, 'far0'); }
    if (hash(i, 11) < 0.5) f.rect(Math.round(x + ox2 + 5 + hash(i, 12) * (w - 10)), y + 8, 2, 2, 'farWin', true);
  }
}

// ---------------------------------------------------------------- walls
export function bricks(f: Frame, x0: number, y0: number, x1: number, y1: number, base: number, seed: number) {
  for (let y = y0; y < y1; y++) {
    const course = Math.floor(y / 3), inCourse = y % 3;
    for (let x = x0; x < x1; x++) {
      const bx = x + (course % 2) * 3;
      const brick = Math.floor(bx / 6);
      let b = base;
      // soot under the cornice: one step darker, with a checkered edge
      if (y < y0 + 9 || (y === y0 + 9 && (x + y) % 2 === 0)) b -= 1;
      if (inCourse === 2 || bx % 6 === 5) { f.set(x, y, BRK[Math.max(0, b - 1)]); continue; }
      const h = hash(brick, course, seed);
      if (h < 0.07) b += 1; else if (h < 0.12) b -= 1;
      f.set(x, y, BRK[Math.max(0, Math.min(6, b))]);
    }
  }
}
export function stucco(f: Frame, x0: number, y0: number, x1: number, y1: number) {
  for (let y = y0; y < y1; y++)
    for (let x = x0; x < x1; x++) {
      let k: Col = 'stn2';
      if (y < y0 + 9 || (y === y0 + 9 && (x + y) % 2 === 0)) k = 'stn1';
      // lined out like blocks of stone
      if ((y - y0) % 9 === 8 || ((x + (Math.floor((y - y0) / 9) % 2) * 9) % 18 === 0 && y > 140)) k = 'stn1';
      f.set(x, y, k);
    }
}
export function cornice(f: Frame, x0: number, x1: number, y: number) {
  f.hline(x0 - 1, x1, y, 'stn3');
  f.hline(x0 - 1, x1, y + 1, 'stn2');
  for (let x = x0; x < x1; x += 2) f.set(x, y + 2, 'stn2');
  for (let x = x0 + 1; x < x1; x += 2) f.set(x, y + 2, 'stn0');
  f.hline(x0, x1 - 1, y + 3, 'stn0');
}
export function stringCourse(f: Frame, x0: number, x1: number, y: number) {
  f.hline(x0, x1 - 1, y, 'stn3');
  f.hline(x0, x1 - 1, y + 1, 'stn1');
}
export function roof(f: Frame, x0: number, x1: number, top: number, chimneys: number[], dormers: { x: number; lit: boolean }[], t: number) {
  // slates seen from the street, a ridge catching the moon
  for (let y = top - 12; y < top; y++) {
    const j = y - (top - 12);
    for (let x = x0; x < x1; x++) {
      let k: Col = 'sla0';
      if (j === 0) k = 'sla3';
      else if (j === 1) k = 'sla2';
      else if (j % 3 === 1) k = 'sla1';
      else if ((x + (Math.floor(j / 3) % 2) * 2) % 4 === 0) k = 'sla1';
      f.set(x, y, k);
    }
  }
  for (const d of dormers) {
    const y = top - 11;
    for (let j = -3; j < 0; j++) f.hline(d.x + 2 + j, d.x + 8 - j, y + j, j === -3 ? 'sla3' : 'sla1');
    f.rect(d.x, y, 11, 10, 'stn1');
    f.vline(d.x + 10, y, y + 9, 'stn2');
    f.rect(d.x + 2, y + 2, 7, 7, d.lit ? 'wm2' : 'gl0', d.lit);
    if (d.lit) { f.rect(d.x + 3, y + 3, 5, 5, 'wm3', true); f.vline(d.x + 5, y + 2, y + 8, 'wd1'); }
    else { f.set(d.x + 6, y + 3, 'gl2'); f.set(d.x + 7, y + 4, 'gl2'); f.vline(d.x + 5, y + 2, y + 8, 'stn1'); }
  }
  // chimney stacks with pots, and smoke drifting away from the moon
  chimneys.forEach((cx, n) => {
    const y0 = top - 30;
    bricks(f, cx, y0 + 3, cx + 14, top - 11, 1, 77 + n);
    f.vline(cx + 13, y0 + 3, top - 12, 'brk3');
    f.hline(cx - 1, cx + 14, y0 + 1, 'stn2'); f.hline(cx - 1, cx + 14, y0 + 2, 'stn0'); f.hline(cx - 1, cx + 14, y0, 'stn3');
    for (let p = 0; p < 3; p++) {
      const px = cx + 1 + p * 4;
      f.rect(px, y0 - 5, 3, 5, 'wd3'); f.vline(px + 2, y0 - 5, y0 - 1, 'wd4'); f.hline(px - 1 + 1, px + 2, y0 - 6, 'wd4');
      if (p === 1 && (cx * 7 + n) % 3 !== 0) smoke(f, px + 1, y0 - 8, t, n * 3 + p);
    }
  });
}
const PUFFS = [
  spr(['.a.', 'aba', '.a.'], { a: 'sky3', b: 'halo1' }),
  spr(['.aa.', 'abba', 'abba', '.aa.'], { a: 'sky3', b: 'halo1' }),
  spr(['..aaa.', '.abbba', 'abbbba', 'abbba.', '.aaa..'], { a: 'sky2', b: 'sky3' }),
  spr(['..aa..', '.aaaa.', 'aaaaaa', '.aaaa.'], { a: 'sky2' }),
];
export function smoke(f: Frame, x: number, y: number, t: number, seed: number) {
  // a short, lazy plume: three puffs that swell and thin out as they rise
  for (let i = 0; i < 3; i++) {
    const u = (t * 0.16 + i / 3 + hash(seed, 1)) % 1;
    const s = PUFFS[Math.min(3, 1 + Math.floor(u * 3))];
    if (u > 0.85 && (Math.floor(t * 8) + i) % 2) continue;
    draw(f, s, Math.round(x - s.w / 2 - u * 12 + Math.sin(u * 5 + seed) * 1.5), Math.round(y - u * 18 - s.h / 2), {});
  }
}

// ---------------------------------------------------------------- shopfronts and signs
const PAINT: Record<string, Col[]> = { grn: ['grn0', 'grn1', 'grn2', 'grn3', 'grn4'], mr: ['mr0', 'mr1', 'mr2', 'mr3', 'mr3'], wd: ['wd0', 'wd1', 'wd2', 'wd3', 'wd4'] };
export function shopfront(f: Frame, x: number, w: number, h: number, name: string, paint: string, kind: 'coffee' | 'pawn', t: number) {
  const P = PAINT[paint];
  const y1 = PAVE, y0 = y1 - h;
  // cornice and fascia with sign-written gold letters
  f.hline(x - 2, x + w + 1, y0, 'stn3'); f.hline(x - 2, x + w + 1, y0 + 1, 'stn2'); f.hline(x - 1, x + w, y0 + 2, 'stn0');
  f.rect(x, y0 + 3, w, 10, P[1]);
  f.hline(x, x + w - 1, y0 + 3, P[0]); f.hline(x, x + w - 1, y0 + 12, P[0]);
  f.hline(x + 5, x + w - 6, y0 + 4, P[2]); f.hline(x + 5, x + w - 6, y0 + 11, P[2]);
  text(f, x + Math.round((w - textW(name)) / 2), y0 + 6, name, 'gold');
  // pilasters with console brackets
  for (const px of [x, x + w - 5]) {
    f.rect(px, y0 + 3, 5, h - 3, P[2]);
    f.vline(px + 1, y0 + 13, y1 - 1, P[3]); f.vline(px + 4, y0 + 13, y1 - 1, P[0]);
    f.rect(px, y0 + 3, 5, 3, 'stn3'); f.rect(px + 1, y0 + 6, 3, 4, 'stn2'); f.set(px + 2, y0 + 10, 'stn2'); f.hline(px, px + 4, y0 + 2, 'stn2');
    f.rect(px, y1 - 3, 5, 3, P[0]);
  }
  const ix0 = x + 5, ix1 = x + w - 5; // the opening between the pilasters
  // recessed door on the right of the opening
  const dw = 15, dx = ix1 - dw;
  f.rect(dx, y0 + 13, dw, h - 13, P[0]);
  f.rect(dx + 2, y0 + 15, dw - 4, 14, 'wm2', true); f.rect(dx + 3, y0 + 16, dw - 6, 12, 'wm3', true); f.vline(dx + 7, y0 + 15, y0 + 28, P[0]);
  f.rect(dx + 2, y0 + 30, dw - 4, h - 32, P[1]);
  for (let y = y0 + 33; y < y1 - 3; y += 9) { f.rect(dx + 3, y, 4, 6, P[2]); f.rect(dx + 8, y, 4, 6, P[2]); f.vline(dx + 6, y, y + 5, P[0]); f.vline(dx + 11, y, y + 5, P[0]); }
  f.set(dx + 3, y0 + 38, 'gold');
  f.hline(dx - 1, dx + dw, y1 - 1, 'stn3');
  // the window: transom lights, big glazing, sill, stallriser
  const gx0 = ix0, gx1 = dx - 1;
  const gw = gx1 - gx0;
  f.rect(gx0, y0 + 13, gw, h - 13, P[0]);
  const top = y0 + 14, sill = y1 - 13;
  // transom lights
  for (let xx = gx0 + 1; xx < gx1 - 1; xx++) for (let y = top; y < top + 4; y++) f.set(xx, y, (xx - gx0) % 7 === 0 ? P[0] : y === top ? 'wm2' : 'wm3', true);
  f.hline(gx0, gx1 - 1, top + 4, P[0]);
  const g0 = top + 5;
  // main lights, divided in three
  const thirds = [gx0 + 1, gx0 + Math.round(gw / 3), gx0 + Math.round((2 * gw) / 3), gx1 - 1];
  for (let y = g0; y < sill; y++) for (let xx = gx0 + 1; xx < gx1 - 1; xx++) f.set(xx, y, kind === 'coffee' ? 'wm3' : 'wm2', true);
  if (kind === 'coffee') {
    // hanging lamps
    for (const lx of [gx0 + Math.round(gw / 6), gx0 + Math.round(gw / 2), gx0 + Math.round((5 * gw) / 6)]) {
      f.vline(lx, g0, g0 + 3, 'wm1');
      f.hline(lx - 2, lx + 2, g0 + 4, 'wm1'); f.hline(lx - 3, lx + 3, g0 + 5, 'wm1');
      f.hline(lx - 1, lx + 1, g0 + 6, 'wm6'); f.set(lx, g0 + 7, 'wm5');
      for (let y = g0 + 6; y < g0 + 10; y++) for (let xx = lx - 4; xx <= lx + 4; xx++) if (Math.abs(xx - lx) + (y - g0 - 6) < 5 && f.get(xx, y) === 'wm3') f.set(xx, y, 'wm4', true);
    }
    // heads and hats of people sitting inside, above the cafe curtains
    const cy = g0 + 13;
    const heads = [gx0 + 8, gx0 + 19, gx0 + 37, gx0 + 50, gx0 + 66];
    heads.forEach((hx, n) => {
      if (hx > gx1 - 4) return;
      const bob = Math.floor(t * 0.7 + n * 1.3) % 4 === 0 ? 1 : 0;
      const hy = cy - 5 + bob;
      f.rect(hx, hy + 2, 4, 4, 'wm1', true); f.rect(hx - 1, hy + 5, 6, 3, 'wm1', true);
      if (n % 2 === 0) { f.rect(hx, hy - 1, 4, 3, 'wm0', true); f.hline(hx - 1, hx + 4, hy + 1, 'wm0'); }
    });
    // brass rail and the curtains, pleated
    f.hline(gx0 + 1, gx1 - 2, cy, 'gold');
    for (let y = cy + 1; y < sill; y++) for (let xx = gx0 + 1; xx < gx1 - 1; xx++) f.set(xx, y, (xx - gx0) % 3 === 0 ? 'cur2' : y > sill - 3 ? 'cur0' : 'cur1', true);
  } else {
    // shelves of pledged goods: clocks, boots, jugs, bundles, a fiddle
    const items = [
      spr(['.ggg.', 'gcccg', 'gcbcg', 'gcccg', '.ggg.'], { g: 'gold', c: 'cream', b: 'out' }),
      spr(['.bb.', '.bb.', '.bb.', 'bbbb'], { b: 'wd1' }),
      spr(['.ww.', 'wwww', 'wwww', '.ww.'], { w: 'wh1' }),
      spr(['sss', 'sts', 'sss'], { s: 'sh1', t: 'sh2' }),
      spr(['.d.', 'ddd', '.d.', 'ddd', 'ddd'], { d: 'wd3' }),
      spr(['mmmm', 'mnnm', 'mmmm'], { m: 'stn4', n: 'stn5' }),
    ];
    for (let r = 0; r < 3; r++) {
      const sy = g0 + 8 + r * 9;
      if (sy >= sill) break;
      f.hline(gx0 + 1, gx1 - 2, sy, 'wm1');
      for (let xx = gx0 + 3, n = 0; xx < gx1 - 6; n++) {
        const it = items[Math.floor(hash(n, r, 21) * items.length)];
        draw(f, it, xx, sy - it.h, {});
        for (let j = 0; j < it.h; j++) for (let i = 0; i < it.w; i++) { const k = f.get(xx + i, sy - it.h + j); if (k) f.set(xx + i, sy - it.h + j, k, true); }
        xx += it.w + 2 + Math.floor(hash(n, r, 22) * 3);
      }
    }
  }
  for (const mx of thirds.slice(1, 3)) f.vline(mx, g0, sill - 1, P[0]);
  f.hline(gx0, gx1 - 1, sill, 'stn3'); f.hline(gx0, gx1 - 1, sill + 1, 'stn1');
  // stallriser panel
  f.rect(gx0, sill + 2, gw, y1 - sill - 2, P[1]);
  f.rect(gx0 + 3, sill + 4, gw - 6, y1 - sill - 7, P[2]);
  f.hline(gx0 + 3, gx1 - 4, sill + 4, P[3]); f.vline(gx0 + 3, sill + 4, y1 - 4, P[3]);
  f.hline(gx0, gx1 - 1, y1 - 1, P[0]);
  return { cx: (gx0 + gx1) / 2, w: gw };
}
export function pawnBalls(f: Frame, x: number, y: number) {
  f.hline(x, x + 13, y, 'ir2'); f.hline(x, x + 13, y + 1, 'ir1'); f.vline(x, y - 2, y + 4, 'ir1');
  for (let k = 0; k < 4; k++) f.set(x + 2 + k, y + 2 + k, 'ir1');
  const ball = (bx: number, by: number) => {
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (i * i + j * j <= 5) f.set(bx + i, by + j, i + j > 1 ? 'goldD' : 'gold');
    f.set(bx - 1, by - 1, 'cream');
  };
  f.vline(x + 7, y + 2, y + 5, 'ir1'); f.vline(x + 11, y + 2, y + 9, 'ir1'); f.vline(x + 9, y + 2, y + 13, 'ir1');
  ball(x + 7, y + 8); ball(x + 12, y + 11); ball(x + 9, y + 15);
}
export function board(f: Frame, x: number, y: number, s: string) {
  const w = textW(s) + 8;
  f.rect(x, y, w, 11, 'wd1'); f.hline(x, x + w - 1, y, 'wd3'); f.hline(x, x + w - 1, y + 10, 'wd0'); f.vline(x, y, y + 10, 'wd2'); f.vline(x + w - 1, y, y + 10, 'wd0');
  f.vline(x + 3, y - 4, y - 1, 'ir1'); f.vline(x + w - 4, y - 4, y - 1, 'ir1');
  text(f, x + 4, y + 3, s, 'cream');
}
export function notice(f: Frame, x: number, y: number) {
  const w = 31, h = 38;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    if (j > h - 6 && i > w - (h - j) * 2) continue; // torn corner
    f.set(x + i, y + j, i === 0 || j === 0 ? 'cream' : i === w - 1 || j === h - 1 ? 'creamD' : 'cream');
  }
  f.vline(x + w, y + 1, y + h - 6, 'brk0');
  text(f, x + 4, y + 3, 'POLICE', 'out');
  text(f, x + 4, y + 10, 'NOTICE', 'out');
  for (let j = 0; j < 6; j++) {
    const y2 = y + 18 + j * 3;
    const len = j === 5 ? 12 : 23 - Math.floor(hash(j, 4) * 5);
    for (let i = 0; i < len; i++) if (hash(i, j, 5) > 0.2) f.set(x + 4 + i, y2, 'stn3');
  }
  // an older bill beneath, peeling
  for (let j = 0; j < 10; j++) for (let i = 0; i < 8; i++) if (i + j < 14) f.set(x - 8 + i, y + 22 + j, j % 3 === 0 ? 'creamD' : 'stn4');
}

// ---------------------------------------------------------------- the archway into a court
export function archway(f: Frame, x: number, w: number, t: number) {
  const y1 = PAVE, top = 158, r = w / 2;
  const cx = x + r;
  // the dark passage, a far glimmer of the court and its lamp
  for (let y = top - r; y < y1; y++) for (let xx = x; xx < x + w; xx++) {
    if (y < top && Math.hypot(xx + 0.5 - cx, y + 0.5 - top) > r) continue;
    f.set(xx, y, y > y1 - 8 ? 'cb1' : 'mor0');
  }
  f.rect(cx - 4, top + 6, 8, y1 - top - 14, 'mor1');
  f.rect(cx - 3, top + 10, 6, y1 - top - 18, 'brk0');
  f.set(cx + 1, top + 12, 'wm2', true); f.set(cx + 1, top + 13, 'wm1', true);
  f.hline(x, x + w - 1, y1 - 8, 'cb0');
  // stone ring and keystone
  for (let a = 0; a <= Math.PI; a += 0.01) {
    for (let d = r; d < r + 3; d++) {
      const X = Math.round(cx - 0.5 + Math.cos(a) * d), Y = Math.round(top - Math.sin(a) * d);
      const seg = Math.floor(a / (Math.PI / 9));
      f.set(X, Y, d >= r + 2 ? 'stn1' : seg % 2 ? 'stn2' : 'stn3');
    }
  }
  f.rect(Math.round(cx) - 2, top - r - 4, 5, 5, 'stn3'); f.hline(Math.round(cx) - 2, Math.round(cx) + 2, top - r, 'stn1');
  for (const sx of [x - 3, x + w]) { f.rect(sx, top, 3, y1 - top, 'stn2'); f.vline(sx + (sx < cx ? 2 : 0), top, y1 - 1, 'stn1'); }
  return { cx, top, r };
}

// ---------------------------------------------------------------- pavement, kerb, cobbles, puddles
export function street(f: Frame, camX: number, lampXs: number[]) {
  // flagstones, two rows, joints staggered
  for (let y = PAVE; y < 222; y++) {
    const row = y < 214 ? 0 : 1, ry = row ? y - 214 : y - PAVE;
    for (let X = 0; X < W; X++) {
      const wx = X + camX;
      const bx = wx + row * 11;
      const slab = Math.floor(bx / 22);
      let k: Col = hash(slab, row, 31) < 0.25 ? 'pv1' : hash(slab, row, 31) > 0.85 ? 'pv3' : 'pv2';
      if (ry === 0 || bx % 22 === 0) k = 'pv0';
      else if (ry === 1) k = k === 'pv1' ? 'pv2' : 'pv3';
      if (y === PAVE) k = 'pv0';
      f.c[y * W + X] = k;
    }
  }
  // kerb and gutter
  for (let X = 0; X < W; X++) {
    const wx = X + camX;
    const joint = wx % 34 === 0;
    f.c[222 * W + X] = joint ? 'stn1' : 'stn4';
    f.c[223 * W + X] = joint ? 'stn0' : 'stn2';
    f.c[224 * W + X] = joint ? 'stn0' : 'stn2';
    f.c[225 * W + X] = 'stn0';
    f.c[226 * W + X] = 'cb0';
    f.c[227 * W + X] = hash(wx, 227, 3) < 0.06 ? 'gl2' : 'cb0';
  }
  // setts: rows grow taller towards the viewer
  let y = 228, r = 0;
  const hs = [3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7];
  while (y < H) {
    const h = hs[Math.min(r, hs.length - 1)];
    const sw = Math.round(h * 1.9);
    const off = (r % 2) * Math.round(sw / 2);
    for (let j = 0; j < h; j++) for (let X = 0; X < W; X++) {
      const wx = X + camX + off;
      const n = Math.floor(wx / sw), i = wx - n * sw;
      let k: Col;
      if (j === h - 1 || i === sw - 1) k = 'cb0';
      else {
        const v = hash(n, r, 41);
        const body: Col = v < 0.45 ? 'cb1' : 'cb2';
        if (j === 0 && i > 0 && i < Math.ceil(sw * 0.6)) k = body === 'cb1' ? 'cb2' : 'cb3';
        else if (j === h - 2 && h > 3) k = 'cb0';
        else k = body;
        if (i === 0 && j > 0) k = 'cb1';
        // rounded corners make them read as setts, not bricks
        if ((j === 0 || j === h - 2) && (i === 0 || i === sw - 2)) k = 'cb0';
        // the odd wet stone catches a glint
        if (j === 0 && i === 2 && hash(n, r, 43) < 0.18) k = 'cb5';
      }
      if (y + j < H) f.c[(y + j) * W + X] = k;
    }
    y += h; r++;
  }
  // puddles hold the sky and the lamps
  const puddles = [[112, 246, 30, 5], [294, 257, 40, 7], [520, 239, 22, 4]];
  const kk = Math.floor(camX / 560);
  for (const [px0, py, rx, ry] of [...puddles, ...puddles.map(([a, b, c, d]) => [a + 560, b, c, d])].map(([a, b, c, d]) => [a + kk * 560, b, c, d])) {
    const px = px0;
    for (let yy = py - ry; yy <= py + ry; yy++) {
      // ragged edges: each row of the puddle has its own ends
      const row = yy - (py - ry);
      const half = rx * Math.sqrt(Math.max(0, 1 - ((yy - py) / (ry + 0.5)) ** 2));
      const a = Math.round(px - half + (hash(row, px, 51) - 0.5) * 6), b = Math.round(px + half + (hash(row, px, 52) - 0.5) * 6);
      for (let X = 0; X < W; X++) {
      const wx = X + camX;
      if (wx < a || wx > b) continue;
      let k: Col = 'gl1';
      if (row === 2 || row === 4) k = hash(Math.floor(wx / 5), row, 53) < 0.5 ? 'gl2' : 'gl1';
      if (row === 0 && hash(wx, py, 54) < 0.6) k = 'cb3';
      for (const lx of lampXs) {
        const dx = Math.abs(wx - lx);
        const w2 = Math.max(0, 3 - Math.floor(row / 2));
        if (row > 0 && row % 2 === 1 && dx <= w2) k = dx === 0 ? 'wm5' : dx <= 1 ? 'wm4' : 'wm2';
      }
      f.c[yy * W + X] = k;
      if (k === 'wm5' || k === 'wm4' || k === 'wm2') f.nolight[yy * W + X] = 1;
      }
    }
  }
}

// ---------------------------------------------------------------- the scene
export type { Scene } from './kit';
import type { Scene } from './kit';
export const WORLD = 560;

// one block of the terrace; the street repeats it every WORLD pixels
function terrace(f: Frame, t: number) {
  // B1: a coffee house, two storeys and an attic
  const b1 = { x0: 0, x1: 120, top: 90 };
  roof(f, b1.x0, b1.x1, b1.top, [4, 98], [{ x: 50, lit: false }], t);
  bricks(f, b1.x0, b1.top + 4, b1.x1, PAVE, 2, 1);
  cornice(f, b1.x0, b1.x1, b1.top);
  stringCourse(f, b1.x0, b1.x1, 140);
  [14, 52, 90].forEach((x, i) => draw(f, i === 1 ? WINDOW_LIT : WINDOW_DARK, x, 108));
  const shop1 = shopfront(f, 6, 108, 56, 'COFFEE HOUSE', 'grn', 'coffee', t);

  // B2: a three-storey common lodging house, soot-black
  const b2 = { x0: 120, x1: 250, top: 56 };
  roof(f, b2.x0, b2.x1, b2.top, [120, 236], [{ x: 156, lit: true }, { x: 200, lit: false }], t);
  bricks(f, b2.x0, b2.top + 4, b2.x1, PAVE, 1, 2);
  f.vline(b2.x0, b2.top, PAVE - 1, 'mor0');
  cornice(f, b2.x0, b2.x1, b2.top);
  stringCourse(f, b2.x0, b2.x1, 98); stringCourse(f, b2.x0, b2.x1, 140);
  const blindOn = Math.floor(t / 2.7) % 3 !== 2;
  [131, 165, 199, 230].forEach((x, i) => draw(f, i === 2 ? WINDOW_LIT : WINDOW_DARK, x, 68));
  [131, 165, 199, 230].forEach((x, i) => draw(f, i === 1 ? (blindOn ? WINDOW_BLIND : WINDOW_DARK) : i === 3 ? WINDOW_LIT : WINDOW_DARK, x, 108));
  draw(f, DOOR, 134, PAVE - DOOR.h);
  [160, 196].forEach((x, i) => draw(f, i === 0 ? WINDOW_LIT : WINDOW_DARK, x, 158));
  board(f, 158, 146, 'LODGINGS 4D');
  f.rect(131, PAVE - 1, 21, 1, 'stn3');

  // B3: two-storey houses with an archway into a court
  const b3 = { x0: 250, x1: 372, top: 92 };
  roof(f, b3.x0, b3.x1, b3.top, [312], [{ x: 340, lit: false }], t);
  bricks(f, b3.x0, b3.top + 4, b3.x1, PAVE, 2, 3);
  f.vline(b3.x0, b3.top, PAVE - 1, 'brk0');
  cornice(f, b3.x0, b3.x1, b3.top);
  stringCourse(f, b3.x0, b3.x1, 144);
  [262, 300, 342].forEach((x, i) => draw(f, i === 2 ? WINDOW_LIT : WINDOW_DARK, x, 108));
  const arch = archway(f, 260, 22, t);
  draw(f, DOOR, 307, PAVE - DOOR.h, { swap: { P: 'mr1', p: 'mr0', q: 'mr2' } });
  draw(f, WINDOW_DARK, 333, 158);
  draw(f, WINDOW_DARK, 352, 158);

  // B4: a stuccoed pawnbroker's, three storeys
  const b4 = { x0: 372, x1: 470, top: 70 };
  roof(f, b4.x0, b4.x1, b4.top, [372, 454], [], t);
  stucco(f, b4.x0, b4.top + 4, b4.x1, PAVE);
  cornice(f, b4.x0, b4.x1, b4.top);
  stringCourse(f, b4.x0, b4.x1, 100); stringCourse(f, b4.x0, b4.x1, 140);
  [382, 414, 446].forEach((x) => draw(f, WINDOW_DARK, x, 76));
  [382, 414, 446].forEach((x, i) => draw(f, i === 0 ? WINDOW_LIT : WINDOW_DARK, x, 112));
  shopfront(f, 376, 90, 54, 'PAWNBROKER', 'mr', 'pawn', t);
  pawnBalls(f, 456, 140);

  // B5: brick again, with the police notice pasted up
  const b5 = { x0: 470, x1: 560, top: 94 };
  roof(f, b5.x0, b5.x1, b5.top, [530], [], t);
  bricks(f, b5.x0, b5.top + 4, b5.x1, PAVE, 2, 5);
  f.vline(b5.x0, b5.top, PAVE - 1, 'brk1');
  cornice(f, b5.x0, b5.x1, b5.top);
  stringCourse(f, b5.x0, b5.x1, 146);
  [484, 526].forEach((x) => draw(f, WINDOW_DARK, x, 108));
  notice(f, 478, 160);
  draw(f, DOOR, 538, PAVE - DOOR.h, { swap: { P: 'wd2', p: 'wd1', q: 'wd3' } });
  return { shop1, arch };
}

// People on the street. x is in world pixels; v in pixels a second (negative walks left).
export type Walker = { kind: 'w' | 'm' | 'c' | 'v' | 'cs'; x0: number; v: number; y: number; swap?: Record<string, Col>; ph?: number };
const LANTERN = spr(['.o.', 'oYo', 'oZo', 'ooo'], { o: 'ir1', Y: 'wm4', Z: 'wm6' }, 'YZ');
export function walkers(f: Frame, t: number, list: Walker[], lamps: Lamp[], camX: number) {
  const sorted = list.slice().sort((a, b) => a.y - b.y);
  for (const w of sorted) {
    const x = Math.round(w.x0 + w.v * t), flip = w.v < 0;
    const ph = w.ph ?? 0;
    let sp;
    if (w.kind === 'w') sp = WOMAN[Math.floor(t / 0.26 + ph) % 2];
    else if (w.kind === 'cs') sp = CONSTABLE[4];
    else if (w.v === 0) sp = w.kind === 'c' ? CONSTABLE[4] : MAN_STILL;
    else sp = (w.kind === 'c' ? CONSTABLE : MAN)[Math.floor(t / 0.17 + ph) % 4];
    if (x < camX - 20 || x > camX + W + 20) continue;
    draw(f, sp, x, w.y - sp.h + 1, { flip, swap: w.swap });
    if (w.kind === 'v') {
      // a lantern held out in front
      const lx = flip ? x - 1 : x + 12, ly = w.y - 16;
      f.vline(lx + 1, ly - 2, ly - 1, 'ir1');
      draw(f, LANTERN, lx, ly);
      lamps.push({ x: lx + 1 - camX, y: ly + 2, rx: 34, ry: 28, steps: 2 });
    }
  }
}

export function whitechapel(f: Frame, t: number, camX: number, o: { walkers?: Walker[]; figure?: boolean; test?: boolean } = {}): Scene {
  camX = Math.round(camX);
  sky(f, t, camX);
  skyline(f, camX);
  const k0 = Math.floor(camX / WORLD);
  let shop1 = { cx: 0, w: 0 }, arch = { cx: 0, top: 0, r: 0 };
  const lampXs: number[] = [];
  const archs: number[] = [];
  for (const k of [k0, k0 + 1]) {
    const base = k * WORLD;
    if (base > camX + W) continue;
    f.ox = base - camX;
    const r = terrace(f, t);
    shop1 = { cx: r.shop1.cx + base, w: r.shop1.w };
    arch = { ...r.arch, cx: r.arch.cx + base };
    archs.push(arch.cx);
    lampXs.push(110 + base, 294 + base, 522 + base);
  }
  f.ox = 0;
  street(f, camX, lampXs);
  f.ox = -camX;
  const lamps: Lamp[] = [];

  // a figure waits in the archway: no face, only a shape
  if (o.figure) {
    const fig = MAN_STILL;
    draw(f, fig, Math.round(archs[0] - 7), PAVE - fig.h - 2, { swap: Object.fromEntries(Object.keys(fig.key).map((k) => [k, 'ir0'])) as Record<string, Col> });
  }
  const list: Walker[] = o.walkers ?? (o.test ? [
    { kind: 'w', x0: 36, v: 17, y: 213 },
    { kind: 'cs', x0: 498, v: 0, y: 220 },
    { kind: 'm', x0: 470, v: -15, y: 220 },
  ] : []);
  // walkers on the house side first, then the lamps, then those nearer the kerb
  walkers(f, t, list.filter((w) => w.y <= 215), lamps, camX);
  for (const lx of lampXs) draw(f, LAMP, lx - 4, 219 - LAMP.h + 1);
  walkers(f, t, list.filter((w) => w.y > 215), lamps, camX);
  f.ox = 0;

  // light: each street lamp lights the wall behind it and a pool on the ground; shop windows spill onto the flags
  const flick = (i: number) => (hash(i, Math.floor(t * 7), 9) < 0.12 ? -4 : 0);
  lampXs.forEach((lx, i) => {
    lamps.push({ x: lx - camX, y: 176, rx: 70 + flick(i), ry: 56 + flick(i), steps: 3 });
    lamps.push({ x: lx - camX, y: 222, rx: 58 + flick(i), ry: 20, steps: 2 });
  });
  for (const k of [k0, k0 + 1]) {
    lamps.push({ x: 60 + k * WORLD - camX, y: 207, rx: 81, ry: 12, steps: 1 });
    lamps.push({ x: 402 + k * WORLD - camX, y: 207, rx: 46, ry: 10, steps: 1 });
  }

  // see-through layers: fog banks rolling along the street, halos around the lamps and the moon
  const mx2 = 424 - (camX % 1000) * 0.08;
  const veils: Veil[] = [
    {
      col: 'halo2',
      alpha: (x, y) => {
        const k = f.c[y * W + x];
        if (!k || !k.startsWith('sky')) return 0;
        return steps(1 - Math.hypot(x - mx2, (y - 26) * 1.1) / 44, 4) * 0.5;
      },
    },
    {
      col: 'fog',
      alpha: (x, y) => {
        if (y < 120) return 0;
        const wx = x + camX;
        const band = Math.min(1, (y - 120) / 120);
        const roll = 0.5 + 0.3 * Math.sin((wx + t * 9) / 47) + 0.2 * Math.sin((wx - t * 5) / 23 + y / 19);
        return steps(band * roll, 4) * 0.34;
      },
    },
    {
      col: 'fog',
      alpha: (x, y) => {
        // the archway breathes fog
        for (const ax of archs) {
          const dx = x + camX - ax;
          if (Math.abs(dx) > 11 || y >= PAVE || y < arch.top - 11) continue;
          const d = Math.hypot(dx / 14, (y - 196) / 40);
          return steps(1 - d, 3) * 0.4;
        }
        return 0;
      },
    },
    {
      col: 'fogW',
      alpha: (x, y) => {
        let a = 0;
        for (const lx of lampXs) {
          const d = Math.hypot(x + camX - lx, (y - 176) * 1.15);
          a = Math.max(a, steps(1 - d / 34, 4) * 0.55);
        }
        return a;
      },
    },
  ];
  void shop1;
  return { lamps, veils };
}

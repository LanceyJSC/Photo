// Whitechapel, 1888: a street of soot-dark brick terraces at night, drawn pixel by pixel.
import { H, Px, R, Ramp, W, bayer, fbm, hash, sign, signW, vnoise } from './engine';
import { MEN, WOMEN, man, woman, shadowMan } from './people';

export const GROUND = 272;      // foot of the terrace / back of the pavement
export const KERB = 286;        // pavement edge
export const ROAD_END = 346;    // near kerb

type House = {
  x: number; w: number; storeys: number; brick: Ramp; shop?: string; lit: boolean[]; roof: 'slate' | 'parapet';
  door: number; poster: boolean; chimneys: number[]; lift: number;
};

const SHOPS = ['LODGINGS 4d', 'COFFEE ROOMS', 'PAWNBROKER', 'GIN', 'TAILOR', 'BEDS', 'OYSTERS', 'CHANDLER'];
const STREET: House[] = (() => {
  const out: House[] = [];
  let x = -160, k = 0;
  while (x < 1500) {
    const w = [72, 84, 96, 108][Math.floor(hash(k, 1) * 4)];
    const storeys = hash(k, 2) < 0.35 ? 3 : 4;
    const lit: boolean[] = [];
    for (let i = 0; i < 24; i++) lit.push(hash(k, 10 + i) < 0.26);
    out.push({
      x, w, storeys,
      brick: hash(k, 3) < 0.55 ? R.brick : R.brick2,
      shop: hash(k, 4) < 0.55 ? SHOPS[k % SHOPS.length] : undefined,
      lit, roof: hash(k, 5) < 0.6 ? 'slate' : 'parapet',
      door: Math.floor(hash(k, 6) * 3), poster: hash(k, 7) < 0.4,
      chimneys: hash(k, 11) < 0.35 ? [0.5 + (hash(k, 8) - 0.5) * 0.4] : hash(k, 11) < 0.8 ? [0.15 + hash(k, 8) * 0.15, 0.7 + hash(k, 9) * 0.15] : [0.12, 0.45 + hash(k, 9) * 0.1, 0.85],
      lift: Math.round((hash(k, 12) - 0.5) * 14),
    });
    x += w; k++;
  }
  return out;
})();

// a brick wall with per-brick colour, mortar, soot from the top and grime streaks
function bricks(p: Px, x0: number, y0: number, w: number, h: number, ramp: Ramp, base: number, seed: number) {
  for (let y = 0; y < h; y++) {
    const row = Math.floor(y / 4);
    const off = row % 2 ? 3 : 0;
    for (let x = 0; x < w; x++) {
      const bx = Math.floor((x + off) / 7);
      const mortar = y % 4 === 3 || (x + off) % 7 === 6;
      const soot = (1 - y / h) * 1.3 * fbm((x0 + x) * 0.03, (y0 + y) * 0.03, seed) + (y < 10 ? (10 - y) * 0.08 : 0);
      const streak = vnoise((x0 + x) * 0.25, 0.5, seed + 3) > 0.78 ? 0.7 * vnoise((x0 + x) * 0.5, (y0 + y) * 0.05, seed) : 0;
      let l = base + (hash(bx + seed * 31, row + x0, 5) - 0.5) * 1.4 - soot - streak;
      if (mortar) l = base - 1.3 - soot * 0.6;
      p.set(x0 + x, y0 + y, ramp, l);
    }
  }
}

function sashWindow(p: Px, x: number, y: number, w: number, h: number, lit: boolean, t: number, seed: number) {
  // stone lintel and sill
  p.rect(x - 2, y - 3, w + 4, 3, R.stone, 3.6);
  p.rect(x - 2, y - 3, w + 4, 1, R.stone, 4.6);
  p.rect(x - 3, y + h, w + 6, 2, R.stone, 4.2);
  p.rect(x - 3, y + h + 2, w + 6, 1, R.stone, 2);
  // frame
  p.rect(x, y, w, h, R.wood, 2.5);
  if (lit) {
    p.em = true;
    for (let j = 1; j < h - 1; j++)
      for (let i = 1; i < w - 1; i++) {
        const curtain = (i < 3 || i > w - 4) && hash(i, j, seed) < 0.95;
        const glow = 4.3 + (1 - Math.abs(i - w / 2) / (w / 2)) * 1.4 + (j / h) * 0.6;
        p.set(x + i, y + j, curtain ? R.shawl : R.glow, curtain ? 3 + (i % 2) * 0.6 : glow);
      }
    // someone moving behind the glass now and then
    const sh = Math.sin(t * 0.35 + seed) > 0.75;
    if (sh) for (let j = 4; j < h - 1; j++) for (let i = w / 2 - 2; i < w / 2 + 2; i++) p.set(x + i, y + j, R.glow, 2.4);
    p.em = false;
    p.addLight({ x: x + w / 2, y: y + h / 2, r: 30, k: 1.6, d0: 0.45, d1: 0.62 });
  } else {
    for (let j = 1; j < h - 1; j++)
      for (let i = 1; i < w - 1; i++) p.set(x + i, y + j, R.slate, 1 + (i + j < 6 ? 1.6 : 0) + (hash(i, j, seed) < 0.05 ? 1 : 0));
  }
  // glazing bars
  p.rect(x + Math.floor(w / 2), y + 1, 1, h - 2, R.wood, 3.2);
  p.rect(x + 1, y + Math.floor(h / 2), w - 2, 1, R.wood, 3.4);
}

function house(p: Px, H0: House, t: number) {
  const { x, w, storeys } = H0;
  const top = GROUND - storeys * 46 - 10 - H0.lift;
  p.d = 0.5;
  bricks(p, x, top, w, GROUND - top, H0.brick, 2.7, Math.round(x));
  // party-wall pilaster
  p.rect(x, top, 2, GROUND - top, H0.brick, 2.4);
  // string course and cornice
  p.rect(x, top, w, 4, R.stone, 3.4); p.rect(x, top, w, 1, R.stone, 4.6); p.rect(x, top + 4, w, 1, R.stone, 1.5);
  // roof
  if (H0.roof === 'slate') {
    for (let j = 0; j < 22; j++) {
      const inset = Math.round(j * 0.9);
      for (let i = inset; i < w - inset; i++) p.set(x + i, top - 1 - j, R.slate, 2.2 + ((i + (j % 2) * 3) % 6 === 0 ? -0.8 : 0) + (j % 3 === 0 ? 0.5 : 0));
    }
    // dormer
    const dx = x + Math.round(w / 2) - 7;
    p.rect(dx, top - 18, 14, 14, R.slate, 3); p.rect(dx + 3, top - 15, 8, 9, R.slate, 0.6);
  } else {
    p.rect(x, top - 6, w, 6, H0.brick, 3); p.rect(x, top - 7, w, 1, R.stone, 3.6);
  }
  // chimney stacks with pots and a wisp of smoke
  for (const c of H0.chimneys) {
    const cx = x + Math.round(w * c);
    const ch = 16 + Math.round(hash(cx, 3) * 12);
    bricks(p, cx - 7, top - 18 - ch, 14, ch, H0.brick, 2.6, cx);
    p.rect(cx - 8, top - 19 - ch, 16, 2, R.stone, 2.6);
    const pots = 1 + Math.floor(hash(cx, 4) * 3);
    for (let k = 0; k < pots; k++) { const ph = 3 + Math.round(hash(cx, k) * 4); p.rect(cx - 5 + k * 4, top - 19 - ch - ph, 3, ph, R.brick, 3); p.set(cx - 5 + k * 4, top - 19 - ch - ph, R.brick, 4); }
    p.d = 0.62;
    for (let s = 0; s < 26; s++) {
      const age = (t * 0.6 + s / 26 + hash(cx, s)) % 1;
      const sx = cx - 2 + age * 30 + Math.sin(age * 5 + cx) * 4, sy = top - 24 - ch - age * 60;
      const rad = 1.5 + age * 6;
      for (let j = -rad; j <= rad; j++) for (let i = -rad; i <= rad; i++)
        if (i * i + j * j < rad * rad && bayer(Math.round(sx + i), Math.round(sy + j)) < 0.45 * (1 - age))
          p.set(Math.round(sx + i), Math.round(sy + j), R.fog, 2.6 - age);
    }
    p.d = 0.5;
  }
  // upper windows
  const cols = w < 80 ? 2 : 3;
  for (let s = 1; s < storeys; s++) {
    for (let c = 0; c < cols; c++) {
      const ww = 12, hh = s === storeys - 1 ? 18 : 24;
      const wx = x + Math.round(((c + 0.5) * w) / cols) - ww / 2;
      const wy = GROUND - s * 46 - 34;
      sashWindow(p, wx, wy, ww, hh, H0.lit[s * 4 + c], t, x + c * 7 + s);
    }
  }
  // drainpipe
  p.rect(x + w - 5, top + 4, 2, GROUND - top - 4, R.iron, 2.4); p.rect(x + w - 6, top + 2, 4, 3, R.iron, 3);
  // ground floor: shop front or plain front with a door
  if (H0.shop) {
    const sx = x + 6, sw = w - 14;
    p.rect(sx, GROUND - 44, sw, 44, R.green, 3);
    p.rect(sx, GROUND - 44, sw, 10, R.green, 2.2);
    p.rect(sx + 1, GROUND - 43, sw - 2, 1, R.green, 4.5);
    const txt = H0.shop;
    sign(p, sx + Math.round((sw - signW(txt)) / 2), GROUND - 42, txt, R.paper, 6.5);
    const lit = H0.lit[0] || H0.shop.startsWith('LODG') || H0.shop === 'GIN';
    const gx = sx + 3, gy = GROUND - 31, gw = sw - 26, gh = 20;
    if (lit) {
      p.em = true;
      for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
        const goods = j > gh - 6 && (i % 9 === 2 || i % 9 === 3) && j > gh - 4 - (Math.floor(i / 9) % 3);
        p.set(gx + i, gy + j, goods ? R.wood : R.glow, goods ? 3.2 : 4.6 + (j / gh) * 1.2 - Math.abs(i - gw / 2) / gw);
      }
      p.em = false;
      p.addLight({ x: gx + gw / 2, y: gy + gh, r: 56, k: 2.4, d0: 0.38, d1: 0.62 });
    } else {
      for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) p.set(gx + i, gy + j, R.slate, 1.2 + (i + j < 8 ? 1.5 : 0));
    }
    for (let i = 1; i < 4; i++) p.rect(gx + Math.round((gw * i) / 4), gy, 1, gh, R.green, 4);
    p.rect(gx - 1, gy + gh, gw + 2, 6, R.green, 2.4);
    // shop door
    const dx = sx + sw - 18;
    p.rect(dx, GROUND - 33, 14, 33, R.green, 1.6); p.rect(dx + 2, GROUND - 31, 10, 12, lit ? R.glow : R.slate, lit ? 3.8 : 1.4);
  } else {
    const dx = x + 8 + H0.door * Math.round((w - 30) / 2);
    p.rect(dx - 3, GROUND - 42, 22, 4, R.stone, 3.6); // hood
    p.rect(dx, GROUND - 38, 16, 38, R.wood, 1.8);
    p.rect(dx + 2, GROUND - 36, 5, 14, R.wood, 2.6); p.rect(dx + 9, GROUND - 36, 5, 14, R.wood, 2.6);
    p.rect(dx + 2, GROUND - 19, 5, 15, R.wood, 2.6); p.rect(dx + 9, GROUND - 19, 5, 15, R.wood, 2.6);
    p.set(dx + 12, GROUND - 20, R.glow, 5);
    p.rect(dx - 2, GROUND - 2, 20, 2, R.stone, 3.4);
    // ground-floor windows
    for (const wx of [x + 6, x + w - 22].filter((v) => Math.abs(v - dx) > 18))
      sashWindow(p, wx, GROUND - 36, 14, 22, H0.lit[1], t, x + 99);
  }
  if (H0.poster) {
    const px = x + Math.round(w * 0.55), py = GROUND - 62;
    p.rect(px, py, 16, 20, R.paper, 4.2);
    p.rect(px, py, 16, 1, R.paper, 5.5);
    p.rect(px + 2, py + 2, 12, 3, R.red, 3);
    for (let j = 0; j < 5; j++) p.rect(px + 2, py + 7 + j * 2, 6 + Math.round(hash(px, j) * 6), 1, R.paper, 2);
    p.set(px + 15, py + 19, R.paper, 2); p.set(px + 14, py + 19, R.paper, 2.5);
  }
}

function gasLamp(p: Px, x: number, base: number, scale = 1, t = 0, dpth = 0.44) {
  p.d = dpth;
  const s = (v: number) => Math.round(v * scale);
  p.rect(x - s(2), base - s(6), s(5), s(6), R.iron, 2.6);
  p.rect(x - 1, base - s(62), 2 + (scale > 1.5 ? 1 : 0), s(58), R.iron, 2.2);
  p.rect(x, base - s(62), 1, s(58), R.iron, 3.6);
  p.rect(x - s(5), base - s(58), s(11), 1, R.iron, 3);
  // lantern
  const lx = x - s(4), ly = base - s(74);
  p.rect(lx - 1, ly + s(11), s(10) + 2, 2, R.iron, 2.8);
  p.em = true;
  const fl = 0.3 * Math.sin(t * 13 + x) * Math.sin(t * 7.3 + x * 0.3);
  for (let j = 0; j < s(11); j++) for (let i = 0; i < s(9); i++)
    p.set(lx + i, ly + j, R.glow, 5.6 + fl + (1 - Math.abs(i - s(4)) / s(5)) * 1.8 - j * 0.04);
  p.em = false;
  p.rect(lx + s(4), ly, 1, s(11), R.iron, 2);
  for (let j = 0; j < s(4); j++) p.rect(lx - 1 + j, ly - 1 - j, s(9) + 2 - 2 * j, 1, R.iron, 2.4);
  p.set(lx + s(4), ly - s(5), R.iron, 3);
  p.addLight({ x: lx + s(4), y: ly + s(6), r: 105 * scale, k: 4.4 + fl, d0: 0.3, d1: 0.66, halo: 24 * scale });
}

function cobbles(p: Px, x0: number, t: number) {
  p.d = 0.45;
  // pavement flags
  for (let y = GROUND; y < KERB; y++)
    for (let x = 0; x < W; x++) {
      const wx = x - x0;
      const seam = (y - GROUND) % 7 === 6 || ((wx % 23) + 23) % 23 === 0;
      p.set(x - p.ox, y, R.stone, (seam ? 1.4 : 2.4) + (hash(Math.floor(wx / 23), Math.floor((y - GROUND) / 7), 2) - 0.5) * 0.8);
    }
  for (let x = 0; x < W; x++) { p.set(x - p.ox, KERB, R.stone, 3.6); p.set(x - p.ox, KERB + 1, R.stone, 2.8); p.set(x - p.ox, KERB + 2, R.stone, 1); }
  // setts, taller rows nearer the viewer; puddles mirror the lamps
  let y = KERB + 3, row = 0;
  while (y < ROAD_END) {
    const hgt = 3 + Math.floor((y - KERB) / 16);
    const bw = 6 + Math.floor((y - KERB) / 9);
    const off = row % 2 ? Math.floor(bw / 2) : 0;
    for (let j = 0; j < hgt && y + j < ROAD_END; j++)
      for (let x = 0; x < W; x++) {
        const wx = x - x0 + off;
        const cell = Math.floor(wx / bw);
        const ix = ((wx % bw) + bw) % bw;
        const corner = (ix === 0 || ix === bw - 2) && (j === 0 || j === hgt - 2);
        const gap = ix === bw - 1 || j === hgt - 1 || corner;
        const v = hash(cell, row, 9);
        let l = gap ? 0.4 : 2.2 + v * 1.0 + (j === 0 ? 0.8 : 0) + (ix === 1 && j === 1 ? 1.2 : 0) - (j === hgt - 2 ? 0.7 : 0) - (ix === bw - 2 ? 0.5 : 0);
        const wet = fbm((x - x0) * 0.02, (y + j) * 0.06, 4) > 0.56;
        p.fl = wet ? 2 : 0;
        if (wet) l -= 0.8;
        p.set(x - p.ox, y + j, R.cobble, l);
        p.fl = 0;
      }
    y += hgt; row++;
  }
  // near pavement
  for (let y = ROAD_END; y < H; y++)
    for (let x = 0; x < W; x++) {
      const wx = x - Math.round(x0 * 1.25);
      p.d = 0.25;
      p.set(x - p.ox, y, R.stone, y < ROAD_END + 3 ? 3.2 - (y - ROAD_END) * 0.6 : 1.3 + (((wx % 31) + 31) % 31 === 0 ? -0.6 : 0));
    }
}

function skyline(p: Px, camX: number, t: number, moonA = 1) {
  p.d = 1;
  p.fl = 4;
  for (let y = 0; y < 230; y++)
    for (let x = 0; x < W; x++) p.set(x, y, R.sky, 0.6 + (y / 230) * 3.6 + fbm(x * 0.01 + t * 0.01, y * 0.03, 2) * 1.2);
  // stars
  for (let i = 0; i < 90; i++) {
    const sx = Math.floor(hash(i, 1) * W), sy = Math.floor(hash(i, 2) * 150);
    if (Math.sin(t * 2 + i) > -0.3) p.set(sx, sy, R.fog, 3 + hash(i, 3) * 2);
  }
  p.fl = 0;
  // moon behind thin cloud
  if (moonA > 0) {
    p.em = true;
    p.disc(118, 40, 11, R.paper, 6.4);
    p.set(113, 36, R.paper, 5.4); p.set(122, 43, R.paper, 5.4); p.set(116, 45, R.paper, 5.6); p.set(121, 35, R.paper, 5.8);
    p.em = false;
    p.addLight({ x: 118, y: 40, r: 70, k: 1.4, d0: 0.95, d1: 1.1, halo: 36, haloRamp: R.fog });
  }
  // far roofs and the spire of Christ Church
  p.d = 0.9;
  const fx = Math.round(camX * 0.15);
  for (let x = 0; x < W; x++) {
    const wx = x + fx;
    const hgt = 150 + Math.floor(vnoise(wx * 0.04, 1, 3) * 30) + (Math.floor(wx / 26) % 3 === 0 ? -6 : 0);
    for (let y = hgt; y < 240; y++) p.set(x, y, R.slate, 2.4);
    if (Math.floor(wx / 26) % 4 === 1 && wx % 26 < 6) for (let y = hgt - 10; y < hgt; y++) p.set(x, y, R.slate, 2.4);
  }
  const spx = 250 - fx;
  for (let j = 0; j < 100; j++) {
    const half = j < 46 ? Math.max(0, Math.round(j * 0.12)) : j < 70 ? 6 : 9;
    for (let i = -half; i <= half; i++) p.set(spx + i, 60 + j, R.slate, 2.8 + (i > 0 ? 0.5 : 0));
  }
  p.em = true; p.rect(spx - 2, 120, 5, 5, R.paper, 4.6); p.em = false;
  // middle roofs
  p.d = 0.72;
  const mx = Math.round(camX * 0.4);
  for (let x = 0; x < W; x++) {
    const wx = x + mx;
    const blk = Math.floor(wx / 58);
    const hgt = 168 + Math.floor(hash(blk, 5) * 26);
    const ridge = Math.abs((wx % 58) - 29) * 0.5;
    for (let y = Math.round(hgt + ridge * 0.3); y < 245; y++) p.set(x, y, y < hgt + 14 ? R.slate : R.brick2, y < hgt + 14 ? 2.6 : 2.2);
    if (wx % 58 === 12 || wx % 58 === 13 || wx % 58 === 14) for (let y = hgt - 12; y < hgt; y++) p.set(x, y, R.brick2, 2.6);
  }
  for (let k = 0; k < 14; k++) {
    const wx = k * 58 + 20 - (mx % 58) - 58 * 2 + Math.floor(mx / 58) * 0;
    const blk = Math.floor((wx + mx) / 58);
    if (hash(blk, 8) < 0.5) {
      p.em = true;
      p.rect(wx, 190 + Math.floor(hash(blk, 9) * 20), 4, 6, R.glow, 3.6);
      p.em = false;
    }
  }
}

export type Walker = { kind: 'w' | 'm' | 'c' | 'v'; look: number; x0: number; v: number; y: number };
export const CROWD: Walker[] = [
  { kind: 'w', look: 0, x0: 40, v: 14, y: 280 },
  { kind: 'm', look: 1, x0: 160, v: -16, y: 284 },
  { kind: 'w', look: 2, x0: 300, v: -12, y: 279 },
  { kind: 'm', look: 0, x0: 420, v: 18, y: 283 },
  { kind: 'w', look: 3, x0: 560, v: 11, y: 281 },
  { kind: 'm', look: 3, x0: 700, v: -13, y: 280 },
  { kind: 'w', look: 4, x0: 820, v: -15, y: 284 },
  { kind: 'm', look: 2, x0: 960, v: 15, y: 281 },
  { kind: 'c', look: 0, x0: 640, v: 9, y: 300 },
];

export function street(p: Px, t: number, camX: number, o: { crowd?: Walker[]; leaves?: number; shadow?: number } = {}) {
  skyline(p, camX, t);
  const cx = Math.round(camX);
  p.ox = -cx;
  for (const h of STREET) if (h.x + h.w > cx - 10 && h.x < cx + W + 10) house(p, h, t);
  p.ox = 0;
  cobbles(p, -cx, t);
  // lamps along the kerb
  p.ox = -cx;
  for (let k = -2; k < 12; k++) {
    const lx = k * 150 + 70;
    if (lx > cx - 40 && lx < cx + W + 40) gasLamp(p, lx, KERB - 1, 1, t);
  }
  // people
  p.d = 0.4;
  const crowd = (o.crowd ?? CROWD).slice().sort((a, b) => a.y - b.y);
  for (const c of crowd) {
    const span = 1400;
    let x = (((c.x0 + c.v * t + 200) % span) + span) % span - 200;
    if (x < cx - 40 || x > cx + W + 40) continue;
    const dir = c.v > 0 ? 1 : -1;
    const ph = t * Math.abs(c.v) * 0.36 + c.x0;
    if (c.kind === 'w') woman(p, x, c.y, WOMEN[c.look % WOMEN.length], dir, ph);
    else if (c.kind === 'c') man(p, x, c.y, { coat: R.wool, hat: 'helmet', lantern: true }, dir, ph);
    else if (c.kind === 'v') man(p, x, c.y, { ...MEN[c.look % MEN.length], lantern: true }, dir, ph);
    else man(p, x, c.y, MEN[c.look % MEN.length], dir, ph);
    if (c.kind === 'c' || c.kind === 'v') p.addLight({ x: x + dir * 7, y: c.y - 24, r: 50, k: 2.2, d0: 0.3, d1: 0.6, halo: 9 });
  }
  if (o.shadow) shadowMan(p, cx + 470, KERB - 6, o.shadow);
  p.ox = 0;
  // autumn leaves
  const nl = Math.round((o.leaves ?? 1) * 26);
  p.d = 0.2;
  for (let i = 0; i < nl; i++) {
    const age = (t * 0.12 + hash(i, 40)) % 1;
    const lx = (hash(i, 41) * W + Math.sin(t * 1.5 + i) * 14 - age * 80 + W) % W;
    const ly = -10 + age * (H + 20);
    const c = i % 3 === 0 ? R.glow : R.shawl;
    p.set(Math.round(lx), Math.round(ly), c, i % 3 === 0 ? 3 : 4);
    if (Math.sin(t * 6 + i) > 0) p.set(Math.round(lx) + 1, Math.round(ly), c, 3);
  }
}

export const streetFog = (t: number, amt = 1) => (x: number, y: number, depth: number) => {
  const far = Math.max(0, depth - 0.6) * 1.7;
  const ground = Math.max(0, 1 - Math.abs(y - 268) / 70) * (fbm(x * 0.012 + t * 0.05, y * 0.03, 7) - 0.18) * 1.15;
  return (far * 0.75 + Math.max(0, ground) * (depth > 0.3 ? 1 : 0.3)) * amt;
};

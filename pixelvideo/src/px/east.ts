// Explainer sets for the East End: an old map with pins, a common lodging house, the river in fog, a doorstep.
import { H, Px, R, W, bayer, fbm, hash, sign, signS, signSW, signW, vnoise } from './engine';
import { woman, man, MEN, WOMEN } from './people';
import { ease, clamp01, candle, penny } from './kit';

// ---------------------------------------------------------------- the map
// West is left, north is up. Places are approximate, drawn like a period street map on parchment.
export const SITES: { name: string; date: string; x: number; y: number }[] = [
  { name: "BUCK'S ROW", date: '31 AUG', x: 478, y: 132 },
  { name: 'HANBURY ST', date: '8 SEP', x: 300, y: 92 },
  { name: 'BERNER ST', date: '30 SEP', x: 418, y: 250 },
  { name: 'MITRE SQ', date: '30 SEP', x: 168, y: 214 },
  { name: "MILLER'S CT", date: '9 NOV', x: 244, y: 118 },
];
const ROADS: [number, number, number, number, number][] = [
  // x0, y0, x1, y1, width
  [0, 200, 200, 196, 4], [200, 196, 640, 168, 5],     // Whitechapel High St / Road
  [262, 20, 276, 198, 4],                               // Commercial St
  [276, 198, 640, 270, 4],                              // Commercial Rd
  [120, 20, 196, 196, 3],                               // Bishopsgate
  [196, 196, 210, 300, 3],                              // Minories
  [0, 120, 640, 112, 2], [0, 70, 640, 58, 2],           // northern cross streets
  [340, 20, 352, 180, 2], [420, 20, 430, 172, 2], [520, 20, 526, 168, 2], [600, 20, 604, 165, 2],
  [330, 216, 320, 300, 2], [480, 236, 470, 300, 2], [560, 252, 560, 300, 2],
  [210, 250, 640, 286, 2],
];

function distSeg(x: number, y: number, r: number[]) {
  const [x0, y0, x1, y1] = r;
  const dx = x1 - x0, dy = y1 - y0;
  const u = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)));
  return Math.hypot(x - (x0 + u * dx), y - (y0 + u * dy));
}

export function eastMap(p: Px, t: number, o: { pins?: number; zones?: number; labels?: boolean; lit?: number } = {}) {
  p.d = 1;
  const river = (x: number) => 304 + Math.sin(x * 0.012) * 10 + x * 0.02;
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const e = Math.min(x, y, W - 1 - x, H - 1 - y);
      const age = (e < 16 ? -Math.ceil((16 - e) / 5) * 0.5 : 0) + (hash(x, y, 4) < 0.025 ? -0.6 : 0);
      if (y > river(x)) {
        // the Thames: blue-grey, engraved with ripple lines
        const ripple = (y + Math.round(Math.sin(x * 0.08) * 1.5)) % 4 === 0 ? -0.8 : 0;
        p.set(x, y, R.water, 6.2 + ripple + age);
        continue;
      }
      // city blocks: stipple-hatched, roads left blank
      let road = 99;
      for (const r of ROADS) road = Math.min(road, distSeg(x, y, r) - r[4] / 2);
      const hatch = (x + y) % 4 === 0 ? -0.7 : 0;
      if (road < 0) p.set(x, y, R.paper, 6.2 + age);
      else if (road < 1) p.set(x, y, R.paper, 2.4 + age);
      else p.set(x, y, R.paper, 5.1 + hatch + age);
    }
  // riverbank line
  for (let x = 0; x < W; x++) { p.set(x, Math.round(river(x)), R.paper, 2); p.set(x, Math.round(river(x)) + 1, R.water, 4); }
  // the two halves: the City (wealth) and Whitechapel (poverty), tinted as `zones` rises
  const z = clamp01(o.zones ?? 0);
  if (z > 0)
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++) {
        if (y > river(x) - 1) continue;
        const i = p.get(x, y);
        const city = x < 150 + y * 0.15;
        // wash in from the edges as z rises: gold over the City, a grey shadow over Whitechapel
        if (city && x < z * 260) { p.ramp[i] = R.glow; p.lvl[i] = Math.min(6.4, p.lvl[i] * 0.55 + 2.6); }
        else if (!city && x > 236 && x > W - z * 420) { p.lvl[i] -= 1.4; }
      }
  if (o.labels !== false) {
    signS(p, 26, 30, 'THE CITY', R.ink, 0.6, 2);
    signS(p, 380, 196, 'WHITECHAPEL', R.ink, 0.6, 2);
    sign(p, 520, 330, 'RIVER THAMES', R.water, 1.5);
    sign(p, 206, 178, 'ALDGATE', R.ink, 1.2);
    // compass
    p.line(600, 22, 600, 44, R.ink, 1); p.poly([[596, 30], [600, 18], [604, 30]], R.ink, 1); sign(p, 599, 48, 'N', R.ink, 1);
  }
  // pins drop in one by one; each pin falls from above and lands with its date
  const n = o.pins ?? 0;
  for (let k = 0; k < SITES.length; k++) {
    const u = clamp01(n - k);
    if (u <= 0) continue;
    const s = SITES[k];
    const drop = Math.round((1 - ease(Math.min(1, u * 2.2))) * -60);
    p.d = 0.1;
    // shadow
    if (u > 0.3) p.disc(s.x + 3, s.y + 2, 3, R.ink, 3);
    p.line(s.x, s.y + drop, s.x, s.y - 12 + drop, R.iron, 5);
    p.disc(s.x, s.y - 15 + drop, 4.5, R.red, 4.4);
    p.set(s.x - 2, s.y - 17 + drop, R.red, 6.5); p.set(s.x - 1, s.y - 17 + drop, R.red, 6);
    if (u > 0.55) {
      const lab = s.date;
      const lw = signSW(lab, 2) + 6;
      const lx = Math.min(W - lw - 4, s.x + 8), ly = s.y - 30;
      p.rect(lx, ly, lw, 16, R.ink, 0.6);
      signS(p, lx + 3, ly + 3, lab, R.chalk, 5, 2);
    }
  }
  p.addLight({ x: 320, y: 140, r: 520, k: o.lit ?? 1.2, d0: -1, d1: 2 });
}

// ---------------------------------------------------------------- a common lodging house, at night
export function lodging(p: Px, t: number, o: { deputy?: number } = {}) {
  const FLOOR = 290;
  p.d = 0.8;
  // limewashed brick wall, grubby
  for (let y = 0; y < FLOOR; y++)
    for (let x = 0; x < W; x++) {
      const brick = (y % 9 === 0) || ((x + (Math.floor(y / 9) % 2) * 9) % 18 === 0);
      p.set(x, y, R.stone, 3.2 + (brick ? -0.6 : 0) + (hash(x >> 2, y >> 2, 8) < 0.04 ? -0.6 : 0) - (y > 230 ? 0.5 : 0));
    }
  // floorboards
  for (let y = FLOOR; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.wood, 2.4 + ((x + y * 3) % 40 === 0 ? -1 : 0) + (y === FLOOR ? -1 : 0));
  // painted sign
  p.rect(232, 40, 176, 40, R.wood, 1.6);
  p.rect(234, 42, 172, 36, R.ink, 1.2);
  signS(p, 320 - Math.round(signSW('BEDS 4d', 3) / 2), 47, 'BEDS 4d', R.chalk, 4.6, 3);
  sign(p, 320 - Math.round(signW('A NIGHT') / 2), 69, 'A NIGHT', R.chalk, 4);
  // window with the moon
  p.rect(64, 50, 54, 70, R.wood, 1.6);
  p.rect(68, 54, 46, 62, R.sky, 2.4);
  p.disc(98, 74, 6, R.fog, 5); p.rect(90, 54, 2, 62, R.wood, 1.6); p.rect(68, 84, 46, 2, R.wood, 1.6);
  // rows of cots, a sleeper in each
  for (let k = 0; k < 6; k++) {
    const bx = 30 + k * 100, by = FLOOR - 4;
    p.d = 0.5;
    p.rect(bx, by - 26, 86, 6, R.wood, 3.4);       // frame
    p.rect(bx, by - 20, 4, 20, R.wood, 2.4); p.rect(bx + 82, by - 20, 4, 20, R.wood, 2.4);
    p.rect(bx - 2, by - 38, 6, 38, R.wood, 3); // headboard post
    const breathe = Math.sin(t * 1.6 + k * 1.3) * 0.8;
    // blanket lump
    for (let i = 0; i < 74; i++) {
      const hgt = 8 + Math.sin((i / 74) * Math.PI) * 6 + (i > 46 && i < 60 ? 3 : 0) + breathe * Math.sin((i / 74) * Math.PI);
      for (let j = 0; j < hgt; j++) p.set(bx + 8 + i, by - 26 - j, k % 2 ? R.tweed : R.wool, 3.2 + (j > hgt - 3 ? 1 : 0) - ((i + 3 * j) % 11 === 0 ? 0.7 : 0));
    }
    // pillow and head
    p.rect(bx + 2, by - 34, 14, 8, R.chalk, 3.2);
    p.disc(bx + 9, by - 36, 4.5, R.skin, 3.6);
    p.disc(bx + 8, by - 39, 4.5, k % 3 === 0 ? R.wood : k % 3 === 1 ? R.ink : R.tweed, 2.4);
    // boots under the bed
    p.rect(bx + 24, by - 6, 7, 6, R.ink, 1.4); p.rect(bx + 34, by - 6, 7, 6, R.ink, 1.4);
  }
  // the deputy at the door, palm out for the fourpence
  if ((o.deputy ?? 0) > 0) {
    p.d = 0.2;
    man(p, 606, FLOOR + 6, { coat: R.tweed, hat: 'cap', lantern: true }, -1, 0);
  }
  candle(p, 320, 128, t, { h: 16, r: 300, k: 3.6 });
  p.rect(310, 128, 22, 3, R.iron, 3);
  return { ambient: 0.4 };
}

// four pennies dropping onto a counter, one by one
export function pennies(p: Px, t: number, o: { n: number }) {
  p.d = 1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.wood, 2.4 + (vnoise(x * 0.03, y * 0.5, 6) > 0.72 ? -0.7 : 0) + (y % 58 === 0 ? -1.4 : 0) + (hash(0, y, 6) - 0.5) * 0.4);
  for (let k = 0; k < 4; k++) {
    const u = clamp01(o.n - k);
    if (u <= 0) continue;
    const fall = (1 - ease(Math.min(1, u * 2.5))) * -200;
    penny(p, 200 + k * 80, 170 + fall + (k % 2) * 14, 30);
  }
  p.addLight({ x: 320, y: 60, r: 420, k: 3, d0: -1, d1: 2 });
}

// ---------------------------------------------------------------- the river at night, fog rolling in
export function river(p: Px, t: number, o: { fog: number }) {
  // sky
  for (let y = 0; y < 200; y++) for (let x = 0; x < W; x++) p.set(x, y, R.sky, 1.4 + (y / 200) * 2.4);
  p.fl = 0;
  // far bank: warehouses and cranes
  p.d = 0.9;
  for (let x = 0; x < W; x++) {
    const blk = Math.floor(x / 54);
    const top = 132 + Math.round(hash(blk, 0, 4) * 30) - (x % 54 < 4 ? 0 : 0);
    for (let y = top; y < 200; y++) p.set(x, y, R.slate, 1.8 + (x % 54 < 2 ? -0.8 : 0));
    // lit windows
    if ((x % 54) % 12 === 6 && hash(blk, x, 2) > 0.35) for (let y = top + 10; y < 196; y += 14) if (hash(x, y, 3) > 0.55) { p.em = true; p.rect(x, y, 3, 4, R.glow, 4.4); p.em = false; }
  }
  for (const cx of [120, 410]) { // cranes
    p.rect(cx, 92, 3, 44, R.slate, 1.2); p.line(cx, 92, cx + 46, 104, R.slate, 1.2); p.line(cx + 40, 104, cx + 40, 126, R.slate, 1);
  }
  // water
  p.d = 1;
  for (let y = 200; y < 290; y++) for (let x = 0; x < W; x++) {
    // short horizontal glints drifting with the current
    const w = hash(Math.floor((x + t * 14 * (1 + (y % 3))) / 9), y, 5) > 0.93 ? 1 : 0;
    p.set(x, y, R.water, 1.8 + (y - 200) * 0.012 + w * 1.1);
  }
  // reflections of the lit windows and the lamp: broken vertical streaks
  for (let x = 0; x < W; x++) {
    const lamp = Math.abs(x - 561) < 5;
    const win = (x % 54) % 12 >= 6 && (x % 54) % 12 < 8 && hash(Math.floor(x / 54), x - ((x % 54) % 12), 11) > 0.8;
    if (!lamp && !win) continue;
    for (let y = 202; y < (lamp ? 288 : 232); y++) {
      if (hash(x, Math.floor((y + t * 6) / 3), 9) < 0.45) continue;
      p.set(x + Math.round(Math.sin(y * 0.5 + t * 2)), y, R.glow, lamp ? 4.4 - (y - 200) * 0.02 : 1.8);
    }
  }
  // a barge moored mid-river
  p.d = 0.6;
  const bob = Math.round(Math.sin(t * 1.1));
  p.poly([[250, 232 + bob], [400, 232 + bob], [388, 248 + bob], [262, 248 + bob]], R.wood, 2);
  p.rect(300, 216 + bob, 40, 16, R.wood, 2.6); p.rect(318, 182 + bob, 3, 36, R.wood, 1.6);
  // near wharf: stone edge, bollards, a lamp
  p.d = 0.3;
  for (let y = 290; y < H; y++) for (let x = 0; x < W; x++) {
    const row = Math.floor((y - 290) / 10), off = row % 2 ? 12 : 0;
    const joint = (y - 290) % 10 === 0 || (x + off) % 24 === 0;
    p.set(x, y, R.stone, 2.6 + (joint ? -0.9 : 0) + (y < 293 ? 1 : 0));
  }
  for (const bx of [90, 300, 520]) { p.rect(bx, 278, 12, 14, R.iron, 2.4); p.rect(bx - 2, 276, 16, 3, R.iron, 3); }
  // wharf lamp
  p.rect(560, 186, 3, 104, R.iron, 1.6);
  p.em = true; p.rect(555, 176, 13, 12, R.glow, 6.2); p.em = false;
  p.rect(554, 172, 15, 4, R.iron, 2.4);
  p.addLight({ x: 561, y: 182, r: 170, k: 3.6, d0: -1, d1: 2, halo: 26 });
  // the moon, low
  p.em = true; p.disc(84, 54, 9, R.fog, 5); p.em = false;
  const fogAmt = o.fog;
  return {
    fog: (x: number, y: number) => {
      // a fog bank drifting in from the right, thick over the water
      const front = W - fogAmt * (W + 200);
      const edge = clamp01((x - front) / 160);
      const n = fbm(x * 0.008 + t * 0.06, y * 0.02, 5);
      const band = y > 120 ? 1 : (y - 40) / 80;
      return clamp01(edge * band * (0.35 + n * 0.8));
    },
  };
}

// ---------------------------------------------------------------- a woman on a doorstep at night, nowhere to sleep
export function doorstep(p: Px, t: number) {
  const FLOOR = 300;
  // brick wall with a door and a step
  p.d = 0.8;
  for (let y = 0; y < FLOOR; y++)
    for (let x = 0; x < W; x++) {
      const row = Math.floor(y / 7), off = row % 2 ? 7 : 0;
      const mortar = y % 7 === 0 || (x + off) % 14 === 0;
      p.set(x, y, R.brick, 2.3 + (mortar ? -0.8 : 0) + (hash((x + off) / 14 | 0, row, 3) - 0.5) * 0.6);
    }
  // door
  p.rect(250, 120, 110, 170, R.wood, 1.6);
  for (let k = 0; k < 4; k++) p.rect(260 + (k % 2) * 50, 132 + (k >> 1) * 76, 40, 64, R.wood, 2.4);
  p.rect(338, 210, 6, 6, R.glow, 3); // knob
  p.rect(244, 112, 122, 8, R.stone, 3);
  // step
  p.rect(232, 284, 150, 16, R.stone, 3.2); p.rect(232, 284, 150, 2, R.stone, 4.2);
  // pavement
  for (let y = FLOOR; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.cobble, 2.2 + ((x >> 5) + (y >> 4)) % 2 * 0.5 + (y === FLOOR ? 1 : 0));
  // the woman, seated, knees drawn up, shawl pulled round, head bowed
  p.d = 0.3;
  const bx = 300, by = 284;
  const sh = Math.sin(t * 1.3) * 0.5;
  // skirt over knees
  p.poly([[bx - 18, by], [bx + 30, by], [bx + 34, by - 22], [bx + 14, by - 30], [bx - 14, by - 26]], R.skirt, 2.6);
  p.poly([[bx + 14, by - 30], [bx + 34, by - 22], [bx + 30, by - 6]], R.skirt, 3.4);
  // boots
  p.rect(bx + 26, by + 2, 10, 5, R.ink, 1.2); p.rect(bx + 14, by + 2, 10, 5, R.ink, 1.4);
  // body wrapped in the shawl
  p.poly([[bx - 20, by - 22], [bx - 16, by - 58], [bx + 6, by - 66 + sh], [bx + 22, by - 46], [bx + 20, by - 24]], R.shawl, 2.8);
  p.poly([[bx - 4, by - 60], [bx + 6, by - 66 + sh], [bx + 22, by - 46], [bx + 8, by - 40]], R.shawl, 3.6);
  for (let k = 0; k < 6; k++) p.line(bx - 16 + k * 6, by - 24, bx - 14 + k * 6, by - 20, R.shawl, 2); // fringe
  // arms around the knees
  p.line(bx + 4, by - 34, bx + 30, by - 26, R.shawl, 3.2, 4);
  p.rect(bx + 26, by - 30, 6, 5, R.skin, 3.6);
  // head bowed, bonnet
  p.disc(bx + 8, by - 70 + sh, 8, R.wool, 2.4);
  p.disc(bx + 12, by - 66 + sh, 5, R.skin, 3.4);
  p.poly([[bx - 2, by - 80 + sh], [bx + 18, by - 78 + sh], [bx + 20, by - 64 + sh], [bx + 4, by - 62 + sh]], R.wool, 2.8);
  // a lamp off to the right lighting her
  p.addLight({ x: 600, y: 120, r: 520, k: 3.2, d0: -1, d1: 2 });
  p.em = true; p.rect(594, 104, 14, 14, R.glow, 6); p.em = false;
  p.rect(598, 118, 6, 4, R.iron, 2);
  p.addLight({ x: 600, y: 110, r: 60, k: 1, halo: 30 });
  return {
    ambient: 0.3,
    fog: (x: number, y: number) => clamp01((fbm(x * 0.01 + t * 0.05, y * 0.02, 3) - 0.45) * 1.4) * (y > 150 ? 1 : 0.5),
  };
}

// A court off the main street: one gas lamp on a bracket, an archway into the dark, fog on wet stones.
import { H, Px, R, W, bayer, fbm, hash, vnoise } from './engine';
import { shadowMan } from './people';

const FLOOR = 300;

function wall(p: Px, x0: number, x1: number, y0: number, y1: number, base: number, seed: number) {
  for (let y = y0; y < y1; y++) {
    const row = Math.floor(y / 5);
    const off = row % 2 ? 4 : 0;
    for (let x = x0; x < x1; x++) {
      const mortar = y % 5 === 4 || (x + off) % 9 === 8;
      const bx = Math.floor((x + off) / 9);
      const damp = Math.max(0, (y - 200) / 100) * fbm(x * 0.04, y * 0.02, seed) * 1.6;
      const soot = fbm(x * 0.02, y * 0.04, seed + 1) * 1.2;
      let l = base + (hash(bx, row, seed) - 0.5) * 1.3 - soot - damp;
      if (mortar) l = base - 1.4 - soot * 0.6;
      p.set(x, y, R.brick, l);
    }
  }
}

export function alley(p: Px, t: number, camX: number, o: { shadow: number; fog?: number }) {
  const cx = Math.round(camX);
  p.d = 0.5;
  p.ox = -cx;
  // back wall with the archway
  wall(p, -40, 760, 0, FLOOR, 2.7, 3);
  const ax = 430, aw = 92, atop = 150;
  for (let y = atop; y < FLOOR; y++) {
    for (let x = ax; x < ax + aw; x++) {
      const dy = y - (atop + aw / 2);
      if (y < atop + aw / 2 && (x - ax - aw / 2) ** 2 + dy * dy > (aw / 2) ** 2) continue;
      // the passage: black at the back, a little light at its mouth
      // the far end of the passage is a misty yard lit by a lamp we cannot see
      // seen down a short tunnel: a smaller arch at the far end, misty and pale
      const cxa = ax + aw / 2, ir = 21, itop = atop + 44;
      const ddx = Math.abs(x - cxa), icy = itop + ir;
      const dIn = y < icy ? Math.hypot(ddx, y - icy) - ir : ddx - ir; // <0 inside the far opening
      p.d = 0.8;
      const edge = x - ax < 4 || ax + aw - x < 5;
      if (dIn < 0) {
        const v = (y - itop) / (FLOOR - itop);
        p.set(x, y, R.fog, 1.4 + v * 2.9 + Math.max(0, -dIn) * 0.02);
      } else {
        const s = Math.max(0, 1 - dIn / 16) * (0.35 + 0.65 * Math.min(1, (y - itop) / 80));
        if (!edge && s > 0.12) p.set(x, y, R.fog, Math.floor(s * 3) * 0.6 + 0.2);
        else p.set(x, y, R.wool, 0.3 + (edge ? 0.9 : 0) + (y > FLOOR - 30 ? (y - FLOOR + 30) * 0.03 : 0));
      }
    }
  }
  p.d = 0.5;
  // voussoirs around the arch
  for (let a = 0; a <= 180; a += 9) {
    const r0 = aw / 2, r1 = aw / 2 + 8;
    const ang = (a * Math.PI) / 180;
    for (let rr = r0; rr < r1; rr++) {
      const x = Math.round(ax + aw / 2 + Math.cos(ang) * rr), y = Math.round(atop + aw / 2 - Math.sin(ang) * rr);
      for (let k = 0; k < 5; k++) p.set(x + (k % 3) - 1, y + Math.floor(k / 3), R.stone, 3.2 + (a % 18 === 0 ? 0.6 : 0));
    }
  }
  // posters, peeling
  const posters: [number, number, number][] = [[120, 170, 0], [150, 182, 1], [610, 176, 2]];
  for (const [px, py, k] of posters) {
    p.rect(px, py, 24, 30, R.paper, 4.2 - k * 0.5);
    p.rect(px + 3, py + 3, 18, 4, R.red, 3);
    for (let j = 0; j < 7; j++) p.rect(px + 3, py + 10 + j * 2, 9 + Math.round(hash(px, j) * 9), 1, R.paper, 2.2);
    for (let i = 0; i < 6; i++) p.set(px + 18 + i, py + 29 - i, R.paper, 2 + i * 0.3); // curled corner
  }
  // drainpipe dripping
  p.rect(372, 0, 4, FLOOR - 6, R.iron, 2.4); p.rect(370, FLOOR - 8, 8, 4, R.iron, 2.8);
  const drop = (t * 1.3) % 1;
  p.set(374, Math.round(FLOOR - 4 + drop * 6), R.fog, 4);
  // gas lamp on a wall bracket
  const lx = 262, ly = 132;
  p.rect(lx - 30, ly - 6, 30, 2, R.iron, 3); p.line(lx - 30, ly + 8, lx - 6, ly - 4, R.iron, 2.6);
  p.rect(lx - 32, ly - 10, 4, 22, R.iron, 2.2);
  p.em = true;
  const fl = 0.35 * Math.sin(t * 11) * Math.sin(t * 6.7 + 1);
  for (let j = 0; j < 16; j++) for (let i = 0; i < 12; i++) p.set(lx - 6 + i, ly + j, R.glow, 5.6 + fl + (1 - Math.abs(i - 5.5) / 6) * 2);
  p.em = false;
  for (let j = 0; j < 5; j++) p.rect(lx - 8 + j, ly - 1 - j, 16 - 2 * j, 1, R.iron, 2.4);
  p.rect(lx - 8, ly + 16, 16, 2, R.iron, 2.6);
  p.addLight({ x: lx, y: ly + 8, r: 230, k: 5.4 + fl, d0: 0.2, d1: 0.7, halo: 46 });
  // the figure in the mouth of the passage
  if (o.shadow > 0) {
    p.d = 0.55;
    shadowMan(p, ax + aw / 2 + 4, FLOOR - 2, o.shadow);
  }
  // wet setts
  p.d = 0.45;
  let y = FLOOR, row = 0;
  while (y < H) {
    const hgt = 4 + Math.floor((y - FLOOR) / 14);
    const bw = 9 + Math.floor((y - FLOOR) / 7);
    const off = row % 2 ? Math.floor(bw / 2) : 0;
    for (let j = 0; j < hgt && y + j < H; j++)
      for (let x = -40; x < 760; x++) {
        const wx = x + off;
        const ix = ((wx % bw) + bw) % bw;
        const gap = ix === bw - 1 || j === hgt - 1;
        let l = gap ? 0.5 : 2.4 + hash(Math.floor(wx / bw), row, 4) * 1.1 + (j === 0 ? 0.9 : 0);
        const wet = fbm(x * 0.025, (y + j) * 0.05, 9) > 0.47;
        p.fl = wet ? 2 : 0;
        if (wet) l -= 0.9;
        p.set(x, y + j, R.cobble, l);
        p.fl = 0;
      }
    y += hgt; row++;
  }
  p.ox = 0;
  return { wetFrom: FLOOR, fog: alleyFog(t, o.fog ?? 1) };
}

export const alleyFog = (t: number, amt: number) => (x: number, y: number, depth: number) => {
  const roll = fbm(x * 0.01 + t * 0.07, y * 0.025 - t * 0.01, 11);
  const low = Math.max(0, (y - 170) / 160);
  const inArch = depth > 0.7 ? 0.25 : 0;
  return Math.max(0, (roll - 0.42) * 1.5 * (0.4 + low)) * amt + inArch * vnoise(x * 0.05 + t * 0.4, y * 0.05, 2);
};

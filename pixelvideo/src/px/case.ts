// Explainer sets for the letters and the hunt: the red-ink letter, newspapers, copycat letters, the Lusk parcel,
// a chalkboard tally, bloodhounds, the chalk message being washed away, and the "no tools" checklist.
import { H, Px, R, W, hash, sign, signS, signSW, signW, vnoise } from './engine';
import { man } from './people';
import { candle, clamp01, cross, desk, ease, envelope, newspaper, paper, parcel, penHand, print, scribble, stamp } from './kit';

// handwritten capitals: the 3x5 letters at scale k, each nudged a little so it looks written, not printed
export function scrawl(p: Px, x: number, y: number, s: string, r: number, l: number, k = 2, u = 1, seed = 3) {
  let cx = x;
  const n = Math.round(s.length * u);
  for (let c = 0; c < n; c++) {
    const dy = Math.round((hash(c, 0, seed) - 0.5) * 3), dx = Math.round((hash(c, 1, seed) - 0.5) * 2);
    signS(p, cx + dx, y + dy, s[c], r, l, k);
    cx += 4 * k + (s[c] === ' ' ? k : 0);
  }
}

// the "Dear Boss" letter on the agency desk: envelope slides in, letter written in red, signature at the foot
export function letterDesk(p: Px, t: number, o: { env?: number; write?: number; sig?: number; hand?: boolean }) {
  desk(p, t);
  const e = ease(o.env ?? 1);
  envelope(p, 40 - (1 - e) * 260, 196, 150, 92, { addr: ['CENTRAL NEWS OFFICE', 'LONDON CITY'] });
  // the letter
  const lx = 236, ly = 22;
  paper(p, lx, ly, 250, 316, { l: 5.3, fold: true, seed: 12 });
  scribble(p, lx + 18, ly + 34, 214, 16, { r: R.red, l: 3.8, u: o.write ?? 1, gap: 14, amp: 3, seed: 21 });
  const sig = o.sig ?? 0;
  if (sig > 0) scrawl(p, lx + 46, ly + 270, 'JACK THE RIPPER', R.red, 3.6, 2, clamp01(sig), 5);
  if (o.hand) {
    // nib at the end of the writing so far
    const u = o.write ?? 1;
    const row = Math.min(15, Math.floor(u * 16)), frac = u * 16 - row;
    penHand(p, lx + 18 + Math.round(frac * 214), ly + 34 + row * 14);
  }
}

// newspapers slapped down one on top of another
export function pressStack(p: Px, t: number, o: { n: number; heads?: string[] }) {
  desk(p, t, { lamp: [320, 20], k: 3.2 });
  const heads = o.heads ?? ['JACK THE RIPPER', 'THE WHITECHAPEL LETTER', 'DEAR BOSS', 'SIGNED IN RED INK'];
  const masts = ['THE DAILY ECHO', 'THE LONDON STAR', 'EVENING NEWS', 'THE ILLUSTRATED NEWS'];
  for (let k = 0; k < 4; k++) {
    const u = clamp01(o.n - k);
    if (u <= 0) continue;
    const land = ease(Math.min(1, u * 3));
    const x = 70 + k * 84 + (1 - land) * (k % 2 ? 300 : -300), y = 14 + (k % 2) * 18 + (1 - land) * -40;
    newspaper(p, x, y, 230, 320, heads[k], { mast: masts[k], seed: k * 5 });
  }
}

// copycat letters raining onto a growing pile
export function copycats(p: Px, t: number, o: { n: number }) {
  desk(p, t, { lamp: [320, 10], k: 3 });
  const N = Math.round(o.n);
  for (let i = 0; i < N; i++) {
    const x = Math.round(30 + hash(i, 1, 7) * 520), y = Math.round(20 + hash(i, 2, 7) * 270);
    const w = 58 + Math.round(hash(i, 3, 7) * 14), h = 36 + Math.round(hash(i, 4, 7) * 8);
    paper(p, x, y, w, h, { l: 4.6 + hash(i, 5, 7) * 1.2, seed: i });
    if (hash(i, 6, 7) > 0.5) scribble(p, x + 6, y + 10, w - 14, 2, { r: hash(i, 8, 7) > 0.5 ? R.red : R.ink, l: hash(i, 8, 7) > 0.5 ? 3.6 : 1.2, gap: 10, amp: 2, seed: i });
    else sign(p, x + 6, y + h - 12, 'DEAR BOSS', hash(i, 8, 7) > 0.5 ? R.red : R.ink, hash(i, 8, 7) > 0.5 ? 3.6 : 1.2);
    p.rect(x + w - 12, y + 4, 8, 9, R.red, 3.4);
  }
}

// a desk under a lamp in a newspaper office, someone forging the letter
export function hoax(p: Px, t: number, o: { u: number }) {
  letterDesk(p, t, { env: 0, write: 0.25 + o.u * 0.7, hand: true });
  // printed proofs and a candle in the newsroom
  paper(p, 520, 30, 100, 130, { l: 5, r: R.chalk, seed: 3 });
  print(p, 530, 44, 80, 34, { seed: 9, l: 1.6 });
  candle(p, 80, 120, t, { r: 260, k: 3.4 });
}

// the parcel sent to George Lusk, with the "From hell" letter beside it. The parcel stays closed.
export function luskParcel(p: Px, t: number, o: { letter?: number }) {
  desk(p, t, { lamp: [200, 40], k: 3.4 });
  parcel(p, 90, 110, 160, 120);
  const u = ease(o.letter ?? 1);
  if (u > 0) {
    const lx = 340 + (1 - u) * 300;
    paper(p, lx, 40, 210, 280, { l: 5.1, seed: 4, fold: true });
    scrawl(p, lx + 24, 64, 'FROM HELL', R.ink, 1.2, 3, 1, 8);
    scribble(p, lx + 20, 112, 170, 12, { r: R.ink, l: 1.2, gap: 14, amp: 3, seed: 31 });
  }
}

const HELD = [12, 37, 58, 81, 104, 133, 156, 187];
// a chalkboard tally at the police station: each figure stands for ten people questioned
export function tally(p: Px, t: number, o: { q: number; held: number }) {
  p.d = 1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.wood, 1.6 + ((x * 7 + y * 3) % 50 === 0 ? -0.6 : 0));
  // slate board
  const bx = 30, by = 26, bw = 580, bh = 300;
  for (let y = by; y < by + bh; y++) for (let x = bx; x < bx + bw; x++) {
    const smudge = vnoise(x * 0.02, y * 0.03, 4) > 0.8 ? 0.5 : 0;
    p.set(x, y, R.slate, 2.2 + smudge + (x < bx + 4 || y < by + 4 || x >= bx + bw - 4 || y >= by + bh - 4 ? -2 : 0));
  }
  for (let x = bx - 6; x < bx + bw + 6; x++) for (let j = 0; j < 6; j++) p.set(x, by + bh + j, R.wood, 3.4 - j * 0.3);
  // 20 x 10 little figures, filled row by row
  const cols = 20, rows = 10;
  const shown = Math.round(o.q * cols * rows);
  const heldN = Math.round(o.held * 8);
  for (let k = 0; k < cols * rows; k++) {
    if (k >= shown) break;
    const c = k % cols, r = Math.floor(k / cols);
    const x = bx + 34 + c * 26, y = by + 30 + r * 26;
    // about eighty were held: 8 figures (one per ten) light up amber
    const isHeld = HELD.slice(0, heldN).includes(k);
    const rr = isHeld ? R.glow : R.chalk;
    const l = isHeld ? 6 : 4.2;
    // head and body in chalk
    p.disc(x + 5, y + 3, 2.6, rr, l);
    p.poly([[x + 1, y + 16], [x + 2, y + 8], [x + 8, y + 8], [x + 9, y + 16]], rr, l);
  }
}

// a park at dawn: a constable walks two bloodhounds, noses down
export function hounds(p: Px, t: number) {
  // sky to grass
  for (let y = 0; y < 220; y++) for (let x = 0; x < W; x++) p.set(x, y, R.fog, 2 + (y / 220) * 3.2);
  // trees in the mist
  p.d = 0.9;
  for (let k = 0; k < 7; k++) {
    const tx = 40 + k * 96 + Math.round(hash(k, 0, 3) * 30), th = 70 + Math.round(hash(k, 1, 3) * 40);
    p.rect(tx, 220 - th, 5, th, R.fog, 1.6);
    for (let j = 0; j < 40; j++) for (let i = -26; i <= 26; i++) if ((i * i) / 676 + ((j - 20) * (j - 20)) / 400 < 1 && hash(tx + i, j, 5) > 0.1)
      p.set(tx + 2 + i, 220 - th - 20 + j, R.fog, 1.4 + (j > 26 ? -0.3 : 0));
  }
  for (let y = 220; y < H; y++) for (let x = 0; x < W; x++) p.set(x, y, R.grass, 2.6 + (y - 220) * 0.015 + (hash(x, y, 8) < 0.08 ? 0.8 : 0));
  p.d = 0.3;
  const walk = t * 18;
  const cx = 300 + Math.round(walk * 0.4);
  man(p, cx, 318, { coat: R.wool, hat: 'helmet' }, 1, t * 6.5);
  // two hounds ahead on leads
  for (const [dx, dy, ph] of [[60, 322, 0], [84, 312, 1.7]] as [number, number, number][]) {
    const hx = cx + dx, hy = dy;
    const st = Math.sin(t * 8 + ph);
    // body
    p.poly([[hx - 16, hy - 14], [hx + 10, hy - 16], [hx + 14, hy - 10], [hx - 16, hy - 8]], R.wood, 4);
    p.rect(hx - 16, hy - 14, 30, 3, R.wood, 5);
    // legs
    for (const [lx, s] of [[-14, 1], [-8, -1], [6, 1], [11, -1]] as [number, number][]) p.line(hx + lx, hy - 8, hx + lx + Math.round(st * 2 * s), hy, R.wood, 3, 2);
    // head down, long ears
    p.poly([[hx + 10, hy - 16], [hx + 22, hy - 8], [hx + 24, hy - 4], [hx + 14, hy - 6]], R.wood, 4.6);
    p.rect(hx + 12, hy - 12, 4, 8, R.wood, 2.6);
    p.set(hx + 16, hy - 11, R.ink, 0);
    // tail up
    p.line(hx - 16, hy - 14, hx - 22, hy - 22 + Math.round(st), R.wood, 4, 2);
    // lead
    p.line(cx + 6, 290, hx + 12, hy - 14, R.ink, 1);
  }
  return { ambient: 1.4, fog: (x: number, y: number) => clamp01(0.5 - y / 600) };
}

// a doorway: chalk lines on the brick above a scrap of cloth. `wipe` washes the chalk away left to right.
export function chalkWall(p: Px, t: number, o: { wipe: number; lantern?: number }) {
  p.d = 0.8;
  for (let y = 0; y < 300; y++)
    for (let x = 0; x < W; x++) {
      const row = Math.floor(y / 8), off = row % 2 ? 8 : 0;
      const mortar = y % 8 === 0 || (x + off) % 16 === 0;
      p.set(x, y, R.brick, 2.2 + (mortar ? -0.8 : 0) + (hash((x + off) >> 4, row, 6) - 0.5) * 0.5);
    }
  // dark stairwell opening on the right
  p.rect(430, 60, 150, 240, R.wool, 0.6);
  for (let j = 0; j < 6; j++) p.rect(430, 240 + j * 10, 150 - j * 18, 10, R.stone, 1.2 + j * 0.2);
  p.rect(424, 52, 162, 8, R.stone, 2.6); p.rect(424, 52, 8, 248, R.stone, 2.2);
  // pavement
  for (let y = 300; y < H; y++) for (let x = 0; x < W; x++) {
    const row = Math.floor((y - 300) / 10), off = row % 2 ? 12 : 0;
    p.set(x, y, R.stone, 2.4 + ((y - 300) % 10 === 0 || (x + off) % 24 === 0 ? -0.9 : 0) + (y < 302 ? 1 : 0));
  }
  // the chalk message: five lines of rough capitals, illegible at this distance
  const wx = 120 + o.wipe * 300;
  for (let r = 0; r < 5; r++)
    for (let c = 0; c < 22; c++) {
      if (hash(c, r, 12) < 0.18) continue;
      const x = 96 + c * 13 + Math.round((hash(c, r, 1) - 0.5) * 2), y = 110 + r * 22 + Math.round((hash(c, r, 2) - 0.5) * 3);
      if (x < wx - 120 + 0 && o.wipe > 0) continue;
      const seed = Math.floor(hash(c, r, 3) * 5);
      for (let k = 0; k < 4; k++) {
        const ax = x + Math.round(hash(c, r, k + 10 + seed) * 9), ay = y + Math.round(hash(c, r, k + 20) * 12);
        const bx = x + Math.round(hash(c, r, k + 30) * 9), by = y + Math.round(hash(c, r, k + 40 + seed) * 12);
        p.line(ax, ay, bx, by, R.chalk, 4.2);
      }
    }
  // wet smear where the sponge has passed
  if (o.wipe > 0) {
    p.d = 0.7;
    for (let y = 100; y < 230; y++) for (let x = 90; x < Math.min(410, wx - 120); x++) if (hash(x, y, 33) < 0.5) p.set(x, y, R.brick, 1.6);
    // the hand and sponge
    const hx = Math.min(420, wx - 120), hy = 150 + Math.round(Math.sin(t * 9) * 30);
    p.d = 0.2;
    p.rect(hx - 10, hy - 12, 22, 18, R.paper, 3.4);
    p.poly([[hx + 6, hy + 2], [hx + 40, hy + 110], [hx + 58, hy + 104], [hx + 16, hy - 4]], R.wool, 2.6);
    p.disc(hx + 4, hy - 4, 7, R.skin, 3.8);
  }
  // the scrap of cloth on the step: plain, pale fabric
  p.d = 0.4;
  p.poly([[300, 296], [336, 290], [346, 298], [312, 302]], R.chalk, 3.6);
  p.line(300, 296, 336, 290, R.chalk, 4.6);
  // a constable's lantern lights the wall from the left
  p.addLight({ x: 40, y: 200, r: 460, k: 3.4 * (o.lantern ?? 1), d0: -1, d1: 2 });
  p.em = true; p.rect(30, 190, 12, 14, R.glow, 6.4); p.em = false;
  p.addLight({ x: 36, y: 196, r: 30, k: 1, halo: 22 });
  return { ambient: 0.2 };
}

// "No fingerprints, no blood types, no DNA, no cameras": four icons on a card, each struck out as it is named
export function checklist(p: Px, t: number, o: { x: number[] }) {
  desk(p, t, { lamp: [320, 0], k: 3 });
  paper(p, 70, 18, 500, 324, { l: 5.5, seed: 8 });
  signS(p, 320 - Math.round(signSW('THE TOOLKIT IN 1888', 2) / 2), 32, 'THE TOOLKIT IN 1888', R.ink, 0.8, 2);
  p.rect(100, 50, 440, 1, R.ink, 2);
  const items = ['FINGERPRINTS', 'BLOOD TYPES', 'DNA', 'CAMERAS'];
  for (let k = 0; k < 4; k++) {
    const y = 66 + k * 66, ix = 128, iy = y + 26;
    // icon
    if (k === 0) { for (let r = 4; r <= 20; r += 4) for (let a = 0; a < 40; a++) { const an = (a / 40) * Math.PI * 1.7 - 2.4; p.set(Math.round(ix + Math.cos(an) * r * 0.8), Math.round(iy + Math.sin(an) * r), R.ink, 1); } }
    if (k === 1) { p.rect(ix - 6, iy - 22, 12, 40, R.chalk, 3.4); p.rect(ix - 6, iy, 12, 18, R.red, 3.4); p.rect(ix - 8, iy - 24, 16, 4, R.ink, 2); }
    if (k === 2) for (let j = -22; j <= 22; j++) { const a = j * 0.28; p.set(Math.round(ix + Math.sin(a) * 10), iy + j, R.ink, 1); p.set(Math.round(ix - Math.sin(a) * 10), iy + j, R.water, 4); if (j % 5 === 0) p.line(Math.round(ix + Math.sin(a) * 10), iy + j, Math.round(ix - Math.sin(a) * 10), iy + j, R.ink, 2.6); }
    if (k === 3) { p.rect(ix - 22, iy - 14, 44, 30, R.ink, 1.4); p.disc(ix, iy + 1, 10, R.ink, 3.2); p.disc(ix, iy + 1, 6, R.water, 3); p.rect(ix + 10, iy - 20, 10, 6, R.ink, 1.4); }
    signS(p, 190, y + 18, items[k], R.ink, 0.8, 3);
    if (k === 0) sign(p, 190 + signSW(items[k], 3) + 10, y + 26, '(NOT UNTIL 1901)', R.ink, 1.8);
    cross(p, ix, iy, 22, o.x[k] ?? 0);
  }
}

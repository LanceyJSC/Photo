// Hand-placed sets, part 6: the explainer cards and diagrams. Who each woman was, how many lodging houses, the
// letters with their real opening lines, the police numbers, what the witnesses saw, the suspects' case for and
// against, and how mitochondrial DNA is inherited.
import { Col, Frame, H, Lamp, W, draw, hash, spr, steps } from './core';
import { MAN_STILL, WOMAN, text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, candle, clamp01, desk, ease, envelope, glow, hand, paper, pin, stamp, vignette, wallpaper } from './kit';
import { scrawl } from './sets2';
import { bricks, whitechapel } from './street';
import { applyLight } from './core';
import { turnedAway } from './sets5';
import { hopGarden, swedenFarm, windsorView } from './sets8';

const lab = (f: Frame, x: number, y: number, s: string, fg: Col = 'pa5', bg: Col = 'ink0') => { f.rect(x - 2, y - 2, textW(s) + 4, 9, bg); text(f, x, y, s, fg); };
const slate = (f: Frame) => {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, hash(x, y, 401) < 0.05 ? 'sla2' : 'sla1');
  for (let i = 0; i < 5; i++) { const k: Col = i < 2 ? 'wd3' : 'wd1'; f.hline(i, W - 1 - i, i, k); f.hline(i, W - 1 - i, H - 1 - i, k); f.vline(i, i, H - 1 - i, k); f.vline(W - 1 - i, i, H - 1 - i, k); }
};
const reveal = (u: number, i: number, n: number) => clamp01(u * n - i);

// ---------------------------------------------------------------- small pictures for the women's cards
const HOPS = spr([
  '..g.....g..',
  '.gGg...gGg.',
  'gGLGg.gGLGg',
  '.gGg...gGg.',
  '..g..g..g..',
  '....gGg....',
  '...gGLGg...',
  '....gGg....',
  '.....g.....',
], { g: 'gr1', G: 'gr3', L: 'gr4' });
// The card's framed picture: a 1:1 crop from the full scene of that place, drawn and lit exactly as it is when it
// fills the screen, so the card and the scene that follows it match.
const PICS: Record<string, { scene: (g: Frame, t: number) => Scene; sx: number; sy: number; label: string }> = {
  nichols: { scene: (g, t) => turnedAway(g, t, { u: 0 }), sx: 150, sy: 40, label: 'THRAWL STREET' },
  chapman: { scene: (g, t) => windsorView(g, t, { drive: 0.3 }), sx: 118, sy: 34, label: 'WINDSOR' },
  stride: { scene: (g, t) => swedenFarm(g, t, { ship: 0.2 }), sx: 176, sy: 72, label: 'TORSLANDA, SWEDEN' },
  eddowes: { scene: (g, t) => hopGarden(g, t, { walk: 0 }), sx: 252, sy: 62, label: 'HOP GARDENS, KENT' },
  kelly: { scene: (g, t) => whitechapel(g, t, 120, {}), sx: 150, sy: 60, label: 'SPITALFIELDS' },
};
function cardPic(f: Frame, who: string, x: number, y: number, w: number, h: number, t: number) {
  const P = PICS[who];
  f.rect(x - 4, y - 4, w + 8, h + 8, 'goldD'); f.rect(x - 2, y - 2, w + 4, h + 4, 'gold');
  const g = new Frame();
  const sc = P.scene(g, t);
  applyLight(g, sc.lamps);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const k = g.c[(P.sy + j) * W + P.sx + i]; if (k) f.set(x + i, y + j, k, true); }
  f.rect(x, y, textW(P.label) + 8, 11, 'ink0'); text(f, x + 4, y + 2, P.label, 'pa5');
}
function vignettePic(f: Frame, who: string, x: number, y: number, w: number, h: number, t: number) {
  // a framed picture: each is a place in her life, not her death
  f.rect(x - 4, y - 4, w + 8, h + 8, 'goldD'); f.rect(x - 2, y - 2, w + 4, h + 4, 'gold');
  const sky = (a: Col, b: Col) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) f.set(x + i, y + j, j < h * 0.55 ? a : b); };
  if (who === 'nichols') {
    // a lodging-house doorway, the price board, five small children's shapes in the window
    sky('sky2', 'sky1');
    bricks(f, x, y + 20, x + w, y + h - 18, 1, 71);
    f.rect(x + 68, y + 58, 44, h - 76, 'stn2'); f.rect(x + 72, y + 62, 36, h - 80, 'wm1', true);
    for (let k = 0; k < 8; k++) f.rect(x + 90 + k * 2, y + h - 30 - k * 8, 18 - k * 2, 2, 'wm2', true);
    f.rect(x + 76, y + 70, 2, 3, 'wm5', true);
    f.rect(x + 50, y + 36, 80, 16, 'grn2'); text(f, x + 90 - textW('BEDS 4D') / 2, y + 42, 'BEDS 4D', 'gold');
    for (let y2 = y + h - 18; y2 < y + h; y2++) for (let i = 0; i < w; i++) f.set(x + i, y2, (i >> 3) % 2 ? 'pv2' : 'pv1');
    draw(f, WOMAN[0], x + 34, y + h - 18 - WOMAN[0].h + 3, { flip: true });
    text(f, x + 6, y + 6, 'THRAWL STREET', 'pa4');
  } else if (who === 'chapman') {
    // Windsor: the castle on its hill, a coach on the road
    sky('dw3', 'gr2');
    for (let i = 0; i < w; i++) { const hy = Math.round(y + h * 0.55 - Math.max(0, 30 - Math.abs(i - w * 0.6) * 0.4)); for (let j = hy; j < y + h * 0.6; j++) f.set(x + i, j, 'gr3'); }
    const cx = x + Math.round(w * 0.6), cy = y + Math.round(h * 0.55) - 30;
    f.rect(cx - 34, cy - 18, 68, 20, 'stn4'); f.rect(cx - 8, cy - 34, 16, 18, 'stn4');
    for (let i = -34; i < 34; i += 4) f.rect(cx + i, cy - 21, 2, 3, 'stn4');
    for (let i = -8; i < 8; i += 4) f.rect(cx + i, cy - 37, 2, 3, 'stn4');
    f.rect(cx - 30, cy - 10, 60, 1, 'stn3');
    for (let i = 0; i < w; i++) f.set(x + i, y + h - 22, 'pa3');
    // the coach
    const kx = x + 30 + Math.round((t * 6) % 40);
    f.rect(kx, y + h - 40, 26, 14, 'ink1'); f.rect(kx + 3, y + h - 37, 8, 6, 'wm3'); f.rect(kx - 2, y + h - 42, 30, 2, 'ink0');
    for (const wx of [kx + 4, kx + 22]) { f.rect(wx - 3, y + h - 27, 7, 7, 'ink0'); f.set(wx, y + h - 24, 'gold'); }
    f.rect(kx + 30, y + h - 36, 16, 8, 'dg1'); f.rect(kx + 44, y + h - 40, 5, 6, 'dg1');
    text(f, x + 6, y + 6, 'WINDSOR', 'ink0');
  } else if (who === 'stride') {
    // a red farmhouse with white corners in Sweden, a ship for the crossing to London
    sky('sea4', 'gr2');
    const hx = x + 40, hy = y + h - 30;
    f.rect(hx, hy - 34, 70, 34, 'rd1'); f.rect(hx, hy - 34, 3, 34, 'wh2'); f.rect(hx + 67, hy - 34, 3, 34, 'wh2');
    for (let j = 0; j < 20; j++) f.hline(hx - 4 + j, hx + 73 - j, hy - 35 - j, 'ink1');
    [hx + 12, hx + 48].forEach((wx) => { f.rect(wx, hy - 26, 10, 10, 'wh2'); f.rect(wx + 1, hy - 25, 8, 8, 'gl2'); });
    f.rect(hx + 30, hy - 18, 10, 18, 'wd2');
    // the flag
    const fx = x + w - 50, fy = y + 20;
    f.vline(fx - 1, fy, fy + 60, 'wh1');
    f.rect(fx, fy, 36, 22, 'sea2'); f.rect(fx + 10, fy, 5, 22, 'bY'); f.rect(fx, fy + 9, 36, 4, 'bY');
    text(f, x + 6, y + 6, 'SWEDEN', 'ink0');
  } else if (who === 'eddowes') {
    // hop gardens in Kent: tall poles strung with bines, a picker's basket
    sky('dw4', 'gr1');
    for (let k = 0; k < 7; k++) {
      const px = x + 12 + k * 28;
      f.vline(px, y + 14, y + h - 20, 'wd2');
      for (let j = y + 20; j < y + h - 26; j += 12) draw(f, HOPS, px - 5, j);
    }
    for (let i = 0; i < w; i++) f.set(x + i, y + 14, 'wd1');
    f.rect(x + w - 70, y + h - 34, 44, 20, 'dg2'); for (let i = 0; i < 44; i += 4) f.vline(x + w - 70 + i, y + h - 34, y + h - 15, 'dg1');
    text(f, x + 6, y + 4, 'KENT', 'ink0');
  } else {
    // Miller's Court: an arch off Dorset Street, a door with a number, and a question mark
    sky('sky1', 'sky0');
    bricks(f, x, y + 10, x + w, y + h - 16, 1, 72);
    for (let j = y + 40; j < y + h - 16; j++) for (let i = x + 70; i < x + 120; i++) if (j > y + 62 || Math.hypot(i - (x + 95), j - (y + 62)) < 25) f.set(i, j, 'out');
    f.rect(x + 132, y + 70, 30, 54, 'wd1'); f.rect(x + 135, y + 74, 24, 46, 'wd2');
    big(f, x + 141, y + 80, '13', 'cream', { s: 1 });
    for (let j = y + h - 16; j < y + h; j++) for (let i = 0; i < w; i++) f.set(x + i, j, 'pv1');
    big(f, x + 90, y + 72, '?', 'pa4', { s: 2 });
    text(f, x + 6, y + 4, "MILLER'S COURT", 'pa4');
  }
}
export const WOMEN: Record<string, { name: string; facts: string[]; when: string; where: string }> = {
  nichols: { name: 'MARY ANN NICHOLS', facts: ['KNOWN AS POLLY', 'AGED 43', 'MOTHER OF FIVE', 'TURNED AWAY: NO 4D FOR A BED'], when: '31 AUGUST 1888', where: "BUCK'S ROW" },
  chapman: { name: 'ANNIE CHAPMAN', facts: ['AGED 47', 'ONCE LIVED IN WINDSOR', "A COACHMAN'S WIFE", 'TURNED AWAY: NO BED MONEY'], when: '8 SEPTEMBER 1888', where: '29 HANBURY STREET' },
  stride: { name: 'ELIZABETH STRIDE', facts: ['AGED 44', 'BORN ON A FARM IN SWEDEN', 'CAME TO LONDON IN HER 20S'], when: '30 SEPTEMBER 1888', where: "DUTFIELD'S YARD, BERNER ST" },
  eddowes: { name: 'CATHERINE EDDOWES', facts: ['AGED 46', 'FROM WOLVERHAMPTON', 'BACK FROM HOP-PICKING IN KENT', 'HELD FOR DRUNKENNESS THAT NIGHT'], when: '30 SEPTEMBER 1888', where: 'MITRE SQUARE' },
  kelly: { name: 'MARY JANE KELLY', facts: ['ABOUT 25', 'HER PAST: LITTLE CONFIRMED', 'RENTED A ROOM IN MILLER\'S COURT'], when: '9 NOVEMBER 1888', where: "MILLER'S COURT, DORSET ST" },
};
export function bioCard(f: Frame, t: number, o: { who: keyof typeof WOMEN; u?: number }): Scene {
  wallpaper(f, 0, H, ['mr0', 'mr1', 'mr2']);
  const P = WOMEN[o.who];
  const u = clamp01(o.u ?? 1);
  paper(f, 18, 26, 224, 220, { tone: 5 });
  f.rect(26, 34, 208, 2, 'rd2');
  const nm = P.name.split(' ');
  const last = nm.pop() as string;
  bigC(f, 130, 44, nm.join(' '), 'ink0', { s: 1 });
  bigC(f, 130, 56, last, 'ink0', { s: 2 });
  f.hline(40, 220, 76, 'pa3');
  P.facts.forEach((s, i) => {
    if (reveal(u, i, P.facts.length + 1) <= 0) return;
    f.rect(36, 90 + i * 20, 4, 4, 'rd2');
    text(f, 46, 89 + i * 20, s, 'ink0');
  });
  if (reveal(u, P.facts.length, P.facts.length + 1) > 0) {
    f.hline(40, 220, 186, 'pa3');
    text(f, 130 - textW(P.when) / 2, 196, P.when, 'rd2');
    text(f, 130 - textW(P.where) / 2, 208, P.where, 'ink1');
  }
  cardPic(f, o.who, 262, 40, 196, 190, t);
  return { lamps: [], veils: [vignette(0.45)] };
}

// ---------------------------------------------------------------- 233 lodging houses, about 8,500 people a night
const HOUSE = spr(['..o..', '.ooo.', 'ooooo', 'oWoWo', 'ooooo'], { o: 'pa4', W: 'wm3' }, 'W');
export function lodgeStats(f: Frame, t: number, o: { n?: number; people?: number } = {}): Scene {
  slate(f);
  const n = Math.round(clamp01(o.n ?? 1) * 233);
  for (let i = 0; i < n; i++) draw(f, HOUSE, 24 + (i % 26) * 8, 40 + Math.floor(i / 26) * 8);
  big(f, 260, 44, String(n), 'pa5', { s: 4 });
  text(f, 262, 80, 'COMMON LODGING HOUSES', 'pa4');
  text(f, 262, 90, 'IN WHITECHAPEL', 'pa4');
  const p = clamp01(o.people ?? 0);
  if (p > 0) {
    const m = Math.round(p * 850);
    for (let i = 0; i < m; i++) { const x = 24 + (i % 50) * 4, y = 130 + Math.floor(i / 50) * 7; f.rect(x, y, 2, 2, 'wh1'); f.rect(x, y + 2, 2, 3, 'nv3'); }
    const num = Math.round(p * 8530);
    big(f, 260, 140, num.toLocaleString('en-GB'), 'pa5', { s: 3 });
    text(f, 262, 168, 'PEOPLE SLEEPING IN THEM', 'pa4');
    text(f, 262, 178, 'EACH NIGHT', 'pa4');
    text(f, 24, 252, 'EACH DOT = 10 PEOPLE', 'pa3');
  }
  text(f, 330, 252, 'POLICE COUNT, 1888', 'pa3');
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- a common lodging house dormitory
export function dorm(f: Frame, t: number): Scene {
  // whitewashed walls gone grey, a high window, a hanging lamp, two rows of narrow iron beds
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y < 150 ? ((x + y * 3) % 97 === 0 ? 'stn2' : 'stn3') : 'wd1');
  for (let y = 150; y < H; y++) for (let x = 0; x < W; x++) if (y % 9 === 0) f.set(x, y, 'wd0');
  f.hline(0, W - 1, 150, 'wd0'); f.hline(0, W - 1, 149, 'stn1');
  for (const wx of [60, 380]) { f.rect(wx, 30, 40, 56, 'stn1'); f.rect(wx + 3, 33, 34, 50, 'gl1'); f.vline(wx + 20, 33, 82, 'stn1'); f.hline(wx + 3, wx + 36, 58, 'stn1'); }
  // the rules board
  paper(f, 196, 26, 90, 64, { tone: 4 });
  bigC(f, 241, 32, 'RULES', 'ink0', { s: 1 });
  ['BEDS 4D A NIGHT', 'PAY BEFORE BED', 'OUT BY 10 AM', 'NO DRINK'].forEach((s, i) => text(f, 241 - textW(s) / 2, 46 + i * 10, s, 'ink1'));
  const bed = (x: number, y: number, s: number, seed: number, empty: boolean) => {
    const w = 40 * s, h = 10 * s;
    // iron frame
    f.rect(x, y - 12 * s, 2 * s, 16 * s, 'ir1'); f.rect(x + w - 2 * s, y - 8 * s, 2 * s, 12 * s, 'ir1');
    f.rect(x, y + 3 * s, w, 2 * s, 'ir1');
    // mattress and grey blanket
    f.rect(x + 2 * s, y - 2 * s, w - 4 * s, 5 * s, 'wh0');
    if (!empty) {
      // a sleeper under the blanket: a long lump, a head on the pillow
      for (let i = 0; i < w - 14 * s; i++) { const bump = Math.round(Math.sin((i / (w - 14 * s)) * Math.PI) * 3 * s); f.rect(x + 10 * s + i, y - 4 * s - bump, 1, 4 * s + bump, i % (6 * s) === 0 ? 'tw1' : 'tw2'); }
      f.rect(x + 3 * s, y - 5 * s, 7 * s, 4 * s, 'wh1');
      f.rect(x + 4 * s, y - 8 * s, 5 * s, 4 * s, hash(seed, 1, 5) < 0.5 ? 'hair1' : 'hair2');
      f.rect(x + 5 * s, y - 5 * s, 3 * s, 1 * s, 'skin1');
    } else f.rect(x + 3 * s, y - 4 * s, 7 * s, 3 * s, 'wh1');
  };
  for (let k = 0; k < 8; k++) bed(12 + k * 58, 172, 1, k, k === 5);
  for (let k = 0; k < 5; k++) bed(-10 + k * 100, 236, 2, k + 10, false);
  // the lamp
  f.vline(240, 0, 100, 'ir1');
  f.rect(234, 100, 13, 10, 'ir1'); f.rect(236, 102, 9, 6, 'wm4', true);
  const lamps: Lamp[] = [{ x: 240, y: 105, rx: 260, ry: 200, steps: 1, soft: true }];
  return { lamps, veils: [glow(240, 105, 16, 0.35), vignette(0.55)] };
}

// ---------------------------------------------------------------- the letters, with their real opening lines
export function dearBoss(f: Frame, t: number, o: { env?: number; lines?: number; sig?: number; card?: number } = {}): Scene {
  desk(f, 0, H, 1);
  const ev = clamp01(o.env ?? 1);
  // the envelope, addressed as it really was
  const ex = 20, ey = 30;
  if (ev > 0) {
    paper(f, ex, ey, 170, 100, { tone: 4 });
    f.rect(ex + 150, ey + 6, 12, 14, 'rd2'); f.rect(ex + 152, ey + 8, 8, 10, 'rd1');
    for (let a = 0; a < 6.28; a += 0.3) f.set(Math.round(ex + 136 + Math.cos(a) * 9), Math.round(ey + 14 + Math.sin(a) * 9), 'ink2');
    text(f, ex + 124, ey + 26, '27 SP 88', 'ink2');
    scrawl(f, ex + 30, ey + 44, 'THE BOSS', 'ink1', 1);
    scrawl(f, ex + 34, ey + 58, 'CENTRAL NEWS OFFICE', 'ink1', 1);
    scrawl(f, ex + 44, ey + 72, 'LONDON CITY', 'ink1', 1);
  }
  // the letter in red ink
  const lx = 206, ly = 14;
  paper(f, lx, ly, 260, 242, { tone: 5, fold: true });
  const L = clamp01(o.lines ?? 1);
  const lines = ['DEAR BOSS,', 'I KEEP ON HEARING THE POLICE', 'HAVE CAUGHT ME BUT THEY', "WONT FIX ME JUST YET."];
  lines.forEach((s, i) => { const u = clamp01(L * 4 - i); if (u > 0) scrawl(f, lx + 12 + (i ? 6 : 0), ly + 12 + i * 14, s, 'rd2', u); });
  if (L >= 1) hand(f, lx + 18, ly + 74, 224, 18, { k: 'rd1', gap: 7, seed: 12, upto: clamp01((o.sig ?? 0) * 1.5 + 0.4) });
  const sg = clamp01(o.sig ?? 0);
  if (sg > 0) {
    scrawl(f, lx + 120, ly + 206, 'YOURS TRULY', 'rd2', clamp01(sg * 2));
    scrawl(f, lx + 98, ly + 222, 'JACK THE RIPPER', 'rd2', clamp01(sg * 2 - 1));
  }
  // the postcard after the double event
  const cd = clamp01(o.card ?? 0);
  if (cd > 0) {
    const cx = Math.round(10 + (1 - ease(cd)) * -200), cy = 136;
    paper(f, cx, cy, 196, 118, { tone: 4 });
    f.rect(cx + 174, cy + 6, 14, 16, 'rd2');
    text(f, cx + 8, cy + 8, 'POSTCARD, 1 OCTOBER 1888', 'ink2');
    scrawl(f, cx + 8, cy + 24, "I WAS NOT CODDING", 'rd2', 1);
    scrawl(f, cx + 8, cy + 38, 'DEAR OLD BOSS...', 'rd2', 1);
    hand(f, cx + 10, cy + 56, 170, 3, { k: 'rd1', gap: 7, seed: 31 });
    scrawl(f, cx + 8, cy + 82, 'DOUBLE EVENT', 'rd2', 1);
    scrawl(f, cx + 8, cy + 96, 'THIS TIME', 'rd2', 1);
  }
  return { lamps: [{ x: 300, y: 40, rx: 300, ry: 240, steps: 1, soft: true }], veils: [vignette(0.45)] };
}
// the police poster: copies of the letter and the card, and a request to anyone who knew the hand
export function poster(f: Frame, t: number, o: { u?: number } = {}): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, 'brk1');
  bricks(f, 0, 0, W, H, 2, 91);
  const u = clamp01(o.u ?? 1);
  const px = 110, py = 12, pw = 260, ph = 246;
  paper(f, px, py, pw, ph, { tone: 5 });
  bigC(f, px + pw / 2, py + 10, 'METROPOLITAN POLICE', 'ink0', { s: 1 });
  f.hline(px + 10, px + pw - 10, py + 22, 'ink0');
  const l2 = 'FACSIMILE OF LETTER AND POST CARD';
  text(f, px + pw / 2 - textW(l2) / 2, py + 28, l2, 'ink0');
  const l3 = 'RECEIVED BY CENTRAL NEWS AGENCY';
  text(f, px + pw / 2 - textW(l3) / 2, py + 37, l3, 'ink1');
  // two small facsimiles
  if (u > 0.2) {
    paper(f, px + 14, py + 50, 110, 130, { tone: 4, shadow: false });
    scrawl(f, px + 18, py + 56, 'DEAR BOSS,', 'ink0', 1);
    hand(f, px + 20, py + 72, 96, 14, { k: 'ink0', gap: 7, seed: 4 });
    paper(f, px + 136, py + 50, 110, 80, { tone: 4, shadow: false });
    hand(f, px + 142, py + 58, 96, 9, { k: 'ink0', gap: 7, seed: 5 });
  }
  if (u > 0.5) {
    const s = ['ANY PERSON RECOGNISING', 'THE HANDWRITING IS REQUESTED', 'TO COMMUNICATE WITH THE', 'NEAREST POLICE STATION.'];
    s.forEach((q, i) => text(f, px + 136, py + 142 + i * 10, q, 'ink0'));
    text(f, px + 136, py + 192, '3RD OCTOBER 1888', 'ink1');
  }
  return { lamps: [], veils: [vignette(0.45)] };
}

// ---------------------------------------------------------------- the police numbers: interviewed, investigated, held
export function funnel(f: Frame, t: number, o: { u?: number } = {}): Scene {
  slate(f);
  const u = clamp01(o.u ?? 1);
  const rows: [number, string, string, Col][] = [[200, '2,000+', 'INTERVIEWED', 'wh1'], [30, '300+', 'INVESTIGATED', 'bY'], [8, 'ABOUT 80', 'HELD', 'rd3']];
  rows.forEach(([n, big1, s, k], r) => {
    const v = reveal(u, r, 3);
    if (v <= 0) return;
    const y0 = 34 + r * 76;
    const m = Math.round(n * ease(v));
    for (let i = 0; i < m; i++) { const x = 24 + (i % 40) * 6, y = y0 + Math.floor(i / 40) * 11; f.rect(x + 1, y, 2, 2, k); f.rect(x, y + 3, 4, 5, k); }
    big(f, 290, y0 + 6, big1, 'pa5', { s: 2 });
    text(f, 292, y0 + 26, s, 'pa4');
  });
  text(f, 24, 252, 'EACH FIGURE = 10 PEOPLE', 'pa3');
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- what they didn't have
const ICON: Record<string, string[]> = {
  print: ['..oooo..', '.o....o.', 'o.oooo.o', 'o.o..o.o', 'o.o.oo.o', 'o.o...o.', '.o.ooo..', '..o.....'],
  drop: ['...o....', '..ooo...', '.ooooo..', 'ooooooo.', 'ooooooo.', 'ooooooo.', '.ooooo..', '..ooo...'],
  dna: ['o.....o.', '.o...o..', '..ooo...', '..o.o...', '..ooo...', '.o...o..', 'o.....o.', 'o.....o.'],
  lab: ['..ooo...', '...o....', '...o....', '..ooo...', '.oo.oo..', 'o.ooo.o.', 'ooooooo.', '........'],
  radio: ['......o.', '.....o..', 'oooooo..', 'o....o..', 'o.oo.o..', 'o....o..', 'oooooo..', '........'],
};
export const TOOL_ROWS: [string, string, string][] = [
  ['print', 'FINGERPRINTS', 'SCOTLAND YARD FROM 1901'],
  ['drop', 'BLOOD GROUPS', 'DISCOVERED IN 1901'],
  ['dna', 'DNA TESTING', '1980S'],
  ['lab', 'CRIME LAB', 'NOT YET'],
  ['radio', 'POLICE RADIO', 'NOT YET'],
];
export function tools(f: Frame, t: number, o: { x?: number[]; whistle?: number } = {}): Scene {
  slate(f);
  bigC(f, 240, 16, 'IN 1888 THE POLICE HAD NO...', 'pa5', { s: 1 });
  f.hline(60, 420, 28, 'pa3');
  TOOL_ROWS.forEach(([ic, name, when], i) => {
    const y = 42 + i * 36;
    draw(f, spr(ICON[ic], { o: 'pa4' }), 70, y, { s: 2 });
    big(f, 100, y + 2, name, 'pa5', { s: 1 });
    text(f, 100, y + 13, when, 'pa3');
    const x = clamp01((o.x ?? [])[i] ?? 0);
    if (x > 0) {
      const n = Math.round(x * 20);
      for (let j = 0; j < n; j++) { f.rect(64 + j, y - 2 + j, 3, 2, 'rd3'); f.rect(83 - j, y - 2 + j, 3, 2, 'rd3'); }
    }
  });
  const w = clamp01(o.whistle ?? 0);
  if (w > 0) {
    paper(f, 300, 70, 150, 120, { tone: 5 });
    // a police whistle
    f.rect(330, 110, 50, 14, 'stn4'); f.rect(330, 110, 50, 2, 'wh2'); f.rect(380, 106, 10, 22, 'stn4'); f.rect(318, 114, 12, 6, 'stn3');
    f.rect(350, 112, 8, 4, 'out');
    for (let a = 0; a < 6.28; a += 0.25) f.set(Math.round(336 + Math.cos(a) * 12), Math.round(140 + Math.sin(a) * 8), 'ir3');
    text(f, 375 - textW('ALL A CONSTABLE HAD:') / 2, 160, 'ALL A CONSTABLE HAD:', 'ink0');
    text(f, 375 - textW('A WHISTLE') / 2, 170, 'A WHISTLE', 'rd2');
  }
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- what the witnesses said they saw
function figure(f: Frame, x: number, y: number, hat: 'deer' | 'cap', s = 3) {
  // a faceless outline: the shape of the hat and coat is the whole point
  const g = new Frame();
  draw(g, MAN_STILL, 0, 10, { swap: { k: 'out', K: 'out', x: 'out', s: 'out', S: 'out', e: 'out', w: 'out', c: 'out', C: 'out', d: 'out', u: 'out', t: 'out', T: 'out', b: 'out' } });
  for (let i = 0; i < 14; i++) for (let j = 0; j < 14; j++) g.c[j * W + i] = null;
  if (hat === 'deer') { g.rect(3, 6, 8, 5, 'out'); g.rect(1, 10, 12, 2, 'out'); g.rect(6, 4, 2, 2, 'out'); g.rect(4, 11, 7, 3, 'out'); }
  else { g.rect(3, 7, 8, 4, 'out'); g.rect(3, 11, 12, 2, 'out'); g.rect(4, 13, 7, 2, 'out'); }
  for (let j = 0; j < 50; j++) for (let i = 0; i < 16; i++) if (g.c[j * W + i]) f.rect(x + i * s, y + j * s, s, s, 'ink0');
}
export function witnesses(f: Frame, t: number, o: { u?: number } = {}): Scene {
  wallpaper(f, 0, H, ['nv0', 'nv1', 'nv2']);
  const u = clamp01(o.u ?? 1);
  const cards: { x: number; where: string; who: string; lines: string[]; hat: 'deer' | 'cap' }[] = [
    { x: 16, where: 'HANBURY STREET, 5:30 AM', who: 'WITNESS: ELIZABETH LONG', lines: ['OVER 40', 'DEERSTALKER HAT', 'DARK COAT'], hat: 'deer' },
    { x: 248, where: 'NEAR MITRE SQUARE, 1:35 AM', who: 'WITNESS: JOSEPH LAWENDE', lines: ['ABOUT 30', 'PEAKED CLOTH CAP', 'LOOKED LIKE', 'A SAILOR'], hat: 'cap' },
  ];
  cards.forEach((c, i) => {
    const v = reveal(u, i, 2);
    if (v <= 0) return;
    const y = Math.round(20 + (1 - ease(v)) * 30);
    paper(f, c.x, y, 216, 232, { tone: 5 });
    text(f, c.x + 108 - textW(c.where) / 2, y + 10, c.where, 'rd2');
    text(f, c.x + 108 - textW(c.who) / 2, y + 20, c.who, 'ink1');
    f.hline(c.x + 12, c.x + 204, y + 30, 'pa3');
    figure(f, c.x + 14, y + 38, c.hat, 3);
    c.lines.forEach((s, k) => { if (!(c.hat === 'cap' && k === 3)) f.rect(c.x + 80, y + 70 + k * 22, 4, 4, 'rd2'); big(f, c.x + 90, y + 68 + k * 22, s, 'ink0', { s: 1 }); });
  });
  return { lamps: [], veils: [vignette(0.4)] };
}

// ---------------------------------------------------------------- the suspects: for and against
export const SUSPECTS: Record<string, { name: string; who: string; for: string[]; against: string[]; verdict: string }> = {
  druitt: { name: 'MONTAGUE DRUITT', who: 'BARRISTER AND TEACHER', for: ['FOUND IN THE THAMES, DEC 1888', 'HIS FAMILY SUSPECTED HIM,', 'SAID MACNAGHTEN'], against: ['MACNAGHTEN GOT BASIC', 'FACTS ABOUT HIM WRONG', 'NOTHING PLACES HIM THERE'], verdict: 'UNPROVEN' },
  ostrog: { name: 'MICHAEL OSTROG', who: 'RUSSIAN-BORN THIEF AND CON MAN', for: ['A KNOWN CRIMINAL', 'NAMED BY MACNAGHTEN'], against: ['MOST LIKELY IN A FRENCH', 'PRISON AT THE TIME'], verdict: 'UNLIKELY' },
  kosminski: { name: 'AARON KOSMINSKI', who: 'POLISH-BORN HAIRDRESSER', for: ['LIVED IN WHITECHAPEL', 'TWO SENIOR OFFICERS SAID', 'A WITNESS NAMED HIM'], against: ['NO OFFICIAL RECORD OF', 'THAT IDENTIFICATION', 'SENT TO AN ASYLUM, 1891'], verdict: 'UNPROVEN' },
};
export function suspectCard(f: Frame, t: number, o: { who: keyof typeof SUSPECTS; u?: number }): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, hash(x, y, 71) < 0.18 ? 'dg1' : hash(x, y, 71) > 0.9 ? 'dg3' : 'dg2');
  const S = SUSPECTS[o.who];
  const u = clamp01(o.u ?? 1);
  paper(f, 24, 16, 432, 238, { tone: 5 });
  pin(f, 240, 20);
  // a faceless head-and-shoulders, like the board's card
  for (let y = 0; y < 70; y++) for (let x = 0; x < 70; x++) {
    const head = Math.hypot((x - 35) / 15, (y - 24) / 18) < 1, sh = y > 44 && Math.abs(x - 35) < 10 + (y - 44) * 1.2;
    f.set(40 + x, 34 + y, head || sh ? 'ink1' : 'pa4');
  }
  f.rect(38, 32, 74, 2, 'pa2'); f.rect(38, 104, 74, 2, 'pa2');
  big(f, 124, 40, S.name, 'ink0', { s: 2 });
  text(f, 126, 62, S.who, 'ink1');
  f.hline(40, 440, 116, 'pa3');
  const col = (x: number, title: string, rows: string[], k: Col, v: number) => {
    if (v <= 0) return;
    big(f, x, 126, title, k, { s: 1 });
    rows.forEach((s, i) => text(f, x, 142 + i * 12, s, 'ink0'));
  };
  col(46, 'FOR', S.for, 'grn3', reveal(u, 0, 3));
  col(250, 'AGAINST', S.against, 'rd2', reveal(u, 1, 3));
  const v = reveal(u, 2, 3);
  if (v > 0) stamp(f, 340, 70, S.verdict, ease(v), 'rd2');
  return { lamps: [], veils: [vignette(0.4)] };
}
export function others(f: Frame, t: number, o: { n?: number; stamp?: number } = {}): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, hash(x, y, 71) < 0.18 ? 'dg1' : hash(x, y, 71) > 0.9 ? 'dg3' : 'dg2');
  const cards: [string, string, string[]][] = [
    ['FRANCIS TUMBLETY', 'AMERICAN QUACK DOCTOR', ['ARRESTED IN LONDON, NOV 1888,', 'ON A DIFFERENT CHARGE.', 'FLED TO AMERICA.']],
    ['WALTER SICKERT', 'PAINTER', ['LETTERS SUGGEST HE WAS', 'IN FRANCE FOR MOST OF', 'THE MURDERS.']],
    ['JAMES MAYBRICK', 'COTTON MERCHANT', ['A DIARY TURNED UP IN 1992.', 'MOST HISTORIANS THINK', "IT'S A FAKE."]],
  ];
  const n = (o.n ?? 3);
  cards.forEach(([nm, who, rows], i) => {
    const v = clamp01(n - i);
    if (v <= 0) return;
    const x = 14 + i * 156, y = Math.round(28 + (1 - ease(v)) * 40);
    paper(f, x, y, 146, 200, { tone: 5 });
    pin(f, x + 73, y + 4);
    for (let yy = 0; yy < 50; yy++) for (let xx = 0; xx < 50; xx++) {
      const head = Math.hypot((xx - 25) / 11, (yy - 17) / 13) < 1, sh = yy > 31 && Math.abs(xx - 25) < 7 + (yy - 31) * 1.2;
      f.set(x + 48 + xx, y + 16 + yy, head || sh ? 'ink1' : 'pa4');
    }
    text(f, x + 73 - textW(nm) / 2, y + 76, nm, 'ink0');
    text(f, x + 73 - textW(who) / 2, y + 86, who, 'ink1');
    f.hline(x + 10, x + 136, y + 96, 'pa3');
    rows.forEach((s, k) => text(f, x + 8, y + 104 + k * 11, s, 'ink0'));
  });
  const st = clamp01(o.stamp ?? 0);
  if (st > 0) stamp(f, 240, 250, 'NO SOLID EVIDENCE', ease(st), 'rd2');
  return { lamps: [], veils: [vignette(0.4)] };
}

// ---------------------------------------------------------------- the shawl
export function shawl(f: Frame, t: number, o: { tags?: number } = {}): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, ((x >> 4) + (y >> 4)) % 2 ? 'cy1' : 'cy0');
  // the shawl laid out flat on a white sheet, under glass: faded brown silk with a border of daisies
  f.rect(70, 34, 340, 196, 'wh1'); f.rect(74, 38, 332, 188, 'wh2');
  for (let y = 54; y < 214; y++) for (let x = 96; x < 384; x++) {
    let k: Col = ((x + y) % 11 === 0) ? 'dg2' : 'dg3';
    const bx = Math.min(x - 96, 383 - x), by = Math.min(y - 54, 213 - y);
    const edge = Math.min(bx, by);
    if (edge < 22) {
      k = 'pa3';
      const cx = (x - 96) % 22, cy = (y - 54) % 22;
      const d = Math.hypot(cx - 11, cy - 11);
      if (edge < 22 && d < 7 && d > 3 && Math.floor(Math.atan2(cy - 11, cx - 11) * 2.5) % 2 === 0) k = 'bPu';
      if (d < 3) k = 'bY';
    }
    if (edge === 22 || edge === 0) k = 'dg1';
    f.set(x, y, k);
  }
  // tassels
  for (let x = 98; x < 384; x += 4) { f.vline(x, 214, 222, 'dg2'); f.vline(x, 46, 53, 'dg2'); }
  // glare across the glass
  for (let i = 0; i < 60; i++) for (let j = 0; j < 3; j++) f.set(140 + i + j * 2, 60 + i, 'wh2');
  const g = clamp01(o.tags ?? 1);
  if (g > 0) lab(f, 110, 18, 'SAID TO BE FROM MITRE SQUARE, 1888', 'pa5', 'ink0');
  if (g > 0.5) lab(f, 110, 30, 'BOUGHT AT AUCTION IN 2007', 'ink0', 'gold');
  return { lamps: [], veils: [vignette(0.4)] };
}

// ---------------------------------------------------------------- mitochondrial DNA: passed from a mother to all her children
const PERSON = (f: Frame, x: number, y: number, female: boolean, mt: Col, faded = false) => {
  const k: Col = faded ? 'stn3' : 'pa5';
  f.rect(x - 3, y, 7, 7, k);
  if (female) { for (let j = 0; j < 10; j++) f.hline(x - 2 - Math.floor(j / 2), x + 2 + Math.floor(j / 2), y + 8 + j, k); }
  else f.rect(x - 4, y + 8, 9, 10, k);
  // the mitochondrial type, as a coloured dot
  f.rect(x - 2, y + 21, 5, 5, 'out'); f.rect(x - 1, y + 22, 3, 3, mt);
};
export function mtTree(f: Frame, t: number, o: { u?: number; compare?: number } = {}): Scene {
  slate(f);
  const u = clamp01(o.u ?? 1), cmp = clamp01(o.compare ?? 0);
  if (cmp <= 0) {
    bigC(f, 240, 12, 'MITOCHONDRIAL DNA', 'pa5', { s: 1 });
    const s1 = 'PASSED FROM A MOTHER TO ALL HER CHILDREN';
    text(f, 240 - textW(s1) / 2, 24, s1, 'pa4');
    // four generations. Red: the line from the first mother. Blue: from women who married in.
    const R: Col = 'rd3', B: Col = 'sea4', G: Col = 'bY';
    const gens: { x: number; f: boolean; mt: Col; p?: number }[][] = [
      [{ x: 200, f: true, mt: R }, { x: 280, f: false, mt: G }],
      [{ x: 120, f: true, mt: R, p: 0 }, { x: 200, f: false, mt: R, p: 0 }, { x: 280, f: false, mt: R, p: 0 }, { x: 330, f: true, mt: B }],
      [{ x: 80, f: true, mt: R, p: 0 }, { x: 150, f: false, mt: R, p: 0 }, { x: 290, f: true, mt: B, p: 3 }, { x: 360, f: false, mt: B, p: 3 }],
      [{ x: 60, f: true, mt: R, p: 0 }, { x: 110, f: false, mt: R, p: 0 }, { x: 290, f: false, mt: B, p: 2 }],
    ];
    const GY = [40, 98, 156, 214];
    gens.forEach((row, g) => {
      if (reveal(u, g, 4) <= 0) return;
      row.forEach((p) => {
        if (g > 0 && p.p !== undefined) {
          const par = gens[g - 1][p.p];
          const line: Col = par.f ? (par.mt === R ? 'rd2' : 'sea3') : 'stn2';
          for (let y = GY[g - 1] + 28; y < GY[g]; y++) f.set(Math.round(par.x + (p.x - par.x) * (y - GY[g - 1] - 28) / (GY[g] - GY[g - 1] - 28)), y, line);
        }
        PERSON(f, p.x, GY[g], p.f, p.mt);
      });
      if (g === 0) { f.hline(206, 274, GY[0] + 10, 'pa3'); }
      if (g === 1) { f.hline(286, 324, GY[1] + 10, 'pa3'); }
    });
    if (u >= 1) {
      paper(f, 380, 150, 90, 70, { tone: 5 });
      text(f, 388, 158, 'SONS CARRY IT', 'ink0'); text(f, 388, 168, 'BUT DON\'T', 'ink0'); text(f, 388, 178, 'PASS IT ON', 'ink0');
      text(f, 388, 194, 'SO IT LINKS', 'rd2'); text(f, 388, 204, 'RELATIVES', 'rd2');
    }
  } else {
    // the comparisons the 2019 study reported
    bigC(f, 240, 14, 'WHAT THE 2019 STUDY REPORTED', 'pa5', { s: 1 });
    const bars = (x: number, y: number, seed: number, n = 16) => { for (let i = 0; i < n; i++) f.rect(x + i * 6, y, 5, 12, (['rd3', 'bY', 'sea4', 'gr4'] as Col[])[Math.floor(hash(i, seed, 9) * 4)]); };
    const row = (y: number, left: string, right: string, seed: number, v: number) => {
      if (v <= 0) return;
      paper(f, 26, y, 428, 92, { tone: 5 });
      // a stain on the shawl
      f.rect(44, y + 18, 40, 30, 'dg3'); f.rect(54, y + 26, 14, 10, 'dg1');
      text(f, 40, y + 56, left, 'ink0');
      bars(100, y + 28, seed);
      if (v > 0.4) {
        draw(f, WOMAN[0], 400, y + 14, { swap: { b: 'stn2', B: 'stn3', W: 'stn3', w: 'stn2', f: 'stn1', d: 'stn1', k: 'stn2', K: 'stn3', h: 'stn3' } });
        text(f, 300, y + 56, right, 'ink0');
        bars(260, y + 28, seed);
      }
      if (v > 0.8) { text(f, 200, y + 72, 'MATCH, THEY SAID', 'grn3'); f.hline(200, 263, y + 79, 'grn3'); }
    };
    row(40, 'SAMPLE A', "EDDOWES' DESCENDANT", 1, clamp01(cmp * 2));
    row(150, 'SAMPLE B', "KOSMINSKI'S SISTER'S", 2, clamp01(cmp * 2 - 1));
    if (cmp > 0.75) text(f, 300, 216, 'DESCENDANT', 'ink0');
  }
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- the three problems
export function problems(f: Frame, t: number, o: { n?: number; open?: number } = {}): Scene {
  slate(f);
  bigC(f, 240, 14, 'THREE BIG PROBLEMS', 'pa5', { s: 2 });
  const n = o.n ?? 3;
  const cards: [string, string[]][] = [
    ['1', ['NO RECORD LINKS', 'THIS SHAWL TO EDDOWES', 'OR MITRE SQUARE']],
    ['2', ['HANDLED BY MANY', 'PEOPLE FOR MORE', 'THAN A CENTURY']],
    ['3', ['MITOCHONDRIAL DNA', 'IS SHARED BY MANY', 'UNRELATED PEOPLE']],
  ];
  cards.forEach(([num, rows], i) => {
    const v = clamp01(n - i);
    if (v <= 0) return;
    const x = 16 + i * 152, y = Math.round(46 + (1 - ease(v)) * 30);
    paper(f, x, y, 144, 200, { tone: 5 });
    big(f, x + 10, y + 8, num, 'rd2', { s: 3 });
    // icons
    if (i === 0) {
      f.rect(x + 50, y + 40, 44, 30, 'dg3'); for (let k = 0; k < 4; k++) f.rect(x + 52 + k * 11, y + 42, 4, 4, 'bPu');
      for (let k = 0; k < 3; k++) { f.rect(x + 40 + k * 14, y + 84, 10, 6, 'ir3'); f.rect(x + 42 + k * 14, y + 86, 6, 2, 'pa5'); }
      f.rect(x + 66, y + 80, 4, 14, 'pa5'); f.set(x + 67, y + 82, 'rd2');
      big(f, x + 100, y + 76, '?', 'rd2', { s: 2 });
    } else if (i === 1) {
      for (let k = 0; k < 6; k++) { const hx = x + 22 + (k % 3) * 38, hy = y + 40 + Math.floor(k / 3) * 30; f.rect(hx, hy + 6, 16, 12, (['skin1', 'skin2', 'skin3'] as Col[])[k % 3]); for (let q = 0; q < 4; q++) f.rect(hx + q * 4, hy, 3, 7, (['skin1', 'skin2', 'skin3'] as Col[])[k % 3]); }
    } else {
      for (let k = 0; k < 24; k++) { const px = x + 16 + (k % 8) * 15, py = y + 40 + Math.floor(k / 8) * 18; f.rect(px, py, 5, 5, 'pa2'); f.rect(px - 1, py + 6, 7, 7, 'pa2'); f.rect(px + 1, py + 14, 3, 3, hash(k, 2, 3) < 0.4 ? 'rd3' : 'sea4'); }
    }
    rows.forEach((s, k) => text(f, x + 72 - textW(s) / 2, y + 120 + k * 12, s, 'ink0'));
  });
  const op = clamp01(o.open ?? 0);
  if (op > 0) stamp(f, 240, 150, 'CASE STILL OPEN', ease(op), 'rd2');
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- a book on a desk: Rubenhold's study of the five
export function book(f: Frame, t: number): Scene {
  desk(f, 0, H, 1);
  const bx = 150, by = 30, bw = 180, bh = 220;
  f.rect(bx + 4, by + 4, bw, bh, 'out');
  for (let y = by; y < by + bh; y++) for (let x = bx; x < bx + bw; x++) f.set(x, y, x < bx + 10 ? 'mr0' : 'mr1');
  bigC(f, bx + bw / 2 + 5, by + 40, 'THE FIVE', 'pa5', { s: 3 });
  f.hline(bx + 30, bx + bw - 20, by + 74, 'gold');
  ['MARY ANN', 'ANNIE', 'ELIZABETH', 'CATHERINE', 'MARY JANE'].forEach((n, i) => text(f, bx + bw / 2 + 5 - textW(n) / 2, by + 90 + i * 12, n, 'cream'));
  f.hline(bx + 30, bx + bw - 20, by + 156, 'gold');
  bigC(f, bx + bw / 2 + 5, by + 172, 'HALLIE', 'gold', { s: 1 }); bigC(f, bx + bw / 2 + 5, by + 184, 'RUBENHOLD', 'gold', { s: 1 });
  text(f, bx + bw / 2 + 5 - textW('2019') / 2, by + 200, '2019', 'cream');
  const lamps: Lamp[] = candle(f, 70, 230, t, { r: 120 }).map((L) => ({ ...L, steps: 2, soft: true }));
  return { lamps, veils: [glow(70, 213, 18, 0.45), vignette(0.5)] };
}

// ---------------------------------------------------------------- Booth's volumes on a shelf
export function boothShelf(f: Frame, t: number): Scene {
  wallpaper(f, 0, H, ['grn0', 'grn1', 'grn2']);
  for (let y = 196; y < 206; y++) f.hline(20, 460, y, y === 196 ? 'wd4' : 'wd2');
  for (let k = 0; k < 17; k++) {
    const x = 40 + k * 24, h = 120 + (k % 3) * 4;
    f.rect(x, 196 - h, 22, h, k % 2 ? 'mr1' : 'mr2'); f.vline(x, 196 - h, 195, 'mr0');
    f.rect(x + 3, 196 - h + 12, 16, 3, 'gold'); f.rect(x + 3, 196 - 20, 16, 3, 'gold');
    text(f, x + 7, 196 - h + 30, String(k + 1).padStart(2, ' '), 'gold');
  }
  paper(f, 110, 214, 260, 40, { tone: 5 });
  bigC(f, 240, 220, 'LIFE AND LABOUR OF THE', 'ink0', { s: 1 });
  bigC(f, 240, 232, 'PEOPLE IN LONDON', 'ink0', { s: 1 });
  text(f, 240 - textW('CHARLES BOOTH, 17 VOLUMES') / 2, 244, 'CHARLES BOOTH, 17 VOLUMES', 'ink1');
  return { lamps: [{ x: 240, y: 60, rx: 300, ry: 200, steps: 1, soft: true }], veils: [vignette(0.45)] };
}
void bigW; void steps; void envelope;

// Hand-placed sets, part 5: places at street level. A lodging-house door in Thrawl Street, the workhouse casual ward,
// Dutfield's Yard with the pony and cart, the police station at Bishopsgate, the doorway in Goulston Street, a police
// beat on the map, and portrait busts for the officials. No bodies, no blood: what happened is told, not shown.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { CONSTABLE, DOOR, LAMP, MAN, MAN_STILL, WINDOW_DARK, WINDOW_LIT, WOMAN, text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, clamp01, ease, glow, paper, vignette } from './kit';
import { PAVE, bricks, cornice, sky, street, stringCourse } from './street';
import { clockFace, mp, whiteMap } from './sets4';

const plate = (f: Frame, x: number, y: number, s: string) => {
  const w = textW(s) + 8;
  f.rect(x, y, w, 11, 'out'); f.rect(x + 1, y + 1, w - 2, 9, 'wh2'); f.rect(x + 2, y + 2, w - 4, 7, 'wh2');
  f.hline(x + 2, x + w - 3, y + 2, 'wh1');
  text(f, x + 4, y + 3, s, 'ink0');
};
const lab = (f: Frame, x: number, y: number, s: string, fg: Col = 'pa5', bg: Col = 'ink0') => { f.rect(x - 2, y - 2, textW(s) + 4, 9, bg); text(f, x, y, s, fg); };
export function timeCard(f: Frame, x: number, y: number, hh: number, mm: number, sub = '30 SEP 1888') {
  paper(f, x, y, 96, 50, { tone: 5 });
  clockFace(f, x + 22, y + 25, 17, hh, mm);
  big(f, x + 46, y + 10, `${hh}:${String(mm).padStart(2, '0')}`, 'ink0', { s: 1 });
  text(f, x + 47, y + 22, 'AM', 'ink1');
  text(f, x + 47, y + 32, sub.slice(0, 6), 'rd2'); text(f, x + 47, y + 40, sub.slice(7), 'ink1');
}
const DEPUTY_SWAP = { c: 'wh1', C: 'wh2', d: 'wh0', k: 'hair1', K: 'hair2' } as Record<string, Col>;
const TWEED = { c: 'tw1', C: 'tw2', d: 'tw0', k: 'wd1', K: 'wd3' } as Record<string, Col>;
export { TWEED };

// ---------------------------------------------------------------- a lodging-house door, Thrawl Street
export function turnedAway(f: Frame, t: number, o: { u?: number; street?: string } = {}): Scene {
  sky(f, t, 0);
  bricks(f, 0, 40, W, PAVE, 1, 21);
  cornice(f, 0, W, 40);
  stringCourse(f, 0, W, 120);
  // windows: upstairs dormitories, a few lit
  [30, 92, 300, 362, 424].forEach((x, i) => draw(f, i % 2 ? WINDOW_LIT : WINDOW_DARK, x, 58));
  [30, 362, 424].forEach((x, i) => draw(f, i === 1 ? WINDOW_LIT : WINDOW_DARK, x, 138));
  // the open door: a warm hall with a gas jet and the stairs
  const dx = 186, dw = 40, dy = 126;
  f.rect(dx - 4, dy - 6, dw + 8, PAVE - dy + 6, 'stn2');
  f.rect(dx - 3, dy - 5, dw + 6, 4, 'stn3');
  for (let y = dy; y < PAVE; y++) for (let x = dx; x < dx + dw; x++) {
    let k: Col = y > PAVE - 12 ? 'wd2' : 'wm1';
    if (y < PAVE - 12 && (x - dx) > 24 && ((x - dx) - 24) * 1.6 > (PAVE - 12 - y) * 0.5 && ((y - dy) % 6 === 0)) k = 'wd3';
    if (y < dy + 30 && (x - dx) < 8) k = 'wm2';
    f.set(x, y, k, true);
  }
  f.rect(dx + 5, dy + 6, 2, 3, 'wm6', true);
  // the open door leaf, folded back
  f.rect(dx + dw, dy, 6, PAVE - dy, 'wd1'); f.vline(dx + dw + 5, dy, PAVE - 1, 'wd0');
  // step
  f.rect(dx - 6, PAVE - 2, dw + 14, 3, 'stn3'); f.hline(dx - 6, dx + dw + 7, PAVE - 2, 'stn4');
  // the board over the door
  const bw = 130, bx = dx + dw / 2 - bw / 2;
  f.rect(bx, 92, bw, 24, 'out'); f.rect(bx + 1, 93, bw - 2, 22, 'grn1'); f.rect(bx + 2, 94, bw - 4, 20, 'grn2');
  bigC(f, dx + dw / 2, 97, 'LODGING HOUSE', 'gold', { s: 1 });
  text(f, dx + dw / 2 - textW('SINGLE BEDS 4D  DOUBLE 8D') / 2, 107, 'SINGLE BEDS 4D  DOUBLE 8D', 'cream');
  plate(f, 40, 108, o.street ?? 'THRAWL STREET');
  // the deputy in the doorway, and Polly on the step
  const u = clamp01(o.u ?? 0);
  draw(f, MAN_STILL, dx + 12, PAVE - 3 - MAN_STILL.h + 1, { swap: DEPUTY_SWAP, flip: true });
  const wx = Math.round(dx - 26 + ease(clamp01((u - 0.45) / 0.55)) * -90);
  const walking = u > 0.45;
  draw(f, WOMAN[walking ? Math.floor(t / 0.26) % 2 : 0], wx, PAVE + 6 - WOMAN[0].h, { flip: walking });
  street(f, 0, [96, 360]);
  draw(f, LAMP, 92, PAVE + 8 - LAMP.h);
  draw(f, LAMP, 356, PAVE + 8 - LAMP.h);
  const lamps: Lamp[] = [
    { x: 96, y: PAVE + 8 - LAMP.h + 6, rx: 80, ry: 90, steps: 2, soft: true },
    { x: 360, y: PAVE + 8 - LAMP.h + 6, rx: 80, ry: 90, steps: 2, soft: true },
    { x: dx + dw / 2, y: PAVE - 10, rx: 60, ry: 40, steps: 2, soft: true },
  ];
  return { lamps, veils: [glow(96, PAVE + 8 - LAMP.h + 6, 26, 0.4), glow(360, PAVE + 8 - LAMP.h + 6, 26, 0.4), vignette(0.5)] };
}

// ---------------------------------------------------------------- the workhouse: a queue at the casual ward, or the stone yard next morning
const STONES = spr([
  '....oooo....',
  '..oo2222oo..',
  '.o22111222o.',
  'o2211o11122o',
  'o2111o11112o',
  '.oooooooooo.',
], { o: 'stn0', 1: 'stn3', 2: 'stn2' });
export function workhouse(f: Frame, t: number, o: { morning?: boolean } = {}): Scene {
  if (!o.morning) {
    sky(f, t, 120);
    // a high blank wall with an arched gate and a lamp
    bricks(f, 0, 70, W, PAVE, 1, 31);
    cornice(f, 0, W, 70);
    const gx = 210, gw = 60, gt = 116;
    for (let y = gt - 22; y < PAVE; y++) for (let x = gx - 6; x < gx + gw + 6; x++) {
      const inArch = y > gt || Math.hypot(x - (gx + gw / 2), y - gt) < gw / 2 + 6;
      if (!inArch) continue;
      const inner = y > gt ? x >= gx && x < gx + gw : Math.hypot(x - (gx + gw / 2), y - gt) < gw / 2;
      f.set(x, y, inner ? ((x - gx) % 8 === 0 ? 'wd0' : 'wd1') : 'stn2');
    }
    f.rect(gx + 22, gt + 34, 16, 22, 'out');
    for (let x = gx + 22; x < gx + 38; x++) for (let y = gt + 34; y < gt + 56; y++) if ((x + y) % 3 === 0) f.set(x, y, 'wm1', true);
    // the board
    const bw = 150, bx = gx + gw / 2 - bw / 2;
    f.rect(bx, 78, bw, 24, 'out'); f.rect(bx + 1, 79, bw - 2, 22, 'pa4');
    bigC(f, gx + gw / 2, 81, 'CASUAL WARD', 'ink0', { s: 1 });
    text(f, gx + gw / 2 - textW('ADMISSION FROM 6 PM') / 2, 92, 'ADMISSION FROM 6 PM', 'ink1');
    street(f, 120, [250]);
    draw(f, LAMP, 288, PAVE + 8 - LAMP.h);
    // a queue along the wall, each figure standing still
    const q: { k: 'w' | 'm'; x: number }[] = [{ k: 'w', x: 300 }, { k: 'm', x: 318 }, { k: 'w', x: 336 }, { k: 'w', x: 354 }, { k: 'm', x: 374 }, { k: 'w', x: 394 }, { k: 'm', x: 414 }, { k: 'w', x: 434 }];
    q.forEach((p, i) => {
      const sp = p.k === 'w' ? WOMAN[0] : MAN_STILL;
      draw(f, sp, p.x, PAVE + 4 - sp.h + (i % 2), { flip: true, swap: p.k === 'm' ? TWEED : i % 3 === 0 ? { k: 'tw1', K: 'tw2', d: 'tw0' } : undefined });
    });
    const lamps: Lamp[] = [{ x: 292, y: PAVE + 14 - LAMP.h, rx: 110, ry: 100, steps: 2, soft: true }];
    return { lamps, veils: [glow(292, PAVE + 14 - LAMP.h, 30, 0.4), vignette(0.5)] };
  }
  // morning: the price of the bed. A man in shirtsleeves breaks stones in the yard; a card sets out the deal.
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, 'dw0');
  // whitewashed yard wall with a dark plinth
  for (let y = 20; y < 196; y++) for (let x = 0; x < 250; x++) {
    let k: Col = 'stn3';
    if ((y - 20) % 12 === 11) k = 'stn2';
    else if ((x + Math.floor((y - 20) / 12) * 13) % 26 === 0) k = 'stn2';
    else if (hash(x >> 2, y >> 2, 71) < 0.05) k = 'stn4';
    f.set(x, y, k);
  }
  f.rect(0, 176, 250, 20, 'stn1'); f.hline(0, 249, 176, 'stn2');
  plate(f, 70, 40, 'STONE YARD');
  for (let y = 196; y < H; y++) for (let x = 0; x < 250; x++) f.set(x, y, ((x >> 4) + (y >> 3)) % 2 ? 'stn2' : 'stn1');
  f.hline(0, 249, 196, 'stn0');
  const sw = Math.sin(t * 4.5) > 0.1;
  const mx = 40;
  draw(f, MAN_STILL, mx, 250 - MAN_STILL.h * 2, { swap: DEPUTY_SWAP, s: 2 });
  // the hammer: raised over the shoulder, or down on the heap
  const hx0 = mx + 22, hy0 = 250 - MAN_STILL.h * 2 + 30;
  const ang = sw ? -2.1 : 0.45;
  for (let j = 0; j < 32; j++) f.rect(Math.round(hx0 + Math.cos(ang) * j), Math.round(hy0 + Math.sin(ang) * j), 2, 2, 'wd3');
  f.rect(Math.round(hx0 + Math.cos(ang) * 32) - 5, Math.round(hy0 + Math.sin(ang) * 32) - 3, 10, 7, 'ir2');
  // the heap of stones, and the broken pieces in front
  [[84, 226], [112, 222], [140, 228], [98, 240], [128, 242], [160, 238]].forEach(([x, y]) => draw(f, STONES, x, y, { s: 2 }));
  for (let k = 0; k < 40; k++) f.rect(170 + Math.floor(hash(k, 1, 72) * 60), 250 + Math.floor(hash(k, 2, 72) * 14), 2, 2, k % 3 ? 'stn3' : 'stn4');
  if (!sw) for (let k = 0; k < 6; k++) f.rect(102 + Math.round(Math.cos(k) * 12 * ((t * 3) % 1)), 222 - Math.round(Math.abs(Math.sin(k * 2)) * 10), 2, 2, 'stn4');
  // the card
  const cx = 262, cy = 34, cw = 200, chh = 200;
  paper(f, cx, cy, cw, chh);
  bigC(f, cx + cw / 2, cy + 12, 'CASUAL WARD', 'ink0', { s: 1 });
  f.hline(cx + 14, cx + cw - 15, cy + 28, 'rd2');
  text(f, cx + 14, cy + 38, 'FOR ONE NIGHT, NO MONEY:', 'ink1');
  ['A BATH', 'BREAD AND GRUEL', 'A HARD BED'].forEach((s2, i) => { f.rect(cx + 16, cy + 54 + i * 14, 4, 4, 'rd2'); text(f, cx + 26, cy + 53 + i * 14, s2, 'ink0'); });
  text(f, cx + 14, cy + 104, 'NEXT MORNING, WORK TO PAY:', 'ink1');
  ['BREAK STONES', 'OR PICK OAKUM'].forEach((s2, i) => { f.rect(cx + 16, cy + 120 + i * 14, 4, 4, 'rd2'); text(f, cx + 26, cy + 119 + i * 14, s2, 'ink0'); });
  text(f, cx + 14, cy + 160, 'NO LEAVING UNTIL', 'ink1');
  text(f, cx + 14, cy + 170, 'THE WORK WAS DONE', 'ink1');
  return { lamps: [], veils: [vignette(0.35)] };
}

// ---------------------------------------------------------------- Dutfield's Yard, Berner Street, one in the morning
const PONY = spr([
  '......oo........................',
  '.....oPPo.......................',
  '....oPPPMo......................',
  '...oPePPMMo.....................',
  '..oPPPPPPMMo....................',
  '.oPPPPPPPPMMo...................',
  'oPPPooPPPPPMMo..................',
  'oPPo..oPPPPPMMo.................',
  '.oo....oPPPPPPMoooooooooooooo...',
  '........oPPPPPPPPPPPPPPPPPPPPo..',
  '........oPPPPPPPPPPPPPPPPPPPPPo.',
  '.......oPPPPPPPPPPPPPPPPPPPPPPMo',
  '.......oPPPPPPPPPPPPPPPPPPPPPPMo',
  '.......oPPPPPPPPPPPPPPPPPPPPPPoM',
  '........oPPPPPPPPPPPPPPPPPPPPo.M',
  '........oPPPooooooooooooPPPPo...',
  '........oPPo...........oPPo.....',
  '........oPo............oPo......',
  '........oPo............oPo......',
  '........oPo............oPo......',
  '........oPo............oPo......',
  '........ooo............ooo......',
], { o: 'out', P: 'dg1', M: 'dg0', e: 'pa5' });
export function cart(f: Frame, t: number, o: { u?: number } = {}): Scene {
  sky(f, t, 60);
  // the club next door, upstairs windows lit; the yard gateway between two houses
  bricks(f, 0, 50, 230, PAVE, 2, 41); cornice(f, 0, 230, 50); stringCourse(f, 0, 230, 120);
  [20, 80, 140].forEach((x) => draw(f, WINDOW_LIT, x, 64));
  [20, 140].forEach((x) => draw(f, WINDOW_DARK, x, 140));
  draw(f, DOOR, 86, PAVE - DOOR.h);
  bricks(f, 330, 70, W, PAVE, 1, 42); cornice(f, 330, W, 70);
  [350, 410].forEach((x) => draw(f, WINDOW_DARK, x, 84)); [350, 410].forEach((x) => draw(f, WINDOW_DARK, x, 140));
  // the gateway: open wooden gates folded back, the dark yard inside
  for (let y = 96; y < PAVE; y++) for (let x = 230; x < 330; x++) f.set(x, y, y < 110 ? 'sky2' : 'out');
  for (let y = 110; y < PAVE; y++) for (let x = 236; x < 324; x++) if ((x + y) % 7 === 0 && y > 170) f.set(x, y, 'cb0');
  f.rect(230, 96, 4, PAVE - 96, 'stn1'); f.rect(326, 96, 4, PAVE - 96, 'stn1');
  for (let y = 104; y < PAVE; y++) { f.hline(222, 229, y, (y % 10 === 0) ? 'wd0' : 'wd2'); f.hline(331, 338, y, (y % 10 === 0) ? 'wd0' : 'wd2'); }
  plate(f, 236, 82, "DUTFIELD'S YARD");
  // the club's name on a painted fascia board between the window rows
  f.rect(49, 99, 132, 12, 'wd0'); f.hline(49, 180, 99, 'wd2'); f.hline(49, 180, 110, 'out');
  text(f, 54, 102, 'INTERNATIONAL WORKING MENS CLUB', 'pa3');
  street(f, 60, [170]);
  draw(f, LAMP, 166, PAVE + 8 - LAMP.h);
  // the pony and cart turning in from the street
  const u = clamp01(o.u ?? 0);
  const px = Math.round(480 - ease(u) * 210);
  const cx = px + 30;
  // the pony at twice size (a pony stands near shoulder height to a man), then the cart and its driver behind
  const gy = PAVE + 6, bob = u > 0 && u < 1 ? Math.round(Math.sin(t * 8)) : 0;
  draw(f, PONY, px, gy - PONY.h * 2 + bob, { s: 2 });
  const bx = px + 58, by = gy - 30;
  // shafts and harness
  for (let x = px + 40; x < bx + 4; x++) f.set(x, by + 6 + Math.round((x - px - 40) * -0.1), 'wd0');
  f.rect(px + 34, gy - 34, 4, 14, 'ir1');
  // the cart body and a big wheel
  f.rect(bx, by, 52, 10, 'wd2'); f.hline(bx, bx + 51, by, 'wd3'); f.hline(bx, bx + 51, by + 9, 'wd0');
  f.rect(bx + 2, by - 8, 3, 8, 'wd1'); f.rect(bx + 47, by - 8, 3, 8, 'wd1'); f.hline(bx + 2, bx + 49, by - 8, 'wd1');
  const wx = bx + 30, wy = gy - 13, rot = u < 1 ? t * 4 : 0;
  for (let a = 0; a < 6.28; a += 0.05) { f.set(Math.round(wx + Math.cos(a) * 13), Math.round(wy + Math.sin(a) * 13), 'wd0'); f.set(Math.round(wx + Math.cos(a) * 12), Math.round(wy + Math.sin(a) * 12), 'wd1'); }
  for (let a = 0; a < 6.28; a += 0.785) for (let r = 2; r < 12; r++) f.set(Math.round(wx + Math.cos(a + rot) * r), Math.round(wy + Math.sin(a + rot) * r), 'wd1');
  f.rect(wx - 2, wy - 2, 4, 4, 'ir1');
  // the driver, seated up front: only his top half shows above the cart side
  const top = spr(MAN_STILL.rows.slice(0, 18), MAN_STILL.key);
  draw(f, top, bx + 6, by - 18 + bob, { swap: TWEED, flip: true });
  f.rect(bx + 4, by - 2, 14, 2, 'wd0');
  void cx;
  const lamps: Lamp[] = [{ x: 170, y: PAVE + 14 - LAMP.h, rx: 100, ry: 90, steps: 2, soft: true }];
  for (const x of [20, 80, 140]) lamps.push({ x: x + 10, y: 76, rx: 30, ry: 22, steps: 1 });
  return { lamps, veils: [glow(170, PAVE + 14 - LAMP.h, 28, 0.4), vignette(0.5)] };
}

// ---------------------------------------------------------------- Bishopsgate police station
export function station(f: Frame, t: number, o: { u?: number } = {}): Scene {
  sky(f, t, 200);
  // a stone front with tall windows and steps, a blue lamp over the door
  for (let y = 40; y < PAVE; y++) for (let x = 90; x < 390; x++) {
    let k: Col = 'stn2';
    if ((y - 40) % 10 === 9) k = 'stn1';
    if (((x + Math.floor((y - 40) / 10) * 11) % 22) === 0) k = 'stn1';
    f.set(x, y, k);
  }
  cornice(f, 90, 390, 40);
  bricks(f, 0, 70, 90, PAVE, 1, 51); bricks(f, 390, 60, W, PAVE, 2, 52);
  [110, 160, 290, 340].forEach((x) => { draw(f, WINDOW_LIT, x, 64); draw(f, WINDOW_DARK, x, 140); });
  const dx = 222, dw = 36;
  f.rect(dx - 6, 116, dw + 12, PAVE - 116, 'stn3');
  f.rect(dx, 124, dw, 12, 'wm3', true);
  for (let x = dx + 2; x < dx + dw; x += 6) f.vline(x, 124, 135, 'ir1');
  f.rect(dx, 136, dw, PAVE - 136 - 6, 'wd1');
  for (const [px2, py2] of [[dx + 3, 140], [dx + 19, 140], [dx + 3, 162], [dx + 19, 162]]) { f.rect(px2, py2, 14, 18, 'wd2'); f.hline(px2, px2 + 13, py2, 'wd3'); }
  f.vline(dx + dw / 2, 136, PAVE - 7, 'wd0');
  for (let k = 0; k < 3; k++) f.rect(dx - 10 - k * 6, PAVE - 6 + k * 2, dw + 20 + k * 12, 2, k % 2 ? 'stn3' : 'stn4');
  // the blue lamp
  f.vline(dx + dw / 2, 96, 104, 'ir1');
  f.rect(dx + dw / 2 - 5, 104, 11, 10, 'ir1'); f.rect(dx + dw / 2 - 4, 105, 9, 8, 'sea3', true); f.rect(dx + dw / 2 - 2, 107, 5, 4, 'sea4', true);
  text(f, dx + dw / 2 - textW('POLICE') / 2, 107, 'POLICE', 'nv0');
  plate(f, 104, 116, 'CITY OF LONDON POLICE');
  street(f, 200, [80, 400]);
  draw(f, LAMP, 70, PAVE + 8 - LAMP.h); draw(f, LAMP, 410, PAVE + 8 - LAMP.h);
  // she comes down the steps and walks off west
  const u = clamp01(o.u ?? 0);
  const x = Math.round(dx + 10 - ease(u) * 170), y = PAVE + 4 + Math.round(Math.min(1, u * 5) * 2);
  draw(f, WOMAN[u > 0.05 && u < 1 ? Math.floor(t / 0.26) % 2 : 0], x, y - WOMAN[0].h, { flip: true, swap: { k: 'tw1', K: 'tw2', d: 'tw0', W: 'mr2', w: 'mr1' } });
  draw(f, CONSTABLE[4], dx + dw + 8, PAVE - 2 - CONSTABLE[4].h);
  const lamps: Lamp[] = [
    { x: dx + dw / 2, y: 130, rx: 90, ry: 80, steps: 2, soft: true },
    { x: 74, y: PAVE + 14 - LAMP.h, rx: 80, ry: 80, steps: 2, soft: true }, { x: 414, y: PAVE + 14 - LAMP.h, rx: 80, ry: 80, steps: 2, soft: true },
  ];
  return { lamps, veils: [glow(dx + dw / 2, 109, 22, 0.45, 'sea3'), vignette(0.5)] };
}

// ---------------------------------------------------------------- Goulston Street: the doorway, the apron piece, the chalk
// The words as PC Long copied them into his notebook (the spelling is his record of what was written).
export const GRAFFITO = ['THE JUWES ARE', 'THE MEN THAT', 'WILL NOT', 'BE BLAMED', 'FOR NOTHING'];
const CAMERA = spr([
  '...oooooooooo..',
  '..oCCCCCCCCCCo.',
  '.ooCooooooooCo.',
  'oGGoBBBBBBBBoGo',
  'oGGoBbBbBbBBoGo',
  'oGGoBBBBBBBBoGo',
  '.ooCooooooooCo.',
  '..oCCCCCCCCCCo.',
  '...oooooooooo..',
  '......o.o......',
  '.....o...o.....',
  '....o.....o....',
  '...o.......o...',
  '..o.........o..',
  '.o...........o.',
], { o: 'out', C: 'wd3', G: 'gold', B: 'ink1', b: 'ink2' });
export function goulston(f: Frame, t: number, o: { wipe?: number; apron?: number; camera?: number; dawn?: number; chalk?: number } = {}): Scene {
  // close on the entrance: brick piers, a black-painted jamb, steps going up into the dark
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, 'brk1');
  bricks(f, 0, 0, 150, 236, 2, 61); bricks(f, 330, 0, W, 236, 2, 62);
  for (let y = 0; y < 236; y++) for (let x = 150; x < 330; x++) f.set(x, y, 'out');
  // stairs inside, faintly
  for (let k = 0; k < 8; k++) { const y = 228 - k * 14; f.rect(200 + k * 6, y, 130 - k * 6, 2, 'stn0'); }
  // the black jamb where the chalk was, on the right of the opening
  for (let y = 40; y < 236; y++) for (let x = 250; x < 336; x++) f.set(x, y, x === 250 ? 'stn1' : 'ir1');
  // pavement
  for (let y = 236; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, (Math.floor(x / 24) + (y > 250 ? 1 : 0)) % 2 ? 'pv2' : 'pv1');
  f.hline(0, W - 1, 236, 'stn3');
  plate(f, 26, 40, 'GOULSTON STREET');
  // the chalk, in a wobbly hand
  const ch = clamp01(o.chalk ?? 1), wipe = clamp01(o.wipe ?? 0);
  const tmp = new Frame();
  GRAFFITO.forEach((line, i) => text(tmp, 2, 2 + i * 8, line, 'wh2'));
  const tw = Math.max(...GRAFFITO.map(textW)) + 4, th = 44;
  for (let j = 0; j < th; j++) for (let i = 0; i < tw; i++) {
    if (!tmp.c[j * W + i]) continue;
    if (i / tw > ch * 1.2 - j / th * 0.2) continue;
    const x = 256 + i + Math.round(Math.sin(j * 0.7) * 0.5), y = 92 + j + (i % 7 === 0 ? 1 : 0);
    if (x - 256 < wipe * (tw + 8)) { if (hash(i, j, 3) < 0.12) f.set(x, y, 'ir3'); continue; }
    f.set(x, y, hash(i, j, 4) < 0.15 ? 'wh1' : 'wh2');
  }
  // a wet smear where the sponge has been
  if (wipe > 0) for (let y = 88; y < 140; y++) for (let x = 254; x < 254 + wipe * (tw + 8); x++) if ((x + y) % 3 === 0) f.set(x, y, 'ir2');
  if (wipe > 0 && wipe < 1) { const sx = 254 + wipe * (tw + 8); f.rect(sx - 4, 100 + Math.round(Math.sin(t * 9) * 12), 10, 8, 'dg3'); }
  // the torn piece of apron on the step: plain white cloth, a torn edge
  const ap = clamp01(o.apron ?? 1);
  if (ap > 0) {
    for (let j = 0; j < 9; j++) for (let i = 0; i < 26; i++) {
      if (i > 22 - (j % 3) && hash(i, j, 5) < 0.6) continue;
      f.set(282 + i, 226 + j, (i + j) % 5 === 0 ? 'wh1' : 'wh2');
    }
  }
  // a constable with his lantern
  draw(f, CONSTABLE[4], 360, 236 - CONSTABLE[4].h + 2, { flip: true });
  f.vline(361, 214, 216, 'ir1'); f.rect(359, 216, 4, 4, 'wm4', true);
  const cam = clamp01(o.camera ?? 0);
  if (cam > 0) {
    const cx = Math.round(W - ease(cam) * 60);
    draw(f, CAMERA, cx, 238 - CAMERA.h * 3, { s: 3 });
  }
  const dawn = clamp01(o.dawn ?? 0);
  const lamps: Lamp[] = [{ x: 361, y: 218, rx: 80, ry: 70, steps: 2, soft: true }];
  const veils: Veil[] = [glow(361, 218, 26, 0.4), vignette(0.45)];
  if (dawn > 0) veils.unshift({ col: 'dw2', alpha: () => steps(dawn, 3) * 0.35 });
  return { lamps, veils };
}

// ---------------------------------------------------------------- a constable's beat, drawn on the map
export function beatMap(f: Frame, t: number, o: { u?: number; clock?: boolean } = {}): Scene {
  const sc = whiteMap(f, t, { names: [] });
  // a loop round the lodging-house blocks: Commercial St, Fashion St, Brick Lane, Wentworth St
  const loop: [number, number][] = [[372, -217], [360, -385], [640, -375], [650, -207], [372, -217]].map((p) => mp(p as [number, number]));
  for (let k = 0; k + 1 < loop.length; k++) {
    const [x0, y0] = loop[k], [x1, y1] = loop[k + 1];
    const n = Math.hypot(x1 - x0, y1 - y0);
    for (let j = 0; j < n; j += 1) if (Math.floor(j) % 4 < 2) f.rect(Math.round(x0 + (x1 - x0) * j / n), Math.round(y0 + (y1 - y0) * j / n), 2, 2, 'nv2');
  }
  // the constable goes round once every quarter of an hour
  const per = 6, u = ((o.u ?? t / per) % 1 + 1) % 1;
  let L = 0; const seg: number[] = [];
  for (let k = 0; k + 1 < loop.length; k++) { const d = Math.hypot(loop[k + 1][0] - loop[k][0], loop[k + 1][1] - loop[k][1]); seg.push(d); L += d; }
  let s = u * L, px = loop[0][0], py = loop[0][1];
  for (let k = 0; k < seg.length; k++) { if (s <= seg[k]) { const v = s / seg[k]; px = loop[k][0] + (loop[k + 1][0] - loop[k][0]) * v; py = loop[k][1] + (loop[k + 1][1] - loop[k][1]) * v; break; } s -= seg[k]; }
  f.rect(Math.round(px) - 3, Math.round(py) - 3, 7, 7, 'out'); f.rect(Math.round(px) - 2, Math.round(py) - 2, 5, 5, 'nv3');
  lab(f, Math.round(px) + 6, Math.round(py) - 3, 'CONSTABLE', 'pa5', 'nv1');
  if (o.clock !== false) {
    paper(f, 100, 114, 100, 46, { tone: 5 });
    clockFace(f, 120, 137, 16, 1, Math.round(u * 15));
    text(f, 142, 124, 'ONE BEAT', 'ink0'); text(f, 142, 134, 'ABOUT', 'ink1'); text(f, 142, 143, '15 MINUTES', 'rd2');
  }
  return sc;
}

// ---------------------------------------------------------------- portrait busts for named officials
type BustO = { hair?: 'bald' | 'short' | 'side'; tache?: 'big' | 'walrus' | 'none'; beard?: boolean; chops?: boolean; coat?: Col; uniform?: boolean };
export function bust(f: Frame, cx: number, top: number, o: BustO = {}) {
  const coat = o.coat ?? 'nv1';
  // shoulders
  for (let y = top + 52; y < top + 150; y++) for (let x = cx - 70; x <= cx + 70; x++) {
    const w = y < top + 70 ? 18 + (y - top - 52) * 1.2 : 40 + (y - top - 70) * 0.25;
    if (Math.abs(x - cx) > w) continue;
    let k: Col = coat;
    if (Math.abs(x - cx) > w - 2) k = 'out';
    if (Math.abs(x - cx) < 5 && y < top + 66) k = 'wh2';
    if (Math.abs(x - cx) < 2 && y > top + 55 && y < top + 64) k = o.uniform ? 'gold' : 'ink0';
    if (o.uniform && y === top + 60 + (Math.abs(x - cx) > 10 ? 0 : 99)) k = 'gold';
    if (!o.uniform && y >= top + 66 && Math.abs(x - cx) === Math.max(0, Math.round(10 - (y - top - 66) * 0.4))) k = 'out';
    if (o.uniform && y > top + 70 && (y - top) % 12 === 0 && Math.abs(x - cx) < 2) k = 'gold';
    f.set(x, y, k);
  }
  if (o.uniform) for (const s of [-1, 1]) f.rect(cx + s * 22 - 5, top + 60, 10, 3, 'gold');
  // neck and head
  f.rect(cx - 6, top + 44, 12, 10, 'skin1');
  for (let y = top; y < top + 50; y++) for (let x = cx - 18; x <= cx + 18; x++) {
    const d = Math.hypot((x - cx) / 16, (y - top - 24) / 23);
    if (d > 1) continue;
    let k: Col = d > 0.93 ? 'out' : x > cx + 6 ? 'skin1' : 'skin2';
    const hair = o.hair ?? 'short';
    if (y < top + 12 && hair === 'short' && d < 0.93) k = 'hair1';
    if (hair === 'side' && Math.abs(x - cx) > 11 && y < top + 30 && d < 0.93) k = 'hair2';
    if ((o.chops) && Math.abs(x - cx) > 10 && y > top + 22 && y < top + 42 && d < 0.93) k = 'hair1';
    f.set(x, y, k);
  }
  // eyes, nose, moustache, beard
  f.rect(cx - 8, top + 22, 3, 2, 'out'); f.rect(cx + 5, top + 22, 3, 2, 'out');
  f.hline(cx - 9, cx - 5, top + 19, 'hair0'); f.hline(cx + 4, cx + 8, top + 19, 'hair0');
  f.vline(cx, top + 24, top + 30, 'skin0');
  const t = o.tache ?? 'big';
  if (t !== 'none') for (let i = -11; i <= 11; i++) { const dy = t === 'walrus' ? 4 : Math.abs(i) > 6 ? -1 : 0; f.rect(cx + i, top + 32 + dy, 1, t === 'walrus' ? 4 : 3, 'hair0'); }
  f.hline(cx - 3, cx + 3, top + 37, 'skin0');
  if (o.beard) for (let y = top + 34; y < top + 50; y++) for (let x = cx - 14; x <= cx + 14; x++) if (Math.hypot((x - cx) / 14, (y - top - 34) / 16) < 1 && (x + y) % 5 !== 0) f.set(x, y, 'hair1');
}
export function portraitCard(f: Frame, t: number, o: { name: string; role: string; role2?: string; bust: BustO; bg?: [Col, Col, Col] }): Scene {
  const bg = o.bg ?? ['grn0', 'grn1', 'grn2'];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, ((x + (y >> 4) * 8) >> 4) % 2 ? bg[0] : bg[1]);
  // an oval frame
  for (let y = 8; y < 198; y++) for (let x = 140; x < 340; x++) {
    const d = Math.hypot((x - 240) / 82, (y - 100) / 94);
    if (d < 0.88) f.set(x, y, ((x + y) % 2 && y > 128) ? 'stn1' : 'stn2');
    else if (d < 1) f.set(x, y, d < 0.93 ? 'gold' : 'goldD');
  }
  bust(f, 240, 48, o.bust);
  // clip the bust to the oval
  for (let y = 0; y < H; y++) for (let x = 140; x < 340; x++) {
    const d = Math.hypot((x - 240) / 82, (y - 100) / 94);
    if (d >= 1) { if (d < 1.12 || y > 150) f.set(x, y, bg[0]); }
    else if (d >= 0.88) f.set(x, y, d < 0.93 ? 'gold' : 'goldD');
  }
  paper(f, 140, 200, 200, 36, { tone: 5 });
  bigC(f, 240, 204, o.name, 'ink0', { s: 1 });
  text(f, 240 - textW(o.role) / 2, 216, o.role, 'ink1');
  if (o.role2) text(f, 240 - textW(o.role2) / 2, 225, o.role2, 'ink1');
  void bigW;
  return { lamps: [], veils: [vignette(0.4)] };
}
void MAN;

// Hand-placed sets, part 2: the letters, the press, the copycats, George Lusk and the parcel (kept closed), the
// police tally, the bloodhounds, the chalk message being washed away, what police did not have, and the archive.
import { Col, Frame, H, Lamp, Veil, W, draw, hash, spr, steps } from './core';
import { MAN, CONSTABLE, text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, candle, clamp01, desk, ease, envelope, glow, hand, paper, print, vignette, wallpaper } from './kit';
import { bricks } from './street';

// handwriting in capitals, leaning forward like a quick hand (used only for words the record gives)
export function scrawl(f: Frame, x: number, y: number, s: string, k: Col, u = 1, sc = 1) {
  const n = Math.round(s.length * clamp01(u));
  const tmp = new Frame();
  big(tmp, 0, 0, s.slice(0, n), k, { s: sc });
  const w = bigW(s, sc), h = 7 * sc;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const c = tmp.c[j * W + i];
    if (!c) continue;
    const lean = Math.round((h - j) * 0.35);
    const wob = Math.round(Math.sin(i * 0.4) * 0.6);
    f.set(x + i + lean, y + j + wob, k);
  }
}

const PEN = spr([
  '..........................kk',
  '........................kkKk',
  '......................kkKKk.',
  '....................kkKKk...',
  '..................kkKKk.....',
  '................ggKKk.......',
  '..............ggGgk.........',
  '............gg..............',
  '..........nn................',
  '.........n..................',
], { k: 'ink0', K: 'ink1', g: 'goldD', G: 'gold', n: 'stn3' });
const HAND = spr([
  '........................ccccccccc',
  '......................cccCCCCCCcc',
  '...................sscCCCCCCCCCcc',
  '.................ssSSsCCCCCCCCCcc',
  '...............sSSSSSSsCCCCCCCcc.',
  '.............ssSSSSSSSSscccccc...',
  '............sSSSSSSSSSSs.........',
  '...........sSSSSSSSSSss..........',
  '..........sSSSSSSSsss............',
  '.........sSsSSsss................',
  '........sSs.ss...................',
  '.......ss........................',
], { c: 'nv0', C: 'nv1', s: 'skin1', S: 'skin2' });

// ---------------------------------------------------------------- the "Dear Boss" letter on a desk
export function letterDesk(f: Frame, t: number, o: { env?: number; write?: number; sig?: number; hand?: boolean } = {}): Scene {
  desk(f, 0, H, 1);
  // blotter, inkwell of red ink, a nib pen
  f.rect(160, 14, 290, 250, 'grn0'); f.hline(160, 449, 14, 'grn1'); f.rect(160, 14, 8, 250, 'wd3'); f.rect(442, 14, 8, 250, 'wd3');
  f.rect(40, 168, 26, 22, 'ink0'); f.rect(42, 166, 22, 4, 'gl2'); f.rect(48, 160, 10, 7, 'ink1'); f.rect(50, 162, 6, 3, 'rd1');
  f.hline(41, 64, 168, 'gl3');
  // the envelope slides in and rests to the left
  const e = ease(o.env ?? 1);
  if (e > 0) {
    const ex = Math.round(-150 + e * 172), ey = 34;
    envelope(f, ex, ey, 124, 70, { addr: true });
  }
  // the letter, in red ink
  const lx = 190, ly = 22;
  paper(f, lx, ly, 230, 236, { tone: 4, fold: true });
  const w = clamp01(o.write ?? 0);
  if (w > 0) {
    scrawl(f, lx + 14, ly + 12, 'DEAR BOSS,', 'rd2', clamp01(w * 6));
    hand(f, lx + 16, ly + 34, 196, 21, { k: 'rd2', gap: 8, seed: 11, upto: clamp01(w * 1.1 - 0.08) });
  }
  const sg = clamp01(o.sig ?? 0);
  if (sg > 0) {
    hand(f, lx + 120, ly + 204, 60, 1, { k: 'rd2', seed: 4 });
    scrawl(f, lx + 78, ly + 212, 'JACK THE RIPPER', 'rd2', sg);
  }
  // the hand of whoever wrote it, if we are shown it
  if (o.hand && w > 0 && w < 1) {
    const row = Math.min(20, Math.floor(w * 21));
    const px = lx + 16 + Math.round(((w * 21) % 1) * 190), py = ly + 34 + row * 8;
    draw(f, PEN, px - 2, py - 9);
    draw(f, HAND, px + 6, py - 4);
  } else draw(f, PEN, 60, 196);
  const lamps: Lamp[] = [{ x: 420, y: -20, rx: 420, ry: 300, steps: 2, soft: true }];
  return { lamps, veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- newspapers landing on a pile
const MASTS = ['THE STAR', 'PALL MALL GAZETTE', 'THE ECHO', 'POLICE NEWS'];
function wrap(s: string, max: number, sc: number) {
  const words = s.split(' ');
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    const nx = cur ? cur + ' ' + w : w;
    if (bigW(nx, sc) > max && cur) { lines.push(cur); cur = w; } else cur = nx;
  }
  if (cur) lines.push(cur);
  return lines;
}
export function newspaper(f: Frame, x: number, y: number, head: string, mast: string, seed: number) {
  const w = 236, h = 200;
  paper(f, x, y, w, h, { tone: 4 });
  bigC(f, x + w / 2, y + 7, mast, 'ink0');
  f.hline(x + 6, x + w - 7, y + 18, 'ink1'); f.hline(x + 6, x + w - 7, y + 20, 'ink1');
  text(f, x + 8, y + 22, 'LONDON', 'ink2'); text(f, x + w - 8 - textW('ONE PENNY'), y + 22, 'ONE PENNY', 'ink2');
  f.hline(x + 6, x + w - 7, y + 28, 'ink1');
  let sc = 2;
  let lines = wrap(head, w - 16, sc);
  if (lines.length > 2) { sc = 1; lines = wrap(head, w - 16, 1); }
  lines.forEach((l, i) => bigC(f, x + w / 2, y + 34 + i * (7 * sc + 4), l, 'ink0', { s: sc }));
  const ty = y + 36 + lines.length * (7 * sc + 4);
  // an engraving and three columns of type
  const ew = 92, eh = h - (ty - y) - 12;
  f.rect(x + 8, ty, ew, eh, 'pa3');
  for (let j = 0; j < eh; j++) for (let i = 0; i < ew; i++) {
    // a street of houses drawn in hatching
    const roof = 18 + Math.round(Math.abs(Math.sin((i + seed * 9) * 0.11)) * 14);
    if (j > roof && (i + j) % 3 === 0) f.set(x + 8 + i, ty + j, 'ink1');
    if (j > roof && (i % 12 === 4) && (j % 10 < 5)) f.set(x + 8 + i, ty + j, 'pa5');
  }
  f.hline(x + 8, x + 8 + ew - 1, ty, 'ink1');
  for (let c = 0; c < 2; c++) print(f, x + 108 + c * 62, ty, 56, Math.floor(eh / 2), { seed: seed * 3 + c, k: 'ink2' });
}
export function pressStack(f: Frame, t: number, o: { n: number; heads?: string[] }): Scene {
  desk(f, 0, H, 1);
  const heads = o.heads ?? ['JACK THE RIPPER', 'THE WHITECHAPEL LETTER', 'DEAR BOSS', 'SIGNED IN RED INK'];
  const spots = [[30, 40], [210, 22], [70, 70], [190, 60]];
  for (let k = 0; k < heads.length; k++) {
    const u = clamp01(o.n - k);
    if (u <= 0) continue;
    const [x, y] = spots[k];
    const dy = Math.round((1 - ease(u)) * -260);
    newspaper(f, x, y + dy, heads[k], MASTS[k % MASTS.length], k);
  }
  return { lamps: [{ x: 240, y: 0, rx: 420, ry: 300, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- hundreds of copycat letters
export function copycats(f: Frame, t: number, o: { n: number }): Scene {
  desk(f, 0, H, 1);
  const N = Math.round(o.n);
  for (let i = 0; i < N; i++) {
    const x = Math.round(6 + hash(i, 1, 7) * 420), y = Math.round(6 + hash(i, 2, 7) * 228);
    const w = 44 + Math.round(hash(i, 3, 7) * 12), h = 28 + Math.round(hash(i, 4, 7) * 6);
    paper(f, x, y, w, h, { tone: 3 + (hash(i, 5, 7) < 0.6 ? 1 : 0) });
    const red = hash(i, 8, 7) > 0.5;
    if (hash(i, 6, 7) > 0.55) text(f, x + 4, y + 4, 'DEAR BOSS', red ? 'rd2' : 'ink1');
    hand(f, x + 4, y + (hash(i, 6, 7) > 0.55 ? 13 : 6), w - 12, 3, { k: red ? 'rd2' : 'ink1', gap: 4, seed: i });
    f.rect(x + w - 9, y + 3, 6, 7, 'rd2'); f.rect(x + w - 8, y + 4, 4, 5, 'rd1');
  }
  return { lamps: [{ x: 240, y: 0, rx: 420, ry: 300, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- a newsroom desk: was the letter written here?
export function hoax(f: Frame, t: number, o: { u: number }): Scene {
  const s = letterDesk(f, t, { env: 0, write: 0.25 + o.u * 0.7, hand: true });
  // a proof of tomorrow's paper pinned beside it
  paper(f, 14, 20, 140, 120, { tone: 4 });
  bigC(f, 84, 26, 'CENTRAL NEWS', 'ink0');
  f.hline(20, 147, 36, 'ink1');
  print(f, 20, 42, 124, 40, { seed: 9, k: 'ink2' });
  s.lamps.push(...candle(f, 70, 230, t, { r: 110 }).map((L) => ({ ...L, steps: 1, soft: true })));
  s.veils.push(glow(70, 213, 18, 0.5));
  return s;
}

// ---------------------------------------------------------------- George Lusk, in a frame on the wall
function bust(f: Frame, cx: number, cy: number) {
  // a balding man with a full beard, dark coat, white collar. Drawn in palette steps, lit from the left.
  const skin = (x: number, y: number): Col => {
    const l = (x - cx) + (y - cy) * 0.3;
    return l < -6 ? 'skin3' : l < 4 ? 'skin2' : 'skin1';
  };
  // coat and shoulders
  for (let y = cy + 22; y < cy + 56; y++) {
    const half = Math.min(40, 14 + (y - cy - 22) * 1.6);
    for (let x = Math.round(cx - half); x <= Math.round(cx + half); x++) f.set(x, y, x < cx - half * 0.4 ? 'nv1' : x > cx + half * 0.5 ? 'nv0' : 'ink0');
  }
  // collar and tie
  for (let j = 0; j < 8; j++) { f.hline(cx - 9 + Math.floor(j / 2), cx - 3, cy + 22 + j, 'wh2'); f.hline(cx + 3, cx + 9 - Math.floor(j / 2), cy + 22 + j, 'wh1'); }
  f.rect(cx - 2, cy + 24, 4, 10, 'rd1');
  // head
  for (let y = cy - 24; y < cy + 10; y++) for (let x = cx - 14; x <= cx + 14; x++) {
    if (((x - cx) / 13.5) ** 2 + ((y - cy + 7) / 17) ** 2 > 1) continue;
    f.set(x, y, skin(x, y));
  }
  // ears
  f.rect(cx - 15, cy - 9, 3, 7, 'skin1'); f.rect(cx + 13, cy - 9, 3, 7, 'skin0');
  // hair at the sides only, grey-brown, and a shine on the crown
  for (let y = cy - 18; y < cy - 2; y++) { f.hline(cx - 14, cx - 11, y, 'hair2'); f.hline(cx + 11, cx + 14, y, 'hair1'); }
  f.hline(cx - 5, cx - 1, cy - 20, 'skin3'); f.hline(cx - 4, cx - 2, cy - 21, 'wh2');
  // brows, eyes, nose
  f.hline(cx - 9, cx - 4, cy - 8, 'hair1'); f.hline(cx + 4, cx + 9, cy - 8, 'hair1');
  f.rect(cx - 7, cy - 6, 2, 2, 'ink0'); f.rect(cx + 5, cy - 6, 2, 2, 'ink0'); f.set(cx - 7, cy - 6, 'wh1');
  f.vline(cx + 1, cy - 6, cy + 1, 'skin1'); f.hline(cx - 2, cx + 2, cy + 2, 'skin0');
  // the beard: full, from the cheekbones down over the collar, with a moustache
  for (let y = cy - 1; y < cy + 26; y++) {
    const half = y < cy + 4 ? 14 : 14 - Math.max(0, (y - cy - 12)) * 0.7;
    for (let x = Math.round(cx - half); x <= Math.round(cx + half); x++) {
      if (y < cy + 3 && Math.abs(x - cx) < 9) continue; // cheeks above the moustache line
      const k: Col = (x + y * 2) % 5 === 0 ? 'hair0' : x < cx - 3 ? 'hair2' : 'hair1';
      f.set(x, y, k);
    }
  }
  f.hline(cx - 7, cx + 7, cy + 3, 'hair0'); f.hline(cx - 8, cx + 8, cy + 4, 'hair1'); f.hline(cx - 2, cx + 2, cy + 6, 'skin0');
}
export function luskWall(f: Frame, t: number): Scene {
  wallpaper(f, 0, H, ['grn0', 'grn1', 'grn2']);
  f.hline(0, W - 1, 214, 'wd3'); f.rect(0, 215, W, 55, 'wd1'); f.hline(0, W - 1, 215, 'wd2');
  const cx = 240, cy = 98;
  // oval gilt frame
  for (let y = cy - 72; y <= cy + 72; y++) for (let x = cx - 58; x <= cx + 58; x++) {
    const d = ((x - cx) / 58) ** 2 + ((y - cy) / 72) ** 2;
    if (d > 1) continue;
    const inner = ((x - cx) / 49) ** 2 + ((y - cy) / 63) ** 2;
    if (inner > 1) f.set(x, y, (x - cx) + (y - cy) < 0 ? 'gold' : 'goldD');
    else f.set(x, y, y < cy + 10 ? 'pa1' : 'pa0');
  }
  bust(f, cx, cy + 6);
  // name plate
  f.rect(cx - 40, 180, 80, 14, 'goldD'); f.rect(cx - 39, 181, 78, 12, 'gold');
  bigC(f, cx, 184, 'G. LUSK', 'ink0');
  const lamps = candle(f, 120, 214, t, { r: 200 }).map((L) => ({ ...L, steps: 2, soft: true }));
  return { lamps, veils: [glow(120, 196, 22, 0.5), vignette(0.55)] };
}

// ---------------------------------------------------------------- the parcel sent to Lusk, which stays closed, and its letter
export function luskParcel(f: Frame, t: number, o: { letter?: number } = {}): Scene {
  desk(f, 0, H, 1);
  // a small box in brown paper, tied with string: front face, top face and right side in oblique view
  const bx = 70, by = 108, bw = 108, bd = 36, bh = 52;
  const dx = Math.round(bd * 0.5);
  f.rect(bx, by + bd, bw, bh, 'pa2');
  for (let j = 0; j < bd; j++) {
    const off = Math.round((bd - j) * 0.5);
    f.hline(bx + off, bx + bw - 1 + off, by + j, j === 0 ? 'pa5' : 'pa4');
  }
  for (let s2 = 0; s2 < dx; s2++) for (let y = by + bd - s2 * 2; y < by + bd + bh - s2 * 2; y++) f.set(bx + bw + s2, y, 'pa1');
  f.hline(bx, bx + bw - 1, by + bd, 'pa3');
  // string, knotted on top
  const sx = bx + 50;
  for (let j = 0; j < bd; j++) f.set(sx + Math.round((bd - j) * 0.5), by + j, 'wh1');
  f.vline(sx, by + bd, by + bd + bh - 1, 'wh1');
  for (let i = 0; i < bw; i++) f.set(bx + i + 9, by + 18, 'wh1');
  f.rect(sx + 7, by + 16, 5, 4, 'wh2');
  // address and stamps
  hand(f, bx + 56, by + bd + 14, 40, 3, { k: 'ink0', gap: 6, seed: 3 });
  f.rect(bx + 10, by + bd + 6, 12, 14, 'rd2'); f.rect(bx + 11, by + bd + 7, 10, 12, 'rd1');
  for (let a = 0; a < 6.3; a += 0.4) f.set(Math.round(bx + 28 + Math.cos(a) * 6), Math.round(by + bd + 13 + Math.sin(a) * 6), 'ink1');
  f.rect(bx + 3, by + bd + bh, bw + dx - 2, 3, 'wd0');
  // the letter slides in beside it
  const u = ease(o.letter ?? 1);
  if (u > 0) {
    const lx = Math.round(244 + (1 - u) * 260);
    paper(f, lx, 26, 200, 226, { tone: 3, fold: true });
    scrawl(f, lx + 16, 40, 'FROM HELL', 'ink0', 1, 2);
    hand(f, lx + 16, 70, 166, 18, { k: 'ink0', gap: 9, seed: 31 });
  }
  return { lamps: [{ x: 140, y: 20, rx: 330, ry: 260, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- the police tally: each chalk figure is ten people
const FIG = spr(['.aaa.', '.aaa.', '..a..', 'aaaaa', '.aaa.', '.aaa.', '.a.a.', '.a.a.', 'aa.aa'], { a: 'wh1' });
const HELD = [12, 37, 58, 81, 104, 133, 156, 187];
export function tally(f: Frame, t: number, o: { q: number; held: number }): Scene {
  wallpaper(f, 0, H, ['stn0', 'stn1', 'stn1']);
  const bx = 24, by = 20, bw = 432, bh = 230;
  f.rect(bx - 6, by - 6, bw + 12, bh + 12, 'wd2'); f.hline(bx - 6, bx + bw + 5, by - 6, 'wd3'); f.hline(bx - 6, bx + bw + 5, by + bh + 5, 'wd0');
  for (let y = by; y < by + bh; y++) for (let x = bx; x < bx + bw; x++) {
    // a slate with old chalk rubbed into it in a few broad smears
    const smear = Math.sin(x * 0.05 + y * 0.02) > 0.92 && (x + y) % 3 === 0;
    f.set(x, y, smear ? 'stn1' : 'stn0');
  }
  f.rect(bx + 10, by + bh, 60, 4, 'wd1'); f.rect(bx + 20, by + bh - 2, 10, 2, 'wh2');
  text(f, bx + 12, by + 10, 'PERSONS QUESTIONED', 'wh1');
  text(f, bx + 12, by + 18, 'EACH FIGURE = 10', 'wh0');
  const cols = 20, rows = 10;
  const shown = Math.round(clamp01(o.q) * cols * rows);
  const heldN = Math.round(clamp01(o.held) * 8);
  for (let k = 0; k < shown; k++) {
    const c = k % cols, r = Math.floor(k / cols);
    const x = bx + 16 + c * 16, y = by + 32 + r * 19;
    const isHeld = HELD.slice(0, heldN).includes(k);
    draw(f, FIG, x, y, { swap: isHeld ? { a: 'wm4' } : undefined });
    if (isHeld) { for (let a = 0; a < 6.3; a += 0.25) f.set(Math.round(x + 2 + Math.cos(a) * 7), Math.round(y + 4 + Math.sin(a) * 8), 'wm3'); }
  }
  // the running count
  const n = Math.round(clamp01(o.q) * 200) * 10;
  const lab = n >= 2000 ? '2,000+' : n.toLocaleString('en-GB');
  bigC(f, bx + 384, by + 90, lab, 'wh2', { s: 2 });
  if (heldN > 0) { bigC(f, bx + 384, by + 130, `${heldN * 10} HELD`, 'wm4', { s: 1 }); }
  return { lamps: [{ x: 240, y: -10, rx: 400, ry: 280, steps: 1, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- bloodhounds on trial in a park at dawn
const DOG_ROWS = [
  '...................ooo....',
  '..o...............oDDDo...',
  '.oDo.............oDDDDDo..',
  '.oo.oooooooooooooDDDEDDDo.',
  '...oDLLLLLLLLLLLLLLDEEDDDo',
  '..oDLLLLLLLLLLLLDDDDEEDDDo',
  '..oDDDDDDDDDDDDDDDDDEEoDDo',
  '..oDDDDDDDDDDDDDDDDDEEo.oN',
  '..oDDDDDDDDDDDDDDDDDEo..oo',
  '...oDDDDDDDDDDDDDDDDo.....',
];
const DOG_LEGS = [
  ['...oDDo.oDo...oDDo.oDo....', '...oDo..oDo...oDo..oDo....', '..oDo....oDo.oDo....oDo...', '..ooo....ooo.ooo....ooo...'],
  ['....oDDoDo.....oDDoDo.....', '....oDoDo......oDoDo......', '....oDDo.......oDDo.......', '....oooo.......oooo.......'],
];
const DOG = DOG_LEGS.map((legs) => spr(DOG_ROWS.concat(legs), { o: 'out', D: 'dg2', L: 'dg3', E: 'dg1', N: 'ink0' }));
export function hounds(f: Frame, t: number): Scene {
  // dawn sky in bands, a line of trees, wet grass with frost
  const bands: [number, Col][] = [[0, 'dw0'], [40, 'dw1'], [76, 'dw2'], [104, 'dw3'], [122, 'dw4']];
  for (let y = 0; y < 140; y++) {
    let b = 0;
    for (let i = 0; i < bands.length; i++) if (y >= bands[i][0]) b = i;
    for (let x = 0; x < W; x++) {
      let k = bands[b][1];
      if (b + 1 < bands.length && y >= bands[b + 1][0] - 2 && (x + y) % 2 === 0) k = bands[b + 1][1];
      f.set(x, y, k);
    }
  }
  // a low sun behind the trees
  for (let y = -12; y <= 12; y++) for (let x = -12; x <= 12; x++) if (x * x + y * y <= 140) f.set(360 + x, 128 + y, x * x + y * y < 60 ? 'pa5' : 'dw4');
  // trees: round crowns in two tones
  for (let i = 0; i < 16; i++) {
    const tx = i * 34 + Math.floor(hash(i, 1, 92) * 16), r = 14 + Math.floor(hash(i, 2, 92) * 10), ty = 118 - r + 6;
    for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y * 1.3 <= r * r) f.set(tx + x, ty + y, x > r * 0.3 && y < 0 ? 'gr1' : 'gr0');
    f.rect(tx - 1, ty + r - 2, 3, 12, 'gr0');
  }
  for (let y = 134; y < 142; y++) for (let x = 0; x < W; x++) f.set(x, y, 'gr0');
  // grass, with frost in the hollows and a gravel path
  for (let y = 142; y < H; y++) for (let x = 0; x < W; x++) {
    let k: Col = y < 170 ? 'gr2' : 'gr1';
    if ((x * 3 + y * 7) % 23 === 0) k = 'gr3';
    if (y % 3 === 0 && hash(x >> 2, y, 93) < 0.03) k = 'dw1';
    if (y > 214 && y < 236) k = (x + y) % 5 === 0 ? 'stn3' : 'stn4';
    if (y === 214 || y === 236) k = 'gr0';
    f.set(x, y, k);
  }
  // the handler and two hounds walk along the path, the camera keeps pace
  const camX = Math.round(t * 18);
  const hx = 150 + Math.round(t * 18) - camX;
  const fr = Math.floor(t / 0.17) % 4;
  draw(f, CONSTABLE[fr], hx, 228 - CONSTABLE[0].h + 1);
  const dfr = Math.floor(t / 0.13) % 2;
  const dogs = [[hx + 34, 230], [hx + 50, 236]];
  dogs.forEach(([dx, dy], i) => {
    draw(f, DOG[(dfr + i) % 2], dx, dy - DOG[0].h + 1);
    // lead from hand to collar
    const ax = hx + 11, ay = 228 - 16, cx = dx + 19, cy = dy - DOG[0].h + 5;
    const n = cx - ax;
    for (let s = 0; s <= n; s++) f.set(ax + s, Math.round(ay + ((cy - ay) * s) / n + Math.sin((s / n) * Math.PI) * 3), 'dg0');
  });
  return { lamps: [], veils: [glow(360, 128, 60, 0.35, 'dw4'), { col: 'dw3', alpha: (x, y) => (y > 110 && y < 160 ? steps(1 - Math.abs(y - 138) / 26, 3) * 0.5 : 0) }, vignette(0.4)] };
}

// ---------------------------------------------------------------- the message in chalk, and the order to wash it off
export function chalkWall(f: Frame, t: number, o: { wipe: number }): Scene {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, 'sky1');
  bricks(f, 0, 0, W, 232, 2, 12);
  // the entrance to a block of model dwellings: a stone surround, a black dado inside the jamb, dark stairs beyond
  f.rect(120, 30, 220, 202, 'stn2'); f.hline(120, 339, 30, 'stn3'); f.vline(120, 30, 231, 'stn3');
  for (let y = 36; y < 232; y += 12) f.hline(120, 339, y, 'stn1');
  f.rect(150, 50, 160, 182, 'ink0');
  // inner jamb, painted black up to the dado line
  f.rect(150, 50, 40, 182, 'stn1'); f.rect(150, 130, 40, 102, 'out'); f.hline(150, 189, 130, 'stn3');
  // stairs fading into the dark
  for (let s2 = 0; s2 < 9; s2++) {
    const y = 222 - s2 * 10, x0 = 196 + s2 * 6;
    f.rect(x0, y, 114 - s2 * 6, 10, 'ink1'); f.hline(x0, 309, y, 'stn1');
  }
  f.vline(196, 140, 231, 'stn0');
  // the chalk writing on the black jamb: five short lines, not legible from here
  const wipeX = 148 + Math.round(clamp01(o.wipe) * 46);
  for (let r = 0; r < 5; r++) {
    const y0 = 146 + r * 15, len = r === 4 ? 18 : 30 - (r % 2) * 4;
    for (let i = 0; i < len; i++) {
      const x = 155 + i;
      if (x < wipeX) continue;
      const y = y0 + ((i % 5 === 2) ? -1 : 0) + (hash(i, r, 94) < 0.2 ? 1 : 0);
      if (hash(i, r, 95) < 0.82) f.set(x, y, 'wh2');
      if (hash(i, r, 96) < 0.4) f.set(x, y - 1, 'wh1');
      if (hash(i, r, 97) < 0.25) f.set(x, y + 2, 'wh0');
    }
  }
  // where it has been washed: a wet smear
  for (let y = 138; y < 222; y++) for (let x = 150; x < Math.min(190, wipeX); x++) if ((x + y) % 3 === 0) f.set(x, y, 'ink1');
  // pavement
  for (let y = 232; y < H; y++) for (let x = 0; x < W; x++) f.set(x, y, y === 232 || x % 30 === 0 ? 'pv0' : y < 235 ? 'pv3' : 'pv2');
  // a constable's lantern held up to it
  const lamps: Lamp[] = [{ x: 200, y: 175, rx: 130, ry: 110, steps: 2, soft: true }];
  draw(f, CONSTABLE[4], 360, 232 - CONSTABLE[0].h + 1, { flip: true });
  f.rect(352, 200, 6, 7, 'ir1'); f.rect(353, 201, 4, 5, 'wm4', true);
  lamps.push({ x: 355, y: 203, rx: 60, ry: 50, steps: 2 });
  return { lamps, veils: [glow(355, 203, 18, 0.5), vignette(0.5)] };
}

// ---------------------------------------------------------------- what the police did not have
const ICONS: Record<string, string[]> = {
  print: [
    '....aaaaa....', '..aa.....aa..', '.a..aaaaa..a.', 'a..a.....a..a', 'a.a..aaa..a.a', 'a.a.a...a.a.a', 'a.a.a.a.a.a.a',
    'a.a.a.a.a.a.a', 'a.a.a..a..a.a', 'a.a..a...a..a', '.a.a..aaa..a.', '.a..a.....a..', '..a..aaaaa...', '...aa......a.',
  ],
  tube: [
    '...aaaaaaa...', '....a...a....', '....a...a....', '....a...a....', '....a...a....', '....a...a....', '....abbba....',
    '....abbba....', '....abbba....', '....abbba....', '....abbba....', '.....aba.....', '......a......',
  ],
  dna: [
    'a.........a..', '.a.......a...', '..aa...aa....', '....aaa......', '..aa...aa....', '.a..bbb..a...', 'a.........a..',
    '.a..bbb..a...', '..aa...aa....', '....aaa......', '..aa...aa....', '.a.......a...', 'a.........a..',
  ],
  camera: [
    '.............', '...aaaa......', 'aaaaaaaaaaaaa', 'a...........a', 'a...aaaaa...a', 'a..a.....a..a', 'a..a..b..a..a',
    'a..a.....a..a', 'a...aaaaa...a', 'a...........a', 'aaaaaaaaaaaaa', '.............',
  ],
};
export const CHECK_ROWS = [
  { label: 'FINGERPRINTS', icon: 'print' },
  { label: 'BLOOD TESTS', icon: 'tube' },
  { label: 'DNA', icon: 'dna' },
  { label: 'CAMERAS', icon: 'camera' },
];
export const checkRowY = (i: number) => 68 + i * 46;
export function checklist(f: Frame, t: number, o: { x: number[] }): Scene {
  wallpaper(f, 0, H, ['stn0', 'stn1', 'stn1']);
  const bx = 60, by = 14, bw = 360, bh = 240;
  f.rect(bx - 6, by - 6, bw + 12, bh + 12, 'wd2'); f.hline(bx - 6, bx + bw + 5, by - 6, 'wd3');
  f.rect(bx, by, bw, bh, 'stn0');
  bigC(f, 240, by + 14, 'IN 1888 POLICE HAD', 'wh1');
  bigC(f, 240, by + 28, 'NO...', 'wh0');
  f.hline(bx + 40, bx + bw - 41, by + 40, 'wh0');
  CHECK_ROWS.forEach((r, i) => {
    const y = checkRowY(i);
    draw(f, spr(ICONS[r.icon], { a: 'wh1', b: 'wh0' }), bx + 50, y - 6);
    big(f, bx + 90, y - 3, r.label, 'wh2', { s: 2 });
    const u = clamp01(o.x[i] ?? 0);
    if (u > 0) {
      // a red chalk cross struck through the row
      const n = Math.round(30 * u);
      for (let s = 0; s < n; s++) {
        for (const [ax, ay, dx, dy] of [[bx + 44, y - 12, 1, 0.9], [bx + 44, y + 15, 1, -0.9]]) {
          const px = Math.round(ax + s * dx * 0.9), py = Math.round(ay + s * dy * 0.9);
          f.set(px, py, 'rd3'); f.set(px + 1, py, 'rd2');
        }
      }
      if (u >= 1) f.hline(bx + 86, bx + 86 + bigW(r.label, 2) + 6, y + 4, 'rd3');
    }
  });
  return { lamps: [{ x: 240, y: -10, rx: 360, ry: 300, steps: 1, soft: true }], veils: [vignette(0.5)] };
}

// ---------------------------------------------------------------- an archive: the register of names, read with a glass
export function archive(f: Frame, t: number): Scene {
  desk(f, 0, H, 1);
  // an open ledger: two pages and a spine shadow
  const px = 36, py = 18, pw = 200, ph = 236;
  f.rect(px - 4, py - 3, pw * 2 + 8, ph + 8, 'rd0'); f.hline(px - 4, px + pw * 2 + 3, py - 3, 'rd1');
  for (const k of [0, 1]) {
    const x0 = px + k * pw;
    paper(f, x0, py, pw, ph, { tone: 4, shadow: false });
    for (let r = 0; r < 26; r++) {
      const y = py + 14 + r * 8;
      f.hline(x0 + 10, x0 + pw - 11, y + 3, 'pa3');
      hand(f, x0 + 14, y, 70, 1, { seed: r + k * 40, k: 'ink1' });
      hand(f, x0 + 96, y, 88, 1, { seed: r + k * 40 + 9, k: 'ink2' });
    }
    f.vline(x0 + 90, py + 10, py + ph - 10, 'rd2');
  }
  f.vline(px + pw - 1, py, py + ph - 1, 'pa2'); f.vline(px + pw, py, py + ph - 1, 'pa1');
  // the magnifying glass moving down the right page, enlarging what it covers
  const gx = 330, gy = 60 + Math.round(((t * 22) % 150));
  const R = 26;
  const src = f.c.slice();
  for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) {
    const d = Math.hypot(x, y);
    if (d > R) continue;
    const sx = gx + Math.round(x / 2), sy = gy + Math.round(y / 2);
    const k = src[sy * W + sx];
    if (k) f.set(gx + x, gy + y, k);
  }
  for (let a = 0; a < 6.3; a += 0.03) for (let w = 0; w < 3; w++) f.set(Math.round(gx + Math.cos(a) * (R + 1 + w)), Math.round(gy + Math.sin(a) * (R + 1 + w)), w === 1 ? 'gold' : 'goldD');
  for (let i = 0; i < 6; i++) f.set(gx - 14 + i, gy - 16 + i, 'pa5');
  for (let s = 0; s < 44; s++) for (let w = -2; w <= 2; w++) f.set(gx + 20 + s + Math.round(w * 0.7), gy + 20 + s - Math.round(w * 0.7), w === -2 ? 'wd4' : w === 2 ? 'wd1' : 'wd2');
  return { lamps: [{ x: 420, y: -20, rx: 420, ry: 300, steps: 2, soft: true }], veils: [vignette(0.5)] };
}

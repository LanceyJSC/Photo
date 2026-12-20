// Cutaway of a German fire-control post on the Normandy cliffs just before dawn on 6 June 1944, drawn from photos of the
// post at Longues-sur-Mer (WN48): a wide observation slit under a heavy roof slab that overhangs the seaward side, pale
// board-formed concrete, a rusty ribbed steel ceiling, steel door frames, stairs, round cable holes in the walls. The roof
// slab, the front wall and the floor are cut in section (with their reinforcing bars); behind them, the side wall of the
// room. The hand-placed sentry stands at the slit in profile, binoculars up, looking straight out at the horizon, where
// the fleet is. Weather from the sources: overcast, low cloud, strong wind, rough sea.
import { C, OUT, P, PH, PImg, PM, PW, cel, fill, hash, hex, mix, sprite } from './px';
import { CON, RUST, SENTRY_C, WOOD, ammoCan, armada, calendar, chart, jerrycan, mug, overcast, phone, roughSea, sectorMap } from './lookout';
import { SENTRY_BINO } from './sprites/sentry';

const H = hex;
// the section: roof slab, ceiling, slit, front wall, overhang, floor, horizon
const SLAB = 20, CEIL = 24, SLIT0 = 46, SILL = 80, WIN = 214, WOUT = 244, OVER = 278, FLOOR = 155, HZ = 60;
const SX = 181, SY = FLOOR - SENTRY_BINO.length; // eye level comes out at the horizon, binoculars at the slit
const LAMP: [number, number] = [122, 32];
const lampD = (x: number, y: number) => Math.hypot((x - LAMP[0]) * 0.8, y - LAMP[1]);
const CUT = P(['#4e463c', '#6a604f', '#857a65', '#a0947c', '#b4a88e']);
const GRASS = P(['#2e3e24', '#3e5030', '#506440', '#66784e']);
const EARTH = P(['#3a2a1e', '#4e3828', '#634834', '#7a5c42']);
const ROCK = P(['#5c5852', '#76706a', '#8c867c', '#a29a8c', '#b6ae9c']);
const FG = P(['#3c4434', '#525c46', '#6a7558', '#848e6c']); // field grey kit
const STEELD = P(['#26262e', '#3a3a44', '#55555f', '#7a7a86']);

const inRoom = (x: number, y: number) => x < WIN && y >= CEIL && y < FLOOR;
const isCut = (x: number, y: number) => x >= 0 && x < PW && y >= 0 && y < PH &&
  ((x < OVER && y < SLAB) || (x >= WIN && x < WOUT && y >= CEIL && (y < SLIT0 || y >= SILL)) || (x < WOUT && y >= FLOOR));
// the ground outside: a bank against the wall, level to the cliff edge, then the face falls away
const EDGE = 286;
const groundY = (x: number) => x < EDGE ? 96 + Math.round((x - WOUT) / 16) : 98 + Math.round(Math.pow((x - EDGE) / 30, 1.5) * 42);

// ---------------------------------------------------------------- outside
function ground(img: PImg, t: number) {
  for (let x = WOUT; x < PW; x++) {
    const g = groundY(x);
    for (let y = g; y < PH; y++) {
      const d = y - g;
      let c: C;
      if (x >= EDGE) {
        // limestone in beds, each bed lit on top and shadowed under its lip; scrub in the cracks
        const bed = Math.floor((y + hash(Math.floor(x / 7), 0, 5) * 2) / 6), by = (y + Math.floor(hash(Math.floor(x / 7), 0, 5) * 2)) % 6;
        c = d < 2 ? GRASS[3] : d < 3 ? GRASS[1] : by === 0 ? ROCK[4] : by === 5 ? ROCK[0] : ROCK[1 + (bed % 3)];
        if (d > 4 && hash(Math.floor(x / 3), Math.floor(y / 3), 8) < 0.07) c = GRASS[1 + (hash(x, y, 9) < 0.5 ? 1 : 0)];
      } else {
        // turf, then the cut earth with stones and roots
        c = d === 0 ? GRASS[3] : d < 3 ? GRASS[2] : d < 5 ? GRASS[0] : EARTH[d < 9 ? 3 : 2];
        if (d >= 5) {
          const r = hash(x, y, 4);
          if (r < 0.04) c = EARTH[0]; else if (r < 0.06) c = EARTH[1];
          // the odd flint, small and half buried
          if (hash(Math.floor(x / 4), Math.floor(y / 5), 6) < 0.025 && x % 4 < 2 && y % 5 === 0) { c = ROCK[1]; img.set(x, y - 1, ROCK[3]); }
        }
      }
      img.set(x, y, c);
    }
    img.set(x, g - 1, OUT);
    // grass blades along the top, bending in the wind
    if (x < EDGE + 4 && hash(x, 1, 9) < 0.55) {
      const h = 1 + Math.floor(hash(x, 3, 9) * 3), lean = Math.round(Math.sin(t * 2.2 + x * 0.4) * 0.7) + 1;
      for (let i = 1; i <= h; i++) img.set(x + (i === h ? lean : 0), g - 1 - i, GRASS[i === h ? 3 : 2]);
    }
  }
  for (let x = EDGE; x < PW; x++) { const a = groundY(x), b = groundY(x + 1); for (let y = a; y <= b; y++) img.set(x, y, OUT); }
}
// barbed wire along the cliff top: wooden stakes and a sagging coil between them
function wire(img: PImg, t: number) {
  const stakes = [252, 266, 280];
  for (const sx of stakes) {
    const g = groundY(sx);
    img.vline(sx, g - 14, g - 1, H('#5a3a24')); img.vline(sx + 1, g - 14, g - 1, H('#3a2414')); img.set(sx, g - 15, OUT); img.set(sx + 1, g - 15, OUT);
  }
  for (let k = 0; k < stakes.length - 1; k++) {
    const a = stakes[k], b = stakes[k + 1];
    for (let x = a; x <= b; x++) {
      const u = (x - a) / (b - a), sag = Math.sin(u * Math.PI) * 2, g = groundY(x);
      for (const [h0, ph] of [[12, 0], [7, 1.3]] as [number, number][]) {
        const y = g - h0 + sag + Math.round(Math.sin(x * 0.9 + ph + Math.sin(t * 3) * 0.2) * 1.4);
        img.set(x, y, STEELD[1]);
        if ((x + ph * 3) % 4 < 1) { img.set(x, y - 1, STEELD[3]); img.set(x, y + 1, STEELD[3]); } // the barbs
      }
    }
  }
}
// camouflage net hanging off the front of the roof slab, stirring in the wind
function camoNet(img: PImg, t: number) {
  for (let x = WOUT - 6; x < OVER + 2; x++) {
    const len = 7 + Math.round(Math.sin(x * 0.45) * 3 + hash(x, 0, 41) * 4) + (x > OVER - 8 ? 6 : 0);
    const sway = Math.sin(t * 1.8 + x * 0.2) * 0.8;
    for (let i = 0; i < len; i++) {
      const xx = x + Math.round(sway * i / len), y = SLAB + i;
      const mesh = (x + i) % 3 === 0 || (x - i) % 3 === 0;
      const tuft = hash(Math.floor(x / 3), Math.floor(i / 2), 43);
      if (tuft < 0.45) img.set(xx, y, [FG[1], FG[2], H('#5a4a30'), FG[0]][Math.floor(tuft * 9) % 4]);
      else if (mesh) img.set(xx, y, H('#2a2a1e'));
    }
    img.set(x, SLAB, OUT);
  }
}
function gulls(img: PImg, t: number) {
  for (const [x0, y0, ph] of [[262, 30, 0], [298, 40, 1.7], [236, 34, 3.1]] as [number, number, number][]) {
    const x = Math.round(x0 + Math.sin(t * 0.4 + ph) * 6), y = Math.round(y0 + Math.sin(t * 0.7 + ph) * 2), up = Math.sin(t * 6 + ph) > 0;
    img.set(x, y, H('#d8d8dc')); img.set(x - 1, y + (up ? -1 : 0), H('#c4c4cc')); img.set(x + 1, y + (up ? -1 : 0), H('#c4c4cc'));
    img.set(x - 2, y + (up ? -1 : 1), H('#9a9aa6')); img.set(x + 2, y + (up ? -1 : 1), H('#9a9aa6'));
  }
}

// ---------------------------------------------------------------- the cut concrete, with its reinforcing bars
function cutConcrete(img: PImg) {
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) {
    if (!isCut(x, y)) continue;
    const r = hash(Math.floor(x / 2), Math.floor(y / 2), 31);
    let c = CUT[2];
    if (r < 0.035 && x % 2 === 0) c = y % 2 === 0 ? CUT[3] : CUT[1];
    else if (r > 0.97) c = CUT[1];
    img.set(x, y, c);
  }
  // shading one pixel in from every edge: lighter on top faces, darker under
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) {
    if (!isCut(x, y)) continue;
    if (!isCut(x, y - 1) || !isCut(x - 1, y) || !isCut(x + 1, y) || !isCut(x, y + 1)) { img.set(x, y, OUT); continue; }
    if (!isCut(x, y - 2)) img.set(x, y, CUT[4]); else if (!isCut(x, y + 2) || !isCut(x + 2, y)) img.set(x, y, CUT[1]);
  }
  // the bars, cut end-on: two layers in the slab and the floor, a column of them in the wall
  const bar = (x: number, y: number) => { img.set(x, y, CUT[0]); img.set(x + 1, y, CUT[0]); img.set(x, y + 1, CUT[0]); img.set(x + 1, y + 1, CUT[1]); };
  for (let x = 6; x < OVER - 4; x += 9) { bar(x, 5); bar(x + 4, 14); }
  for (let x = 6; x < WOUT - 4; x += 9) { bar(x, 162); bar(x + 4, 172); }
  for (let y = 30; y < PH - 26; y += 9) { if (y > SLIT0 - 4 && y < SILL + 4) continue; bar(WIN + 5, y); bar(WOUT - 7, y + 4); }
}

// ---------------------------------------------------------------- the room
function room(img: PImg) {
  for (let y = CEIL; y < FLOOR; y++) for (let x = 0; x < WIN; x++) {
    const d = lampD(x, y);
    let k = d < 26 ? 4 : d < 54 ? 3 : d < 96 ? 2 : 1;
    if (y % 8 === 0) k = Math.max(0, k - 1);
    else if ((x + Math.floor(y / 8) * 53) % 151 === 0) k = Math.max(0, k - 1);
    if (y > FLOOR - 10) k = Math.max(0, k - 1); // grime along the bottom of the wall
    img.set(x, y, CON[k]);
  }
  // the floor beyond the cut
  for (let y = FLOOR - 5; y < FLOOR; y++) for (let x = 0; x < WIN; x++) img.set(x, y, y === FLOOR - 5 ? OUT : hash(x, y, 50) < 0.06 ? CON[0] : mix(CON[1], OUT, 0.3));
  // the ribbed steel ceiling, cut in section: a corrugated profile, rust coloured
  for (let x = 0; x < WIN; x++) {
    const ph = x % 8, dy = ph < 4 ? 0 : 2;
    for (let y = SLAB; y < SLAB + dy + 1; y++) img.set(x, y, RUST[2 + (y === SLAB ? 1 : 0)]);
    img.set(x, SLAB + dy + 1, RUST[1]); img.set(x, SLAB + dy + 2, RUST[0]);
    if (ph === 0 || ph === 4) { img.set(x, SLAB + 1, RUST[0]); img.set(x, SLAB + 2, RUST[0]); }
  }
  // dawn light from the slit: a cool band on the wall, coming in level and spreading
  for (let x = 96; x < WIN; x++) {
    const u = (WIN - x) / (WIN - 96), y0 = SLIT0 - u * 6, y1 = SILL + u * 22;
    for (let y = Math.ceil(y0); y < y1; y++) if (inRoom(x, y)) img.blend(x, y, H('#c8d0e4'), 0.18 * (1 - u));
  }
}
// a doorway with a steel frame, onto the stairs down to the lower floor
function doorway(img: PImg) {
  const x0 = 8, x1 = 38, y0 = 58;
  for (let y = y0; y < FLOOR - 5; y++) for (let x = x0; x < x1; x++) img.set(x, y, mix(H('#2a2420'), H('#4a3e36'), (x - x0) / (x1 - x0) * 0.5));
  // the stairs going down and away, each tread catching a little light from the room
  for (let s = 0; s < 6; s++) {
    const ty = FLOOR - 6 + s * 0, tx0 = x0 + 4 + s * 4;
    const y = y0 + 64 + s * 5;
    if (y < FLOOR - 5) { img.hline(tx0, x1 - 1, y, H('#6a5a4c')); img.hline(tx0, x1 - 1, y + 1, H('#3a302a')); }
    void ty;
  }
  // frame: dark rusty steel, the hinge side thicker
  for (let y = y0 - 3; y < FLOOR - 5; y++) { img.set(x0 - 3, y, OUT); img.set(x0 - 2, y, RUST[1]); img.set(x0 - 1, y, RUST[0]); img.set(x1, y, RUST[0]); img.set(x1 + 1, y, RUST[1]); img.set(x1 + 2, y, OUT); }
  for (let x = x0 - 3; x <= x1 + 2; x++) { img.set(x, y0 - 3, OUT); img.set(x, y0 - 2, RUST[2]); img.set(x, y0 - 1, RUST[0]); }
  // the open steel door, swung back against the wall, seen edge-on with its bolts
  const d = new PM().rect(x0 - 8, y0 - 1, 5, FLOOR - 5 - y0 + 1); cel(img, d, { tones: [RUST[0], RUST[1], RUST[2], RUST[3]], sw: 1, lw: 1 });
  for (const y of [y0 + 8, y0 + 46, y0 + 80]) img.set(x0 - 6, y, RUST[4]);
}
function ventHole(img: PImg, x: number, y: number) {
  const m = new PM().ell(x, y, 3.5, 3.5); fill(img, m, H('#1e1814'));
  img.set(x - 2, y + 2, CON[3]); img.set(x - 1, y + 3, CON[3]); img.set(x + 1, y - 3, OUT);
}
// cables in clips along the wall under the ceiling, dropping to the telephone
function cables(img: PImg) {
  for (let x = 40; x < WIN; x++) { img.set(x, CEIL + 3, H('#1e1a18')); img.set(x, CEIL + 5, H('#3a2a20')); if (x % 18 === 0) { img.set(x, CEIL + 2, STEELD[3]); img.set(x, CEIL + 4, STEELD[3]); } }
  for (let y = CEIL + 5; y < 86; y++) img.set(98, y, H('#3a2a20'));
}
// wooden shelf with brackets, and on it a mess tin, a canteen, a gas-mask canister, a spare helmet, field manuals
const CANTEEN = ['..OO....', '..OnO...', '.OOOOO..', 'OkKKKKO.', 'OkKKKKkO', 'OOOOOOOO', 'OfFbFFfO', 'OfFbFFfO', 'OfFbFFfO', 'OfFbFFfO', '.OfbFfO.', '..OOOO..'];
const MASKCAN = ['.OOOOO.', 'OmMMMmO', 'OOOOOOO', 'OgGGGgO', 'OdgggdO', 'OgGGGgO', 'OdgggdO', 'OgGGGgO', 'OdgggdO', 'OgGGGgO', 'OdgggdO', 'OgGGGgO', '.OOOOO.'];
const MESSTIN = ['..OOOO..', '.OaAAaO.', 'OaAAAAaO', 'OaaAAaaO', 'OsaaaasO', '.OssssO.', '..OOOO..'];
const HELMET = ['....OOOOO...', '..OOHHHHhO..', '.OHHwHHHHhO.', '.OHHHHHHHhO.', 'OOhhhhhhhhkO', '.OOOOOOOOOO.'];
function shelf(img: PImg) {
  const y = 68, x0 = 104, x1 = 164;
  const sp = { O: OUT, n: H('#8a8a92'), k: H('#2a2624'), K: H('#4a4440'), f: H('#6a4a30'), F: H('#8a6440'), b: H('#3a2a1c'),
    m: FG[2], M: FG[3], g: FG[1], G: FG[2], d: FG[0], a: STEELD[2], A: STEELD[3], s: STEELD[1],
    H: H('#7a8468'), h: H('#5e6850'), k2: H('#3e4636'), w: H('#a2ab92') } as Record<string, C>;
  sprite(img, MESSTIN, x0 + 3, y - 7, sp);
  sprite(img, CANTEEN, x0 + 13, y - 12, sp);
  sprite(img, MASKCAN, x0 + 24, y - 13, sp);
  sprite(img, HELMET, x0 + 33, y - 6, { ...sp, k: H('#3e4636') });
  // field manuals, stacked
  for (const [i, c] of [[0, H('#7a2a22')], [1, H('#3a4a6a')], [2, H('#c8b490')]] as [number, C][]) { img.rect(x0 + 47, y - 3 - i * 3, 11, 3, c); img.hline(x0 + 47, x0 + 57, y - 3 - i * 3, OUT); img.set(x0 + 57, y - 2 - i * 3, H('#efe4cc')); }
  // the board and its two brackets
  const b = new PM().rect(x0, y, x1 - x0, 3); cel(img, b, { tones: WOOD, sw: 1, lw: 1 });
  for (const bx of [x0 + 6, x1 - 8]) { img.line(bx, y + 3, bx + 4, y + 8, OUT); img.vline(bx, y + 3, y + 8, OUT); img.set(bx + 1, y + 4, STEELD[3]); }
}
function plottingTable(img: PImg, t: number) {
  const x0 = 98, x1 = 172, top = 114;
  const m = new PM().rect(x0, top, x1 - x0, 4); cel(img, m, { tones: WOOD, sw: 1, lw: 1 });
  for (const lx of [x0 + 3, x1 - 7]) { const lg = new PM().rect(lx, top + 4, 4, FLOOR - 4 - top - 4); cel(img, lg, { tones: WOOD, sw: 1, lw: 0 }); }
  img.hline(x0 + 7, x1 - 8, top + 24, WOOD[5]); // the stretcher between the legs
  phone(img, x0 + 2, top);
  sectorMap(img, x0 + 28, top + 1);
  mug(img, x1 - 10, top, t);
  // under it: an ammunition box and a jerrycan
  ammoCan(img, x0 + 10, FLOOR - 4, 20, 13, true);
  jerrycan(img, x0 + 40, FLOOR - 4);
}
// a Kar 98k leaning against the wall: butt on the floor, muzzle up, sling hanging loose
function rifle(img: PImg) {
  const bx = 176, by = FLOOR - 5, tx = 180, ty = 88;
  const n = by - ty;
  for (let i = 0; i <= n; i++) {
    const u = i / n, x = Math.round(bx + (tx - bx) * u), y = by - i;
    if (u < 0.12) { img.set(x - 1, y, OUT); img.set(x, y, WOOD[2]); img.set(x + 1, y, WOOD[1]); img.set(x + 2, y, OUT); } // butt
    else if (u < 0.24) { img.set(x - 1, y, OUT); img.set(x, y, WOOD[2]); img.set(x + 1, y, OUT); } // wrist
    else if (u < 0.8) { img.set(x - 1, y, OUT); img.set(x, y, WOOD[1]); img.set(x + 1, y, STEELD[2]); img.set(x + 2, y, OUT); } // stock and barrel
    else { img.set(x, y, STEELD[1]); img.set(x + 1, y, OUT); } // muzzle
  }
  img.set(bx + 3, by - 26, STEELD[3]); img.set(bx + 4, by - 26, STEELD[2]); img.set(bx + 4, by - 25, OUT); // the bolt handle
  for (let i = 0; i < 24; i++) img.set(bx - 2 + Math.round(Math.sin(i / 24 * Math.PI) * -2), by - 8 - i * 1.6, H('#3a2414'));
}
function lamp(img: PImg, t: number) {
  const sway = Math.round(Math.sin(t * 0.9) * 0.6);
  img.glow(LAMP[0] + sway, LAMP[1] + 3, 58, H('#ffc46a'), 0.2, 4);
  img.glow(LAMP[0] + sway, LAMP[1] + 3, 16, H('#fff0c0'), 0.35, 3);
  img.vline(LAMP[0], CEIL, LAMP[1] - 2, OUT);
  const x = LAMP[0] + sway, y = LAMP[1];
  img.rect(x - 2, y - 2, 5, 2, H('#7e361e')); img.hline(x - 2, x + 2, y - 3, OUT);
  const bulb = new PM().ell(x + 0.5, y + 3, 3, 3.5); fill(img, bulb, H('#fff4c8'), H('#c88a3a'));
  img.set(x - 1, y + 2, H('#ffffff'));
  for (const dx of [-3, 0, 3]) img.vline(x + dx + (dx > 0 ? 1 : 0), y, y + 6, OUT);
  img.hline(x - 2, x + 3, y + 7, OUT);
}
function sentry(img: PImg) {
  sprite(img, SENTRY_BINO, SX, SY, SENTRY_C);
  // the dawn from the slit catches his front: the colour just inside his outline on the seaward side
  SENTRY_BINO.forEach((r, j) => {
    const y = SY + j; if (y > SILL + 6) return;
    const i = r.lastIndexOf('O'); if (i < 1) return;
    const k = r[i - 1]; if (k === 'O' || k === '.' || k === ' ') return;
    img.blend(SX + i - 1, y, H('#d8dcec'), 0.35);
  });
}

export type PxPostOpts = { fire?: boolean };
export function postPX(img: PImg, t: number, o: PxPostOpts = {}) {
  const fire = o.fire ?? false;
  overcast(img, 0, PW, 0, HZ, t);
  roughSea(img, 0, PW, HZ, PH, t);
  armada(img, HZ, t, fire, 60);
  gulls(img, t);
  ground(img, t);
  wire(img, t);
  room(img);
  // the slit's sill seen beyond the cut: dark gravelly concrete
  for (let x = WIN; x < WOUT; x++) { img.set(x, SILL - 1, H('#4a423a')); img.set(x, SILL - 2, H('#5e554a')); }
  cutConcrete(img);
  camoNet(img, t);
  doorway(img);
  ventHole(img, 176, 40);
  ventHole(img, 60, 36);
  cables(img);
  calendar(img, 50, 46);
  chart(img, 50, 96);
  shelf(img);
  lamp(img, t);
  plottingTable(img, t);
  rifle(img);
  sentry(img);
  for (let k = 0; k < 8; k++) {
    const x = LAMP[0] - 34 + ((k * 23 + t * 2) % 68), y = CEIL + 8 + ((k * 17 + t * 1.2) % 50);
    if (lampD(x, y) < 40 && inRoom(x, y)) img.blend(x, y, H('#fff0c0'), 0.7);
  }
}

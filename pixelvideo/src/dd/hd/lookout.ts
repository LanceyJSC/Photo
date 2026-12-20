// Opening shot, redrawn in full detail: just before dawn on 6 June 1944, inside a German casemate on the Normandy
// coast. A lookout stands at the stepped gun embrasure with his binoculars up; an MG 42 rests on the sill; on the
// plank table are his field telephone, the log book, an enamel mug and an ashtray; ammunition boxes and a grenade
// crate under it; a caged lamp hangs from the ceiling and the June calendar is pinned to the wall. Through the slit:
// the dawn, the obstacles on the beach and the invasion fleet spread along the whole horizon.
import { C, HH, HW, Img, M, Pt, bayer, clamp01, fbm, hash, hex, mix, noise, pick, shade, spline, text3, text3W, tube, Shade } from './engine';
import { sky, sea, ship, balloon, hedgehog, stake } from './bunker';

const H = (s: string) => hex(s);
const P = (a: string[]) => a.map(H);
// ---------------------------------------------------------------- palette
const CONC = P(['#110e10', '#1a1517', '#241d1e', '#302626', '#3d302e', '#4c3c38', '#5e4a42', '#735a4e', '#8a6c5a', '#a3806a']);
const CONC_COOL = P(['#141419', '#1d1d24', '#272730', '#33323c', '#413e49', '#524d58', '#675f69', '#7e727b', '#98878d', '#b39fa1']);
const WOOD = P(['#1c110b', '#2a1a10', '#3a2416', '#4c301c', '#603d23', '#764c2b', '#8d5d35', '#a87042', '#c38a55']);
const TUNIC = P(['#101410', '#171d17', '#1f271f', '#283228', '#323e31', '#3e4c3c', '#4c5b48', '#5e6d57', '#748266']);
const HELM = P(['#0f1210', '#171c18', '#202721', '#2a332b', '#364137', '#445246', '#566557', '#6f7e6d', '#8f9b88']);
const SKIN = P(['#2c1813', '#43271e', '#5c3628', '#774834', '#915b43', '#a97055', '#c0896c', '#d6a487']);
const HAIR = P(['#120c09', '#1e140e', '#2b1d14', '#3a281b']);
const LEATHER = P(['#0c0a08', '#15110d', '#201913', '#2c231a', '#3a2e22', '#4b3c2c']);
const STEEL = P(['#0b0c0e', '#131518', '#1c1f23', '#262a2f', '#31363c', '#3f454c', '#535a62', '#6f7780', '#959da5']);
const BAKE = P(['#120a07', '#1d110b', '#2a1810', '#381f14', '#47281a', '#593322', '#6e412c']);
const OLIVE = P(['#14160f', '#1d2016', '#272b1d', '#323726', '#3e4430', '#4c533b', '#5d6548', '#737b5a']);
const CANVAS = P(['#1c1d16', '#272920', '#33352a', '#404235', '#4f5142', '#606250', '#757662']);
const PAPER = P(['#5a4c3c', '#7a6a54', '#9a876b', '#b8a383', '#d1bd9b', '#e4d3b2', '#f2e6cb']);
const BRASS = P(['#3a2a10', '#5a4218', '#7e5e22', '#a27c30', '#c69c44', '#e6c26a', '#fbe6a0']);
const WARM = H('#ffb45a'), WARM2 = H('#ffdc96'), DAWN = H('#e9a985'), DAWN2 = H('#f7c69a');
const INK = H('#0a0808');

// light from the caged lamp (upper left, in front of the wall) and from the embrasure (the dawn)
const LAMP = { x: 206, y: 50 };
const O = { x0: 312, x1: 892, y0: 92, y1: 250 }; // the clear opening, where we see out
const STEP = 14, NSTEP = 3;
const lampAt = (x: number, y: number, r = 430) => clamp01(1 - Math.hypot((x - LAMP.x) * 0.9, y - LAMP.y) / r);
const dawnAt = (x: number, y: number) => {
  const cx = Math.max(O.x0, Math.min(O.x1, x)), cy = Math.max(O.y0, Math.min(O.y1, y));
  return clamp01(1 - Math.hypot(x - cx, (y - cy) * 1.3) / 150);
};

function sh(img: Img, m: M, ramp: C[], o: Partial<Shade> = {}) { shade(img, m, { ramp, outline: INK, dither: 0.35, ...o }); }

// ---------------------------------------------------------------- what we see out of the slit
function outside(img: Img, t: number, o: LookoutOpts) {
  const hz = 182, sunX = 790;
  sky(img, hz, t, sunX, 128, 0);
  sea(img, hz, 234, t, sunX);
  armada(img, hz, t, o.fleet ?? 1, o.fire ?? true);
  // the beach below the bunker: wet sand at low tide, belts of stakes and steel hedgehogs
  for (let y = 234; y < 262; y++) for (let x = 250; x < 950; x++) {
    const u = (y - 234) / 28;
    const rip = Math.sin(x * 0.11 + y * 1.3 + noise(x / 40, y / 6) * 3) > 0.75 ? 0.14 : 0;
    let c = pick(P(['#4a3d42', '#5e4b4c', '#7a6159', '#957765', '#ad8c74', '#c3a184']), 0.2 + u * 0.65 + rip + (noise(x / 9, y / 3, 2) - 0.5) * 0.2, x, y, 0.7);
    if (u < 0.4) c = mix(c, DAWN, clamp01(1 - Math.abs(x - sunX) / 260) * (0.4 - u) * 1.4);
    img.set(x, y, c);
  }
  const sw = Math.sin(t * 0.8) * 1.2;
  for (let x = 250; x < 950; x++) {
    const ey = 235 + sw + Math.sin(x * 0.04 + t) + noise(x / 18, t * 0.5) * 1.6;
    img.set(x, ey, H('#d9dcd8'));
    if (hash(x, 1, Math.floor(t * 3)) < 0.45) img.set(x, ey + 1, H('#9aa6aa'));
  }
  for (let i = 0; i < 22; i++) stake(img, 300 + i * 29 + hash(i, 1, 3) * 9, 242 + hash(i, 2, 3) * 2, 9);
  for (let i = 0; i < 16; i++) hedgehog(img, 316 + i * 38 + hash(i, 4, 3) * 12, 252 + hash(i, 5, 3) * 2, 0.6, 0.8);
}

// The fleet as the lookout saw it: ships in every gap along the horizon, from tiny far hulls to warships close in.
const ARMADA = (() => {
  const rows = [{ n: 52, L: 17, dy: 0 }, { n: 32, L: 27, dy: 1.5 }, { n: 20, L: 38, dy: 4 }, { n: 9, L: 62, dy: 8 }, { n: 3, L: 118, dy: 14 }];
  const kinds = ['tr', 'lst', 'dd', 'tr', 'cr', 'lst', 'tr', 'bb', 'dd', 'lst'];
  const out: { kind: string; x: number; row: number; L: number; flip: boolean; gun: number; bal: boolean; dy: number }[] = [];
  rows.forEach((r, ri) => {
    const span = 660 / r.n;
    for (let i = 0; i < r.n; i++) {
      let kind = kinds[Math.floor(hash(i, ri, 40) * kinds.length)];
      if (ri === 4) kind = ['cr', 'bb', 'dd'][i];
      const sc: Record<string, number> = { bb: 1, cr: 0.85, dd: 0.62, tr: 0.75, lst: 0.6 };
      out.push({ kind, row: ri, x: 280 + i * span + hash(i, ri, 42) * span * 0.6, L: r.L * sc[kind] * (0.85 + hash(i, ri, 43) * 0.3), flip: hash(i, ri, 46) < 0.45,
        gun: hash(i, ri, 45) * 6, bal: (kind === 'lst' || kind === 'tr') && hash(i, ri, 44) < 0.6 && ri >= 3, dy: r.dy + hash(i, ri, 48) * (ri < 2 ? 1 : 2) });
    }
  });
  return out;
})();
function armada(img: Img, hz: number, t: number, n: number, fire: boolean) {
  const tones: [C, C][] = [[H('#6c6580'), H('#8a7a8c')], [H('#5a5670'), H('#8c7c8e')], [H('#45455e'), H('#9a8090')], [H('#30344a'), H('#b08c8c')], [H('#1c2030'), H('#cf9c86')]];
  ARMADA.forEach((s, i) => {
    if (hash(i, 7, 47) > n) return;
    const x = s.x - t * (0.3 + s.row * 0.35);
    const wl = Math.round(hz + s.dy);
    const [c, r] = tones[s.row];
    if (s.bal) balloon(img, x + (s.flip ? -0.5 : 0.5) * s.L, wl - s.L * 0.55 - 5, wl - s.L * 0.12, Math.max(0.45, s.L / 60), c, r);
    const per = 5 + s.gun;
    ship(img, s.kind, x, wl, s.L, c, r, s.flip, t + i, fire && s.row >= 2 ? (t + s.gun * 1.7) % per : -1);
    if (s.row >= 2) for (let k = 0; k < s.L * 0.8; k += 2) img.set(s.flip ? x - s.L * 0.1 - k : x + s.L * 0.1 + k, wl + 1, mix(c, H('#3b4a5c'), 0.5));
  });
}

// ---------------------------------------------------------------- the casemate
function concreteAt(img: Img, x: number, y: number, base: number, cool: number, seed = 0) {
  const plank = y % 11 === 0 && noise(x / 26, y, 4 + seed) > 0.4 ? -0.1 : (y % 11 === 1 && noise(x / 26, y - 1, 4 + seed) > 0.4 ? 0.05 : 0);
  const stain = (fbm(x / 55, y / 38, 9 + seed, 3) - 0.5) * 0.3 + (fbm(x / 9, y / 70, 19, 2) - 0.5) * (y > 300 ? 0.12 : 0.06);
  const pit = hash(x, y, 13 + seed) < 0.035 ? -0.13 : hash(x, y, 14 + seed) < 0.025 ? 0.08 : 0;
  const l = base + plank + stain + pit;
  const a = pick(CONC, l, x, y, 0.5), b = pick(CONC_COOL, l, x, y, 0.5);
  return cool > 0.02 ? mix(a, b, Math.min(1, cool)) : a;
}
type Rect = { x0: number; x1: number; y0: number; y1: number };
const grow = (r: Rect, e: number): Rect => ({ x0: r.x0 - e, x1: r.x1 + e, y0: r.y0 - e, y1: r.y1 + e });
const inR = (r: Rect, x: number, y: number) => x >= r.x0 && x < r.x1 && y >= r.y0 && y < r.y1;
function casemate(img: Img, t: number, flash: number) {
  const outer = grow(O, STEP * NSTEP);
  // the back wall and ceiling: board-marked concrete lit by the lamp, cooler toward the embrasure
  for (let y = 0; y < HH; y++) for (let x = 0; x < HW; x++) {
    if (inR(outer, x, y) || (y >= TOP.y0 && x >= TOP.x0)) continue;
    if (y > 506) { img.set(x, y, concreteAt(img, x, y, 0.2 + (y - 506) / 34 * 0.2 + lampAt(x, y) * 0.25, 0.1, 31)); continue; }
    const l = 0.15 + lampAt(x, y) * 0.66 + dawnAt(x, y) * 0.22 + flash * 0.1;
    img.set(x, y, concreteAt(img, x, y, l, dawnAt(x, y) * 0.8));
  }
  // ceiling slab edge and a conduit along it
  for (let x = 0; x < HW; x++) { img.set(x, 14, mix(img.get(x, 14), INK, 0.5)); img.set(x, 15, mix(img.get(x, 15), H('#8a6c5a'), lampAt(x, 15) * 0.6)); }
  const pipe = new M().rect(0, 22, HW, 6); sh(img, pipe, STEEL, { light: [-0.2, -0.9, 0.3], round: 3, tint: (x, y, c) => mix(c, WARM, lampAt(x, y) * 0.35) });
  for (let x = 60; x < HW; x += 150) { const cl = new M().rect(x, 19, 5, 12); sh(img, cl, STEEL, { round: 2 }); }
  // the stepped embrasure: each step has an underside (dark), a sill (lit by the sky), two cheeks and a face
  for (let k = 0; k < NSTEP; k++) {
    const F = grow(O, STEP * (NSTEP - k)), G = grow(F, -9), N = grow(O, STEP * (NSTEP - k - 1));
    for (let y = F.y0; y < F.y1; y++) for (let x = F.x0; x < F.x1; x++) {
      if (inR(N, x, y)) continue;
      let face: number, l: number, cool: number;
      if (inR(G, x, y)) { face = 4; l = 0.3 + lampAt(x, y) * 0.35; cool = 0.5; } // riser facing us
      else {
        const dl = x - F.x0, dr = F.x1 - 1 - x, dt = y - F.y0, db = F.y1 - 1 - y;
        const m = Math.min(dl, dr, dt, db);
        face = m === dt ? 0 : m === db ? 1 : m === dl ? 2 : 3;
        l = [0.1, 0.62, 0.5, 0.2][face] + lampAt(x, y) * 0.15 + (face === 1 ? (1 - db / 9) * 0.08 : 0);
        cool = [0.6, 0.9, 0.5, 0.8][face];
      }
      let c = concreteAt(img, x, y, l + flash * (face === 1 || face === 2 ? 0.2 : 0.08), cool, k * 7 + face);
      if (face === 2) c = mix(c, DAWN, 0.18); // the left cheeks face the sunrise
      if (face === 1) c = mix(c, H('#b0a0a6'), 0.12);
      img.set(x, y, c);
    }
    // crisp arrises: a lit line on the sill edges, a dark line under each lintel
    for (let x = F.x0; x < F.x1; x++) { img.set(x, F.y1 - 1, mix(img.get(x, F.y1 - 1), H('#c4b0aa'), 0.5)); img.set(x, F.y0, mix(img.get(x, F.y0), INK, 0.5)); }
    for (let x = G.x0; x < G.x1; x++) img.set(x, G.y1, mix(img.get(x, G.y1), INK, 0.35));
    for (let y = F.y0; y < F.y1; y++) img.set(F.x0, y, mix(img.get(F.x0, y), H('#a88c80'), 0.35));
  }
  // chips and cracks in the concrete
  const crack = (x: number, y: number, n: number, s: number) => { let px = x, py = y; for (let i = 0; i < n; i++) { img.set(px, py, H('#0c0a0b')); img.set(px + 1, py, mix(img.get(px + 1, py), H('#9a7c68'), 0.25)); px += hash(i, s, 1) < 0.5 ? 1 : hash(i, s, 2) < 0.5 ? -1 : 0; py += 1; } };
  crack(256, 60, 50, 1); crack(940, 40, 120, 2); crack(120, 300, 50, 3); crack(560, 300, 30, 4);
  for (let i = 0; i < 40; i++) { const x = hash(i, 1, 77) * HW, y = 40 + hash(i, 2, 77) * 300; if (inR(outer, x, y)) continue; img.set(x, y, H('#0e0b0c')); img.set(x + 1, y, H('#0e0b0c')); img.set(x, y - 1, H('#7a6253')); }
}

// ---------------------------------------------------------------- lamp, calendar, rifle
function lamp(img: Img, t: number) {
  const sway = Math.sin(t * 0.9) * 1.2;
  const fl = 1 + (hash(Math.floor(t * 12), 0, 5) - 0.5) * 0.06;
  img.glow(LAMP.x + sway, LAMP.y, 300 * fl, WARM, 0.16, 6);
  img.glow(LAMP.x + sway, LAMP.y, 90, WARM2, 0.25, 4);
  for (let y = 0; y < LAMP.y - 12; y++) img.set(LAMP.x + sway * (y / LAMP.y), y, H('#141010'));
  const x = Math.round(LAMP.x + sway), y = LAMP.y;
  const sock = new M().rect(x - 5, y - 13, 10, 7); sh(img, sock, BAKE, { round: 3, spec: H('#9a6a48') });
  const bulb = new M().ell(x, y, 7, 8); sh(img, bulb, P(['#c27a30', '#f2b456', '#ffe2a0', '#fff6dc', '#ffffff']), { light: [0, 0, 1], round: 6, flat: 0.6, outline: H('#a0662a') });
  // the wire guard
  for (const dx of [-8, -3, 3, 8]) for (let j = -6; j <= 9; j++) { const w = Math.sqrt(Math.max(0, 1 - ((j - 1) / 9) ** 2)); img.set(x + dx * w, y + j, H('#2a2420')); }
  for (let i = -8; i <= 8; i++) { img.set(x + i, y + 2, H('#2a2420')); img.set(x + i * 0.8, y + 9, H('#2a2420')); }
}
function calendar(img: Img) {
  const x = 26, y = 58, w = 76, h = 98;
  // shadow, paper, a printed picture (a coast with a lighthouse) and the month grid
  for (let j = 2; j < h + 2; j++) for (let i = 2; i < w + 2; i++) img.blend(x + i, y + j, INK, 0.45);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) img.set(x + i, y + j, mix(pick(PAPER, 0.75 + (noise(i / 6, j / 6, 3) - 0.5) * 0.25 - j / h * 0.2, x + i, y + j), WARM, lampAt(x + i, y + j) * 0.25));
  for (let j = 0; j < 30; j++) for (let i = 0; i < w - 8; i++) {
    const px = x + 4 + i, py = y + 5 + j;
    let c = j < 16 ? mix(H('#8fa6b0'), H('#d9c7a0'), j / 16) : j < 22 ? H('#4f6f7a') : H('#7a6a4c');
    if (j >= 22 && i > 34 && i < 60 && j < 22 + (i - 34) * 0.4) c = H('#5e5038');
    if (i >= 12 && i <= 15 && j >= 6 && j < 22) c = j < 8 ? H('#c8402c') : (j % 4 < 2 ? H('#efe8dc') : H('#c8402c'));
    img.set(px, py, mix(c, PAPER[4], 0.15));
  }
  img.rect(x + 4, y + 35, w - 8, 1, PAPER[1]);
  text3(img, 'JUNI 1944', x + 20, y + 39, H('#3a2016'));
  const hd = ['M', 'D', 'M', 'D', 'F', 'S', 'S'];
  hd.forEach((d, i) => text3(img, d, x + 8 + i * 9 + 2, y + 48, i === 6 ? H('#a02a20') : H('#5a4232')));
  // June 1944 began on a Thursday
  for (let d = 1; d <= 30; d++) {
    const cell = d + 2, cx = x + 6 + (cell % 7) * 9, cy = y + 56 + Math.floor(cell / 7) * 8;
    const s = String(d);
    text3(img, s, cx + (s.length === 1 ? 3 : 0), cy, cell % 7 === 6 ? H('#a02a20') : H('#3a2a20'), 0);
    // the days already gone are struck through in pencil
    if (d <= 5) { img.line(cx - 1, cy + 5, cx + 7, cy - 1, H('#4a4a52')); }
  }
  // a drawing pin
  const pin = new M().ell(x + w / 2, y + 2, 3, 3); sh(img, pin, P(['#4a0e0e', '#8a1a16', '#c83226', '#f06a50']), { spec: H('#ffd0c0'), round: 3 });
}
function poster(img: Img) {
  // a ship-recognition chart for the lookouts: Allied warship and landing-ship silhouettes, with their classes
  const x = 22, y = 176, w = 100, h = 126;
  for (let j = 3; j < h + 3; j++) for (let i = 3; i < w + 3; i++) img.blend(x + i, y + j, INK, 0.45);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const px = x + i, py = y + j;
    img.set(px, py, mix(pick(PAPER, 0.72 + (noise(i / 7, j / 7, 5) - 0.5) * 0.22 - j / h * 0.12, px, py, 0.4), WARM, lampAt(px, py) * 0.2));
  }
  img.rect(x + 4, y + 4, w - 8, 9, H('#7a2a20'));
  text3(img, 'FEINDSCHIFFE', x + w / 2 - text3W('FEINDSCHIFFE') / 2, y + 6, H('#f2e6cb'));
  const rows: [string, string, number][] = [['bb', 'SCHLACHTSCHIFF', 40], ['cr', 'KREUZER', 36], ['dd', 'ZERSTOERER', 30], ['lst', 'LANDUNGSSCHIFF', 30]];
  rows.forEach(([k, label, L], r) => {
    const wl = y + 34 + r * 26;
    ship(img, k, x + 50 - L / 2, wl, L, H('#2a2026'), H('#2a2026'), false, 0, -1);
    img.hline(x + 8, x + w - 9, wl + 1, PAPER[2]);
    text3(img, label, x + w / 2 - text3W(label) / 2, wl + 4, H('#3a2a22'));
  });
  const pin = new M().ell(x + w / 2, y + 2, 3, 3); sh(img, pin, P(['#4a0e0e', '#8a1a16', '#c83226', '#f06a50']), { spec: H('#ffd0c0'), round: 3 });
}
function crates(img: Img) {
  // two ammunition crates stacked against the wall, rope handles, stencilled
  for (const [cx, cy, w, h, s] of [[8, 540, 140, 54, 'PATR. S.S.'], [20, 486, 116, 44, '7.9 MM']] as [number, number, number, number, string][]) {
    for (let i = 0; i < w + 12; i++) img.blend(cx + i, cy - 1, INK, 0.4);
    const m = new M().rect(cx, cy - h, w, h);
    sh(img, m, WOOD, { light: [-0.3, -0.7, 0.4], round: 5, tint: (x, y, c) => mix(c, WARM, lampAt(x, y) * 0.15),
      tex: (x, y) => Math.sin(y * 0.8 + noise(x / 14, y / 3, cx) * 4) * 0.25 + ((y - (cy - h)) % 16 === 0 ? -0.8 : 0) });
    for (const ex of [cx + 6, cx + w - 10]) { const st = new M().rect(ex, cy - h, 4, h); sh(img, st, WOOD, { round: 2, tint: (x, y, c) => mix(c, INK, 0.25) }); }
    text3(img, s, cx + w / 2 - (s.length * 4) / 2, cy - h / 2 - 2, H('#d8c8a0'));
  }
}
function rifle(img: Img) {
  // a Kar 98k leaning in the corner of the embrasure
  const m = new M().poly([[924, 540], [944, 540], [941, 430], [933, 400], [930, 360], [926, 360], [924, 400], [921, 440]]);
  sh(img, m, WOOD, { light: [-0.6, -0.5, 0.5], round: 4, rim: { dir: [1, 0], c: DAWN, w: 2 } });
  const b = new M().rect(926, 250, 4, 112); sh(img, b, STEEL, { round: 2, spec: H('#9aa2aa') });
  const bolt = new M().rect(918, 424, 8, 3); bolt.ell(917, 425, 3, 3); sh(img, bolt, STEEL, { round: 2, spec: H('#c0c8d0') });
  img.line(932, 300, 940, 470, H('#1c140e')); // the sling
}

// ---------------------------------------------------------------- the MG 42 on the sill and its belt
function mg42(img: Img, t: number) {
  const ang = -0.26; // pointing up and out through the slit
  const ca = Math.cos(ang), sa = Math.sin(ang);
  const bx = 466, by = 284; // the butt, resting on the lowest sill
  const at = (u: number, v: number): [number, number] => [bx + u * ca - v * sa, by + u * sa + v * ca];
  const poly = (pts: [number, number][]) => new M().poly(pts.map(([u, v]) => at(u, v)));
  // bipod legs splayed onto the sill
  for (const s of [-1, 1]) { const lg = new M().line(...at(142, 4), at(150, 4)[0] + s * 10, 270 + (s > 0 ? 2 : 0), 3); sh(img, lg, STEEL, { round: 1.5 }); }
  // stock, grip, receiver, barrel jacket with its oval cooling holes, muzzle
  const stock = poly([[0, -7], [10, -8], [40, -5], [44, 4], [36, 6], [4, 9], [0, 8]]); sh(img, stock, BAKE, { light: [-0.3, -0.9, 0.4], round: 5, spec: H('#9a6a48'), specAt: 0.95, rim: { dir: [0.6, -0.8], c: H('#c08a6e') } });
  const grip = poly([[50, 4], [58, 4], [55, 20], [48, 19]]); sh(img, grip, BAKE, { round: 3 });
  const rec = poly([[40, -8], [100, -8], [104, -4], [104, 5], [40, 6]]); sh(img, rec, STEEL, { light: [-0.3, -0.9, 0.4], round: 5, spec: H('#a6aeb6'), rim: { dir: [0.4, -0.9], c: H('#b6a4a0') } });
  const cover = poly([[52, -12], [98, -12], [100, -8], [50, -8]]); sh(img, cover, STEEL, { round: 2, spec: H('#a6aeb6') });
  const jacket = poly([[104, -6], [168, -5], [168, 4], [104, 4]]);
  sh(img, jacket, STEEL, { light: [-0.3, -0.9, 0.4], round: 4, spec: H('#a6aeb6') });
  for (let u = 110; u < 162; u += 9) { const [hx, hy] = at(u, -1); const hm = new M().ell(hx, hy, 3, 1.5); for (let yy = hm.y0; yy <= hm.y1; yy++) for (let xx = hm.x0; xx <= hm.x1; xx++) if (hm.has(xx, yy)) img.set(xx, yy, INK); }
  const muz = poly([[168, -4], [180, -4], [182, -2], [182, 2], [180, 3], [168, 3]]); sh(img, muz, STEEL, { round: 2, spec: H('#a6aeb6') });
  const fs = poly([[160, -12], [163, -12], [163, -5], [160, -5]]); sh(img, fs, STEEL, { round: 1 });
  // the belt: brass cartridges in steel links, sagging off the left of the feed tray and down the wall to its box
  const [fx, fy] = at(62, -2);
  const end: [number, number] = [404, 344];
  const n = 26;
  for (let i = n; i >= 0; i--) {
    const u = i / n;
    const px = fx + (end[0] - fx) * u, py = fy + (end[1] - fy) * u + Math.sin(u * Math.PI) * 26 + Math.sin(t * 1.3 + u * 4) * 0.4;
    const link = new M().rect(px - 4, py - 2, 8, 4); sh(img, link, STEEL, { round: 2 });
    const rnd = new M().poly([[px - 3, py - 1], [px + 3, py - 1], [px + 2, py + 11], [px - 2, py + 11]]);
    sh(img, rnd, BRASS, { light: [-0.5, -0.6, 0.5], round: 3, spec: H('#fff2c0'), specAt: 0.9, outline: H('#2a1a08') });
    img.set(px, py + 11, H('#6a4a22'));
  }
}

// ---------------------------------------------------------------- the table and the things on it
const TOP = { y0: 346, y1: 420, x0: 330 };
function table(img: Img) {
  for (let y = TOP.y0; y < TOP.y1 + 12; y++) for (let x = TOP.x0; x < HW; x++) {
    const front = y >= TOP.y1;
    const pw = 9 + (y - TOP.y0) * 0.12, yy0 = y - TOP.y0;
    const plank = Math.floor(Math.log(1 + yy0 * 0.012) / Math.log(1 + 0.012 * 13) );
    const seam = !front && Math.floor(Math.log(1 + (yy0 + 1) * 0.012) / Math.log(1 + 0.012 * 13)) !== plank;
    void pw;
    const grain = Math.sin(x * 0.05 + plank * 3 + noise(x / 30, y / 2, plank) * 5) * 0.08 + (noise(x / 4, y, plank + 3) - 0.5) * 0.12;
    const knot = Math.hypot((x - (500 + plank * 137) % 600 - 340) / 3, y - (TOP.y0 + plank * 13 + 6)) < 2.5 ? -0.25 : 0;
    let l = (front ? 0.32 : 0.45 + (y - TOP.y0) / (TOP.y1 - TOP.y0) * 0.18) + grain + knot + lampAt(x, y) * 0.3 + dawnAt(x, y) * 0.1;
    if (seam) l = 0.08;
    if (front && y === TOP.y1) l = 0.85;
    img.set(x, y, mix(pick(WOOD, l, x, y, 0.4), WARM, lampAt(x, y) * 0.12));
  }
  // the darkness under the table, and the floor
  for (let y = TOP.y1 + 12; y < HH; y++) for (let x = TOP.x0; x < HW; x++) {
    const floor = y > 506;
    const l = floor ? 0.16 + (y - 506) / 34 * 0.2 + lampAt(x, y) * 0.2 : 0.05 + clamp01((y - 432) / 80) * 0.12;
    img.set(x, y, floor ? concreteAt(img, x, y, l, 0.2, 31) : pick(CONC, l + (noise(x / 20, y / 20, 8) - 0.5) * 0.08, x, y));
  }
  // table legs
  for (const lx of [348, 930]) { const lg = new M().rect(lx, TOP.y1 + 12, 12, HH - TOP.y1); sh(img, lg, WOOD, { light: [-0.6, -0.3, 0.4], round: 4 }); }
}
function junction(img: Img, x: number, y: number) {
  const m = new M().rect(x, y, 22, 16); sh(img, m, BAKE, { light: [-0.5, -0.6, 0.4], round: 4, spec: H('#9a6a48') });
  for (const sx of [x + 4, x + 17]) img.set(sx, y + 4, H('#c0b090'));
  img.hline(x + 22, 944, y + 8, H('#100c0a')); img.vline(944, 30, y + 8, H('#100c0a')); for (let k = 560; k < 944; k += 60) img.rect(k, y + 6, 2, 5, STEEL[5]);
}
function phone(img: Img, x: number, y: number) {
  // a Feldfernsprecher 33: a brown Bakelite case, the handset in its cradle on top, a crank on the side
  for (let i = 0; i < 64; i++) img.blend(x + 6 + i, y + 1, INK, 0.5);
  const box = new M().poly([[x, y - 28], [x + 62, y - 28], [x + 66, y - 24], [x + 66, y], [x, y]]);
  sh(img, box, BAKE, { light: [-0.6, -0.7, 0.4], round: 7, spec: H('#a87452'), specAt: 0.92, rim: { dir: [1, -0.2], c: H('#a86e56') } });
  img.hline(x + 2, x + 63, y - 10, H('#0c0705'));
  for (const bx of [x + 6, x + 58]) { const s = new M().ell(bx, y - 5, 2, 2); sh(img, s, STEEL, { spec: H('#c0c8d0'), round: 2 }); }
  // the lid catch and a terminal plate
  const pl = new M().rect(x + 24, y - 22, 18, 8); sh(img, pl, BRASS, { round: 2, spec: H('#fff0b0') });
  // handset: earpiece, grip, mouthpiece
  const hs = new M().line(x + 10, y - 34, x + 54, y - 34, 6); hs.ell(x + 9, y - 32, 7, 6); hs.ell(x + 55, y - 32, 7, 6);
  sh(img, hs, P(['#070707', '#101010', '#1a1a1c', '#26262a', '#36363c', '#4a4a52']), { light: [-0.5, -0.8, 0.4], round: 4, spec: H('#9a9aa6'), specAt: 0.9 });
  for (const cx of [x + 9, x + 55]) { img.set(cx - 2, y - 32, INK); img.set(cx + 2, y - 32, INK); img.set(cx, y - 31, INK); }
  // crank
  img.line(x + 66, y - 16, x + 74, y - 12, H('#2a2c30')); const kn = new M().ell(x + 75, y - 11, 3, 3); sh(img, kn, BAKE, { round: 2 });
  // its cable to the wall
  for (let i = 0; i <= 40; i++) { const u = i / 40; img.set(x + (-14 + 0) * (1 - u) + (541 - x) * u, (y - 14) * (1 - u) + 328 * u + Math.sin(u * Math.PI) * 10, H('#100c0a')); }
  img.line(x - 1, y - 14, x - 14, y - 14, H('#100c0a'));
}
function logbook(img: Img, x: number, y: number) {
  // an open log book with ruled pages, a few lines of pencil, and a pencil across it
  for (let i = 0; i < 74; i++) img.blend(x + 3 + i, y + 1, INK, 0.5);
  const cov = new M().poly([[x - 2, y - 22], [x + 76, y - 22], [x + 78, y + 1], [x - 4, y + 1]]); sh(img, cov, P(['#1a0e0c', '#2c1612', '#3e201a', '#522c22']), { round: 2 });
  for (const [px, s] of [[x, -1], [x + 38, 1]] as [number, number][]) {
    for (let j = 0; j < 20; j++) for (let i = 0; i < 36; i++) {
      const xx = px + i, yy = y - 21 + j;
      const curl = s < 0 ? (i < 3 ? -0.15 : 0) : (i > 32 ? -0.15 : 0);
      let c = pick(PAPER, 0.8 + curl - (s < 0 ? (35 - i) : i) / 200, xx, yy, 0.4);
      if (j % 4 === 3) c = mix(c, H('#7f8ea8'), 0.35);
      img.set(xx, yy, mix(c, WARM, lampAt(xx, yy) * 0.2));
    }
    for (let r = 0; r < 4; r++) for (let i = 3; i < 30 - r * 4 - (px > x ? 12 : 0); i++) if (hash(i >> 1, r, px) < 0.7) img.set(px + i, y - 18 + r * 4, H('#4a4048'));
  }
  img.vline(x + 37, y - 21, y - 1, H('#5a4a3a'));
  const pen = new M().line(x + 46, y - 4, x + 84, y - 14, 3); sh(img, pen, P(['#3a2a08', '#8a6a10', '#d8aa28', '#f2cc50']), { round: 1.5 });
  img.set(x + 85, y - 14, H('#2a2a2a')); img.set(x + 86, y - 15, H('#2a2a2a'));
}
function mug(img: Img, x: number, y: number, t: number) {
  for (let i = 0; i < 20; i++) img.blend(x - 8 + i, y + 1, INK, 0.5);
  const m = new M().rect(x - 9, y - 20, 18, 20); sh(img, m, P(['#1f2620', '#2c372d', '#3c4b3c', '#506350', '#6c8266', '#90a888']), { light: [-0.8, -0.4, 0.5], round: 7, spec: H('#cad8c0'), rim: { dir: [1, 0], c: H('#b89880') } });
  const rimM = new M().ell(x, y - 20, 9, 2.5); sh(img, rimM, P(['#2a1a10', '#4a2e18']), { round: 2, outline: H('#c8d0c0') });
  const hd = new M(); for (let a = -1.4; a <= 1.4; a += 0.1) hd.ell(x + 9 + Math.cos(a) * 6, y - 11 + Math.sin(a) * 6, 1.3, 1.3);
  sh(img, hd, P(['#1f2620', '#3c4b3c', '#6c8266']), { round: 1 });
  for (let k = 0; k < 3; k++) for (let j = 0; j < 30; j++) {
    const a = (t * 0.35 + k / 3) % 1;
    const yy = y - 22 - j - a * 12, xx = x - 3 + k * 3 + Math.sin(j * 0.22 + t * 1.6 + k * 2) * (1.5 + j / 10);
    if (bayer(Math.round(xx), Math.round(yy)) < 0.3 + j / 50 + a * 0.3) continue;
    img.blend(xx, yy, H('#d8cfc4'), 0.55 - j / 60);
  }
}
function ashtray(img: Img, x: number, y: number, t: number) {
  const m = new M().ell(x, y - 3, 14, 5); sh(img, m, STEEL, { light: [-0.5, -0.8, 0.4], round: 3, spec: H('#b0b8c0') });
  const inner = new M().ell(x, y - 4, 10, 3); sh(img, inner, P(['#2a2828', '#3a3636', '#585250']), { round: 2, outline: null });
  const cig = new M().line(x - 2, y - 5, x + 16, y - 9, 2.4); sh(img, cig, P(['#a8a090', '#d8d0c0', '#f4eee0']), { round: 1 });
  img.set(x + 16, y - 9, H('#ff6a20')); img.set(x + 17, y - 9, H('#3a3a3a'));
  for (let j = 0; j < 46; j++) {
    const xx = x + 17 + Math.sin(j * 0.18 + t * 1.2) * (j / 8) + j * 0.15, yy = y - 11 - j;
    if (bayer(Math.round(xx), Math.round(yy)) < j / 60) continue;
    img.blend(xx, yy, H('#b8b4c0'), 0.6 - j / 90);
  }
}
function binoCase(img: Img, x: number, y: number) {
  const m = new M().poly([[x, y - 24], [x + 30, y - 24], [x + 32, y], [x - 2, y]]); sh(img, m, LEATHER, { light: [-0.6, -0.6, 0.4], round: 6, spec: H('#6a5640') });
  const lid = new M().poly([[x - 1, y - 30], [x + 31, y - 30], [x + 34, y - 24], [x - 4, y - 24]]); sh(img, lid, LEATHER, { round: 3, spec: H('#6a5640') });
  for (let i = 0; i <= 30; i++) { const a = i / 30 * Math.PI; img.set(x + 15 - Math.cos(a) * 26, y - 1 + Math.sin(a) * 4, H('#1a140e')); img.set(x + 15 - Math.cos(a) * 26, y + Math.sin(a) * 4, H('#2c231a')); }
  img.rect(x + 13, y - 22, 4, 3, H('#8a8070'));
}
function messtin(img: Img, x: number, y: number) {
  // the field-grey mess tin, lid off, with a heel of bread
  for (let i = 0; i < 46; i++) img.blend(x - 4 + i, y + 1, INK, 0.5);
  const m = new M().poly([[x, y - 18], [x + 38, y - 18], [x + 40, y - 6], [x + 34, y], [x + 4, y], [x - 2, y - 6]]); sh(img, m, OLIVE, { light: [-0.6, -0.6, 0.4], round: 7, spec: H('#a0a888') });
  const ins = new M().ell(x + 19, y - 18, 19, 4); sh(img, ins, P(['#0e0f0a', '#1a1c14', '#2c2e22']), { round: 2, outline: OLIVE[6] });
  const br = new M().ell(x + 16, y - 21, 9, 5); sh(img, br, P(['#3a1e0c', '#6a3a18', '#9a5a28', '#c28648', '#e0b078']), { light: [-0.5, -0.8, 0.4], round: 4, tex: (xx, yy) => (hash(xx, yy, 5) - 0.5) * 0.8 });
  const hd = new M().rect(x + 40, y - 14, 10, 3); sh(img, hd, STEEL, { round: 1 });
}

function sectorMap(img: Img, x: number, y: number) {
  // his sector sketch: a sheet with the coastline, the strongpoints and the field of fire in grease pencil
  const pts: [number, number][] = [[x, y - 34], [x + 118, y - 38], [x + 126, y + 2], [x - 6, y + 6]];
  for (let i = 0; i < 120; i++) img.blend(x + i, y + 7, INK, 0.45);
  const m = new M().poly(pts);
  for (let yy = m.y0; yy <= m.y1; yy++) for (let xx = m.x0; xx <= m.x1; xx++) {
    if (!m.has(xx, yy)) continue;
    const fold = Math.abs(xx - (x + 60 + (yy - y) * 0.1)) < 1 ? -0.15 : 0;
    img.set(xx, yy, mix(pick(PAPER, 0.7 + fold + (noise(xx / 7, yy / 5, 4) - 0.5) * 0.2, xx, yy, 0.4), WARM, lampAt(xx, yy) * 0.15));
  }
  // coast line, a hatched sea, the strongpoint (a circle and cross) and the fan of its field of fire in red
  for (let i = 0; i < 116; i++) { const cx = x + 4 + i, cy = y - 14 + Math.sin(i * 0.09) * 3 + Math.sin(i * 0.31) * 1.2 - i * 0.02; img.set(cx, cy, H('#3a3a48')); if (i % 3 === 0) for (let k = 3; k < 14; k += 4) img.set(cx + 1, cy - k, H('#7a8aa8')); }
  for (let a = -0.9; a <= 0.9; a += 0.04) { img.set(x + 58 + Math.sin(a) * 26, y - 6 - Math.cos(a) * 20, H('#b0302a')); }
  img.line(x + 58, y - 6, x + 58 + Math.sin(-0.9) * 26, y - 6 - Math.cos(-0.9) * 20, H('#b0302a')); img.line(x + 58, y - 6, x + 58 + Math.sin(0.9) * 26, y - 6 - Math.cos(0.9) * 20, H('#b0302a'));
  const so = new M().ell(x + 58, y - 5, 3, 3); for (let yy = so.y0; yy <= so.y1; yy++) for (let xx = so.x0; xx <= so.x1; xx++) if (so.has(xx, yy) && !so.has(xx, yy - 1) || so.has(xx, yy) && !so.has(xx, yy + 1) || so.has(xx, yy) && !so.has(xx - 1, yy) || so.has(xx, yy) && !so.has(xx + 1, yy)) img.set(xx, yy, H('#2a2a34'));
  text3(img, 'WN62', x + 8, y - 4, H('#3a3a48'));
  for (const [px, py] of [[x + 20, y - 2], [x + 92, y - 8]]) { img.line(px - 2, py - 2, px + 2, py + 2, H('#2a2a34')); img.line(px - 2, py + 2, px + 2, py - 2, H('#2a2a34')); }
  // a grease pencil lying on it
  const pen = new M().line(x + 86, y + 2, x + 116, y - 6, 3.5); sh(img, pen, P(['#3a0c0a', '#7a1a14', '#b8302a', '#e05a44']), { round: 1.5, spec: H('#ff9a80') });
}
function stickGrenade(img: Img, x: number, y: number) {
  // a Model 24 stick grenade lying on the planks
  for (let i = 0; i < 70; i++) img.blend(x + i, y + 4, INK, 0.4);
  const st = new M().line(x + 24, y - 2, x + 76, y - 6, 7); sh(img, st, WOOD, { light: [-0.4, -0.8, 0.4], round: 3, spec: H('#d8a070'), specAt: 0.93 });
  const cap = new M().rect(x + 74, y - 9, 5, 7); sh(img, cap, STEEL, { round: 2, spec: H('#b0b8c0') });
  const hd = new M().poly([[x, y - 10], [x + 26, y - 10], [x + 26, y + 4], [x, y + 4]]); sh(img, hd, OLIVE, { light: [-0.4, -0.8, 0.4], round: 7, spec: H('#b8c098'), specAt: 0.93 });
  img.vline(x + 25, y - 9, y + 3, INK);
}
function torch(img: Img, x: number, y: number) {
  // a flat army torch with its coloured filter slides
  for (let i = 0; i < 30; i++) img.blend(x + i, y + 2, INK, 0.45);
  const m = new M().rect(x, y - 30, 28, 30); sh(img, m, P(['#0c0f0a', '#161b12', '#20271a', '#2c3424', '#3a4430', '#4c583e']), { light: [-0.6, -0.6, 0.4], round: 6, spec: H('#8a9878') });
  const lens = new M().ell(x + 14, y - 16, 8, 8); sh(img, lens, P(['#4a4a3a', '#8a8a6a', '#c8c8a0', '#f0f0d0']), { light: [-0.5, -0.6, 0.6], round: 5, spec: H('#ffffff'), outline: STEEL[1] });
  for (const [cx, c] of [[x + 4, '#b02a20'], [x + 24, '#2a7a3a']] as [number, string][]) img.rect(cx - 2, y - 31, 4, 3, H(c));
}

// ---------------------------------------------------------------- under the table
function grenadeCrate(img: Img, x: number, y: number) {
  // the lid, propped against the wall behind
  const lidM = new M().poly([[x + 6, y - 44], [x + 116, y - 44], [x + 112, y - 74], [x + 10, y - 74]]); sh(img, lidM, WOOD, { round: 3, tint: (xx, yy, c) => mix(c, INK, 0.5) });
  const box = new M().rect(x, y - 44, 120, 44); sh(img, box, WOOD, { light: [-0.5, -0.6, 0.4], round: 4, tex: (xx, yy) => Math.sin(yy * 0.9 + noise(xx / 12, yy / 3) * 3) * 0.3, tint: (xx, yy, c) => mix(c, INK, 0.35) });
  img.hline(x + 1, x + 118, y - 22, INK);
  text3(img, '24 STIELHGR.', x + 14, y - 16, H('#8a7650'));
  // the stick grenades in their rack, heads toward us
  for (let i = 0; i < 6; i++) {
    const gx = x + 12 + i * 18, gy = y - 46;
    const hd = new M().rect(gx - 7, gy - 8, 14, 10); hd.ell(gx, gy - 8, 7, 2.5); sh(img, hd, OLIVE, { light: [-0.5, -0.7, 0.4], round: 5, spec: H('#8a9270'), tint: (xx, yy, c) => mix(c, INK, 0.25) });
    img.rect(gx - 1, gy - 11, 3, 2, STEEL[5]);
  }
}
function ammoCan(img: Img, x: number, y: number, w: number, h: number) {
  const m = new M().rect(x, y - h, w, h); sh(img, m, OLIVE, { light: [-0.6, -0.5, 0.4], round: 4, tint: (xx, yy, c) => mix(c, INK, 0.3) });
  img.hline(x + 1, x + w - 2, y - h + 6, INK);
  const hd = new M().rect(x + w / 2 - 8, y - h - 3, 16, 4); sh(img, hd, STEEL, { round: 1 });
  for (let i = 0; i < w - 14; i++) if (hash(i, 7, x) < 0.7) img.set(x + 7 + i, y - h / 2, H('#7a7450'));
}
function jerrycan(img: Img, x: number, y: number) {
  // a Wehrmacht fuel can: pressed X on the side, three handles on top
  const m = new M().poly([[x, y - 66], [x + 46, y - 66], [x + 48, y - 62], [x + 48, y], [x - 2, y], [x - 2, y - 62]]);
  sh(img, m, OLIVE, { light: [-0.6, -0.5, 0.4], round: 6, spec: H('#7a8460'), tint: (xx, yy, c) => mix(c, INK, 0.2),
    tex: (xx, yy) => { const u = (xx - x) / 46, v = (y - yy) / 66; const d = Math.min(Math.abs(u - v), Math.abs(u - (1 - v))); return d < 0.05 && u > 0.06 && u < 0.94 && v > 0.06 && v < 0.94 ? 0.6 : d < 0.09 && u > 0.06 && u < 0.94 && v > 0.06 && v < 0.94 ? -0.4 : 0; } });
  for (let i = 0; i < 3; i++) { const hd = new M().rect(x + 6 + i * 13, y - 74, 8, 8); hd.cut(new M().rect(x + 8 + i * 13, y - 72, 4, 6)); sh(img, hd, OLIVE, { round: 2, tint: (xx, yy, c) => mix(c, INK, 0.2) }); }
  const cap = new M().rect(x + 38, y - 72, 8, 6); sh(img, cap, STEEL, { round: 2 });
}
function cableDrum(img: Img, x: number, y: number) {
  const d = new M().ell(x, y - 30, 30, 30); sh(img, d, STEEL, { light: [-0.5, -0.6, 0.4], round: 8, tint: (xx, yy, c) => mix(c, INK, 0.25) });
  const w = new M().ell(x, y - 30, 22, 22); sh(img, w, P(['#0c0a08', '#18120c', '#261c12', '#342818']), { round: 6, tex: (xx, yy) => (Math.sin(Math.hypot(xx - x, yy - y + 30) * 2.2) > 0.3 ? 0.4 : -0.2) });
  const hb = new M().ell(x, y - 30, 6, 6); sh(img, hb, STEEL, { round: 3, spec: H('#8a9098') });
}

// ---------------------------------------------------------------- the lookout, side on, binoculars up
// Drawn in profile facing the slit: helmet, face under the brim, collar, tunic, Y-straps, belt and pouches, spade and
// gas-mask tin at the back; elbows forward and forearms up to the binoculars, the near hand round the barrel.
function lookout(img: Img, t: number) {
  const b = Math.sin(t * 1.25) * 0.7; // breathing: the shoulders and everything above rise a little
  const up = (pts: Pt[], k = 1): Pt[] => pts.map(([x, y]) => [x, y + (y < 400 ? b * k : 0)]);
  const poly = (pts: Pt[], k = 1) => new M().poly(spline(up(pts, k), 5));
  const lt: [number, number, number] = [-0.25, -0.85, 0.45];
  const rim = { dir: [1, -0.1] as [number, number], c: DAWN, w: 2.2, at: 0.4 };
  const rimHi = { ...rim, c: DAWN2, w: 2.6 };
  const warm = (x: number, y: number, c: C) => mix(c, WARM, lampAt(x, y) * 0.22);
  const dark = (k: number) => (x: number, y: number, c: C) => mix(warm(x, y, c), INK, k);
  const weave = (x: number, y: number) => ((x * 3 + y * 5) % 7 === 0 ? 0.12 : 0) + (fbm(x / 30, y / 30, 6, 2) - 0.5) * 0.35;
  // a crease: a dark line with a lit lip above it
  const creases = (list: [number, number, number, number][]) => (x: number, y: number) => {
    let v = 0;
    for (const [x0, y0, x1, y1] of list) {
      const dx = x1 - x0, dy = y1 - y0, u = clamp01(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy));
      const d = Math.hypot(x - (x0 + dx * u), y - (y0 + dy * u)), tp = Math.sin(u * Math.PI);
      if (d < 1.1 * tp) v = Math.min(v, -1);
      else if (d < 2.6 * tp && y < y0 + dy * u) v = Math.max(v, 0.5);
    }
    return v;
  };

  // far arm (his right), mostly behind: elbow and forearm show beyond the near arm
  const fa = new M(); tube(fa, 250, 262 + b, 16, 330, 300 + b, 12); fa.ell(330, 300 + b, 13, 13); tube(fa, 331, 298 + b, 13, 316, 218 + b, 10);
  sh(img, fa, TUNIC, { light: lt, round: 10, flat: 0.15, tint: dark(0.35), rim, tex: weave });
  const fh = new M().ell(316, 206 + b, 8, 7); sh(img, fh, SKIN, { light: [0.5, -0.6, 0.4], round: 4, tint: dark(0.2), rim: rimHi });

  // the gas-mask tin hanging behind his hips, ribbed, on its strap
  const can = new M().poly([[170, 418], [198, 418], [198, 494], [196, 498], [172, 498], [170, 494]]);
  sh(img, can, OLIVE, { light: [-0.6, -0.5, 0.5], round: 12, spec: H('#a8b088'), specAt: 0.95, tint: warm, rim,
    tex: (x, y) => { const v = (y - 418) % 12; return v < 1.5 ? -0.8 : v < 2.5 ? 0.35 : 0; } });
  const cl = new M().ell(184, 418, 15, 5); sh(img, cl, OLIVE, { light: lt, round: 4, spec: H('#b8c098'), tint: warm, rim });
  const clasp = new M().rect(194, 414, 5, 9); sh(img, clasp, STEEL, { round: 2, spec: H('#a0a8b0') });
  img.line(186, 414, 214, 322, LEATHER[2]); img.line(187, 414, 215, 322, LEATHER[1]);

  // trousers, below the tunic skirt
  const legs = new M().poly([[194, 452], [284, 452], [288, 540], [196, 540]]);
  sh(img, legs, TUNIC, { light: lt, round: 14, flat: 0.15, tint: dark(0.25), rim, tex: (x, y) => weave(x, y) + creases([[240, 470, 238, 540], [210, 480, 222, 520]])(x, y) });

  // the tunic: back curve on the left, chest on the right, skirt flaring below the belt
  const torso = poly([[200, 248], [188, 262], [180, 286], [177, 314], [181, 350], [189, 380], [193, 398], [188, 424], [184, 448], [184, 468],
    [286, 468], [284, 446], [280, 420], [276, 402], [278, 380], [283, 348], [283, 312], [279, 284], [270, 262], [258, 250], [230, 244]]);
  sh(img, torso, TUNIC, { light: lt, round: 26, flat: 0.12, tint: warm, rim,
    tex: (x, y) => weave(x, y) + 0.5 - (y - 250) / 160 + creases([[196, 300, 214, 330], [190, 352, 212, 372], [200, 424, 214, 456], [262, 420, 256, 452], [266, 300, 252, 330]])(x, y) });
  // back seam and the pleat of the skirt
  for (let y = 262 + b; y < 398; y++) img.set(206 + (y - 262) * -0.05, y, mix(img.get(206, y), INK, 0.35));
  // straps: front over the chest to the pouches, back down to the belt
  const fs = new M(); tube(fs, 238, 250 + b, 3.5, 266, 394, 3.5); sh(img, fs, LEATHER, { light: lt, round: 2, spec: H('#6a5640'), specAt: 0.9, rim });
  const bs = new M(); tube(bs, 226, 252 + b, 3.5, 198, 340, 3.5); tube(bs, 198, 340, 3.5, 199, 398, 3.5); sh(img, bs, LEATHER, { light: lt, round: 2, spec: H('#6a5640'), specAt: 0.9 });
  const ring = new M().ell(198, 338, 4.5, 4.5); ring.cut(new M().ell(198, 338, 2, 2)); sh(img, ring, STEEL, { round: 2, spec: H('#c0c8d0') });
  // belt, buckle edge, the three-cell pouches at the front, the spade and bayonet on the hip
  const belt = new M().poly([[192, 396], [280, 399], [280, 411], [192, 408]]); sh(img, belt, LEATHER, { light: lt, round: 3, spec: H('#6a5640'), specAt: 0.88, rim });
  const buckle = new M().rect(278, 398, 5, 14); sh(img, buckle, STEEL, { round: 2, spec: H('#c8d0d8'), rim: rimHi });
  const pouch = poly([[252, 392], [270, 390], [280, 394], [282, 424], [256, 428], [250, 424]]);
  sh(img, pouch, LEATHER, { light: lt, round: 6, spec: H('#6a5640'), specAt: 0.9, rim, tint: warm });
  img.line(252, 404, 281, 403, LEATHER[0]); img.rect(264, 406, 3, 4, STEEL[6]);
  const scab = new M(); tube(scab, 220, 412, 3, 212, 500, 2.5); sh(img, scab, STEEL, { light: lt, round: 2, spec: H('#9aa2aa') });
  const spade = poly([[206, 410], [234, 410], [236, 430], [230, 486], [204, 484], [202, 430]]);
  sh(img, spade, LEATHER, { light: lt, round: 8, spec: H('#5a4630'), specAt: 0.94, tint: warm });
  img.line(204, 448, 234, 450, LEATHER[0]); img.line(204, 449, 234, 451, LEATHER[4]);
  const sh2 = new M().rect(214, 398, 8, 14); sh(img, sh2, WOOD, { round: 2, tint: warm });

  // neck, ear, the face in profile under the brim; hair cropped short at the back
  const neck = poly([[208, 202], [236, 206], [250, 232], [262, 244], [262, 256], [206, 256], [204, 230]]);
  sh(img, neck, SKIN, { light: [0.4, -0.5, 0.5], round: 10, flat: 0.15, rim, tint: dark(0.3) });
  const face = poly([[232, 190], [272, 188], [282, 193], [287, 203], [292, 211], [288, 215], [289, 219], [286, 223], [288, 229], [283, 237], [272, 242], [256, 241], [244, 236], [236, 226], [230, 210]]);
  sh(img, face, SKIN, { light: [0.6, -0.3, 0.5], round: 9, flat: 0.15, rim: rimHi, tint: (x, y, c) => mix(c, H('#1a0e0a'), clamp01((214 - y) / 16) * 0.55),
    tex: (x, y) => (hash(x, y, 8) - 0.5) * 0.12 });
  // nostril, the line of the lips, the jaw shadow
  img.set(286, 214 + b, SKIN[1]); img.set(285, 214 + b, SKIN[2]);
  img.hline(281, 286, 223 + b, SKIN[1]);
  for (let x = 246; x < 272; x++) img.set(x, 238 + b + (x - 246) * 0.12, mix(img.get(x, 238 + b), SKIN[1], 0.6));
  const hair = poly([[206, 204], [228, 203], [226, 214], [210, 218]]);
  sh(img, hair, HAIR, { light: lt, round: 3, outline: null, tex: (x, y) => ((x + y) % 3 === 0 ? 0.4 : 0) });
  const ear = new M().ell(231, 212 + b, 6.5, 10); sh(img, ear, SKIN, { light: [0.3, -0.5, 0.6], round: 4, rim, tint: dark(0.15) });
  for (let j = -6; j <= 6; j++) img.set(230 + Math.round(Math.abs(j) * 0.25), 212 + b + j, SKIN[2]);
  img.set(232, 212 + b, SKIN[1]); img.set(232, 213 + b, SKIN[1]);
  // the stand collar, a shade darker, with its patch
  const col = poly([[202, 242], [220, 236], [258, 244], [268, 252], [264, 264], [206, 264], [198, 254]]);
  sh(img, col, P(['#0d120e', '#141c15', '#1c271d', '#253427', '#304332', '#3c523e']), { light: lt, round: 6, rim, tint: warm });
  const patch = new M().poly(up([[246, 250], [262, 252], [260, 258], [244, 256]])); sh(img, patch, P(['#3a3c34', '#6a6c60', '#a8aa98']), { round: 2, outline: H('#1a1c16') });
  // shoulder board on the near shoulder
  const sb = new M().poly(up([[214, 254], [246, 252], [248, 258], [214, 262]])); sh(img, sb, TUNIC, { light: lt, round: 3, outline: H('#5e6a52'), tint: warm });

  // the helmet: dome, the flare of the neck guard at the back, the brim over the eyes, ridge and vent
  const hm = poly([[284, 193], [280, 178], [273, 161], [261, 145], [243, 133], [221, 128], [199, 130], [181, 138], [169, 150], [163, 165], [161, 181],
    [158, 195], [152, 207], [156, 212], [172, 211], [192, 209], [212, 206], [232, 202], [252, 199], [270, 197], [281, 196]]);
  sh(img, hm, HELM, { light: [-0.2, -0.9, 0.4], round: 20, flat: 0.15, spec: H('#c8c2a8'), specAt: 0.95, rim: { ...rim, w: 2.6 }, tint: warm,
    tex: (x, y) => (fbm(x / 9, y / 9, 4, 2) - 0.5) * 0.35 });
  const ridge = spline([[161, 196], [184, 197], [212, 195], [242, 191], [266, 188], [279, 186]], 8, false);
  for (let i = 1; i < ridge.length; i++) { const [x0, y0] = ridge[i - 1], [x1, y1] = ridge[i]; img.line(x0, y0 + b - 1, x1, y1 + b - 1, mix(HELM[6], WARM, 0.15)); img.line(x0, y0 + b, x1, y1 + b, INK); }
  const vent = new M().ell(206, 178 + b, 3, 3); sh(img, vent, HELM, { round: 2, spec: H('#c0c0a8'), tint: warm });

  // binoculars: the far barrel just above and behind the near one; eyecups to the brow, objective lenses catching the dawn
  const binoBody = (dx: number, dy: number, dk: number) => {
    const y0 = 186 + dy + b;
    const body = new M().rect(276 + dx, y0 + 7, 14, 11).rect(290 + dx, y0, 28, 24).rect(318 + dx, y0 + 3, 18, 18);
    body.ell(290 + dx, y0 + 12, 2, 12); body.ell(318 + dx, y0 + 12, 2, 12);
    sh(img, body, P(['#060707', '#0e1011', '#16191b', '#202427', '#2c3135', '#3c4247']), { light: [0.2, -0.9, 0.4], round: 5, spec: H('#6a7078'), specAt: 0.94, rim: rimHi, tint: (x, y, c) => mix(c, INK, dk),
      tex: (x, y) => (x > 291 + dx && x < 317 + dx ? (hash(x, y, 31) - 0.5) * 0.45 : x >= 318 + dx && x < 321 + dx ? 0.5 : x < 281 + dx ? -0.3 : 0) });
    const lens = new M().ell(336 + dx, 198 + dy + b, 2.2, 7); sh(img, lens, P(['#3a4a5a', '#8aa0b0', '#e8c8a0', '#fff0d8']), { light: [1, -0.4, 0.3], round: 2, outline: null });
  };
  binoBody(-2, -6, 0.35);
  binoBody(0, 0, 0);
  // near arm (his left): deltoid, upper arm forward and down to the elbow, forearm up to the hand
  const na = new M(); na.ell(238, 272 + b, 21, 19); tube(na, 238, 276 + b, 18, 318, 322 + b, 13); na.ell(318, 320 + b, 14, 14); tube(na, 320, 318 + b, 15, 304, 230 + b, 10.5);
  sh(img, na, TUNIC, { light: lt, round: 13, flat: 0.12, tint: warm, rim,
    tex: (x, y) => weave(x, y) + 0.4 - (y - 230) / 140 + creases([[300, 300, 318, 314], [304, 310, 318, 322], [262, 282, 290, 304], [306, 262, 316, 290]])(x, y) });
  // sleeve seam at the shoulder and the cuff
  for (let a = 0.3; a < 2.6; a += 0.05) img.set(238 + Math.cos(a + 1.2) * 20, 272 + b + Math.sin(a + 1.2) * 18, mix(img.get(238 + Math.cos(a + 1.2) * 20, 272 + b + Math.sin(a + 1.2) * 18), INK, 0.4));
  const cuff = new M(); tube(cuff, 304, 236 + b, 11.5, 302, 226 + b, 11.5); sh(img, cuff, TUNIC, { light: lt, round: 5, rim, tint: warm });
  img.line(292, 238 + b, 315, 236 + b, INK);
  // the hand round the barrel: knuckles and fingers over the near side, thumb below
  const hand = poly([[292, 212], [300, 205], [312, 205], [318, 210], [316, 222], [306, 226], [294, 224]]);
  sh(img, hand, SKIN, { light: [0.5, -0.6, 0.45], round: 5, flat: 0.25, rim: rimHi, tint: (x, y, c) => mix(c, INK, 0.08) });
  for (const fy of [210, 214, 218]) img.line(300, fy + b, 315, fy + b - 1, SKIN[1]);
  img.line(296, 207 + b, 300, 206 + b, SKIN[5]);
}

// ---------------------------------------------------------------- the whole picture
export type LookoutOpts = { fleet?: number; fire?: boolean; noMan?: boolean };
export function lookoutHD(img: Img, t: number, o: LookoutOpts = {}) {
  outside(img, t, o);
  // gunfire out at sea lights the room for a moment
  const per = 6.2, ph = (t + 2.4) % per;
  const flash = (o.fire ?? true) ? (ph < 0.12 ? 1 : ph < 0.5 ? 1 - (ph - 0.12) / 0.38 : 0) * 0.6 : 0;
  casemate(img, t, flash);
  lamp(img, t);
  calendar(img);
  poster(img);
  crates(img);
  rifle(img);
  table(img);
  mg42(img, t);
  junction(img, 530, 312);
  ammoCan(img, 372, 386, 64, 46);
  binoCase(img, 498, 370);
  phone(img, 556, 372);
  logbook(img, 700, 370);
  mug(img, 806, 372, t);
  messtin(img, 852, 376);
  sectorMap(img, 452, 408);
  ashtray(img, 618, 410, t);
  stickGrenade(img, 662, 410);
  torch(img, 770, 412);
  grenadeCrate(img, 410, 506);
  ammoCan(img, 560, 506, 62, 40);
  ammoCan(img, 630, 506, 62, 40);
  jerrycan(img, 760, 506);
  if (!o.noMan) lookout(img, t);
  // dust in the lamp light
  for (let k = 0; k < 24; k++) {
    const px = LAMP.x - 150 + ((k * 61 + t * 5) % 300), py = 40 + ((k * 43 + t * 2.5 + Math.sin(t + k) * 3) % 220);
    if (lampAt(px, py, 200) > 0.15 && hash(k, Math.floor(t * 2), 4) < 0.8) img.blend(px, py, WARM2, 0.7);
  }
}

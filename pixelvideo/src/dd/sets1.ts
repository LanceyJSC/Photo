// D-Day scenes, part 1: the view from the Atlantic Wall at dawn, the beach obstacles, and the tide diagram.
import { Col, Frame, H, W, draw, hash, spr } from '../hp/core';
import { Scene, clamp01, ease } from '../hp/kit';
import { HEDGEHOG, Mask, SHIP_LEN, ShipKind, bands, cloudBank, flash, none, paint, puff, sea, ship, stake, stratus, wrap } from './kit';

// ---------------------------------------------------------------- the fleet on the horizon
type Hull = { kind: ShipKind; x: number; row: number; L: number; balloon: boolean; gun: number; flip: boolean };
// three rows, laid out with even spacing plus a little jitter so silhouettes never pile into a smear: a far row of
// small shapes on the horizon, a middle row, and a few big warships and landing ships close in
const ROWS = [
  { n: 15, L: 17, kinds: ['tr', 'lst', 'tr', 'dd', 'lst', 'tr', 'cr'] as ShipKind[], ks: ['sg3', 'sg4'] as [Col, Col], dy: 0 },
  { n: 10, L: 44, kinds: ['tr', 'lst', 'dd', 'cr', 'lst', 'tr', 'bb'] as ShipKind[], ks: ['sg2', 'sg3'] as [Col, Col], dy: 3 },
  { n: 4, L: 96, kinds: ['bb', 'lst', 'cr', 'tr'] as ShipKind[], ks: ['sg1', 'sg2'] as [Col, Col], dy: 9 },
];
const FLEET: Hull[] = (() => {
  const out: Hull[] = [];
  ROWS.forEach((r, ri) => {
    const span = 640 / r.n;
    for (let i = 0; i < r.n; i++) {
      const kind = r.kinds[(i * 3 + ri) % r.kinds.length];
      out.push({ kind, row: ri, x: i * span + hash(i, ri, 42) * span * 0.3, L: r.L * SHIP_LEN[kind] * (0.9 + hash(i, ri, 43) * 0.2),
        balloon: (kind === 'lst' || kind === 'tr') && hash(i, ri, 44) < 0.6, gun: kind === 'bb' || kind === 'cr' || kind === 'dd' ? hash(i, ri, 45) * 6 : -1, flip: hash(i, ri, 46) < 0.4 });
    }
  });
  return out;
})();
// a barrage balloon: a fat body with fins at the back, on a fine cable down to the ship
function balloon(f: Frame, x: number, y: number, wl: number, s: number, k: Col, kHi: Col) {
  x = Math.round(x); y = Math.round(y);
  for (let j = y + 2; j < wl; j += 2) f.set(x, j, k);
  const w = Math.max(4, Math.round(7 * s)), h = Math.max(2, Math.round(3 * s));
  f.rect(x - (w >> 1), y - (h >> 1), w, h, k);
  f.hline(x - (w >> 1) + 1, x + (w >> 1) - 2, y - (h >> 1), kHi);
  f.set(x - (w >> 1) - 1, y - (h >> 1) - 1, k); f.set(x - (w >> 1) - 1, y + (h >> 1), k);
}
export function fleet(f: Frame, horizon: number, t: number, o: { n?: number; fire?: boolean; drift?: number; rows?: number } = {}) {
  const n = o.n ?? 1;
  const smoke: [number, number, number, number][] = [];
  FLEET.forEach((h, i) => {
    if (h.row >= (o.rows ?? 3)) return;
    if (hash(i, 7, 47) > n) return; // ships come out of the haze one by one
    const r = ROWS[h.row];
    const wl = horizon + r.dy;
    const x = wrap(h.x - t * (o.drift ?? 0.5) * (0.4 + h.row * 0.5), 640) - 80;
    ship(f, h.kind, x, wl, h.L, r.ks[0], r.ks[1], h.flip);
    if (h.balloon) balloon(f, x + (h.flip ? -0.5 : 0.5) * h.L, wl - h.L * 0.55 - 4, wl - h.L * 0.1, h.L / 40, r.ks[0], r.ks[1]);
    if (o.fire && h.gun >= 0 && h.row > 0) {
      const per = 4.5 + h.gun;
      const age = (t + h.gun * 1.7) % per;
      const gx = x + (h.flip ? -1 : 1) * h.L * 0.9, gy = wl - h.L * 0.085;
      if (age < 0.3) flash(f, gx, gy, age / 0.3, 1 + h.L / 30);
      if (age < 3.5) smoke.push([gx, gy, age, h.L / 50]);
    }
  });
  for (const [x, y, a, s] of smoke) puff(f, x + a * 4 * s, y - 1 - a * 3 * s, Math.max(1, (1 + a * 1.4) * s * 1.6 * (1 - a / 5)), ['oc2', 'oc3']);
}

// ---------------------------------------------------------------- 1. dawn from a bunker on the coast
// a German soldier in the gun slit, seen from behind: the flared helmet, greatcoat collar, both elbows up holding
// binoculars to his eyes
function watcher(f: Frame, x: number, y: number, sc = 0.8) {
  const m = new Mask();
  const Q = (a: number, b: number): [number, number] => [x + a * sc, y + b * sc];
  const P = (pts: [number, number][]) => m.poly(pts.map(([a, b]) => Q(a, b)));
  const Ln = (a: [number, number], b: [number, number], th: number) => { const [x0, y0] = Q(...a), [x1, y1] = Q(...b); m.line(x0, y0, x1, y1, th * sc); };
  // the coat: neck down to broad shoulders and the back
  P([[-10, 20], [10, 20], [34, 28], [44, 42], [48, 110], [-48, 110], [-44, 42], [-34, 28]]);
  m.rect(x - 7 * sc, y + 8 * sc, 14 * sc, 16 * sc);
  // both arms: shoulder out to the elbow, then in and up to the binoculars at the face
  Ln([30, 32], [42, 22], 12); Ln([42, 22], [17, 4], 9); Ln([-30, 32], [-42, 22], 12); Ln([-42, 22], [-17, 4], 9);
  // the helmet from behind: wider than tall, a dome flaring out into the skirt over the neck and ears
  P([[-11, -16], [-4, -19], [4, -19], [11, -16], [16, -9], [18, -1], [22, 8], [25, 14], [12, 13], [0, 12], [-12, 13], [-25, 14], [-22, 8], [-18, -1], [-16, -9]]);
  paint(f, m, { fill: 'fg0', rim: 'fg2', outline: 'out', light: [0, -1] });
  // where the dome meets the flare, and a dull sheen on the dome
  for (let i = -17; i <= 17; i++) f.set(x + i * sc, y + (-1 + Math.abs(i) * 0.12) * sc, 'out');
  f.hline(Math.round(x - 5 * sc), Math.round(x + 5 * sc), Math.round(y - 17 * sc), 'fg2');
  // the binocular barrels either side of the head
  f.rect(Math.round(x - 21 * sc), Math.round(y + 1 * sc), Math.round(5 * sc), Math.round(7 * sc), 'ir1');
  f.rect(Math.round(x + 16 * sc), Math.round(y + 1 * sc), Math.round(5 * sc), Math.round(7 * sc), 'ir1');
}
// The gun slit of a German casemate looking out to sea: concrete above and below, a soldier on the left watching,
// and on the horizon the fleet. light 0..1 brightens the dawn; fleet 0..1 brings ships out of the haze.
export function bunkerView(f: Frame, t: number, o: { light?: number; fleet?: number; fire?: boolean; man?: boolean } = {}): Scene {
  const L = o.light ?? 0.5;
  const hz = 140;
  const sky: [number, Col][] = L < 0.5
    ? [[0, 'sky2'], [60, 'sky3'], [88, 'sky4'], [108, 'dw0'], [124, 'dw1'], [134, 'dw2']]
    : [[0, 'sky4'], [60, 'dw0'], [88, 'dw1'], [108, 'dw2'], [124, 'dw3'], [134, 'dw4']];
  bands(f, 0, W, sky, hz);
  // long strips of stratus, lit from below by the coming sun
  const cl: [Col, Col, Col] = L < 0.5 ? ['sky3', 'sky4', 'dw1'] : ['dw0', 'dw1', 'dw3'];
  const cl2: [Col, Col, Col] = L < 0.5 ? ['sky4', 'dw0', 'dw2'] : ['dw1', 'dw2', 'dw4'];
  stratus(f, 90 + t * 0.6, 70, 150, 6, cl, 1); stratus(f, 330 + t * 0.6, 62, 190, 7, cl, 2); stratus(f, 520 + t * 0.6, 80, 120, 5, cl, 3);
  stratus(f, 210 + t * 0.9, 100, 230, 4, cl2, 4); stratus(f, 30 + t * 0.9, 112, 120, 3, cl2, 5); stratus(f, 420 + t * 0.9, 118, 160, 3, cl2, 6);
  sea(f, hz, 200, t, { ks: L < 0.5 ? ['cs1', 'cs1', 'cs2', 'cs2'] : ['cs2', 'cs2', 'cs3', 'cs3'], chop: 0.7 });
  const n = o.fleet ?? 1;
  if (n > 0) fleet(f, hz, t, { n, fire: o.fire, drift: 0.4 });
  // haze sitting on the horizon, thinning as the light grows
  for (let y = hz - 2; y < hz + 2; y++) for (let x = 0; x < W; x++) if ((x + y) % 2 === 0 && hash(x, y, 7) < 0.55 - L * 0.4) f.set(x, y, 'dw2');
  // the beach at low tide: wet sand, the obstacle belts, the water's edge
  for (let y = 200; y < H; y++) for (let x = 0; x < W; x++) {
    const u = (y - 200) / 40;
    let k: Col = u < 0.12 ? 'ws0' : u < 0.45 ? 'ws1' : 'ws2';
    if (hash(x, y, 9) < 0.06) k = 'ws0';
    f.set(x, y, k);
  }
  for (let x = 0; x < W; x++) { const y = 200 + Math.round(Math.sin(x * 0.08 + t * 1.2) * 1.2); f.set(x, y, 'fm0'); if (hash(x, 1, Math.floor(t * 2)) < 0.4) f.set(x, y - 1, 'fm1'); }
  for (let i = 0; i < 17; i++) {
    const x = 24 + i * 27 + hash(i, 1, 3) * 10, y = 210 + hash(i, 2, 3) * 3;
    if (i % 3 === 0) stake(f, x, y + 2, 9); else draw(f, HEDGEHOG, x, y - 7);
  }
  for (let i = 0; i < 11; i++) { const x = 30 + i * 42 + hash(i, 4, 3) * 10; draw(f, HEDGEHOG, x, 222, { s: 2 }); }
  // the casemate: roof slab, splayed cheeks, the sill
  const top = 36, bot = 244;
  for (let y = 0; y < H; y++) {
    const inside = y >= top && y <= bot;
    const a = inside ? 10 + Math.max(0, top + 26 - y) * 1.3 + Math.max(0, y - (bot - 16)) * 1.6 : W;
    const b = inside ? W - a : 0;
    for (let x = 0; x < W; x++) {
      if (x >= a && x < b) continue;
      const edge = Math.min(Math.abs(x - a), Math.abs(x - b));
      let k: Col = edge < 2 ? 'cn2' : edge < 6 ? 'cn1' : 'cn0';
      if (y < top && y >= top - 7) k = y >= top - 3 ? 'cn2' : 'cn1';
      if (y > bot && y <= bot + 6) k = y <= bot + 2 ? 'cn3' : 'cn2';
      if (k === 'cn0' && hash(x >> 1, y >> 1, 11) < 0.06) k = 'cn1';
      f.set(x, y, k);
    }
  }
  for (let y = 6; y < top - 8; y += 8) for (let x = 0; x < W; x++) if (hash(x >> 4, y, 2) < 0.75) f.set(x, y, 'out');
  if (o.man !== false) watcher(f, 112, 178);
  return none;
}

// ---------------------------------------------------------------- 2. the obstacles at low tide (the Atlantic Wall)
// an officer in a greatcoat and peaked cap, side view, about 22 px tall; step 0/1 swings the legs
function officer(f: Frame, x: number, y: number, step: number, baton = false, flip = false) {
  const m = new Mask();
  const d = flip ? -1 : 1;
  const X = (a: number) => x + a * d;
  m.ell(x, y - 19, 2.6, 3); // head
  m.poly([[X(-3), y - 23], [X(4), y - 23], [X(5), y - 21], [X(-3), y - 21]]); // cap with its peak
  m.poly([[X(-4), y - 16], [X(4), y - 16], [X(5), y - 5], [X(-5), y - 5]]); // greatcoat to the knee
  const a = step ? 2 : -1;
  m.line(X(-1), y - 5, X(-1 - a), y, 1.6); m.line(X(1), y - 5, X(1 + a), y, 1.6); // legs
  paint(f, m, { fill: 'fg1', rim: 'fg3', outline: 'out', light: [d, -1] });
  f.set(X(1), y - 19, 'skin2'); f.set(X(2), y - 19, 'skin2'); f.set(X(1), y - 18, 'skin1');
  f.hline(Math.min(X(-3), X(4)), Math.max(X(-3), X(4)), y - 22, 'fg0');
  if (baton) { f.set(X(5), y - 12, 'cream'); f.set(X(6), y - 13, 'cream'); f.set(X(7), y - 14, 'creamD'); }
}
// A wide beach at low tide under an overcast sky: three belts of obstacles, small at the water's edge and large in
// front of us; Rommel and his staff walk the beach on an inspection. tide 0..1 floods the beach and hides the
// obstacles just under the surface.
export function obstacleBeach(f: Frame, t: number, o: { tide?: number; party?: number } = {}): Scene {
  const hz = 92;
  bands(f, 0, W, [[0, 'oc0'], [26, 'oc1'], [56, 'oc2'], [78, 'oc3']], hz);
  stratus(f, 120, 40, 260, 9, ['oc0', 'oc1', 'oc2'], 1); stratus(f, 380, 58, 220, 7, ['oc1', 'oc2', 'oc3'], 2); stratus(f, 60, 74, 160, 5, ['oc1', 'oc2', 'oc3'], 3);
  // a headland far off to the left
  for (let x = 0; x < 150; x++) { const top = hz - Math.round(Math.max(0, 9 - x * 0.06) + Math.sin(x * 0.1) * 0.8); for (let y = top; y < hz; y++) f.set(x, y, y === top ? 'oc2' : 'oc1'); }
  const tide = o.tide ?? 0;
  const edge = Math.round(118 + tide * 92); // where the water ends: low tide far out, high tide near the dunes
  sea(f, hz, edge, t, { ks: ['cs3', 'cs3', 'cs4', 'cs4'], crest: 'fm0', crest2: 'fm1', chop: 0.6 });
  for (let y = edge; y < H; y++) for (let x = 0; x < W; x++) {
    const u = (y - edge) / Math.max(1, H - edge);
    let k: Col = y < 160 ? 'ws1' : y < 215 ? 'ws2' : 'ws3';
    if (hash(x, y, 4) < 0.05) k = 'ws1';
    if (y < edge + 6 && tide < 0.5) k = 'ws0'; // wet sand just above the water
    f.set(x, y, k); void u;
  }
  // foam at the water's edge
  for (let x = 0; x < W; x++) { const y = edge + Math.round(Math.sin(x * 0.07 + t * 1.4)); f.set(x, y, 'fm1'); if (hash(x, 2, Math.floor(t * 3)) < 0.5) f.set(x, y - 1, 'fm0'); }
  // the three belts: stakes with mines furthest out, hedgehogs in the middle, ramps of logs nearest
  const belt = (y: number, s: number, kind: number, n: number, off: number) => {
    for (let i = 0; i < n; i++) {
      const x = Math.round(off + i * (W / n) + hash(i, kind, 8) * 8);
      if (y > edge + 3 * s) { // only obstacles above the water line are seen whole
        if (kind === 0) stake(f, x, y, Math.round(9 * s), true);
        else if (kind === 1) draw(f, HEDGEHOG, x - 4 * s, y - 7 * s, { s });
        else { for (let i2 = 0; i2 < 16 * s; i2++) { f.set(x + i2, y - Math.round(i2 * 0.5), 'wd1'); f.set(x + i2, y - Math.round(i2 * 0.5) - 1, 'wd2'); } f.vline(x + 15 * s, y - 8 * s, y, 'wd1'); f.rect(x + 14 * s, y - 8 * s - 2, 4, 2, 'fg0'); }
      } else if (y > edge - 6) { // just under the surface: only a tip breaks the water
        f.set(x + 2, edge - 1, 'wd1'); f.set(x + 3, edge - 1, 'fg0');
      }
    }
  };
  belt(128, 1, 0, 16, 6); belt(150, 1, 1, 13, 14); belt(176, 2, 1, 8, 20); belt(212, 2, 2, 5, 30);
  // the dune bank at the bottom, with marram grass
  for (let x = 0; x < W; x++) {
    const top = 238 + Math.round(Math.sin(x * 0.025 + 1) * 3);
    for (let y = top; y < H; y++) f.set(x, y, y < top + 2 ? 'st3' : y < top + 6 ? 'st2' : 'st1');
    if (hash(x, 1, 6) < 0.55) { f.set(x, top - 1, 'gd3'); if (hash(x, 2, 6) < 0.45) f.set(x, top - 2, 'gd2'); if (hash(x, 3, 6) < 0.2) f.set(x, top - 3, 'gd3'); }
  }
  // the inspection party walking along the sand
  const p = o.party ?? 0;
  if (p > 0) for (let k = 0; k < 4; k++) {
    const x = 330 - p * 140 + k * 15, y = 200 + (k % 2) * 2;
    officer(f, x, y, Math.floor(t * 4 + k * 0.5) % 2, k === 0, true);
  }
  return none;
}

// ---------------------------------------------------------------- 3. the tide diagram (explainer)
// a cut through the beach: the sand slope, high- and low-water marks, obstacles set below the high-water line,
// a landing craft riding in. tide 0..1 moves the water between low and high; craft 0..1 brings a boat in.
export function tideDiagram(f: Frame, t: number, o: { tide?: number; craft?: number } = {}): Scene {
  bands(f, 0, W, [[0, 'oc2'], [60, 'oc3'], [110, 'oc4']], H);
  // the beach slope, from the sea floor at left up to the dunes at right
  const ground = (x: number) => 222 - (x - 40) * 0.28 + (x > 400 ? -(x - 400) * 0.4 : 0);
  const tide = o.tide ?? 0;
  const lowY = 205, highY = 150;
  const wy = Math.round(lowY + (highY - lowY) * tide);
  for (let x = 0; x < W; x++) for (let y = Math.round(ground(x)); y < H; y++) f.set(x, y, y < ground(x) + 2 ? 'ws3' : y < ground(x) + 8 ? 'ws2' : 'ws1');
  // obstacles set between the low- and high-water lines
  for (const [x, kind] of [[176, 1], [214, 0], [252, 1], [292, 0], [330, 1]] as [number, number][]) {
    const g = Math.round(ground(x));
    if (kind === 1) draw(f, HEDGEHOG, x - 8, g - 15, { s: 2 }); else stake(f, x, g, 20);
  }
  // the water: solid where there is nothing, see-through (every other pixel) over the obstacles, so they read as
  // hidden just under the surface
  for (let y = wy; y < H; y++) for (let x = 0; x < W; x++) {
    if (y >= ground(x)) continue;
    const c = f.get(x, y);
    const k: Col = y < wy + 1 ? 'fm0' : y < wy + 10 ? 'cs3' : 'cs2';
    if (c && c !== 'oc2' && c !== 'oc3' && c !== 'oc4' && (x + y) % 2 === 0) continue;
    f.set(x, y, k);
  }
  for (let x = 0; x < W; x++) if (wy < ground(x) && Math.sin(x * 0.3 + t * 3) > 0.6) f.set(x, wy - 1, 'cs4');
  // the two water marks, dashed
  for (let x = 0; x < W; x += 4) { f.hline(x, x + 1, highY, 'ink1'); f.hline(x, x + 1, lowY, 'ink1'); }
  // a landing craft from the side riding in on the surface
  const c = o.craft ?? 0;
  if (c > 0) {
    const bx = Math.round(-40 + c * 196), by = wy;
    f.rect(bx, by - 6, 34, 7, 'sg2'); f.hline(bx, bx + 33, by - 6, 'sg3');
    f.rect(bx + 34, by - 9, 3, 10, 'sg1');
    f.rect(bx + 2, by - 10, 6, 4, 'sg1');
    for (let i = 0; i < 9; i++) f.set(bx + 10 + i * 2, by - 7, 'od2');
    for (let i = 0; i < 6; i++) if ((i + Math.floor(t * 6)) % 2) f.set(bx - i * 2, by - 1, 'fm1');
  }
  return none;
}

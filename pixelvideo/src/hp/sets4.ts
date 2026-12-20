// Hand-placed sets, part 4: the explainer maps. Whitechapel and Spitalfields are drawn from the real street plan of
// 1888 (simplified): Commercial Street, Brick Lane, Whitechapel High Street and Road, Commercial Road, Middlesex Street,
// Houndsditch and Bishopsgate, with the small streets that matter to the story. Positions are in metres east and south
// of Aldgate, so distances on the map are true to about a street's width.
import { Col, Frame, H, W, draw, hash, spr } from './core';
import { text, textW } from './sprites';
import { big, bigC, bigW } from './font';
import { Scene, clamp01, ease, paper, pin, vignette } from './kit';

// ---------------------------------------------------------------- geography (metres east / south of Aldgate)
const MX = (x: number) => (x + 450) * 0.218;
const MY = (y: number) => (y + 700) * 0.218;
export const mp = (p: [number, number]): [number, number] => [MX(p[0]), MY(p[1])];

type Booth = 'bY' | 'bR' | 'bPk' | 'bPu' | 'bLb' | 'bDb' | 'bBk' | null;
type Street = { name: string; pts: [number, number][]; w: number; booth: Booth; label?: [number, number, number?] };
// label: [x, y, vertical?] in map pixels
export const STREETS: Street[] = [
  { name: 'BISHOPSGATE', pts: [[-330, -760], [-330, -120], [-250, -20]], w: 5, booth: null, label: [17, 20, 1] },
  { name: 'HOUNDSDITCH', pts: [[-330, -330], [-30, -40]], w: 4, booth: null },
  { name: 'ALDGATE', pts: [[-520, -10], [0, 0]], w: 5, booth: null, label: [8, 157] },
  { name: 'MITRE ST', pts: [[-215, -8], [-165, -55]], w: 2, booth: null },
  { name: 'DUKE ST', pts: [[-60, -3], [-95, -175]], w: 2, booth: null },
  { name: 'MINORIES', pts: [[15, 0], [35, 480]], w: 4, booth: null },
  { name: 'WHITECHAPEL HIGH ST', pts: [[0, 0], [560, 30]], w: 5, booth: 'bR', label: [99, 160] },
  { name: 'WHITECHAPEL ROAD', pts: [[560, 30], [1150, 70], [1800, 125]], w: 5, booth: 'bR', label: [330, 164] },
  { name: 'COMMERCIAL ST', pts: [[420, 22], [372, -250], [312, -560], [265, -760]], w: 5, booth: 'bPu', label: [162, 18, 1] },
  { name: 'COMMERCIAL RD', pts: [[560, 30], [1300, 300], [1800, 430]], w: 5, booth: 'bPk', label: [330, 218] },
  { name: 'LEMAN ST', pts: [[330, 25], [360, 480]], w: 3, booth: 'bPk' },
  { name: 'MIDDLESEX ST', pts: [[110, -5], [60, -760]], w: 3, booth: 'bPu', label: [127, 30, 1] },
  { name: 'GOULSTON ST', pts: [[252, 12], [237, -215]], w: 2, booth: 'bDb' },
  { name: 'WENTWORTH ST', pts: [[85, -232], [380, -217], [650, -207]], w: 2, booth: 'bDb' },
  { name: 'THRAWL ST', pts: [[385, -275], [645, -265]], w: 2, booth: 'bBk' },
  { name: 'FLOWER AND DEAN ST', pts: [[380, -330], [640, -320]], w: 2, booth: 'bBk' },
  { name: 'FASHION ST', pts: [[375, -385], [635, -375]], w: 2, booth: 'bDb' },
  { name: 'BRICK LANE', pts: [[650, 30], [652, -300], [660, -760]], w: 3, booth: 'bPu', label: [242, 60, 1] },
  { name: 'DORSET ST', pts: [[325, -445], [180, -452]], w: 2, booth: 'bBk' },
  { name: 'HANBURY ST', pts: [[306, -560], [660, -560], [980, -575]], w: 2, booth: 'bLb' },
  { name: 'OLD MONTAGUE ST', pts: [[650, -200], [1120, -160]], w: 2, booth: 'bDb' },
  { name: "BUCK'S ROW", pts: [[1330, -95], [1720, -62]], w: 2, booth: 'bLb' },
  { name: "BAKER'S ROW", pts: [[1320, -760], [1335, 60]], w: 3, booth: 'bLb' },
  { name: 'BERNER ST', pts: [[878, 185], [905, 470]], w: 2, booth: 'bLb' },
  { name: 'CHURCH PASSAGE', pts: [[-92, -72], [-128, -66]], w: 1, booth: null },
];
// where things happened
export const PLACES = {
  nichols: { at: [1520, -78] as [number, number], name: "BUCK'S ROW", date: '31 AUG' },
  chapman: { at: [560, -560] as [number, number], name: 'HANBURY ST', date: '8 SEP' },
  stride: { at: [886, 236] as [number, number], name: 'BERNER ST', date: '30 SEP' },
  eddowes: { at: [-150, -62] as [number, number], name: 'MITRE SQ', date: '30 SEP' },
  kelly: { at: [250, -449] as [number, number], name: "MILLER'S CT", date: '9 NOV' },
};
export const SPOTS = {
  goulston: [243, -175] as [number, number],
  bishopsgate: [-330, -480] as [number, number],
  thrawl: [500, -270] as [number, number],
  crossingham: [215, -451] as [number, number],
};
// the City of London's eastern edge: up Middlesex Street, down the Minories
const CITY_EDGE: [number, number][] = [[62, -760], [110, -5], [18, 0], [36, 480]];
const THAMES_Y = (x: number) => 455 + Math.sin((x + 300) * 0.0025) * 30;

function distSeg(x: number, y: number, a: [number, number], b: [number, number]) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const u = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)));
  return Math.hypot(x - (a[0] + u * dx), y - (a[1] + u * dy));
}
// per-pixel: which street (index+1) and whether it's the casing
let SMAP: { id: Int16Array; edge: Uint8Array; city: Uint8Array; minor: Uint8Array } | null = null;
function smap() {
  if (SMAP) return SMAP;
  const id = new Int16Array(W * H), edge = new Uint8Array(W * H), city = new Uint8Array(W * H), minor = new Uint8Array(W * H);
  const sp = STREETS.map((s) => s.pts.map(mp));
  const ce = CITY_EDGE.map(mp);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let best = 99, bi = -1;
    sp.forEach((pts, i) => {
      for (let k = 0; k + 1 < pts.length; k++) {
        const d = distSeg(x, y, pts[k], pts[k + 1]) - STREETS[i].w / 2;
        if (d < best) { best = d; bi = i; }
      }
    });
    const i = y * W + x;
    if (best < 0) id[i] = bi + 1;
    else if (best < 1) edge[i] = 1;
    // west of the City edge
    let cx = ce[0][0];
    for (let k = 0; k + 1 < ce.length; k++) if (y >= Math.min(ce[k][1], ce[k + 1][1]) && y <= Math.max(ce[k][1], ce[k + 1][1])) {
      const u = (y - ce[k][1]) / ((ce[k + 1][1] - ce[k][1]) || 1);
      cx = ce[k][0] + (ce[k + 1][0] - ce[k][0]) * u;
      if (k === 0 && y <= ce[1][1]) break;
    }
    if (y <= ce[1][1] ? x < cx : x < MX(26)) city[i] = 1;
    // courts and alleys between the main roads
    const gx = (x + Math.round(Math.sin(y * 0.07) * 2) + Math.floor(hash(Math.floor(y / 11), 3, 189) * 7)) % 11;
    const gy = (y + Math.round(Math.sin(x * 0.05) * 2) + Math.floor(hash(Math.floor(x / 13), 4, 189) * 5)) % 9;
    if ((gx === 0 && hash(Math.floor(x / 11), Math.floor(y / 9), 190) < 0.55) || (gy === 0 && hash(Math.floor(x / 13), Math.floor(y / 9), 191) < 0.5)) minor[i] = 1;
  }
  SMAP = { id, edge, city, minor };
  return SMAP;
}

export type MapOpts = {
  booth?: number;          // 0..1 the Booth colours sweep in from the west
  legend?: number;         // 0..1 the Booth key
  city?: number;           // 0..1 shade the City of London
  forces?: number;         // 0..1 label the two police forces either side of the boundary
  names?: string[];        // street names to label
  pins?: (keyof typeof PLACES)[];
  pinU?: number;           // 0..1 how many of the pins have dropped
  lodging?: number;        // 0..1 the lodging-house district glows
  route?: { a: [number, number]; b: [number, number]; u: number; label?: string }[];
  marks?: { at: [number, number]; label: string; k?: Col; u?: number }[];
  mile?: number;           // 0..1 a measured line, Mitre Square to Buck's Row
  dim?: number;            // 0..1 grey everything but the highlighted names
};
const BOOTH_KEY: [Booth, string][] = [
  ['bY', 'WEALTHY'], ['bR', 'WELL-TO-DO'], ['bPk', 'FAIRLY COMFORTABLE'], ['bPu', 'MIXED'],
  ['bLb', 'POOR'], ['bDb', 'VERY POOR'], ['bBk', 'LOWEST CLASS'],
];
function labelBox(f: Frame, x: number, y: number, s: string, fg: Col = 'pa5', bg: Col = 'ink0') {
  const w = textW(s);
  f.rect(x - 2, y - 2, w + 4, 9, bg);
  text(f, x, y, s, fg);
}
export function whiteMap(f: Frame, t: number, o: MapOpts = {}): Scene {
  const M = smap();
  const booth = clamp01(o.booth ?? 0), city = clamp01(o.city ?? 0), dim = clamp01(o.dim ?? 0);
  const names = new Set(o.names ?? []);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x;
    const my = y / 0.218 - 700, mx = x / 0.218 - 450;
    let k: Col = 'pa4';
    if (my > THAMES_Y(mx)) {
      k = (y + Math.round(Math.sin(x * 0.09) * 1.5)) % 4 === 0 ? 'sea3' : 'sea4';
      if (my < THAMES_Y(mx) + 5) k = 'sea2';
      f.set(x, y, k); continue;
    }
    if (M.minor[i]) k = 'pa3';
    if (M.city[i] && city > 0 && (x + y) % 2 === 0) k = M.minor[i] ? 'goldD' : 'pa5';
    if (M.edge[i]) k = 'pa2';
    const sid = M.id[i];
    if (sid) {
      const s = STREETS[sid - 1];
      k = 'pa5';
      if (s.booth && booth > 0 && x < booth * (W + 40) - 20) k = s.booth;
      if (dim > 0 && !names.has(s.name) && (x + y) % 2 === 0) k = s.booth && booth > 0 && x < booth * (W + 40) - 20 ? 'pa3' : 'pa4';
    }
    if (x === 0 || y === 0 || x === W - 1 || y === H - 1) k = 'pa1';
    f.set(x, y, k);
  }
  // the City boundary, as a dashed red line
  if (city > 0 || (o.forces ?? 0) > 0) {
    const ce = CITY_EDGE.map(mp);
    for (let k = 0; k + 1 < ce.length; k++) {
      const [x0, y0] = ce[k], [x1, y1] = ce[k + 1];
      const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0));
      for (let j = 0; j <= n; j++) if (j % 6 < 4) { const u = j / n; f.rect(Math.round(x0 + (x1 - x0) * u), Math.round(y0 + (y1 - y0) * u), 2, 2, 'rd2'); }
    }
    if (city > 0.3) {
      labelBox(f, 14, 182, 'CITY OF LONDON', 'ink0', 'gold');
    }
  }
  if ((o.forces ?? 0) > 0) {
    const u = clamp01(o.forces ?? 0);
    if (u > 0.1) { labelBox(f, 14, 196, 'CITY POLICE', 'pa5', 'nv2'); }
    if (u > 0.5) { labelBox(f, 160, 196, 'METROPOLITAN POLICE', 'pa5', 'nv1'); }
  }
  // the lodging-house streets
  const lod = clamp01(o.lodging ?? 0);
  if (lod > 0) {
    const [ax, ay] = mp([370, -400]), [bx, by] = mp([650, -200]);
    for (let y = Math.round(ay); y < by; y++) for (let x = Math.round(ax); x < bx; x++) if ((x + y) % 2 === 0 && hash(x, y, 7) < lod * 0.9) {
      const k = f.get(x, y);
      if (k === 'pa4' || k === 'pa3') f.set(x, y, 'rd1');
    }
    const [dx, dy] = mp([180, -470]), [ex, ey] = mp([325, -430]);
    for (let y = Math.round(dy); y < ey; y++) for (let x = Math.round(dx); x < ex; x++) if ((x + y) % 2 === 0 && hash(x, y, 8) < lod * 0.9) {
      const k = f.get(x, y);
      if (k === 'pa4' || k === 'pa3') f.set(x, y, 'rd1');
    }
    if (lod > 0.6) labelBox(f, MX(400), MY(-430) - 9, 'LODGING HOUSES', 'pa5', 'rd1');
  }
  // street names
  for (const s of STREETS) if (names.has(s.name) || (s.label && (o.names === undefined))) {
    const L = s.label;
    if (L && L[2]) {
      // vertical label, one letter under another
      const word = s.name.replace(' ST', '');
      let yy = L[1];
      for (const ch of word) { if (ch !== ' ') { f.rect(L[0] - 1, yy - 1, 5, 7, 'pa5'); text(f, L[0], yy, ch, 'ink1'); } yy += 6; }
    } else if (L) {
      f.rect(L[0] - 1, L[1] - 1, textW(s.name) + 2, 7, 'pa5');
      text(f, L[0], L[1], s.name, 'ink1');
    }
  }
  // labels for named small streets, placed beside their middle
  const placed: Record<string, [number, number]> = {
    'THRAWL ST': [MX(660), MY(-268) - 2], 'FLOWER AND DEAN ST': [MX(660), MY(-325) - 3], 'DORSET ST': [MX(40), MY(-452) - 2],
    'WENTWORTH ST': [MX(660), MY(-210) - 2], 'GOULSTON ST': [MX(262), MY(-110)], 'FASHION ST': [MX(660), MY(-380) - 3],
    'HANBURY ST': [MX(700), MY(-562) - 7], "BUCK'S ROW": [MX(1330), MY(-95) - 8], 'BERNER ST': [MX(920), MY(330)],
    'MITRE ST': [MX(-300), MY(-40)], 'DUKE ST': [MX(-60), MY(-140)], 'CHURCH PASSAGE': [MX(-128) - 20, MY(-110)],
  };
  for (const n of names) if (placed[n]) labelBox(f, placed[n][0], placed[n][1], n, 'pa5', 'ink0');
  // map furniture: north arrow, a scale bar, the river's name
  text(f, W - 12, 6, 'N', 'ink1'); f.vline(W - 11, 12, 20, 'ink1'); f.set(W - 12, 13, 'ink1'); f.set(W - 10, 13, 'ink1');
  const bar = 400 * 0.218;
  f.rect(W - 14 - bar, H - 26, bar, 2, 'ink1'); f.vline(W - 14 - bar, H - 28, H - 24, 'ink1'); f.vline(W - 14, H - 28, H - 24, 'ink1');
  text(f, W - 14 - bar, H - 34, '1/4 MILE', 'ink1');
  text(f, 330, H - 10, 'RIVER THAMES', 'sea1');
  // a measuring line from Mitre Square to Buck's Row, the two furthest apart: about a mile (1.7 km)
  const mile = clamp01(o.mile ?? 0);
  if (mile > 0) {
    const [x0, y0] = mp(PLACES.eddowes.at), [x1] = mp(PLACES.nichols.at);
    const y = Math.round(y0) + 22, xe = Math.round(x0 + (x1 - x0) * ease(mile));
    f.rect(Math.round(x0), y, xe - Math.round(x0), 2, 'rd2');
    f.rect(Math.round(x0), y - 4, 2, 10, 'rd2');
    if (mile >= 1) {
      f.rect(Math.round(x1) - 1, y - 4, 2, 10, 'rd2');
      const s2 = 'ABOUT 1 MILE';
      labelBox(f, Math.round((x0 + x1) / 2 - textW(s2) / 2), y + 6, s2, 'pa5', 'rd1');
    }
  }
  // routes: dotted arrows
  for (const r of o.route ?? []) {
    const [x0, y0] = mp(r.a), [x1, y1] = mp(r.b);
    const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0));
    const m = Math.round(n * clamp01(r.u));
    for (let j = 0; j <= m; j++) if (j % 4 < 2) f.rect(Math.round(x0 + (x1 - x0) * j / n), Math.round(y0 + (y1 - y0) * j / n), 2, 2, 'rd3');
    if (r.u >= 1) {
      const a = Math.atan2(y1 - y0, x1 - x0);
      for (let j = 1; j < 6; j++) for (const s of [-1, 1]) f.set(Math.round(x1 - Math.cos(a + s * 0.5) * j), Math.round(y1 - Math.sin(a + s * 0.5) * j), 'rd3');
      if (r.label) labelBox(f, Math.round((x0 + x1) / 2 - textW(r.label) / 2), Math.round((y0 + y1) / 2) - 12, r.label, 'pa5', 'rd1');
    }
  }
  // pins for the five
  const ps = o.pins ?? [];
  const shown = (o.pinU ?? 1) * ps.length;
  ps.forEach((k, j) => {
    const u = clamp01(shown - j);
    if (u <= 0) return;
    const P = PLACES[k];
    const [x, y] = mp(P.at);
    const drop = Math.round((1 - ease(u)) * -14);
    pin(f, Math.round(x), Math.round(y) + drop);
    if (u >= 1) {
      const lx = x > W - 60 ? x - textW(P.date) - 6 : x + 5;
      labelBox(f, Math.round(lx), Math.round(y) - 3, P.date, 'pa5', 'rd1');
    }
  });
  for (const m of o.marks ?? []) {
    if ((m.u ?? 1) <= 0) continue;
    const [x, y] = mp(m.at);
    f.rect(Math.round(x) - 2, Math.round(y) - 2, 5, 5, 'out'); f.rect(Math.round(x) - 1, Math.round(y) - 1, 3, 3, m.k ?? 'nv3');
    if ((m.u ?? 1) >= 1) labelBox(f, Math.round(x) + 5, Math.round(y) - 3, m.label, 'pa5', 'ink0');
  }
  // Booth's key
  const lg = clamp01(o.legend ?? 0);
  if (lg > 0) {
    const n = Math.ceil(lg * BOOTH_KEY.length);
    const x0 = 368, y0 = 168;
    paper(f, x0, y0, 106, 8 + BOOTH_KEY.length * 11, { tone: 5 });
    BOOTH_KEY.slice(0, n).forEach(([c, label], j) => {
      f.rect(x0 + 5, y0 + 5 + j * 11, 10, 7, 'ink0'); f.rect(x0 + 6, y0 + 6 + j * 11, 8, 5, c as Col);
      text(f, x0 + 19, y0 + 6 + j * 11, label, 'ink0');
    });
  }
  return { lamps: [], veils: [vignette(0.25)] };
}

// ---------------------------------------------------------------- London at a glance
// The river from Westminster round to the docks, the square mile of the City, the West End and the East End.
const THAMES_L: [number, number][] = [[0, 168], [40, 176], [70, 196], [92, 214], [104, 196], [118, 166], [150, 158], [200, 160], [250, 164], [300, 170], [330, 180], [352, 196], [380, 206], [410, 204], [432, 214], [444, 236], [462, 250], [480, 246]];
function onThames(x: number, y: number) {
  for (let k = 0; k + 1 < THAMES_L.length; k++) if (distSeg(x, y, THAMES_L[k], THAMES_L[k + 1]) < 5) return true;
  return false;
}
let LMASK: Uint8Array | null = null;
const L_ROADS: [number, number][][] = [
  [[0, 118], [120, 126], [200, 132], [290, 140], [330, 150], [480, 162]],       // Oxford St, Holborn, Cheapside, Whitechapel Rd
  [[0, 150], [60, 140], [110, 140], [180, 150], [240, 148], [300, 155]],       // Strand, Fleet St
  [[260, 60], [290, 140], [300, 170]],                                       // Bishopsgate, Gracechurch
  [[330, 150], [400, 186], [480, 205]],                                      // Commercial Rd
  [[160, 40], [190, 150]], [[90, 40], [100, 120]], [[40, 60], [70, 170]],
];
function lmask() {
  if (LMASK) return LMASK;
  LMASK = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let v = 0;
    if (onThames(x, y)) v = 1;
    else {
      for (const r of L_ROADS) for (let k = 0; k + 1 < r.length; k++) if (distSeg(x, y, r[k], r[k + 1]) < 1.6) v = 2;
      const gx = (x + Math.floor(hash(Math.floor(y / 9), 1, 291) * 5)) % 9, gy = (y + Math.floor(hash(Math.floor(x / 10), 2, 291) * 4)) % 8;
      if (!v && (gx === 0 || gy === 0) && hash(Math.floor(x / 9), Math.floor(y / 8), 292) < 0.6) v = 3;
    }
    LMASK[y * W + x] = v;
  }
  return LMASK;
}
const DOME = spr([
  '....i....',
  '...ooo...',
  '..oOOOo..',
  '.oOOOOOo.',
  '.ooooooo.',
  'oO.O.O.Oo',
  'ooooooooo',
], { i: 'ink0', o: 'ink1', O: 'pa5' });
const TOWER = spr([
  'o.o...o.o',
  'ooo...ooo',
  'oOooooOOo',
  'oOOOOOOOo',
  'oO.OOO.Oo',
  'oOOOOOOOo',
  'ooooooooo',
], { o: 'ink1', O: 'pa5' });
const BANK = spr([
  '...ooooo...',
  '.ooOOOOOoo.',
  'ooooooooooo',
  '.O.O.O.O.O.',
  '.O.O.O.O.O.',
  'ooooooooooo',
], { o: 'ink1', O: 'pa5' });
export function londonMap(f: Frame, t: number, o: { city?: number; east?: number; west?: number; marks?: number } = {}): Scene {
  const M = lmask();
  const c = clamp01(o.city ?? 0), e = clamp01(o.east ?? 0), w = clamp01(o.west ?? 0);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const v = M[y * W + x];
    let k: Col = 'pa4';
    if (v === 1) k = (y + Math.round(Math.sin(x * 0.1) * 1.5)) % 4 === 0 ? 'sea3' : 'sea4';
    else if (v === 2) k = 'pa5';
    else if (v === 3) k = 'pa3';
    // the City: the square mile, from Temple to the Tower
    const inCity = x > 210 && x < 300 && y > 110 && y < 168 && !(v === 1);
    if (inCity && c > 0 && v !== 2) k = (x + y) % 2 === 0 ? 'gold' : v === 3 ? 'goldD' : 'pa5';
    // the East End: Spitalfields, Whitechapel, St George's, Stepney
    const inEast = x > 300 && x < 440 && y > 90 && y < 200 && !(v === 1) && y < 140 + (x - 300) * 0.5 + 40;
    if (inEast && e > 0 && v !== 2 && (x + y) % 2 === 0) k = v === 3 ? 'ink1' : 'pa2';
    const inWest = x > 40 && x < 160 && y > 90 && y < 150 && !(v === 1);
    if (inWest && w > 0 && v !== 2 && (x + y) % 3 === 0) k = 'bR';
    if (x === 0 || y === 0 || x === W - 1 || y === H - 1) k = 'pa1';
    f.set(x, y, k);
  }
  draw(f, DOME, 238, 134);
  draw(f, BANK, 262, 130);
  draw(f, TOWER, 296, 161);
  const lab = (x: number, y: number, s: string, fg: Col = 'pa5', bg: Col = 'ink0') => { f.rect(x - 2, y - 2, textW(s) + 4, 9, bg); text(f, x, y, s, fg); };
  lab(110, 205, 'WESTMINSTER');
  if (w > 0.3) lab(60, 100, 'WEST END', 'pa5', 'rd1');
  if (c > 0.3) { lab(222, 98, 'THE CITY', 'ink0', 'gold'); lab(232, 120, "ST PAUL'S", 'ink0', 'pa5'); }
  lab(285, 176, 'TOWER', 'ink0', 'pa5');
  if (e > 0.3) { lab(330, 102, 'SPITALFIELDS', 'pa5', 'ink0'); lab(350, 130, 'WHITECHAPEL', 'pa5', 'rd1'); lab(392, 175, 'EAST END', 'pa5', 'ink0'); }
  text(f, 175, 175, 'RIVER THAMES', 'sea1');
  text(f, W - 12, 6, 'N', 'ink1'); f.vline(W - 11, 12, 20, 'ink1');
  const bar = 54; // one mile at this scale
  f.rect(W - 14 - bar, H - 22, bar, 2, 'ink1'); text(f, W - 14 - bar, H - 30, '1 MILE', 'ink1');
  void o.marks;
  return { lamps: [], veils: [vignette(0.25)] };
}

// ---------------------------------------------------------------- Mitre Square, from above
// A plan of the square and its three ways in: Mitre Street from the south-west, Church Passage from Duke Street on
// the east, and St James's Place to the north. PC Watkins's beat came up Mitre Street, round the square and out again.
export const SQ = { x0: 170, y0: 78, x1: 300, y1: 190 };
const ROOF = (f: Frame, x: number, y: number, w: number, h: number, seed: number) => {
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    let k: Col = (Math.floor((i + seed) / 6) % 2) ? 'sla2' : 'sla1';
    if (j === 0 || i === 0) k = 'sla3';
    if (j === h - 1 || i === w - 1) k = 'sla0';
    if (j % 5 === 0 && i % 2 === 0 && j > 0 && j < h - 1) k = 'sla0';
    f.set(x + i, y + j, k);
  }
};
const DOT = (f: Frame, x: number, y: number, k: Col, o: Col = 'out') => {
  f.rect(Math.round(x) - 3, Math.round(y) - 3, 7, 7, o); f.rect(Math.round(x) - 2, Math.round(y) - 2, 5, 5, k);
  f.set(Math.round(x) - 1, Math.round(y) - 1, 'pa5');
};
// the constable's beat through the square, as a list of points
export const BEAT: [number, number][] = [[120, 268], [150, 225], [180, 186], [200, 150], [215, 110], [235, 92], [262, 100], [280, 130], [272, 165], [245, 182], [205, 192], [182, 200], [150, 240], [128, 270]];
export function beatPoint(u: number): [number, number] {
  const seg: number[] = [];
  let L = 0;
  for (let k = 0; k + 1 < BEAT.length; k++) { const d = Math.hypot(BEAT[k + 1][0] - BEAT[k][0], BEAT[k + 1][1] - BEAT[k][1]); seg.push(d); L += d; }
  let s = clamp01(u) * L;
  for (let k = 0; k < seg.length; k++) {
    if (s <= seg[k]) { const v = s / seg[k]; return [BEAT[k][0] + (BEAT[k + 1][0] - BEAT[k][0]) * v, BEAT[k][1] + (BEAT[k + 1][1] - BEAT[k][1]) * v]; }
    s -= seg[k];
  }
  return BEAT[BEAT.length - 1];
}
export function clockFace(f: Frame, cx: number, cy: number, r: number, hh: number, mm: number) {
  for (let y = -r - 2; y <= r + 2; y++) for (let x = -r - 2; x <= r + 2; x++) {
    const d = Math.hypot(x, y);
    if (d <= r + 2 && d > r) f.set(cx + x, cy + y, 'ink0');
    else if (d <= r) f.set(cx + x, cy + y, d > r - 2 ? 'goldD' : 'pa5');
  }
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * Math.PI * 2;
    for (let j = r - 5; j < r - 2; j++) f.set(Math.round(cx + Math.sin(a) * j), Math.round(cy - Math.cos(a) * j), 'ink0');
  }
  const am = (mm / 60) * Math.PI * 2, ah = ((hh % 12) / 12 + mm / 720) * Math.PI * 2;
  for (let j = 0; j < r - 4; j++) { f.set(Math.round(cx + Math.sin(am) * j), Math.round(cy - Math.cos(am) * j), 'ink0'); }
  for (let j = 0; j < r * 0.55; j++) { f.rect(Math.round(cx + Math.sin(ah) * j), Math.round(cy - Math.cos(ah) * j), 2, 2, 'ink0'); }
  f.rect(cx - 1, cy - 1, 3, 3, 'rd2');
}
export type PlanOpts = {
  watkins?: number;   // -1 hidden; 0..1 along the beat
  trail?: number;     // 0..1 the dotted beat line
  men?: number;       // 0..1 three men on Duke Street
  pair?: number;      // 0..1 a woman and a man at the end of Church Passage
  clock?: [number, number];
  bar?: number;       // 0..1 the 1:30 -> 1:44 bar
  exits?: number;     // 0..1 arrows out of the square
  empty?: number;     // 0..1 'EMPTY' tag
};
export function mitrePlan(f: Frame, t: number, o: PlanOpts = {}): Scene {
  // cobbles everywhere, then buildings on top
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let k: Col = ((x >> 2) + (y >> 2)) % 2 ? 'stn2' : 'stn1';
    if ((x & 3) === 0 || (y & 3) === 0) k = 'stn0';
    f.set(x, y, k);
  }
  // blocks of buildings (warehouses and houses), leaving the square and its ways in
  const B: [number, number, number, number][] = [
    [0, 0, 160, 70], [0, 70, 130, 120], [0, 205, 90, 65], // west
    [170, 0, 140, 70], [312, 0, 60, 230], // north and east of the square
    [192, 200, 120, 70], [312, 232, 60, 38], // south
    [384, 0, 96, 90], [384, 104, 96, 166], // beyond Duke Street
  ];
  B.forEach(([x, y, w, h], i) => ROOF(f, x, y, w, h, i * 3));
  // the square itself: flagstones a shade lighter
  for (let y = SQ.y0; y < SQ.y1; y++) for (let x = SQ.x0; x < SQ.x1; x++) {
    let k: Col = ((x >> 3) + (y >> 3)) % 2 ? 'stn3' : 'stn2';
    if ((x & 7) === 0 || (y & 7) === 0) k = 'stn1';
    f.set(x, y, k);
  }
  // Duke Street, Mitre Street, Church Passage, St James's Place
  for (let y = 0; y < H; y++) for (let x = 372; x < 384; x++) f.set(x, y, (y & 3) ? 'stn3' : 'stn2');
  for (let j = 0; j < 160; j++) for (let i = -9; i <= 9; i++) {
    const x = Math.round(186 - j * 0.45 + i), y = 190 + j;
    if (y < H) f.set(x, y, ((x + y) & 3) ? 'stn3' : 'stn2');
  }
  for (let x = 300; x < 372; x++) for (let y = 120; y < 128; y++) f.set(x, y, (x & 3) ? 'stn3' : 'stn2');
  for (let x = 160; x < 176; x++) for (let y = 40; y < 82; y++) f.set(x, y, (y & 3) ? 'stn3' : 'stn2');
  const lab = (x: number, y: number, s: string, fg: Col = 'pa5', bg: Col = 'ink0') => { f.rect(x - 2, y - 2, textW(s) + 4, 9, bg); text(f, x, y, s, fg); };
  big(f, 196, 128, 'MITRE', 'pa4', { s: 1 }); big(f, 193, 138, 'SQUARE', 'pa4', { s: 1 });
  lab(110, 236, 'MITRE STREET');
  lab(312, 110, 'CHURCH PASSAGE');
  lab(386, 20, 'DUKE ST');
  lab(110, 46, "ST JAMES'S PL");
  // the lamps that lit the square
  for (const [x, y] of [[176, 86], [292, 186], [300, 124]] as [number, number][]) { f.rect(x - 1, y - 1, 3, 3, 'wm4', true); }
  // the beat, dotted
  const tr = clamp01(o.trail ?? 0);
  if (tr > 0) for (let u = 0; u < tr; u += 0.004) { const [x, y] = beatPoint(u); if (Math.floor(u * 250) % 2 === 0) f.set(Math.round(x), Math.round(y), 'nv3'); }
  if ((o.watkins ?? -1) >= 0) {
    const [x, y] = beatPoint(o.watkins ?? 0);
    DOT(f, x, y, 'nv3');
    lab(Math.round(x) + 8, Math.round(y) - 3, 'PC WATKINS', 'pa5', 'nv1');
  }
  const men = clamp01(o.men ?? 0);
  if (men > 0) {
    for (let k = 0; k < 3; k++) DOT(f, 378, 160 - men * 30 + k * 9, 'tw3');
    lab(392, 150 - men * 30, '3 MEN', 'pa5', 'ink0');
  }
  const pr = clamp01(o.pair ?? 0);
  if (pr > 0) {
    DOT(f, 362, 120, 'sh2'); DOT(f, 366, 130, 'out', 'ink2');
    if (pr > 0.5) lab(326, 140, 'A WOMAN AND A MAN', 'pa5', 'rd1');
  }
  const em = clamp01(o.empty ?? 0);
  if (em > 0) lab(214, 160, 'EMPTY', 'ink0', 'pa5');
  const ex = clamp01(o.exits ?? 0);
  if (ex > 0) {
    const arrow = (x0: number, y0: number, x1: number, y1: number) => {
      const n = Math.hypot(x1 - x0, y1 - y0);
      for (let j = 0; j < n * ex; j++) if (j % 4 < 2) f.rect(Math.round(x0 + (x1 - x0) * j / n), Math.round(y0 + (y1 - y0) * j / n), 2, 2, 'rd3');
    };
    arrow(230, 150, 168, 60); arrow(240, 150, 360, 124); arrow(220, 160, 150, 255);
    if (ex > 0.9) for (const [x, y] of [[164, 52], [364, 118], [146, 260]] as [number, number][]) { big(f, x - 2, y - 4, '?', 'rd3', { s: 1 }); }
  }
  // the clock and the time
  if (o.clock) {
    const [hh, mm] = o.clock;
    paper(f, 6, 6, 96, 56, { tone: 5 });
    clockFace(f, 30, 33, 20, hh, mm);
    const s = `${hh}:${String(Math.floor(mm)).padStart(2, '0')}`;
    big(f, 56, 22, s, 'ink0', { s: 1 }); text(f, 57, 34, 'AM', 'ink1');
    text(f, 57, 42, '30 SEP', 'rd2'); text(f, 57, 50, '1888', 'ink1');
  }
  const bar = clamp01(o.bar ?? 0);
  if (bar > 0) {
    const x0 = 120, y0 = 248, w = 240;
    paper(f, x0 - 8, y0 - 14, w + 16, 22, { tone: 5 });
    f.rect(x0, y0, w, 4, 'pa2'); f.rect(x0, y0, Math.round(w * bar), 4, 'rd2');
    text(f, x0, y0 - 9, '1:30', 'ink0'); text(f, x0 + w - textW('1:44'), y0 - 9, '1:44', 'ink0');
    if (bar >= 1) { const s = 'ABOUT 14 MINUTES'; text(f, x0 + w / 2 - textW(s) / 2, y0 - 9, s, 'rd2'); }
  }
  return { lamps: [], veils: [{ col: 'nv0', alpha: () => 0.18 }, vignette(0.4)] };
}
void H; void bigC; void bigW;

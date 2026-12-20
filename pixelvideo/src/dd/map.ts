// The D-Day campaign map, drawn as pixel art from real coastline data: GSHHG full-resolution shorelines (public
// domain, via basemap-data-hires) for land and sea, and Natural Earth (public domain) country shapes for the area
// Germany held in June 1944. The camera is the same z18 world camera as the London map, so the same pins, labels
// and routes work on top. Three levels of detail: Europe, the Channel, and the Normandy coast.
import { Col, Frame, H, W } from '../hp/core';
import { GeoCam, ll } from '../doc/geomap';
import GEO from './geo.json';

type Ring = number[][]; // [lon, lat]
const G = GEO as unknown as Record<'eu' | 'ch' | 'nm' | 'occ', Ring[]>;

// a world-pixel ring for each polygon, made once
type WRing = { xs: Float64Array; ys: Float64Array; x0: number; x1: number; y0: number; y1: number };
const toW = (rings: Ring[]): WRing[] => rings.map((r) => {
  const xs = new Float64Array(r.length), ys = new Float64Array(r.length);
  r.forEach(([lon, lat], i) => { const [x, y] = ll(lat, lon); xs[i] = x; ys[i] = y; });
  return { xs, ys, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
});
let cache: Record<string, WRing[]> | null = null;
const rings = () => (cache ??= { eu: toW(G.eu), ch: toW(G.ch), nm: toW(G.nm), occ: toW(G.occ) });

// fill polygons into a mask, sampling each art pixel at its centre (even-odd rule per ring, rings OR-ed)
function fill(mask: Uint8Array, rs: WRing[], cam: GeoCam, v: number) {
  const s = cam.w / W, vx0 = cam.x - cam.w / 2, vy0 = cam.y - (s * H) / 2;
  const xs: number[] = [];
  for (const r of rs) {
    if (r.x1 < vx0 || r.x0 > vx0 + cam.w || r.y1 < vy0 || r.y0 > vy0 + s * H) continue;
    const n = r.xs.length;
    const jy0 = Math.max(0, Math.floor((r.y0 - vy0) / s)), jy1 = Math.min(H - 1, Math.ceil((r.y1 - vy0) / s));
    for (let j = jy0; j <= jy1; j++) {
      const wy = vy0 + (j + 0.5) * s;
      xs.length = 0;
      for (let i = 0, k = n - 1; i < n; k = i++) {
        const ya = r.ys[k], yb = r.ys[i];
        if ((ya > wy) !== (yb > wy)) xs.push(r.xs[k] + ((wy - ya) / (yb - ya)) * (r.xs[i] - r.xs[k]));
      }
      xs.sort((a, b) => a - b);
      for (let q = 0; q + 1 < xs.length; q += 2) {
        const i0 = Math.max(0, Math.ceil((xs[q] - vx0) / s - 0.5)), i1 = Math.min(W - 1, Math.floor((xs[q + 1] - vx0) / s - 0.5));
        for (let i = i0; i <= i1; i++) mask[j * W + i] ^= v;
      }
    }
  }
}

// wall: the fortified coast drawn in red, revealed from south to north as it goes 0..1; wallBox limits it to
// [latMin, latMax, lonMin, lonMax] (the Pas-de-Calais), and wallK thickens it (1 or 2 art pixels inland)
export type MapOpts = { occ?: number; grid?: boolean; dim?: number; wall?: number; wallBox?: [number, number, number, number]; wallK?: number };
const SEA: Col[] = ['ms0', 'ms1', 'ms2', 'ms3'];
// The level of detail is picked from how much the camera shows, so a push from Europe to a beach stays sharp.
export function drawMap(f: Frame, cam: GeoCam, o: MapOpts = {}) {
  const R = rings();
  const degW = (cam.w / (2 ** 18 * 256)) * 360;
  const set = degW > 9 ? R.eu : degW > 1.8 ? R.ch : R.nm;
  // GSHHG land rings never overlap or nest, so toggling them all into one mask is exact
  const land = new Uint8Array(W * H);
  fill(land, set, cam, 1);
  // distance from the coast, out to 4 art pixels, for the shallows and the coast line
  const dist = new Uint8Array(W * H).fill(9);
  for (let i = 0; i < W * H; i++) {
    const x = i % W, y = (i / W) | 0;
    const me = land[i];
    let d = 9;
    for (let r = 1; r <= 4 && d === 9; r++)
      for (let dy = -r; dy <= r && d === 9; dy++)
        for (let dx = -r; dx <= r; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dy)) !== r) continue;
          const xx = x + dx, yy = y + dy;
          if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
          if (land[yy * W + xx] !== me) { d = r; break; }
        }
    dist[i] = d;
  }
  let occ: Uint8Array | null = null;
  if ((o.occ && o.occ > 0) || (o.wall && o.wall > 0)) {
    occ = new Uint8Array(W * H);
    fill(occ, R.occ, cam, 1);
  }
  // graticule: every degree (Europe, Channel) or every tenth of a degree (Normandy)
  const step = degW > 9 ? 5 : degW > 1.8 ? 1 : 0.1;
  const s = cam.w / W, vx0 = cam.x - cam.w / 2, vy0 = cam.y - (s * H) / 2;
  const gridX = new Uint8Array(W), gridY = new Uint8Array(H);
  if (o.grid !== false) {
    const toLon = (x: number) => (x / (2 ** 18 * 256)) * 360 - 180;
    const toLat = (y: number) => (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / (2 ** 18 * 256)))) * 180) / Math.PI;
    for (let i = 0; i < W; i++) {
      const a = toLon(vx0 + i * s), b = toLon(vx0 + (i + 1) * s);
      if (Math.floor(a / step) !== Math.floor(b / step)) gridX[i] = 1;
    }
    for (let j = 0; j < H; j++) {
      const a = toLat(vy0 + j * s), b = toLat(vy0 + (j + 1) * s);
      if (Math.floor(a / step) !== Math.floor(b / step)) gridY[j] = 1;
    }
  }
  const ou = o.occ ?? 0;
  const toLonX = (x: number) => ((vx0 + (x + 0.5) * s) / (2 ** 18 * 256)) * 360 - 180;
  const toLatY = (y: number) => (Math.atan(Math.sinh(Math.PI * (1 - (2 * (vy0 + (y + 0.5) * s)) / (2 ** 18 * 256)))) * 180) / Math.PI;
  const wu = o.wall ?? 0, wk = o.wallK ?? 1;
  // the Atlantic and Channel coast of occupied Europe: west of Jutland's east coast, or Norway (north of Skagen);
  // the Baltic and the Mediterranean are left out
  const onWall = (x: number, y: number) => {
    const lon = toLonX(x), lat = toLatY(y);
    if (o.wallBox) { const [a, b, c, d] = o.wallBox; if (lat < a || lat > b || lon < c || lon > d) return false; }
    if (!(lon < 8.7 || lat > 57.6) || (lat < 44.6 && lon > 5)) return false;
    return lat < 43 + wu * 21;
  };
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const i = y * W + x, d = dist[i];
      const grid = (gridX[x] && y % 2 === 0) || (gridY[y] && x % 2 === 0);
      let k: Col;
      if (land[i]) {
        if (d === 1) k = wu > 0 && occ && occ[i] && onWall(x, y) ? 'mw0' : 'mc0';
        else if (d === 2 && wk > 1 && wu > 0 && occ && occ[i] && onWall(x, y)) k = 'mw1';
        else {
          k = d === 2 ? 'ml3' : 'ml2';
          if (grid) k = 'mg1';
          if (ou > 0 && occ && occ[i]) {
            // the hatch arrives as a diagonal sweep from the east
            const reach = ou * (W + H) - ((W - x) + y * 0.4);
            if (reach > 0) k = (x + y) % 6 < 2 ? 'mo0' : d === 2 ? 'mo2' : 'mo1';
          }
        }
      } else {
        k = d === 1 ? 'ms4' : d === 2 ? 'ms3' : d <= 4 ? 'ms2' : SEA[1];
        if (grid && d > 2) k = 'mg0';
      }
      f.set(x, y, k);
    }
}

// a z18 camera from a centre and a width in degrees of longitude
export const degCam = (lat: number, lon: number, wDeg: number): GeoCam => {
  const [x, y] = ll(lat, lon);
  return { x, y, w: (wDeg / 360) * 2 ** 18 * 256 };
};
// screen (4K) position of a lat/lon for a camera
export const proj4k = (cam: GeoCam) => (lat: number, lon: number): [number, number] => {
  const [x, y] = ll(lat, lon);
  const s = 3840 / cam.w;
  return [1920 + (x - cam.x) * s, 1080 + (y - cam.y) * s];
};

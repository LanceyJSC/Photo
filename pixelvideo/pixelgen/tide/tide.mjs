// D-Day, "wall" line 1: Rommel's beach obstacles, "set just below the high tide line to rip the bottoms out of
// landing craft". A low camera on a Normandy beach looking out to sea through the obstacle belt: steel hedgehogs
// (Bundesarchiv 101I-719-0240-26, Pas-de-Calais), log stakes with Teller mines and log tripods (Bundesarchiv
// 101I-297-1716-28 shows them being put up), Element C ("Belgian gate") frames furthest out. The tide comes in
// (time-lapse), covers the outer rows, and a landing craft runs onto a hidden mined tripod.
// Mine blast: pixelfx dirt-explosion frames (its own renderer, via fxdump.mjs) recoloured as water and spray.
// Local time 0 = narration 68.9 s ("steel").
import fs from 'node:fs';
import { P, FXDIR, hash, clamp, smooth, fbm, bt, band, hsl, ramp, mix, canvas, loadFx, cli } from '../lib.mjs';

export const W = 560, H = 270, HZ = 64, F = 520, CX = W / 2;
// beach profile: elevation (m above mean sea level) at distance Z (m) from the back of the beach
const ZS = 34, B = 1 / 30, A0 = 0.8 + ZS * B;
const elev = (Z) => (Z < ZS ? 0.8 + (ZS - Z) * 0.08 : A0 - B * Z);
const ZC = 40, EY = 6.0;                             // camera: on top of the sea wall, eye 6 m above mean sea level
export const T0 = 68.9;
// tide, a time-lapse: low water until "set just below", up to just under high water by "rip"
export const tide = (s) => -3.2 + 3.15 * smooth(3.1, 5.2, s);

// ---------------------------------------------------------------- palettes: overcast morning, muted
const CLOUD = ramp(6, 214, 0.06, 0.44, 0.8, 14);
const SEA = ramp(8, 196, 0.1, 0.16, 0.64, 22);
const FOAM = ramp(3, 200, 0.05, 0.7, 0.9, 10);
const SANDW = ramp(6, 36, 0.16, 0.24, 0.56, 16);  // wet sand
const STEEL = ramp(4, 18, 0.22, 0.1, 0.34, 18);   // rusting angle iron
const WOOD = ramp(4, 32, 0.18, 0.13, 0.4, 20);    // weathered logs
const MINE = ramp(3, 90, 0.1, 0.12, 0.3, 10);     // Teller mine, field grey
const CRAFT = ramp(4, 200, 0.06, 0.16, 0.44, 12); // LCVP, navy grey
const SPRAY = ramp(5, 205, 0.06, 0.42, 0.92, 10);

const skyCol = (y) => { const v = clamp(y / HZ); const f = clamp(0.3 + v * 0.62) * 5, k = Math.floor(f); return mix(CLOUD[k], CLOUD[Math.min(5, k + 1)], f - k); };

// ---------------------------------------------------------------- the sea (dawn/bomb model, this camera)
const FIELDS = [[18, 0.32, 0.4, 2], [10, 0.2, -0.7, 3], [5.5, 0.12, 0.9, 4], [3, 0.07, -0.3, 5], [1.6, 0.04, 0.8, 6], [0.9, 0.02, -0.5, 7]]
  .map(([L, a, dir, s]) => ({ L, a, s, ca: Math.cos(dir), sa: Math.sin(dir), c: Math.sqrt((9.81 * L) / (2 * Math.PI)) }));
function seaH(X, Z, t, foot) {
  let h = 0;
  for (const Fd of FIELDS) {
    const att = 1 - smooth(Fd.L / 3, Fd.L * 1.1, foot); if (att <= 0) continue;
    const al = Z * Fd.ca + X * Fd.sa, ac = X * Fd.ca - Z * Fd.sa;
    h += Fd.a * att * (fbm((al + Fd.c * t) / Fd.L, ac / (Fd.L * 1.5), 3, Fd.s * 17) - 0.5) * 2;
  }
  return h;
}
function seaCol(x, y, t, hc) {
  const tn = (y - HZ + 0.5) / F, z = hc / tn, X = ((x - CX) / F) * z;
  const fx = z / F, fz = (z * z) / (F * hc), ex = Math.max(0.3, fx), ez = Math.max(0.3, fz);
  const sx = (seaH(X + ex, z, t, fz) - seaH(X - ex, z, t, fz)) / (2 * ex);
  const sz = (seaH(X, z + ez, t, fz) - seaH(X, z - ez, t, fz)) / (2 * ez);
  let nx = -sx, ny = 1, nz = -sz; const nl = Math.hypot(nx, ny, nz); nx /= nl; ny /= nl; nz /= nl;
  const th = Math.atan(tn), vy = -Math.sin(th), vz = Math.cos(th), dot = vy * ny + vz * nz, ry = vy - 2 * dot * ny;
  const Fr = 0.02 + 0.98 * (1 - clamp(-dot)) ** 5, skyRow = HZ - clamp(Math.asin(clamp(ry, -1, 1)) * F, 0, HZ - 1);
  return mix(hsl(196, 0.14, 0.12), skyCol(skyRow), clamp(Fr * 0.9));
}

// ---------------------------------------------------------------- obstacles
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const seg = (a, b, th, mat) => ({ a, b, th, mat });
function hedgehog(X, Z, yaw, size = 1) { // three 2 m beams of angle iron crossed at the middle, standing on three ends
  const ground = elev(Z), L = 2.0 * size, c = [X, ground + 0.62 * size, Z];
  // the standard axes turned so that (1,1,1) points up, then yawed
  const up = [1, 1, 1].map((v) => v / Math.sqrt(3)), out = [];
  const ax = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].map((e) => {
    // rotate e by R that takes up -> y axis: Rodrigues about k = up x y
    const k = [-up[2], 0, up[0]], kl = Math.hypot(...k), kn = k.map((v) => v / kl), cs = up[1], sn = kl;
    const kx = kn[1] * e[2] - kn[2] * e[1], ky = kn[2] * e[0] - kn[0] * e[2], kz = kn[0] * e[1] - kn[1] * e[0];
    const kd = kn[0] * e[0] + kn[1] * e[1] + kn[2] * e[2];
    const r = [0, 1, 2].map((i) => e[i] * cs + [kx, ky, kz][i] * sn + kn[i] * kd * (1 - cs));
    return [r[0] * Math.cos(yaw) - r[2] * Math.sin(yaw), r[1], r[0] * Math.sin(yaw) + r[2] * Math.cos(yaw)];
  });
  for (const v of ax) out.push(seg(c.map((q, i) => q - (v[i] * L) / 2), c.map((q, i) => q + (v[i] * L) / 2), 0.12, 'steel'));
  return { kind: 'hedgehog', X, Z, segs: out, mines: [] };
}
function stake(X, Z) { // a log ramp rising toward the sea, a prop under it, a Teller mine on the top end
  const g = elev(Z), top = [X, g + 1.9, Z + 2.6];
  return { kind: 'stake', X, Z, segs: [seg([X, g, Z], top, 0.26, 'wood'), seg([X, elev(Z + 1.9), Z + 1.9], [X, g + 1.35, Z + 1.85], 0.2, 'wood')], mines: [top] };
}
function tripod(X, Z) { // three logs leaning together, a mine at the apex
  const g = elev(Z), apex = [X, g + 2.3, Z];
  const legs = [0, 2.1, 4.2].map((a) => [X + Math.cos(a) * 1.0, elev(Z + Math.sin(a) * 1.0), Z + Math.sin(a) * 1.0]);
  return { kind: 'tripod', X, Z, segs: legs.map((l) => seg(l, apex, 0.24, 'wood')), mines: [[X, g + 2.42, Z]] };
}
function gate(X, Z) { // Element C: a 3 m steel frame facing the sea, braced behind
  const g = elev(Z), w = 1.5, h = 2.5, s = [];
  const p = (dx, dy, dz = 0) => [X + dx, g + dy, Z + dz];
  s.push(seg(p(-w, 0), p(-w, h), 0.14, 'steel'), seg(p(w, 0), p(w, h), 0.14, 'steel'), seg(p(-w, h), p(w, h), 0.14, 'steel'));
  s.push(seg(p(-w, 0.9), p(w, 0.9), 0.1, 'steel'), seg(p(-w, 0), p(w, h), 0.08, 'steel'), seg(p(-w, h), p(-w, 0, -2.2), 0.1, 'steel'), seg(p(w, h), p(w, 0, -2.2), 0.1, 'steel'));
  return { kind: 'gate', X, Z, segs: s, mines: [] };
}
export const OBST = [];
OBST.push(hedgehog(-4.6, ZC + 15, 0.5, 1.05));                           // the near one, left foreground
const rowAt = (Z, fn, gap, jit) => { const half = ((Z - ZC) * (W / 2)) / F + 6; for (let X = -half + rnd() * gap; X < half; X += gap * (0.8 + rnd() * 0.5)) OBST.push(fn(X + (rnd() - 0.5) * jit, Z + (rnd() - 0.5) * 3)); };
rowAt(76, (X, Z) => hedgehog(X, Z, rnd() * 6.28), 6.5, 2);
rowAt(100, stake, 4.2, 1);
rowAt(130, tripod, 5.5, 1.5);
rowAt(146, gate, 7.5, 1);
OBST.sort((a, b) => b.Z - a.Z);
// the landing craft's target: the tripod nearest the centre line
export const TARGET = OBST.filter((o) => o.kind === 'tripod').sort((a, b) => Math.abs(a.X - 1) - Math.abs(b.X - 1))[0];
export const HIT = 6.25;                                                   // "bottoms" 74.56 .. "out of" 75.2
const BLAST = loadFx(`${FXDIR}/dirt-explosion.bin`);

const proj = ([X, Y, Z]) => { const d = Z - ZC; return [CX + (X / d) * F, HZ + ((EY - Y) / d) * F, d]; };

// ---------------------------------------------------------------- frame
function blur(fr, r) { // box blur of a Buf's alpha, twice
  let a = new Float32Array(fr.w * fr.h); for (let i = 0; i < a.length; i++) a[i] = (fr.px[i] >>> 24) / 255;
  for (let pass = 0; pass < 2; pass++) {
    const b = new Float32Array(a.length);
    for (let j = 0; j < fr.h; j++) for (let i = 0; i < fr.w; i++) { let sum = 0, n = 0; for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) { const x = i + di, y = j + dj; if (x >= 0 && y >= 0 && x < fr.w && y < fr.h) { sum += a[y * fr.w + x]; n++; } } b[j * fr.w + i] = sum / n; }
    a = b;
  }
  return a;
}
export function render(s) {
  const t = s, hw = tide(s), cv = canvas(W, H), { put, blend, get } = cv;
  const hc = EY - hw;                                                       // camera height above the water
  const zWL = (A0 - hw) / B;                                                // the waterline, distance from the back
  // sky: low overcast
  for (let y = 0; y < HZ; y++) for (let x = 0; x < W; x++) {
    const v = y / HZ, n = fbm(x * 0.008 + t * 0.01, y * 0.05, 4, 21), n2 = fbm(x * 0.02, y * 0.09, 3, 23);
    put(x, y, CLOUD[band(clamp(0.3 + v * 0.62 - (n - 0.5) * 0.36 - (n2 - 0.5) * 0.12 * (1 - v)), 6, x, y, 0.4)]);
  }
  // beach and sea: each ray meets the water plane or the sand, whichever comes first
  const depthAt = new Float32Array(W * H).fill(1e9);
  for (let y = HZ; y < H; y++) {
    const tn = (y - HZ + 0.5) / F, dw = hc / tn;
    const dg = tn > B ? (A0 - B * ZC - EY) / (B - tn) : Infinity;
    for (let x = 0; x < W; x++) {
      const swash = Math.sin(t * 0.9 + x * 0.004) * 1.6 + (fbm(x * 0.02, t * 0.3, 2, 5) - 0.5) * 3;  // the edge runs up and back
      const dgx = dg, zG = ZC + dgx, X = ((x - CX) / F) * (dgx < dw ? dgx : dw);
      let c;
      if (dgx < dw && zG < zWL + swash) {
        // wet sand: ripples across the beach, sky sheen strongest near the water
        const fz = (dgx * dgx * tn) / (EY - elev(zG) + 0.001) / F;
        const wv = Math.sin((zG * 2.4 + (fbm(X * 0.08, zG * 0.05, 2, 29) - 0.5) * 9) ) * 0.5 + 0.5;  // ripple marks along the shore
        const rip = (wv - 0.5) * 0.45 * (1 - smooth(0.25, 0.9, fz)) * (0.5 + fbm(X * 0.1, zG * 0.1, 2, 27));
        const near = smooth(zWL - 30, zWL + swash, zG);
        const pool = fbm(X * 0.06, zG * 0.12, 3, 35) > 0.66;                                       // runnels and pools left by the tide
        let lum = 0.52 + rip * 0.35 + (fbm(X * 0.09, zG * 0.15, 3, 33) - 0.5) * 0.35 - near * 0.15;
        c = SANDW[band(clamp(lum), 6, x, y, 0.3)];
        if (pool) c = mix(skyCol(HZ - Math.min(HZ - 1, (y - HZ) * 0.5)), SANDW[1], 0.45);
        else c = mix(c, skyCol(HZ - Math.min(HZ - 1, (y - HZ) * 0.6)), 0.08 + near * 0.3);
        if (Math.abs(zG - (zWL + swash)) < 0.9 + dgx * 0.004) c = mix(c, FOAM[1], 0.7);      // the swash line
        depthAt[y * W + x] = dgx;
      } else {
        const zW = ZC + dw, depth = hw - elev(zW);
        c = seaCol(x, y, t, hc);
        const shallow = 1 - smooth(0, 3.5, depth);                                           // sand shows through
        c = mix(SEA[band(clamp(((c[0] * 0.3 + c[1] * 0.55 + c[2] * 0.15) / 255 - 0.06) / 0.55), 8, x, y, 0.28)], c, 0.25);
        c = mix(c, mix(SANDW[3], c, 0.35), shallow * 0.7);
        // surf: lines of broken water running in, densest just off the edge
        const off = zW - zWL;
        if (off > -2 && off < 60) {
          const wob = (fbm(X * 0.04, off * 0.05 + t * 0.1, 3, 37) - 0.5) * 0.9;
          const ph = (((off / 11 + t * 0.16 + wob) % 1) + 1) % 1, k = Math.floor(off / 11 + t * 0.16 + wob);
          const thick = 0.03 + 0.04 * (1 - off / 60);
          if (ph < thick && fbm(X * 0.09, k * 3.1, 3, 39) > 0.42) c = mix(c, FOAM[band(0.7 - off / 100, 3, x, y)], 0.9 - off / 80);
          else if (ph < thick * 4 && bt(x, y) < 0.3 * (1 - ph / (thick * 4)) && fbm(X * 0.3, k * 3.1, 2, 41) > 0.5) c = mix(c, FOAM[0], 0.6 * (1 - off / 60));
        }
        depthAt[y * W + x] = dw;
      }
      put(x, y, c);
    }
  }
  // obstacles, far to near; the parts under water are hidden, those just under show as dark shapes
  const matCol = (m, k) => (m === 'steel' ? STEEL : WOOD)[k];
  const drawSeg = (sg, haze) => {
    const pa = proj(sg.a), pb = proj(sg.b); if (pa[2] <= 0.5 || pb[2] <= 0.5) return;
    const len = Math.hypot(pb[0] - pa[0], pb[1] - pa[1]), n = Math.max(2, Math.ceil(len * 2));
    for (let i = 0; i <= n; i++) {
      const u = i / n, X = pa[0] + (pb[0] - pa[0]) * u, Y = pa[1] + (pb[1] - pa[1]) * u, d = pa[2] + (pb[2] - pa[2]) * u;
      const el = sg.a[1] + (sg.b[1] - sg.a[1]) * u, r = Math.max(0.5, (sg.th * F) / d / 2);
      const under = hw - el; if (under > 0.45) continue;
      const wetBand = el < -0.1 + 0.3;                                       // weed and wet below the high-water mark
      for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) for (let dx = -Math.ceil(r); dx <= Math.ceil(r); dx++) {
        if (dx * dx + dy * dy > r * r + 0.25) continue;
        const px = Math.round(X + dx), py = Math.round(Y + dy);
        if (px < 0 || py < 0 || px >= W || py >= H) continue;
        let k = r >= 1.2 && dy < -r * 0.35 ? 2 : r >= 1.5 && dy > r * 0.4 ? 0 : 1;
        if (wetBand && k > 0) k--;
        let c = mix(matCol(sg.mat, k), skyCol(HZ - 4), haze);
        if (under > 0) { blend(px, py, mix(c, hsl(196, 0.12, 0.14), 0.5), 0.55 - under); continue; }
        put(px, py, c);
      }
      // a broken reflection in the shallows below where the beam stands out of the water
      if (under < 0 && hw > elev(sg.a[2]) && i % 2 === 0) {
        const [rx, ry] = proj([X, 2 * hw - el, sg.a[2] + (sg.b[2] - sg.a[2]) * u]);
        const [, , dd] = proj(sg.a);
        if (ry < H && ry > HZ && hash(Math.round(rx), Math.round(ry), Math.floor(t * 6)) > 0.35) blend(Math.round(((pa[0] + (pb[0] - pa[0]) * u))), Math.round(ry), STEEL[0], 0.35);
      }
    }
  };
  const drawMine = (m, haze) => {
    const [x, y, d] = proj(m); if (hw - m[1] > 0.3) return;
    const w = Math.max(1, (0.34 * F) / d), h = Math.max(1, w * 0.42);
    for (let dy = -Math.ceil(h / 2); dy <= Math.ceil(h / 2); dy++) for (let dx = -Math.ceil(w / 2); dx <= Math.ceil(w / 2); dx++) {
      if ((dx / (w / 2 + 0.3)) ** 2 + (dy / (h / 2 + 0.3)) ** 2 > 1) continue;
      const c = mix(MINE[dy < 0 && w > 3 ? 2 : dy > 0 ? 0 : 1], skyCol(HZ - 4), haze);
      if (hw > m[1]) blend(x + dx, y + dy, c, 0.5); else put(x + dx, y + dy, c);
    }
  };
  const craftD = (s) => (s < 3.9 ? 1e9 : 240 - (240 - (TARGET.Z - ZC + 3)) * smooth(3.9, HIT, s) ** 0.85);
  const drawCraft = () => {
    if (s < 3.9) return;
    const d = s < HIT ? craftD(s) : TARGET.Z - ZC + 3, X = TARGET.X + 0.4 + (s < HIT ? (HIT - s) * 0.6 : 0);
    const after = Math.max(0, s - HIT), sink = smooth(0, 3, after) * 0.9, lift = after > 0 ? Math.sin(clamp(after / 0.6) * Math.PI) * 0.9 : 0;
    const bob = Math.sin(s * 2.1) * 0.08, base = hw + bob + lift - sink, tilt = smooth(0, 2, after) * 0.35;
    // bow-on: the ramp (3.1 m wide, 1.9 m above water), the sides angling back, a coxswain's armour at the stern
    const pts = (dx, dy) => proj([X + dx, base + dy + (dx * tilt) / 3, TARGET.Z + 3]);
    const [x0, yTop] = pts(-1.55, 1.9), [x1] = pts(1.55, 1.9), [, yW] = pts(0, 0);
    const haze = clamp(d / 1200);
    for (let y = Math.round(yTop); y <= Math.round(yW); y++) for (let x = Math.round(x0); x <= Math.round(x1); x++) {
      const u = (x - x0) / (x1 - x0), v = (y - yTop) / (yW - yTop + 0.01);
      let k = v < 0.12 ? 3 : u < 0.12 || u > 0.88 ? 1 : 2;
      if (v > 0.25 && v < 0.3 && u > 0.2 && u < 0.8) k = 1;                // ramp hinge line
      put(x, y + Math.round((u - 0.5) * tilt * 4), mix(CRAFT[k], skyCol(HZ - 4), haze));
    }
    // bow wave either side while under way
    if (s < HIT) for (let i = -4; i <= 4; i++) { const xx = Math.round(i < 0 ? x0 + i : x1 + i), a = 1 - Math.abs(Math.abs(i) - 2) / 3; if (hash(xx, Math.floor(s * 8)) < a) put(xx, Math.round(yW) - (Math.abs(i) < 2 ? 1 : 0), FOAM[2]); }
    return [(x0 + x1) / 2, yW, d];
  };
  for (const o of OBST) {
    const d = o.Z - ZC, haze = clamp(d / 900);
    if (!(o === TARGET && s >= HIT)) {                                     // once the mine goes off, the tripod is gone
      for (const sg of o.segs) drawSeg(sg, haze);
      for (const m of o.mines) drawMine(m, haze);
    }
    // the landing craft is drawn in its place in depth, just seaward of its target row
    if (o === TARGET) drawCraft();
  }
  // the blast: pixelfx dirt-explosion as a column of water and spray, then smoke from the craft
  if (s >= HIT) {
    const fi = Math.floor((s - HIT) * 30), [bx, by, bd] = proj([TARGET.X, hw, TARGET.Z + 1]);
    if (fi < BLAST.n) {
      const sc = (16 * F) / bd / 200, fr = BLAST.at(fi, Math.round(sc * 40) / 40);
      const ox = Math.round(bx - 130 * (fr.w / BLAST.w)), oy = Math.round(by - 206 * (fr.h / BLAST.h));
      // pixelfx's coverage, blurred so its round puffs merge into one body of water and spray, shaded top-lit
      const D = blur(fr, 2);
      const Dv = (i, j) => (i < 0 || j < 0 || i >= fr.w || j >= fr.h ? 0 : D[j * fr.w + i]);
      for (let j = 0; j < fr.h; j++) for (let i = 0; i < fr.w; i++) {
        const X = ox + i, Y = oy + j; if (Y > by + 2) continue;
        const d = Dv(i, j) + (fbm(X * 0.25, Y * 0.25 + s * 2, 2, 73) - 0.5) * 0.35;
        if (fi < 3 && Math.hypot(i - 130 * (fr.w / BLAST.w), (j - 206 * (fr.h / BLAST.h)) * 1.3) < 3 + fi * 3) { put(X, Y, fi === 0 ? [255, 250, 230] : [255, 214, 150]); continue; }
        if (d < 0.3) continue;
        const top = Dv(i, j) - Dv(i, j - 3), v = clamp(0.5 + top * 1.2 + (d - 0.6) * 0.3 - (j / fr.h) * 0.15);
        const fadeOut = 1 - smooth(26, 44, fi);                            // the spray falls back and is gone
        if ((d > 0.4 || bt(X, Y) < (d - 0.3) / 0.1) && bt(X + 1, Y + 2) < fadeOut * 1.01) put(X, Y, SPRAY[P.ditherIndex(v, 5, X, Y, 0.35)]);
      }
    }
    // white water spreading where the column falls back
    const age = s - HIT;
    if (age > 0.6) for (let dx = -40; dx <= 40; dx++) { const yy = Math.round(by + 1 + Math.abs(dx) * 0.05), a = (1 - Math.abs(dx) / (10 + age * 14)) * (1 - smooth(2, 6, age)); if (a > 0 && bt(bx + dx, yy) < a) put(bx + dx, yy, FOAM[1]); }
    // dark smoke from the wrecked craft: a column bent east by the wind, billowing
    if (age > 1.0) for (let y = Math.max(0, Math.round(by - 70)); y < by - 1; y++) for (let x = Math.round(bx - 90); x < bx + 12; x++) {
      const h = by - 3 - y, len = Math.min((age - 1.0) * 12, 60); if (h < 0 || h > len) continue;
      const cxl = bx - Math.pow(h, 1.3) * 0.35, r = 3.5 + h * 0.45, dx = (x - cxl) / r;
      const n = fbm(x * 0.15 + age * 0.8, y * 0.15 + age * 0.9, 3, 75);
      const d = 1 - dx * dx + (n - 0.5) * 1.3 - smooth(len - 8, len, h);
      if (d < 0.2) continue;
      const v = clamp(0.3 + (dx < 0 ? 0.1 : -0.05) + (n - 0.5) * 0.4 + h / 200);
      if (d > 0.35 || bt(x, y) < (d - 0.2) / 0.15) put(x, y, mix(ramp(4, 30, 0.05, 0.14, 0.42)[P.ditherIndex(v, 4, x, y, 0.35)], skyCol(40), 0.1));
    }
  }
  return cv;
}

// screen anchors for the labels drawn in Remotion (world pixels), and the high-tide line row
export function anchors() {
  // one of each kind, spread across the frame so the labels never sit on top of each other
  const pick = (k, x) => OBST.filter((o) => o.kind === k && o !== TARGET).sort((a, b) => Math.abs(a.X - x) - Math.abs(b.X - x))[0];
  const top = (o) => { let best = [0, 1e9]; for (const sg of o.segs) for (const p of [sg.a, sg.b]) { const q = proj(p); if (q[1] < best[1]) best = q; } return [Math.round(best[0]), Math.round(best[1])]; };
  const near = OBST.find((o) => o.Z === ZC + 15);
  const st = pick('stake', -10), tr = pick('tripod', 13);
  // the high-water mark: where the sea stands on the sand at the top of the tide
  const hw = tide(99), Zhw = hw > elev(ZS) ? ZS - (hw - 0.8) / 0.08 : (A0 - hw) / B;
  const tl = (Z) => Math.round(HZ + ((EY - elev(Z)) / (Z - ZC)) * F);
  return { hedgehog: top(near), stake: top(st), tripod: top(tr), gate: top(pick('gate', 2)), mine: proj(tr.mines[0]).slice(0, 2).map(Math.round), highTideRow: tl(Zhw), target: proj([TARGET.X, tide(9), TARGET.Z]).slice(0, 2).map(Math.round) };
}
if (process.argv[2] === 'anchors') fs.writeFileSync(process.argv[3], JSON.stringify(anchors()));
if (import.meta.url === `file://${process.argv[1]}`) cli(render, W, H);

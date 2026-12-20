// Opening shot, in detail: dawn on 6 June 1944, seen from inside a German casemate on the Normandy coast. A lookout
// with binoculars at the gun slit; a field telephone, a lantern, a tin mug and an ammunition box on the ledge; the
// beach obstacles at low tide; and on the horizon the invasion fleet, its warships firing.
import { C, HH, HW, Img, M, bayer, clamp01, fbm, hash, hex, mix, noise, pick, shade, vgrad } from './engine';

const H = (s: string) => hex(s);
// ---------------------------------------------------------------- colours
const SKY = ['#151a36', '#1e2547', '#2a3159', '#3b406b', '#545579', '#736784', '#967589', '#bb8585', '#d99a82', '#efb486', '#fbcf98'].map(H);
const SEA_FAR = H('#6a6378'), SEA_MID = H('#3b4a5c'), SEA_NEAR = H('#24343f');
const CONC = ['#121214', '#1b1b1e', '#252528', '#303033', '#3d3d40', '#4d4c4e', '#605e5d', '#77736d'].map(H);
const FIELDGREY = ['#141815', '#1d221e', '#272e29', '#323b35', '#3f4a42', '#536055', '#6e7b6d'].map(H);
const HELMET = ['#121614', '#1b211e', '#262e29', '#323c35', '#425046', '#5b6a5e', '#86948a'].map(H);
const SAND = ['#4d4040', '#665352', '#836a62', '#9d8173', '#b49482', '#c9a990'].map(H);
const BAG = ['#2a2318', '#3c3122', '#52432e', '#6a573c', '#806a4a', '#9a815a', '#b49a6e'].map(H);
const WOOD = ['#1e130c', '#2c1c11', '#3d2817', '#52361f', '#6a4628', '#845a33'].map(H);
const STEEL = ['#0e1012', '#181b1e', '#23272b', '#30353a', '#41474d', '#5a6168'].map(H);
const WARM = H('#ffb45a'), WARM2 = H('#ffd98f');

// ---------------------------------------------------------------- sky and clouds
export function sky(img: Img, hz: number, t: number, sunX: number, cy = 175, y0 = 0) {
  vgrad(img, 0, HW, y0, hz, SKY);
  // the glow where the sun is about to rise, a little to the right
  for (let y = hz - 140; y < hz; y++) for (let x = 0; x < HW; x++) {
    const d = Math.hypot((x - sunX) / 2.6, (y - hz) * 1.1) / 140;
    if (d < 1) { const q = Math.ceil((1 - d) * 5) / 5; if (bayer(x, y) < q * 0.9) img.blend(x, y, H('#ffd3a0'), q * 0.35); }
  }
  // a broken layer of stratocumulus, lit underneath from the east
  for (let y = Math.max(0, cy - 55); y < hz - 18; y++) {
    const band = clamp01(1 - Math.abs(y - cy) / 60);
    for (let x = 0; x < HW; x++) {
      const nx = (x + t * 2.2) / 150, ny = y / 38;
      const dn = fbm(nx, ny, 3, 4) * band;
      if (dn < 0.42) continue;
      const below = fbm(nx, (y + 3) / 38, 3, 4) * clamp01(1 - Math.abs(y + 3 - cy) / 60);
      const under = dn - below; // > 0 near the cloud's underside
      const sun = clamp01(1 - Math.abs(x - sunX) / 700);
      let l = 0.25 + sun * 0.35 + (under > 0.01 ? 0.35 : 0) + (dn - 0.42) * 0.4;
      if (y < cy - 25) l -= 0.15;
      const c = pick([H('#2a2c4c'), H('#3c3c5e'), H('#5a4f6d'), H('#8a6676'), H('#c38279'), H('#eaa77e'), H('#fbd29c')], l, x, y, 0.8);
      img.set(x, y, c);
    }
  }
  // a few thin streaks low on the horizon
  for (let k = 0; k < 7; k++) {
    const cy = hz - 30 + k * 4 + Math.round(hash(k, 1, 2) * 3), cx = hash(k, 2, 2) * HW, len = 120 + hash(k, 3, 2) * 220;
    for (let x = cx - len / 2; x < cx + len / 2; x++) {
      const u = (x - (cx - len / 2)) / len;
      if (Math.sin(u * Math.PI) < 0.25 && bayer(Math.round(x), cy) > 0.5) continue;
      img.set(x, cy, mix(img.get(x, cy), H('#f6c08e'), 0.45));
    }
  }
}

// ---------------------------------------------------------------- the sea
export function sea(img: Img, hz: number, y1: number, t: number, sunX: number) {
  for (let y = hz; y < y1; y++) {
    const u = (y - hz) / (y1 - hz);
    for (let x = 0; x < HW; x++) {
      let c = u < 0.25 ? mix(SEA_FAR, SEA_MID, u / 0.25) : mix(SEA_MID, SEA_NEAR, (u - 0.25) / 0.75);
      // banded rather than smooth
      c = pick([SEA_NEAR, mix(SEA_NEAR, SEA_MID, 0.5), SEA_MID, mix(SEA_MID, SEA_FAR, 0.5), SEA_FAR], 1 - u * 1.1, x, y, 0.7);
      img.set(x, y, c);
    }
  }
  // wave strokes: short dashes, longer and further apart nearer the shore; lit tops, dark troughs
  for (let y = hz + 2; y < y1; y += 1) {
    const u = (y - hz) / (y1 - hz);
    const every = Math.max(1, Math.round(1 + u * 5));
    if ((y - hz) % every) continue;
    const len = 2 + u * 16, gap = 10 + u * 50;
    const drift = t * (3 + u * 10);
    for (let c = -1; c < HW / gap + 1; c++) {
      if (hash(c, y, 5) < 0.35) continue;
      const x0 = c * gap + hash(c, y, 6) * gap + (drift % gap);
      const glint = clamp01(1 - Math.abs(x0 - sunX) / (90 + u * 160));
      const top = glint > 0.15 ? pick([H('#9a8590'), H('#d8a58c'), H('#ffd9a4'), H('#fff1cf')], glint, Math.round(x0), y, 0.6) : mix(SEA_FAR, H('#7f8aa0'), 0.6 - u * 0.3);
      for (let i = 0; i < len; i++) img.set(x0 + i, y, top);
      if (u > 0.3) for (let i = 1; i < len - 1; i++) img.set(x0 + i, y + 1, mix(SEA_NEAR, H('#000000'), 0.25));
    }
  }
  // the path of light on the water under the sunrise
  for (let y = hz + 1; y < y1; y++) {
    const u = (y - hz) / (y1 - hz);
    const half = 18 + u * 70;
    for (let x = sunX - half; x < sunX + half; x++) {
      if (hash(Math.round(x / 3), y, Math.floor(t * 4)) < 0.82 - u * 0.25) continue;
      img.set(x, y, pick([H('#c99289'), H('#f2bf90'), H('#ffe3ae')], 1 - Math.abs(x - sunX) / half, Math.round(x), y));
    }
  }
}

// ---------------------------------------------------------------- ships
type Part = [number, number, number, number, number?]; // x0 x1 y0 y1 (units of length/100, up from the waterline), tone
const PROF: Record<string, Part[]> = {
  bb: [[2, 100, 0, 5], [0, 4, 1.5, 5], [95, 100, 0, 6.5], [6, 95, 5, 6, 1], [70, 77, 6, 9], [77, 88, 7.3, 8.1], [60, 67, 7, 11], [67, 78, 9.3, 10.1],
    [47, 60, 6, 14], [49, 58, 14, 18, 1], [51, 56, 18, 23], [53, 54.3, 23, 34], [52, 57, 29, 30], [40, 46, 6, 18], [39.5, 46.5, 17.5, 19, 1], [30, 38, 6, 11], [33.6, 34.6, 11, 23],
    [22, 29, 7, 11], [12, 22, 9.3, 10.1], [12, 19, 6, 9], [2, 12, 7.3, 8.1]],
  cr: [[1, 100, 0, 5], [94, 100, 0, 6], [5, 94, 5, 6, 1], [72, 78, 6, 9], [78, 88, 7.1, 7.9], [62, 68, 7, 10.5], [68, 77, 8.8, 9.6], [50, 60, 6, 15], [53, 57, 15, 22], [54.5, 55.5, 22, 32],
    [42, 47, 6, 17], [34, 39, 6, 16], [26, 32, 6, 10], [28.5, 29.5, 10, 21], [16, 22, 6, 9], [7, 16, 7.1, 7.9]],
  dd: [[0, 100, 0, 6], [55, 100, 6, 8], [80, 86, 8, 11], [86, 95, 9, 9.8], [62, 72, 8, 15], [62, 72, 14, 16, 1], [66.5, 67.5, 16, 31], [44, 50, 6, 18], [32, 38, 6, 17], [20, 28, 6, 8, 1], [8, 14, 6, 9], [0, 8, 7, 7.8]],
  tr: [[0, 100, 0, 9], [96, 100, 9, 11], [0, 6, 9, 11], [30, 70, 9, 17], [40, 56, 17, 23], [44, 54, 22, 24, 1], [57, 63, 17, 27], [19.5, 20.5, 9, 34], [79.5, 80.5, 9, 34], [32, 38, 15, 18, 1], [62, 68, 15, 18, 1], [24, 28, 9, 12], [84, 88, 9, 12]],
  lst: [[0, 100, 0, 8], [0, 18, 8, 19], [3, 15, 19, 22, 1], [8, 9, 22, 33], [24, 36, 8, 11, 1], [40, 52, 8, 11], [56, 66, 8, 10.5, 1], [70, 84, 8, 11], [93, 100, 8, 10]],
};
export function ship(img: Img, kind: string, x: number, wl: number, L: number, base: C, rim: C, flip: boolean, t: number, fire: number) {
  const u = L / 100;
  const m = new M();
  for (const [a0, a1, b0, b1] of PROF[kind]) {
    const xa = flip ? x - a1 * u : x + a0 * u, xb = flip ? x - a0 * u : x + a1 * u;
    m.rect(Math.round(xa), Math.round(wl - b1 * u), Math.max(1, Math.round(xb) - Math.round(xa)), Math.max(1, Math.round(wl - b0 * u) - Math.round(wl - b1 * u)));
  }
  // flat silhouette with a lit rim on the side facing the sunrise (right) and along the tops
  for (let y = m.y0; y <= m.y1; y++) for (let xx = m.x0; xx <= m.x1; xx++) {
    if (!m.has(xx, y)) continue;
    let c = base;
    if (!m.has(xx + 1, y) || !m.has(xx, y - 1)) c = L > 60 ? rim : mix(base, rim, 0.5);
    img.set(xx, y, c);
  }
  // portholes and a boot-top line on bigger ships
  if (L > 90) {
    for (let i = 8; i < 92; i += 3) if (hash(i, Math.round(x), 4) < 0.6) img.set(flip ? x - i * u : x + i * u, wl - 3 * u, mix(base, rim, 0.35));
    img.hline(Math.min(x, x + (flip ? -L : L)) + 3, Math.max(x, x + (flip ? -L : L)) - 3, wl, mix(base, H('#000000'), 0.4));
  }
  // funnel smoke drifting away from the sun
  if (kind !== 'lst' && L > 30) {
    const fx = flip ? x - 43 * u : x + 43 * u, fy = wl - 19 * u;
    for (let k = 0; k < 6; k++) {
      const a = ((t * 0.3 + k / 6) % 1);
      const px = fx - a * 30 * u * 1.2, py = fy - a * 10 * u - 2, r = (1 + a * 5) * Math.max(0.5, u * 1.2);
      const al = Math.ceil((1 - a) * 3) / 3 * 0.85;
      for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (i * i + j * j <= r * r) img.blend(px + i, py + j, mix(base, H(i - j > r * 0.6 ? '#b8a0a4' : '#7d7286'), 0.55 + a * 0.2), al);
    }
  }
  // a broadside: flash at the turrets, a brown-grey cloud rolling out and up
  if (fire >= 0 && fire < 4 && (kind === 'bb' || kind === 'cr' || kind === 'dd')) {
    const gx = flip ? x - 88 * u : x + 88 * u, gy = wl - 8 * u;
    if (fire < 0.25) {
      const r = 3 + L * 0.06;
      for (let j = -r; j <= r; j++) for (let i = -r * 2; i <= r * 2; i++) {
        const dd = Math.hypot(i / 2, j) / r;
        if (dd < 1) img.set(gx + (flip ? -i : i) * 1, gy + j, dd < 0.35 ? H('#fffbe6') : dd < 0.7 ? H('#ffd46a') : H('#ff8a3a'));
      }
    }
    const a = fire / 4;
    for (let k = 0; k < 5; k++) {
      const r = (2 + a * 10 + k) * (L / 120);
      const px = gx + (flip ? -1 : 1) * (k * 4 + a * 12) * (L / 120), py = gy - a * 14 * (L / 120) - k * 2;
      for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) {
        if (i * i + j * j > r * r) continue;
        const lit = (i > 0 ? 0.2 : 0) + (j < 0 ? 0.2 : 0);
        const al = Math.ceil((1 - a * 0.85) * 3) / 3;
        img.blend(px + i, py + j, pick([H('#4a4252'), H('#6e6070'), H('#9a8088'), H('#c49a8e')], 0.3 + lit + (1 - a) * 0.2, Math.round(px + i), Math.round(py + j), 0.2), al);
      }
    }
  }
}
// a barrage balloon on its cable
export function balloon(img: Img, x: number, y: number, wl: number, s: number, c: C, rim: C) {
  for (let j = y + 3 * s; j < wl; j += 2) img.set(x + (j - y) * 0.05, j, mix(c, H('#8a8aa0'), 0.3));
  const m = new M().ell(x, y, 6 * s, 2.6 * s);
  m.poly([[x - 6 * s, y], [x - 9 * s, y - 3.5 * s], [x - 7.5 * s, y], [x - 9 * s, y + 3.5 * s]]);
  for (let yy = m.y0; yy <= m.y1; yy++) for (let xx = m.x0; xx <= m.x1; xx++) if (m.has(xx, yy)) img.set(xx, yy, !m.has(xx, yy - 1) || !m.has(xx + 1, yy) ? rim : c);
}
const FLEET = (() => {
  const out: { kind: string; x: number; row: number; L: number; flip: boolean; gun: number; bal: boolean }[] = [];
  const rows = [{ n: 22, L: 34 }, { n: 11, L: 80 }, { n: 4, L: 190 }];
  const kinds = [['tr', 'lst', 'tr', 'dd', 'lst', 'cr', 'tr'], ['tr', 'lst', 'dd', 'cr', 'lst', 'tr', 'bb'], ['bb', 'lst', 'cr', 'tr']];
  const sc: Record<string, number> = { bb: 1, cr: 0.85, dd: 0.6, tr: 0.75, lst: 0.62 };
  rows.forEach((r, ri) => {
    const span = (HW + 300) / r.n;
    for (let i = 0; i < r.n; i++) {
      const kind = kinds[ri][(i * 3 + ri) % kinds[ri].length];
      out.push({ kind, row: ri, x: i * span + hash(i, ri, 42) * span * 0.35 - 100, L: r.L * sc[kind] * (0.9 + hash(i, ri, 43) * 0.2), flip: hash(i, ri, 46) < 0.4, gun: hash(i, ri, 45) * 6, bal: (kind === 'lst' || kind === 'tr') && hash(i, ri, 44) < 0.6 });
    }
  });
  return out;
})();
export function fleet(img: Img, hz: number, t: number, n: number, fire: boolean, sc = 1) {
  const tones: [C, C][] = [[H('#5a5670'), H('#8c7c8e')], [H('#383a52'), H('#9a8090')], [H('#1f2232'), H('#c79884')]];
  const dy = [1, 5 * sc, 16 * sc];
  FLEET.forEach((s, i) => {
    if (hash(i, 7, 47) > n) return;
    const x = ((s.x - t * (0.6 + s.row * 0.8) + 100) % (HW + 300) + HW + 300) % (HW + 300) - 100;
    const wl = Math.round(hz + dy[s.row]);
    const L = s.L * sc;
    const [c, rim] = tones[s.row];
    if (s.bal) balloon(img, x + (s.flip ? -0.5 : 0.5) * L, wl - L * 0.5 - 8, wl - L * 0.12, Math.max(0.6, L / 60), c, rim);
    const per = 5 + s.gun;
    ship(img, s.kind, x, wl, L, c, rim, s.flip, t + i, fire && s.row > 0 ? (t + s.gun * 1.7) % per : -1);
    // a short wake and a dark reflection under the bigger ships
    if (s.row > 0) for (let k = 0; k < L * 0.8; k += 2) img.set((s.flip ? x - L * 0.1 - k : x + L * 0.1 + k), wl + 1, mix(c, SEA_MID, 0.5));
  });
}

// ---------------------------------------------------------------- the beach and its obstacles
export function hedgehog(img: Img, x: number, y: number, s: number, lightX: number) {
  // three steel angle-iron beams crossed: drawn as thick shaded bars
  const beams: [number, number, number, number][] = [[-9, -8, 9, 6], [9, -8, -9, 6], [0, -11, 0, 7]];
  for (const [a, b, c, d] of beams) {
    const m = new M().line(x + a * s, y + b * s, x + c * s, y + d * s, 2.4 * s);
    shade(img, m, { ramp: STEEL, light: [lightX, -0.6, 0.4], round: 2, outline: H('#07080a') });
  }
}
export function stake(img: Img, x: number, y: number, h: number) {
  const m = new M().line(x, y, x + h * 0.35, y - h, 3);
  shade(img, m, { ramp: WOOD, light: [0.8, -0.4, 0.4], round: 2 });
  const tm = new M().ell(x + h * 0.35, y - h - 1, 4, 2);
  shade(img, tm, { ramp: STEEL, light: [0.8, -0.6, 0.4], round: 2, spec: H('#8a9098') });
}
export function beach(img: Img, y0: number, y1: number, t: number, sunX: number) {
  for (let y = y0; y < y1; y++) for (let x = 0; x < HW; x++) {
    const u = (y - y0) / (y1 - y0);
    // wet sand near the water mirrors the sky; ripples run along the shore
    const rip = Math.sin(x * 0.08 + y * 0.9 + noise(x / 40, y / 8) * 3) > 0.7 ? 0.12 : 0;
    let c = pick(SAND, 0.15 + u * 0.75 + rip + (noise(x / 9, y / 4, 2) - 0.5) * 0.25, x, y, 0.8);
    if (u < 0.35) { const sheen = clamp01(1 - Math.abs(x - sunX) / 300) * (0.35 - u) * 2; if (sheen > 0) c = mix(c, H('#e7b08c'), sheen * 0.6); }
    img.set(x, y, c);
  }
  // the edge of the water: a lacy line of foam sliding up and back
  const sw = Math.sin(t * 0.8) * 2;
  for (let x = 0; x < HW; x++) {
    const ey = y0 + 2 + sw + Math.sin(x * 0.03 + t) * 1.5 + noise(x / 20, t * 0.5) * 2;
    img.set(x, ey, H('#d8dad6')); if (hash(x, 1, Math.floor(t * 3)) < 0.5) img.set(x, ey - 1, H('#a6b0b4')); if (hash(x, 2, Math.floor(t * 3)) < 0.3) img.set(x, ey + 1, H('#8f9a9c'));
  }
  // obstacle belts: stakes with mines, hedgehogs, then big hedgehogs close in
  for (let i = 0; i < 26; i++) stake(img, 10 + i * 38 + hash(i, 1, 3) * 12, y0 + 12 + hash(i, 2, 3) * 3, 15);
  for (let i = 0; i < 18; i++) hedgehog(img, 24 + i * 54 + hash(i, 4, 3) * 16, y0 + 30 + hash(i, 5, 3) * 3, 1, 0.8);
  for (let i = 0; i < 9; i++) hedgehog(img, 40 + i * 112 + hash(i, 6, 3) * 20, y0 + 50, 1.8, 0.8);
}

// ---------------------------------------------------------------- the casemate around us
function concrete(img: Img, m: M, lightFn: (x: number, y: number) => number) {
  for (let y = m.y0; y <= m.y1; y++) for (let x = m.x0; x <= m.x1; x++) {
    if (!m.has(x, y)) continue;
    // board-marked concrete: faint horizontal plank lines, blotchy stains, pitted aggregate
    const plank = y % 13 === 0 && noise(x / 30, y, 4) > 0.35 ? -0.12 : 0;
    const stain = (fbm(x / 60, y / 40, 9, 3) - 0.5) * 0.35;
    const pit = hash(x, y, 13) < 0.04 ? -0.12 : hash(x, y, 14) < 0.03 ? 0.08 : 0;
    img.set(x, y, pick(CONC, lightFn(x, y) + plank + stain + pit, x, y, 0.7));
  }
}
function crack(img: Img, x: number, y: number, n: number, seed: number, c: C) {
  let px = x, py = y;
  for (let i = 0; i < n; i++) { img.set(px, py, c); px += hash(i, seed, 1) < 0.5 ? 1 : 0; py += 1; if (hash(i, seed, 2) < 0.3) px -= 1; if (hash(i, seed, 3) < 0.15) { img.set(px + 1, py, c); } }
}
function sandbag(img: Img, cx: number, cy: number, w: number, h: number, seed: number, warm: number) {
  const m = new M().ell(cx, cy, w / 2, h / 2);
  shade(img, m, { ramp: BAG, light: [0.3 - warm * 0.8, -0.8, 0.5], round: h * 0.45, flat: 0.25,
    tex: (x, y) => (Math.sin((x + seed * 7) * 0.9 + y * 0.4) > 0.6 ? -0.5 : 0) + (hash(x, y, seed) - 0.5) * 0.6, outline: H('#1a140c') });
  // tied ends and a seam
  img.set(cx - w / 2 + 1, cy, H('#1a140c')); img.set(cx + w / 2 - 2, cy, H('#1a140c'));
  for (let i = -w / 2 + 4; i < w / 2 - 4; i += 2) img.set(cx + i, cy + h * 0.18, H('#3c3122'));
}
// a lit storm lantern; returns where its light comes from
function lantern(img: Img, x: number, y: number, t: number) {
  const fl = 0.9 + Math.sin(t * 17) * 0.05 + (hash(Math.floor(t * 9), 0, 5) - 0.5) * 0.08;
  img.glow(x, y - 14, 170 * fl, WARM, 0.35);
  img.glow(x, y - 14, 60, WARM2, 0.35);
  // base, glass, cage, cap, handle
  const base = new M().rect(x - 9, y - 6, 18, 6); shade(img, base, { ramp: STEEL, light: [-0.6, -0.6, 0.5], round: 3 });
  const glass = new M().ell(x, y - 15, 7, 9); shade(img, glass, { ramp: ['#8a4a1c', '#d27a2a', '#ffb24c', '#ffe08a', '#fff6d8'].map(H), light: [0, 0, 1], round: 6, flat: 0.6, outline: H('#5a3412') });
  img.rect(x - 1, y - 19, 3, 7, H('#fffbe8'));
  for (const dx of [-6, 0, 6]) img.vline(x + dx, y - 24, y - 6, H('#1c1d1f'));
  const cap = new M().poly([[x - 9, y - 24], [x + 9, y - 24], [x + 5, y - 30], [x - 5, y - 30]]); shade(img, cap, { ramp: STEEL, light: [-0.6, -0.6, 0.5], round: 3 });
  for (let a = 0; a <= Math.PI; a += 0.05) img.set(x + Math.cos(a) * 10, y - 30 - Math.sin(a) * 8, H('#26292c'));
}
function phone(img: Img, x: number, y: number) {
  // a field telephone: a wooden case with a hand crank and a black handset across the top
  const box = new M().rect(x, y - 26, 44, 26); shade(img, box, { ramp: WOOD, light: [-0.8, -0.5, 0.5], round: 4, tex: (xx, yy) => (Math.sin(yy * 1.7 + noise(xx / 8, yy / 2) * 4) > 0.8 ? -0.6 : 0) });
  img.hline(x + 2, x + 41, y - 14, H('#1a110a'));
  for (const bx of [x + 6, x + 36]) { const sc = new M().ell(bx, y - 20, 2, 2); shade(img, sc, { ramp: ['#6a5530', '#a88a4a', '#e0c070'].map(H), round: 2 }); }
  const hs = new M().line(x + 4, y - 31, x + 40, y - 31, 5); hs.ell(x + 5, y - 30, 5, 4); hs.ell(x + 39, y - 30, 5, 4);
  shade(img, hs, { ramp: ['#0b0b0c', '#18181a', '#26262a', '#3a3a40'].map(H), light: [-0.7, -0.7, 0.4], round: 3, spec: H('#7a7a84') });
  img.line(x + 44, y - 16, x + 52, y - 12, H('#1c1d1f')); const kn = new M().ell(x + 53, y - 11, 2.5, 2.5); shade(img, kn, { ramp: WOOD, round: 2 });
  // the cord, sagging off the ledge
  for (let i = 0; i < 40; i++) img.set(x - i, y - 4 + Math.sin(i / 40 * Math.PI) * 6, H('#141415'));
}
function mug(img: Img, x: number, y: number, t: number) {
  const m = new M().rect(x - 8, y - 18, 16, 18); shade(img, m, { ramp: ['#2a2f2a', '#3b453b', '#53634f', '#6f8268', '#93a58b'].map(H), light: [-0.8, -0.4, 0.5], round: 6, spec: H('#c2ceb8') });
  img.hline(x - 7, x + 6, y - 18, H('#1b1f1b'));
  for (let j = 0; j < 8; j++) { img.set(x + 9 + Math.round(Math.sin(j / 7 * Math.PI) * 4), y - 15 + j, H('#3b453b')); }
  // steam curling up
  for (let k = 0; k < 3; k++) for (let j = 0; j < 26; j++) {
    const a = ((t * 0.4 + k / 3) % 1);
    const yy = y - 20 - j - a * 10, xx = x - 3 + k * 3 + Math.sin(j * 0.25 + t * 2 + k) * 2.5;
    if (bayer(Math.round(xx), Math.round(yy)) < 0.35 + j / 60) continue;
    img.blend(xx, yy, H('#c8c4bc'), 0.5 - j / 60);
  }
}
function ammoBox(img: Img, x: number, y: number) {
  const m = new M().rect(x, y - 30, 70, 30); shade(img, m, { ramp: ['#1a1d14', '#262b1d', '#333a27', '#434b32', '#57603f'].map(H), light: [0.7, -0.5, 0.4], round: 3 });
  img.hline(x + 1, x + 68, y - 24, H('#141710'));
  for (const hx of [x + 8, x + 56]) { img.rect(hx, y - 29, 6, 3, H('#5d6368')); img.set(hx, y - 29, H('#8a9096')); }
  // stencilled marking (no legible words: bars and a number block)
  for (let i = 0; i < 26; i++) if (hash(i, 3, 9) < 0.75) img.set(x + 22 + i, y - 16, H('#a49c78'));
  for (let i = 0; i < 14; i++) if (hash(i, 4, 9) < 0.75) img.set(x + 28 + i, y - 12, H('#a49c78'));
}
// the lookout, from behind: helmet, collar, greatcoat, straps, arms up to the binoculars; backlit by the dawn
function lookout(img: Img, x: number, y: number, t: number) {
  const breathe = Math.sin(t * 1.3) * 0.8;
  const coat = new M();
  coat.poly([[x - 26, y + 34], [x + 26, y + 34], [x + 64, y + 52], [x + 84, y + 82], [x + 92, y + 240], [x - 92, y + 240], [x - 84, y + 82], [x - 64, y + 52]]);
  // arms: shoulder out to the elbow, up and in to the binoculars
  coat.line(x + 60, y + 62, x + 86, y + 26 + breathe, 30); coat.line(x + 86, y + 26 + breathe, x + 42, y + 6, 22);
  coat.line(x - 60, y + 62, x - 86, y + 26 + breathe, 30); coat.line(x - 86, y + 26 + breathe, x - 42, y + 6, 22);
  const tex = (xx: number, yy: number) => {
    // folds pulled from the shoulders and across the back
    const f1 = Math.sin((xx - x) * 0.11 + (yy - y) * 0.05) * 0.5 + Math.sin((xx - x) * 0.05 - (yy - y) * 0.09) * 0.5;
    return f1 * 0.7 + (hash(xx, yy, 3) - 0.5) * 0.3;
  };
  shade(img, coat, { ramp: FIELDGREY, light: [0.75, -0.55, -0.1], round: 16, flat: 0.15, tex, outline: H('#0a0c0b') });
  // rim of dawn light on the right shoulder and arm edges
  for (let yy = coat.y0; yy <= coat.y1; yy++) for (let xx = coat.x0; xx <= coat.x1; xx++) if (coat.has(xx, yy) && !coat.has(xx + 1, yy) && !coat.has(xx + 2, yy - 1) && xx > x) img.set(xx, yy, H('#9c8a7e'));
  // the dark green collar and a strip of neck
  const neck = new M().rect(x - 14, y + 14, 28, 22); shade(img, neck, { ramp: ['#5a3a2c', '#7c5240', '#9c6c54', '#b88870'].map(H), light: [0.6, -0.4, 0.2], round: 6 });
  const collar = new M().poly([[x - 30, y + 36], [x - 16, y + 26], [x + 16, y + 26], [x + 30, y + 36], [x + 24, y + 44], [x - 24, y + 44]]);
  shade(img, collar, { ramp: ['#121a14', '#1a261c', '#233426', '#2f4632'].map(H), light: [0.7, -0.5, 0.2], round: 5 });
  // Y-straps over the back, and the rifle sling across one shoulder
  for (const s of [-1, 1]) { const st = new M().line(x + s * 30, y + 46, x + s * 10, y + 150, 6); shade(img, st, { ramp: ['#120d09', '#1f160f', '#2e2116', '#3f2e1e'].map(H), light: [0.7, -0.5, 0.2], round: 2 }); }
  const st2 = new M().line(x + 10, y + 150, x, y + 240, 6); shade(img, st2, { ramp: ['#120d09', '#1f160f', '#2e2116', '#3f2e1e'].map(H), round: 2 });
  const sling = new M().line(x - 52, y + 54, x + 40, y + 200, 4); shade(img, sling, { ramp: ['#141009', '#231b11', '#33281a'].map(H), round: 2 });
  for (const yy of [y + 110, y + 170]) img.rect(x - 2 + (yy - y - 110) * 0.08, yy, 4, 4, H('#5a5f64'));
  // binoculars either side of the head
  for (const s of [-1, 1]) {
    const b = new M().rect(x + s * 36 - 7, y - 2, 14, 18);
    shade(img, b, { ramp: ['#08090a', '#121416', '#1d2023', '#2b2f33'].map(H), light: [0.8, -0.5, 0.2], round: 4, spec: H('#6a7078') });
    img.hline(x + s * 36 - 6, x + s * 36 + 5, y - 3, H('#d8a07a'));
  }
  // the helmet: dome, skirt flaring out over the ears and the back of the neck
  const hm = new M();
  hm.ell(x, y - 2, 34, 30);
  hm.poly([[x - 34, y - 2], [x + 34, y - 2], [x + 44, y + 22], [x + 38, y + 28], [x + 18, y + 24], [x, y + 22], [x - 18, y + 24], [x - 38, y + 28], [x - 44, y + 22]]);
  shade(img, hm, { ramp: HELMET, light: [0.7, -0.6, 0.25], round: 18, flat: 0.2, spec: H('#a7a093'), specAt: 0.9,
    tex: (xx, yy) => (hash(xx >> 1, yy >> 1, 21) - 0.5) * 0.5, outline: H('#090b0a') });
  // the ridge where the dome turns into the flared skirt, catching the light
  for (let i = -36; i <= 36; i++) { const yy = y + 10 + Math.abs(i) * 0.12 + (i * i) / 900; img.set(x + i, yy, H('#0d100e')); img.set(x + i, yy - 1, i > 0 ? H('#59665b') : H('#2e3830')); }
  // the air vent lug on the side
  img.rect(x + 27, y - 1, 3, 3, H('#5d6a5f'));
}

// ---------------------------------------------------------------- the whole picture
export type BunkerOpts = { fleet?: number; fire?: boolean; light?: number };
export function bunkerHD(img: Img, t: number, o: BunkerOpts = {}) {
  const hz = 262, sunX = 760;
  // what is seen through the slit
  sky(img, hz, t, sunX);
  sea(img, hz, 352, t, sunX);
  fleet(img, hz, t, o.fleet ?? 1, o.fire ?? true);
  beach(img, 352, 420, t, sunX);
  // the casemate: roof slab, splayed cheeks, sill; lit warm from the lantern on the left, cool from the slit
  const lamp = { x: 150, y: 382 };
  const opening = (y: number): [number, number] => {
    if (y < 104 || y > 404) return [HW, 0];
    const a = 60 + Math.max(0, 160 - y) * 1.1 + Math.max(0, y - 380) * 1.6;
    return [a, HW - a];
  };
  const wall = new M();
  for (let y = 0; y < HH; y++) { const [a, b] = opening(y); for (let x = 0; x < HW; x++) if (x < a || x >= b) wall.setp(x, y); }
  concrete(img, wall, (x, y) => {
    const [a, b] = opening(Math.max(105, Math.min(403, y)));
    // the inner faces of the slit catch the dawn; everything else is dark, warmed near the lantern
    const nearSlit = y >= 104 && y <= 404 ? clamp01(1 - Math.min(Math.abs(x - a), Math.abs(x - b)) / 40) * 0.45 : 0;
    const lampL = clamp01(1 - Math.hypot(x - lamp.x, y - lamp.y) / 320) * 0.55;
    return 0.12 + nearSlit + lampL + (y < 104 ? clamp01((y - 70) / 34) * 0.25 : 0);
  });
  // warm tint over the concrete near the lantern
  for (let y = 0; y < HH; y++) for (let x = 0; x < 420; x++) if (wall.has(x, y)) { const d = Math.hypot(x - lamp.x, y - lamp.y) / 360; if (d < 1) img.blend(x, y, WARM, (1 - d) * 0.22); }
  // the slab edge and the sill edge: a lit lip of concrete
  for (let x = 0; x < HW; x++) { img.set(x, 103, H('#6f6a64')); img.set(x, 102, H('#56524e')); }
  for (let x = 0; x < HW; x++) { const [a, b] = opening(404); if (x >= a - 30 && x < b + 30) { img.set(x, 405, H('#8a817a')); img.set(x, 406, H('#6c655f')); } }
  crack(img, 300, 0, 60, 1, H('#0e0e10')); crack(img, 690, 20, 70, 2, H('#0e0e10')); crack(img, 40, 200, 90, 3, H('#0e0e10')); crack(img, 900, 160, 120, 4, H('#0e0e10'));
  // the ledge surface (top of the sill) receding
  for (let y = 410; y < 440; y++) for (let x = 0; x < HW; x++) img.set(x, y, pick(CONC, 0.4 + clamp01(1 - Math.hypot(x - lamp.x, y - lamp.y) / 300) * 0.45 + (noise(x / 7, y / 3, 6) - 0.5) * 0.2, x, y));
  for (let x = 0; x < HW; x++) img.set(x, 440, H('#151517'));
  // the lookout stands at the slit (drawn before the bags so the bags sit in front of his coat)
  lookout(img, 470, 232, t);
  // sandbags stacked along the front of the sill
  const bags: [number, number, number][] = [];
  for (let i = 0; i < 12; i++) bags.push([40 + i * 80 + (i % 2) * 10, 452, i]);
  for (let i = 0; i < 11; i++) bags.push([80 + i * 80, 424, i + 20]);
  for (const [bx, by, s] of bags) sandbag(img, bx, by, 86, 34, s, clamp01(1 - Math.abs(bx - lamp.x) / 400));
  // the things on the ledge
  lantern(img, lamp.x, 412, t);
  phone(img, 210, 412);
  mug(img, 290, 412, t);
  ammoBox(img, 760, 412);
  // a field cap hanging on a hook on the right cheek
  const cap = new M().ell(880, 300, 16, 9); cap.poly([[864, 302], [896, 302], [900, 308], [860, 308]]);
  shade(img, cap, { ramp: FIELDGREY, light: [-0.6, -0.4, 0.5], round: 6 });
  img.rect(878, 286, 3, 6, H('#2a2a2c'));
  // a little dust drifting in the lantern light
  for (let k = 0; k < 14; k++) { const px = lamp.x - 120 + ((k * 53 + t * 6) % 240), py = 300 + ((k * 37 + t * 3) % 100); if (Math.hypot(px - lamp.x, py - lamp.y) < 150) img.set(px, py, H('#ffcf8a')); }
  void SEA_FAR;
}

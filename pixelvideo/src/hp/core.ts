// "Hand-placed" pixel engine. Every colour comes from one fixed palette; sprites are written out pixel by pixel as
// text grids; lamplight swaps a colour for its own lit version from the same palette, in clean steps. Nothing is
// noise, gradient or primitive shape unless it is meant to be.

export const W = 480;
export const H = 270;

// ---------------------------------------------------------------- the palette (night in Whitechapel)
export const PAL = {
  // sky, darkest at the top
  sky0: '#090a18', sky1: '#0e1124', sky2: '#141a33', sky3: '#1b2343', sky4: '#252f55', star: '#b9c2e6',
  moon: '#efe3bd', moonS: '#c8bd98', moonD: '#9d9479', halo1: '#2e3864', halo2: '#3a4676',
  // the far skyline, blue-black
  far0: '#0f1226', far1: '#161a33', far2: '#1e2442', farWin: '#9c7a46',
  // brick: shadow side drifts to violet, lit side to orange
  brk0: '#1e1119', brk1: '#2c161c', brk2: '#3b1d20', brk3: '#4e2724', brk4: '#6a3528', brk5: '#8f4b2e', brk6: '#b86a38',
  mor0: '#170d14', mor1: '#251620', mor2: '#3a2626',
  // stone (lintels, sills, kerbs) and slate
  stn0: '#1d1b27', stn1: '#2b2935', stn2: '#3d3a46', stn3: '#55505a', stn4: '#7a7076', stn5: '#a39488',
  sla0: '#0c0f1c', sla1: '#141a2c', sla2: '#1d253b', sla3: '#28324d',
  // wood and paint
  wd0: '#140c0d', wd1: '#21140f', wd2: '#321f15', wd3: '#4a2f1d', wd4: '#6a4428',
  grn0: '#0b1714', grn1: '#12251f', grn2: '#1b362c', grn3: '#284d3c', grn4: '#3d6b50',
  // window glass and warm light
  gl0: '#0b0f1d', gl1: '#131a2e', gl2: '#1f2a45', gl3: '#33416a',
  wm0: '#3a1a0e', wm1: '#6e2f12', wm2: '#b2541b', wm3: '#e58a2c', wm4: '#ffc45c', wm5: '#ffeaa6', wm6: '#fffbe6',
  cur0: '#3b1418', cur1: '#5c1f20', cur2: '#83302a',
  gold: '#c79a45', goldD: '#7c5a2a', cream: '#e8dcbc', creamD: '#b7aa8a',
  // street
  cb0: '#0b0b12', cb1: '#15151f', cb2: '#1f1f2c', cb3: '#2b2a3a', cb4: '#3d3a4c', cb5: '#5a5160', cb6: '#80705f',
  pv0: '#16151f', pv1: '#201f2b', pv2: '#2c2a37', pv3: '#3a3745', pv4: '#524b55', pv5: '#76695f',
  // iron
  ir0: '#07070c', ir1: '#121219', ir2: '#1e1e28', ir3: '#2f2f3c',
  // people
  out: '#07060b', skin0: '#5a3027', skin1: '#8b5442', skin2: '#c08465', skin3: '#e2ab84',
  hair0: '#1a100d', hair1: '#2f1d15', hair2: '#4d3020',
  nv0: '#0f1220', nv1: '#191e33', nv2: '#262d4a', nv3: '#38416a',
  mr0: '#24101a', mr1: '#3a1724', mr2: '#561f2e', mr3: '#7a2d38',
  sh0: '#3a1410', sh1: '#5e2216', sh2: '#8a3520', sh3: '#b24e2a',
  tw0: '#1b1916', tw1: '#2c2822', tw2: '#433b31', tw3: '#5e5243',
  wh0: '#6f6a6a', wh1: '#a8a29b', wh2: '#d9d2c4',
  fog: '#4a5578', fogW: '#8a6a52',
  // paper and parchment, ink, red (wax, stamps, pins)
  pa0: '#2a2218', pa1: '#4a3d2c', pa2: '#7a6a4e', pa3: '#a8956d', pa4: '#cdbb8e', pa5: '#e9dcb4',
  ink0: '#1a1420', ink1: '#3a2e3a', ink2: '#5a4a52',
  rd0: '#3a0d10', rd1: '#6e1418', rd2: '#a3221f', rd3: '#d6432c',
  // water on maps and the river
  sea0: '#0d1c2e', sea1: '#16304a', sea2: '#234866', sea3: '#386585', sea4: '#5a88a4',
  // the modern lab, cool and clean
  cy0: '#0d1f24', cy1: '#173a40', cy2: '#2a5c60', cy3: '#4b8a86', cy4: '#8fc4b4', cy5: '#d4efe4',
  // dogs, leather
  dg0: '#2a1a10', dg1: '#4a2c18', dg2: '#704424', dg3: '#9a6434', dg4: '#c08a52',
  // grass and leaves at dawn
  gr0: '#15201a', gr1: '#22331f', gr2: '#344a28', gr3: '#4f6834', gr4: '#748a48',
  // a pale dawn sky
  dw0: '#3a4664', dw1: '#566382', dw2: '#7f86a0', dw3: '#b2a7a8', dw4: '#d9bfa4',
  // Charles Booth's poverty-map colours (1889), from wealthy to lowest class
  // daylight in the country (Sweden, Kent): sky, cloud, haze, grass, falu red, white paint, granite, tile, sea,
  // hop bines, straw and chalk tracks, Kentish brick
  dsk0: '#4a78ad', dsk1: '#6390c0', dsk2: '#86abd2', dsk3: '#adc8e0', dsk4: '#d3e0e6',
  cl0: '#9fb0c4', cl1: '#c9d4df', cl2: '#eff2f1',
  hz0: '#6f8a9c', hz1: '#8aa1ad', hz2: '#a7b8bd',
  gd0: '#1f3519', gd1: '#2f4a22', gd2: '#46662d', gd3: '#5f8236', gd4: '#7f9e45', gd5: '#a8bd62',
  fr0: '#3e130f', fr1: '#5e1d15', fr2: '#7e281b', fr3: '#9c3824',
  wp0: '#8c8b84', wp1: '#bdbbb1', wp2: '#e6e4da',
  gt0: '#4f4949', gt1: '#706766', gt2: '#93867f', gt3: '#b6a79d',
  tl0: '#2e1b18', tl1: '#4c2a22', tl2: '#6b3b2c', tl3: '#8a5039',
  sd0: '#284e6c', sd1: '#386486', sd2: '#5683a4', sd3: '#93b5cb',
  hp0: '#1a2e16', hp1: '#2b4720', hp2: '#41682b', hp3: '#6b9240', hp4: '#b5cc78',
  st0: '#5c4c32', st1: '#806b47', st2: '#a8926a', st3: '#cdbb8f', st4: '#e3d6b0',
  kb0: '#4d261c', kb1: '#6e3626', kb2: '#8f4a33', kb3: '#ad6446',
  // D-Day: the campaign map (sea, land, coast ink, grid, occupied hatch, beach sand)
  ms0: '#1c3047', ms1: '#233b56', ms2: '#2c4866', ms3: '#3a5b7a', ms4: '#4d7090', mg0: '#30506e',
  ml0: '#8f8462', ml1: '#a99c75', ml2: '#c2b48a', ml3: '#d6c9a0', mc0: '#2a2419', mg1: '#b0a27a',
  mo0: '#8c3a2b', mo1: '#b4886a', mo2: '#c6a07d', mw0: '#e0402c', mw1: '#7a1e14',
  // D-Day: Channel sea and foam, ship grey, olive drab, British khaki, German field grey, concrete, overcast sky
  cs0: '#18252b', cs1: '#223239', cs2: '#2e4148', cs3: '#425a5e', cs4: '#62797a', fm0: '#8d9d9a', fm1: '#cdd6d1',
  sg0: '#15191d', sg1: '#232a30', sg2: '#343c43', sg3: '#4c555c', sg4: '#6d767b',
  od0: '#26271a', od1: '#383a24', od2: '#505232', od3: '#6c6e45', od4: '#8a8b5c',
  kh0: '#352c1e', kh1: '#4f432c', kh2: '#6a5a3b', kh3: '#86744f',
  fg0: '#272c2a', fg1: '#3b423e', fg2: '#555e57', fg3: '#717a71',
  cn0: '#2f2d2a', cn1: '#4a4741', cn2: '#67635a', cn3: '#878176', cn4: '#a59f92',
  oc0: '#4f5862', oc1: '#68717b', oc2: '#848c93', oc3: '#a3a9ad', oc4: '#c3c6c5',
  ws0: '#4a4436', ws1: '#6b624c', ws2: '#8c8064', ws3: '#ab9e7e',
  bY: '#e2b93b', bR: '#c0392b', bPk: '#d98c8c', bPu: '#7d4e86', bLb: '#7fa7cf', bDb: '#2b4a8c', bBk: '#141217',
} as const;
export type Col = keyof typeof PAL;

const hexRGB = (h: string) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)] as const;
export const RGB: Record<string, readonly [number, number, number]> = {};
for (const k of Object.keys(PAL)) RGB[k] = hexRGB((PAL as Record<string, string>)[k]);

// What each colour becomes when lamplight falls on it: one step warmer and brighter, inside the palette.
export const LIT: Partial<Record<Col, Col>> = {
  brk0: 'brk1', brk1: 'brk2', brk2: 'brk3', brk3: 'brk4', brk4: 'brk5', brk5: 'brk6',
  mor0: 'mor1', mor1: 'mor2', mor2: 'brk2',
  stn0: 'stn1', stn1: 'stn2', stn2: 'stn3', stn3: 'stn4', stn4: 'stn5',
  sla0: 'sla1', sla1: 'sla2', sla2: 'sla3', sla3: 'stn3',
  wd0: 'wd1', wd1: 'wd2', wd2: 'wd3', wd3: 'wd4',
  grn0: 'grn1', grn1: 'grn2', grn2: 'grn3', grn3: 'grn4',
  cb0: 'cb1', cb1: 'cb2', cb2: 'cb3', cb3: 'cb4', cb4: 'cb5', cb5: 'cb6',
  pv0: 'pv1', pv1: 'pv2', pv2: 'pv3', pv3: 'pv4', pv4: 'pv5',
  ir0: 'ir1', ir1: 'ir2', ir2: 'ir3',
  gl0: 'gl1', gl1: 'gl2', gl2: 'gl3',
  nv0: 'nv1', nv1: 'nv2', nv2: 'nv3', mr0: 'mr1', mr1: 'mr2', mr2: 'mr3', sh0: 'sh1', sh1: 'sh2', sh2: 'sh3',
  tw0: 'tw1', tw1: 'tw2', tw2: 'tw3', skin1: 'skin2', skin2: 'skin3', hair0: 'hair1', hair1: 'hair2',
  cur0: 'cur1', cur1: 'cur2', creamD: 'cream', goldD: 'gold',
  pa0: 'pa1', pa1: 'pa2', pa2: 'pa3', pa3: 'pa4', pa4: 'pa5',
  ink0: 'ink1', ink1: 'ink2', rd0: 'rd1', rd1: 'rd2', rd2: 'rd3',
  sea0: 'sea1', sea1: 'sea2', sea2: 'sea3', sea3: 'sea4',
  dg0: 'dg1', dg1: 'dg2', dg2: 'dg3', dg3: 'dg4', gr0: 'gr1', gr1: 'gr2', gr2: 'gr3', gr3: 'gr4',
  wh0: 'wh1', wh1: 'wh2',
};

// ---------------------------------------------------------------- the frame buffer: one palette key per pixel
export class Frame {
  c: (Col | null)[] = new Array(W * H).fill(null);
  lit = new Uint8Array(W * H);     // light level reached (0..3)
  nolight = new Uint8Array(W * H); // emissive / not to be relit
  ox = 0; oy = 0;
  set(x: number, y: number, k: Col, emissive = false) {
    x = Math.round(x + this.ox); y = Math.round(y + this.oy);
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    const i = y * W + x;
    this.c[i] = k; this.nolight[i] = emissive ? 1 : 0;
  }
  rect(x: number, y: number, w: number, h: number, k: Col, emissive = false) {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, k, emissive);
  }
  hline(x0: number, x1: number, y: number, k: Col) { for (let x = x0; x <= x1; x++) this.set(x, y, k); }
  vline(x: number, y0: number, y1: number, k: Col) { for (let y = y0; y <= y1; y++) this.set(x, y, k); }
  get(x: number, y: number): Col | null {
    x = Math.round(x + this.ox); y = Math.round(y + this.oy);
    if (x < 0 || y < 0 || x >= W || y >= H) return null;
    return this.c[y * W + x];
  }
}

// ---------------------------------------------------------------- sprites written as text
export type Sprite = { w: number; h: number; rows: string[]; key: Record<string, Col>; emissive?: string };
export const spr = (rows: string[], key: Record<string, Col>, emissive = ''): Sprite => ({ w: Math.max(...rows.map((r) => r.length)), h: rows.length, rows, key, emissive });

export function draw(f: Frame, s: Sprite, x: number, y: number, o: { flip?: boolean; swap?: Record<string, Col>; s?: number } = {}) {
  const sc = o.s ?? 1;
  for (let j = 0; j < s.h; j++) {
    const row = s.rows[j];
    for (let i = 0; i < row.length; i++) {
      const ch = row[i];
      if (ch === '.' || ch === ' ') continue;
      const k = (o.swap && o.swap[ch]) || s.key[ch];
      if (!k) continue;
      const em = (s.emissive ?? '').includes(ch);
      if (sc === 1) f.set(x + (o.flip ? s.w - 1 - i : i), y + j, k, em);
      else f.rect(x + (o.flip ? s.w - 1 - i : i) * sc, y + j * sc, sc, sc, k, em);
    }
  }
}

// deterministic hash in [0,1)
export const hash = (x: number, y: number, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};

// ---------------------------------------------------------------- light
// A lamp lights an ellipse in up to three clean steps; the border between steps is a single checkered row so the
// edge reads as soft without spraying dots across the picture.
export type Lamp = { x: number; y: number; rx: number; ry: number; steps?: number; soft?: boolean };
export function applyLight(f: Frame, lamps: Lamp[]) {
  for (const L of lamps) {
    const n = L.steps ?? 2;
    const x0 = Math.max(0, Math.floor(L.x - L.rx)), x1 = Math.min(W - 1, Math.ceil(L.x + L.rx));
    const y0 = Math.max(0, Math.floor(L.y - L.ry)), y1 = Math.min(H - 1, Math.ceil(L.y + L.ry));
    for (let y = y0; y <= y1; y++)
      for (let x = x0; x <= x1; x++) {
        const d = Math.hypot((x - L.x) / L.rx, (y - L.y) / L.ry);
        if (d >= 1) continue;
        const v = (1 - d) * n;               // 0..n
        let lv = Math.floor(v + 0.5);
        const frac = v + 0.5 - lv;
        if (L.soft && frac < 0.12 && (x + y) % 2 === 0) lv -= 1;   // the one checkered row at each step edge
        const i = y * W + x;
        if (lv > f.lit[i]) f.lit[i] = Math.min(3, lv);
      }
  }
  for (let i = 0; i < W * H; i++) {
    let k = f.c[i];
    if (!k || f.nolight[i]) continue;
    for (let s = 0; s < f.lit[i]; s++) k = (LIT[k] ?? k) as Col;
    f.c[i] = k;
  }
}

// ---------------------------------------------------------------- output, with optional see-through layers
export type Veil = { col: Col; alpha: (x: number, y: number) => number };
export function toRGBA(f: Frame, out: Uint8ClampedArray, veils: Veil[] = []) {
  for (let i = 0; i < W * H; i++) {
    const k = f.c[i] ?? 'sky0';
    let [r, g, b] = RGB[k];
    const x = i % W, y = (i / W) | 0;
    for (const v of veils) {
      const a = v.alpha(x, y);
      if (a <= 0) continue;
      const [vr, vg, vb] = RGB[v.col];
      r += (vr - r) * a; g += (vg - g) * a; b += (vb - b) * a;
    }
    out[i * 4] = r; out[i * 4 + 1] = g; out[i * 4 + 2] = b; out[i * 4 + 3] = 255;
  }
}
// fog and halos are laid in a few flat steps of transparency, never as a smooth gradient
export const steps = (a: number, n = 3) => Math.round(Math.max(0, Math.min(1, a)) * n) / n;

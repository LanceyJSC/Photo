// USS Satterlee (DD-626), Gleaves class: profile traced from US Navy Bureau of Ships photo 19-N-51146
// (off Boston, 22 Sept 1943, public domain). Coordinates are pixels of the 500 px reference: bow x 22,
// stern x 478, waterline y 186.7 (106 m overall). Tones: 1 upper hull/superstructure (haze grey),
// 2 lower hull band (dark), 3 dark fittings (director, radar, gun ports).
const R = (x0, x1, y0, y1, tone = 1) => ({ poly: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], tone });
const Pg = (pts, tone = 1) => ({ poly: pts, tone });
export const DD_SHAPES = [
  Pg([[22, 161], [100, 165], [203, 166], [203, 171], [310, 173], [478, 176], [478, 186.7], [30, 186.7]]),
  Pg([[80, 165], [80, 155], [86, 150], [108, 150], [108, 165]]), R(77, 86, 153.5, 155.5),          // mount 51
  R(106, 140, 157, 166), Pg([[118, 157], [118, 147], [123, 142], [138, 142], [138, 157]]), R(108, 118, 144.5, 146.2), // mount 52
  R(140, 186, 140, 166), R(148, 183, 130, 140), R(163, 180, 123, 130, 3), R(167, 176, 114, 123, 3), // bridge, director, radar
  R(190, 193.6, 70, 166), R(184, 199, 86, 87.6), R(186, 197, 100, 101.6),                           // foremast and yards
  Pg([[206, 166], [206, 124], [221, 122], [222, 166]]),                                             // forward funnel
  Pg([[268, 166], [268, 131], [282, 129], [283, 166]]),                                             // after funnel
  R(222, 268, 160, 166), R(230, 252, 157.5, 160.5, 3),                                               // torpedo tubes
  R(283, 400, 162, 173), R(331, 333.6, 120, 163),                                                    // after deckhouse, mainmast
  Pg([[368, 162], [368, 153], [394, 153], [398, 158], [398, 162]]), R(396, 406, 154.5, 156.2),      // mount 53
  Pg([[404, 173], [404, 164], [424, 164], [427, 169], [427, 173]]),                                 // mount 54
  R(452, 476, 168, 176),
];
// gun mounts (centre of the gunhouse) for muzzle flashes
export const DD_GUNS = [[94, 156], [128, 148], [382, 157], [415, 168]];
const inAny = (X, Y) => DD_SHAPES.some((sh) => { const xs = sh.poly.map((q) => q[0]); return Math.max(...xs) - Math.min(...xs) > 6 && inPoly(X, Y, sh.poly); });
const inPoly = (x, y, p) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) { const [xi, yi] = p[i], [xj, yj] = p[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
// rasterise at L pixels long: 4x4 samples per pixel, a pixel is set when >= 40% covered
export function ddSprite(L) {
  const s = L / 456, WL = 186.7, top = 68, h = Math.ceil((WL - top) * s), w = L + 1;
  const m = new Uint8Array(w * h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const cnt = [0, 0, 0, 0];
    for (let sy = 0; sy < 4; sy++) for (let sx = 0; sx < 4; sx++) {
      const X = 22 + (i + (sx + 0.5) / 4) / s, Y = WL - h / s + (j + (sy + 0.5) / 4) / s;
      let tone = 0;
      for (const sh of DD_SHAPES) if (inPoly(X, Y, sh.poly)) tone = sh.tone === 1 && Y > 180 ? 2 : sh.tone;
      cnt[tone]++;
    }
    const cov = 16 - cnt[0];
    if (cov >= 6) m[j * w + i] = cnt[3] >= 4 ? 3 : cnt[2] >= cnt[1] ? 2 : 1;
  }
  // masts and yards thinner than a pixel: one-pixel lines at their centre
  for (const sh of DD_SHAPES) {
    const xs = sh.poly.map((q) => q[0]), ys = sh.poly.map((q) => q[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    if (sh.poly.length !== 4) continue;
    if ((x1 - x0) * s < 1.2) { const i = Math.round(((x0 + x1) / 2 - 22) * s); for (let j = Math.round(h - (WL - y0) * s); j < Math.round(h - (WL - y1) * s); j++) { for (const k of [i - 1, i + 1]) if (k >= 0 && k < w && m[j * w + k] && !m[(j) * w + i]) {} if (j >= 0) m[j * w + i] = 1; } for (const k of [i - 1, i + 1]) for (let j = 0; j < h; j++) if (j < Math.round(h - (WL - 160) * s) && k >= 0 && k < w && m[j * w + k] === 1 && !inAny(22 + (k + 0.5) / s, WL - h / s + (j + 0.5) / s)) m[j * w + k] = 0; }
    else if ((y1 - y0) * s < 1.2) { const j = Math.round(h - (WL - (y0 + y1) / 2) * s); for (let i = Math.round((x0 - 22) * s); i <= Math.round((x1 - 22) * s); i++) if (i >= 0 && i < w && j >= 0) m[j * w + i] = 1; }
  }
  const map = ([X, Y]) => [Math.round((X - 22) * s), Math.round(h - (WL - Y) * s)];
  return { w, h, m, guns: DD_GUNS.map(map) };
}

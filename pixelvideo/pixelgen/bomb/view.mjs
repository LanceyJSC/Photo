import fs from 'node:fs';
import { renderWorld, png, WW, H } from './bomb.mjs';
const [t, cx, cy, w, out] = process.argv.slice(2).map((v, i) => (i < 4 ? +v : v));
const img = renderWorld(t), h = Math.round(w * 9 / 16), o = new Uint8ClampedArray(w * h * 3);
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) for (let k = 0; k < 3; k++) o[(y * w + x) * 3 + k] = img[((y + cy) * WW + x + cx) * 3 + k];
fs.writeFileSync(out, png(o, w, h, Math.round(1280 / w)));

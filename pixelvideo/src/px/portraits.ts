// Head-and-shoulders portraits in oval frames, painted at a size where a face can be read. These are respectful,
// generic likenesses in period dress, not attempts at photographs.
import { Px, R, Ramp, hash } from './engine';

export type Sitter = {
  skin?: number;            // skin shade offset
  hair: Ramp; hairL: number;
  hat?: 'bonnet' | 'none' | 'cap' | 'bowler';
  hatR?: Ramp;
  dress: Ramp; shawl?: Ramp;
  beard?: boolean; age?: number; // 0 young .. 1 older (lines, greyer)
};

export const FIVE: Sitter[] = [
  { hair: R.wood, hairL: 3, hat: 'bonnet', hatR: R.wool, dress: R.wool, shawl: R.tweed, age: 0.8 },   // Mary Ann Nichols
  { hair: R.wood, hairL: 2, hat: 'none', dress: R.skirt, shawl: R.shawl, age: 0.7 },                  // Annie Chapman
  { hair: R.wood, hairL: 1.5, hat: 'bonnet', hatR: R.ink, dress: R.ink, shawl: R.wool, age: 0.5 },     // Elizabeth Stride
  { hair: R.wood, hairL: 2.5, hat: 'bonnet', hatR: R.wool, dress: R.wool, shawl: R.green, age: 0.6 },  // Catherine Eddowes
  { hair: R.glow, hairL: 3.2, hat: 'none', dress: R.shawl, shawl: R.skirt, age: 0 },                  // Mary Jane Kelly
];
export const LUSK: Sitter = { hair: R.tweed, hairL: 3, hat: 'none', dress: R.wool, beard: true, age: 0.6 };

// cx = centre of the face, top = top of the frame; frame is about 96x124 art pixels
export function portrait(p: Px, cx: number, top: number, s: Sitter, o: { frame?: Ramp; alpha?: number } = {}) {
  cx = Math.round(cx); top = Math.round(top);
  const fw = 33, fh = 43; // oval half-sizes
  const cy = top + fh + 2;
  p.d = 0.5;
  // gilt frame
  for (let y = -fh - 6; y <= fh + 6; y++)
    for (let x = -fw - 6; x <= fw + 6; x++) {
      const e = (x * x) / ((fw + 6) * (fw + 6)) + (y * y) / ((fh + 6) * (fh + 6));
      const inner = (x * x) / (fw * fw) + (y * y) / (fh * fh);
      if (e > 1 || inner <= 1) continue;
      const sh = (-x - y) / (fw + fh);
      p.set(cx + x, cy + y, o.frame ?? R.glow, 2.4 + sh * 1.6 + (inner < 1.08 ? -1 : 0) + (hash(x, y, 5) < 0.1 ? 0.6 : 0));
    }
  // background inside the oval: dark, warmer at the top
  const inside = (x: number, y: number) => (x * x) / (fw * fw) + (y * y) / (fh * fh) <= 1;
  // a pale studio backdrop, like a carte-de-visite photograph, darker towards the edge
  for (let y = -fh; y <= fh; y++) for (let x = -fw; x <= fw; x++) if (inside(x, y)) {
    const e = Math.sqrt((x * x) / (fw * fw) + (y * y) / (fh * fh));
    p.set(cx + x, cy + y, R.paper, 3.6 - e * 1.6 - (y > 10 ? 0.4 : 0) + (x < -6 ? 0.3 : 0));
  }
  const pen = (x: number, y: number, r: Ramp, l: number) => { if (inside(x, y - 2)) p.set(cx + x, cy + y - 2, r, l); };
  const sk = s.skin ?? 0, age = s.age ?? 0.4;
  const F = -4; // face centre y (relative)
  // shoulders and dress
  for (let y = 22; y <= fh + 2; y++) {
    const half = 20 + (y - 22) * 0.9;
    for (let x = -Math.round(half); x <= Math.round(half); x++) pen(x, y, s.dress, 2.6 + (x < -8 ? 0.6 : 0) - (x > 10 ? 0.6 : 0));
  }
  if (s.shawl) for (let y = 20; y <= fh + 2; y++) {
    const half = 21 + (y - 20) * 1.0;
    for (let x = -Math.round(half); x <= Math.round(half); x++) {
      const v = Math.abs(x) > 6 + (y - 20) * 0.35; // a V opening at the front
      if (v) pen(x, y, s.shawl, 3 + (x < 0 ? 0.6 : -0.3) + ((x + y) % 5 === 0 ? -0.6 : 0));
    }
  }
  // collar
  for (let x = -6; x <= 6; x++) pen(x, 21, s.beard ? R.chalk : s.dress, s.beard ? 4 : 3.6);
  // neck
  for (let y = 10; y <= 21; y++) for (let x = -5; x <= 5; x++) pen(x, y, R.skin, 3.4 + sk - (x > 2 ? 0.6 : 0));
  // face: an egg shape, lit from the left
  for (let y = -17; y <= 13; y++)
    for (let x = -12; x <= 12; x++) {
      const yy = y < 0 ? y / 17 : y / 13.5;
      const half = 11 * Math.sqrt(Math.max(0, 1 - yy * yy)) * (y > 3 ? 1 - (y - 3) * 0.04 : 1);
      if (Math.abs(x) > half) continue;
      const lit = 4.6 + sk - (x > 4 ? (x - 4) * 0.18 : 0) - (x < -9 ? 0.5 : 0) - (y > 8 ? 0.4 : 0);
      pen(x, F + y, R.skin, lit);
    }
  // ears
  pen(-12, F + 0, R.skin, 3.6 + sk); pen(-12, F + 1, R.skin, 3.6 + sk); pen(12, F + 0, R.skin, 3 + sk); pen(12, F + 1, R.skin, 3 + sk);
  // brows, eyes, nose, mouth
  for (const ex of [-5, 5]) {
    for (let i = -2; i <= 2; i++) pen(ex + i, F - 5, s.hair === R.glow ? R.wood : s.hair, Math.max(1, s.hairL - 1));
    pen(ex - 1, F - 2, R.chalk, 4.4); pen(ex, F - 2, R.ink, 0.5); pen(ex + 1, F - 2, R.ink, 1);
    pen(ex - 1, F - 3, R.skin, 3.6 + sk); pen(ex, F - 3, R.skin, 3.6 + sk);
  }
  for (let j = 0; j < 6; j++) pen(1, F - 1 + j, R.skin, 3.8 + sk);
  pen(0, F + 5, R.skin, 3.2 + sk); pen(2, F + 5, R.skin, 3.2 + sk);
  for (let i = -3; i <= 3; i++) pen(i, F + 9, R.shawl, i === 0 ? 3.4 : 4.2);
  for (let i = -2; i <= 2; i++) pen(i, F + 10, R.shawl, 4.6);
  pen(-4, F + 4, R.skin, 4.6 + sk - 0.8); // cheek line
  if (age > 0.5) { pen(-7, F + 4, R.skin, 3.8 + sk); pen(7, F + 4, R.skin, 3.2 + sk); pen(-4, F + 8, R.skin, 3.8 + sk); pen(4, F + 8, R.skin, 3.6 + sk); }
  if (s.beard) {
    for (let y = 3; y <= 16; y++) for (let x = -11; x <= 11; x++) {
      const half = 11 - Math.max(0, y - 9) * 1.1;
      if (Math.abs(x) > half || (y < 8 && Math.abs(x) < 5 && y > 5)) continue;
      if (y >= 7 && y <= 9 && Math.abs(x) <= 3) continue;
      pen(x, F + y, s.hair, s.hairL + (x < 0 ? 0.4 : -0.3) + ((x + y) % 3 === 0 ? -0.6 : 0));
    }
  }
  // hair
  for (let y = -21; y <= 2; y++)
    for (let x = -14; x <= 14; x++) {
      const top = s.beard ? (x * x) / 196 + ((y + 9) * (y + 9)) / 150 <= 1 : (x * x) / 225 + ((y + 7) * (y + 7)) / 190 <= 1;
      if (!top) continue;
      const onFace = y > -12 && Math.abs(x) < 10 - (y + 12) * 0.1;
      if (onFace) continue;
      const parting = (s.beard ? x === -2 : x === 0) && y < -12;
      pen(x, F + y, s.hair, s.hairL + (x < 0 ? 0.5 : -0.3) - (parting ? 1 : 0) + (((x + y * 2) & 3) === 0 ? -0.5 : 0) + age * (s.hair === R.tweed ? 1.2 : 0));
    }
  // hat
  if (s.hat === 'bonnet') {
    const hr = s.hatR ?? R.wool;
    for (let y = -26; y <= 6; y++) for (let x = -17; x <= 15; x++) {
      const out = (x * x) / 289 + ((y + 8) * (y + 8)) / 380 <= 1;
      const face = y > -14 && x > -11 && x < 12;
      if (!out || face) continue;
      pen(x, F + y, hr, 2.4 + (x < 0 ? 0.6 : -0.2) + (y < -22 ? 0.6 : 0) + ((y & 3) === 0 ? -0.4 : 0));
    }
    // ribbon tied under the chin
    for (let y = 6; y <= 14; y++) { pen(-11 + Math.round((y - 6) * 0.9), F + y, hr, 3.4); pen(12 - Math.round((y - 6) * 1.1), F + y, hr, 3); }
    pen(0, F + 15, hr, 3.6); pen(-1, F + 16, hr, 3.2); pen(1, F + 16, hr, 3.2);
  }
}

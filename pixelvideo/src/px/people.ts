// Victorian people drawn pixel by pixel: about 46-52 px tall on the 640x360 canvas, outlined, with a walk cycle.
import { Px, R, Ramp, bayer } from './engine';

type Pen = (x: number, y: number, r: Ramp, l: number) => void;

// Draw a figure with a 1-px dark outline: first the silhouette shifted four ways in the outline colour, then the figure.
function outlined(p: Px, draw: (pen: Pen) => void, alpha = 1, silhouette = false) {
  if (alpha <= 0.1) return;
  if (silhouette) {
    // a silhouette fades by lifting toward the mist behind it, in flat steps, never by dissolving into dots
    const lv = alpha >= 1 ? -1 : Math.round((1 - alpha) * 3) * 0.9 + 0.6;
    draw((x, y) => { if (lv < 0) p.set(x, y, R.wool, 0.6); else p.set(x, y, R.fog, lv); });
    return;
  }
  const fade = (x: number, y: number) => alpha >= 1 || bayer(x, y) < alpha;
  const off: [number, number][] = [[-1, 0], [1, 0], [0, -1], [0, 1]];
  for (const [dx, dy] of off)
    draw((x, y, _r, _l) => { if (fade(x + dx, y + dy)) p.set(x + dx, y + dy, R.wool, 0); });
  draw((x, y, r, l) => {
    if (!fade(x, y)) return;
    p.set(x, y, r, l);
  });
}

function seg(pen: Pen, x0: number, y0: number, x1: number, y1: number, w: number, r: Ramp, l: number, shade = true) {
  const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1);
  for (let s = 0; s <= n; s++) {
    const x = Math.round(x0 + ((x1 - x0) * s) / n), y = Math.round(y0 + ((y1 - y0) * s) / n);
    for (let k = 0; k < w; k++) pen(x - (w >> 1) + k, y, r, shade && k === 0 ? l - 1 : l);
  }
}

export type WomanLook = { skirt: Ramp; shawl: Ramp; hat: 'bonnet' | 'bun' | 'scarf'; basket?: boolean; hair?: number };
export type ManLook = { coat: Ramp; hat: 'bowler' | 'top' | 'cap' | 'helmet'; lantern?: boolean; beard?: boolean };

export const WOMEN: WomanLook[] = [
  { skirt: R.skirt, shawl: R.shawl, hat: 'bonnet' },
  { skirt: R.wool, shawl: R.tweed, hat: 'bun' },
  { skirt: R.brick2, shawl: R.green, hat: 'scarf', basket: true },
  { skirt: R.tweed, shawl: R.shawl, hat: 'bun' },
  { skirt: R.green, shawl: R.wool, hat: 'bonnet' },
];
export const MEN: ManLook[] = [
  { coat: R.tweed, hat: 'cap' },
  { coat: R.wool, hat: 'bowler', beard: true },
  { coat: R.brick2, hat: 'cap' },
  { coat: R.wool, hat: 'top' },
  { coat: R.green, hat: 'bowler' },
];

// x,y = feet; dir = 1 faces right, -1 left; phase advances one stride per 2*PI
export function woman(p: Px, x: number, y: number, look: WomanLook, dir: 1 | -1, phase: number, alpha = 1) {
  x = Math.round(x); y = Math.round(y);
  const bob = Math.round(Math.abs(Math.sin(phase)) * 1);
  const sway = Math.sin(phase) * 1.6;
  const X = (dx: number) => x + dx * dir;
  outlined(p, (pen) => {
    const Y = y - bob;
    // boots peeping under the hem
    const step = Math.sin(phase);
    pen(X(Math.round(step * 3) + 1), y - 1, R.wool, 1); pen(X(Math.round(step * 3) + 2), y - 1, R.wool, 1);
    pen(X(Math.round(-step * 3)), y - 1, R.wool, 1);
    // skirt: a bell from the waist to the hem, with fold lines
    for (let j = 0; j <= 21; j++) {
      const yy = Y - 2 - j;
      const half = 4 + (21 - j) * 0.27;
      const shift = (sway * (21 - j)) / 21;
      for (let i = Math.round(-half + shift); i <= Math.round(half + shift); i++) {
        const fold = (i + 40) % 4 === 0 && j < 18;
        const l = 3 + (i * dir > 1 ? 1 : 0) - (fold ? 1 : 0) - (j < 2 ? 1 : 0);
        pen(X(i), yy, look.skirt, l);
      }
    }
    // bodice
    for (let j = 0; j < 11; j++) for (let i = -3; i <= 3; i++) pen(X(i), Y - 24 - j, look.skirt, 2 + (i * dir > 0 ? 1 : 0));
    // shawl over the shoulders, a point at the back, a fringe
    for (let j = 0; j < 10; j++) {
      const half = 5 - j * 0.15;
      for (let i = Math.round(-half - (j > 4 ? (j - 4) * 0.6 : 0)); i <= Math.round(half - j * 0.35); i++)
        pen(X(i), Y - 34 + j, look.shawl, 3 + (i * dir > 1 ? 1 : 0) - (j === 9 ? 1 : 0));
    }
    // forearm and hand in front
    pen(X(4), Y - 26, look.shawl, 2); pen(X(5), Y - 25, R.skin, 4); pen(X(5), Y - 24, R.skin, 3);
    if (look.basket) {
      for (let i = 3; i <= 9; i++) { pen(X(i), Y - 22, R.wood, 5); pen(X(i), Y - 19, R.wood, 3); }
      for (let i = 3; i <= 9; i++) for (let j = -21; j <= -20; j++) pen(X(i), Y + j, R.wood, (i + j) % 2 ? 4 : 3);
      pen(X(4), Y - 24, R.wood, 4); pen(X(8), Y - 24, R.wood, 4); for (let i = 5; i <= 7; i++) pen(X(i), Y - 25, R.wood, 4);
    }
    // neck, head in profile, eye and nose
    pen(X(0), Y - 35, R.skin, 3); pen(X(1), Y - 35, R.skin, 4);
    for (let j = 0; j < 7; j++) for (let i = -2; i <= 2; i++) if (!(j === 0 && Math.abs(i) === 2)) pen(X(i), Y - 36 - j, R.skin, 4 + (i * dir > 0 ? 1 : 0));
    pen(X(3), Y - 40, R.skin, 4);
    pen(X(1), Y - 40, R.wool, 0);
    // hair / bonnet
    const hair = R.wood;
    if (look.hat === 'bonnet') {
      for (let j = 0; j < 9; j++) for (let i = -4; i <= 2; i++) {
        if (j > 6 && i > 0) continue;
        if (j > 2 && i > -1 && j < 7) continue;
        pen(X(i), Y - 44 + j, look.shawl, 4 + (j === 0 ? 1 : 0));
      }
      pen(X(3), Y - 44, look.shawl, 5); pen(X(3), Y - 43, look.shawl, 4);
      pen(X(1), Y - 36, look.shawl, 5); pen(X(2), Y - 36, look.shawl, 5); // ribbon
    } else if (look.hat === 'scarf') {
      for (let j = 0; j < 8; j++) for (let i = -3; i <= 2; i++) if (!(j > 1 && i > 0)) pen(X(i), Y - 44 + j, look.shawl, 4);
      pen(X(-4), Y - 39, look.shawl, 3); pen(X(-4), Y - 38, look.shawl, 3);
    } else {
      for (let i = -2; i <= 2; i++) pen(X(i), Y - 43, hair, 3);
      for (let j = 0; j < 5; j++) pen(X(-2), Y - 42 + j, hair, 3);
      for (let j = 0; j < 3; j++) for (let i = -5; i <= -3; i++) pen(X(i), Y - 43 + j, hair, 2 + (j === 0 ? 1 : 0));
    }
  }, alpha);
}

export function man(p: Px, x: number, y: number, look: ManLook, dir: 1 | -1, phase: number, alpha = 1, silhouette = false) {
  x = Math.round(x); y = Math.round(y);
  const bob = Math.round(Math.abs(Math.sin(phase)) * 1);
  const X = (dx: number) => x + dx * dir;
  const stride = Math.sin(phase);
  outlined(p, (pen) => {
    const Y = y - bob;
    const hipY = Y - 20;
    // legs: thigh + shin, the knee bends on the back leg
    for (const s of [1, -1]) {
      const a = stride * 0.45 * s;
      const kx = Math.sin(a) * 10, ky = Math.cos(a) * 10;
      const bend = s * stride < 0 ? 0.35 : 0;
      const fx = kx + Math.sin(a - bend) * 10, fy = ky + Math.cos(a - bend) * 10;
      const leg = s === 1 ? 3 : 2;
      seg(pen, X(0), hipY, X(Math.round(kx)), hipY + Math.round(ky), 3, R.tweed, leg);
      seg(pen, X(Math.round(kx)), hipY + Math.round(ky), X(Math.round(fx)), Math.min(y, hipY + Math.round(fy)), 3, R.tweed, leg);
      const fxx = X(Math.round(fx)), fyy = Math.min(y, hipY + Math.round(fy));
      pen(fxx, fyy, R.wool, 1); pen(fxx + dir, fyy, R.wool, 1); pen(fxx + 2 * dir, fyy, R.wool, 1); pen(fxx - dir, fyy, R.wool, 1);
    }
    // long coat
    for (let j = 0; j < 22; j++) {
      const yy = Y - 14 - j;
      const half = 5 + (j < 8 ? (8 - j) * 0.3 : 0);
      for (let i = -Math.round(half); i <= Math.round(half); i++) {
        const front = i * dir >= Math.round(half) - 1;
        const l = 3 + (i * dir > 1 ? 1 : 0) - (front && j < 14 ? 1 : 0) - (i * dir < -3 ? 1 : 0);
        pen(X(i), yy, look.coat, l);
      }
    }
    // lapel and buttons
    for (let j = 0; j < 6; j++) pen(X(3 - Math.floor(j / 3)), Y - 34 + j, look.coat, 5);
    pen(X(4), Y - 28, R.glow, 3); pen(X(4), Y - 24, R.glow, 3);
    // arm swinging
    const aa = -stride * 0.5;
    const ex = Math.sin(aa) * 8, ey = Math.cos(aa) * 8;
    seg(pen, X(0), Y - 33, X(Math.round(ex)), Y - 33 + Math.round(ey), 3, look.coat, 2);
    seg(pen, X(Math.round(ex)), Y - 33 + Math.round(ey), X(Math.round(ex + Math.sin(aa + 0.4) * 6)), Y - 33 + Math.round(ey + Math.cos(aa + 0.4) * 6), 3, look.coat, 2);
    if (look.lantern) {
      const lx = X(Math.round(ex + Math.sin(aa + 0.4) * 6)), ly = Y - 33 + Math.round(ey + Math.cos(aa + 0.4) * 6) + 2;
      for (let j = 0; j < 4; j++) for (let i = -1; i <= 1; i++) pen(lx + i, ly + j, R.glow, 6);
    } else {
      pen(X(Math.round(ex + Math.sin(aa + 0.4) * 6)), Y - 33 + Math.round(ey + Math.cos(aa + 0.4) * 6) + 1, R.skin, 4);
    }
    // collar, head, ear, eye, nose
    for (let i = -2; i <= 2; i++) pen(X(i), Y - 36, look.coat, 4);
    for (let j = 0; j < 7; j++) for (let i = -2; i <= 2; i++) if (!(j === 6 && Math.abs(i) === 2)) pen(X(i), Y - 37 - j, R.skin, 4 + (i * dir > 0 ? 1 : 0));
    pen(X(3), Y - 41, R.skin, 4);
    pen(X(1), Y - 41, R.wool, 0);
    pen(X(-1), Y - 40, R.skin, 3);
    if (look.beard) for (let i = -1; i <= 2; i++) { pen(X(i), Y - 37, R.wood, 2); pen(X(i), Y - 38, R.wood, 2); }
    // hats
    if (look.hat === 'bowler') {
      for (let i = -4; i <= 4; i++) pen(X(i), Y - 44, R.wool, 2);
      for (let j = 0; j < 4; j++) for (let i = -3; i <= 2; i++) if (!(j === 3 && Math.abs(i + 0.5) > 2)) pen(X(i), Y - 45 - j, R.wool, 2 + (j === 2 && i === 1 ? 2 : 0));
    } else if (look.hat === 'top') {
      for (let i = -4; i <= 4; i++) pen(X(i), Y - 44, R.wool, 2);
      for (let j = 0; j < 9; j++) for (let i = -3; i <= 2; i++) pen(X(i), Y - 45 - j, R.wool, 2 + (i === 1 ? 1 : 0));
      for (let i = -3; i <= 2; i++) pen(X(i), Y - 46, R.wool, 1);
    } else if (look.hat === 'cap') {
      for (let j = 0; j < 3; j++) for (let i = -3; i <= 3 - j; i++) pen(X(i), Y - 44 - j, look.coat, 3 + (j === 2 ? 1 : 0));
      pen(X(4), Y - 44, look.coat, 2); pen(X(5), Y - 44, look.coat, 2);
    } else {
      // custodian helmet with a badge
      for (let j = 0; j < 9; j++) {
        const half = j < 6 ? 3 : 3 - (j - 5);
        for (let i = -half; i <= half; i++) pen(X(i), Y - 44 - j, R.wool, 2 + (i === 1 ? 1 : 0));
      }
      for (let i = -4; i <= 4; i++) pen(X(i), Y - 44, R.wool, 1);
      pen(X(2), Y - 48, R.glow, 5); pen(X(2), Y - 47, R.glow, 4);
    }
  }, alpha, silhouette);
}

// A figure in a long coat and bowler, all in shadow: no face, no detail.
export function shadowMan(p: Px, x: number, y: number, alpha: number) {
  man(p, x, y, { coat: R.wool, hat: 'bowler' }, -1, 0, alpha, true);
}

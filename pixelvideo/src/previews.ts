import { Draw, Cam } from './PixelCanvas';
import { board, memo, lab, timeline, newsboy, world, slum, memorial } from './px/legacy';

export const PREVIEWS: { draw: Draw; cam?: (t: number) => Cam; t?: number }[] = [
  { draw: (p, t) => board(p, t, { many: 1, q: 1, barber: 1, painter: 1, kos: 1, links: 1 }) },
  { draw: (p, t) => memo(p, t, { ring: 1 }) },
  { draw: (p, t) => lab(p, t, { helix: 1, stamp: 1 }) },
  { draw: (p, t) => timeline(p, t, { marks: 5, ext: 1 }) },
  { draw: (p, t) => newsboy(p, t) },
  { draw: (p, t) => world(p, t, { n: 7 }) },
  { draw: (p, t) => slum(p, t, { u: 0 }) },
  { draw: (p, t) => slum(p, t, { u: 1 }) },
  { draw: (p, t) => memorial(p, t, { lit: 5, names: 5 }) },
];

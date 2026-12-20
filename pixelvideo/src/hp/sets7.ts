// Sets for the opening: the suspects board, with a few named cards big enough to read on a phone.
import { Frame, hash, spr, draw } from './core';
import { bigC } from './font';
import { Scene, clamp01, cork, ease, paper, pin, string, vignette } from './kit';

const HEAD = spr([
  '....oooooo....',
  '...oooooooo...',
  '..oooooooooo..',
  '..oooooooooo..',
  '..oooooooooo..',
  '...oooooooo...',
  '....oooooo....',
  '.....oooo.....',
  '..oooooooooo..',
  '.oooooooooooo.',
  'oooooooooooooo',
  'oooooooooooooo',
], { o: 'ink1' });

// Men who have been put forward as the killer, by police at the time or by writers since.
export const NAMED = ['DRUITT', 'KOSMINSKI', 'OSTROG', 'TUMBLETY', 'SICKERT', 'MAYBRICK', 'G. CHAPMAN', 'GULL'];
const SLOTS: [number, number][] = [[30, 18], [190, 6], [350, 18], [14, 98], [366, 98], [30, 172], [190, 180], [350, 172]];
const CW = 100, CH = 52;

export function suspectsBoard(f: Frame, t: number, o: { n?: number; links?: number; q?: number; crowd?: number } = {}): Scene {
  cork(f);
  // the crowd behind: dozens of other names, small and dim, pinned over the years
  const crowd = Math.round(clamp01(o.crowd ?? 0) * 60);
  for (let i = 0; i < crowd; i++) {
    const x = 6 + Math.round(hash(i, 1, 9) * 452), y = 6 + Math.round(hash(i, 2, 9) * 244);
    paper(f, x, y, 14, 18, { tone: 2 });
    pin(f, x + 7, y + 2, hash(i, 4, 9) > 0.5 ? 'rd' : 'sea');
  }
  const cx = 240, cy = 135;
  // red string from each card to the question in the middle
  const L = clamp01(o.links ?? 0);
  const n = o.n ?? 0;
  SLOTS.forEach(([x, y], i) => {
    if (L > 0 && n > i) string(f, x + CW / 2, y + 4, cx, cy - 26, clamp01(L * 1.6 - i * 0.08));
  });
  SLOTS.forEach(([x, y], i) => {
    const a = clamp01(n - i);
    if (a <= 0) return;
    const drop = Math.round((1 - ease(a)) * 8);
    paper(f, x, y - drop, CW, CH, { tone: 5, shadow: true });
    draw(f, HEAD, x + 8, y - drop + 14);
    bigC(f, x + CW / 2 + 9, y - drop + 22, NAMED[i], 'ink0');
    pin(f, x + CW / 2, y - drop + 3, 'rd');
  });
  const q = ease(clamp01(o.q ?? 0));
  if (q > 0) {
    paper(f, cx - 34, cy - 30, 68, 64, { tone: 5, shadow: true });
    const s = Math.max(2, Math.round(2 + q * 4));
    bigC(f, cx, cy + 2 - Math.round((7 * s) / 2), '?', 'rd2', { s });
    pin(f, cx, cy - 27, 'rd');
  }
  return { lamps: [{ x: 240, y: 120, rx: 330, ry: 230, steps: 2, soft: true }], veils: [vignette(0.55)] };
}

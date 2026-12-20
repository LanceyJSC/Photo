// Jack the Ripper, the whole video in the pixel style. Every cut, camera move and label is placed on a spoken word.
// House rules for this story: no blood, no bodies, no re-enactments; the killer is only ever a faceless shadow; the
// Lusk parcel stays closed; the women are named and remembered.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper.json';
import { Cam, PixelCanvas, Shot } from './PixelCanvas';
import { Caption, EndCard, Heading, Notes, NoteT, Word } from './Overlay';
import { Px, R } from './px/engine';
import { street, streetFog, Walker } from './px/whitechapel';
import { calendar } from './px/calendar';
import { alley } from './px/alley';
import { eastMap, lodging, pennies, river, doorstep } from './px/east';
import { letterDesk, pressStack, copycats, hoax, luskParcel, tally, hounds, chalkWall, checklist } from './px/case';
import { board, memo, lab, timeline, newsboy, world, slum, memorial } from './px/legacy';
import { candle, clamp01, desk, ease, paper, print, ramp, wallpaper } from './px/kit';
import { portrait, LUSK } from './px/portraits';

export const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
// start time of the spoken word nearest to `near` seconds, minus a small lead so the picture lands with the word
export function at(word: string, near: number, lead = 0.15) {
  let best = -1, bd = 1e9;
  for (const w of words) if (clean(w.t) === clean(word) && Math.abs(w.s - near) < bd) { bd = Math.abs(w.s - near); best = w.s; }
  if (best < 0 || bd > 1.5) throw new Error(`at: "${word}" not found near ${near}`);
  return best - lead;
}
const S = data.scenes;
export const DURATION = data.duration;

// camera: ease from one framing to another over d seconds of the shot
const push = (z0: number, z1: number, x0: number, y0: number, x1 = x0, y1 = y0, d = 4): ((t: number) => Cam) => (t) => {
  const u = ease(clamp01(t / d));
  return { z: z0 + (z1 - z0) * u, x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u };
};
const hold = (z: number, x: number, y: number) => () => ({ z, x, y });

// a few extra sets assembled from the kit
const luskWall = (p: Px, t: number) => { wallpaper(p, 2); candle(p, 320, 330, t, { r: 300, k: 3.4 }); portrait(p, 320, 70, LUSK); };
const archive = (p: Px, t: number) => {
  desk(p, t, { lamp: [500, 30], k: 3.4 });
  // an open register of names and addresses, the kind of record historians check
  paper(p, 70, 40, 240, 290, { l: 5.4, seed: 3 }); paper(p, 310, 40, 240, 290, { l: 5.6, seed: 4 });
  for (const x0 of [86, 326]) for (let r = 0; r < 24; r++) { p.rect(x0, 62 + r * 11, 208, 1, R.paper, 4); print(p, x0 + 4, 58 + r * 11, 200, 1, { seed: r + x0, l: 1.8 }); }
  // magnifying glass sliding down the page
  const y = 90 + ((t * 30) % 180);
  p.d = 0;
  for (let a = 0; a < 360; a += 2) { const rr = (a * Math.PI) / 180; p.rect(Math.round(400 + Math.cos(rr) * 34), Math.round(y + Math.sin(rr) * 34), 3, 3, R.iron, 4); }
  p.line(424, y + 24, 470, y + 70, R.wood, 2, 6);
};
const lone: Walker[] = [{ kind: 'w', look: 1, x0: 300, v: 9, y: 282 }, { kind: 'c', look: 0, x0: 1100, v: -7, y: 300 }];
const lanterns: Walker[] = [
  { kind: 'v', look: 1, x0: 520, v: 12, y: 284 }, { kind: 'v', look: 0, x0: 560, v: 12, y: 290 }, { kind: 'v', look: 3, x0: 600, v: 12, y: 282 },
  { kind: 'w', look: 2, x0: 900, v: -10, y: 280 },
];
const constables: Walker[] = [0, 1, 2, 3, 4].map((k) => ({ kind: 'c' as const, look: 0, x0: 300 + k * 70, v: 14, y: 282 + (k % 2) * 8 }));
const crowd: Walker[] = Array.from({ length: 22 }, (_, k) => ({ kind: (['w', 'm', 'm', 'w', 'm'] as const)[k % 5], look: k, x0: 220 + k * 37, v: (k % 2 ? 1 : -1) * (3 + (k % 4)), y: 276 + (k * 7) % 22 }));

// ---------------------------------------------------------------- the plan
export const plan = (() => {
  const c0 = S[1].start, c2 = S[2].start, c3 = S[3].start, c4 = S[4].start, c5 = S[5].start, c6 = S[6].start, c7 = S[7].start, c8 = S[8].start;
  const tFive = at('five', 4.8, 0.2), tTen = at('ten', 6.9), t1 = S[0].lines[1].start - 0.15;
  const tCent = at('century', 11.1), tWho = at('who', 13.7, 0.05);
  const mk = (t0: number, draw: Shot['draw'], cam?: Shot['cam'], fade = 0): Shot => ({ t0, draw: (p, s) => draw(p, s + t0) as never, cam, fade });
  // shot draw functions get the absolute time T (so cues can be written in video time); cams get time into the shot
  const shots: Shot[] = [
    // ---------------- intro
    mk(0, (p, T) => { street(p, T, 30 + T * 21, { leaves: 0 }); return { fog: streetFog(T) }; }),
    mk(at("london's", 3.5, 0.2), (p, T) => eastMap(p, T, { pins: 0, zones: 0 }), push(1, 1.35, 320, 180, 400, 170, 1.4)),
    mk(tFive, (p, T) => eastMap(p, T, { pins: ramp(T, tFive + 0.1, 1.6) * 5 }), push(1.15, 1.05, 330, 170, 320, 180, 2)),
    mk(tTen - 0.1, (p, T) => calendar(p, T, { marks: 1, span: ramp(T, tTen, 0.9) }), push(1, 1.08, 320, 160, 320, 160, 1.6)),
    mk(t1, (p, T) => alley(p, T, 40 + (T - t1) * 4, { shadow: ramp(T, t1 + 0.3, 1.4), fog: 1 }), push(1, 1.45, 320, 180, 436, 220, 2.6)),
    mk(tCent, (p, T) => board(p, T, { many: ramp(T, tCent + 0.1, 2.2), q: ramp(T, tCent + 1.2, 0.5) }), push(1, 1.1, 320, 180, 320, 180, 2.6)),
    mk(tWho, (p, T) => alley(p, T, 46, { shadow: 0.85, fog: 1.4 }), hold(1.2, 400, 200)),
    // ---------------- chapter 1: Whitechapel
    mk(c0, (p, T) => { street(p, T, 600 + (T - c0) * 18, { leaves: 0 }); return { fog: streetFog(T) }; }, push(1.15, 1, 320, 200, 320, 180, 2), 0.4),
    mk(at('1888,', 17.2), (p, T) => eastMap(p, T, { zones: ramp(T, at('poorest', 19.1), 2.2) }), push(1, 1.08, 320, 180, 300, 180, 5)),
    mk(at('thousands', 23.2), (p, T) => lodging(p, T, { deputy: 1 }), push(1.25, 1.45, 300, 175, 360, 200, 3.6)),
    mk(at('fourpence', 27.0, 0.3), (p, T) => pennies(p, T, { n: ramp(T, at('fourpence', 27.0), 1.2) * 4 }), hold(1, 320, 180)),
    mk(at('those', 28.9), (p, T) => { street(p, T, 200, { leaves: 0, crowd: lone }); return { fog: streetFog(T, 1.4) }; },
      (s) => { const T = s + at('those', 28.9); const wx = 300 + 9 * T - 200; return { z: 2.2, x: wx, y: 240 }; }),
    mk(at('alleys', 33.4), (p, T) => alley(p, T, 20, { shadow: 0, fog: 1.2 }), push(1.2, 1.5, 300, 200, 420, 200, 1.3)),
    mk(at('gas', 34.6), (p, T) => alley(p, T, 20, { shadow: 0, fog: 1.2 }), push(2.2, 2.5, 242, 140, 242, 140, 2.6)),
    mk(at('fog', 37.2, 0.3), (p, T) => river(p, T, { fog: 0.15 + ramp(T, at('fog', 37.2) - 0.2, 2.4) * 0.85 }), push(1, 1.1, 320, 180, 360, 190, 2.6)),
    // ---------------- chapter 2: The five
    mk(c2, (p, T) => memorial(p, T, { lit: 0, names: 5 }), push(1, 1.1, 320, 150, 320, 150, 1.2), 0.4),
    ...[['mary', 41.0], ['annie', 42.2], ['elizabeth', 43.3], ['catherine', 44.5], ['mary', 46.0]].map(([w, n], k) =>
      mk(at(w as string, n as number), (p, T) => memorial(p, T, { lit: 0, names: 5 }), push(2.3, 2.5, 72 + k * 124, 128, 72 + k * 124, 128, 1.4))),
    mk(at('for', 48.0), (p, T) => pressStack(p, T, { n: ramp(T, at('for', 48.0), 2.8) * 4, heads: ['THE EAST END', 'WHITECHAPEL', 'UNFORTUNATES', 'ANOTHER TRAGEDY'] }), push(1, 1.15, 320, 180, 360, 160, 4.5)),
    mk(at('historian', 53.3), (p, T) => archive(p, T), push(1.05, 1.3, 320, 180, 330, 160, 5.5)),
    mk(at('what', 58.9), (p, T) => memorial(p, T, { lit: 0, names: 5 }), push(1, 1.06, 320, 150, 320, 150, 2.8)),
    mk(at('nowhere', 61.9, 0.25), (p, T) => doorstep(p, T), push(1.5, 1.8, 310, 220, 300, 230, 2.4)),
    // ---------------- chapter 3: The letters
    mk(c3, (p, T) => letterDesk(p, T, { env: ramp(T, c3 + 0.3, 0.8), write: 0, sig: 0 }), hold(1, 320, 180), 0.4),
    mk(at('late', 67.0), (p, T) => letterDesk(p, T, { env: 1, write: ramp(T, at('received', 69.5), 4.6), sig: 0 }), push(1, 1.35, 320, 180, 361, 160, 6)),
    mk(at('jack', 75.4, 0.25), (p, T) => letterDesk(p, T, { env: 1, write: 1, sig: ramp(T, at('jack', 75.4), 1.1) }), push(2.1, 2.3, 400, 296, 390, 296, 2)),
    mk(at('newspapers', 77.4), (p, T) => pressStack(p, T, { n: ramp(T, at('newspapers', 77.4), 1.5) * 4 }), push(1.05, 1, 320, 180)),
    mk(at('hundreds', 79.2), (p, T) => copycats(p, T, { n: ramp(T, at('hundreds', 79.2), 2.2) * 90 }), push(1, 1.1, 320, 180)),
    mk(at('many', 81.7), (p, T) => hoax(p, T, { u: ramp(T, at('many', 81.7), 5) }), push(1.1, 1.45, 320, 180, 350, 170, 5)),
    mk(at('october', 88.4), (p, T) => luskWall(p, T), push(1.8, 2.1, 320, 130, 320, 130, 2.4)),
    mk(at('vigilance', 91.0, 0.3), (p, T) => { street(p, T, 420 + (T - 90) * 12, { leaves: 0, crowd: lanterns }); return { fog: streetFog(T, 1.2) }; }, push(1.5, 1.6, 200, 240, 260, 240, 1.6)),
    mk(at('received', 92.4), (p, T) => luskParcel(p, T, { letter: 0 }), push(1.5, 1.8, 170, 170, 170, 170, 1.6)),
    mk(at('inside', 94.0), (p, T) => luskParcel(p, T, { letter: ramp(T, at('inside', 94.0), 0.8) }), push(1.1, 1.3, 320, 180, 440, 150, 4.5)),
    // ---------------- chapter 4: The hunt
    mk(c4, (p, T) => { street(p, T, 300 + (T - c4) * 14, { leaves: 0, crowd: constables }); return { fog: streetFog(T) }; }, push(1.4, 1.2, 320, 230, 320, 220, 3), 0.4),
    mk(at('more', 102.1), (p, T) => tally(p, T, { q: ramp(T, at('two', 102.7), 2), held: ramp(T, at('eighty', 105.4), 0.8) }), push(1, 1.08, 320, 180)),
    mk(at('they', 106.6), (p, T) => hounds(p, T - at('they', 106.6) + 1), (s) => ({ z: 2, x: 340 + (s + 1) * 18 * 0.4, y: 290 })),
    mk(at('one', 109.1), (p, T) => chalkWall(p, T, { wipe: 0 }), push(1, 1.4, 320, 180, 250, 170, 4)),
    mk(at('washed', 113.7), (p, T) => chalkWall(p, T, { wipe: ramp(T, at('washed', 113.7) + 0.2, 3) }), push(1.4, 1.2, 250, 170, 290, 180, 3.5)),
    mk(at('he', 118.1), (p, T) => { street(p, T, 280, { leaves: 0, crowd }); return { fog: streetFog(T) }; }, push(1.2, 1.35, 320, 230, 320, 230, 2.6)),
    mk(at('and', 120.8), (p, T) => checklist(p, T, { x: [ramp(T, at('fingerprints', 124.4), 0.4), ramp(T, at('blood', 128.5), 0.4), ramp(T, at('dna', 129.7), 0.4), ramp(T, at('cameras', 130.3), 0.4)] }),
      (s) => { const T = s + at('and', 120.8); const row = T < at('blood', 128.5) ? 0 : T < at('dna', 129.7) ? 1 : T < at('cameras', 130.3) ? 2 : 3;
        const z = T < at('no', 124.2) ? 1 : 1.2; return { z, x: 320, y: 120 + row * 30 }; }),
    mk(at('just', 131.1), (p, T) => alley(p, T, 46, { shadow: ramp(T, at('glimpsed', 132.4), 0.8) * 0.9, fog: 1.3 }), push(1.1, 1.5, 320, 190, 436, 220, 3.6)),
    // ---------------- chapter 5: The suspects
    mk(c5, (p, T) => board(p, T, { q: 1 }), push(1.3, 1.1, 320, 150, 320, 170, 1.5), 0.4),
    mk(at('over', 136.4), (p, T) => board(p, T, { q: 1, many: ramp(T, at('hundred', 138.2) - 0.4, 1.8) }), push(1.1, 1, 320, 170, 320, 180, 3)),
    mk(at('barber', 141.1, 0.3), (p, T) => board(p, T, { q: 1, many: 1, barber: 1 }), hold(2.1, 115, 125)),
    mk(at('painter', 142.3, 0.3), (p, T) => board(p, T, { q: 1, many: 1, barber: 1, painter: 1 }), hold(2.1, 525, 125)),
    mk(at('1894,', 144.0, 0.3), (p, T) => memo(p, T, { ring: ramp(T, at('polish-born', 149.4), 1.6) }), push(1, 1.8, 320, 180, 270, 180, 6.5)),
    mk(at('2019,', 153.5, 0.3), (p, T) => lab(p, T, { helix: ramp(T, at('dna', 155.4), 1.2), stamp: 0 }), push(1, 1.15, 320, 180, 260, 215, 3)),
    mk(at('linked', 156.6), (p, T) => board(p, T, { q: 1, many: 1, barber: 1, painter: 1, kos: 1, links: ramp(T, at('linked', 156.6), 1.6) }), push(1.1, 1.25, 320, 190, 320, 200, 2.4)),
    mk(at('but', 159.0), (p, T) => lab(p, T, { helix: 1, stamp: ramp(T, at('trusted', 164.1) - 1.2, 0.25) }), push(1.2, 2.1, 300, 180, 265, 160, 3.5)),
    // ---------------- chapter 6: The legacy
    mk(c6, (p, T) => timeline(p, T, { marks: 5, ext: ramp(T, at('stopped', 166.6), 2.2) }), push(1.25, 1, 230, 185, 320, 185, 2.6), 0.4),
    mk(at('but', 168.7), (p, T) => newsboy(p, T), push(1.9, 2.2, 330, 250, 345, 250, 5)),
    mk(at('story', 174.1), (p, T) => world(p, T, { n: ramp(T, at('story', 174.1), 2.2) * 7 }), push(1.15, 1, 300, 140, 320, 180, 2.5)),
    mk(at('forced', 177.3), (p, T) => slum(p, T, { u: 0 }), push(1.1, 1.25, 320, 220, 260, 210, 4.5)),
    mk(at('cleared', 182.0, 0.4), (p, T) => slum(p, T, { u: ramp(T, at('cleared', 182.0) - 0.2, 1.8) }), hold(1, 320, 180)),
    // ---------------- chapter 7: The takeaway
    mk(c7, (p, T) => alley(p, T, 46, { shadow: 0.9 * (1 - ramp(T, at('know', 186.1), 1.8)), fog: 1.6 }), push(1.2, 1.5, 400, 200, 436, 210, 3.8), 0.4),
    mk(at('but', 188.6), (p, T) => memorial(p, T, { lit: ramp(T, at('names', 189.7), 2.8) * 5, names: 5 }), push(1, 1.12, 320, 160, 320, 150, 7)),
    // ---------------- end card
    mk(c8, (p, T) => { street(p, T, 900 + (T - c8) * 10, { leaves: 0 }); return { fog: streetFog(T, 1.3) }; }, undefined, 0.5),
  ];
  const notes: NoteT[] = [
    { text: 'AUTUMN 1888', t0: at('autumn', 0.8, 0.3), t1: tFive, kind: 'pill' },
    { text: 'In about ten weeks', t0: tTen, t1: t1, kind: 'title' },
    { text: 'Never caught', t0: at('never', 9.3), t1: tCent, kind: 'title' },
    { text: 'JACK THE RIPPER', t0: tWho, t1: S[0].end - 0.05, kind: 'big' },
    { text: 'Richest city on Earth', t0: at('richest', 20.7), t1: at('thousands', 23.2), kind: 'title' },
    { text: '4d a night', t0: at('fourpence', 27.0), t1: at('those', 28.9), kind: 'title' },
    { text: 'UNTIL MORNING', t0: at('until', 31.3), t1: at('alleys', 33.4), kind: 'pill' },
    ...['Mary Ann Nichols', 'Annie Chapman', 'Elizabeth Stride', 'Catherine Eddowes', 'Mary Jane Kelly'].map((n, k, a) => ({
      text: n, t0: at(['mary', 'annie', 'elizabeth', 'catherine', 'mary'][k], [41.0, 42.2, 43.3, 44.5, 46.0][k]),
      t1: k < a.length - 1 ? at(['annie', 'elizabeth', 'catherine', 'mary'][k], [42.2, 43.3, 44.5, 46.0][k]) : at('for', 48.0), kind: 'title' as const,
    })),
    { text: 'Historian Hallie Rubenhold', t0: at('historian', 53.3), t1: at('what', 58.9), kind: 'title' },
    { text: 'Poverty', t0: at('poverty,', 61.0), t1: at('nowhere', 61.9, 0.25), kind: 'title' },
    { text: 'SEPT 1888', t0: at('late', 67.0), t1: at('jack', 75.4, 0.25), kind: 'pill' },
    { text: 'Hundreds of copycats', t0: at('hundreds', 79.2), t1: at('many', 81.7), kind: 'title' },
    { text: 'A hoax?', t0: at('hoax,', 84.2), t1: at('october', 88.4), kind: 'title' },
    { text: 'OCT 1888', t0: at('october', 88.4), t1: at('vigilance', 91.0, 0.3), kind: 'pill' },
    { text: 'George Lusk', t0: at('george', 89.0), t1: at('vigilance', 91.0, 0.3), kind: 'title' },
    { text: '2,000+ questioned', t0: at('thousand', 102.9), t1: at('eighty', 105.4), kind: 'title' },
    { text: '~80 held', t0: at('eighty', 105.4), t1: at('they', 106.6), kind: 'title' },
    { text: 'Bloodhounds', t0: at('bloodhounds', 107.5), t1: at('one', 109.1), kind: 'title' },
    { text: '30 SEPT 1888', t0: at('chalk', 109.9), t1: at('he', 118.1), kind: 'pill' },
    { text: 'Fear of a riot', t0: at('riot', 119.6, 0.4), t1: at('and', 120.8), kind: 'title' },
    { text: '100+ suspects', t0: at('hundred', 138.2), t1: at('barber', 141.1, 0.3), kind: 'title' },
    { text: '1894', t0: at('1894,', 144.0, 0.3), t1: at('2019,', 153.5, 0.3), kind: 'pill' },
    { text: 'Aaron Kosminski', t0: at('aaron', 151.2), t1: at('2019,', 153.5, 0.3), kind: 'title' },
    { text: '2019', t0: at('2019,', 153.5, 0.3), t1: at('linked', 156.6), kind: 'pill' },
    { text: 'Fear sells', t0: at('fear', 172.7), t1: at('story', 174.1), kind: 'title' },
    { text: '1890s', t0: at('cleared', 182.0, 0.4), t1: c7, kind: 'pill' },
    { text: 'Remember their names', t0: at('remembered', 192.9), t1: c8, kind: 'title' },
  ];
  const chapters = S.map((s, i) => ({ t0: s.start, title: s.chapter ?? '', n: i })).filter((c) => c.n >= 1 && c.n <= 7);
  return { shots, notes, chapters };
})();

export const Layers: React.FC<{ t: number; portrait?: boolean; showHeadings?: boolean }> = ({ t, portrait, showHeadings = true }) => {
  const ch = plan.chapters.filter((c) => t >= c.t0 && t < c.t0 + 4).pop();
  const c8 = S[8].start;
  return (
    <>
      <PixelCanvas t={t} shots={plan.shots} portrait={portrait} />
      <Notes t={t} notes={plan.notes} portrait={portrait} />
      {showHeadings && ch && !portrait ? <Heading t={t - ch.t0} chapter={ch.n} title={ch.title} /> : null}
      {t < c8 ? <Caption t={t} chunks={chunks} portrait={portrait} /> : null}
      {t >= c8 ? <EndCard t={t - c8} line1="Explained in Pixels" line2="The whole world in pixel art" /> : null}
    </>
  );
};

export const Ripper: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <Layers t={frame / fps} />
      <Audio src={staticFile('ripper-mix.wav')} />
    </AbsoluteFill>
  );
};

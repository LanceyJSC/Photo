// Jack the Ripper in the hand-placed pixel style. Every cut, camera move and label is placed on a spoken word.
// House rules for this story: no blood, no bodies, no re-enactments; the killer is only ever a faceless shadow; the
// Lusk parcel stays closed; the women are named and remembered.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper.json';
import { Cam, HPShots, HShot } from './hp/HPShots';
import { Caption, EndCard, Heading, Notes, NoteT } from './Overlay';
import { at, chunks } from './Ripper';
import { Frame } from './hp/core';
import { Scene, clamp01, ease, ramp } from './hp/kit';
import { whitechapel, Walker } from './hp/street';
import { alley, eastMap, calendar, lodging, pennies, river, memorial, doorstep } from './hp/sets1';
import { letterDesk, pressStack, copycats, hoax, luskWall, luskParcel, tally, hounds, chalkWall, checklist, archive } from './hp/sets2';
import { board, memo, lab, timeline, newsboy, world, slum } from './hp/sets3';

const S = data.scenes;
export const DURATION_HP = data.duration;

const push = (z0: number, z1: number, x0: number, y0: number, x1 = x0, y1 = y0, d = 4): ((t: number) => Cam) => (t) => {
  const u = ease(clamp01(t / d));
  return { z: z0 + (z1 - z0) * u, x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u };
};
const hold = (z: number, x: number, y: number) => () => ({ z, x, y });

// people on the street, in world pixels
const opening: Walker[] = [{ kind: 'w', x0: 60, v: 17, y: 213 }, { kind: 'c', x0: 420, v: -10, y: 220 }];
const ch1: Walker[] = [{ kind: 'm', x0: 520, v: 12, y: 214 }, { kind: 'w', x0: 840, v: -10, y: 218 }];
const lone: Walker[] = [{ kind: 'w', x0: 170, v: 9, y: 213 }, { kind: 'c', x0: 560, v: -7, y: 220 }];
const lanterns: Walker[] = [
  { kind: 'v', x0: 390, v: 12, y: 214 }, { kind: 'v', x0: 418, v: 12, y: 219, ph: 1 }, { kind: 'v', x0: 446, v: 12, y: 212, ph: 2 },
  { kind: 'w', x0: 720, v: -10, y: 216 },
];
const constables: Walker[] = [0, 1, 2, 3, 4].map((k) => ({ kind: 'c' as const, x0: 240 + k * 46, v: 14, y: 212 + (k % 2) * 7, ph: k }));
const crowd: Walker[] = Array.from({ length: 22 }, (_, k) => ({
  kind: (['w', 'm', 'm', 'w', 'm'] as const)[k % 5], x0: 170 + k * 26, v: (k % 2 ? 1 : -1) * (3 + (k % 4)), y: 210 + ((k * 7) % 12), ph: k,
}));

export const planHP = (() => {
  const c0 = S[1].start, c2 = S[2].start, c3 = S[3].start, c4 = S[4].start, c5 = S[5].start, c6 = S[6].start, c7 = S[7].start, c8 = S[8].start;
  const tFive = at('five', 4.8, 0.2), tTen = at('ten', 6.9), t1 = S[0].lines[1].start - 0.15;
  const tCent = at('century', 11.1), tWho = at('who', 13.7, 0.05);
  // draw functions get the absolute video time T; cameras get time into the shot
  const mk = (t0: number, draw: (f: Frame, T: number) => Scene, cam?: HShot['cam'], fade = 0): HShot => ({ t0, draw: (f, s) => draw(f, s + t0), cam, fade });
  // a street shot: local time l drives the walkers and the camera's pan
  const st = (t0: number, camX: (l: number) => number, walkers: Walker[] = [], o: { figure?: boolean } = {}) => (f: Frame, T: number) =>
    whitechapel(f, T - t0, camX(T - t0), { walkers, ...o });
  const tThose = at('those', 28.9), tVig = at('vigilance', 91.0, 0.3), tHe = at('he', 118.1), tThey = at('they', 106.6);
  const shots: HShot[] = [
    // ---------------- intro
    mk(0, st(0, (l) => l * 14, opening)),
    mk(at("london's", 3.5, 0.2), (f, T) => eastMap(f, T, { pins: 0, zones: 0 }), push(1, 1.35, 240, 135, 290, 120, 1.4)),
    mk(tFive, (f, T) => eastMap(f, T, { pins: ramp(T, tFive + 0.1, 1.6) * 5 }), push(1.15, 1.05, 250, 125, 240, 135, 2)),
    mk(tTen - 0.1, (f, T) => calendar(f, T, { marks: 1, span: ramp(T, tTen, 0.9) }), push(1, 1.08, 240, 130, 240, 130, 1.6)),
    mk(t1, (f, T) => alley(f, T, { shadow: ramp(T, t1 + 0.3, 1.4), fog: 1 }), push(1, 1.45, 240, 135, 240, 150, 2.6)),
    mk(tCent, (f, T) => board(f, T, { many: ramp(T, tCent + 0.1, 2.2), q: ramp(T, tCent + 1.2, 0.5) }), push(1, 1.1, 240, 135, 240, 135, 2.6)),
    mk(tWho, (f, T) => alley(f, T, { shadow: 0.85, fog: 1.4 }), hold(1.2, 240, 145)),
    // ---------------- chapter 1: Whitechapel
    mk(c0, st(c0, (l) => 450 + l * 14, ch1), push(1.15, 1, 240, 150, 240, 135, 2), 0.4),
    mk(at('1888,', 17.2), (f, T) => eastMap(f, T, { zones: ramp(T, at('poorest', 19.1), 2.2) }), push(1, 1.08, 240, 135, 225, 135, 5)),
    mk(at('thousands', 23.2), (f, T) => lodging(f, T, { deputy: 1 }), push(1.25, 1.45, 225, 150, 300, 160, 3.6)),
    mk(at('fourpence', 27.0, 0.3), (f, T) => pennies(f, T, { n: ramp(T, at('fourpence', 27.0), 1.2) * 4 }), hold(1, 240, 135)),
    mk(tThose, st(tThose, () => 150, lone), (s) => ({ z: 2.2, x: 170 + 9 * s - 150 + 7, y: 190 })),
    mk(at('alleys', 33.4), (f, T) => alley(f, T, { shadow: 0, fog: 1.2 }), push(1.2, 1.5, 225, 150, 240, 150, 1.3)),
    mk(at('gas', 34.6), (f, T) => alley(f, T, { shadow: 0, fog: 1.2 }), push(2.2, 2.5, 186, 104, 186, 104, 2.6)),
    mk(at('fog', 37.2, 0.3), (f, T) => river(f, T, { fog: 0.15 + ramp(T, at('fog', 37.2) - 0.2, 2.4) * 0.85 }), push(1, 1.1, 240, 135, 270, 142, 2.6)),
    // ---------------- chapter 2: The five
    mk(c2, (f, T) => memorial(f, T, { lit: 0, names: 5 }), push(1, 1.1, 240, 120, 240, 120, 1.2), 0.4),
    ...[['mary', 41.0], ['annie', 42.2], ['elizabeth', 43.3], ['catherine', 44.5], ['mary', 46.0]].map(([w, n], k) =>
      mk(at(w as string, n as number), (f, T) => memorial(f, T, { lit: 0, names: 5 }), push(2.3, 2.5, 48 + k * 96, 108, 48 + k * 96, 108, 1.4))),
    mk(at('for', 48.0), (f, T) => pressStack(f, T, { n: ramp(T, at('for', 48.0), 2.8) * 4, heads: ['THE EAST END', 'WHITECHAPEL', 'UNFORTUNATES', 'ANOTHER TRAGEDY'] }), push(1, 1.15, 240, 135, 270, 120, 4.5)),
    mk(at('historian', 53.3), (f, T) => archive(f, T), push(1.05, 1.3, 240, 135, 300, 120, 5.5)),
    mk(at('what', 58.9), (f, T) => memorial(f, T, { lit: 0, names: 5 }), push(1, 1.06, 240, 120, 240, 115, 2.8)),
    mk(at('nowhere', 61.9, 0.25), (f, T) => doorstep(f, T), push(1.8, 2.2, 158, 186, 158, 190, 2.4)),
    // ---------------- chapter 3: The letters
    mk(c3, (f, T) => letterDesk(f, T, { env: ramp(T, c3 + 0.3, 0.8), write: 0, sig: 0 }), hold(1, 240, 135), 0.4),
    mk(at('late', 67.0), (f, T) => letterDesk(f, T, { env: 1, write: ramp(T, at('received', 69.5), 4.6), sig: 0 }), push(1, 1.35, 240, 135, 300, 110, 6)),
    mk(at('jack', 75.4, 0.25), (f, T) => letterDesk(f, T, { env: 1, write: 1, sig: ramp(T, at('jack', 75.4), 1.1) }), push(2.1, 2.3, 322, 236, 318, 236, 2)),
    mk(at('newspapers', 77.4), (f, T) => pressStack(f, T, { n: ramp(T, at('newspapers', 77.4), 1.5) * 4 }), push(1.05, 1, 240, 135)),
    mk(at('hundreds', 79.2), (f, T) => copycats(f, T, { n: ramp(T, at('hundreds', 79.2), 2.2) * 90 }), push(1, 1.1, 240, 135)),
    mk(at('many', 81.7), (f, T) => hoax(f, T, { u: ramp(T, at('many', 81.7), 5) }), push(1.1, 1.45, 240, 135, 290, 140, 5)),
    mk(at('october', 88.4), (f, T) => luskWall(f, T), push(1.8, 2.1, 240, 104, 240, 104, 2.4)),
    mk(tVig, st(tVig, (l) => 300 + l * 9, lanterns), push(1.5, 1.6, 150, 180, 190, 180, 1.6)),
    mk(at('received', 92.4), (f, T) => luskParcel(f, T, { letter: 0 }), push(1.5, 1.8, 140, 150, 140, 150, 1.6)),
    mk(at('inside', 94.0), (f, T) => luskParcel(f, T, { letter: ramp(T, at('inside', 94.0), 0.8) }), push(1.1, 1.3, 240, 135, 320, 115, 4.5)),
    // ---------------- chapter 4: The hunt
    mk(c4, st(c4, (l) => 200 + l * 10, constables), push(1.4, 1.2, 240, 172, 240, 165, 3), 0.4),
    mk(at('more', 102.1), (f, T) => tally(f, T, { q: ramp(T, at('two', 102.7), 2), held: ramp(T, at('eighty', 105.4), 0.8) }), push(1, 1.08, 240, 135)),
    mk(tThey, (f, T) => hounds(f, T - tThey + 1), hold(1.8, 200, 205)),
    mk(at('one', 109.1), (f, T) => chalkWall(f, T, { wipe: 0 }), push(1, 1.4, 240, 135, 190, 170, 4)),
    mk(at('washed', 113.7), (f, T) => chalkWall(f, T, { wipe: ramp(T, at('washed', 113.7) + 0.2, 3) }), push(1.4, 1.2, 190, 170, 220, 160, 3.5)),
    mk(tHe, st(tHe, () => 200, crowd), push(1.2, 1.35, 240, 175, 240, 178, 2.6)),
    mk(at('and', 120.8), (f, T) => checklist(f, T, { x: [ramp(T, at('fingerprints', 124.4), 0.4), ramp(T, at('blood', 128.5), 0.4), ramp(T, at('dna', 129.7), 0.4), ramp(T, at('cameras', 130.3), 0.4)] }),
      (s) => { const T = s + at('and', 120.8); const row = T < at('blood', 128.5) ? 0 : T < at('dna', 129.7) ? 1 : T < at('cameras', 130.3) ? 2 : 3;
        return T < at('no', 124.2) ? { z: 1, x: 240, y: 135 } : { z: 1.1, x: 240, y: 128 + row * 4 }; }),
    mk(at('just', 131.1), (f, T) => alley(f, T, { shadow: ramp(T, at('glimpsed', 132.4), 0.8) * 0.9, fog: 1.3 }), push(1.1, 1.5, 240, 142, 240, 150, 3.6)),
    // ---------------- chapter 5: The suspects
    mk(c5, (f, T) => board(f, T, { q: 1 }), push(1.3, 1.1, 240, 100, 240, 125, 1.5), 0.4),
    mk(at('over', 136.4), (f, T) => board(f, T, { q: 1, many: ramp(T, at('hundred', 138.2) - 0.4, 1.8) }), push(1.1, 1, 240, 125, 240, 135, 3)),
    mk(at('barber', 141.1, 0.3), (f, T) => board(f, T, { q: 1, many: 1, barber: 1 }), hold(2.1, 85, 92)),
    mk(at('painter', 142.3, 0.3), (f, T) => board(f, T, { q: 1, many: 1, barber: 1, painter: 1 }), hold(2.1, 395, 92)),
    mk(at('1894,', 144.0, 0.3), (f, T) => memo(f, T, { ring: ramp(T, at('polish-born', 149.4), 1.6) }), push(1, 1.8, 240, 135, 196, 137, 6.5)),
    mk(at('2019,', 153.5, 0.3), (f, T) => lab(f, T, { helix: ramp(T, at('dna', 155.4), 1.2), stamp: 0 }), push(1, 1.15, 240, 135, 230, 150, 3)),
    mk(at('linked', 156.6), (f, T) => board(f, T, { q: 1, many: 1, barber: 1, painter: 1, kos: 1, links: ramp(T, at('linked', 156.6), 1.6) }), push(1.1, 1.25, 240, 142, 240, 150, 2.4)),
    mk(at('but', 159.0), (f, T) => lab(f, T, { helix: 1, stamp: ramp(T, at('trusted', 164.1) - 1.2, 0.25) }), push(1.2, 2.1, 225, 135, 205, 124, 3.5)),
    // ---------------- chapter 6: The legacy
    mk(c6, (f, T) => timeline(f, T, { marks: 5, ext: ramp(T, at('stopped', 166.6), 2.2) }), push(1.25, 1, 172, 139, 240, 135, 2.6), 0.4),
    mk(at('but', 168.7), (f, T) => newsboy(f, T), push(1.9, 2.2, 248, 182, 258, 182, 5)),
    mk(at('story', 174.1), (f, T) => world(f, T, { n: ramp(T, at('story', 174.1), 2.2) * 7 }), push(1.15, 1, 225, 105, 240, 135, 2.5)),
    mk(at('forced', 177.3), (f, T) => slum(f, T, { u: 0 }), push(1.1, 1.25, 240, 165, 195, 158, 4.5)),
    mk(at('cleared', 182.0, 0.4), (f, T) => slum(f, T, { u: ramp(T, at('cleared', 182.0) - 0.2, 1.8) }), hold(1, 240, 135)),
    // ---------------- chapter 7: The takeaway
    mk(c7, (f, T) => alley(f, T, { shadow: 0.9 * (1 - ramp(T, at('know', 186.1), 1.8)), fog: 1.6 }), push(1.2, 1.5, 240, 140, 240, 150, 3.8), 0.4),
    mk(at('but', 188.6), (f, T) => memorial(f, T, { lit: ramp(T, at('names', 189.7), 2.8) * 5, names: 5 }), push(1, 1.12, 240, 125, 240, 115, 7)),
    // ---------------- end card
    mk(c8, st(c8, (l) => 900 + l * 8), undefined, 0.5),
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

export const LayersHP: React.FC<{ t: number; portrait?: boolean }> = ({ t, portrait }) => {
  const ch = planHP.chapters.filter((c) => t >= c.t0 && t < c.t0 + 4).pop();
  const c8 = S[8].start;
  return (
    <>
      <HPShots t={t} shots={planHP.shots} portrait={portrait} />
      <Notes t={t} notes={planHP.notes} portrait={portrait} />
      {ch && !portrait ? <Heading t={t - ch.t0} chapter={ch.n} title={ch.title} /> : null}
      {t < c8 ? <Caption t={t} chunks={chunks} portrait={portrait} /> : null}
      {t >= c8 ? <EndCard t={t - c8} line1="Explained in Pixels" line2="The whole world in pixel art" portrait={portrait} /> : null}
    </>
  );
};

export const RipperHP: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <LayersHP t={frame / fps} />
      <Audio src={staticFile('ripper-mix.wav')} />
    </AbsoluteFill>
  );
};

// contact sheet: frame k shows 60% into shot k
export const RipperHPSheet: React.FC = () => {
  const k = useCurrentFrame();
  const sh = planHP.shots;
  const t0 = sh[k].t0, t1 = k + 1 < sh.length ? sh[k + 1].t0 : DURATION_HP;
  return <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none' }}><LayersHP t={t0 + (t1 - t0) * 0.6} /></AbsoluteFill>;
};

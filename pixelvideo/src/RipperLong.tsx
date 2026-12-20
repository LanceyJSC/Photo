// Jack the Ripper, the long documentary (about eleven minutes) in the hand-placed pixel style.
// Every cut, camera move and label is tied to a word in a named line of the script, so the picture says what the
// narration says. House rules: no blood, no bodies, no re-enactments; the killer is only ever a faceless shadow;
// the Lusk box stays closed; the women are named and remembered.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper-long.json';
import shortData from '../public/ripper-long-short.json';
import { Cam, HPShots, HShot } from './hp/HPShots';
import { Caption, EndCard, Heading, Notes, NoteT, Word } from './Overlay';
import { Frame } from './hp/core';
import { Scene, clamp01, ease, ramp } from './hp/kit';
import { whitechapel, Walker } from './hp/street';
import { alley, calendar, pennies, memorial } from './hp/sets1';
import { pressStack, copycats, hoax, luskWall, luskParcel, hounds } from './hp/sets2';
import { board, memo, lab, timeline, newsboy, world, slum } from './hp/sets3';
import { PLACES, SPOTS, londonMap, mitrePlan, whiteMap } from './hp/sets4';
import { TWEED, beatMap, cart, goulston, portraitCard, station, turnedAway, workhouse } from './hp/sets5';
import {
  bioCard, book, boothShelf, dearBoss, dorm, funnel, lodgeStats, mtTree, others, poster, problems, shawl, suspectCard, tools, witnesses,
} from './hp/sets6';

export const chunksL = data.chunks as Word[][];
const words = chunksL.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
const S = data.scenes;
export const DURATION_L = data.duration;

type Sc = (typeof S)[number];
const scene = (set: string): Sc => {
  const s = S.find((x) => x.set === set);
  if (!s) throw new Error(`no scene "${set}"`);
  return s;
};
// the start of line i of a scene, a hair early
const L = (set: string, i: number, lead = 0.1) => scene(set).lines[i].start - lead;
// the start of the nth time `word` is spoken in line i of a scene, minus a small lead so the picture lands with it
const A = (set: string, i: number, word: string, nth = 0, lead = 0.15) => {
  const ln = scene(set).lines[i];
  let k = 0;
  for (const w of words) {
    if (w.s < ln.start - 0.05 || w.s > ln.end + 0.05) continue;
    if (clean(w.t) === clean(word) && k++ === nth) return w.s - lead;
  }
  throw new Error(`"${word}" (#${nth}) not found in ${set} line ${i}: ${ln.text}`);
};
const E = (set: string, i: number) => scene(set).lines[i].end;

const push = (z0: number, z1: number, x0: number, y0: number, x1 = x0, y1 = y0, d = 4): ((t: number) => Cam) => (t) => {
  const u = ease(clamp01(t / d));
  return { z: z0 + (z1 - z0) * u, x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u };
};
const hold = (z: number, x: number, y: number) => () => ({ z, x, y });
// map pixels for a place on the Whitechapel map
const MP = (p: [number, number]): [number, number] => [(p[0] + 450) * 0.218, (p[1] + 700) * 0.218];

// people on the street, in world pixels
const opening: Walker[] = [{ kind: 'w', x0: 60, v: 17, y: 213 }, { kind: 'c', x0: 420, v: -10, y: 220 }];
const lone: Walker[] = [{ kind: 'w', x0: 170, v: 9, y: 213 }, { kind: 'c', x0: 560, v: -7, y: 220 }];
const patrol: Walker[] = [
  { kind: 'v', x0: 390, v: 12, y: 214, swap: TWEED }, { kind: 'v', x0: 418, v: 12, y: 219, ph: 1, swap: TWEED }, { kind: 'v', x0: 446, v: 12, y: 212, ph: 2, swap: TWEED },
  { kind: 'w', x0: 720, v: -10, y: 216 },
];
const constables: Walker[] = [0, 1, 2, 3, 4].map((k) => ({ kind: 'c' as const, x0: 240 + k * 46, v: 14, y: 212 + (k % 2) * 7, ph: k }));
const running: Walker[] = [0, 1, 2, 3].map((k) => ({ kind: 'c' as const, x0: 120 + k * 70, v: 46 + k * 4, y: 212 + (k % 2) * 8, ph: k }));
const doorToDoor: Walker[] = [{ kind: 'c', x0: 300, v: 6, y: 214 }, { kind: 'c', x0: 330, v: 6, y: 219, ph: 2 }, { kind: 'w', x0: 640, v: -8, y: 216 }];
const ALL5: (keyof typeof PLACES)[] = ['nichols', 'chapman', 'stride', 'eddowes', 'kelly'];

export const planL = (() => {
  // draw functions get the absolute video time T; cameras get time into the shot
  const mk = (t0: number, draw: (f: Frame, T: number) => Scene, cam?: HShot['cam'], fade = 0): HShot => ({ t0, draw: (f, s) => draw(f, s + t0), cam, fade });
  const st = (t0: number, camX: (l: number) => number, walkers: Walker[] = [], o: { figure?: boolean } = {}) => (f: Frame, T: number) =>
    whitechapel(f, T - t0, camX(T - t0), { walkers, ...o });
  const shots: HShot[] = [];
  const P = (h: HShot, pcam: HShot['cam']): HShot => ({ ...h, pcam });
  const notes: NoteT[] = [];
  const add = (...s: HShot[]) => shots.push(...s);
  const note = (text: string, t0: number, t1: number, kind: NoteT['kind'] = 'title') => notes.push({ text, t0, t1, kind });

  // ================================================================ intro
  {
    const tL = A('intro', 0, "london's"), tTen = A('intro', 0, 'ten'), t1 = L('intro', 1), tC = A('intro', 1, 'century');
    const t2 = L('intro', 2), tS = A('intro', 2, 'streets'), tW = A('intro', 2, 'women'), tH = A('intro', 2, 'hunt'), tF = A('intro', 2, 'why');
    add(
      mk(0, st(0, (l) => l * 14, opening)),
      mk(tL, (f, T) => londonMap(f, T, { city: 1, east: ramp(T, A('intro', 0, 'east') - 0.1, 0.8) }), push(1, 1.3, 240, 135, 300, 125, 2.4)),
      mk(tTen, (f, T) => calendar(f, T, { marks: 1, span: ramp(T, tTen + 0.2, 0.9) }), push(1, 1.08, 240, 130, 240, 130, 1.6)),
      mk(t1, (f, T) => alley(f, T, { shadow: ramp(T, t1 + 0.3, 1.4), fog: 1 }), push(1, 1.4, 240, 135, 240, 150, 2.6)),
      mk(tC, (f, T) => board(f, T, { many: ramp(T, tC, 2.2), q: ramp(T, A('intro', 1, 'arguing'), 0.5) }), push(1, 1.1, 240, 135, 240, 135, 2.6)),
      mk(t2, (f, T) => alley(f, T, { shadow: 0.85, fog: 1.2 }), push(1.15, 1.3, 240, 145, 240, 148, 3)),
      mk(tS, st(tS, (l) => 300 + l * 16, opening), push(1.2, 1.1, 240, 160, 240, 150, 1)),
      mk(tW, (f, T) => memorial(f, T, { lit: 5, names: 5 }), push(1.1, 1.05, 240, 120, 240, 120, 1)),
      mk(tH, st(tH, (l) => 200 + l * 10, constables), push(1.4, 1.3, 240, 172, 240, 168, 1)),
      mk(tF, (f, T) => tools(f, T, { x: [1, 1, 1, 1, 1] }), push(1.05, 1, 240, 135, 240, 135, 1.5)),
    );
    note('AUTUMN 1888', A('intro', 0, 'autumn', 0, 0.3), tL, 'pill');
    note('In about ten weeks', tTen, t1);
    note('Never caught', A('intro', 1, 'never'), tC);
    note('JACK THE RIPPER', t2, tS, 'big');
  }

  // ================================================================ Whitechapel
  {
    const c = scene('city').start, tB = A('city', 0, 'banks'), tWh = A('city', 0, 'whitechapel');
    const t1 = L('city', 1), tCol = A('city', 1, 'colouring'), tRed = A('city', 1, 'red'), tBlack = A('city', 1, 'black');
    const t2 = L('city', 2);
    add(
      mk(c, (f, T) => londonMap(f, T, { city: ramp(T, tB, 0.8), east: 0 }), push(1, 1.06, 240, 135, 240, 135, 4), 0.4),
      mk(tWh, (f, T) => londonMap(f, T, { city: 1, east: ramp(T, tWh + 0.1, 0.8) }), push(1.06, 1.4, 240, 135, 300, 125, 3)),
      mk(t1, (f, T) => boothShelf(f, T), push(1, 1.1, 240, 135, 240, 160, 4)),
      mk(tCol, (f, T) => whiteMap(f, T, { booth: ramp(T, tCol, 3.2) }), push(1, 1.05, 240, 135, 240, 135, 3)),
      // the key, colour by colour as they're named: yellow and red, pink, purple, light blue, dark blue, black
      mk(tRed, (f, T) => whiteMap(f, T, { booth: 1, legend: 2 / 7 + ramp(T, tRed + 1.2, tBlack - tRed - 0.6) * 5 / 7 }), push(1.2, 2.2, 300, 170, 420, 211, 1.4)),
      mk(t2, (f, T) => whiteMap(f, T, { booth: 1, names: ['FLOWER AND DEAN ST', 'THRAWL ST', 'DORSET ST'] }), push(1, 2.1, 240, 135, 190, 80, 4)),
    );
    note('Richest city in the world', A('city', 0, 'richest'), A('city', 0, 'but'));
    note('Charles Booth', A('city', 1, 'charles'), tCol);
    note('Coloured street by street', tCol, tRed, 'sub');
  }
  {
    const t0 = L('lodging', 0), t1 = L('lodging', 1), tM = A('lodging', 1, 'money');
    const t2 = L('lodging', 2), tWh = A('lodging', 2, 'workhouse'), tBr = A('lodging', 2, 'break'), tWa = A('lodging', 2, 'walk');
    add(
      mk(t0, (f, T) => lodgeStats(f, T, { n: ramp(T, t0 + 0.3, 2.4), people: ramp(T, A('lodging', 0, 'eight'), 2) }), hold(1, 240, 135)),
      mk(t1, (f, T) => dorm(f, T), push(1, 1.7, 240, 135, 240, 70, 3)),
      mk(tM, (f, T) => pennies(f, T, { n: ramp(T, tM, 1.2) * 4 }), hold(1, 240, 135)),
      mk(t2, (f, T) => turnedAway(f, T, { u: 0.2 }), push(1.2, 1.3, 240, 150, 240, 150, 2)),
      mk(tWh, (f, T) => workhouse(f, T), push(1, 1.2, 240, 135, 260, 150, 3)),
      mk(tBr, (f, T) => workhouse(f, T, { morning: true }), push(1.1, 1, 240, 135, 240, 135, 2)),
      mk(tWa, st(tWa, () => 150, lone), (s) => ({ z: 2.2, x: 170 + 9 * (s + 1) - 150 + 7, y: 190 })),
    );
    note('4d a bed', A('lodging', 1, 'fourpence'), tM);
    note('UNTIL DAWN', A('lodging', 2, 'dawn', 0, 0.3), E('lodging', 2) + 0.3, 'pill');
  }
  {
    const t0 = L('beats', 0), tC = A('beats', 0, 'constables'), t1 = L('beats', 1);
    add(
      mk(t0, (f, T) => alley(f, T, { shadow: 0, fog: 1.1 }), push(1.15, 1.45, 225, 150, 240, 150, 3)),
      mk(tC, (f, T) => beatMap(f, T), push(1, 1.25, 240, 135, 200, 115, 4)),
      mk(t1, (f, T) => beatMap(f, T), push(1.25, 2.2, 200, 115, 130, 132, 1.2)),
    );
    note('Every 15 minutes or so', A('beats', 0, 'quarter'), t1);
  }

  // ================================================================ The five
  {
    const c = scene('five').start;
    const ws: [string, number][] = [['mary', 0], ['annie', 0], ['elizabeth', 0], ['catherine', 0], ['mary', 1]];
    const ts = ws.map(([w, n]) => A('five', 0, w, n, 0.2));
    add(mk(c, (f, T) => memorial(f, T, { lit: 0, names: 5 }), push(1, 1.1, 240, 120, 240, 120, 1.2), 0.4));
    ts.forEach((t, k) => add(mk(t, (f, T) => memorial(f, T, { lit: k + ramp(T, t, 0.8), names: 5 }), push(2.3, 2.5, 48 + k * 96, 108, 48 + k * 96, 108, 1.4))));
    const names = ['Mary Ann Nichols', 'Annie Chapman', 'Elizabeth Stride', 'Catherine Eddowes', 'Mary Jane Kelly'];
    names.forEach((n, k) => note(n, ts[k], k < 4 ? ts[k + 1] : E('five', 0) + 0.4));
  }
  const bio = (who: 'nichols' | 'chapman' | 'stride' | 'eddowes' | 'kelly', t0: number) => mk(t0, (f, T) => bioCard(f, T, { who, u: ramp(T, t0 + 0.2, 2.5) }), push(1, 1.06, 240, 135, 200, 135, 5));
  const pic = (who: 'nichols' | 'chapman' | 'stride' | 'eddowes' | 'kelly', t0: number) => mk(t0, (f, T) => bioCard(f, T, { who }), push(1.1, 1.7, 300, 135, 360, 135, 2));
  const pins = (n: number, t0: number, focus: [number, number]) =>
    mk(t0, (f, T) => whiteMap(f, T, { pins: ALL5.slice(0, n), pinU: (n - 1 + ramp(T, t0 + 0.3, 0.6)) / n }), push(1.1, 1.7, 240, 135, focus[0], Math.max(60, focus[1]), 2.5));
  {
    add(
      bio('nichols', scene('nichols').start),
      mk(A('nichols', 1, 'turned'), (f, T) => turnedAway(f, T, { u: ramp(T, A('nichols', 1, 'turned'), 4.5) }), push(1.3, 1.15, 250, 150, 240, 145, 4)),
      pins(1, A('nichols', 1, 'killed'), MP(PLACES.nichols.at)),
    );
    note('31 AUG 1888', A('nichols', 1, 'killed'), E('nichols', 1) + 0.3, 'pill');
    add(
      bio('chapman', scene('chapman').start),
      pic('chapman', A('chapman', 0, 'windsor')),
      mk(L('chapman', 1), (f, T) => bioCard(f, T, { who: 'chapman' }), push(1, 1.6, 200, 135, 130, 128, 1.5)),
      pins(2, A('chapman', 1, 'found'), MP(PLACES.chapman.at)),
    );
    note('8 SEPT 1888', A('chapman', 1, 'found'), E('chapman', 1) + 0.3, 'pill');
    add(
      bio('stride', scene('stride').start),
      pic('stride', A('stride', 0, 'sweden')),
      pins(3, A('stride', 0, 'found'), MP(PLACES.stride.at)),
    );
    note('30 SEPT 1888, 1 AM', A('stride', 0, 'found'), E('stride', 0) + 0.3, 'pill');
    add(
      pins(4, scene('eddowes').start, MP(PLACES.eddowes.at)),
      bio('eddowes', A('eddowes', 0, 'she')),
      pic('eddowes', A('eddowes', 0, 'hops')),
      mk(A('eddowes', 0, 'police'), (f, T) => station(f, T, { u: 0 }), push(1.2, 1.5, 240, 150, 240, 140, 3)),
    );
    note('30 SEPT 1888, 1:44 AM', A('eddowes', 0, 'mitre'), A('eddowes', 0, 'she'), 'pill');
    add(
      bio('kelly', scene('kelly').start),
      pic('kelly', A('kelly', 0, 'indoors')),
      pins(5, A('kelly', 0, 'ninth'), MP(PLACES.kelly.at)),
    );
    note('9 NOV 1888', A('kelly', 0, 'ninth'), E('kelly', 0) + 0.4, 'pill');
  }
  {
    const t0 = L('fivemap', 0), tLo = A('fivemap', 0, 'lodging'), t1 = L('fivemap', 1), tH = A('fivemap', 1, 'historian');
    const t2 = L('fivemap', 2), tN = A('fivemap', 2, 'nowhere');
    add(
      mk(t0, (f, T) => whiteMap(f, T, { pins: ALL5, mile: ramp(T, A('fivemap', 0, 'mile'), 1.4), lodging: ramp(T, tLo, 1) }), push(1, 1.15, 240, 135, 245, 125, 5)),
      mk(t1, (f, T) => pressStack(f, T, { n: ramp(T, t1, 2.8) * 4, heads: ['THE EAST END', 'WHITECHAPEL', 'UNFORTUNATES', 'ANOTHER TRAGEDY'] }), push(1, 1.15, 240, 135, 270, 120, 4.5)),
      mk(tH, (f, T) => book(f, T), push(1, 1.2, 240, 135, 260, 150, 6)),
      mk(t2, (f, T) => memorial(f, T, { lit: 5, names: 5 }), push(1, 1.06, 240, 120, 240, 115, 2.8)),
      mk(tN, st(tN, () => 150, lone), (s) => ({ z: 2.2, x: 170 + 9 * (s + 1) - 150 + 7, y: 190 })),
    );
    note('Historian Hallie Rubenhold', tH, A('fivemap', 1, 'evidence'));
    note('No evidence for at least 3', A('fivemap', 1, 'evidence'), t2);
    note('Poverty', A('fivemap', 2, 'poverty,'), tN);
  }

  // ================================================================ The double event
  {
    const c = scene('double').start, t1 = L('double', 1), tWh = A('double', 1, 'whistles'), t2 = L('double', 2), tCa = A('double', 2, 'catherine');
    const t3 = L('double', 3), tEm = A('double', 3, 'empty'), t4 = L('double', 4), tWo = A('double', 4, 'woman'), tPa = A('double', 4, 'passage');
    const t5 = L('double', 5), tFo = A('double', 5, 'fourteen'), tWa = A('double', 5, 'walked');
    const se: (keyof typeof PLACES)[] = ['stride', 'eddowes'];
    add(
      P(mk(c, (f, T) => whiteMap(f, T, { pins: se }), push(1, 1.2, 240, 135, 200, 160, 4), 0.4), push(1, 1, 80, 160, 290, 190, Math.max(2, t1 - c - 1))),
      mk(t1, (f, T) => cart(f, T, { u: ramp(T, A('double', 1, 'drove'), 4.5) }), push(1, 1.35, 240, 135, 280, 150, 5)),
      mk(tWh, st(tWh, (l) => 100 + l * 30, running), push(1.3, 1.2, 240, 170, 240, 165, 2)),
      P(mk(t2, (f, T) => whiteMap(f, T, { pins: se, route: [{ a: PLACES.stride.at, b: PLACES.eddowes.at, u: ramp(T, t2 + 0.3, 1.8), label: '3/4 MILE WEST' }] }), push(1.1, 1.4, 240, 150, 180, 160, 2.5)), push(1, 1, 290, 190, 80, 150, 2.2)),
      mk(tCa, (f, T) => station(f, T, { u: ramp(T, A('double', 2, 'let'), 4) }), push(1.25, 1.1, 240, 150, 200, 150, 4)),
      P(mk(t3, (f, T) => mitrePlan(f, T, { watkins: ramp(T, t3 + 0.3, Math.max(2, tEm - t3)), trail: 1, clock: [1, 30], empty: ramp(T, tEm, 0.4) }), push(1, 1.1, 240, 135, 240, 135, 4)), push(1, 1, 190, 150, 210, 140, 4)),
      P(mk(t4, (f, T) => mitrePlan(f, T, { watkins: -1, trail: 1, clock: [1, 35], men: ramp(T, A('double', 4, 'three'), 1), pair: ramp(T, tWo, 0.6) }), push(1, 1.1, 240, 135, 250, 120, 3)), push(1, 1.05, 335, 135, 335, 130, 3)),
      P(mk(tPa, (f, T) => mitrePlan(f, T, { watkins: -1, trail: 1, clock: [1, 35], men: 1, pair: 1 }), push(1.1, 1.9, 250, 120, 300, 112, 1.4)), push(1.05, 1.3, 335, 130, 340, 125, 1.4)),
      mk(t5, (f, T) => mitrePlan(f, T, { watkins: ramp(T, t5 + 0.3, 2.5), trail: 1, clock: [1, 44], bar: ramp(T, tFo, 1.2), exits: ramp(T, tWa, 1) }), push(1, 1.05, 240, 135, 240, 135, 6)),
    );
    note('30 SEPT 1888', c + 0.2, t1, 'pill');
    note('1:00 AM', A('double', 1, 'one'), t2, 'pill');
    note('Louis Diemschutz', A('double', 1, 'louis'), tWh);
    note('Police whistles', tWh, t2);
    note('Released about 1 AM', A('double', 2, 'let'), t3);
    note('1:30 AM', A('double', 3, 'half'), t4, 'pill');
    note('PC Edward Watkins', A('double', 3, 'edward'), tEm);
    note('Empty', tEm, t4);
    note('ABOUT 1:35 AM', A('double', 4, 'about'), t5, 'pill');
    note('1:44 AM', A('double', 5, 'one'), E('double', 5) + 0.3, 'pill');
    note('About 14 minutes', tFo, E('double', 5) + 0.3);
  }
  {
    const t0 = L('apron', 0), tTw = A('apron', 0, 'two'), t1 = L('apron', 1), tD = A('apron', 1, 'doorway'), tAb = A('apron', 1, 'above');
    const t2 = L('apron', 2), tSir = A('apron', 2, 'sir'), tHa = A('apron', 2, 'half'), tWi = A('apron', 2, 'wiped');
    const ap: [number, number] = SPOTS.goulston as [number, number];
    add(
      mk(t0, (f, T) => whiteMap(f, T, { city: ramp(T, t0 + 0.4, 1), forces: ramp(T, tTw, 1), pins: ['eddowes', 'stride'] }), push(1, 1.3, 240, 135, 130, 140, 4)),
      mk(t1, (f, T) => whiteMap(f, T, { city: 1, forces: 1, pins: ['eddowes'], route: [{ a: PLACES.eddowes.at, b: ap, u: ramp(T, t1 + 0.3, 1.2) }], marks: [{ at: ap, label: 'APRON, ABOUT 2:55 AM', u: ramp(T, t1 + 1.4, 0.3) }] }), push(1.2, 1.9, 130, 140, 140, 120, 2.5)),
      mk(tD, (f, T) => goulston(f, T, { apron: 1, chalk: 0 }), push(1.2, 1.5, 240, 160, 290, 200, 2.5)),
      mk(tAb, (f, T) => goulston(f, T, { apron: 1, chalk: ramp(T, A('apron', 1, 'chalked'), 1.6) }), push(1.5, 2.6, 290, 160, 292, 112, 2)),
      mk(t2, (f, T) => goulston(f, T, { apron: 1, camera: ramp(T, t2 + 0.4, 1.4) }), push(1.6, 1.2, 300, 140, 290, 150, 3)),
      mk(tSir, (f, T) => portraitCard(f, T, { name: 'SIR CHARLES WARREN', role: 'COMMISSIONER', role2: 'METROPOLITAN POLICE', bust: { uniform: true, tache: 'big', hair: 'short' } }), push(1, 1.06, 240, 135, 240, 150, 5)),
      mk(tHa, (f, T) => goulston(f, T, { apron: 1, dawn: ramp(T, tHa, 3), wipe: ramp(T, tWi - 0.6, 2.4) }), push(1.6, 2.3, 300, 140, 292, 112, 3)),
    );
    note('City of London Police', A('apron', 0, 'own'), tTw);
    note('Two police forces', tTw, t1);
    note('Goulston Street', tD, tAb);
    note('ABOUT 5:30 AM', tHa, E('apron', 2) + 0.4, 'pill');
    note('Wiped before dawn', tWi, E('apron', 2) + 0.4);
  }

  // ================================================================ The letters
  {
    const c = scene('dearboss').start, tRed = A('dearboss', 0, 'red'), tDear = A('dearboss', 0, 'dear');
    const t1 = L('dearboss', 1), tSig = A('dearboss', 1, 'signed'), t2 = L('dearboss', 2), tPc = A('dearboss', 2, 'postcard');
    add(
      mk(c, (f, T) => dearBoss(f, T, { env: ramp(T, c + 0.3, 1), lines: 0 }), push(1.5, 1.9, 120, 90, 100, 80, 3), 0.4),
      mk(tRed, (f, T) => dearBoss(f, T, { lines: ramp(T, tDear, 0.9) * 0.25 }), push(1.3, 1.6, 330, 110, 300, 80, 2.5)),
      mk(t1, (f, T) => dearBoss(f, T, { lines: 0.25 + ramp(T, t1 + 0.2, tSig - t1 - 0.6) * 0.75 }), push(1.9, 1.7, 300, 60, 330, 110, tSig - t1)),
      mk(tSig, (f, T) => dearBoss(f, T, { sig: ramp(T, tSig + 0.3, 1.2) }), push(1.6, 2.1, 330, 170, 330, 228, 1.5)),
      mk(t2, (f, T) => dearBoss(f, T, { sig: 1, card: ramp(T, tPc, 1) }), push(1, 1.6, 240, 135, 110, 190, 3)),
    );
    note('Central News Agency', A('dearboss', 0, 'central'), tRed);
    note('27 SEPT 1888', c + 0.3, tRed, 'pill');
    note('Signed: Jack the Ripper', tSig + 1, t2);
    note('1 OCT 1888', tPc, E('dearboss', 2) + 0.3, 'pill');
  }
  {
    const t0 = L('posters', 0), tN = A('posters', 0, 'newspapers'), tWo = A('posters', 0, 'world');
    const t1 = L('posters', 1), tSe = A('posters', 1, 'senior');
    add(
      mk(t0, (f, T) => poster(f, T, { u: ramp(T, t0 + 0.2, 1.2) }), push(1, 1.35, 240, 135, 240, 175, 4)),
      mk(tN, (f, T) => pressStack(f, T, { n: ramp(T, tN, 1.5) * 4 }), push(1.05, 1, 240, 135)),
      mk(tWo, (f, T) => world(f, T, { n: ramp(T, tWo, 2.2) * 7 }), push(1.15, 1, 225, 105, 240, 135, 2.5)),
      mk(t1, (f, T) => copycats(f, T, { n: ramp(T, t1, 2.4) * 90 }), push(1, 1.1, 240, 135)),
      mk(tSe, (f, T) => hoax(f, T, { u: ramp(T, tSe, 6) }), push(1.1, 1.45, 240, 135, 290, 140, 6)),
    );
    note('Hundreds of hoaxes', A('posters', 1, 'hundreds'), tSe);
    note("A journalist's hoax?", A('posters', 1, 'journalist'), E('posters', 1) + 0.3);
  }
  {
    const t0 = L('lusk', 0), t1 = L('lusk', 1), tG = A('lusk', 1, 'group'), t2 = L('lusk', 2), tIn = A('lusk', 2, 'inside');
    add(
      mk(t0, (f, T) => luskParcel(f, T, { letter: 0 }), push(1.3, 1.6, 140, 150, 140, 150, 3)),
      mk(t1, (f, T) => luskWall(f, T), push(1.8, 2.1, 240, 104, 240, 104, 2.4)),
      mk(tG, st(tG, (l) => 300 + l * 9, patrol), push(1.5, 1.6, 150, 180, 190, 180, 2)),
      mk(t2, (f, T) => luskParcel(f, T, { letter: 0 }), push(1.5, 1.8, 140, 150, 140, 150, 1.6)),
      mk(tIn, (f, T) => luskParcel(f, T, { letter: ramp(T, A('lusk', 2, 'letter'), 0.8) }), push(1.1, 1.3, 240, 135, 320, 115, 4.5)),
    );
    note('George Lusk', A('lusk', 1, 'george'), A('lusk', 1, 'whitechapel'));
    note('Whitechapel Vigilance Committee', A('lusk', 1, 'whitechapel'), t2);
    note('16 OCT 1888', A('lusk', 2, 'sixteenth', 0, 0.3), t2 + 3.5, 'pill');
    note('From Hell', A('lusk', 2, 'from'), E('lusk', 2) + 0.3);
  }

  // ================================================================ The hunt
  {
    const c = scene('police').start, tIn = A('police', 0, 'inspector'), t1 = L('police', 1), tMo = A('police', 1, 'more');
    add(
      mk(c, st(c, (l) => 200 + l * 10, constables), push(1.4, 1.2, 240, 172, 240, 165, 3), 0.4),
      mk(tIn, (f, T) => portraitCard(f, T, { name: 'FREDERICK ABBERLINE', role: 'DETECTIVE INSPECTOR', role2: 'SCOTLAND YARD', bust: { hair: 'side', chops: true, tache: 'big', coat: 'ink0' } }), push(1, 1.06, 240, 135, 240, 150, 5)),
      mk(t1, st(t1, () => 290, doorToDoor), push(1.5, 1.7, 240, 170, 250, 170, 3)),
      mk(tMo, (f, T) => funnel(f, T, { u: ramp(T, tMo, A('police', 1, 'eighty') - tMo + 0.8) }), push(1, 1.05, 240, 135)),
    );
    note('House to house', A('police', 1, 'house'), tMo);
  }
  {
    const t0 = L('hounds', 0);
    add(mk(t0, (f, T) => hounds(f, T - t0 + 1), push(1.8, 1.3, 200, 205, 240, 160, 7)));
    note('Barnaby and Burgho', A('hounds', 0, 'barnaby'), A('hounds', 0, 'but'));
    note('Never used on the case', A('hounds', 0, 'never'), E('hounds', 0) + 0.3);
  }
  {
    const t0 = L('tools', 0), t1 = L('tools', 1);
    const xs = [A('tools', 1, 'fingerprints'), A('tools', 1, 'blood'), A('tools', 1, 'dna'), A('tools', 1, 'crime'), A('tools', 1, 'radio')];
    const tWh = A('tools', 1, 'whistle');
    add(
      mk(t0, (f, T) => tools(f, T, { x: [0, 0, 0, 0, 0] }), push(1.1, 1, 240, 120, 240, 135, 3)),
      mk(t1, (f, T) => tools(f, T, { x: xs.map((t) => ramp(T, t + 0.3, 0.4)), whistle: ramp(T, tWh - 0.6, 0.6) }),
        (s) => { const T = s + t1; return T < tWh - 0.6 ? { z: 1.25, x: 180, y: 135 } : { z: 1.25 + 0.55 * ease(clamp01((T - tWh + 0.6) / 1)), x: 180 + 210 * ease(clamp01((T - tWh + 0.6) / 1)), y: 135 }; }),
    );
  }
  {
    const t0 = L('witnesses', 0), tMen = A('witnesses', 0, 'men'), t1 = L('witnesses', 1);
    add(
      mk(t0, (f, T) => witnesses(f, T, { u: 1 }), push(1, 1.15, 240, 135, 180, 135, 2)),
      mk(tMen, (f, T) => witnesses(f, T, { u: 1 }), push(1.15, 1.15, 180, 135, 300, 135, 1)),
      mk(t1, (f, T) => alley(f, T, { shadow: ramp(T, t1 + 0.4, 0.8) * 0.9, fog: 1.3 }), push(1.1, 1.45, 240, 142, 240, 150, 3.6)),
    );
  }

  // ================================================================ The suspects
  {
    const c = scene('suspects').start, t1 = L('suspects', 1), tWr = A('suspects', 1, 'wrote');
    add(
      mk(c, (f, T) => board(f, T, { q: 1, many: ramp(T, A('suspects', 0, 'hundred') - 0.4, 1.8) }), push(1.2, 1, 240, 110, 240, 135, 3), 0.4),
      mk(t1, (f, T) => portraitCard(f, T, { name: 'SIR MELVILLE MACNAGHTEN', role: 'SCOTLAND YARD', role2: 'ASSISTANT CHIEF CONSTABLE', bust: { hair: 'short', tache: 'walrus' } }), push(1, 1.06, 240, 135, 240, 150, 4)),
      mk(tWr, (f, T) => memo(f, T, { ring: 0 }), push(1, 1.5, 240, 135, 220, 140, 5)),
    );
    note('100+ accused', A('suspects', 0, 'hundred'), t1);
    note('1894', A('suspects', 1, '1894,', 0, 0.3), tWr + 2.5, 'pill');
    const card = (who: 'druitt' | 'ostrog' | 'kosminski', t0: number, tAg: number, end: number) => add(
      mk(t0, (f, T) => suspectCard(f, T, { who, u: ramp(T, t0 + 0.2, 1.5) }), push(1, 1.25, 240, 135, 200, 130, 3)),
      mk(tAg, (f, T) => suspectCard(f, T, { who }), push(1.25, 1.5, 200, 140, 330, 170, 1.4)),
      mk(end, (f, T) => suspectCard(f, T, { who }), push(1.5, 1, 330, 170, 240, 135, 1)),
    );
    card('druitt', scene('druitt').start, A('druitt', 0, 'but'), A('druitt', 0, 'nothing'));
    card('ostrog', scene('ostrog').start, A('ostrog', 0, 'researchers'), E('ostrog', 0) - 0.6);
    card('kosminski', scene('kosminski').start, A('kosminski', 1, 'no'), E('kosminski', 1) - 0.8);
    const ts = [scene('others').start, A('others', 1, 'painter'), A('others', 1, 'diary')];
    const tNo = A('others', 2, 'not');
    add(
      ...ts.map((t, k) => mk(t, (f, T) => others(f, T, { n: k + ramp(T, t, 0.4) }), push(1.4, 1.6, 89 + k * 155, 120, 89 + k * 155, 120, 2))),
      mk(tNo, (f, T) => others(f, T, { n: 3, stamp: ramp(T, A('others', 2, 'solid'), 0.25) }), push(1.15, 1, 240, 150, 240, 135, 1.5)),
    );
  }

  // ================================================================ The DNA claim
  {
    const c = scene('shawl').start, t1 = L('shawl', 1);
    add(
      mk(c, (f, T) => lab(f, T, { helix: ramp(T, c + 0.8, 1.2), stamp: 0 }), push(1, 1.15, 240, 135, 230, 150, 3), 0.4),
      mk(t1, (f, T) => shawl(f, T, { tags: ramp(T, A('shawl', 1, 'said'), A('shawl', 1, 'auction') - A('shawl', 1, 'said') + 0.6) }), push(1, 1.12, 240, 130, 240, 140, 7)),
    );
    note('2019', c + 0.2, A('shawl', 0, 'two'), 'pill');
    const m0 = L('mtdna', 0), m1 = L('mtdna', 1), tCo = A('mtdna', 1, 'compared');
    add(
      mk(m0, (f, T) => lab(f, T, { helix: 1, stamp: 0 }), push(1.15, 1.6, 230, 150, 220, 140, 2)),
      mk(A('mtdna', 0, 'mitochondrial'), (f, T) => mtTree(f, T, { u: ramp(T, A('mtdna', 0, 'mother'), 4.5) }), push(1, 1.04, 240, 135, 240, 135, 6)),
      mk(m1, (f, T) => mtTree(f, T, { u: 1 }), push(1.04, 1, 240, 135)),
      mk(tCo, (f, T) => mtTree(f, T, { compare: ramp(T, tCo, 1) }),
        (s) => { const T = s + tCo; const k = T < A('mtdna', 1, 'another') ? 0 : T < A('mtdna', 1, 'both') ? 1 : 2; return k === 2 ? { z: 1, x: 240, y: 135 } : { z: 1.35, x: 240, y: k === 0 ? 80 : 200 }; }),
    );
    note('Jari Louhelainen and David Miller', A('mtdna', 0, 'jari'), A('mtdna', 0, 'mitochondrial'));
    const p = [L('problems', 0), L('problems', 1), L('problems', 2), L('problems', 3), L('problems', 4)];
    add(
      mk(p[0], (f, T) => problems(f, T, { n: 0 }), push(1.1, 1, 240, 130, 240, 135, 1.5)),
      ...[0, 1, 2].map((k) => mk(p[k + 1], (f, T) => problems(f, T, { n: k + ramp(T, p[k + 1] + 0.2, 0.4) }), push(1.2, 1.35, 87 + k * 154, 140, 87 + k * 154, 140, 2))),
      mk(p[4], (f, T) => problems(f, T, { n: 3, open: ramp(T, A('problems', 4, 'open') - 0.2, 0.25) }), push(1.2, 1, 240, 150, 240, 135, 1.2)),
    );
  }

  // ================================================================ The legacy
  {
    const c = scene('legacy').start, t1 = L('legacy', 1), tSt = A('legacy', 1, 'story'), t2 = L('legacy', 2), tBo = A('legacy', 2, "booth's");
    const tRe = A('legacy', 2, 'reformers'), tCl = A('legacy', 2, 'cleared');
    add(
      mk(c, (f, T) => timeline(f, T, { marks: 5, ext: ramp(T, A('legacy', 0, 'stopped'), 2.2) }), push(1.25, 1, 172, 139, 240, 135, 2.6), 0.4),
      mk(t1, (f, T) => newsboy(f, T), push(1.9, 2.2, 248, 182, 258, 182, 5)),
      mk(tSt, (f, T) => world(f, T, { n: ramp(T, tSt, 2.2) * 7 }), push(1.15, 1, 225, 105, 240, 135, 2.5)),
      mk(t2, (f, T) => slum(f, T, { u: 0 }), push(1.1, 1.25, 240, 165, 195, 158, 4.5)),
      mk(tBo, (f, T) => boothShelf(f, T), push(1, 1.1, 240, 135, 240, 160, 3)),
      mk(tRe, (f, T) => slum(f, T, { u: 0 }), push(1.25, 1.1, 195, 158, 240, 150, 2)),
      mk(tCl, (f, T) => slum(f, T, { u: ramp(T, tCl - 0.1, 1.3) }), hold(1, 240, 135)),
    );
    note('Fear sells', A('legacy', 1, 'fear'), tSt);
    note('1890s', tCl, E('legacy', 2) + 0.4, 'pill');
  }
  {
    const c = scene('takeaway').start, t1 = L('takeaway', 1);
    add(
      mk(c, (f, T) => alley(f, T, { shadow: 0.9 * (1 - ramp(T, A('takeaway', 0, 'know'), 1.8)), fog: 1.4 }), push(1.2, 1.5, 240, 140, 240, 150, 3.8), 0.4),
      mk(t1, (f, T) => memorial(f, T, { lit: ramp(T, A('takeaway', 1, 'mary'), A('takeaway', 1, 'jane') - A('takeaway', 1, 'mary') + 0.6) * 5, names: 5 }), push(1, 1.12, 240, 125, 240, 115, 9)),
    );
    note('Remember their names', A('takeaway', 1, 'remembered'), S[S.length - 1].start);
  }
  // ================================================================ end card
  const cEnd = S[S.length - 1].start;
  add(mk(cEnd, st(cEnd, (l) => 900 + l * 8), undefined, 0.5));

  for (let k = 1; k < shots.length; k++) if (shots[k].t0 < shots[k - 1].t0) throw new Error(`shot ${k} out of order: ${shots[k].t0} < ${shots[k - 1].t0}`);
  let n = 0;
  const chapters = S.filter((s) => s.chapter && s.chapter !== 'Intro').map((s) => ({ t0: s.start, title: s.chapter as string, n: ++n }));
  return { shots, notes, chapters, cEnd };
})();

export const LayersL: React.FC<{ t: number; portrait?: boolean }> = ({ t, portrait }) => {
  const ch = planL.chapters.filter((c) => t >= c.t0 && t < c.t0 + 4).pop();
  const c8 = planL.cEnd;
  return (
    <>
      <HPShots t={t} shots={planL.shots} portrait={portrait} />
      <Notes t={t} notes={planL.notes} portrait={portrait} />
      {ch && !portrait ? <Heading t={t - ch.t0} chapter={ch.n} title={ch.title} /> : null}
      {t < c8 ? <Caption t={t} chunks={chunksL} portrait={portrait} /> : null}
      {t >= c8 ? <EndCard t={t - c8} line1="Explained in Pixels" line2="The whole world in pixel art" portrait={portrait} /> : null}
    </>
  );
};

const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const RipperLong: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <LayersL t={frame / fps} />
      <Audio src={staticFile('ripper-long-mix.wav')} />
    </AbsoluteFill>
  );
};

// contact sheet: frame k shows 60% into shot k
export const RipperLongSheet: React.FC = () => {
  const k = useCurrentFrame();
  const sh = planL.shots;
  const t0 = sh[k].t0, t1 = k + 1 < sh.length ? sh[k + 1].t0 : DURATION_L;
  return <AbsoluteFill style={STYLE}><LayersL t={t0 + (t1 - t0) * 0.6} /></AbsoluteFill>;
};

// The vertical Short: the double event, framed 9:16, then an end card pointing to the full video.
const SS = shortData.scenes;
const shortScene = SS[0], dbl = scene('double');
export const SHORT_END_L = SS[SS.length - 1].start;
export const SHORT_DURATION_L = shortData.duration;
const shortChunks = shortData.chunks as Word[][];
export const RipperLongShort: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const tf = Math.min(t, SHORT_END_L - 0.001) - shortScene.start + dbl.start;
  return (
    <AbsoluteFill style={STYLE}>
      <HPShots t={tf} shots={planL.shots} portrait />
      {t < SHORT_END_L ? <Notes t={tf} notes={planL.notes} portrait /> : null}
      {t < SHORT_END_L ? <Caption t={t} chunks={shortChunks} portrait /> : null}
      {t >= SHORT_END_L ? <EndCard t={t - SHORT_END_L} line1="Full documentary on the channel" line2="Jack the Ripper, explained in pixels" portrait /> : null}
      <Audio src={staticFile('ripper-long-short.wav')} />
    </AbsoluteFill>
  );
};

// Thumbnail: the figure at the end of the alley, the title and the question the video answers.
const FONT = "'Pixelify Sans', monospace";
export const ThumbLong: React.FC = () => (
  <AbsoluteFill style={STYLE}>
    <HPShots t={2} shots={[{ t0: 0, draw: (f, t) => alley(f, t, { shadow: 1, fog: 1.1 }), cam: () => ({ z: 1.4, x: 172, y: 148 }) }]} />
    <AbsoluteFill style={{ justifyContent: 'center', paddingLeft: 170, fontFamily: FONT }}>
      <div style={{ fontSize: 330, fontWeight: 700, color: '#fff6e0', lineHeight: 0.95, textShadow: '18px 18px 0 #000, 12px 0 0 #000, 0 12px 0 #000' }}>JACK<br />THE<br />RIPPER</div>
      <div style={{ marginTop: 50, display: 'inline-block', alignSelf: 'flex-start', background: '#c8321e', color: '#fff6e0', fontSize: 120, fontWeight: 700, lineHeight: 1.05, padding: '18px 48px 30px', border: '12px solid #fff6e0', boxShadow: '12px 12px 0 #000' }}>WHY WAS HE<br />NEVER CAUGHT?</div>
    </AbsoluteFill>
  </AbsoluteFill>
);

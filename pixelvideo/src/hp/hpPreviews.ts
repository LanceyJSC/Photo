import { Frame } from './core';
import { Scene } from './kit';
import { whitechapel } from './street';
import { board, memo, lab, timeline, newsboy, world, slum } from './sets3';
import { letterDesk, pressStack, copycats, hoax, luskWall, luskParcel, tally, hounds, chalkWall, checklist, archive } from './sets2';
import { alley, eastMap, calendar, lodging, pennies, river, memorial, doorstep } from './sets1';

import { Cam } from './HPShots';
import { whiteMap, londonMap, mitrePlan } from './sets4';
import { bioCard, lodgeStats, dorm, dearBoss, poster, funnel, tools, witnesses, suspectCard, others, shawl, mtTree, problems, book, boothShelf } from './sets6';
import { turnedAway, workhouse, cart, station, goulston, beatMap, portraitCard } from './sets5';
import { swedenFarm, hopGarden, windsorView } from './sets8';
export type HP = { name: string; draw: (f: Frame, t: number) => Scene; cam?: Cam };
export const HP_PREVIEWS: HP[] = [
  { name: 'windsor', draw: (f, t) => windsorView(f, t, { drive: 0.4 }) },
  { name: 'sweden', draw: (f, t) => swedenFarm(f, t, { ship: 0.4 }) },
  { name: 'kent', draw: (f, t) => hopGarden(f, t, { walk: 0.3 }) },
  { name: 'abb', draw: (f, t) => portraitCard(f, t, { name: 'FREDERICK ABBERLINE', role: 'DETECTIVE INSPECTOR', role2: 'SCOTLAND YARD', bust: { hair: 'side', chops: true, tache: 'big', coat: 'ink0' } }) },
  { name: 'shawl2', draw: (f, t) => shawl(f, t) },
  { name: 'stones', draw: (f, t) => workhouse(f, t, { morning: true }) },
  { name: 'cart', draw: (f, t) => cart(f, t, { u: 0.6 }) },
  { name: 'station', draw: (f, t) => station(f, t, { u: 0.4 }) },
  { name: 'goulston', draw: (f, t) => goulston(f, t, { camera: 1, wipe: 0.4 }) },
  { name: 'beat', draw: (f, t) => beatMap(f, t) },
  { name: 'b1', draw: (f, t) => bioCard(f, t, { who: 'nichols' }) },
  { name: 'b2', draw: (f, t) => bioCard(f, t, { who: 'chapman' }) },
  { name: 'b3', draw: (f, t) => bioCard(f, t, { who: 'stride' }) },
  { name: 'b4', draw: (f, t) => bioCard(f, t, { who: 'eddowes' }) },
  { name: 'b5', draw: (f, t) => bioCard(f, t, { who: 'kelly' }) },
  { name: 'stats', draw: (f, t) => lodgeStats(f, t, { people: 1 }) },
  { name: 'dorm', draw: (f, t) => dorm(f, t) },
  { name: 'boss', draw: (f, t) => dearBoss(f, t, { sig: 1, card: 1 }) },
  { name: 'poster', draw: (f, t) => poster(f, t) },
  { name: 'funnel', draw: (f, t) => funnel(f, t) },
  { name: 'tools', draw: (f, t) => tools(f, t, { x: [1, 1, 1, 0.5, 0], whistle: 1 }) },
  { name: 'wit', draw: (f, t) => witnesses(f, t) },
  { name: 'sus', draw: (f, t) => suspectCard(f, t, { who: 'kosminski' }) },
  { name: 'oth', draw: (f, t) => others(f, t, { stamp: 1 }) },
  { name: 'shawl', draw: (f, t) => shawl(f, t) },
  { name: 'tree', draw: (f, t) => mtTree(f, t) },
  { name: 'cmp', draw: (f, t) => mtTree(f, t, { compare: 1 }) },
  { name: 'prob', draw: (f, t) => problems(f, t, { open: 1 }) },
  { name: 'book', draw: (f, t) => book(f, t) },
  { name: 'shelf', draw: (f, t) => boothShelf(f, t) },
];
const OLD5: HP[] = [
  { name: 'turned', draw: (f, t) => turnedAway(f, t, { u: 0.7 }) },
  { name: 'queue', draw: (f, t) => workhouse(f, t) },
  { name: 'stones', draw: (f, t) => workhouse(f, t, { morning: true }) },
  { name: 'cart', draw: (f, t) => cart(f, t, { u: 0.6 }) },
  { name: 'station', draw: (f, t) => station(f, t, { u: 0.4 }) },
  { name: 'goulston', draw: (f, t) => goulston(f, t, { camera: 1, wipe: 0.4 }) },
  { name: 'beat', draw: (f, t) => beatMap(f, t) },
  { name: 'warren', draw: (f, t) => portraitCard(f, t, { name: 'SIR CHARLES WARREN', role: 'COMMISSIONER', role2: 'METROPOLITAN POLICE', bust: { uniform: true, tache: 'big', hair: 'short' } }) },
];
const OLD4: HP[] = [
  { name: 'london', draw: (f, t) => londonMap(f, t, { city: 1, east: 1, west: 1 }) },
  { name: 'booth', draw: (f, t) => whiteMap(f, t, { booth: 1, legend: 1, names: ['THRAWL ST', 'FLOWER AND DEAN ST', 'DORSET ST', 'WENTWORTH ST'] }) },
  { name: 'five', draw: (f, t) => whiteMap(f, t, { pins: ['nichols', 'chapman', 'stride', 'eddowes', 'kelly'], lodging: 1, mile: 1 }) },
  { name: 'forces', draw: (f, t) => whiteMap(f, t, { city: 1, forces: 1, pins: ['stride', 'eddowes'], route: [{ a: [886, 236], b: [-150, -62], u: 1, label: '3/4 MILE' }], marks: [{ at: [243, -175], label: 'APRON 2:55' }] }) },
  { name: 'plan', draw: (f, t) => mitrePlan(f, t, { watkins: 0.35, trail: 1, men: 1, pair: 1, clock: [1, 35] }) },
  { name: 'plan2', draw: (f, t) => mitrePlan(f, t, { watkins: 0.5, trail: 1, clock: [1, 44], bar: 1, exits: 1 }) },
];
const OLD3: HP[] = [
  { name: 'board', draw: (f, t) => board(f, t, { many: 1, q: 1, barber: 1, painter: 1, kos: 1, links: 1 }) },
  { name: 'memo', draw: (f, t) => memo(f, t, { ring: 1 }) },
  { name: 'lab', draw: (f, t) => lab(f, t, { helix: 1, stamp: 1 }) },
  { name: 'timeline', draw: (f, t) => timeline(f, t, { marks: 5, ext: 1 }) },
  { name: 'newsboy', draw: (f, t) => newsboy(f, t), cam: { z: 2, x: 250, y: 180 } },
  { name: 'world', draw: (f, t) => world(f, t, { n: 7 }) },
  { name: 'slum0', draw: (f, t) => slum(f, t, { u: 0 }) },
  { name: 'slum1', draw: (f, t) => slum(f, t, { u: 1 }) },
];
const OLD2: HP[] = [
  { name: 'letter', draw: (f, t) => letterDesk(f, t, { env: 1, write: 1, sig: 1 }) },
  { name: 'press', draw: (f, t) => pressStack(f, t, { n: 4 }) },
  { name: 'copycats', draw: (f, t) => copycats(f, t, { n: 90 }) },
  { name: 'hoax', draw: (f, t) => hoax(f, t, { u: 0.5 }) },
  { name: 'lusk', draw: (f, t) => luskWall(f, t) },
  { name: 'parcel', draw: (f, t) => luskParcel(f, t, { letter: 1 }) },
  { name: 'tally', draw: (f, t) => tally(f, t, { q: 1, held: 1 }) },
  { name: 'hounds', draw: (f, t) => hounds(f, t) },
  { name: 'chalk', draw: (f, t) => chalkWall(f, t, { wipe: 0.4 }) },
  { name: 'checklist', draw: (f, t) => checklist(f, t, { x: [1, 1, 0.5, 0] }) },
  { name: 'archive', draw: (f, t) => archive(f, t) },
];
const OLD1: HP[] = [
  { name: 'street', draw: (f, t) => whitechapel(f, t + 3, 700, { walkers: [{ kind: 'v', x0: 760, v: 10, y: 214 }, { kind: 'c', x0: 900, v: -12, y: 220 }] }) },
  { name: 'alley', draw: (f, t) => alley(f, t, { shadow: 1, fog: 1 }) },
  { name: 'map', draw: (f, t) => eastMap(f, t, { pins: 5, zones: 1 }) },
  { name: 'calendar', draw: (f, t) => calendar(f, t, { marks: 1, span: 1 }) },
  { name: 'lodging', draw: (f, t) => lodging(f, t, { deputy: 1 }) },
  { name: 'pennies', draw: (f, t) => pennies(f, t, { n: 4 }) },
  { name: 'river', draw: (f, t) => river(f, t, { fog: 0.5 }) },
  { name: 'memorial', draw: (f, t) => memorial(f, t, { lit: 3, names: 5 }) },
  { name: 'doorstep', draw: (f, t) => doorstep(f, t), cam: { z: 2.2, x: 150, y: 180 } },
];
void OLD1; void whitechapel; void alley; void eastMap; void calendar; void lodging; void pennies; void river; void memorial; void doorstep;
void OLD2; void OLD3; void OLD4; void OLD5;

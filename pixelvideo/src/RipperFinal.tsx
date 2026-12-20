// Jack the Ripper: the full documentary in the hybrid style. Pixel art tells the story; the real 1890s Ordnance Survey
// map shows every real place (pins, routes and beats are placed from latitude and longitude, or from points read off
// the large-scale sheets); real photographs and the real letters appear where the narration names them.
// House rules: no blood, no bodies, no re-enactments; the killer is only ever a faceless shape; the Lusk box stays
// closed; on the letters only harmless phrases are highlighted; the women are named and remembered.
import React from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper-long.json';
import { Cam } from './hp/HPShots';
import { Caption, EndCard, Notes, NoteT, Word } from './Overlay';
import { Frame } from './hp/core';
import { Scene, clamp01, ease, ramp } from './hp/kit';
import { whitechapel, Walker } from './hp/street';
import { alley, pennies, memorial } from './hp/sets1';
import { pressStack, copycats, hoax, luskParcel, hounds } from './hp/sets2';
import { memo, lab, timeline, newsboy, world, slum } from './hp/sets3';
import { TWEED, cart, goulston, portraitCard, station, turnedAway, workhouse } from './hp/sets5';
import { bioCard, book, boothShelf, dearBoss, dorm, funnel, lodgeStats, mtTree, others, poster, problems, shawl, suspectCard, tools, witnesses } from './hp/sets6';
import { suspectsBoard } from './hp/sets7';
import { hopGarden, swedenFarm, windsorView } from './hp/sets8';
import { DShot, DocShots, Plate, Spotlight, Strap, Vignette, Credit, Cam as DCam, camKeys, Proj } from './doc/engine';
import { AMBER, CREAM, GeoCam, GeoMap, GeoProj, MapCredit, PixLabel, PixPin, geoAt, geoKeys, ll as LL } from './doc/geomap';
import { BoothKey, MI, MinuteBar, Person, PixClock, PixRoute, PixTag, Rings, WC, along } from './doc/marks';
import { Contents, OPEN_END, SITE, planOpen, px, xy } from './RipperOpen';
import ARCH from '../public/doc/arch/index.json';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
const S = data.scenes;
export const DURATION_F = data.duration;
type Sc = (typeof S)[number];
const scene = (set: string): Sc => {
  const s = S.find((x) => x.set === set);
  if (!s) throw new Error(`no scene "${set}"`);
  return s;
};
const L = (set: string, i: number, lead = 0.1) => scene(set).lines[i].start - lead;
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

// ---------------------------------------------------------------- shot builders
// pixel art: camera given time into the shot
const pr = (t0: number, draw: (f: Frame, T: number) => Scene, cam: (s: number) => Cam, fade = 0): DShot => px(t0, draw, (T) => cam(T - t0), fade);
const push = (z0: number, z1: number, x0: number, y0: number, x1 = x0, y1 = y0, d = 4) => (s: number): Cam => {
  const u = ease(clamp01(s / d));
  return { z: z0 + (z1 - z0) * u, x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u };
};
const hold = (z: number, x: number, y: number) => () => ({ z, x, y });
const st = (t0: number, camX: (l: number) => number, walkers: Walker[] = []) => (f: Frame, T: number) => whitechapel(f, T - t0, camX(T - t0), { walkers });
// the real map
const geo = (t0: number, keys: [number, GeoCam][], over: (T: number, p: GeoProj) => React.ReactNode, fade = 0): DShot => ({
  t0, fade,
  el: (T) => (
    <AbsoluteFill>
      <GeoMap cam={geoKeys(keys, T)}>{(p) => over(T, p)}</GeoMap>
      <MapCredit />
    </AbsoluteFill>
  ),
});
const at = (ll: readonly [number, number], wm: number): GeoCam => geoAt(ll[0], ll[1], wm);
const midLL = (a: readonly [number, number], b: readonly [number, number]): [number, number] => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
// screen points for a list of lat/lons
const pts = (p: GeoProj, lls: [number, number][]): [number, number][] => lls.map((q) => p(q[0], q[1]));

// a real photograph or document lying on a dark desk, under a slow push; small originals are kept small so they stay sharp
type Arch = { src: string; w: number; h: number; credit: string };
const AR = ARCH as Record<string, Arch>;
const fit = (a: Arch, m: number, dx = 0, dy = 0): DCam => ({ cx: a.w / 2 + dx, cy: a.h / 2 + dy, w: Math.max(a.w * m, (a.h * m * 16) / 9) });
const boxCam = (r: number[], m: number, dy = 0): DCam => ({ cx: r[0] + r[2] / 2, cy: r[1] + r[3] / 2 + dy, w: Math.max(r[2] * m, (r[3] * m * 16) / 9) });
const RR = (p: Proj, r: number[]): [number, number, number, number] => {
  const [x0, y0] = p.p(r[0], r[1]); const [x1, y1] = p.p(r[0] + r[2], r[1] + r[3]);
  return [x0, y0, x1 - x0, y1 - y0];
};
const doc = (t0: number, k: string, keys: (a: Arch) => [number, DCam][], over?: (T: number, p: Proj) => React.ReactNode, credit?: string, fade = 0, maxScale = 3.4): DShot => {
  const a = AR[k];
  return {
    t0, fade,
    el: (T) => {
      let c = camKeys(keys(a), T);
      if (3840 / c.w > maxScale) c = { ...c, w: 3840 / maxScale };
      return (
        <AbsoluteFill>
          <Plate src={a.src} iw={a.w} ih={a.h} cam={c} desk tone="sepia(0.2)">{(p) => (over ? over(T, p) : null)}</Plate>
          <Vignette k={0.4} />
          <Credit text={credit ?? 'Public domain · Wikimedia Commons'} />
        </AbsoluteFill>
      );
    },
  };
};
// a photograph framed like a print
const print = (t0: number, t1: number, k: string, h: number, credit: string, over?: (T: number) => React.ReactNode, fade = 0, dx = 0): DShot => {
  const a = AR[k];
  return {
    t0, fade,
    el: (T) => {
      const u = clamp01((T - t0) / (t1 - t0));
      const hh = h * (1 + 0.06 * ease(u));
      const w = (hh * a.w) / a.h;
      return (
        <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2a221b 0%, #120e0b 75%)' }}>
          <div style={{ position: 'absolute', left: 1920 + dx - w / 2, top: 1000 - hh / 2, width: w, height: hh, boxShadow: '0 30px 90px rgba(0,0,0,0.8)', outline: '16px solid #e9dfc8' }}>
            <Img src={staticFile(a.src)} style={{ width: '100%', height: '100%', filter: 'sepia(0.25) contrast(1.05)' }} />
          </div>
          {over ? over(T) : null}
          <MapCredit text={credit} />
        </AbsoluteFill>
      );
    },
  };
};

// ---------------------------------------------------------------- places
const W = (x: number, y: number) => WC(x, y); // a point read off the z18 sheet
const FLOWER_DEAN: [number, number][] = [W(2077, 1860), W(2357, 1827), W(2563, 1795)];
const THRAWL: [number, number][] = [W(2143, 1979), W(2383, 1950), W(2590, 1913)];
const DORSET: [number, number][] = [W(1637, 1693), W(1960, 1663)];
const GOULSTON = W(1925, 2281); // the doorway of Wentworth Model Dwellings
const BISHOPSGATE = W(980, 1905); // Bishopsgate police station, City of London Police
const BOUNDARY: [number, number][] = [W(1490, 2190), W(1561, 2284), W(1971, 2784), W(2091, 2904), W(2201, 3044), W(2311, 3084)]; // City / Metropolitan boundary
const LODGING = W(2330, 1890); // between Flower and Dean Street and Thrawl Street
// Mitre Square, read off the five-foot sheet
const M = (x: number, y: number) => MI(x, y);
const SQ_ENTRY = M(1060, 1313); // where Mitre Street opens into the square
const BEAT: [number, number][] = [
  [1060, 1313], [1080, 1200], [1147, 1083], [1247, 1060], [1200, 1171], [1080, 1200], [1060, 1313], [780, 1140], [420, 960], [520, 780], [620, 620], [800, 520], [1040, 400],
  [1407, 600], [1600, 773], [1767, 953], [1933, 1147], [2053, 1307], [2133, 1440], [1920, 1563], [1787, 1633], [1533, 1653], [1300, 1449], [1060, 1313],
].map(([x, y]) => M(x, y));
// Watkins coming up Mitre Street from Aldgate, through the square and out again
const WATKINS_IN: [number, number][] = [[1533, 1653], [1300, 1449], [1060, 1313], [1080, 1200], [1147, 1083], [1247, 1060], [1200, 1171], [1080, 1200], [1060, 1313], [780, 1140], [560, 1030]].map(([x, y]) => M(x, y));
const WATKINS_FIND: [number, number][] = [[1533, 1653], [1300, 1449], [1060, 1313], [1085, 1215]].map(([x, y]) => M(x, y));
const CHURCH_PASSAGE: [number, number][] = [[1247, 1060], [1340, 1011], [1427, 940], [1520, 860], [1600, 787]].map(([x, y]) => M(x, y));
const DUKE_ST_MEN: [number, number][] = [[1407, 600], [1600, 773], [1767, 953], [1880, 1080]].map(([x, y]) => M(x, y));
const PAIR = M(1575, 812); // the Duke Street end of Church Passage
const EXITS: [number, number][][] = [
  [[1100, 1190], [1060, 1313], [800, 1152]],
  [[1240, 1070], [1427, 940], [1600, 787]],
  [[1147, 1083], [1080, 960], [1000, 840]],
].map((e) => e.map(([x, y]) => M(x, y)));
const mitreCam = (wpx: number, cx = 1285, cy = 1020): GeoCam => {
  const [x, y] = LL(...M(cx, cy));
  return { x, y, w: wpx / 4 };
};

// people on the street
const lone: Walker[] = [{ kind: 'w', x0: 170, v: 9, y: 213 }, { kind: 'c', x0: 560, v: -7, y: 220 }];
const patrol: Walker[] = [
  { kind: 'v', x0: 390, v: 12, y: 214, swap: TWEED }, { kind: 'v', x0: 418, v: 12, y: 219, ph: 1, swap: TWEED }, { kind: 'v', x0: 446, v: 12, y: 212, ph: 2, swap: TWEED },
  { kind: 'w', x0: 720, v: -10, y: 216 },
];
const constables: Walker[] = [0, 1, 2, 3, 4].map((k) => ({ kind: 'c' as const, x0: 240 + k * 46, v: 14, y: 212 + (k % 2) * 7, ph: k }));
const doorToDoor: Walker[] = [{ kind: 'c', x0: 300, v: 6, y: 214 }, { kind: 'c', x0: 330, v: 6, y: 219, ph: 2 }, { kind: 'w', x0: 640, v: -8, y: 216 }];
const loneCam = (s: number): Cam => ({ z: 2.2, x: 170 + 9 * (s + 1) - 150 + 7, y: 190 });

const SPITALFIELDS_LL = [51.5196, -0.0757] as const;
type Who = 'nichols' | 'chapman' | 'stride' | 'eddowes' | 'kelly';
const ORDER: Who[] = ['nichols', 'chapman', 'stride', 'eddowes', 'kelly'];

type Head = { t0: number; kicker: string; title: string };
export const planF = (() => {
  const shots: DShot[] = [...planOpen.shots];
  const notes: NoteT[] = [...planOpen.notes];
  const heads: Head[] = [];
  const add = (...s: DShot[]) => shots.push(...s);
  const note = (text: string, t0: number, t1: number, kind: NoteT['kind'] = 'title') => notes.push({ text, t0, t1, kind });

  // ================================================================ Booth's map (33.4 - 60)
  {
    const t1 = L('city', 1), tCol = A('city', 1, 'colouring'), tRed = A('city', 1, 'red'), tYel = A('city', 1, 'yellow'), tLi = A('city', 1, 'light');
    const tDk = A('city', 1, 'dark'), tBl = A('city', 1, 'black'), t2 = L('city', 2);
    const tFD = A('city', 2, 'flower'), tTh = A('city', 2, 'thrawl'), tDo = A('city', 2, 'dorset'), tHe = A('city', 2, 'heart'), tTu = A('city', 2, 'turns');
    // "a researcher called Charles Booth" -- pixel: his notebooks and maps on the shelf
    add(pr(OPEN_END, (f, T) => boothShelf(f, T), push(1, 1.1, 240, 135, 240, 160, 4)));
    note('Charles Booth', A('city', 1, 'charles'), tCol);
    note('1886 - 1903', A('city', 1, 'charles'), tCol, 'pill');
    // "colouring in every street in London by how poor its people were" -- REAL MAP of the East End, dimmed, with
    // Booth's own key beside it; each colour lights as it is named
    const kc = at([51.5172, -0.0745], 2400);
    add(geo(tCol, [[tCol, kc], [t2, { ...kc, w: kc.w * 0.94 }]], (T, p) => {
      const rows = [0, 1, 2, 3, 4, 5, 6].map((i) => ramp(T, tCol + 0.4 + i * 0.25, 0.2));
      const hot = [T >= tYel && T < tLi, T >= tRed && T < tLi, false, false, T >= tLi && T < tDk, T >= tDk && T < tBl, T >= tBl];
      return (
        <>
          <AbsoluteFill style={{ background: 'rgba(16,11,7,0.35)' }} />
          <PixLabel {...xy(p, SPITALFIELDS_LL)} a={ramp(T, tCol + 0.2, 0.3)} text="SPITALFIELDS" side="u" size={80} />
          <PixLabel {...xy(p, [51.5158, -0.0703])} a={ramp(T, tCol + 0.2, 0.3)} text="WHITECHAPEL" side="d" size={80} />
          <BoothKey rows={rows} hot={hot} a={ramp(T, tCol + 0.2, 0.3)} />
        </>
      );
    }));
    note('Every street, coloured by how poor it was', tCol, tRed - 0.2, 'sub');
    // "Around Flower and Dean Street, Thrawl Street and Dorset Street ... his map turns dark blue and black"
    // REAL MAP: push into Spitalfields; each street is painted black, as Booth painted it, when it is named
    const c0 = at(midLL(DORSET[1], FLOWER_DEAN[1]), 1500), c1 = at(midLL(DORSET[1], FLOWER_DEAN[1]), 1050);
    add(geo(t2, [[t2, c0], [tFD + 0.4, c1], [L('lodging', 0), { ...c1, w: c1.w * 0.96 }]], (T, p) => (
      <>
        <PixRoute pts={pts(p, FLOWER_DEAN)} u={ramp(T, tFD, 0.7)} color="#141414" w={34} />
        <PixRoute pts={pts(p, THRAWL)} u={ramp(T, tTh, 0.7)} color="#141414" w={34} />
        <PixRoute pts={pts(p, DORSET)} u={ramp(T, tDo, 0.6)} color="#141414" w={34} />
        <PixLabel {...xy(p, FLOWER_DEAN[1])} a={ramp(T, tFD, 0.3)} text="FLOWER AND DEAN ST" side="u" size={64} gap={70} />
        <PixLabel {...xy(p, THRAWL[1])} a={ramp(T, tTh, 0.3)} text="THRAWL ST" side="d" size={64} gap={70} />
        <PixLabel {...xy(p, DORSET[0])} a={ramp(T, tDo, 0.3)} text="DORSET ST" side="u" size={64} gap={70} />
        <PixLabel {...xy(p, [51.5193, -0.0738])} a={ramp(T, tHe, 0.3)} text="CHRIST CHURCH" side="u" size={52} gap={60} color={AMBER} />
        <BoothKey rows={[0, 0, 0, 0, 0, 1, 1]} hot={[false, false, false, false, false, true, true]} a={ramp(T, tTu, 0.3)} x={2560} y={260} />
      </>
    )));
    note('The heart of Spitalfields', tHe, L('lodging', 0) - 0.2, 'sub');
  }

  // ================================================================ lodging houses (60 - 86)
  {
    const t0 = L('lodging', 0), t1 = L('lodging', 1), tM = A('lodging', 1, 'money');
    const t2 = L('lodging', 2), tWh = A('lodging', 2, 'workhouse'), tBr = A('lodging', 2, 'break'), tWa = A('lodging', 2, 'walk');
    add(
      pr(t0, (f, T) => lodgeStats(f, T, { n: ramp(T, t0 + 0.3, 2.4), people: ramp(T, A('lodging', 0, 'eight'), 2) }), hold(1, 240, 135)),
      pr(t1, (f, T) => dorm(f, T), push(1, 1.7, 240, 135, 240, 70, 3)),
      pr(tM, (f, T) => pennies(f, T, { n: ramp(T, tM, 1.2) * 4 }), hold(1, 240, 135)),
      pr(t2, (f, T) => turnedAway(f, T, { u: 0.2 }), push(1.2, 1.3, 240, 150, 240, 150, 2)),
      pr(tWh, (f, T) => workhouse(f, T), push(1, 1.2, 240, 135, 260, 150, 3)),
      pr(tBr, (f, T) => workhouse(f, T, { morning: true }), push(1.1, 1, 240, 135, 240, 135, 2)),
      pr(tWa, st(tWa, () => 150, lone), loneCam),
    );
    note('233 lodging houses', A('lodging', 0, 'two'), A('lodging', 0, 'sleeping'));
    note('About 8,500 people a night', A('lodging', 0, 'sleeping'), t1);
    note('4d a bed  ·  8d a double', A('lodging', 1, 'fourpence'), tM);
    note('Every single day', tM, t2);
    note('UNTIL DAWN', A('lodging', 2, 'dawn', 0, 0.3), E('lodging', 2) + 0.3, 'pill');
  }

  // ================================================================ beats (87 - 99): one real beat, walked on the real map
  {
    const t0 = L('beats', 0), tC = A('beats', 0, 'constables'), t1 = L('beats', 1);
    add(pr(t0, (f, T) => alley(f, T, { shadow: 0, fog: 1.1 }), push(1.15, 1.45, 225, 150, 240, 150, 3)));
    note('Narrow and badly lit', A('beats', 0, 'narrow'), tC);
    const lap0 = tC + 0.6, lap = (t1 - 0.3) - lap0; // one lap of the beat stands for about a quarter of an hour
    add(geo(tC, [[tC, mitreCam(2700)], [tC + 1.2, mitreCam(2350)], [E('beats', 1) + 0.6, mitreCam(2250)]], (T, p) => {
      const u = clamp01((T - lap0) / lap);
      const q = along(pts(p, BEAT), u);
      const mins = Math.round(u * 15);
      const [ex, ey] = p(...SQ_ENTRY);
      return (
        <>
          <PixRoute pts={pts(p, BEAT)} u={ramp(T, tC + 0.2, 0.6)} color="#7f9fe0" w={16} dash />
          <Rings x={ex} y={ey} u={T > t1 ? ramp(T, t1, 3) : 0} r0={30} r1={260} color={AMBER} />
          <Person x={q.x} y={q.y} kind="bobby" walk={u < 1 ? T : undefined} flip={q.dx < 0} />
          <PixClock h={1} m={mins} label={`+${mins} MIN`} a={ramp(T, lap0 - 0.2, 0.3)} />
          <PixTag x={1920} y={430} a={ramp(T, tC + 0.4, 0.3)} text="ONE CONSTABLE'S BEAT, CITY OF LONDON" size={60} />
        </>
      );
    }));
    note('Every 15 minutes or so', A('beats', 0, 'quarter'), t1);
    note('Remember that', t1 + 0.2, E('beats', 1) + 0.4, 'sub');
  }

  // ================================================================ the five (100 - 108)
  {
    const c = scene('five').start;
    heads.push({ t0: c, kicker: 'PART 2', title: 'The women' });
    const ws: [string, number][] = [['mary', 0], ['annie', 0], ['elizabeth', 0], ['catherine', 0], ['mary', 1]];
    const ts = ws.map(([w, n]) => A('five', 0, w, n, 0.2));
    add(pr(c, (f, T) => memorial(f, T, { lit: 0, names: 5 }), push(1, 1.1, 240, 120, 240, 120, 1.2)));
    ts.forEach((t, k) => add(pr(t, (f, T) => memorial(f, T, { lit: k + ramp(T, t, 0.8), names: 5 }), push(2.3, 2.5, 48 + k * 96, 108, 48 + k * 96, 108, 1.4))));
    const names = ['Mary Ann Nichols', 'Annie Chapman', 'Elizabeth Stride', 'Catherine Eddowes', 'Mary Jane Kelly'];
    names.forEach((n, k) => note(n, ts[k], k < 4 ? ts[k + 1] : E('five', 0) + 0.4));
  }

  // the five places, each pin dropping onto the real street; earlier pins stay, so the map fills in
  const pinsShot = (t0: number, n: number, keys: [number, GeoCam][], extra?: (T: number, p: GeoProj) => React.ReactNode): DShot =>
    geo(t0, keys, (T, p) => (
      <>
        {ORDER.slice(0, n).map((k, i) => <PixPin key={k} {...xy(p, SITE[k])} a={i < n - 1 ? 1 : ramp(T, t0 + 0.4, 0.4)} num={i + 1} size={1.3} />)}
        {extra ? extra(T, p) : null}
      </>
    ));
  const bio = (who: Who, t0: number) => pr(t0, (f, T) => bioCard(f, T, { who, u: ramp(T, t0 + 0.2, 2.5) }), push(1, 1.06, 240, 135, 200, 135, 5));

  // ---------------------------------------------------------------- Mary Ann Nichols
  {
    const c = scene('nichols').start, tTu = A('nichols', 1, 'turned'), tK = A('nichols', 1, 'killed'), tBk = A('nichols', 1, "buck's");
    const tTh = A('nichols', 1, 'thirty-first', 0, 0.2);
    add(
      bio('nichols', c),
      pr(tTu, (f, T) => turnedAway(f, T, { u: ramp(T, tTu, 4.5) }), push(1.3, 1.15, 250, 150, 240, 145, 4)),
      pinsShot(tK, 1, [[tK, at(midLL(SITE.nichols, THRAWL[1]), 1500)], [tTh, at(SITE.nichols, 900)]], (T, p) => (
        <>
          <PixRoute pts={pts(p, THRAWL)} color="#141414" w={26} />
          <PixLabel {...xy(p, THRAWL[1])} a={1} text="THRAWL ST" side="d" size={60} gap={60} />
          <PixLabel {...xy(p, SITE.nichols)} a={ramp(T, tBk, 0.3)} text="BUCK'S ROW" side="d" size={72} gap={70} />
        </>
      )),
      print(tTh, E('nichols', 1) + 0.6, 'bucksrow', 1500, "Buck's Row, Whitechapel · public domain", (T) => <PixTag x={3100} y={1000} a={ramp(T, tTh + 0.3, 0.3)} text="BUCK'S ROW" sub="31 AUGUST 1888" size={80} />),
    );
    note('31 AUG 1888', tK, E('nichols', 1) + 0.3, 'pill');
  }
  // ---------------------------------------------------------------- Annie Chapman
  {
    const c = scene('chapman').start, t1 = L('chapman', 1), tF = A('chapman', 1, 'found'), tTw = A('chapman', 1, 'twenty-nine', 0, 0.2);
    add(
      bio('chapman', c),
      pr(A('chapman', 0, 'windsor') - 0.3, (f, T) => windsorView(f, T, { drive: ramp(T, A('chapman', 0, 'windsor') - 0.3, 5) }), push(1.06, 1, 240, 140, 250, 135, 3.8)),
      geo(A('chapman', 0, 'drifted'), [[A('chapman', 0, 'drifted'), at(SPITALFIELDS_LL, 1600)], [t1, at(SPITALFIELDS_LL, 1300)]], (T, p) => (
        <PixLabel {...xy(p, SPITALFIELDS_LL)} a={ramp(T, A('chapman', 0, 'drifted') + 0.3, 0.3)} text="SPITALFIELDS" side="u" size={80} />
      )),
      pr(t1, (f, T) => turnedAway(f, T, { u: ramp(T, t1, 4.5), street: 'DORSET STREET' }), push(1.3, 1.15, 250, 150, 240, 145, 4)),
      pinsShot(tF, 2, [[tF, at(SITE.chapman, 1300)], [tTw + 0.3, at(SITE.chapman, 800)]], (T, p) => (
        <PixLabel {...xy(p, SITE.chapman)} a={ramp(T, tTw, 0.3)} text="29 HANBURY STREET" side="d" size={72} gap={70} />
      )),
      print(A('chapman', 1, 'eighth', 0, 0.3), E('chapman', 1) + 0.6, 'hanbury29', 1600, '29 Hanbury Street, Spitalfields · public domain', (T) => <PixTag x={3050} y={1000} a={1} text="29 HANBURY STREET" sub="8 SEPTEMBER 1888" size={76} />),
    );
    note('WINDSOR', A('chapman', 0, 'windsor'), A('chapman', 0, 'drifted'), 'pill');
    note('Turned away: no bed money', t1 + 0.3, tF);
    note('8 SEPT 1888', tF, E('chapman', 1) + 0.3, 'pill');
  }
  // ---------------------------------------------------------------- Elizabeth Stride
  {
    const c = scene('stride').start, tF = A('stride', 0, 'found'), tBe = A('stride', 0, 'berner');
    add(
      bio('stride', c),
      pr(A('stride', 0, 'sweden') - 0.6, (f, T) => swedenFarm(f, T, { ship: ramp(T, A('stride', 0, 'sweden'), 3.5) }), push(1.12, 1, 250, 128, 240, 135, 3.8)),
      pinsShot(tF, 3, [[tF, at(midLL(SITE.stride, SITE.chapman), 2600)], [tBe + 0.3, at(SITE.stride, 900)]], (T, p) => (
        <PixLabel {...xy(p, SITE.stride)} a={ramp(T, tBe, 0.3)} text="DUTFIELD'S YARD" sub="BERNER STREET" side="r" size={72} gap={90} />
      )),
    );
    note('Torslanda, near Gothenburg', A('stride', 0, 'sweden') - 0.4, tF);
    note('30 SEPT 1888, 1 AM', tF, E('stride', 0) + 0.3, 'pill');
  }
  // ---------------------------------------------------------------- Catherine Eddowes
  {
    const c = scene('eddowes').start, tMi = A('eddowes', 0, 'mitre'), tShe = A('eddowes', 0, 'she'), tPo = A('eddowes', 0, 'police');
    add(
      pinsShot(c, 4, [[c, at(SITE.stride, 900)], [tMi + 0.2, at(midLL(SITE.stride, SITE.eddowes), 1700)], [tShe, at(SITE.eddowes, 1100)]], (T, p) => (
        <>
          <PixRoute pts={pts(p, [SITE.stride as unknown as [number, number], SITE.eddowes as unknown as [number, number]])} u={ramp(T, c + 0.3, tMi - c)} dash w={14} />
          <PixLabel {...xy(p, SITE.eddowes)} a={ramp(T, tMi, 0.3)} text="MITRE SQUARE" side="u" size={72} gap={150} />
        </>
      )),
      bio('eddowes', tShe),
      pr(A('eddowes', 0, 'hops') - 0.3, (f, T) => hopGarden(f, T, { walk: ramp(T, A('eddowes', 0, 'hops') - 0.3, 3) }), push(1, 1.1, 240, 135, 225, 140, 3)),
      pr(tPo, (f, T) => station(f, T, { u: 0 }), push(1.2, 1.5, 240, 150, 240, 140, 3)),
    );
    note('Less than an hour later', c + 0.1, tMi);
    note('30 SEPT 1888, 1:44 AM', tMi, tShe, 'pill');
    note('Hop-picking in Kent', A('eddowes', 0, 'hops') - 0.2, tPo);
    note('In a police cell, drunk', tPo + 0.3, E('eddowes', 0) + 0.3);
  }
  // ---------------------------------------------------------------- Mary Jane Kelly
  {
    const c = scene('kelly').start, tIn = A('kelly', 0, 'indoors'), tDo = A('kelly', 0, 'dorset'), tNi = A('kelly', 0, 'ninth');
    add(
      bio('kelly', c),
      pinsShot(tIn, 5, [[tIn, at(SITE.kelly, 1300)], [tDo, at(SITE.kelly, 700)]], (T, p) => (
        <>
          <PixRoute pts={pts(p, DORSET)} u={ramp(T, tDo, 0.5)} color="#141414" w={26} />
          <PixLabel {...xy(p, SITE.kelly)} a={ramp(T, A('kelly', 0, "miller's"), 0.3)} text="MILLER'S COURT" sub="OFF DORSET STREET" side="d" size={72} gap={80} />
        </>
      )),
      print(tNi, E('kelly', 0) + 0.6, 'dorset1902', 1500, 'Dorset Street, Spitalfields, photographed 1902 · public domain', (T) => <PixTag x={1920} y={1780 - 0} a={ramp(T, tNi + 0.3, 0.3)} text="DORSET STREET" size={72} />),
    );
    note('The only one killed indoors', tIn, tDo);
    note('9 NOV 1888', tNi, E('kelly', 0) + 0.4, 'pill');
  }

  // ================================================================ five places, one mile; who they were (185 - 209)
  {
    const t0 = L('fivemap', 0), tMi = A('fivemap', 0, 'mile'), tLo = A('fivemap', 0, 'lodging'), t1 = L('fivemap', 1), tH = A('fivemap', 1, 'historian');
    const t2 = L('fivemap', 2), tN = A('fivemap', 2, 'nowhere');
    const centre: [number, number] = [51.5172, -0.0700];
    add(geo(t0, [[t0, at(centre, 2900)], [t1, at(centre, 2750)]], (T, p) => {
      const [ax, ay] = p(...SITE.eddowes), [bx, by] = p(...SITE.nichols);
      return (
        <>
          <PixRoute pts={pts(p, FLOWER_DEAN)} u={ramp(T, tLo, 0.5)} color="#141414" w={22} />
          <PixRoute pts={pts(p, THRAWL)} u={ramp(T, tLo, 0.5)} color="#141414" w={22} />
          <PixRoute pts={pts(p, DORSET)} u={ramp(T, tLo, 0.5)} color="#141414" w={22} />
          <PixLabel {...xy(p, LODGING)} a={ramp(T, tLo, 0.3)} text="LODGING HOUSES" side="l" size={56} gap={150} />
          <PixRoute pts={[[ax, ay], [bx, by]]} u={ramp(T, tMi - 0.2, 0.8)} color={AMBER} w={14} />
          <PixTag x={(ax + bx) / 2 + 330} y={(ay + by) / 2 + 170} a={ramp(T, tMi + 0.5, 0.3)} text="ABOUT 0.9 MILE APART" size={56} />
          {ORDER.map((k, i) => <PixPin key={k} {...xy(p, SITE[k])} a={1} num={i + 1} size={1.3} />)}
        </>
      );
    }));
    note('Within about a mile', tMi, t1);
    add(
      pr(t1, (f, T) => pressStack(f, T, { n: ramp(T, t1, 2.8) * 4, heads: ['THE EAST END', 'WHITECHAPEL', 'UNFORTUNATES', 'ANOTHER TRAGEDY'] }), push(1, 1.15, 240, 135, 270, 120, 4.5)),
      pr(tH, (f, T) => book(f, T), push(1, 1.2, 240, 135, 260, 150, 6)),
      pr(t2, (f, T) => memorial(f, T, { lit: 5, names: 5 }), push(1, 1.06, 240, 120, 240, 115, 2.8)),
      pr(tN, st(tN, () => 150, lone), loneCam),
    );
    note('Historian Hallie Rubenhold', tH, A('fivemap', 1, 'evidence'));
    note('No evidence for at least 3', A('fivemap', 1, 'evidence'), t2);
    note('Poverty', A('fivemap', 2, 'poverty,'), tN);
    note('Nowhere safe to sleep', tN, E('fivemap', 2) + 0.4);
  }

  // ================================================================ the double event (210 - 259)
  {
    const c = scene('double').start, t1 = L('double', 1), tDr = A('double', 1, 'drove'), tWh = A('double', 1, 'whistles');
    const t2 = L('double', 2), tBi = A('double', 2, 'bishopsgate'), tLet = A('double', 2, 'let');
    const t3 = L('double', 3), tPc = A('double', 3, 'pc'), tEm = A('double', 3, 'empty.');
    const t4 = L('double', 4), tThr = A('double', 4, 'three'), tWo = A('double', 4, 'woman'), tPa = A('double', 4, 'passage');
    const t5 = L('double', 5), tFo = A('double', 5, 'found'), tFt = A('double', 5, 'fourteen'), tWa = A('double', 5, 'walked');
    heads.push({ t0: c, kicker: 'PART 3', title: 'The double event' });
    // the two places that night
    add(geo(c, [[c, at(midLL(SITE.stride, SITE.eddowes), 2000)], [t1, at(midLL(SITE.stride, SITE.eddowes), 1800)]], (T, p) => (
      <>
        <PixPin {...xy(p, SITE.stride)} a={ramp(T, c + 0.4, 0.4)} num={3} size={1.3} />
        <PixPin {...xy(p, SITE.eddowes)} a={ramp(T, c + 0.8, 0.4)} num={4} size={1.3} />
        <PixLabel {...xy(p, SITE.stride)} a={ramp(T, c + 0.6, 0.3)} text="BERNER STREET" side="d" size={60} gap={70} />
        <PixLabel {...xy(p, SITE.eddowes)} a={ramp(T, c + 1.0, 0.3)} text="MITRE SQUARE" side="d" size={60} gap={70} />
      </>
    ), 0.4));
    note('30 SEPT 1888', c + 0.2, t1, 'pill');
    // 1 am: the cart turns into the yard (pixel), then whistles go up all round Berner Street (real map)
    add(pr(t1, (f, T) => cart(f, T, { u: ramp(T, tDr, 4.5) }), push(1, 1.35, 240, 135, 280, 150, 5)));
    add(geo(tWh, [[tWh, at(SITE.stride, 700)], [t2, at(SITE.stride, 780)]], (T, p) => {
      const [x, y] = p(...SITE.stride);
      return (
        <>
          <Rings x={x} y={y} u={ramp(T, tWh, 6)} r0={60} r1={900} />
          <PixPin x={x} y={y} a={1} num={3} size={1.3} />
          <PixLabel x={x} y={y} a={1} text="DUTFIELD'S YARD" side="r" size={60} gap={110} />
        </>
      );
    }));
    note('1:00 AM', A('double', 1, 'one'), t2, 'pill');
    note('Louis Diemschutz', A('double', 1, 'louis'), tWh);
    note('Police whistles', tWh, t2);
    // three quarters of a mile west: Bishopsgate police station (real map), then the cell door opening (pixel)
    add(geo(t2, [[t2, at(SITE.stride, 1100)], [tBi + 0.3, at(midLL(SITE.stride, BISHOPSGATE), 1900)], [tLet + 0.2, at(midLL(SITE.stride, BISHOPSGATE), 1850)]], (T, p) => {
      const [x0, y0] = p(...SITE.stride), [x1, y1] = p(...BISHOPSGATE);
      return (
        <>
          <PixPin x={x0} y={y0} a={1} num={3} size={1.2} />
          <PixRoute pts={[[x0, y0], [x1, y1]]} u={ramp(T, t2 + 0.3, 1.6)} color={AMBER} w={14} dash arrow />
          <PixTag x={(x0 + x1) / 2} y={(y0 + y1) / 2 - 110} a={ramp(T, t2 + 1.4, 0.3)} text="ABOUT 3/4 MILE" size={60} />
          <PixLabel x={x1} y={y1} a={ramp(T, tBi, 0.3)} text="BISHOPSGATE POLICE STATION" sub="CITY OF LONDON POLICE" side="d" size={60} gap={90} color="#9cc0ff" />
        </>
      );
    }));
    add(pr(tLet, (f, T) => station(f, T, { u: ramp(T, tLet, 4) }), push(1.25, 1.1, 240, 150, 200, 150, 4)));
    note('Eddowes released, about 1 AM', tLet, t3);
    // Mitre Square, minute by minute: the same beat seen earlier, now with times
    const sqKeys: [number, GeoCam][] = [[t3, mitreCam(2350)], [t3 + 1.5, mitreCam(1900, 1250, 1050)], [t4 - 0.3, mitreCam(1900, 1250, 1050)], [t4 + 0.6, mitreCam(2050, 1420, 920)], [t5 - 0.3, mitreCam(2050, 1420, 920)], [t5 + 0.4, mitreCam(1900, 1250, 1080)], [E('double', 5) + 0.8, mitreCam(1750, 1250, 1060)]];
    add(geo(t3, sqKeys, (T, p) => {
      const ph = T < t4 ? 0 : T < t5 ? 1 : 2;
      const clock = ph === 0 ? [1, 30] : ph === 1 ? [1, 35] : [1, 44];
      const beat = pts(p, BEAT);
      // 1:30, Watkins walks in from Aldgate, round the square, and out up Mitre Street
      const wIn = clamp01((T - (tPc - 0.2)) / (t4 - 0.4 - (tPc - 0.2)));
      const q1 = along(pts(p, WATKINS_IN), wIn);
      // 1:35, three men leave the club and walk down Duke Street past the end of Church Passage
      const men = clamp01((T - tThr) / (t5 - 0.6 - tThr));
      // 1:44, Watkins comes up Mitre Street again
      const wF = clamp01((T - (t5 + 0.6)) / (tFo + 0.2 - (t5 + 0.6)));
      const q3 = along(pts(p, WATKINS_FIND), wF);
      const sq = xy(p, M(1170, 1120));
      return (
        <>
          <PixRoute pts={beat} color="#7f9fe0" w={12} dash a={ph === 0 ? 1 : 0.5} />
          {ph === 0 ? <Person x={q1.x} y={q1.y} kind="bobby" walk={wIn < 1 ? T : undefined} flip={q1.dx < 0} /> : null}
          {ph === 0 ? <PixTag x={sq.x - 40} y={sq.y - 330} a={ramp(T, tEm, 0.3)} text="EMPTY" size={84} color={AMBER} /> : null}
          {ph === 0 ? <PixTag x={1920} y={300} a={ramp(T, tPc, 0.3)} text="PC EDWARD WATKINS, CITY POLICE" size={60} /> : null}
          {ph === 1 ? (
            <>
              <PixRoute pts={pts(p, CHURCH_PASSAGE)} u={ramp(T, tPa - 0.2, 0.6)} color={AMBER} w={20} />
              {[0, 1, 2].map((k) => { const q = along(pts(p, DUKE_ST_MEN), clamp01(men * 1.05 - k * 0.04)); return <Person key={k} x={q.x + k * 70} y={q.y - k * 20} kind="man" walk={men < 1 ? T + k * 0.1 : undefined} a={ramp(T, tThr, 0.3)} />; })}
              <Person {...xy(p, PAIR)} kind="woman" a={ramp(T, tWo, 0.3)} />
              <Person x={xy(p, PAIR).x + 80} y={xy(p, PAIR).y + 10} kind="shadow" a={ramp(T, tWo + 0.3, 0.3)} />
              <PixTag x={xy(p, PAIR).x + 40} y={xy(p, PAIR).y - 260} a={ramp(T, tWo + 0.4, 0.3)} text="A WOMAN AND A MAN" sub="CHURCH PASSAGE" size={58} />
              <PixTag x={1920} y={300} a={ramp(T, tThr, 0.3)} text="THREE MEN LEAVING A CLUB ON DUKE STREET" size={56} />
            </>
          ) : null}
          {ph === 2 ? (
            <>
              <Person x={q3.x} y={q3.y} kind="bobby" walk={wF < 1 ? T : undefined} flip={q3.dx < 0} />
              <PixPin {...xy(p, SITE.eddowes)} a={ramp(T, tFo + 0.1, 0.4)} num={4} size={1.2} />
              <MinuteBar u={ramp(T, tFt, 1.2)} a={ramp(T, tFt - 0.1, 0.3)} from="1:30 EMPTY" to="1:44" label="ABOUT 14 MINUTES" y={220} />
              {EXITS.map((e, i) => <PixRoute key={i} pts={pts(p, e)} u={ramp(T, tWa + i * 0.2, 0.8)} color="#e0503a" w={16} dash arrow />)}
            </>
          ) : null}
          <PixClock h={clock[0]} m={clock[1]} a={ramp(T, t3 + 0.2, 0.3)} />
        </>
      );
    }));
    note('Walked away unseen', tWa, E('double', 5) + 0.5, 'sub');
  }

  // ================================================================ two forces, the apron, the wall (260 - 300)
  {
    const t0 = L('apron', 0), tOwn = A('apron', 0, 'own'), tTw = A('apron', 0, 'two'), t1 = L('apron', 1), tD = A('apron', 1, 'doorway'), tAb = A('apron', 1, 'above');
    const t2 = L('apron', 2), tSir = A('apron', 2, 'sir'), tHa = A('apron', 2, 'half'), tWi = A('apron', 2, 'wiped');
    const cm = midLL(SITE.eddowes, GOULSTON);
    add(geo(t0, [[t0, at(cm, 1600)], [t1, at(cm, 1450)], [tD, at(cm, 1250)]], (T, p) => {
      const [ex, ey] = p(...SITE.eddowes), [gx, gy] = p(...GOULSTON);
      return (
        <>
          <PixRoute pts={pts(p, BOUNDARY)} u={ramp(T, t0 + 0.4, 1.2)} color={AMBER} w={14} dash />
          <PixLabel {...xy(p, W(900, 2700))} a={ramp(T, tOwn, 0.3)} text="CITY OF LONDON POLICE" dot={false} gap={0} size={64} color="#9cc0ff" />
          <PixLabel {...xy(p, W(2500, 2350))} a={ramp(T, tTw, 0.3)} text="METROPOLITAN POLICE" dot={false} gap={0} size={64} />
          <PixPin x={ex} y={ey} a={1} num={4} size={1.2} />
          <PixRoute pts={[[ex, ey], [gx, gy]]} u={ramp(T, t1 + 0.3, 1.4)} color="#e0503a" w={14} dash arrow />
          <PixLabel x={gx} y={gy} a={ramp(T, t1 + 1.5, 0.3)} text="GOULSTON STREET" sub="APRON FOUND, ABOUT 2:55 AM" side="u" size={60} gap={100} />
        </>
      );
    }));
    note('Two police forces', tTw, t1);
    add(
      pr(tD, (f, T) => goulston(f, T, { apron: 1, chalk: 0 }), push(1.2, 1.5, 240, 160, 290, 200, 2.5)),
      pr(tAb, (f, T) => goulston(f, T, { apron: 1, chalk: ramp(T, A('apron', 1, 'chalked'), 1.6) }), push(1.5, 2.6, 290, 160, 292, 112, 2)),
      pr(t2, (f, T) => goulston(f, T, { apron: 1, camera: ramp(T, t2 + 0.4, 1.4) }), push(1.6, 1.2, 300, 140, 290, 150, 3)),
      pr(tSir, (f, T) => portraitCard(f, T, { name: 'SIR CHARLES WARREN', role: 'COMMISSIONER', role2: 'METROPOLITAN POLICE', bust: { uniform: true, tache: 'big', hair: 'short' } }), push(1, 1.06, 240, 135, 240, 150, 5)),
      pr(tHa, (f, T) => goulston(f, T, { apron: 1, dawn: ramp(T, tHa, 3), wipe: ramp(T, tWi - 0.6, 2.4) }), push(1.6, 2.3, 300, 140, 292, 112, 3)),
    );
    note('Goulston Street', tD, tAb);
    note('City detectives: photograph it', t2 + 0.2, tSir);
    note('ABOUT 5:30 AM', tHa, E('apron', 2) + 0.4, 'pill');
    note('Wiped before dawn', tWi, E('apron', 2) + 0.4);
  }

  // ================================================================ the letters (300 - 325): the real ones
  {
    const c = scene('dearboss').start, tRed = A('dearboss', 0, 'red'), tDear = A('dearboss', 0, 'dear');
    const t1 = L('dearboss', 1), tSig = A('dearboss', 1, 'signed'), t2 = L('dearboss', 2), tPc = A('dearboss', 2, 'postcard'), tBo = A('dearboss', 2, 'boasting');
    heads.push({ t0: c, kicker: 'PART 3', title: 'The letters' });
    const DEAR = [25, 62, 185, 50], KEEP = [35, 115, 650, 130], JACK = [345, 325, 280, 55], DOUBLE = [25, 195, 455, 105];
    add(pr(c, (f, T) => dearBoss(f, T, { env: ramp(T, c + 0.3, 1), lines: 0 }), push(1.5, 1.9, 120, 90, 100, 80, 3)));
    note('Central News Agency', A('dearboss', 0, 'central'), tRed);
    note('27 SEPT 1888', c + 0.3, tRed, 'pill');
    add(doc(tRed, 'dearboss1', (a) => [[tRed, fit(a, 1.15)], [tDear, fit(a, 1.05)], [t1, boxCam(DEAR, 3.2, 120)]], (T, p) => (
      <>
        <Spotlight rects={[RR(p, DEAR)]} a={ramp(T, tDear, 0.4)} dim={0.75} />
        <PixTag x={3200} y={1700} a={ramp(T, tRed + 0.3, 0.3) * (1 - ramp(T, tDear, 0.3))} text="WRITTEN IN RED INK" size={60} />
      </>
    ), 'The "Dear Boss" letter, received 27 September 1888 · public domain'));
    add(doc(t1, 'dearboss1', () => [[t1, boxCam(KEEP, 1.6, 40)], [tSig - 0.2, boxCam(KEEP, 1.45, 40)]], (T, p) => <Spotlight rects={[RR(p, KEEP)]} a={ramp(T, t1 + 0.2, 0.4)} dim={0.75} />, 'The "Dear Boss" letter · public domain'));
    add(doc(tSig, 'dearboss2', () => [[tSig, boxCam(JACK, 3.4)], [t2, boxCam(JACK, 2.8)]], (T, p) => <Spotlight rects={[RR(p, JACK)]} a={ramp(T, tSig + 0.3, 0.4)} dim={0.86} />, 'The "Dear Boss" letter, page 2 · public domain'));
    note('Signed: Jack the Ripper', tSig + 1, t2);
    add(doc(t2, 'saucy2', (a) => [[t2, fit(a, 1.15)], [tBo, fit(a, 1.05)], [E('dearboss', 2) + 0.6, boxCam(DOUBLE, 2.3)]], (T, p) => <Spotlight rects={[RR(p, DOUBLE)]} a={ramp(T, tBo, 0.4)} dim={0.8} />, 'The "Saucy Jacky" postcard, postmarked 1 October 1888 · public domain'));
    note('1 OCT 1888', tPc, E('dearboss', 2) + 0.3, 'pill');
    note('"double event this time"', tBo + 0.4, E('dearboss', 2) + 0.4, 'sub');
  }
  {
    const t0 = L('posters', 0), tN = A('posters', 0, 'newspapers'), tWo = A('posters', 0, 'world');
    const t1 = L('posters', 1), tSe = A('posters', 1, 'senior');
    add(
      pr(t0, (f, T) => poster(f, T, { u: ramp(T, t0 + 0.2, 1.2) }), push(1, 1.35, 240, 135, 240, 175, 4)),
      pr(tN, (f, T) => pressStack(f, T, { n: ramp(T, tN, 1.5) * 4 }), push(1.05, 1, 240, 135)),
      pr(tWo, (f, T) => world(f, T, { n: ramp(T, tWo, 2.2) * 7 }), push(1.15, 1, 225, 105, 240, 135, 2.5)),
      pr(t1, (f, T) => copycats(f, T, { n: ramp(T, t1, 2.4) * 90 }), push(1, 1.1, 240, 135)),
      pr(tSe, (f, T) => hoax(f, T, { u: ramp(T, tSe, 6) }), push(1.1, 1.45, 240, 135, 290, 140, 6)),
    );
    note('Hundreds of hoaxes', A('posters', 1, 'hundreds'), tSe);
    note("A journalist's hoax?", A('posters', 1, 'journalist'), E('posters', 1) + 0.3);
  }
  {
    const t0 = L('lusk', 0), t1 = L('lusk', 1), tG = A('lusk', 1, 'group'), t2 = L('lusk', 2), tIn = A('lusk', 2, 'inside');
    const HELL = [300, 20, 305, 80];
    add(
      pr(t0, (f, T) => luskParcel(f, T, { letter: 0 }), push(1.3, 1.6, 140, 150, 140, 150, 3)),
      print(t1, tG, 'lusk', 1250, 'George Lusk · public domain', (T) => <Strap name="George Lusk" role="Chairman, Whitechapel Vigilance Committee" a={ramp(T, t1 + 0.3, 0.4)} x={2250} y={1150} />, 0, -700),
      pr(tG, st(tG, (l) => 300 + l * 9, patrol), push(1.5, 1.6, 150, 180, 190, 180, 2)),
      pr(t2, (f, T) => luskParcel(f, T, { letter: 0 }), push(1.5, 1.8, 140, 150, 140, 150, 1.6)),
      doc(tIn, 'fromhell', () => [[tIn, boxCam(HELL, 2.6, -80)], [E('lusk', 2) + 0.6, boxCam(HELL, 2.3, -80)]], (T, p) => <Spotlight rects={[RR(p, HELL)]} a={ramp(T, A('lusk', 2, 'from'), 0.4)} dim={0.93} />, 'The "From Hell" letter, received 16 October 1888 · public domain'),
    );
    note('Paid volunteers to patrol', tG, t2);
    note('16 OCT 1888', A('lusk', 2, 'sixteenth', 0, 0.3), t2 + 3.5, 'pill');
    note('From Hell', A('lusk', 2, 'from'), E('lusk', 2) + 0.3);
  }

  // ================================================================ the hunt (372 - 447)
  {
    const c = scene('police').start, tIn = A('police', 0, 'inspector'), t1 = L('police', 1), tMo = A('police', 1, 'more');
    heads.push({ t0: c, kicker: 'PART 4', title: 'Why it failed' });
    add(
      pr(c, st(c, (l) => 200 + l * 10, constables), push(1.4, 1.2, 240, 172, 240, 165, 3)),
      print(tIn, t1, 'abberline', 1500, 'Frederick Abberline, from a contemporary sketch · public domain', (T) => <Strap name="Frederick Abberline" role="Inspector, Scotland Yard" a={ramp(T, tIn + 0.4, 0.4)} x={2200} y={1150} />, 0, -650),
      pr(t1, st(t1, () => 290, doorToDoor), push(1.5, 1.7, 240, 170, 250, 170, 3)),
      pr(tMo, (f, T) => funnel(f, T, { u: ramp(T, tMo, A('police', 1, 'eighty') - tMo + 0.8) }), push(1, 1.05, 240, 135)),
    );
    note('House to house', A('police', 1, 'house'), tMo);
  }
  {
    const t0 = L('hounds', 0);
    add(pr(t0, (f, T) => hounds(f, T - t0 + 1), push(1.8, 1.3, 200, 205, 240, 160, 7)));
    note('Barnaby and Burgho', A('hounds', 0, 'barnaby'), A('hounds', 0, 'but'));
    note('Never used on the case', A('hounds', 0, 'never'), E('hounds', 0) + 0.3);
  }
  {
    const t0 = L('tools', 0), t1 = L('tools', 1);
    const xs = [A('tools', 1, 'fingerprints'), A('tools', 1, 'blood'), A('tools', 1, 'dna'), A('tools', 1, 'crime'), A('tools', 1, 'radio')];
    const tWh = A('tools', 1, 'whistle');
    add(
      pr(t0, (f, T) => tools(f, T, { x: [0, 0, 0, 0, 0] }), push(1.1, 1, 240, 120, 240, 135, 3)),
      px(t1, (f, T) => tools(f, T, { x: xs.map((t) => ramp(T, t + 0.3, 0.4)), whistle: ramp(T, tWh - 0.6, 0.6) }),
        (T) => (T < tWh - 0.6 ? { z: 1.25, x: 180, y: 135 } : { z: 1.25 + 0.55 * ease(clamp01((T - tWh + 0.6) / 1)), x: 180 + 210 * ease(clamp01((T - tWh + 0.6) / 1)), y: 135 })),
    );
  }
  {
    const t0 = L('witnesses', 0), tMen = A('witnesses', 0, 'men'), t1 = L('witnesses', 1);
    add(
      pr(t0, (f, T) => witnesses(f, T, { u: 1 }), push(1, 1.15, 240, 135, 180, 135, 2)),
      pr(tMen, (f, T) => witnesses(f, T, { u: 1 }), push(1.15, 1.15, 180, 135, 300, 135, 1)),
      pr(t1, (f, T) => alley(f, T, { shadow: ramp(T, t1 + 0.4, 0.8) * 0.9, fog: 1.3 }), push(1.1, 1.45, 240, 142, 240, 150, 3.6)),
    );
  }

  // ================================================================ the suspects (447 - 538)
  {
    const c = scene('suspects').start, t1 = L('suspects', 1), tWr = A('suspects', 1, 'wrote');
    heads.push({ t0: c, kicker: '', title: 'The suspects' });
    add(
      pr(c, (f, T) => suspectsBoard(f, T, { crowd: 1, n: ramp(T, A('suspects', 0, 'hundred') - 0.4, 1.8) * 8, links: ramp(T, A('suspects', 0, 'hundred'), 1), q: 1 }), push(1, 1.06, 240, 138, 240, 140, 5)),
      pr(t1, (f, T) => portraitCard(f, T, { name: 'SIR MELVILLE MACNAGHTEN', role: 'SCOTLAND YARD', role2: 'ASSISTANT CHIEF CONSTABLE', bust: { hair: 'short', tache: 'walrus' } }), push(1, 1.06, 240, 135, 240, 150, 4)),
      doc(tWr, 'macnaghten_memo', (a) => [[tWr, fit(a, 1.12)], [E('suspects', 1) + 0.5, fit(a, 1.04)]], (T) => <PixTag x={3150} y={1000} a={ramp(T, tWr + 0.4, 0.3)} text="THE MACNAGHTEN" sub="MEMORANDUM, 1894" size={70} />, 'Macnaghten memorandum, 1894 (copy) · public domain', 0, 3.2),
    );
    note('100+ accused', A('suspects', 0, 'hundred'), t1);
    note('1894', A('suspects', 1, '1894,', 0, 0.3), tWr + 2.5, 'pill');
    const card = (who: 'druitt' | 'ostrog' | 'kosminski', t0: number, tAg: number, end: number) => add(
      pr(t0, (f, T) => suspectCard(f, T, { who, u: ramp(T, t0 + 0.2, 1.5) }), push(1, 1.25, 240, 135, 200, 130, 3)),
      pr(tAg, (f, T) => suspectCard(f, T, { who }), push(1.25, 1.5, 200, 140, 330, 170, 1.4)),
      pr(end, (f, T) => suspectCard(f, T, { who }), push(1.5, 1, 330, 170, 240, 135, 1)),
    );
    card('druitt', scene('druitt').start, A('druitt', 0, 'but'), A('druitt', 0, 'nothing'));
    card('ostrog', scene('ostrog').start, A('ostrog', 0, 'researchers'), E('ostrog', 0) - 0.6);
    card('kosminski', scene('kosminski').start, A('kosminski', 1, 'no'), E('kosminski', 1) - 0.8);
    const tOt = scene('others').start, tFr = A('others', 0, 'francis'), tPa = A('others', 1, 'painter'), tDi = A('others', 1, 'diary'), tNo = A('others', 2, 'not');
    add(
      pr(tOt, (f, T) => others(f, T, { n: ramp(T, tOt + 0.4, 0.4) }), push(1, 1.05, 240, 135, 240, 135, 3)),
      print(tFr, tPa, 'tumblety', 1500, 'Francis Tumblety · public domain', (T) => <Strap name="Francis Tumblety" role="American quack doctor" a={ramp(T, tFr + 0.4, 0.4)} x={2200} y={1150} />, 0, -650),
      pr(tPa, (f, T) => others(f, T, { n: 1 + ramp(T, tPa, 0.4) }), push(1.4, 1.6, 89 + 155, 120, 89 + 155, 120, 2)),
      pr(tDi, (f, T) => others(f, T, { n: 2 + ramp(T, tDi, 0.4) }), push(1.4, 1.6, 89 + 310, 120, 89 + 310, 120, 2)),
      pr(tNo, (f, T) => others(f, T, { n: 3, stamp: ramp(T, A('others', 2, 'solid'), 0.25) }), push(1.15, 1, 240, 150, 240, 135, 1.5)),
    );
    note('Others named since', tOt + 0.1, tFr);
    note('Arrested Nov 1888, other charges', A('others', 0, 'arrested'), tPa);
  }

  // ================================================================ the DNA claim (538 - 612)
  {
    const c = scene('shawl').start, t1 = L('shawl', 1);
    heads.push({ t0: c, kicker: '', title: 'The DNA claim' });
    add(
      pr(c, (f, T) => lab(f, T, { helix: ramp(T, c + 0.8, 1.2), stamp: 0 }), push(1, 1.15, 240, 135, 230, 150, 3)),
      pr(t1, (f, T) => shawl(f, T, { tags: ramp(T, A('shawl', 1, 'said'), A('shawl', 1, 'auction') - A('shawl', 1, 'said') + 0.6) }), push(1, 1.12, 240, 130, 240, 140, 7)),
    );
    note('2019', c + 0.2, A('shawl', 0, 'two'), 'pill');
    const m0 = L('mtdna', 0), m1 = L('mtdna', 1), tCo = A('mtdna', 1, 'compared');
    add(
      pr(m0, (f, T) => lab(f, T, { helix: 1, stamp: 0 }), push(1.15, 1.6, 230, 150, 220, 140, 2)),
      pr(A('mtdna', 0, 'mitochondrial'), (f, T) => mtTree(f, T, { u: ramp(T, A('mtdna', 0, 'mother'), 4.5) }), push(1, 1.04, 240, 135, 240, 135, 6)),
      pr(m1, (f, T) => mtTree(f, T, { u: 1 }), push(1.04, 1, 240, 135)),
      px(tCo, (f, T) => mtTree(f, T, { compare: ramp(T, tCo, 1) }),
        (T) => { const k = T < A('mtdna', 1, 'another') ? 0 : T < A('mtdna', 1, 'both') ? 1 : 2; return k === 2 ? { z: 1, x: 240, y: 135 } : { z: 1.35, x: 240, y: k === 0 ? 80 : 200 }; }),
    );
    note('Jari Louhelainen and David Miller', A('mtdna', 0, 'jari'), A('mtdna', 0, 'mitochondrial'));
    const p = [L('problems', 0), L('problems', 1), L('problems', 2), L('problems', 3), L('problems', 4)];
    add(
      pr(p[0], (f, T) => problems(f, T, { n: 0 }), push(1.1, 1, 240, 130, 240, 135, 1.5)),
      ...[0, 1, 2].map((k) => pr(p[k + 1], (f, T) => problems(f, T, { n: k + ramp(T, p[k + 1] + 0.2, 0.4) }), push(1.2, 1.35, 87 + k * 154, 140, 87 + k * 154, 140, 2))),
      pr(p[4], (f, T) => problems(f, T, { n: 3, open: ramp(T, A('problems', 4, 'open') - 0.2, 0.25) }), push(1.2, 1, 240, 150, 240, 135, 1.2)),
    );
  }

  // ================================================================ the legacy and the takeaway (613 - 654)
  {
    const c = scene('legacy').start, t1 = L('legacy', 1), tSt = A('legacy', 1, 'story'), t2 = L('legacy', 2), tBo = A('legacy', 2, "booth's");
    const tRe = A('legacy', 2, 'reformers'), tCl = A('legacy', 2, 'cleared');
    heads.push({ t0: c, kicker: '', title: 'The legacy' });
    add(
      pr(c, (f, T) => timeline(f, T, { marks: 5, ext: ramp(T, A('legacy', 0, 'stopped'), 2.2) }), push(1.25, 1, 172, 139, 240, 135, 2.6)),
      pr(t1, (f, T) => newsboy(f, T), push(1.9, 2.2, 248, 182, 258, 182, 5)),
      pr(tSt, (f, T) => world(f, T, { n: ramp(T, tSt, 2.2) * 7 }), push(1.15, 1, 225, 105, 240, 135, 2.5)),
      pr(t2, (f, T) => slum(f, T, { u: 0 }), push(1.1, 1.25, 240, 165, 195, 158, 4.5)),
      pr(tBo, (f, T) => boothShelf(f, T), push(1, 1.1, 240, 135, 240, 160, 3)),
      pr(tRe, (f, T) => slum(f, T, { u: 0 }), push(1.25, 1.1, 195, 158, 240, 150, 2)),
      pr(tCl, (f, T) => slum(f, T, { u: ramp(T, tCl - 0.1, 1.3) }), hold(1, 240, 135)),
    );
    note('Fear sells', A('legacy', 1, 'fear'), tSt);
    note('1890s', tCl, E('legacy', 2) + 0.4, 'pill');
  }
  {
    const c = scene('takeaway').start, t1 = L('takeaway', 1);
    add(
      pr(c, (f, T) => alley(f, T, { shadow: 0.9 * (1 - ramp(T, A('takeaway', 0, 'know'), 1.8)), fog: 1.4 }), push(1.2, 1.5, 240, 140, 240, 150, 3.8), 0.4),
      pr(t1, (f, T) => memorial(f, T, { lit: ramp(T, A('takeaway', 1, 'mary'), A('takeaway', 1, 'jane') - A('takeaway', 1, 'mary') + 0.6) * 5, names: 5 }), push(1, 1.12, 240, 125, 240, 115, 9)),
    );
    note('Remember their names', A('takeaway', 1, 'remembered'), S[S.length - 1].start);
  }
  const cEnd = S[S.length - 1].start;
  add(pr(cEnd, st(cEnd, (l) => 900 + l * 8), hold(1, 240, 135), 0.5));

  for (let k = 1; k < shots.length; k++) if (shots[k].t0 < shots[k - 1].t0) throw new Error(`shot ${k} out of order: ${shots[k].t0} < ${shots[k - 1].t0}`);
  return { shots, notes, heads, cEnd };
})();
const FONT = "'Pixelify Sans', monospace";
// a section heading, top left, for the first few seconds of a section
const SectionHead: React.FC<{ t: number }> = ({ t }) => {
  const h = planF.heads.filter((x) => t >= x.t0 && t < x.t0 + 3.8).pop();
  if (!h) return null;
  const s = t - h.t0;
  const a = Math.round(Math.min(clamp01((s - 0.2) / 0.3), clamp01((3.6 - s) / 0.3)) * 4) / 4;
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', top: 120, left: 132, opacity: a, fontFamily: FONT, fontVariantLigatures: 'none' }}>
      {h.kicker ? <div style={{ fontSize: 52, color: AMBER, letterSpacing: 6, fontWeight: 600 }}>{h.kicker}</div> : null}
      <div style={{ fontSize: 100, color: CREAM, fontWeight: 700, textShadow: '6px 6px 0 #000' }}>{h.title}</div>
    </div>
  );
};

export const LayersF: React.FC<{ t: number; bare?: boolean }> = ({ t, bare }) => (
  <>
    <DocShots t={t} shots={planF.shots} />
    <Notes t={t} notes={planF.notes} />
    <Contents t={t} />
    {bare ? null : <SectionHead t={t} />}
    {t < planF.cEnd && !bare ? <Caption t={t} chunks={chunks} /> : null}
    {t >= planF.cEnd ? <EndCard t={t - planF.cEnd} line1="Explained in Pixels" line2="The whole world in pixel art" /> : null}
  </>
);
const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const RipperFinal: React.FC<{ from?: number }> = ({ from = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <LayersF t={from + frame / fps} />
      {from === 0 ? <Audio src={staticFile('ripper-long-mix.wav')} /> : null}
    </AbsoluteFill>
  );
};
// contact sheet: frame k shows 60% into shot k
export const RipperFinalSheet: React.FC = () => {
  const k = useCurrentFrame();
  const sh = planF.shots;
  const t0 = sh[k].t0, t1 = k + 1 < sh.length ? sh[k + 1].t0 : DURATION_F;
  return <AbsoluteFill style={STYLE}><LayersF t={t0 + (t1 - t0) * 0.6} /></AbsoluteFill>;
};

// The vertical Short: the double event. The landscape picture sits in the middle of the 9:16 frame, with a headline
// above and large captions below, then an end card pointing to the full film.
import shortData from '../public/ripper-long-short.json';
const SS = shortData.scenes;
export const SHORT_END_F = SS[SS.length - 1].start;
export const SHORT_DURATION_F = shortData.duration;
const shortChunks = shortData.chunks as Word[][];
export const RipperFinalShort: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / 30;
  const tf = Math.min(t, SHORT_END_F - 0.001) - SS[0].start + scene('double').start;
  return (
    <AbsoluteFill style={{ ...STYLE, background: '#0d0a08' }}>
      <div style={{ position: 'absolute', left: 0, top: 1240, width: 3840, height: 2160, transform: 'scale(0.5625)', transformOrigin: '0 0' }}>
        <LayersF t={tf} bare />
      </div>
      <div style={{ position: 'absolute', top: 560, left: 0, right: 0, textAlign: 'center', fontFamily: FONT, fontVariantLigatures: 'none' }}>
        <div style={{ fontSize: 76, color: AMBER, fontWeight: 600, letterSpacing: 6 }}>JACK THE RIPPER · 30 SEPT 1888</div>
        <div style={{ fontSize: 150, color: CREAM, fontWeight: 700, lineHeight: 1.05, marginTop: 30, textShadow: '10px 10px 0 #000' }}>14 minutes<br />in Mitre Square</div>
      </div>
      {t < SHORT_END_F ? <Caption t={t} chunks={shortChunks} portrait /> : null}
      {t >= SHORT_END_F ? <EndCard t={t - SHORT_END_F} line1="Full documentary on the channel" line2="Jack the Ripper, explained in pixels" portrait /> : null}
      <Audio src={staticFile('ripper-long-short.wav')} />
    </AbsoluteFill>
  );
};
// Thumbnail: the real 1890s map of Mitre Square with the beat and the clock, and the question the film answers
export const ThumbFinal: React.FC = () => {
  const [x, y] = LL(...M(1240, 1060));
  return (
    <AbsoluteFill style={STYLE}>
      <GeoMap cam={{ x, y, w: 1650 / 4 }}>{(p) => (
        <>
          <AbsoluteFill style={{ background: 'linear-gradient(90deg, rgba(10,7,5,0.92) 0%, rgba(10,7,5,0.75) 45%, rgba(10,7,5,0.1) 75%)' }} />
          <PixRoute pts={pts(p, BEAT)} color="#7f9fe0" w={18} dash />
          <Person {...xy(p, M(1170, 1110))} kind="shadow" b={22} />
          <PixClock h={1} m={44} x={3300} y={560} r={300} />
        </>
      )}</GeoMap>
      <AbsoluteFill style={{ justifyContent: 'center', paddingLeft: 170, fontFamily: FONT }}>
        <div style={{ fontSize: 300, fontWeight: 700, color: CREAM, lineHeight: 0.95, textShadow: '18px 18px 0 #000, 12px 0 0 #000, 0 12px 0 #000' }}>JACK<br />THE<br />RIPPER</div>
        <div style={{ marginTop: 50, display: 'inline-block', alignSelf: 'flex-start', background: '#c8321e', color: CREAM, fontSize: 110, fontWeight: 700, lineHeight: 1.05, padding: '18px 48px 30px', border: '12px solid #fff6e0', boxShadow: '12px 12px 0 #000' }}>WHY WAS HE<br />NEVER CAUGHT?</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

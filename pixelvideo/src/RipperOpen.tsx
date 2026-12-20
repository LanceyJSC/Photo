// The opening 33 seconds, designed beat by beat: pixel art tells the story, and the real 1890s Ordnance Survey map and
// a real photograph show the real places. Every pin and label on the map is placed from latitude and longitude that
// were checked against the street names printed on the map itself.
import React from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper-long.json';
import { Cam, HPShots, HShot } from './hp/HPShots';
import { Caption, Notes, NoteT, Word } from './Overlay';
import { Frame } from './hp/core';
import { Scene, clamp01, ease, ramp } from './hp/kit';
import { whitechapel, Walker } from './hp/street';
import { alley } from './hp/sets1';
import { suspectsBoard } from './hp/sets7';
import { DShot, DocShots } from './doc/engine';
import { GeoCam, GeoMap, GeoProj, MapCredit, PixArrow, PixLabel, PixPin, PLATES, geoAt, geoKeys, AMBER, Digits } from './doc/geomap';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
// when `word` is first spoken at or after time `after`
export const W_ = (word: string, after = 0, lead = 0.12) => {
  const w = words.find((x) => x.s >= after && clean(x.t) === clean(word));
  if (!w) throw new Error(`no "${word}" after ${after}`);
  return w.s - lead;
};
export const OPEN_END = 33.2;

type Key = [number, number, number, number]; // time, zoom, x, y
export const path = (keys: Key[]) => (T: number): Cam => {
  if (T <= keys[0][0]) return { z: keys[0][1], x: keys[0][2], y: keys[0][3] };
  for (let i = 1; i < keys.length; i++) {
    const [t1, z1, x1, y1] = keys[i], [t0, z0, x0, y0] = keys[i - 1];
    if (T <= t1) { const u = ease((T - t0) / (t1 - t0)); return { z: z0 + (z1 - z0) * u, x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u }; }
  }
  const k = keys[keys.length - 1];
  return { z: k[1], x: k[2], y: k[3] };
};
// a pixel-art shot; draw and camera both get absolute video time
export const px = (t0: number, draw: (f: Frame, T: number) => Scene, cam: (T: number) => Cam, fade = 0): DShot => {
  const h: HShot = { t0, draw: (f, s) => draw(f, s + t0), cam: (s) => cam(s + t0) };
  return { t0, fade, el: (T) => <HPShots t={T} shots={[h]} /> };
};
// a real-map shot
export const map = (t0: number, keys: [number, GeoCam][], over: (T: number, p: GeoProj) => React.ReactNode, fade = 0): DShot => ({
  t0, fade,
  el: (T) => (
    <AbsoluteFill>
      <GeoMap cam={geoKeys(keys, T)}>{(p) => over(T, p)}</GeoMap>
      <MapCredit />
    </AbsoluteFill>
  ),
});

// places, all checked on the 1890s map (see scratchpad labels_chk.jpg)
export const SITE = {
  nichols: [51.52016, -0.06076], chapman: [51.52046, -0.07217], stride: [51.51366, -0.06562],
  eddowes: [51.51376, -0.07815], kelly: [51.5186, -0.07535],
} as const;
export const ORDER = ['nichols', 'chapman', 'stride', 'eddowes', 'kelly'] as const; // by date, 31 Aug to 9 Nov
export const BANK = [51.51417, -0.08861] as const; // the Bank of England (St Christopher le Stocks block on the map)
export const WHITECHAPEL = [51.51578, -0.07034] as const; // where the map prints WHITECHAPEL, on Whitechapel High Street
export const SPITALFIELDS = [51.5196, -0.0757] as const; // Spitalfields Market
const CITYMID = [51.5168, -0.0905] as const; // Coleman Street ward, inside the City
export const EASTMID = [51.5168, -0.0655] as const;
const WESTMINSTER = [51.4995, -0.1273] as const; // the Houses of Parliament

// the whole of the z15 sheet: Westminster to Limehouse
export const wide = (wm: number, dx = 0): GeoCam => {
  const p = PLATES[0], k = 2 ** (18 - p.z);
  return { x: (p.X0 * 256 + p.xoff + p.w / 2) * k + dx, y: (p.Y0 * 256 + p.h / 2) * k, w: wm / 0.3735 };
};

// people on the street
export const evening: Walker[] = [
  { kind: 'w', x0: 70, v: 15, y: 213 }, { kind: 'm', x0: 300, v: -12, y: 220 }, { kind: 'w', x0: 420, v: -9, y: 216, ph: 1 },
  { kind: 'c', x0: 190, v: 8, y: 219 }, { kind: 'm', x0: 520, v: -16, y: 214, ph: 2 },
];

// a real photograph, framed like a print on a dark ground, under a slow push
export const photo = (t0: number, t1: number, src: string, iw: number, ih: number, credit: string, dim: (T: number) => number, fade = 0.5): DShot => ({
  t0, fade,
  el: (T) => {
    const u = clamp01((T - t0) / (t1 - t0));
    const h = 1820 * (1 + 0.07 * ease(u));
    const w = (h * iw) / ih;
    return (
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2a221b 0%, #120e0b 75%)', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ position: 'relative', width: w, height: h, boxShadow: '0 30px 90px rgba(0,0,0,0.8)', outline: '18px solid #e9dfc8' }}>
          <Img src={staticFile(src)} style={{ width: '100%', height: '100%', filter: 'sepia(0.25) contrast(1.05)' }} />
          <div style={{ position: 'absolute', inset: 0, background: `rgba(10,7,5,${dim(T)})` }} />
        </div>
        <MapCredit text={credit} />
      </AbsoluteFill>
    );
  },
});

type Part = { n: number; text: string; t0: number };
const parts: Part[] = [];
let partsEnd = 0;
export const planOpen = (() => {
  const shots: DShot[] = [];
  const notes: NoteT[] = [];
  const add = (s: DShot) => shots.push(s);
  const note = (text: string, t0: number, t1: number, kind: NoteT['kind'] = 'title') => notes.push({ text, t0, t1, kind });

  // 1. "In the autumn of 1888, five women were murdered" -- pixel: the street at night, people under the lamps
  const tIn = W_('in', 3.3);
  add(px(0, (f, T) => whitechapel(f, T, 40 + T * 12, { walkers: evening }), path([[0, 1.75, 240, 170], [tIn, 1.9, 250, 172]])));
  note('AUTUMN 1888', 0.6, tIn, 'pill');

  // 2. "in London's East End, in the space of about ten weeks" -- REAL MAP: the City and the East End, then the five
  // places drop in by date, where they really are
  const tEast = W_('east', 3.5), tSpace = W_('space', 4.5), tTen = W_('ten', 5.5), tKill = W_('the', 7.5, 0.1);
  add(map(tIn, [
    [tIn, geoAt(51.5160, -0.0770, 3700)],
    [tEast + 0.6, geoAt(51.5164, -0.0725, 3300)],
    [tSpace + 0.9, geoAt(51.5176, -0.0690, 2600)],
    [tKill, geoAt(51.5176, -0.0690, 2500)],
  ], (T, p) => (
    <>
      <PixLabel {...xy(p, EASTMID)} a={ramp(T, tEast, 0.25) * (1 - ramp(T, tSpace, 0.3))} text="THE EAST END" dot={false} size={110} side="d" gap={0} />
      {ORDER.map((k, i) => <PixPin key={k} {...xy(p, SITE[k])} a={ramp(T, tSpace + 0.1 + i * 0.3, 0.35)} num={i + 1} size={1.5} />)}
    </>
  )));
  note('31 AUG  >  9 NOV 1888', tSpace + 0.3, tKill, 'pill');
  note('About ten weeks', tTen, tKill);

  // 3. "The killer was never caught." -- pixel: a faceless shape at the end of an alley, gone into the fog on "caught"
  const tCaught = W_('caught', 8), tAnd = W_('and', 9.5, 0.1);
  add(px(tKill, (f, T) => alley(f, T, { shadow: 1, fog: 1, gone: ramp(T, tCaught, 0.6) }), path([[tKill, 1.4, 240, 140], [tAnd, 2.1, 240, 138]])));

  // 4. "And more than a century later, people are still arguing about who he was." -- pixel: the board fills with names
  const tCent = W_('century', 10), tArg = W_('arguing', 12), tWho = W_('who', 13), tThis = W_('this', 14.5, 0.1);
  add(px(tAnd, (f, T) => suspectsBoard(f, T, {
    crowd: ramp(T, tAnd, 1.2), n: clamp01((T - tCent) / (tArg - tCent)) * 8, links: ramp(T, tArg, 1.0), q: ramp(T, tWho, 0.4),
  }), path([[tAnd, 1, 240, 138], [tWho, 1.02, 240, 139], [tThis, 1.08, 240, 140]])));

  // 5. "This is the story of the Whitechapel murders." -- REAL PHOTO: Dorset Street, Spitalfields, under the title
  // 5-6. "This is the story of the Whitechapel murders. The streets, the women, the hunt, and why it failed."
  // REAL PHOTO, held: Dorset Street, Spitalfields. First the title; then, as each part is named, the film's four
  // parts appear as a contents list, one on each word, over the same street.
  const tStreets = W_('streets', 17.8, 0.1), tWc = W_('whitechapel', 16), tIn2 = W_('in', 22, 0.1);
  add(photo(tThis, tIn2, 'doc/arch/dorset1902.jpg', 1276, 879, 'Dorset Street, Spitalfields, photographed 1902 · public domain',
    (T) => 0.15 + 0.4 * ramp(T, tThis + 0.5, 0.5) + 0.15 * ramp(T, tStreets - 0.4, 0.4), 0.4));
  note('JACK THE RIPPER', tThis + 0.55, tStreets - 0.75, 'big');
  note('The Whitechapel murders', tWc, tStreets - 0.75, 'sub');
  parts.push(
    { n: 1, text: 'THE STREETS', t0: tStreets },
    { n: 2, text: 'THE WOMEN', t0: W_('women', 18.5, 0.1) },
    { n: 3, text: 'THE HUNT', t0: W_('hunt', 19.5, 0.1) },
    { n: 4, text: 'WHY IT FAILED', t0: W_('why', 20.2, 0.1) },
  );
  partsEnd = tIn2 - 0.5;

  // 7-8. "In 1888, London was the biggest and richest city in the world. But just east of the banks of the City of
  // London lay Whitechapel and Spitalfields." -- REAL MAP: all of London; push into the City to the Bank of England;
  // then cross east past Aldgate to Whitechapel and Spitalfields
  const tBig = W_('biggest', 23.5), tBut = W_('but', 26.8), tBanks = W_('banks', 28), tCity = W_('city', 29), tLay = W_('lay', 30),
    tWhite = W_('whitechapel', 30.3), tSpit = W_('spitalfields', 31);
  const cityCam = geoAt(51.5152, -0.0845, 3000), eastCam = geoAt(51.5172, -0.0705, 2900);
  add(map(tIn2, [
    [tIn2, wide(9000)],
    [tBut, wide(8400, 300)],
    [tBanks + 0.3, cityCam],
    [tLay - 0.1, { ...cityCam, w: cityCam.w * 0.97 }],
    [tLay + 1.5, eastCam],
    [OPEN_END, { ...eastCam, w: eastCam.w * 0.97 }],
  ], (T, p) => {
    const b = xy(p, BANK), al = xy(p, [51.5150, -0.0745]);
    const wa = ramp(T, tBig, 0.3) * (1 - ramp(T, tBut + 0.3, 0.3));
    return (
      <>
        <PixLabel {...xy(p, WESTMINSTER)} a={wa} text="WESTMINSTER" side="r" size={64} />
        <PixLabel {...xy(p, BANK)} a={wa} text="THE CITY" side="u" size={64} />
        <PixLabel {...xy(p, EASTMID)} a={wa} text="THE EAST END" side="u" size={64} />
        <PixLabel {...b} a={ramp(T, tBanks, 0.25) * (1 - ramp(T, tLay + 0.4, 0.3))} text="BANK OF ENGLAND" side="u" size={70} />
        <PixLabel {...xy(p, CITYMID)} a={ramp(T, tCity, 0.25) * (1 - ramp(T, tLay + 0.4, 0.3))} text="THE CITY OF LONDON" dot={false} size={90} side="u" gap={40} color={AMBER} />
        <PixArrow x0={b.x + 60} y0={b.y} x1={al.x} y1={al.y} u={ramp(T, tLay - 0.2, 0.9) * (1 - ramp(T, tSpit + 0.4, 0.3))} />
        <PixLabel {...xy(p, WHITECHAPEL)} a={ramp(T, tWhite, 0.25)} text="WHITECHAPEL" side="d" size={96} />
        <PixLabel {...xy(p, SPITALFIELDS)} a={ramp(T, tSpit, 0.25)} text="SPITALFIELDS" side="u" size={96} />
      </>
    );
  }, 0.3));
  note('1888', tIn2 + 0.1, tBut, 'pill');
  note('The biggest, richest city in the world', tBig, tBut + 0.2);

  return { shots, notes };
})();
export function xy(p: GeoProj, ll: readonly [number, number]) {
  const [x, y] = p(ll[0], ll[1]);
  return { x, y };
}

// the four parts of the film, listed one by one as the narrator names them
export const Contents: React.FC<{ t: number }> = ({ t }) => {
  if (!parts.length || t < parts[0].t0 || t > partsEnd + 0.3) return null;
  const out = 1 - clamp01((t - partsEnd) / 0.3);
  const cur = parts.filter((p) => t >= p.t0).length - 1;
  return (
    <AbsoluteFill style={{ justifyContent: 'center', paddingLeft: 2020, gap: 44, opacity: out }}>
      {parts.map((p, i) => {
        const a = Math.round(clamp01((t - p.t0) / 0.2) * 4) / 4;
        if (a <= 0) return <div key={p.n} style={{ height: 150 }} />;
        const on = i === cur;
        return (
          <div key={p.n} style={{ display: 'flex', alignItems: 'center', gap: 40, height: 150, opacity: a * (on ? 1 : 0.62), transform: `translateX(${(1 - a) * -36}px)`, fontFamily: "'Pixelify Sans', monospace", fontVariantLigatures: 'none' }}>
            <div style={{ width: 130, height: 130, background: on ? AMBER : 'rgba(14,10,8,0.85)', border: `6px solid ${AMBER}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '6px 6px 0 rgba(0,0,0,0.6)' }}>
              <Digits text={String(p.n)} b={12} color={on ? '#1a120c' : AMBER} />
            </div>
            <div style={{ fontSize: 128, fontWeight: 700, color: '#fff6e0', textShadow: '12px 12px 0 #000, 6px 0 0 #000, 0 6px 0 #000, -6px -6px 0 #000', letterSpacing: 6, whiteSpace: 'nowrap' }}>{p.text}</div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

export const LayersO: React.FC<{ t: number }> = ({ t }) => (
  <>
    <DocShots t={t} shots={planOpen.shots} />
    <Notes t={t} notes={planOpen.notes} />
    <Contents t={t} />
    <Caption t={t} chunks={chunks} />
  </>
);
const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const RipperOpen: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <LayersO t={frame / fps} />
      <Audio src={staticFile('ripper-long-mix.wav')} />
    </AbsoluteFill>
  );
};

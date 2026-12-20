// Jack the Ripper: the documentary. Rebuilt around real sources: the Ordnance Survey map of London surveyed in the
// 1890s (National Library of Scotland), the real letters, police posters and photographs (public domain, Wikimedia
// Commons), and explainer diagrams. Slow camera, longer shots, every move tied to a word in the narration.
// House rules: no blood, no bodies, no re-enactments; the killer is only ever a faceless shadow;
// the Lusk box stays closed; the women are named and remembered.
import React from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper-long.json';
import ARCH from '../public/doc/arch/index.json';
import { HPShots } from './hp/HPShots';
import { whitechapel } from './hp/street';
import { alley } from './hp/sets1';
import { EndCard } from './Overlay';
import {
  AMBER, CREAM, ChapterCard, Credit, DShot, DocCaption, DocShots, INK, Pin, Plate, Proj, QuoteCard, RED, Route, SANS, SERIF,
  ScaleBar, Spotlight, Strap, Tag, Vignette, Cam, camKeys, ease, fade, ramp, Word, Head,
} from './doc/engine';
import { BoothKey, Clock, FactCard, Inquiry, Lodging, MtDNA, Names, NightLog, Parcel, Problems, Profile, Statement, SuspectFile, TenWeeks, Tools } from './doc/diagrams';
import { FIVE, MapKey, SITES, W18, fromWc18, geo, mapSize, mPerPx } from './doc/geo';

export const chunksD = data.chunks as Word[][];
const words = chunksD.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
const S = data.scenes;
export const DURATION_D = data.duration;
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

// ---------------------------------------------------------------- sources
type Arch = { src: string; w: number; h: number; credit: string };
const ARC = ARCH as Record<string, Arch>;
const arch = (k: string): Arch | undefined => ARC[k];
export const OS = 'Ordnance Survey, London, surveyed 1890s · National Library of Scotland (CC BY)';
const BOOTH = 'Charles Booth, Descriptive Map of London Poverty, 1889';

export const MAPS: Record<MapKey, string> = {
  map_wc18: 'doc/map_wc18.jpg', map_london15: 'doc/map_london15.jpg', site_mitre: 'doc/site_mitre.jpg', site_bucks: 'doc/site_bucks.jpg',
  site_hanbury: 'doc/site_hanbury.jpg', site_berner: 'doc/site_berner.jpg', site_dorset: 'doc/site_dorset.jpg', site_goulston: 'doc/site_goulston.jpg', site_lodging: 'doc/site_lodging.jpg',
};
// image position of a lat/lon, or of a point measured on the z18 map, on map k
const G = (k: MapKey, lat: number, lon: number) => geo(k, lat, lon);
export const G18 = (k: MapKey, p: [number, number]) => { const [la, lo] = fromWc18(p[0], p[1]); return geo(k, la, lo); };
export const site = (k: MapKey, s: keyof typeof SITES) => G(k, SITES[s].lat, SITES[s].lon);
export const cam = (c: [number, number], w: number): Cam => ({ cx: c[0], cy: c[1], w });
export const mid = (a: [number, number], b: [number, number]): [number, number] => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];

// a map shot: camera keys in absolute time, overlays drawn in screen space
export const mapShot = (t0: number, k: MapKey, keys: [number, Cam][], over?: (T: number, pr: Proj) => React.ReactNode, f?: number): DShot => ({
  t0, fade: f,
  el: (T) => {
    const { w, h } = mapSize(k);
    return (
      <AbsoluteFill>
        <Plate src={MAPS[k]} iw={w} ih={h} cam={camKeys(keys, T)}>{(pr) => (over ? over(T, pr) : null)}</Plate>
        <Vignette k={0.35} />
        <Credit text={OS} />
      </AbsoluteFill>
    );
  },
});
// an archive document or photograph on the desk
const docShot = (t0: number, k: string, keys: (a: Arch) => [number, Cam][], over?: (T: number, pr: Proj, a: Arch) => React.ReactNode, f?: number, fallback?: DShot): DShot => {
  const a = arch(k);
  if (!a) return fallback ?? { t0, fade: f, el: () => <AbsoluteFill style={{ background: '#120e0b' }} /> };
  return {
    t0, fade: f,
    el: (T) => (
      <AbsoluteFill>
        <Plate src={a.src} iw={a.w} ih={a.h} cam={clampCam(k, camKeys(keys(a), T))} desk>{(pr) => (over ? over(T, pr, a) : null)}</Plate>
        <Vignette k={0.4} />
        <Credit text={a.credit} />
      </AbsoluteFill>
    ),
  };
};
// small photographs are not enlarged past 2.4x, so they stay sharp in 4K (they sit smaller on the desk instead)
const PHOTOS = new Set(['abberline', 'lusk', 'macnaghten', 'druitt', 'ostrog', 'tumblety', 'sickert', 'maybrick', 'lawende', 'warren_ipn', 'diemschutz']);
const clampCam = (k: string, c: Cam): Cam => (PHOTOS.has(k) && c.w < 3840 / 2.4 ? { ...c, w: 3840 / 2.4 } : c);
// whole-document framing helpers: fit the page in the frame height with a margin
const fitCam = (a: Arch, m = 1.25, dx = 0): Cam => ({ cx: a.w / 2 + dx, cy: a.h / 2, w: Math.max(a.w * m, (a.h * m * 16) / 9) });
// a portrait photograph standing left of centre, leaving room for a name strap on the right
const portraitCam = (a: Arch, m: number): Cam => {
  const c = fitCam(a, m);
  const w = Math.max(c.w, 3840 / 2.4);
  return { cx: a.w / 2 + (1920 - 1250) * (w / 3840), cy: a.h / 2, w };
};
const boxCam = (r: [number, number, number, number], m = 1.6): Cam => ({ cx: r[0] + r[2] / 2, cy: r[1] + r[3] / 2, w: Math.max(r[2] * m, (r[3] * m * 16) / 9) });
const RR = (pr: Proj, r: [number, number, number, number]): [number, number, number, number] => {
  const [x0, y0] = pr.p(r[0], r[1]); const [x1, y1] = pr.p(r[0] + r[2], r[1] + r[3]);
  return [x0, y0, x1 - x0, y1 - y0];
};
const diag = (t0: number, el: (T: number) => React.ReactNode, f?: number): DShot => ({ t0, fade: f, el });
// pixel-art atmosphere, used sparingly
const pixel = (t0: number, draw: Parameters<typeof HPShots>[0]['shots'][number]['draw'], c?: (l: number) => { z: number; x: number; y: number }, f?: number): DShot => ({
  t0, fade: f, el: (T) => <HPShots t={Math.max(0, T - t0)} shots={[{ t0: 0, draw, cam: c }]} />,
});

// highlight rectangles on the letters (image pixels)
type Rc = [number, number, number, number];
const box = (x0: number, y0: number, x1: number, y1: number): Rc => [x0, y0, x1 - x0, y1 - y0];
const LETTER = {
  dear: box(25, 62, 210, 112), date: box(340, 42, 565, 95), keep: box(35, 115, 685, 245),
  yours: box(300, 280, 510, 335), jack: box(345, 325, 625, 380), trade: box(35, 380, 708, 440),
  codding: box(25, 15, 480, 135), double: box(25, 195, 480, 300), saucySig: box(100, 615, 470, 680),
  fromHell: box(300, 20, 605, 100), mrLusk: box(20, 100, 300, 195), catchMe: box(255, 685, 650, 800),
};

export const planD = (() => {
  const shots: DShot[] = [];
  const add = (...s: DShot[]) => shots.push(...s);
  const wc = (p: keyof typeof SITES) => site('map_wc18', p);

  // ================================================================ intro
  {
    const tFive = A('intro', 0, 'murdered'), t1 = L('intro', 1), tMore = A('intro', 1, 'century'), t2 = L('intro', 2);
    add(
      pixel(0, (f, s) => whitechapel(f, s, 40 + s * 9, { walkers: [{ kind: 'w', x0: 60, v: 17, y: 213 }, { kind: 'c', x0: 420, v: -10, y: 220 }] }), () => ({ z: 1, x: 240, y: 135 }), 0),
      diag(tFive, (T) => <TenWeeks T={T} ts={[0, 1, 2, 3, 4].map((i) => tFive + 0.4 + i * 0.35)} tBr={A('intro', 0, 'ten')} />),
      pixel(t1, (f, s) => alley(f, s, { shadow: 1, fog: 1 }), (l) => ({ z: 1 + l * 0.02, x: 240, y: 135 })),
      diag(tMore, (T) => (
        <AbsoluteFill style={{ background: '#120e0b' }}>
          <FactCard T={T} t0={tMore} kicker="MORE THAN A CENTURY LATER" title="Who was he?" rows={[{ t: A('intro', 1, 'arguing'), text: 'More than a hundred people have been accused.' }]} />
        </AbsoluteFill>
      )),
      mapShot(t2, 'map_wc18', [[t2, cam([2800, 2100], 5200)], [E('intro', 2) + 1, cam([2700, 2050], 4300)]], (T) => (
        <>
          <AbsoluteFill style={{ background: `rgba(14,11,8,${0.55})` }} />
          <div style={{ position: 'absolute', left: 0, right: 0, top: 700, textAlign: 'center', color: CREAM, opacity: ease(ramp(T, t2, 0.8)) }}>
            <div style={{ fontFamily: SANS, fontSize: 56, letterSpacing: 20, fontWeight: 600, color: AMBER }}>JACK THE RIPPER</div>
            <div style={{ fontFamily: SERIF, fontSize: 230, fontWeight: 500, marginTop: 20 }}>The Whitechapel Murders</div>
            <div style={{ fontFamily: SANS, fontSize: 70, fontWeight: 500, marginTop: 50, display: 'flex', justifyContent: 'center', gap: 70 }}>
              {[['The streets', 'streets'], ['The women', 'women'], ['The hunt', 'hunt'], ['Why it failed', 'failed']].map(([w, k]) => (
                <span key={k} style={{ opacity: ease(ramp(T, A('intro', 2, k), 0.4)) }}>{w}</span>
              ))}
            </div>
          </div>
        </>
      )),
    );
  }

  // ================================================================ Whitechapel: London, Booth, the dark streets
  {
    const c = L('city', 0), tEast = A('city', 0, 'east'), tWh = A('city', 0, 'whitechapel');
    const LON = (lat: number, lon: number) => G('map_london15', lat, lon);
    const city = LON(51.5142, -0.0886), wm = LON(51.4995, -0.1248), wch = LON(51.5165, -0.066), spt = LON(51.5198, -0.0745), thames = LON(51.5065, -0.103);
    add(
      mapShot(c, 'map_london15', [[c, cam([1600, 1100], 3100)], [tEast, cam([1700, 1050], 2600)], [E('city', 0) + 0.6, cam([2250, 900], 1500)]], (T, pr) => (
        <>
          <Tag {...xy(pr.p(...wm))} a={ramp(T, c + 1.2, 0.6) * (1 - ramp(T, tEast + 1, 0.5))} text="WESTMINSTER" anchor="l" />
          <Tag {...xy(pr.p(...thames))} a={ramp(T, c + 1.8, 0.6) * (1 - ramp(T, tEast + 1, 0.5))} text="River Thames" dark={false} />
          <Tag {...xy(pr.p(...city))} a={ramp(T, A('city', 0, 'banks'), 0.6)} text="THE CITY OF LONDON" />
          <Tag {...xy(pr.p(...wch))} a={ramp(T, tWh, 0.6)} text="WHITECHAPEL" color={AMBER} />
          <Tag {...xy(pr.p(...spt))} a={ramp(T, A('city', 0, 'spitalfields'), 0.6)} text="SPITALFIELDS" color={AMBER} />
        </>
      )),
    );
    // Booth: his key, explained over the real map of the streets he coloured
    const b = L('city', 1);
    const tWell = A('city', 1, 'red'), tPoor = A('city', 1, 'light'), tVery = A('city', 1, 'dark'), tBlack = A('city', 1, 'black');
    const booth = arch('booth');
    add(booth
      ? docShot(b, 'booth', (a) => [[b, fitCam(a, 1.05)], [E('city', 1), fitCam(a, 0.9)]], (T) => <BoothKey T={T} t0={b + 1} tWell={tWell} tPoor={tPoor} tVery={tVery} tBlack={tBlack} />)
      : diag(b, (T) => (
        <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 40% 40%, #f3ead6 0%, #e2d5b8 100%)' }}>
          <div style={{ position: 'absolute', left: 260, top: 420, width: 1800, color: INK }}>
            <div style={{ fontFamily: SANS, fontSize: 52, letterSpacing: 12, fontWeight: 700, color: RED }}>1886 – 1903</div>
            <div style={{ fontFamily: SERIF, fontSize: 170, fontWeight: 500, lineHeight: 1.02, marginTop: 20 }}>Charles Booth's poverty survey</div>
            <div style={{ fontFamily: SANS, fontSize: 64, fontWeight: 500, marginTop: 60, lineHeight: 1.35, opacity: ease(ramp(T, A('city', 1, 'colouring'), 0.6)) }}>Researchers walked every street in London and coloured it in by how poor the people living there were.</div>
          </div>
          <BoothKey T={T} t0={b + 1} tWell={tWell} tPoor={tPoor} tVery={tVery} tBlack={tBlack} />
        </AbsoluteFill>
      )));
    const t2 = L('city', 2);
    const lk: MapKey = 'site_lodging';
    const fd = G18(lk, W18.flowerDean), th = G18(lk, W18.thrawl), ds = G18(lk, W18.dorset);
    const c3: [number, number] = [(fd[0] + th[0] + ds[0]) / 3 + 150, (fd[1] + th[1] + ds[1]) / 3];
    add(mapShot(t2, lk, [[t2, cam(c3, 3000)], [E('city', 2) + 0.8, cam(c3, 2600)]], (T, pr) => (
      <>
        <Pin {...pxy(pr.p(...fd))} a={ramp(T, A('city', 2, 'flower'), 0.6)} title="Flower and Dean Street" side="u" color="#2a4f9a" />
        <Pin {...pxy(pr.p(...th))} a={ramp(T, A('city', 2, 'thrawl'), 0.6)} title="Thrawl Street" side="d" color="#2a4f9a" />
        <Pin {...pxy(pr.p(...ds))} a={ramp(T, A('city', 2, 'dorset'), 0.6)} title="Dorset Street" side="u" color="#111" />
        <Tag x={1920} y={1760} a={ramp(T, A('city', 2, 'blue'), 0.6)} text="On Booth's map: dark blue and black" />
      </>
    )));
  }

  // ================================================================ lodging houses
  {
    const outcast = arch('outcast');
    const tStreets = A('lodging', 2, 'walk');
    add(diag(L('lodging', 0), (T) => (
      <Lodging T={T} tHouses={A('lodging', 0, 'two')} tPeople={A('lodging', 0, 'sleeping')} tSingle={A('lodging', 1, 'single')} tDouble={A('lodging', 1, 'double')}
        tDaily={A('lodging', 1, 'money')} tPay={L('lodging', 2)} tWork={A('lodging', 2, 'workhouse')} tStones={A('lodging', 2, 'stones')} tStreets={tStreets} />
    )));
    if (outcast) add(docShot(tStreets + 1.2, 'outcast', (a) => [[tStreets + 1.2, fitCam(a, 1.05)], [E('lodging', 2) + 0.8, fitCam(a, 0.85)]], (T) => <Tag x={1920} y={1900} a={ramp(T, tStreets + 1.6, 0.5)} text="Sleeping out: The Illustrated London News, 13 October 1888" size={46} />));
  }

  // ================================================================ beats: a constable's round on the real streets
  {
    const t0 = L('beats', 0);
    const k: MapKey = 'site_lodging';
    // an illustrative beat round one block: Commercial St, Flower and Dean St, Lolesworth St, Thrawl St
    const loop = ([[2086, 1850], [2376, 1822], [2386, 1945], [2116, 1980], [2086, 1850]] as [number, number][]).map((p) => G18(k, p));
    const per = 7.5; // seconds of screen time for one round
    add(mapShot(t0, k, [[t0, cam(mid(loop[0], loop[2]), 1500)], [E('beats', 1) + 0.6, cam(mid(loop[0], loop[2]), 1250)]], (T, pr) => {
      const u = ((T - t0 - 1.2) / per);
      const pts = loop.map((p) => pr.p(...p));
      const lap = Math.max(0, u);
      const along = lap - Math.floor(lap);
      // constable position along the loop
      let Ls = 0; const seg = pts.slice(1).map((p, i) => { const d = Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]); Ls += d; return d; });
      let left = along * Ls, cx = pts[0][0], cy = pts[0][1];
      for (let i = 0; i < seg.length; i++) { if (left <= seg[i]) { cx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * (left / seg[i]); cy = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * (left / seg[i]); break; } left -= seg[i]; }
      const minutes = Math.min(15, lap * 15);
      return (
        <>
          <Route pts={pts} u={ramp(T, t0 + 0.4, 1.2)} color="#2a4f9a" width={12} dash />
          {T > t0 + 1.2 ? <Pin x={cx} y={cy} a={1} num="PC" color="#2a4f9a" scale={0.9} /> : null}
          <Clock x={3300} y={560} r={260} min={minutes} label={`${Math.round(minutes)} min`} a={ramp(T, A('beats', 0, 'constables'), 0.6)} />
          <Tag x={1920} y={300} a={ramp(T, t0 + 0.6, 0.6)} text="A constable's beat (illustration)" />
          <Tag x={1920} y={1800} a={ramp(T, L('beats', 1), 0.6)} text="Remember this: about 15 minutes" color={AMBER} />
        </>
      );
    }));
  }

  // ================================================================ the five
  {
    const ws: [string, number][] = [['mary', 0], ['annie', 0], ['elizabeth', 0], ['catherine', 0], ['mary', 1]];
    const ts = ws.map(([w, n]) => A('five', 0, w, n, 0.25));
    add(diag(scene('five').start, (T) => <Names T={T} ts={ts} title="THE FIVE" />, 0.8));
  }

  // ================================================================ each woman: a life card, then the place on the real map
  {
    // Nichols
    const n0 = L('nichols', 0), n1 = L('nichols', 1);
    add(diag(n0, (T) => <Profile T={T} t0={n0} name="Mary Ann Nichols" dates="1845 – 1888" facts={[{ t: A('nichols', 0, 'polly'), text: 'Known as Polly' }, { t: A('nichols', 0, 'forty-three'), text: 'Aged 43' }, { t: A('nichols', 0, 'mother'), text: 'A mother of five' }]} />));
    const thr = G18('map_wc18', W18.thrawl), bk = wc('nichols');
    const tB = A('nichols', 1, "buck's");
    add(mapShot(n1, 'map_wc18', [[n1, cam(thr, 1700)], [tB - 0.6, cam(thr, 1700)], [tB + 1.6, cam(mid(thr, bk), 3300)], [E('nichols', 1) + 0.8, cam(bk, 1500)]], (T, pr) => (
      <>
        <Pin {...pxy(pr.p(...thr))} a={ramp(T, A('nichols', 1, 'thrawl'), 0.6)} title="Thrawl Street" sub="turned away: no 4d for a bed" side="u" color="#2a4f9a" />
        <Pin {...pxy(pr.p(...bk))} a={ramp(T, tB, 0.6)} num={1} title="Buck's Row" sub="early hours, 31 August 1888" side="u" />
      </>
    )));
    const bucks = arch('bucksrow');
    const tBk = A('nichols', 1, 'early');
    if (bucks) add(docShot(tBk, 'bucksrow', (a) => [[tBk, fitCam(a, 1.1)], [E('nichols', 1) + 1.5, fitCam(a, 0.95)]], (T) => <Tag x={1920} y={1880} a={ramp(T, tBk + 0.4, 0.5)} text="Buck's Row" size={50} />));

    // Chapman
    const c0 = L('chapman', 0), c1 = L('chapman', 1);
    add(diag(c0, (T) => <Profile T={T} t0={c0} name="Annie Chapman" dates="1840 – 1888" facts={[{ t: A('chapman', 0, 'forty-seven'), text: 'Aged 47' }, { t: A('chapman', 0, 'windsor'), text: 'Once lived in Windsor, married to a coachman' }, { t: A('chapman', 0, 'drifted'), text: 'After they separated, she drifted to Spitalfields, already ill' }]} />));
    const hb = site('site_hanbury', 'chapman');
    add(mapShot(c1, 'site_hanbury', [[c1, cam(hb, 2400)], [E('chapman', 1) + 0.8, cam(hb, 1300)]], (T, pr) => (
      <>
        <Tag x={1920} y={300} a={ramp(T, c1 + 0.4, 0.5) * (1 - ramp(T, A('chapman', 1, 'found'), 0.4))} text="Also turned away for lack of bed money" />
        <Pin {...pxy(pr.p(...hb))} a={ramp(T, A('chapman', 1, 'twenty-nine'), 0.6)} num={2} title="Yard behind 29 Hanbury Street" sub="8 September 1888" side="u" />
      </>
    )));
    const h29 = arch('hanbury29');
    const tH29 = A('chapman', 1, 'street') + 0.1;
    if (h29) add(docShot(tH29, 'hanbury29', (a) => [[tH29, fitCam(a, 1.15)], [E('chapman', 1) + 1.5, fitCam(a, 1)]], (T) => <Tag x={1920} y={1880} a={ramp(T, tH29 + 0.4, 0.5)} text="29 Hanbury Street" size={50} />));

    // Stride
    const s0 = L('stride', 0), tDut = A('stride', 0, "dutfield's");
    add(diag(s0, (T) => <Profile T={T} t0={s0} name="Elizabeth Stride" dates="1843 – 1888" facts={[{ t: A('stride', 0, 'forty-four'), text: 'Aged 44' }, { t: A('stride', 0, 'sweden'), text: 'Born on a farm in Sweden' }, { t: A('stride', 0, 'london'), text: 'Came to London in her twenties' }]} />));
    const bs = site('site_berner', 'stride');
    add(mapShot(tDut - 1.2, 'site_berner', [[tDut - 1.2, cam(bs, 2300)], [E('stride', 0) + 0.8, cam(bs, 1300)]], (T, pr) => (
      <Pin {...pxy(pr.p(...bs))} a={ramp(T, tDut, 0.6)} num={3} title="Dutfield's Yard, off Berner Street" sub="1 am, 30 September 1888" side="u" />
    )));

    // Eddowes
    const e0 = L('eddowes', 0), tMit = A('eddowes', 0, 'mitre');
    const ms = site('site_mitre', 'eddowes');
    add(mapShot(e0, 'site_mitre', [[e0, cam(ms, 2600)], [A('eddowes', 0, 'she') + 0.6, cam(ms, 1500)]], (T, pr) => (
      <>
        <Tag x={1920} y={300} a={ramp(T, e0 + 0.3, 0.5)} text="Less than an hour later" />
        <Pin {...pxy(pr.p(...ms))} a={ramp(T, tMit, 0.6)} num={4} title="Mitre Square" sub="30 September 1888" side="u" />
      </>
    )));
    const tShe = A('eddowes', 0, 'she');
    add(diag(tShe, (T) => <Profile T={T} t0={tShe} name="Catherine Eddowes" dates="1842 – 1888" facts={[{ t: tShe, text: 'Aged 46' }, { t: A('eddowes', 0, 'hops'), text: 'Just back from picking hops in Kent' }, { t: A('eddowes', 0, 'cell'), text: 'Spent the evening in a police cell, for being drunk' }]} />));

    // Kelly
    const k0 = L('kelly', 0), tMil = A('kelly', 0, "miller's");
    add(diag(k0, (T) => <Profile T={T} t0={k0} name="Mary Jane Kelly" dates="c. 1863 – 1888" facts={[{ t: A('kelly', 0, 'twenty-five'), text: 'About 25' }, { t: A('kelly', 0, 'little'), text: 'Little about her past can be confirmed' }, { t: A('kelly', 0, 'indoors'), text: 'The only one killed indoors' }]} />));
    const dk = site('site_dorset', 'kelly');
    add(mapShot(tMil - 1.3, 'site_dorset', [[tMil - 1.3, cam(dk, 2400)], [E('kelly', 0) + 0.8, cam(dk, 1400)]], (T, pr) => (
      <Pin {...pxy(pr.p(...dk))} a={ramp(T, tMil, 0.6)} num={5} title="Miller's Court, off Dorset Street" sub="9 November 1888" side="u" />
    )));
    const d02 = arch('dorset1902');
    const tD02 = A('kelly', 0, 'dorset') + 0.3;
    if (d02) add(docShot(tD02, 'dorset1902', (a) => [[tD02, fitCam(a, 1.05)], [E('kelly', 0) + 1.5, fitCam(a, 0.9)]], (T) => <Tag x={1920} y={1880} a={ramp(T, tD02 + 0.5, 0.5)} text="Dorset Street, photographed in 1902" size={50} />));
  }

  // ================================================================ all five on one map; Rubenhold; poverty
  {
    const t0 = L('fivemap', 0), t1 = L('fivemap', 1), t2 = L('fivemap', 2);
    const pts = FIVE.map((p) => wc(p));
    const ctr = mid(wc('eddowes'), wc('nichols'));
    const lodge = mid(G18('map_wc18', W18.flowerDean), G18('map_wc18', W18.thrawl));
    void ctr;
    add(mapShot(t0, 'map_wc18', [[t0, cam([2816, 2150], 5600)], [E('fivemap', 0) + 0.8, cam([2860, 2130], 5300)]], (T, pr) => (
      <>
        {pts.map((p, i) => <Pin key={i} {...pxy(pr.p(...p))} a={ramp(T, t0 + 0.3 + i * 0.3, 0.5)} num={i + 1} title={SITES[FIVE[i]].place.split(',')[0]} sub={SITES[FIVE[i]].date} side="u" scale={0.8} />)}
        <Pin {...pxy(pr.p(...lodge))} a={ramp(T, A('fivemap', 0, 'lodging'), 0.6)} title="Lodging houses" color="#2a4f9a" side="l" scale={0.8} />
        <ScaleBar s={pr.s} mpp={mPerPx('map_wc18')} a={ramp(T, A('fivemap', 0, 'mile'), 0.6)} metres={805} label="½ mile" x={2160} y={150} />
      </>
    )));
    add(diag(t1, (T) => (
      <FactCard T={T} t0={t1} kicker="FOR MORE THAN A CENTURY" title="“Simply remembered as prostitutes”" rows={[
        { t: A('fivemap', 1, 'historian'), text: 'Historian Hallie Rubenhold, in her book The Five (2019),' },
        { t: A('fivemap', 1, 'three'), text: 'argues that for at least three of them, there is no real evidence of that.' },
      ]} />
    )));
    const lk: MapKey = 'site_lodging';
    add(mapShot(t2, lk, [[t2, cam(G18(lk, W18.flowerDean), 2600)], [E('fivemap', 2) + 0.8, cam(G18(lk, W18.flowerDean), 2200)]], (T) => (
      <>
        <AbsoluteFill style={{ background: `rgba(14,11,8,${0.5 * ease(ramp(T, t2, 1))})` }} />
        <div style={{ position: 'absolute', left: 0, right: 0, top: 820, textAlign: 'center', fontFamily: SERIF, fontSize: 150, color: CREAM, opacity: ease(ramp(T, A('fivemap', 2, 'poverty,'), 0.6)) }}>Poverty,</div>
        <div style={{ position: 'absolute', left: 0, right: 0, top: 1020, textAlign: 'center', fontFamily: SERIF, fontStyle: 'italic', fontSize: 120, color: CREAM, opacity: ease(ramp(T, A('fivemap', 2, 'nowhere'), 0.6)) }}>and nowhere safe to sleep.</div>
      </>
    )));
  }

  // ================================================================ the double event
  {
    const c = L('double', 0), t1 = L('double', 1), tWh = A('double', 1, 'whistles'), t2 = L('double', 2), t3 = L('double', 3), t4 = L('double', 4), t5 = L('double', 5);
    const st = wc('stride'), ed = wc('eddowes'), bg = G18('map_wc18', W18.bishopsgate);
    const log = (T: number) => (
      <NightLog T={T} rows={[
        { t: A('double', 1, 'found'), time: '1:00', text: 'Stride found in Dutfield\'s Yard' },
        { t: A('double', 2, 'let'), time: '~1:00', text: 'Eddowes let out of Bishopsgate police station' },
        { t: A('double', 3, 'empty.'), time: '1:30', text: 'PC Watkins: Mitre Square empty' },
        { t: A('double', 4, 'woman'), time: '1:35', text: 'Three men see a woman and a man' },
        { t: A('double', 5, 'found'), time: '1:44', text: 'Watkins finds Eddowes', hot: true },
      ]} />
    );
    add(mapShot(c, 'map_wc18', [[c, cam(mid(st, ed), 3900)], [t1, cam(mid(st, ed), 3600)]], (T, pr) => (
      <>
        <Pin {...pxy(pr.p(...st))} a={ramp(T, c + 0.5, 0.5)} num={3} title="Berner Street" side="u" scale={0.9} />
        <Pin {...pxy(pr.p(...ed))} a={ramp(T, c + 1, 0.5)} num={4} title="Mitre Square" side="u" scale={0.9} />
        <Tag x={1920} y={260} a={ramp(T, c + 0.3, 0.5)} text="The night of 30 September 1888" />
      </>
    ), 0.8));
    const bs = site('site_berner', 'stride');
    add(mapShot(t1, 'site_berner', [[t1, cam(bs, 2000)], [t2, cam(bs, 1500)]], (T, pr) => {
      const [x, y] = pr.p(...bs);
      const w = ramp(T, tWh, 3);
      return (
        <>
          <Pin x={x} y={y} a={ramp(T, A('double', 1, "dutfield's"), 0.6)} num={3} title="Dutfield's Yard" sub="1:00 am" side="l" />
          {w > 0 ? [0, 1, 2].map((i) => { const q = (w * 3 + i / 3) % 1; return <svg key={i} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }} width={1} height={1}><circle cx={x} cy={y} r={120 + q * 900} fill="none" stroke={RED} strokeWidth={8} opacity={(1 - q) * 0.6} /></svg>; }) : null}
          <Tag x={1920} y={1780} a={ramp(T, tWh, 0.5)} text="Police whistles all around Berner Street" />
          {log(T)}
        </>
      );
    }));
    add(mapShot(t2, 'map_wc18', [[t2, cam(st, 2600)], [t3 - 0.4, cam(mid(st, bg), 4000)]], (T, pr) => (
      <>
        <Pin {...pxy(pr.p(...st))} a={1} num={3} title="Berner Street" side="d" scale={0.85} />
        <Route pts={[pr.p(...st), pr.p(...bg)]} u={ramp(T, t2 + 0.6, 2.2)} dash width={11} />
        <Pin {...pxy(pr.p(...bg))} a={ramp(T, A('double', 2, 'bishopsgate'), 0.5)} title="Bishopsgate police station" sub="Eddowes released about 1:00 am" side="r" color="#2a4f9a" scale={0.85} />
        <Tag {...xy(pr.p(...mid(st, bg)))} a={ramp(T, t2 + 2.2, 0.5)} text="about ¾ mile" />
        {log(T)}
      </>
    )));
    // Mitre Square, minute by minute, on the five-foot map
    const k: MapKey = 'site_mitre';
    const sq = site(k, 'eddowes');
    const P = (x: number, y: number): [number, number] => [x, y]; // site_mitre image pixels (read off the map)
    const mitreIn = [P(1010, 1330), P(1060, 1250), P(1110, 1185)];
    const watkins = [P(820, 1420), P(1010, 1330), P(1060, 1250), P(1150, 1120), P(1180, 1150), P(1110, 1185), P(1060, 1250), P(1010, 1330), P(820, 1420)];
    const church = [P(1270, 950), P(1520, 880)];
    const exits = [[P(1100, 1190), P(860, 1410)], [P(1200, 1040), P(1560, 870)], [P(1080, 1080), P(900, 880)]] as [number, number][][];
    const sqCam = cam([1250, 1080], 1500);
    add(mapShot(t3, k, [[t3, cam([1200, 1100], 2200)], [t4, sqCam], [t5, sqCam], [E('double', 5) + 0.8, cam([1180, 1130], 1300)]], (T, pr) => {
      const pp = (p: [number, number]) => pr.p(...p);
      const now = T < t4 ? [1, 30] : T < t5 ? [1, 35] : [1, 44];
      return (
        <>
          <Route pts={watkins.map(pp)} u={T < t4 ? ramp(T, t3 + 0.8, 4) : 0} color="#2a4f9a" width={12} arrow />
          <Tag {...xy(pp(P(830, 1480)))} a={ramp(T, A('double', 3, 'pc'), 0.5) * (1 - ramp(T, t4, 0.4))} text="PC Watkins's beat" color="#9cc0ff" />
          <Tag {...xy(pp(P(1150, 1110)))} a={ramp(T, A('double', 3, 'empty.'), 0.4) * (1 - ramp(T, t4, 0.4))} text="EMPTY" />
          <Route pts={church.map(pp)} u={ramp(T, A('double', 4, 'passage'), 1)} color={AMBER} width={20} />
          <Pin {...pxy(pp(church[1]))} a={ramp(T, A('double', 4, 'woman'), 0.5) * (1 - ramp(T, t5, 0.4))} title="A woman and a man" sub="end of Church Passage, 1:35" side="r" color={AMBER} scale={0.85} />
          <Tag {...xy(pp(P(1640, 640)))} a={ramp(T, A('double', 4, 'three'), 0.5) * (1 - ramp(T, t5, 0.4))} text="Three men leaving a club on Duke Street" size={44} />
          <Route pts={mitreIn.map(pp)} u={T >= t5 ? ramp(T, t5 + 0.3, 1.5) : 0} color="#2a4f9a" width={12} arrow />
          <Pin {...pxy(pp(sq))} a={ramp(T, A('double', 5, 'found'), 0.5)} num={4} title="Eddowes found, 1:44 am" side="l" scale={0.85} />
          {exits.map((e, i) => <Route key={i} pts={e.map(pp)} u={ramp(T, A('double', 5, 'walked'), 1)} color={RED} width={10} dash arrow />)}
          <Clock x={330} y={430} r={230} min={now[1]} label={`${now[0]}:${String(now[1]).padStart(2, '0')}`} a={1} />
          <Tag x={1920} y={1760} a={ramp(T, A('double', 5, 'fourteen'), 0.5)} text="About 14 minutes" color={AMBER} size={72} />
        </>
      );
    }, 0.6));
  }

  // ================================================================ two forces; the apron and the wall
  {
    const t0 = L('apron', 0), t1 = L('apron', 1), t2 = L('apron', 2);
    const bnd = ([[1490, 2190], [1561, 2284], [1971, 2784], [2091, 2904], [2201, 3044], [2311, 3084]] as [number, number][]);
    const ed = wc('eddowes'), gs = G18('map_wc18', W18.goulston);
    const am: [number, number] = [(ed[0] + gs[0]) / 2, (ed[1] + gs[1]) / 2 + 150];
    add(mapShot(t0, 'map_wc18', [[t0, cam(am, 2700)], [t1, cam(am, 2400)]], (T, pr) => (
      <>
        <Route pts={bnd.map((p) => pr.p(...G18('map_wc18', p)))} u={ramp(T, A('apron', 0, 'city'), 1.6)} color={AMBER} width={14} glow />
        <Pin {...pxy(pr.p(...ed))} a={1} num={4} title="Mitre Square" side="d" scale={0.85} />
        <Tag {...xy(pr.p(1180, 2650))} a={ramp(T, A('apron', 0, 'own'), 0.6)} text="City of London Police" color={AMBER} />
        <Tag {...xy(pr.p(2350, 2450))} a={ramp(T, A('apron', 0, 'two'), 0.6)} text="Metropolitan Police" color="#9cc0ff" />
        <Tag {...xy(pr.p(1830, 2930))} a={ramp(T, A('apron', 0, 'city'), 0.6)} text="City boundary" size={42} dark={false} />
      </>
    )));
    add(mapShot(t1, 'map_wc18', [[t1, cam(am, 2400)], [A('apron', 1, 'goulston'), cam(am, 2200)], [A('apron', 1, 'message') - 0.2, cam([gs[0] - 150, gs[1] + 120], 1700)]], (T, pr) => (
      <>
        <Route pts={bnd.map((p) => pr.p(...G18('map_wc18', p)))} u={1} color={AMBER} width={14} />
        <Pin {...pxy(pr.p(...ed))} a={1} num={4} title="Mitre Square" side="d" scale={0.8} />
        <Route pts={[pr.p(...ed), pr.p(...gs)]} u={ramp(T, t1 + 0.6, 2)} dash width={10} />
        <Pin {...pxy(pr.p(...gs))} a={ramp(T, A('apron', 1, 'goulston'), 0.5)} title="Goulston Street" sub="piece of apron found about 2:55 am" side="r" color="#2a4f9a" />
      </>
    )));
    const gr = arch('graffito');
    const tMsg = A('apron', 1, 'message');
    const wording = ['The Juwes are', 'the men that', 'Will not', 'be Blamed', 'for nothing'];
    const quote = (T: number, wipe = 0) => (
      <div style={{ position: 'absolute', left: 1180, top: 460, width: 1480, background: '#1d1916', padding: '80px 90px', boxShadow: '0 30px 80px rgba(0,0,0,0.6)', opacity: ease(ramp(T, tMsg, 0.6)) }}>
        <div style={{ fontFamily: SANS, fontSize: 44, letterSpacing: 8, color: AMBER, fontWeight: 700 }}>CHALKED ON THE WALL, AS COPIED BY POLICE</div>
        <div style={{ position: 'relative', marginTop: 40 }}>
          {wording.map((w, i) => <div key={i} style={{ fontFamily: "'Courier Prime', monospace", fontSize: 112, color: '#f2eee6', lineHeight: 1.2, opacity: 1 - ramp(wipe, i / 6, 0.3) }}>{w}</div>)}
        </div>
      </div>
    );
    add(diag(tMsg, (T) => (
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2b241d 0%, #110d0a 100%)' }}>
        {quote(T)}
        <Tag x={1920} y={1720} a={ramp(T, A('apron', 1, 'jews.'), 0.5)} text="Its exact meaning has never been agreed" size={48} />
        {gr ? <Credit text={'Wording: police copy, 1888'} /> : null}
      </AbsoluteFill>
    )));
    const war = arch('warren_ipn');
    const tW = A('apron', 2, 'sir');
    add(war
      ? docShot(tW - 0.3, 'warren_ipn', (a) => [[tW - 0.3, portraitCam(a, 1.6)], [A('apron', 2, 'half') - 0.3, portraitCam(a, 1.45)]], (T) => <Strap name="Sir Charles Warren" role="Commissioner, Metropolitan Police" a={ramp(T, tW + 0.3, 0.5)} x={1900} y={1500} />)
      : diag(tW - 0.3, (T) => <FactCard T={T} t0={tW - 0.3} kicker="COMMISSIONER, METROPOLITAN POLICE" title="Sir Charles Warren" rows={[{ t: A('apron', 2, 'feared'), text: 'Feared the words would spark attacks on Jewish people living nearby.' }]} />));
    const tH = A('apron', 2, 'half');
    add(diag(tH - 0.3, (T) => (
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2b241d 0%, #110d0a 100%)' }}>
        {quote(T + 10, ramp(T, A('apron', 2, 'wiped'), 1.6))}
        <Clock x={500} y={760} r={260} min={30} label="5:30 am" />
        <Tag x={1920} y={1720} a={ramp(T, A('apron', 2, 'before'), 0.5)} text="Wiped off before it could be photographed" color={AMBER} />
      </AbsoluteFill>
    )));
  }

  // ================================================================ the letters: the real documents
  {
    const d0 = L('dearboss', 0), d1 = L('dearboss', 1), d2 = L('dearboss', 2);
    const b1 = arch('dearboss1')!, b2 = arch('dearboss2')!;
    add(docShot(d0, 'dearboss1', (a) => [[d0, fitCam(a, 1.25)], [A('dearboss', 0, 'red'), fitCam(a, 1.12)], [A('dearboss', 0, 'dear') + 0.2, boxCam(LETTER.dear, 4)]], (T, pr) => (
      <>
        <SideNote a={ramp(T, d0 + 0.5, 0.5) * (1 - ramp(T, A('dearboss', 0, 'dear'), 0.3))} kicker="THE “DEAR BOSS” LETTER" lines={['Received by the Central News Agency', '27 September 1888']} />
        <Spotlight rects={[RR(pr, LETTER.date)]} a={ramp(T, A('dearboss', 0, 'three'), 0.6) * (1 - ramp(T, A('dearboss', 0, 'red'), 0.4))} />
        <Spotlight rects={[RR(pr, LETTER.dear)]} a={ramp(T, A('dearboss', 0, 'dear'), 0.5)} />
        <SideNote a={ramp(T, A('dearboss', 0, 'red'), 0.5) * (1 - ramp(T, A('dearboss', 0, 'dear'), 0.3))} kicker="" lines={['Written in red ink']} y={1250} />
      </>
    )));
    void b1;
    const kc = (m: number): Cam => { const c = boxCam(LETTER.keep, m); return { ...c, cy: c.cy + c.w * 0.12 }; };
    add(docShot(d1, 'dearboss1', () => [[d1, kc(1.5)], [A('dearboss', 1, 'signed') - 0.2, kc(1.38)]], (T, pr) => (
      <>
        <Spotlight rects={[RR(pr, LETTER.keep)]} a={ramp(T, d1 + 0.2, 0.5)} />
        <QuoteCard lines={['“I keep on hearing the police have caught me', 'but they wont fix me just yet.”']} a={ramp(T, d1 + 0.6, 0.6)} x={620} y={1330} w={2600} size={80} />
      </>
    ), 0.5));
    void b2;
    const tSig = A('dearboss', 1, 'signed'), tPc = A('dearboss', 2, 'postcard');
    add(docShot(tSig, 'dearboss2', (a) => [[tSig, boxCam(LETTER.jack, 3.2)], [tPc, boxCam(LETTER.jack, 2.6)]], (T, pr) => (
      <>
        <Spotlight rects={[RR(pr, LETTER.jack)]} a={ramp(T, tSig, 0.4)} dim={0.86} />
        <Tag x={1920} y={1720} a={ramp(T, A('dearboss', 1, 'jack'), 0.5)} text="The first known use of the name" size={52} />
      </>
    ), 0.5));
    const tHw = tPc;
    add(docShot(tHw, 'saucy2', (a) => [[tHw, fitCam(a, 1.2)], [E('dearboss', 2) + 0.8, boxCam(LETTER.double, 2.2)]], (T, pr) => (
      <>
        <SideNote a={ramp(T, tPc + 0.4, 0.5) * (1 - ramp(T, A('dearboss', 2, 'boasting'), 0.3))} kicker="THE “SAUCY JACKY” POSTCARD" lines={['Postmarked 1 October 1888']} />
        <Spotlight rects={[RR(pr, LETTER.double)]} a={ramp(T, A('dearboss', 2, 'boasting'), 0.5)} />
        <QuoteCard lines={['“double event', 'this time”']} a={ramp(T, A('dearboss', 2, 'boasting') + 0.3, 0.5)} x={2920} y={760} w={860} size={96} />
      </>
    )));
  }

  // ================================================================ posters and hoaxes
  {
    const p0 = L('posters', 0), p1 = L('posters', 1);
    const wanted = arch('wanted');
    add(wanted
      ? docShot(p0, 'wanted', (a) => [[p0, fitCam(a, 1.15)], [p1, fitCam(a, 0.95)]], (T) => <Tag x={1920} y={1840} a={ramp(T, p0 + 0.6, 0.5)} text="Police poster with copies of the letter and postcard, October 1888" size={46} />)
      : docShot(p0, 'dearboss2', (a) => [[p0, fitCam(a, 1.25)], [p1, fitCam(a, 1.12)]], (T, pr) => (
        <>
          <Spotlight rects={[RR(pr, LETTER.jack)]} a={ramp(T, p0, 0.6)} dim={0.86} />
          <SideNote a={ramp(T, p0 + 0.6, 0.5)} kicker="OCTOBER 1888" lines={['Copied onto police posters', 'and into the newspapers']} />
        </>
      )));
    add(diag(p1, (T) => {
      const n = Math.round(300 * ease(ramp(T, p1 + 0.2, 3)));
      const tSen = A('posters', 1, 'senior');
      return (
        <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2b241d 0%, #110d0a 100%)' }}>
          <svg width={3840} height={2160} style={{ position: 'absolute', opacity: 1 - 0.7 * ramp(T, tSen, 0.6) }}>
            {Array.from({ length: n }, (_, i) => {
              const x = 240 + (i % 25) * 136 + ((i * 37) % 23) - 11, y = 300 + Math.floor(i / 25) * 128 + ((i * 53) % 19) - 9;
              return <g key={i}><rect x={x} y={y} width={104} height={70} fill={i % 7 === 0 ? '#d8c39a' : CREAM} stroke="#6b5a49" strokeWidth={4} /><path d={`M${x},${y} L${x + 52},${y + 38} L${x + 104},${y}`} stroke="#6b5a49" strokeWidth={4} fill="none" /></g>;
            })}
          </svg>
          <Tag x={1920} y={200} a={ramp(T, A('posters', 1, 'hoaxes.'), 0.5) * (1 - ramp(T, tSen, 0.4))} text="Hundreds of letters. Almost all hoaxes." size={64} />
          <QuoteCard lines={['“…the creation of an enterprising', 'London journalist.”']} by="Sir Robert Anderson, head of CID in 1888, writing in 1910" a={ramp(T, A('posters', 1, 'journalist'), 0.6)} x={640} y={640} w={2560} size={110} />
        </AbsoluteFill>
      );
    }));
  }

  // ================================================================ Lusk and the From Hell letter
  {
    const l0 = L('lusk', 0), l1 = L('lusk', 1), l2 = L('lusk', 2);
    add(diag(l0, (T) => <Parcel T={T} t0={l0} date="A small parcel, 16 October 1888" tDate={A('lusk', 0, 'box.')} />));
    const lusk = arch('lusk'), vig = arch('vigilance');
    add(lusk
      ? docShot(l1, 'lusk', (a) => [[l1, portraitCam(a, 1.5)], [l2, portraitCam(a, 1.35)]], (T) => <Strap name="George Lusk" role="Chairman, Whitechapel Vigilance Committee" a={ramp(T, l1 + 0.4, 0.5)} x={1900} y={1500} />)
      : diag(l1, (T) => <FactCard T={T} t0={l1} kicker="LOCAL BUILDER" title="George Lusk" rows={[{ t: A('lusk', 1, 'chaired'), text: 'Chairman of the Whitechapel Vigilance Committee' }, { t: A('lusk', 1, 'volunteers'), text: 'Local men who paid volunteers to patrol the streets' }]} />));
    if (lusk && vig) add(docShot(A('lusk', 1, 'group'), 'vigilance', (a) => [[A('lusk', 1, 'group'), fitCam(a, 1.1)], [l2, fitCam(a, 0.95)]], (T) => <Tag x={1920} y={1860} a={ramp(T, A('lusk', 1, 'group') + 0.4, 0.5)} text="The Whitechapel Vigilance Committee, 1888" size={48} />));
    const tFH = A('lusk', 2, 'from');
    const hc = (m: number): Cam => ({ cx: 312, cy: 252, w: 585 * m });
    add(docShot(l2, 'fromhell', () => [[l2, hc(2.2)], [E('lusk', 2) + 1, hc(1.9)]], (T, pr) => (
      <>
        <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(10,8,6,0) 0%, rgba(10,8,6,0) 40%, rgba(10,8,6,1) 46%)' }} />
        <SideNote a={ramp(T, l2 + 0.4, 0.5)} kicker="THE “FROM HELL” LETTER" lines={['Sent to George Lusk, 16 October 1888.', 'The original is lost; this is a police photograph of it.']} x={600} y={1250} w={2640} center />
        <Spotlight rects={[RR(pr, LETTER.fromHell), RR(pr, LETTER.mrLusk)]} a={ramp(T, tFH, 0.5)} dim={0.5} />
      </>
    )));
  }

  // ================================================================ the hunt
  {
    const p0 = L('police', 0), p1 = L('police', 1);
    const ab = arch('abberline');
    const tAb = A('police', 0, 'inspector');
    add(ab
      ? docShot(p0, 'abberline', (a) => [[tAb, portraitCam(a, 1.5)], [p1, portraitCam(a, 1.35)]], (T) => <Strap name="Inspector Frederick Abberline" role="Scotland Yard. Served in Whitechapel for years" a={ramp(T, tAb + 0.4, 0.5)} x={1900} y={1500} />)
      : diag(p0, (T) => <FactCard T={T} t0={p0 + 3.4} kicker="SCOTLAND YARD" title="Inspector Frederick Abberline" rows={[{ t: A('police', 0, 'served'), text: 'Had served in Whitechapel for years' }, { t: A('police', 0, 'lead'), text: 'Led the detectives on the ground' }]} />));
    const notice = arch('policenotice'), tTwo = A('police', 1, 'two');
    if (notice) add(docShot(p1, 'policenotice', (a) => [[p1, fitCam(a, 1.2)], [tTwo, fitCam(a, 1.08)]], (T) => (
      <SideNote a={ramp(T, p1 + 0.5, 0.5)} kicker="POLICE NOTICE TO THE OCCUPIER, 1888" lines={['Handed out door to door', 'across Whitechapel, asking', 'for information']} />
    )));
    add(diag(notice ? tTwo - 0.4 : p1, (T) => <Inquiry T={T} t1={tTwo} t2={A('police', 1, 'three')} t3={A('police', 1, 'eighty')} />));
    const h0 = L('hounds', 0);
    const hd = arch('hounds');
    add(hd
      ? docShot(h0, 'hounds', (a) => [[h0, fitCam(a, 1.1)], [E('hounds', 0) + 0.6, fitCam(a, 0.9)]], (T) => (
        <>
          <Strap name="Barnaby and Burgho" role="Bloodhounds tested in Regent's Park, October 1888" a={ramp(T, A('hounds', 0, 'barnaby'), 0.5)} x={170} y={1500} />
          <Tag x={1920} y={250} a={ramp(T, A('hounds', 0, 'never'), 0.5)} text="Never used on the case" color={AMBER} />
        </>
      ))
      : diag(h0, (T) => <FactCard T={T} t0={h0} kicker="REGENT'S PARK, OCTOBER 1888" title="Barnaby and Burgho" rows={[{ t: A('hounds', 0, 'frost,'), text: 'In the frost, the bloodhounds tracked a man for nearly a mile.' }, { t: A('hounds', 0, 'never'), text: 'They were never used on the case.' }]} />));
    const t0 = L('tools', 0), t1 = L('tools', 1);
    const blind = arch('punch_blind');
    if (blind) add(docShot(t0, 'punch_blind', (a) => [[t0, fitCam(a, 1.1)], [t1, fitCam(a, 1)]], (T) => <Tag x={1920} y={1880} a={ramp(T, t0 + 0.4, 0.5)} text="Punch, 22 September 1888: the police as blind man's buff" size={46} />));
    else add(diag(t0, (T) => <FactCard T={T} t0={t0} kicker="THE REAL PROBLEM" title="Almost nothing to work with" rows={[]} />));
    add(diag(t1, (T) => (
      <Tools T={T} tAll={t1} marks={[
        { t: A('tools', 1, 'fingerprints'), year: 1901, label: 'Fingerprints', sub: 'Scotland Yard, 1901' },
        { t: A('tools', 1, 'blood'), year: 1901.5, label: 'Blood groups', sub: 'discovered 1901' },
        { t: A('tools', 1, 'crime'), year: 1935, label: 'Police crime lab', sub: 'London, 1935' },
        { t: A('tools', 1, 'dna'), year: 1984, label: 'DNA profiling', sub: '1984' },
      ]} />
    )));
    const w0 = L('witnesses', 0), w1 = L('witnesses', 1);
    const tLong = A('witnesses', 0, 'hanbury'), tMen = A('witnesses', 0, 'men');
    add(diag(w0, (T) => (
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #2b241d 0%, #110d0a 100%)' }}>
        <Statement T={T} a={ramp(T, tLong - 0.3, 0.6)} x={250} who="Elizabeth Long" where="Hanbury Street" when="about 5:30 am, 8 September" lines={['over forty', 'a deerstalker hat']} tLines={[A('witnesses', 0, 'forty,'), A('witnesses', 0, 'deerstalker')]} />
        <Statement T={T} a={ramp(T, tMen - 0.3, 0.6)} x={2030} who="Joseph Lawende" where="near Mitre Square" when="about 1:35 am, 30 September" photo={arch('lawende')?.src} lines={['about thirty', 'a peaked cap', 'looked like a sailor']} tLines={[A('witnesses', 0, 'thirty,'), A('witnesses', 0, 'peaked'), A('witnesses', 0, 'sailor.')]} />
      </AbsoluteFill>
    )));
    add(pixel(w1, (f, s) => alley(f, s, { shadow: 1, fog: 1 }), (l) => ({ z: 1.15 - l * 0.02, x: 240, y: 140 })));
  }

  // ================================================================ the suspects
  {
    const s0 = L('suspects', 0), s1 = L('suspects', 1);
    add(diag(s0, (T) => <FactCard T={T} t0={s0 + 3.4} kicker="SO WHO WAS HE?" title="More than 100 people accused" rows={[]} />));
    const mac = arch('macnaghten'), memo = arch('macnaghten_memo');
    const tMemo = A('suspects', 1, 'memo');
    if (mac) add(docShot(s1, 'macnaghten', (a) => [[s1, portraitCam(a, 1.5)], [tMemo, portraitCam(a, 1.4)]], (T) => <Strap name="Sir Melville Macnaghten" role="Scotland Yard" a={ramp(T, s1 + 0.6, 0.5)} x={1900} y={1500} />));
    if (memo) add(docShot(mac ? tMemo : s1, 'macnaghten_memo', (a) => [[mac ? tMemo : s1, fitCam(a, 1.15)], [E('suspects', 1) + 0.8, fitCam(a, 1.0)]], (T) => <Tag x={1920} y={1880} a={ramp(T, tMemo + 0.3, 0.5)} text="The Macnaghten memorandum, 1894" size={50} />));
    if (!mac && !memo) add(diag(s1, (T) => <FactCard T={T} t0={s1} kicker="1894" title="The Macnaghten memorandum" rows={[{ t: A('suspects', 1, 'private'), text: 'A private memo naming three men the police had considered' }]} />));
    const memoA = arch('macnaghten_memo');
    const memoCrop = (y: number, h: number) => (memoA ? { src: memoA.src, iw: memoA.w, ih: memoA.h, x: 0, y, w: memoA.w, h, label: 'Macnaghten memo, 1894' } : undefined);
    const file = (t0: number, set: string, p: Omit<React.ComponentProps<typeof SuspectFile>, 'T' | 't0'>) => add(diag(t0, (T) => <SuspectFile T={T} t0={t0} {...p} />));
    const d0 = L('druitt', 0);
    file(d0, 'druitt', { name: 'Montague Druitt', role: 'Barrister and teacher', photo: arch('druitt')?.src, docCrop: arch('druitt') ? undefined : memoCrop(148, 182), fors: ['Found drowned in the Thames, end of 1888', 'Macnaghten wrote that his own family suspected him'], againsts: ['Macnaghten got basic facts about him wrong', 'Nothing places him in Whitechapel'], tFor: A('druitt', 0, 'body'), tAgainst: A('druitt', 0, 'but'), verdict: 'UNPROVEN', tVerdict: A('druitt', 0, 'whitechapel.') });
    const o0 = L('ostrog', 0);
    file(o0, 'ostrog', { name: 'Michael Ostrog', role: 'Russian-born thief and con man', photo: arch('ostrog')?.src, docCrop: arch('ostrog') ? undefined : memoCrop(484, 128), fors: ['Named in the Macnaghten memo'], againsts: ['Most likely in a French prison at the time'], tFor: o0 + 0.8, tAgainst: A('ostrog', 0, 'researchers'), verdict: 'UNLIKELY', tVerdict: A('ostrog', 0, 'prison') });
    const k0 = L('kosminski', 0), k1 = L('kosminski', 1);
    file(k0, 'kosminski', { name: 'Aaron Kosminski', role: 'Polish-born hairdresser', noPhoto: 'No confirmed photograph exists', fors: ['Lived in Whitechapel', 'Sent to an asylum in 1891', 'Two senior officers later wrote that a witness had identified him'], againsts: ['The witness refused to testify', 'No official record of the identification has ever been found'], tFor: A('kosminski', 0, 'lived'), tAgainst: A('kosminski', 1, 'refused'), verdict: 'UNPROVEN', tVerdict: A('kosminski', 1, 'found.') });
    void k1;
    const x0 = L('others', 0), x1 = L('others', 1), x2 = L('others', 2), tMay = A('others', 1, 'diary');
    file(x0, 'tumblety', { name: 'Francis Tumblety', role: 'American quack doctor', photo: arch('tumblety')?.src, fors: ['In London in 1888', 'Arrested in November 1888, on a different charge'], againsts: ['Fled back to America', 'No evidence ties him to the murders'], tFor: A('others', 0, 'arrested'), tAgainst: A('others', 0, 'fled'), verdict: 'UNPROVEN', tVerdict: E('others', 0) - 0.6 });
    file(x1, 'sickert', { name: 'Walter Sickert', role: 'Painter', photo: arch('sickert')?.src, fors: ['Accused by later writers'], againsts: ['Letters suggest he was in France for most of the murders'], tFor: A('others', 1, 'accused,'), tAgainst: A('others', 1, 'letters'), verdict: 'UNLIKELY', tVerdict: A('others', 1, 'murders.') });
    file(tMay - 0.3, 'maybrick', { name: 'James Maybrick', role: 'Cotton merchant', photo: arch('maybrick')?.src, fors: ['A "diary" said to be his turned up in 1992'], againsts: ['Most historians think the diary is a fake'], tFor: A('others', 1, '1992.'), tAgainst: A('others', 1, 'historians'), verdict: 'LIKELY FAKE', tVerdict: A('others', 1, 'fake.') });
    add(diag(x2, (T) => <FactCard T={T} t0={x2} kicker="THE VERDICT" title="Not one can be tied to the crimes by solid evidence" rows={[]} />));
  }

  // ================================================================ the DNA claim
  {
    const s0 = L('shawl', 0), s1 = L('shawl', 1);
    add(diag(s0, (T) => <FactCard T={T} t0={s0 + 3.2} kicker="2019" title="“Solved”?" rows={[{ t: A('shawl', 0, 'scientists'), text: 'Two scientists said a DNA test had finally identified the killer.' }]} />));
    add(diag(s1, (T) => <FactCard T={T} t0={s1} kicker="THE EVIDENCE" title="A shawl" rows={[
      { t: A('shawl', 1, 'said'), text: 'Said to have been found next to Catherine Eddowes in Mitre Square' },
      { t: A('shawl', 1, 'author,'), text: 'Bought at auction in 2007 by the author Russell Edwards' },
    ]} />));
    const m0 = L('mtdna', 0), m1 = L('mtdna', 1);
    add(diag(m0, (T) => (
      <>
        <MtDNA T={T} tTree={A('mtdna', 0, 'mitochondrial')} tLine={A('mtdna', 0, 'mother')} tLive={A('mtdna', 1, 'living')} tCmp1={A('mtdna', 1, 'eddowes,')} tCmp2={A('mtdna', 1, "kosminski's")} tMatch={A('mtdna', 1, 'matched.')} />
        <Strap name="Jari Louhelainen and David Miller" role="took DNA from stains on the shawl" a={fade(T, m0 + 0.3, A('mtdna', 0, 'mitochondrial') + 0.3, 0.5)} x={170} y={1600} />
      </>
    )));
    void m1;
    const q = (i: number) => L('problems', i);
    add(diag(q(0), (T) => <Problems T={T} t0={q(0)} ts={[A('problems', 1, 'first,'), A('problems', 2, 'second,'), A('problems', 3, 'third,')]} tOpen={A('problems', 4, 'open.')} />));
  }

  // ================================================================ the legacy
  {
    const g0 = L('legacy', 0), g1 = L('legacy', 1), g2 = L('legacy', 2);
    add(diag(g0, (T) => <TenWeeks T={T} ts={[g0 - 5, g0 - 5, g0 - 5, g0 - 5, g0 - 5]} tBr={0} title={false} />));
    const posters = arch('punch_posters');
    add(posters
      ? docShot(g1, 'punch_posters', (a) => [[g1, fitCam(a, 1.1)], [g2, fitCam(a, 0.95)]], (T) => <Tag x={1920} y={1880} a={ramp(T, A('legacy', 1, 'fear'), 0.5)} text="Punch, 1888: lurid posters and the press" size={46} />)
      : diag(g1, (T) => <FactCard T={T} t0={g1} kicker="THE PRESS" title="Fear sells" rows={[{ t: A('legacy', 1, 'record'), text: 'Cheap newspapers sold record numbers of copies on Ripper stories.' }]} />));
    const lk: MapKey = 'site_lodging';
    const fd = G18(lk, W18.flowerDean);
    // the dwellings printed on the 1890s map along Flower and Dean Street
    const nath = G18(lk, [2280, 1805]), roth = G18(lk, [2280, 1900]), lol = G18(lk, [2300, 2010]);
    add(mapShot(g2, lk, [[g2, cam(fd, 2600)], [A('legacy', 2, 'cleared') - 0.3, cam(fd, 2600)], [E('legacy', 2) + 0.8, cam(mid(nath, roth), 1600)]], (T, pr) => (
      <>
        <Tag x={1920} y={260} a={ramp(T, g2 + 0.3, 0.5)} text="Flower and Dean Street: model dwellings replaced lodging houses in the 1880s and 1890s" size={46} />
        <Pin {...pxy(pr.p(...nath))} a={ramp(T, A('legacy', 2, 'cleared'), 0.5)} title="Nathaniel Dwellings" side="u" color="#2a4f9a" scale={0.8} />
        <Pin {...pxy(pr.p(...roth))} a={ramp(T, A('legacy', 2, 'rebuilt.'), 0.5)} title="Charlotte de Rothschild Dwellings" side="r" color="#2a4f9a" scale={0.8} />
        <Pin {...pxy(pr.p(...lol))} a={ramp(T, A('legacy', 2, 'rebuilt.') + 0.5, 0.5)} title="Lolesworth Buildings" side="d" color="#2a4f9a" scale={0.8} />
      </>
    )));
  }

  // ================================================================ takeaway and end
  {
    const t0 = L('takeaway', 0), t1 = L('takeaway', 1);
    add(pixel(t0, (f, s) => alley(f, s, { shadow: 1 - Math.min(1, s / 3), fog: 1 }), () => ({ z: 1.1, x: 240, y: 140 })));
    const ws: [string, number][] = [['mary', 0], ['annie.', 0], ['elizabeth.', 0], ['catherine.', 0], ['mary', 1]];
    add(diag(t1, (T) => <Names T={T} ts={ws.map(([w, n]) => A('takeaway', 1, w, n, 0.2))} />));
  }
  const endT = S[S.length - 1].start;
  add(pixel(endT, (f, s) => whitechapel(f, s, 120 + s * 6, {}), () => ({ z: 1, x: 240, y: 135 })));

  for (let k = 1; k < shots.length; k++) if (shots[k].t0 < shots[k - 1].t0) throw new Error(`shot ${k} out of order: ${shots[k].t0} < ${shots[k - 1].t0}`);
  let n = 0;
  const chapters = S.filter((s) => s.chapter && s.chapter !== 'Intro').map((s) => ({ t0: s.start, title: s.chapter as string, n: ++n }));
  return { shots, chapters, endT };
})();

// a short caption panel beside a document
function SideNote({ a, kicker, lines, x = 2760, y = 700, w, center }: { a: number; kicker: string; lines: string[]; x?: number; y?: number; w?: number; center?: boolean }) {
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w ?? 3840 - x - 140, textAlign: center ? 'center' : 'left', opacity: ease(a), transform: `translateY(${(1 - ease(a)) * 24}px)`, color: CREAM }}>
      {kicker ? <div style={{ fontFamily: SANS, fontSize: 40, letterSpacing: 8, fontWeight: 700, color: AMBER, marginBottom: 24 }}>{kicker}</div> : null}
      {lines.map((l, i) => <div key={i} style={{ fontFamily: SERIF, fontSize: 72, lineHeight: 1.18, marginTop: i ? 14 : 0 }}>{l}</div>)}
    </div>
  );
}
// helpers to spread screen points into props
export function xy(p: [number, number]) { return { x: p[0], y: p[1] }; }
export function pxy(p: [number, number]) { return { x: p[0], y: p[1] }; }

export const LayersD: React.FC<{ t: number; portrait?: boolean }> = ({ t, portrait }) => {
  const ch = planD.chapters.filter((c) => t >= c.t0 && t < c.t0 + 3.6).pop();
  return (
    <>
      <DocShots t={t} shots={planD.shots} />
      {ch && !portrait ? <ChapterCard t={t - ch.t0} n={ch.n} title={ch.title} /> : null}
      {t < planD.endT ? <DocCaption t={t} chunks={chunksD} portrait={portrait} /> : null}
      {t >= planD.endT ? <EndCard t={t - planD.endT} line1="Explained in Pixels" line2="The whole world in pixel art" portrait={portrait} /> : null}
    </>
  );
};

const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none' };
export const RipperDoc: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <LayersD t={frame / fps} />
      <Audio src={staticFile('ripper-long-mix.wav')} />
    </AbsoluteFill>
  );
};
// contact sheet: frame k shows 70% into shot k
export const RipperDocSheet: React.FC<{ u?: number }> = ({ u = 0.7 }) => {
  const k = useCurrentFrame();
  const sh = planD.shots;
  const t0 = sh[k].t0, t1 = k + 1 < sh.length ? sh[k + 1].t0 : DURATION_D;
  return <AbsoluteFill style={STYLE}><LayersD t={t0 + (t1 - t0) * u} /></AbsoluteFill>;
};
void Img; void Head; void INK;

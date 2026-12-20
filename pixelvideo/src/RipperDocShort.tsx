// The vertical Short: the double event on the real 1890s map, framed 9:16, then a pointer to the full documentary.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper-long-short.json';
import { DShot, DocCaption, DocShots, Pin, Route, Tag, Word, AMBER, CREAM, RED, SANS, SERIF, ease, ramp, Cam } from './doc/engine';
import { Clock, NightLog } from './doc/diagrams';
import { MapKey } from './doc/geo';
import { EndCard } from './Overlay';
import { G18, cam, mapShot, mid, pxy, site, xy } from './RipperDoc';
import { W18 } from './doc/geo';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');
const ln = (i: number) => data.scenes[0].lines[i];
const L = (i: number, lead = 0.1) => ln(i).start - lead;
const E = (i: number) => ln(i).end;
const A = (i: number, word: string, nth = 0, lead = 0.15) => {
  let k = 0;
  for (const w of words) {
    if (w.s < ln(i).start - 0.05 || w.s > ln(i).end + 0.05) continue;
    if (clean(w.t) === clean(word) && k++ === nth) return w.s - lead;
  }
  throw new Error(`short: "${word}" not in line ${i}`);
};
export const SHORT_END_D = data.scenes[data.scenes.length - 1].start;
export const SHORT_DURATION_D = data.duration;

// a title band across the top of the vertical frame
const Band: React.FC<{ a: number; kicker: string; title: string }> = ({ a, kicker, title }) => (
  <div style={{ position: 'absolute', left: 0, right: 0, top: 0, paddingTop: 300, paddingBottom: 70, background: 'linear-gradient(180deg, rgba(14,11,8,0.96) 70%, rgba(14,11,8,0))', textAlign: 'center', color: CREAM, opacity: ease(a) }}>
    <div style={{ fontFamily: SANS, fontSize: 56, letterSpacing: 14, fontWeight: 700, color: AMBER }}>{kicker}</div>
    <div style={{ fontFamily: SERIF, fontSize: 130, fontWeight: 500, lineHeight: 1.05, marginTop: 20, padding: '0 100px' }}>{title}</div>
  </div>
);

const plan = (() => {
  const shots: DShot[] = [];
  const wc = (p: 'stride' | 'eddowes') => site('map_wc18', p);
  const st = wc('stride'), ed = wc('eddowes'), bg = G18('map_wc18', W18.bishopsgate);
  const log = (T: number) => (
    <NightLog T={T} x={140} w={1880} y={300} rows={[
      { t: A(1, 'found'), time: '1:00', text: "Stride found in Dutfield's Yard" },
      { t: A(2, 'let'), time: '~1:00', text: 'Eddowes let out of Bishopsgate police station' },
      { t: A(3, 'empty.'), time: '1:30', text: 'PC Watkins: Mitre Square empty' },
      { t: A(4, 'woman'), time: '1:35', text: 'A woman and a man seen' },
      { t: A(5, 'found'), time: '1:44', text: 'Watkins finds Eddowes', hot: true },
    ]} />
  );
  const c = 0, t1 = L(1), t2 = L(2), t3 = L(3), t4 = L(4), t5 = L(5);
  shots.push(mapShot(c, 'map_wc18', [[c, cam([mid(st, ed)[0], 2176], 5200)], [t1, cam([mid(st, ed)[0], 2176], 4900)]], (T, pr) => (
    <>
      <Pin {...pxy(pr.p(...st))} a={ramp(T, 0.8, 0.5)} num={3} title="Berner Street" side="l" scale={1.2} />
      <Pin {...pxy(pr.p(...ed))} a={ramp(T, 1.3, 0.5)} num={4} title="Mitre Square" side="r" scale={1.2} />
      <Band a={ramp(T, 0, 0.6)} kicker="30 SEPTEMBER 1888" title="How the killer slipped away" />
    </>
  ), 0));
  const bs = site('site_berner', 'stride');
  shots.push(mapShot(t1, 'site_berner', [[t1, cam(bs, 2400)], [t2, cam(bs, 1900)]], (T, pr) => {
    const [x, y] = pr.p(...bs);
    const w = ramp(T, A(1, 'whistles'), 3);
    return (
      <>
        {w > 0 ? [0, 1, 2].map((i) => { const q = (w * 3 + i / 3) % 1; return <svg key={i} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }} width={1} height={1}><circle cx={x} cy={y} r={120 + q * 900} fill="none" stroke={RED} strokeWidth={9} opacity={(1 - q) * 0.6} /></svg>; }) : null}
        <Pin x={x} y={y} a={ramp(T, A(1, "dutfield's"), 0.6)} num={3} title="Dutfield's Yard" sub="1:00 am" side="u" scale={1.2} />
        {log(T)}
      </>
    );
  }));
  shots.push(mapShot(t2, 'map_wc18', [[t2, cam([mid(st, bg)[0], 2176], 5600)], [t3, cam([mid(st, bg)[0], 2176], 5400)]], (T, pr) => (
    <>
      <Pin {...pxy(pr.p(...st))} a={1} num={3} title="Berner Street" side="l" scale={1.1} />
      <Route pts={[pr.p(...st), pr.p(...bg)]} u={ramp(T, t2 + 0.5, 2.2)} dash width={13} />
      <Pin {...pxy(pr.p(...bg))} a={ramp(T, A(2, 'bishopsgate'), 0.5)} title="Bishopsgate police station" side="r" color="#2a4f9a" scale={1.1} />
      <Tag {...xy(pr.p(...mid(st, bg)))} a={ramp(T, t2 + 2, 0.5)} text="about ¾ mile" size={66} />
      {log(T)}
    </>
  )));
  const k: MapKey = 'site_mitre';
  const sq = site(k, 'eddowes');
  const P = (x: number, y: number): [number, number] => [x, y];
  const watkins = [P(820, 1420), P(1010, 1330), P(1060, 1250), P(1150, 1120), P(1180, 1150), P(1110, 1185), P(1060, 1250), P(1010, 1330), P(820, 1420)];
  const mitreIn = [P(1010, 1330), P(1060, 1250), P(1110, 1185)];
  const church = [P(1270, 950), P(1520, 880)];
  const exits = [[P(1100, 1190), P(860, 1410)], [P(1200, 1040), P(1560, 870)], [P(1080, 1080), P(900, 880)]] as [number, number][][];
  const sqCam: Cam = cam([1200, 1080], 2000);
  shots.push(mapShot(t3, k, [[t3, cam([1150, 1150], 2600)], [t4, sqCam], [t5, sqCam], [E(5) + 0.5, cam([1170, 1120], 1800)]], (T, pr) => {
    const pp = (p: [number, number]) => pr.p(...p);
    const now = T < t4 ? 30 : T < t5 ? 35 : 44;
    return (
      <>
        <Route pts={watkins.map(pp)} u={T < t4 ? ramp(T, t3 + 0.8, 4) : 0} color="#2a4f9a" width={14} arrow />
        <Tag {...xy(pp(P(1150, 1110)))} a={ramp(T, A(3, 'empty.'), 0.4) * (1 - ramp(T, t4, 0.4))} text="EMPTY" size={70} />
        <Route pts={church.map(pp)} u={ramp(T, A(4, 'passage'), 1)} color={AMBER} width={22} />
        <Pin {...pxy(pp(church[1]))} a={ramp(T, A(4, 'woman'), 0.5) * (1 - ramp(T, t5, 0.4))} title="A woman and a man" sub="Church Passage, 1:35" side="u" color={AMBER} scale={1.1} />
        <Route pts={mitreIn.map(pp)} u={T >= t5 ? ramp(T, t5 + 0.3, 1.5) : 0} color="#2a4f9a" width={14} arrow />
        <Pin {...pxy(pp(sq))} a={ramp(T, A(5, 'found'), 0.5)} num={4} title="Eddowes found, 1:44 am" side="d" scale={1.1} />
        {exits.map((e, i) => <Route key={i} pts={e.map(pp)} u={ramp(T, A(5, 'walked'), 1)} color={RED} width={12} dash arrow />)}
        <Clock x={1080} y={700} r={260} min={now} label={`1:${now}`} a={1} />
        <Tag x={1080} y={2500} a={ramp(T, A(5, 'fourteen'), 0.5)} text="About 14 minutes" color={AMBER} size={96} />
      </>
    );
  }, 0.6));
  return shots;
})();

export const RipperDocShort: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <DocShots t={Math.min(t, SHORT_END_D - 0.001)} shots={plan} />
      {t < SHORT_END_D ? <DocCaption t={t} chunks={chunks} portrait /> : null}
      {t >= SHORT_END_D ? <EndCard t={t - SHORT_END_D} line1="Full documentary on the channel" line2="Jack the Ripper: the Whitechapel murders" portrait /> : null}
      <Audio src={staticFile('ripper-long-short.wav')} />
    </AbsoluteFill>
  );
};

// Thumbnail: the five sites on the real 1890s map, the real signature, and the question the film answers.
import { Img } from 'remotion';
import { Plate as PlateT } from './doc/engine';
import { FIVE, mapSize } from './doc/geo';
export const ThumbDoc: React.FC = () => {
  const { w, h } = mapSize('map_wc18');
  const pts = FIVE.map((p) => site('map_wc18', p));
  // the five sites span about 3,240 map pixels east to west; fit them into the left two thirds
  return (
    <AbsoluteFill style={{ background: '#0e0b08' }}>
      <PlateT src="doc/map_wc18.jpg" iw={w} ih={h} cam={{ cx: 3944, cy: 2116, w: 5632 }} tone="sepia(0.35) contrast(1.15) brightness(0.92)">
        {(pr) => pts.map((p, i) => {
          const [x, y] = pr.p(...p);
          return (
            <div key={i} style={{ position: 'absolute', left: x - 75, top: y - 75, width: 150, height: 150, borderRadius: 75, background: RED, border: '12px solid #fff6e0', boxSizing: 'border-box', boxShadow: '0 10px 30px rgba(0,0,0,0.6)', color: '#fff6e0', fontFamily: SANS, fontWeight: 800, fontSize: 80, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{i + 1}</div>
          );
        })}
      </PlateT>
      <AbsoluteFill style={{ background: 'linear-gradient(90deg, rgba(14,11,8,0.1) 0%, rgba(14,11,8,0) 61%, rgba(14,11,8,0.97) 71%)' }} />
      <div style={{ position: 'absolute', left: 2730, top: 170, width: 1060, color: '#fff6e0' }}>
        <div style={{ fontFamily: SANS, fontSize: 64, fontWeight: 800, letterSpacing: 12, color: AMBER }}>WHITECHAPEL, 1888</div>
        <div style={{ fontFamily: SERIF, fontSize: 250, fontWeight: 600, lineHeight: 0.88, marginTop: 30 }}>Jack the Ripper</div>
        <div style={{ display: 'inline-block', marginTop: 60, background: RED, fontFamily: SANS, fontWeight: 800, fontSize: 104, lineHeight: 1.05, padding: '28px 46px' }}>Why was he<br />never caught?</div>
      </div>
      <div style={{ position: 'absolute', left: 2730, top: 1640, width: 1000, height: 300, overflow: 'hidden', boxShadow: '0 20px 60px rgba(0,0,0,0.7)', border: '8px solid #fff6e0' }}>
        <Img src={staticFile('doc/arch/dearboss2.jpg')} style={{ position: 'absolute', width: 708 * 3.4, left: -338 * 3.4, top: -308 * 3.4, maxWidth: 'none' }} />
      </div>
    </AbsoluteFill>
  );
};

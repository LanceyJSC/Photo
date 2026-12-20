// D-Day, section 2 (dday.json 129.9-298.6 s): the plan, the deception (Fortitude), the build-up, the weather
// (Stagg) and Eisenhower's note. Pixel maps from coastline data, archive photographs, explainer pieces.
// Sources checked: Operation Fortitude (FUSAG under Patton, whom the Germans held in high regard; dummy landing craft
// of wood and canvas, "Bigbobs", visited by Patton with a photographer); James Stagg; Eisenhower's "in case of
// failure" note (Eisenhower Library), dated "July 5" in error.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import BEACHES from './dd/beaches.json';
import { Heading, NoteT, Notes, Caption } from './Overlay';
import { Strap, DocShots, DShot, Cam } from './doc/engine';
import { PixLabel, PixArrow, geoKeys } from './doc/geomap';
import { degCam } from './dd/map';
import { chunks, at, PX, AMB, CRM, RED, SALMON, ramp, win, MapView, Dash, List, Calendar, Flow, Counter, Stamp, Chute, Ph, cover, hasPhoto } from './dd/doc';

export const S2_T0 = 129.9, S2_T1 = 298.6;

const T = {
  fifty: at('fifty', 131), five: at('five', 133), west: at('west', 136), utah: at('utah', 137), omaha: at('omaha', 138), gold: at('gold', 138.5),
  juno: at('juno', 139), sword: at('sword', 139.5), americans: at('americans', 141), british: at('british', 144), canadians: at('canadians', 147),
  night: at('night', 149), drop: at('drop', 152), guard: at('guard', 153), americans2: at('americans', 155), british2: at('british', 158),
  wrong: at('wrong', 163), invented: at('invented', 165), first: at('first', 168), patton: at('patton', 172.5), based: at('based', 177.5),
  opposite: at('opposite', 180), didnt: at('didnt', 181.5), radio: at('radio', 183.9), dummy: at('dummy', 185), wood: at('wood', 187),
  visited: at('visited', 190), spies: at('spies', 194), caught: at('caught', 198), turned: at('turned', 199), double: at('double', 199.5),
  best: at('best', 201), juan: at('juan', 203), five2: at('five', 206.5), handler: at('handler', 210),
  meanwhile: at('meanwhile', 212), million: at('million', 216), camps: at('camps', 222), end: at('end', 224), sealed: at('sealed', 226),
  landing: at('landing', 231), tide: at('tide', 233), low: at('low', 235), moon: at('moon', 238), few: at('few', 244), fifth: at('fifth', 247),
  stagg: at('stagg', 252), storm: at('storm', 255), general: at('general', 256), put: at('put', 259), ships: at('ships', 262),
  then: at('then', 266), gap: at('gap', 267.5), decided: at('decided', 270), weeks: at('weeks', 273.8),
  wrote: at('wrote', 277), our: at('our', 280.5), ended: at('ended', 287.6), mine: at('mine', 292), dated: at('dated', 293.8), july: at('july', 294.5), never: at('never', 296.5),
};

// ---------------------------------------------------------------- the plan: the five beaches and the airborne drops
const NM = degCam(49.37, -0.74, 1.42), NMW = degCam(49.34, -0.8, 1.75);
const ORDER: [keyof typeof BEACHES, string, number, string, number][] = [
  ['utah', 'UTAH', T.utah, 'US', T.americans], ['omaha', 'OMAHA', T.omaha, 'US', T.americans + 0.4],
  ['gold', 'GOLD', T.gold, 'UK', T.british], ['juno', 'JUNO', T.juno, 'CANADA', T.canadians], ['sword', 'SWORD', T.sword, 'UK', T.british + 0.4],
];
const NCOL: Record<string, string> = { US: '#8fb8ff', UK: '#ff8a70', CANADA: '#ffd36b' };
const Plan = (t: number) => {
  const cam = geoKeys([[S2_T0, NM], [T.night - 0.3, NM], [T.drop - 0.3, NMW]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const w0 = p(49.53, -1.2), w1 = p(49.53, -0.25);
        return (
          <>
            <Dash a={w0} b={w1} u={win(t, T.fifty - 0.1, T.utah - 0.4, 0.8)} color={AMB} />
            <PixLabel x={(w0[0] + w1[0]) / 2} y={w0[1]} a={win(t, T.fifty + 0.2, T.utah - 0.4)} text="ABOUT 50 MILES OF COAST" side="u" size={76} dot={false} gap={30} />
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
              {ORDER.map(([k, , t0, n, tn]) => {
                const a = ramp(t, t0 - 0.1, 0.25);
                const pts = (BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ');
                return a > 0 ? <polyline key={k} points={pts} fill="none" stroke={t > tn ? NCOL[n] : AMB} strokeWidth={PX * 4} strokeLinecap="square" opacity={a} /> : null;
              })}
            </svg>
            {ORDER.map(([k, name, t0, n, tn], i) => {
              const pts = BEACHES[k] as number[][];
              const [la, lo] = pts[Math.floor(pts.length / 2)];
              const [x, y] = p(la, lo);
              return <PixLabel key={k} x={x} y={y} a={win(t, t0 - 0.1, T.drop - 0.4, 0.25)} text={name} sub={t > tn ? n : undefined} color={t > tn ? NCOL[n] : CRM} side="u" size={70} gap={150 + (i % 2) * 120} />;
            })}
            {/* the airborne drops guard the two ends */}
            {[[49.41, -1.36], [49.38, -1.25], [49.36, -1.31]].map(([la, lo], i) => { const [x, y] = p(la, lo); return <Chute key={'u' + i} x={x} y={y} a={ramp(t, T.drop + i * 0.15, 0.4)} color="#8fb8ff" b={PX * 2.5} />; })}
            {[[49.23, -0.25], [49.2, -0.2]].map(([la, lo], i) => { const [x, y] = p(la, lo); return <Chute key={'b' + i} x={x} y={y} a={ramp(t, T.drop + 0.3 + i * 0.15, 0.4)} color="#ff8a70" b={PX * 2.5} />; })}
            <PixLabel x={p(49.33, -1.31)[0]} y={p(49.33, -1.31)[1]} a={ramp(t, T.americans2 - 0.1)} text="US 82ND & 101ST AIRBORNE" sub="BEHIND UTAH" side="d" size={66} gap={120} color="#8fb8ff" />
            <PixLabel x={p(49.19, -0.23)[0]} y={p(49.19, -0.23)[1]} a={ramp(t, T.british2 - 0.1)} text="BRITISH 6TH AIRBORNE" sub="EAST OF THE ORNE" side="d" size={66} gap={120} color="#ff8a70" />
            {ORDER.map(([k]) => (
              <svg key={'b' + k} width={3840} height={2160} style={{ position: 'absolute', inset: 0, opacity: ramp(t, T.drop - 0.4, 0.3) }}>
                <polyline points={(BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ')} fill="none" stroke={AMB} strokeWidth={PX * 3} strokeLinecap="square" />
              </svg>
            ))}
          </>
        );
      }}
    </MapView>
  );
};

// ---------------------------------------------------------------- Fortitude: the army that didn't exist
const CH = degCam(50.2, 0.2, 6.6);
const FUSAG: [number, number][] = [[51.95, 0.1], [51.9, 1.6], [51.05, 1.5], [50.85, 0.6], [50.95, -0.2], [51.5, -0.35]];
const Fortitude = (t: number) => {
  const cam = geoKeys([[160.4, degCam(50.3, -0.2, 7.2)], [T.invented, CH], [T.didnt + 1, degCam(50.8, 0.6, 6.0)]], t);
  return (
    <MapView cam={cam} o={{ occ: 1 }}>
      {(p) => {
        const k0 = p(51.25, 0.9), cal = p(50.97, 1.85), nor = p(49.35, -0.7);
        const poly = FUSAG.map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ');
        const fa = ramp(t, T.invented - 0.1, 0.5);
        return (
          <>
            <PixArrow x0={k0[0]} y0={k0[1]} x1={cal[0] - 30} y1={cal[1] + 20} u={ramp(t, T.wrong - 0.3, 0.8)} color={RED} w={PX * 6} />
            <PixLabel x={cal[0]} y={cal[1]} a={ramp(t, T.wrong)} text="WHERE HITLER EXPECTED IT" side="d" size={64} gap={120} color={SALMON} />
            <PixLabel x={nor[0]} y={nor[1]} a={win(t, T.wrong + 0.4, T.didnt + 0.2)} text="THE REAL TARGET" side="u" size={60} gap={130} />
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0, opacity: fa }}>
              <polygon points={poly} fill="rgba(255,179,71,0.22)" stroke={AMB} strokeWidth={PX * 3} strokeDasharray={`${PX * 6} ${PX * 4}`} />
            </svg>
            <PixLabel x={p(51.5, 0.7)[0]} y={p(51.5, 0.7)[1]} a={ramp(t, T.first - 0.1)} text="FIRST US ARMY GROUP" sub="'FUSAG'" side="u" size={76} dot={false} gap={0} />
            <PixLabel x={p(51.05, 0.4)[0]} y={p(51.05, 0.4)[1]} a={ramp(t, T.based)} text="SOUTH-EAST ENGLAND" sub="OPPOSITE CALAIS" side="d" size={60} dot={false} gap={0} />
            <Stamp x={p(51.4, 0.7)[0]} y={p(51.4, 0.7)[1] + 40} a={ramp(t, T.didnt + 0.25, 0.35)} text="FAKE" size={230} />
          </>
        );
      }}
    </MapView>
  );
};

const Patton = (t: number) => (
  <Ph n="patton" t={t} keys={[[T.patton - 0.2, cover('patton', 1, 0.45, 0.25)], [T.based, cover('patton', 1.15, 0.45, 0.2)]]} />
);
const Decoy = (t: number) => (
  <Ph n="decoy_lct" t={t} keys={[[T.radio - 0.2, cover('decoy_lct', 1)], [T.spies, cover('decoy_lct', 1.25, 0.5, 0.55)]]} />
);
const Spies = (t: number) => (
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #232733 0%, #0e1016 70%, #07080b 100%)' }}>
    <Flow t={t} y={700} items={[[T.spies - 0.1, 'GERMAN SPIES', 'SENT TO BRITAIN'], [T.caught - 0.1, 'CAUGHT', 'BY MI5'], [T.double - 0.2, 'DOUBLE AGENTS', 'FEEDING LIES BACK']]} />
  </AbsoluteFill>
);
const Garbo = (t: number) => (
  <Ph n="garbo" t={t} keys={[[T.best - 0.3, cover('garbo', 1, 0.5, 0.3)], [T.meanwhile, cover('garbo', 1.2, 0.5, 0.3)]]} />
);

// ---------------------------------------------------------------- the build-up
// the build-up in Britain: a photo if we have one, else the map of Britain behind the counter
const Troops = (t: number) => hasPhoto('training')
  ? <Ph n="training" t={t} keys={[[T.meanwhile - 0.3, cover('training', 1)], [T.end, cover('training', 1.2)]]} />
  : (
    <MapView cam={geoKeys([[T.meanwhile - 0.3, degCam(52.6, -1.2, 12)], [T.end, degCam(52.2, -1.0, 10.5)]], t)} o={{ occ: 0 }}>
      {(p) => <PixLabel x={p(52.6, -1.6)[0]} y={p(52.6, -1.6)[1]} a={ramp(t, T.meanwhile + 0.3)} text="BRITAIN" side="u" size={84} dot={false} gap={0} />}
    </MapView>
  );
const Sealed = (t: number) => <Ph n="para_brief" t={t} keys={[[T.end - 0.3, cover('para_brief', 1, 0.5, 0.4)], [T.landing, cover('para_brief', 1.15, 0.55, 0.4)]]} />;

// ---------------------------------------------------------------- the weather: the tide shot at low tide behind the checklist, the calendar
const TideLow = (t: number) => {
  const f = Math.min(80, Math.max(0, Math.round((t - T.landing) * 6)));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/tide/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: -320, top: 0, width: 4480, height: 2160, maxWidth: 'none', imageRendering: 'pixelated' }} />
      <AbsoluteFill style={{ background: 'rgba(4,6,12,0.25)' }} />
    </AbsoluteFill>
  );
};
const Cal = (t: number) => (
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #232733 0%, #0e1016 70%, #07080b 100%)' }}>
    <Calendar x={1920 - 590} y={330} a={ramp(t, T.few - 0.6, 0.3)} title="JUNE 1944" first={3} days={30} marks={{
      5: { a: ramp(t, T.fifth - 0.1, 0.3), color: t > T.put ? '#7a6a55' : AMB, cross: ramp(t, T.put + 0.2, 0.3) },
      6: { a: ramp(t, T.put + 0.4, 0.3), color: '#7fe07a' },
    }} />
    <PixLabel x={1920 - 620} y={745} a={win(t, T.fifth - 0.1, T.put)} text="FIRST CHANCE: 5 JUNE" side="l" size={64} dot={false} gap={0} color={AMB} />
  </AbsoluteFill>
);
const Stagg = (t: number) => <Ph n="stagg" t={t} keys={[[T.stagg - 0.3, { cx: 600, cy: 760, w: 1100 }], [T.general, { cx: 600, cy: 720, w: 900 }]]} />;
const Weather = (t: number) => (
  <Ph n="weather" t={t} keys={[[T.storm - 0.7, { cx: 640, cy: 424, w: 1280 }], [T.ships + 0.8, { cx: 800, cy: 360, w: 900 }]]}>
    {(p) => <PixLabel x={p(1080, 270)[0]} y={p(1080, 270)[1]} a={ramp(t, T.storm - 0.4)} text="STORM" sub="5 JUNE" side="l" size={72} gap={160} color={SALMON} />}
  </Ph>
);
const Ike = (t: number) => <Ph n="ike_paras" t={t} keys={[[T.decided - 0.2, { cx: 640, cy: 420, w: 1280 }], [T.wrote, { cx: 560, cy: 330, w: 900 }]]} />;
const Note = (t: number) => <Ph n="ike_note" t={t} keys={[[T.wrote - 0.3, cover('ike_note', 1, 0.5, 0.2)], [T.ended, cover('ike_note', 1.1, 0.5, 0.45)], [T.dated, cover('ike_note', 1.5, 0.5, 0.88)], [S2_T1, cover('ike_note', 1.6, 0.5, 0.92)]]} />;

const SHOTS: DShot[] = [
  { t0: 0, el: Plan },
  { t0: 160.45, fade: 0.5, el: Fortitude },
  { t0: T.patton - 0.2, fade: 0.35, el: Patton },
  { t0: T.based - 0.2, fade: 0.35, el: Fortitude },
  { t0: T.radio - 0.2, fade: 0.35, el: Decoy },
  { t0: T.spies - 0.4, fade: 0.35, el: Spies },
  { t0: T.best - 0.3, fade: 0.35, el: Garbo },
  { t0: T.meanwhile - 0.3, fade: 0.4, el: Troops },
  { t0: T.end - 0.3, fade: 0.35, el: Sealed },
  { t0: T.landing - 0.3, fade: 0.4, el: TideLow },
  { t0: T.few - 0.7, fade: 0.35, el: Cal },
  { t0: T.stagg - 0.3, fade: 0.35, el: Stagg },
  { t0: T.storm - 0.7, fade: 0.35, el: Weather },
  { t0: T.put - 0.6, fade: 0.35, el: Cal },
  { t0: T.ships - 0.2, fade: 0.35, el: Weather },
  { t0: T.decided - 0.2, fade: 0.35, el: Ike },
  { t0: T.wrote - 0.3, fade: 0.4, el: Note },
];

export const DDaySec2Layers: React.FC<{ t: number }> = ({ t }) => {
  const notes: NoteT[] = [
    { text: 'FROM WEST TO EAST', t0: T.west - 0.1, t1: T.americans - 0.3, kind: 'title' },
    { text: 'THREE AIRBORNE DIVISIONS', t0: T.night - 0.1, t1: T.americans2 - 0.3, kind: 'title' },
    { text: 'OPERATION FORTITUDE', t0: 164.2, t1: T.first - 0.3, kind: 'pill' },
    { text: 'RADIO TRAFFIC: FAKE', t0: T.radio - 0.1, t1: T.dummy - 0.2, kind: 'title' },
    { text: "'BIGBOB' DUMMY LANDING CRAFT · WOOD AND CANVAS", t0: T.dummy - 0.1, t1: T.spies - 0.5, kind: 'sub' },
    { text: 'BY MAY 1944', t0: T.million - 1, t1: T.end - 0.4, kind: 'pill' },
    { text: 'SEALED IN · NO CONTACT', t0: T.sealed - 0.2, t1: T.landing - 0.4, kind: 'title' },
    { text: 'THE WEATHER', t0: T.landing - 0.2, t1: T.few - 0.8, kind: 'pill' },
    { text: 'POSTPONED ONE DAY', t0: T.put, t1: T.ships - 0.3, kind: 'title' },
    { text: 'SOME SHIPS TURNED BACK', t0: T.ships - 0.1, t1: T.then - 0.3, kind: 'title' },
    { text: 'A SHORT GAP FOR 6 JUNE', t0: T.gap - 0.2, t1: T.decided - 0.3, kind: 'title' },
    { text: '5 JUNE 1944', t0: T.decided, t1: T.wrote - 0.4, kind: 'pill' },
    { text: 'NEXT CHANCE: TWO WEEKS AWAY', t0: T.weeks - 0.6, t1: T.wrote - 0.4, kind: 'title' },
    { text: 'IN CASE OF FAILURE', t0: T.wrote, t1: T.our - 0.3, kind: 'title' },
  ];
  return (
    <>
      <DocShots t={t} shots={SHOTS} />
      {t >= T.landing - 0.3 && t < T.few - 0.7 ? <List t={t} items={[[T.tide - 0.1, 'TIDE COMING IN AFTER DAWN'], [T.low - 0.1, 'LOW ENOUGH TO SHOW THE OBSTACLES'], [T.moon - 0.1, 'A BRIGHT MOON IN THE NIGHT']]} /> : null}
      {t >= T.spies - 0.4 && t < T.best - 0.3 ? null : null}
      {t >= T.best - 0.3 && t < T.meanwhile - 0.3 ? <Counter t={t} t0={T.five2 - 0.2} t1={T.five2 + 1.2} to={500} prefix="" suffix="+" label="RADIO MESSAGES TO THE GERMANS" sub="JANUARY 1944 TO D-DAY" x={2150} y={1150} /> : null}
      {t >= T.meanwhile - 0.3 && t < T.end - 0.3 ? <Counter t={t} t0={T.million - 0.2} t1={T.million + 1.6} to={1500000} label="AMERICAN TROOPS IN BRITAIN" sub="MOST IN TEMPORARY CAMPS" x={200} y={1100} /> : null}
      <Strap name="GEORGE S. PATTON" role="'COMMANDER' OF THE FAKE ARMY" a={win(t, T.patton + 0.2, T.based - 0.5, 0.4)} />
      <Strap name="JUAN PUJOL · 'GARBO'" role="DOUBLE AGENT" a={win(t, T.juan - 0.1, T.five2 - 0.3, 0.4)} />
      <Strap name="GROUP CAPTAIN JAMES STAGG" role="CHIEF WEATHER FORECASTER" a={win(t, T.stagg - 0.1, T.storm - 0.9, 0.4)} />
      <Strap name="GEN. DWIGHT D. EISENHOWER" role="SUPREME COMMANDER" a={win(t, T.decided + 0.2, T.weeks - 0.8, 0.4)} />
      <Heading t={t - 160.45} chapter={2} title="THE DECEPTION" />
      <Notes t={t} notes={notes} />
      <Caption t={t} chunks={chunks} />
    </>
  );
};

// D-Day, section 3 (dday.json 298.6-396.3 s): the night. Pegasus Bridge (Operation Deadstick), the American
// paratroopers behind Utah, the armada crossing and the bombardment at first light.
// Sources checked (Wikipedia and its citations): Operation Deadstick (D Company, 2nd Ox and Bucks under Major John
// Howard; 181 men; the first glider hit the wire round the canal bridge at 00:16); Pegasus Bridge (49°14'32"N
// 0°16'28"W); American airborne landings in Normandy (13,100 paratroopers of the 82nd and 101st); Sainte-Mère-Église
// (49.4089, -1.3181; "one of the first towns liberated"); Operation Neptune (6,939 vessels: 1,213 warships, 4,126
// landing craft); Normandy landings (more than 2,200 bombers from around midnight).
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import BEACHES from './dd/beaches.json';
import { Heading, NoteT, Notes, Caption } from './Overlay';
import { Strap, DocShots, DShot } from './doc/engine';
import { PixLabel, PixArrow, geoKeys } from './doc/geomap';
import { degCam } from './dd/map';
import { BombardShot, BOMB_T0 } from './DDayBombard';
import { chunks, at, PX, AMB, CRM, RED, SALMON, ramp, win, MapView, List, Counter, Chute, Ph, cover, P, hasPhoto, DawnView } from './dd/doc';

export const S3_T0 = 298.6, S3_T1 = 396.3;

const T = {
  first: at('first', 298.6), dark: at('dark', 301), engines: at('engines', 302), six: at('six', 304), major: at('major', 308),
  two: at('two', 309.5), canal: at('canal', 311.5), orne: at('orne', 313), hold: at('hold', 314.5), german: at('german', 315.3),
  attack: at('attack', 317), sixteen: at('sixteen', 320), crashed: at('crashed', 322), barbed: at('barbed', 324), germans: at('germans', 326.5),
  after: at('after', 331), both: at('both', 333), canal2: at('canal', 334.8), pegasus: at('pegasus', 336.4), badge: at('badge', 338),
  behind: at('behind', 341.8), thirteen: at('thirteen', 343), cloud: at('cloud', 347), many: at('many', 350.3), gathered: at('gathered', 354.8),
  cut: at('cut', 356.5), confusion: at('confusion', 360), reports: at('reports', 362.8), everywhere: at('everywhere', 364.5),
  early: at('early', 366.4), town: at('town', 367.6), hands: at('hands', 370), first2: at('first', 371.2),
  sea: at('sea', 375.5), seven: at('seven', 376.2), battleships: at('battleships', 379.8), cruisers: at('cruisers', 380.8),
  minesweepers: at('minesweepers', 382.3), four: at('four', 384.3), landing: at('landing', 386),
  warships: at('warships', 393.5),
};

// ---------------------------------------------------------------- the two bridges (coordinates: Pegasus Bridge article;
// the waterways are drawn through their towns: the canal runs straight from Caen to the sea lock at Ouistreham, the
// river Orne a little to the east)
const BRIDGE_CANAL: [number, number] = [49.2422, -0.2744], BRIDGE_RIVER: [number, number] = [49.2412, -0.2672];
const CANAL: [number, number][] = [[49.181, -0.352], [49.2, -0.326], [49.222, -0.299], [49.2422, -0.2744], [49.262, -0.261], [49.281, -0.248]];
const ORNE: [number, number][] = [[49.176, -0.343], [49.195, -0.316], [49.214, -0.293], [49.229, -0.279], [49.2412, -0.2672], [49.257, -0.257], [49.27, -0.247], [49.284, -0.232]];
const BR_WIDE = degCam(49.25, -0.3, 0.52), BR_CLOSE = degCam(49.245, -0.272, 0.16);
const line = (p: P, pts: [number, number][]) => pts.map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ');
const Tick: React.FC<{ x: number; y: number; a: number; ok?: boolean }> = ({ x, y, a, ok }) => (a > 0 ? (
  <svg width={160} height={160} style={{ position: 'absolute', left: x - 80, top: y - 80, opacity: Math.round(a * 4) / 4 }}>
    <rect x={18} y={18} width={124} height={124} fill={ok ? '#1d4a22' : '#3a0e0a'} stroke="#1a120c" strokeWidth={PX * 2} />
    {ok ? <polyline points="42,84 70,112 120,48" fill="none" stroke="#7fe07a" strokeWidth={PX * 4} strokeLinecap="square" />
      : <g stroke={RED} strokeWidth={PX * 4}><line x1={44} y1={44} x2={116} y2={116} /><line x1={116} y1={44} x2={44} y2={116} /></g>}
  </svg>
) : null);
const Bridges = (close: boolean) => (t: number) => {
  const cam = close ? geoKeys([[T.after - 0.3, BR_CLOSE], [S3_T1, degCam(49.243, -0.271, 0.14)]], t) : geoKeys([[T.two - 0.3, BR_WIDE], [T.attack + 1, degCam(49.245, -0.29, 0.46)]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const c = p(...BRIDGE_CANAL), r = p(...BRIDGE_RIVER);
        const sw = p(49.295, -0.31), tanks0 = p(49.205, -0.13), tanks1 = p(49.235, -0.245);
        return (
          <>
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
              <polyline points={line(p, CANAL)} fill="none" stroke="#5f9ee8" strokeWidth={PX * 4} opacity={close ? 1 : ramp(t, T.canal - 0.2)} />
              <polyline points={line(p, ORNE)} fill="none" stroke="#5f9ee8" strokeWidth={PX * 4} opacity={close ? 1 : ramp(t, T.orne - 0.2)} />
              {!close ? <polyline points={line(p, BEACHES.sword as [number, number][])} fill="none" stroke={SALMON} strokeWidth={PX * 4} opacity={ramp(t, T.attack - 0.3)} /> : null}
            </svg>
            {[c, r].map(([x, y], i) => (
              <div key={i} style={{ position: 'absolute', left: x - PX * 7, top: y - PX * 3, width: PX * 14, height: PX * 6, background: CRM, border: `${PX}px solid #1a120c`, opacity: close ? 1 : ramp(t, T.two + i * 0.3) }} />
            ))}
            {close ? (
              <>
                <PixLabel x={c[0]} y={c[1]} a={1} text="CANAL BRIDGE" side="l" size={66} gap={140} />
                <PixLabel x={r[0]} y={r[1]} a={1} text="RIVER BRIDGE" side="r" size={66} gap={140} />
                <Tick x={c[0]} y={c[1] - 190} a={ramp(t, T.both - 0.1, 0.3)} ok />
                <Tick x={r[0]} y={r[1] - 190} a={ramp(t, T.both + 0.2, 0.3)} ok />
              </>
            ) : (
              <>
                <PixLabel x={p(49.205, -0.333)[0]} y={p(49.205, -0.333)[1]} a={ramp(t, T.canal)} text="CAEN CANAL" side="l" size={62} dot={false} gap={40} />
                <PixLabel x={p(49.205, -0.3)[0]} y={p(49.205, -0.3)[1]} a={ramp(t, T.orne)} text="RIVER ORNE" side="r" size={62} dot={false} gap={40} />
                <PixLabel x={c[0]} y={c[1]} a={win(t, T.two + 0.2, T.attack + 3)} text="THE TWO BRIDGES" side="l" size={70} gap={150} color={AMB} />
                <PixLabel x={p(49.186, -0.36)[0]} y={p(49.186, -0.36)[1]} a={ramp(t, T.canal + 0.4)} text="CAEN" side="l" size={60} gap={40} />
                <PixLabel x={sw[0]} y={sw[1]} a={ramp(t, T.attack - 0.2)} text="SWORD BEACH" side="u" size={62} dot={false} gap={50} color={SALMON} />
                <PixArrow x0={tanks0[0]} y0={tanks0[1]} x1={tanks1[0]} y1={tanks1[1]} u={ramp(t, T.german - 0.1, 1.1)} color={RED} w={PX * 6} />
                <PixLabel x={tanks0[0]} y={tanks0[1]} a={ramp(t, T.german)} text="GERMAN TANKS" sub="FROM THE EAST" side="d" size={62} gap={60} color={SALMON} dot={false} />
                <Tick x={(c[0] + r[0]) / 2 + 150} y={c[1] + 40} a={ramp(t, T.attack - 1.2, 0.3)} />
              </>
            )}
          </>
        );
      }}
    </MapView>
  );
};

// ---------------------------------------------------------------- the glider shots: pixel frames from pixelgen/glider
// (0-179: the tow rope cast off above the cloud; 3000-3344: the landing in the wire by the canal bridge)
const Glider: React.FC<{ t: number; f0: number; t0: number; n: number; cam: (u: number) => { x: number; y: number; z: number } }> = ({ t, f0, t0, n, cam }) => {
  const u = t - t0, f = f0 + Math.min(n - 1, Math.max(0, Math.floor(u * 30)));
  const c = cam(u), s = 8 * c.z;
  const x = Math.min(480 - 240 / c.z, Math.max(240 / c.z, c.x)), y = Math.min(270 - 135 / c.z, Math.max(135 / c.z, c.y));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/glider/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: Math.round(1920 - x * s), top: Math.round(1080 - y * s), width: 480 * s, height: 270 * s, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the paratroopers: pixel frames from pixelgen/night
const PARAS_FR = 400;
const Paras = (t: number) => {
  const f = Math.min(PARAS_FR - 1, Math.max(0, Math.floor((t - (T.behind - 0.25)) * 30)));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/paras/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: 0, top: 0, width: 3840, height: 2160, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
// the drop zones behind Utah and the men scattered far beyond them
const SME: [number, number] = [49.4089, -1.3181];
const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const SCATTER = Array.from({ length: 40 }, (_, i) => [49.31 + rnd(i) * 0.19, -1.5 + rnd(i + 99) * 0.25] as [number, number]).filter(([la, lo]) => lo < -1.24 - (la - 49.36) * 0.4);
const Scatter = (t: number) => {
  const cam = geoKeys([[T.gathered - 0.4, degCam(49.4, -1.33, 0.62)], [T.town, degCam(49.4, -1.33, 0.56)], [T.first2 + 1, degCam(49.405, -1.32, 0.4)]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => (
        <>
          {SCATTER.map(([la, lo], i) => { const [x, y] = p(la, lo); return <Chute key={i} x={x} y={y} a={ramp(t, T.gathered + rnd(i + 7) * 1.4, 0.4)} color="#8fb8ff" b={PX * 2} />; })}
          {SCATTER.map(([la, lo], i) => { const [x, y] = p(la + 0.012, lo - 0.02); return i % 2 ? null : <Chute key={'r' + i} x={x} y={y} a={ramp(t, T.reports + rnd(i + 3) * 1.6, 0.3)} color={CRM} b={PX * 2} />; })}
          <PixLabel x={p(...SME)[0]} y={p(...SME)[1]} a={ramp(t, T.town - 0.1)} text="SAINTE-MERE-EGLISE" sub={t > T.hands - 0.1 ? 'IN AMERICAN HANDS' : undefined} side="u" size={74} gap={170} color={t > T.hands - 0.1 ? '#7fe07a' : CRM} />
          <PixLabel x={p(49.42, -1.19)[0]} y={p(49.42, -1.19)[1]} a={ramp(t, T.gathered)} text="UTAH BEACH" side="r" size={60} dot={false} gap={30} color="#8fb8ff" />
        </>
      )}
    </MapView>
  );
};

// ---------------------------------------------------------------- the armada
// the fleet: the archive photo if we have it, else the pixel dawn panorama of the fleet on the horizon
const Fleet = (t: number) => hasPhoto('lci')
  ? <Ph n="lci" t={t} keys={[[T.sea - 0.4, cover('lci', 1)], [T.battleships, cover('lci', 1.15, 0.5, 0.55)]]} />
  : <DawnView f={330 + (t - T.sea) * 8} cx={640 - Math.max(0, t - T.sea) * 5} cy={112} z={1.5} />;
const Ships = (t: number) => <Ph n="arkansas" t={t} keys={[[T.battleships - 0.3, cover('arkansas', 1.1, 0.62, 0.55)], [389, cover('arkansas', 1.5, 0.62, 0.52)]]} />;

const SHOTS: DShot[] = [
  { t0: 0, el: (t) => <Glider t={t} f0={0} t0={S3_T0} n={180} cam={() => ({ x: 240, y: 135, z: 1 })} /> },
  { t0: T.six - 0.3, fade: 0.4, el: (t) => <Ph n="horsa_int" t={t} keys={[[T.six - 0.3, cover('horsa_int', 1)], [T.two, cover('horsa_int', 1.25, 0.5, 0.5)]]} /> },
  { t0: T.two - 0.3, fade: 0.4, el: Bridges(false) },
  { t0: T.sixteen - 0.3, fade: 0.4, el: (t) => <Glider t={t} f0={3000} t0={T.sixteen - 0.3} n={345} cam={(u) => ({ x: Math.min(306, 150 + u * 60), y: 173, z: 1.4 })} /> },
  { t0: T.after - 0.3, fade: 0.4, el: Bridges(true) },
  { t0: T.canal2 - 0.3, fade: 0.4, el: (t) => (
    <Ph n="peg_b5288" t={t} keys={[[T.canal2 - 0.3, cover('peg_b5288', 1, 0.5, 0.45)], [T.behind, cover('peg_b5288', 1.25, 0.55, 0.38)]]}>
      {(p) => <PixLabel x={p(1150, 330)[0]} y={p(1150, 330)[1]} a={ramp(t, T.badge - 0.2)} text="HORSA GLIDERS" side="l" size={64} gap={120} />}
    </Ph>
  ) },
  { t0: T.behind - 0.3, fade: 0.4, el: Paras },
  { t0: T.gathered - 0.4, fade: 0.4, el: Scatter },
  { t0: T.hands + 0.6, fade: 0.4, el: (t) => <Ph n="sme" t={t} keys={[[T.hands + 0.6, cover('sme', 1)], [T.sea, cover('sme', 1.15)]]} /> },
  { t0: T.sea - 0.4, fade: 0.4, el: Fleet },
  { t0: T.battleships - 0.3, fade: 0.35, el: Ships },
  { t0: BOMB_T0, fade: 0.4, el: (t) => <BombardShot t={t - BOMB_T0} /> },
];

export const DDaySec3Layers: React.FC<{ t: number; short?: boolean }> = ({ t, short }) => {
  const notes: NoteT[] = [
    { text: 'NIGHT OF 5-6 JUNE 1944', t0: S3_T0 + 3.6, t1: T.six - 0.3, kind: 'pill' },
    { text: '6 GLIDERS · 181 MEN', t0: T.six, t1: T.two - 0.4, kind: 'title' },
    { text: 'LED BY MAJOR JOHN HOWARD · 2ND OX AND BUCKS', t0: T.major - 0.1, t1: T.two - 0.4, kind: 'sub' },
    { text: '00:16 · 6 JUNE', t0: T.sixteen - 0.1, t1: T.after - 0.3, kind: 'pill' },
    { text: 'BOTH BRIDGES TAKEN', t0: T.both + 0.3, t1: T.canal2 - 0.4, kind: 'title' },
    { text: 'PEGASUS BRIDGE', t0: T.pegasus - 0.1, t1: T.behind - 0.4, kind: 'title' },
    { text: '13,100 US PARATROOPERS', t0: T.thirteen - 0.1, t1: T.cloud - 0.3, kind: 'title' },
    { text: 'MANY LANDED MILES FROM THEIR DROP ZONES', t0: T.many - 0.1, t1: T.gathered - 0.5, kind: 'sub' },
    { text: 'SMALL GROUPS · CUT PHONE LINES', t0: T.cut - 0.2, t1: T.confusion - 0.3, kind: 'title' },
    { text: 'GERMAN REPORTS: PARATROOPERS EVERYWHERE', t0: T.reports - 0.1, t1: T.early - 0.3, kind: 'sub' },
    { text: 'ONE OF THE FIRST TOWNS LIBERATED', t0: T.first2 - 0.1, t1: T.sea - 0.5, kind: 'title' },
    { text: 'THE CROSSING', t0: T.sea - 0.2, t1: T.battleships - 0.4, kind: 'pill' },
    { text: '2,200+ BOMBERS · FROM AROUND MIDNIGHT', t0: BOMB_T0 + 1.2, t1: T.warships - 0.4, kind: 'sub' },
    { text: '05:50 · NAVAL GUNS OPEN FIRE ON OMAHA', t0: T.warships - 0.2, t1: S3_T1 + 1, kind: 'pill' },
  ];
  return (
    <>
      <DocShots t={t} shots={SHOTS} />
      {t >= T.sea - 0.4 && t < T.battleships - 0.3 ? <Counter t={t} t0={T.seven - 0.1} t1={T.seven + 1.4} to={6939} label="VESSELS IN THE INVASION FLEET" sub="FROM EIGHT NAVIES" x={200} y={1080} /> : null}
      {t >= T.battleships - 0.3 && t < BOMB_T0 ? <List t={t} items={[[T.battleships - 0.1, 'BATTLESHIPS'], [T.cruisers - 0.1, 'CRUISERS AND DESTROYERS'], [T.minesweepers - 0.1, 'MINESWEEPERS'], [T.four - 0.1, '4,126 LANDING CRAFT']]} /> : null}
      {short ? null : <Heading t={t - S3_T0} chapter={3} title="THE NIGHT" />}
      <Notes t={t} notes={notes} />
      {short ? null : <Caption t={t} chunks={chunks} />}
    </>
  );
};

// D-Day, section 1 (dday.json 29.7-129.9 s): scenes "europe", "wall" and "choice", in the approved documentary style.
// Pixel maps drawn from coastline data (GSHHG) and Natural Earth borders, real archive photographs where the real
// thing matters, and the pixel tide shot (pixelgen/tide/tide.mjs -> public/dday/tide) for Rommel's obstacles.
// Sources checked for this section (Wikipedia, with their cited sources):
//  - Tehran Conference, 28 Nov - 1 Dec 1943: the British and American commitment to Overlord, "as Stalin had pressed
//    them to do since 1941".
//  - Atlantic Wall: built 1942-44, from the North Cape down to the Spanish border.
//  - The Longest Day (book): Rommel to his aide Lang, 22 April 1944: "...the first 24 hours of the invasion will be
//    decisive...for the Allies, as well as Germany, it will be the longest day." (from Ryan's interviews)
//  - Dieppe Raid: 19 August 1942.
//  - Distances: South Foreland - Cap Gris-Nez about 33 km (21 miles); Portsmouth - Arromanches about 166 km.
import React from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/dday.json';
import BEACHES from './dd/beaches.json';
import TA from './dd/tide_anchors.json';
import { HPShots } from './hp/HPShots';
import { Caption, Heading, NoteT, Notes, Word } from './Overlay';
import { Plate, Vignette, Credit, Strap, QuoteCard, camKeys, Cam, DocShots, DShot } from './doc/engine';
import { PixLabel, PixArrow, GeoCam, geoKeys } from './doc/geomap';
import { degCam, drawMap, proj4k, MapOpts } from './dd/map';
import { pixText } from './pixnum';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const cl = (s: string) => s.toLowerCase().replace(/[^a-z0-9-]/g, '');
const at = (w: string, after: number) => {
  const x = words.find((q) => q.s >= after && cl(q.t) === w);
  if (!x) throw new Error(`word "${w}" after ${after} not found`);
  return x.s;
};
export const S1_T0 = 29.66, S1_T1 = 129.9;

const FONT = "'Pixelify Sans', monospace";
const PX = 6;
const AMB = '#ffb347', CRM = '#fff6e0', RED = '#e0402c';
const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
const ramp = (t: number, t0: number, d = 0.3) => ease((t - t0) / d);
const win = (t: number, t0: number, t1: number, f = 0.3) => Math.min(ramp(t, t0, f), 1 - ramp(t, t1, f));
const MAPCREDIT = 'Coastline: GSHHG · Borders: Natural Earth (public domain)';
const BA = (bild: string, what: string) => `${what} · Bundesarchiv, Bild ${bild} · CC BY-SA 3.0 de`;

// ---------------------------------------------------------------- building blocks
type P = (lat: number, lon: number) => [number, number];
const MapView: React.FC<{ cam: GeoCam; o: MapOpts; children?: (p: P) => React.ReactNode }> = ({ cam, o, children }) => {
  const shots = [{ t0: 0, draw: (f: Parameters<typeof drawMap>[0]) => { drawMap(f, cam, o); return { lamps: [], veils: [] }; } }];
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <HPShots t={0} shots={shots} />
      {children ? children(proj4k(cam)) : null}
      <div style={{ position: 'absolute', right: 56, top: 2160 - 70, opacity: 0.8, fontFamily: "'Inter', sans-serif", fontSize: 30, color: '#f3ead8', textShadow: '0 2px 6px rgba(0,0,0,0.95)' }}>{MAPCREDIT}</div>
    </AbsoluteFill>
  );
};
const Photo: React.FC<{ src: string; w: number; h: number; cam: Cam; credit: string; children?: (p: (x: number, y: number) => [number, number]) => React.ReactNode }> = ({ src, w, h, cam, credit, children }) => (
  <AbsoluteFill>
    <Plate src={src} iw={w} ih={h} cam={cam} desk>{children ? (pr) => children(pr.p) : undefined}</Plate>
    <Vignette k={0.42} />
    <Credit text={credit} />
  </AbsoluteFill>
);
// a dashed survey line between two screen points, drawn on as u goes 0..1
const Dash: React.FC<{ a: [number, number]; b: [number, number]; u: number; color?: string }> = ({ a, b, u, color = CRM }) => {
  if (u <= 0) return null;
  const e = ease(u), x1 = a[0] + (b[0] - a[0]) * e, y1 = a[1] + (b[1] - a[1]) * e;
  return (
    <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
      <line x1={a[0]} y1={a[1]} x2={x1} y2={y1} stroke="#1a120c" strokeWidth={PX * 5} strokeDasharray={`${PX * 6} ${PX * 4}`} />
      <line x1={a[0]} y1={a[1]} x2={x1} y2={y1} stroke={color} strokeWidth={PX * 3} strokeDasharray={`${PX * 6} ${PX * 4}`} />
    </svg>
  );
};
// a checklist that builds line by line, top left
const List: React.FC<{ t: number; items: [number, string][] }> = ({ t, items }) => (
  <div style={{ position: 'absolute', left: PX * 30, top: PX * 34, fontFamily: FONT, color: CRM, fontVariantLigatures: 'none' }}>
    {items.map(([ti, label], i) => {
      const a = Math.round(ramp(t, ti, 0.25) * 4) / 4;
      return (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: PX * 5, marginBottom: PX * 6, opacity: a, transform: `translateX(${(1 - a) * -PX * 6}px)` }}>
          <div style={{ width: PX * 14, height: PX * 14, background: RED, boxShadow: `0 0 0 ${PX}px #1a120c, ${PX}px ${PX}px 0 ${PX}px rgba(0,0,0,0.6)` }} />
          <div style={{ background: 'rgba(8,8,18,0.86)', border: `${PX}px solid #f4e6c4`, padding: `${PX * 3}px ${PX * 7}px ${PX * 4}px`, fontSize: 84, fontWeight: 700, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.6)` }}>{pixText(label, 84)}</div>
        </div>
      );
    })}
  </div>
);

// ---------------------------------------------------------------- the shots
const T = {
  held: at('held', 31), invaded: at('invaded', 34), stalin: at('stalin', 37), britain1: at('britain', 39), america1: at('america', 40), second: at('second', 41),
  britain2: at('britain', 44), cross: at('cross', 47), channel: at('channel', 48), france2: at('france', 50), operation: at('operation', 52),
  hitler: at('hitler', 54), atlantic: at('atlantic', 58), concrete: at('concrete', 59), gun: at('gun', 60), millions: at('millions', 61),
  field: at('field', 63), he: at('he', 67), steel: at('steel', 68), stakes: at('stakes', 69), tripods: at('tripods', 70), mines: at('mines', 71),
  high: at('high', 73), bottoms: at('bottoms', 74), rommel2: at('rommel', 76), stopped: at('stopped', 79), aide: at('aide', 81), first: at('first', 82),
  obvious: at('obvious', 88), calais: at('pas-de-calais', 90), closest: at('closest', 92), germans: at('germans', 94), most: at('most', 96),
  planners: at('planners', 100), normandy: at('normandy', 101), further: at('further', 102), fighter: at('fighter', 104), broad: at('broad', 106),
  cherbourg: at('cherbourg', 109), road: at('road', 110), paris: at('paris', 111), problem: at('problem', 113), needs: at('needs', 114),
  y1942: at('1942', 116), dieppe: at('dieppe', 118), disaster: at('disaster', 123), so: at('so', 124), later: at('later', 128),
};
const TIDE0 = 68.9, TIDE_N = 588, TIDE_END = 80.75, QUOTE_END = 88.55;

const Europe = (t: number) => {
  const cam = geoKeys([[S1_T0, degCam(52.0, 8.4, 34)], [T.stalin, degCam(51.8, 8.0, 32)]], t);
  return (
    <MapView cam={cam} o={{ occ: ramp(t, T.held - 0.1, 1.3) }}>
      {(p) => {
        const [bx, by] = p(52.5, 13.4), [ex, ey] = p(53.0, 23.6);
        const [fx, fy] = p(48.86, 2.35), [sx, sy] = p(50.4, 24.1), [gx, gy] = p(51.4, 10.4);
        return (
          <>
            <PixLabel x={gx} y={gy} a={ramp(t, 30.7)} text="NAZI GERMANY" side="u" size={80} dot={false} gap={0} />
            <PixLabel x={fx} y={fy} a={ramp(t, T.held + 0.3)} text="FRANCE" sub="OCCUPIED SINCE 1940" side="u" size={80} gap={240} />
            <PixArrow x0={bx} y0={by} x1={ex} y1={ey} u={ramp(t, T.invaded - 0.1, 0.9)} color={RED} w={PX * 6} />
            <PixLabel x={sx} y={sy} a={ramp(t, T.invaded + 0.5)} text="SOVIET UNION" sub="INVADED JUNE 1941" side="l" size={80} gap={60} />
          </>
        );
      }}
    </MapView>
  );
};

const TEHRAN: Cam = { cx: 640, cy: 470, w: 1280 };
const Tehran = (t: number) => (
  <Photo src="doc/dday/tehran.jpg" w={1280} h={1040} cam={camKeys([[T.stalin, TEHRAN], [44.6, { cx: 640, cy: 440, w: 1150 }]], t)}
    credit="Stalin, Roosevelt and Churchill at the Tehran Conference, 1943 · US Army · Public domain">
    {(p) => (
      <>
        <PixLabel x={p(215, 255)[0]} y={p(215, 255)[1]} a={win(t, T.stalin + 0.2, T.second - 0.3)} text="STALIN" side="d" size={72} gap={210} />
        <PixLabel x={p(1095, 290)[0]} y={p(1095, 290)[1]} a={win(t, T.britain1, T.second - 0.3)} text="CHURCHILL" sub="BRITAIN" side="d" size={72} gap={210} />
        <PixLabel x={p(545, 215)[0]} y={p(545, 215)[1]} a={win(t, T.america1, T.second - 0.3)} text="ROOSEVELT" sub="USA" side="d" size={72} gap={250} />
      </>
    )}
  </Photo>
);

const Channel = (t: number) => {
  const cam = geoKeys([[44.55, degCam(52.4, 5.5, 28)], [47.3, degCam(50.3, -0.6, 8.6)], [54.5, degCam(50.25, -0.5, 8.0)]], t);
  return (
    <MapView cam={cam} o={{ occ: 1 }}>
      {(p) => {
        const [ax, ay] = p(51.05, -0.9), [bx, by] = p(49.85, 0.9);
        const [cx, cy] = p(50.1, -2.7), [gx, gy] = p(51.45, -1.9), [fx, fy] = p(49.1, 1.9);
        return (
          <>
            <PixLabel x={gx} y={gy} a={win(t, T.britain2 + 0.6, T.operation - 0.2)} text="BRITAIN" side="r" size={72} dot={false} gap={0} />
            <PixArrow x0={ax} y0={ay} x1={bx} y1={by} u={ramp(t, T.cross - 0.1, 1.1)} color={AMB} w={PX * 7} />
            <PixLabel x={cx} y={cy} a={win(t, T.channel - 0.2, T.operation - 0.2)} text="ENGLISH CHANNEL" side="u" size={66} dot={false} gap={0} />
            <PixLabel x={fx} y={fy} a={win(t, T.france2 - 0.1, T.operation - 0.2)} text="FRANCE" side="u" size={72} dot={false} gap={0} />
          </>
        );
      }}
    </MapView>
  );
};

const Wall = (t: number) => {
  const cam = geoKeys([[T.hitler - 0.3, degCam(53.8, -1.5, 52)], [T.concrete, degCam(53.8, -1.0, 49)]], t);
  return (
    <MapView cam={cam} o={{ occ: 1, wall: ramp(t, T.atlantic - 1.3, 1.9), wallK: 2 }}>
      {(p) => {
        const [lx, ly] = p(48.6, -13.5);
        return <PixLabel x={lx} y={ly} a={ramp(t, T.atlantic - 0.1)} text="THE ATLANTIC WALL" sub="BUILT 1942-44 · NORWAY TO SPAIN" side="u" size={92} dot={false} gap={0} color="#ff8a70" />;
      }}
    </MapView>
  );
};

const Bunker = (t: number) => (
  <Photo src="doc/dday/rommel_rav.jpg" w={1280} h={848} cam={camKeys([[T.concrete - 0.2, { cx: 600, cy: 390, w: 1150 }], [T.gun, { cx: 590, cy: 380, w: 1060 }]], t)}
    credit={BA('101I-295-1596-12', 'Bunker at Raversijde, Belgium')} />
);
const Battery = (t: number) => (
  <Photo src="doc/dday/battery.jpg" w={1280} h={821} cam={camKeys([[T.gun - 0.1, { cx: 660, cy: 430, w: 1200 }], [T.field, { cx: 640, cy: 420, w: 1100 }]], t)}
    credit={BA('101I-116-0336-05', 'Coastal gun battery, Norway')} />
);
const RommelClose = (t: number) => (
  <Photo src="doc/dday/rommel_lang.jpg" w={1280} h={806} cam={camKeys([[T.field - 0.15, { cx: 820, cy: 420, w: 900 }], [T.he, { cx: 880, cy: 440, w: 780 }]], t)}
    credit={BA('101I-719-0240-22', 'Speidel, Lang and Rommel, Pas-de-Calais')} />
);
const Inspect = (t: number) => (
  <Photo src="doc/dday/rommel_insp.jpg" w={1280} h={816} cam={camKeys([[T.he - 0.3, { cx: 640, cy: 420, w: 1280 }], [TIDE0, { cx: 560, cy: 400, w: 1100 }]], t)}
    credit={BA('101I-719-0243-33', 'Rommel inspecting beach obstacles')} />
);

// the tide shot: the 560x270 world through a camera (centre in art px, zoom 1 = 480 px across = 8 screen px per art px).
// It pushes in on the obstacle rows while they are named, then pulls back for the tide.
// HW_ROW: where the swash reaches at the top of the tide, measured on frame 330 (the sea's foam ends at row ~244).
const HW_ROW = 244;
type TC = { x: number; y: number; z: number };
const tcam = (t: number): TC => {
  const ks: [number, TC][] = [[TIDE0, { x: 280, y: 135, z: 1 }], [69.85, { x: 280, y: 135, z: 1 }], [70.6, { x: 280, y: 112, z: 1.5 }], [72.55, { x: 280, y: 112, z: 1.5 }], [73.3, { x: 280, y: 135, z: 1 }]];
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++) if (t <= ks[i][0]) {
    const [ta, a] = ks[i - 1], [tb, b] = ks[i], e = ease((t - ta) / (tb - ta));
    return { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, z: Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * e) };
  }
  return ks[ks.length - 1][1];
};
const Tide = (t: number) => {
  const f = Math.min(TIDE_N - 1, Math.max(0, Math.round((t - TIDE0) * 30)));
  const c = tcam(t), k = 8 * c.z;
  const cx = Math.min(560 - 240 / c.z, Math.max(240 / c.z, c.x)), cy = Math.min(270 - 135 / c.z, Math.max(135 / c.z, c.y));
  const sx = (wx: number) => 1920 + (wx - cx) * k, sy = (wy: number) => 1080 + (wy - cy) * k;
  const L = (n: keyof typeof TA) => TA[n] as number[];
  const off = 72.95;
  const hy = sy(HW_ROW);
  const lineU = Math.min(ramp(t, T.high - 0.1, 0.6), 1 - ramp(t, TIDE_END - 3.5, 0.4));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/tide/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: 1920 - cx * k, top: 1080 - cy * k, width: 560 * k, height: 270 * k, maxWidth: 'none', imageRendering: 'pixelated' }} />
      <PixLabel x={sx(L('hedgehog')[0])} y={sy(L('hedgehog')[1])} a={win(t, T.steel, 69.75, 0.25)} text="STEEL HEDGEHOG" side="r" size={76} gap={120} />
      <PixLabel x={sx(L('stake')[0])} y={sy(L('stake')[1])} a={win(t, T.stakes, off)} text="LOG STAKE" side="u" size={76} gap={200} />
      <PixLabel x={sx(L('tripod')[0])} y={sy(L('tripod')[1])} a={win(t, T.tripods, off)} text="TRIPOD" side="u" size={76} gap={200} />
      <PixLabel x={sx(L('mine')[0])} y={sy(L('mine')[1])} a={win(t, T.mines, off)} text="TELLER MINE" sub="ON TOP" side="r" size={76} gap={170} color="#ff8a70" />
      <Dash a={[0, hy]} b={[3840, hy]} u={lineU} />
      <PixLabel x={3340} y={hy} a={win(t, T.high + 0.2, TIDE_END - 3.5)} text="HIGH TIDE LINE" side="u" size={66} dot={false} gap={50} />
    </AbsoluteFill>
  );
};

const Quote = (t: number) => (
  <Photo src="doc/dday/rommel_lang.jpg" w={1280} h={806} cam={camKeys([[TIDE_END, { cx: 700, cy: 430, w: 1150 }], [QUOTE_END, { cx: 805, cy: 440, w: 940 }]], t)}
    credit={BA('101I-719-0240-22', 'Speidel, Lang and Rommel, Pas-de-Calais')}>
    {(p) => (
      <>
        <PixLabel x={p(650, 470)[0]} y={p(650, 470)[1]} a={win(t, T.aide - 0.2, T.first - 0.1)} text="CAPTAIN LANG" sub="HIS AIDE" side="u" size={70} gap={330} />
        <PixLabel x={p(940, 470)[0]} y={p(940, 470)[1]} a={win(t, T.aide - 0.2, T.first - 0.1)} text="ROMMEL" side="u" size={70} gap={330} />
        <QuoteCard a={ramp(t, T.first - 0.1, 0.5)} x={130} y={300} w={1560} size={82}
          lines={['“…the first 24 hours of the', 'invasion will be decisive…', 'for the Allies, as well as', 'Germany, it will be the', 'longest day.”']}
          by="Rommel to his aide, 22 April 1944 · from Cornelius Ryan, The Longest Day" />
      </>
    )}
  </Photo>
);

const NM = degCam(49.7, -0.3, 7);
const Choice = (t: number) => {
  const cam = geoKeys([[QUOTE_END, degCam(50.6, 0.6, 6.4)], [T.closest - 0.6, degCam(50.75, 1.0, 4.6)], [T.planners - 0.2, degCam(50.75, 1.0, 4.6)], [T.normandy + 0.2, NM], [T.dieppe, degCam(49.72, -0.15, 6.7)]], t);
  const wallU = ramp(t, T.germans + 0.2, 1.2) * (1 - ramp(t, T.planners, 0.6));
  const goneCalais = T.planners - 0.3;
  return (
    <MapView cam={cam} o={{ occ: 1, wall: wallU > 0 ? 1 : 0, wallBox: [50.0, 51.2, 1.3, 2.7], wallK: 2 }}>
      {(p) => {
        const [cx, cy] = p(50.95, 1.86);
        const fo = p(51.14, 1.37), gn = p(50.87, 1.58);
        const mid: [number, number] = [(fo[0] + gn[0]) / 2, (fo[1] + gn[1]) / 2];
        const po = p(50.8, -1.09), ar = p(49.34, -0.62);
        const pm: [number, number] = [(po[0] + ar[0]) / 2, (po[1] + ar[1]) / 2];
        const [nx, ny] = p(48.95, -0.75);
        const [chx, chy] = p(49.645, -1.62), [pax, pay] = p(48.857, 2.35), [lhx, lhy] = p(49.49, 0.11), [dx, dy] = p(49.925, 1.08);
        const b0 = p(49.28, -1.0), b1 = p(49.56, -1.5), c0 = p(49.22, -0.3), c1 = p(48.9, 2.15);
        const beachA = win(t, T.broad - 0.1, T.problem);
        return (
          <>
            <PixLabel x={cx} y={cy} a={win(t, T.calais - 0.1, goneCalais)} text="PAS-DE-CALAIS" sub={t > T.most - 0.1 ? 'MOST HEAVILY FORTIFIED' : undefined} side="d" size={80} gap={170} color={t > T.most - 0.1 ? '#ff8a70' : CRM} />
            <Dash a={fo} b={gn} u={Math.min(ramp(t, T.closest - 0.3, 0.6), 1 - ramp(t, goneCalais, 0.3))} />
            <PixLabel x={mid[0]} y={mid[1]} a={win(t, T.closest, T.germans - 0.1)} text="21 MILES" sub="THE CLOSEST POINT" side="l" size={76} gap={180} />
            <PixLabel x={fo[0]} y={fo[1]} a={win(t, T.closest, T.germans - 0.1)} text="DOVER" side="u" size={56} gap={70} />
            <PixLabel x={nx} y={ny} a={win(t, T.normandy - 0.1, T.broad - 0.3)} text="NORMANDY" side="u" size={96} dot={false} gap={0} />
            <Dash a={po} b={ar} u={Math.min(ramp(t, T.further - 0.2, 0.7), 1 - ramp(t, T.problem, 0.3))} color={AMB} />
            <PixLabel x={po[0]} y={po[1]} a={win(t, T.further - 0.1, T.fighter - 0.3)} text="PORTSMOUTH" side="l" size={56} gap={60} />
            <PixLabel x={pm[0]} y={pm[1]} a={win(t, T.further + 0.2, T.broad - 0.3)} text="ABOUT 100 MILES" side="r" size={72} gap={110} />
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
              {beachA > 0 ? (Object.keys(BEACHES) as (keyof typeof BEACHES)[]).map((k) => (
                <polyline key={k} points={(BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ')} fill="none" stroke={AMB} strokeWidth={PX * 4} strokeLinecap="square" opacity={beachA} />
              )) : null}
            </svg>
            <PixLabel x={p(49.33, -0.75)[0]} y={p(49.33, -0.75)[1] + 40} a={win(t, T.broad, T.cherbourg - 0.2)} text="A BROAD LANDING" side="d" size={72} dot={false} gap={60} />
            <PixArrow x0={b0[0]} y0={b0[1]} x1={b1[0]} y1={b1[1]} u={Math.min(ramp(t, T.cherbourg - 0.3, 0.7), 1 - ramp(t, T.problem, 0.3))} color={AMB} w={PX * 5} />
            <PixLabel x={chx} y={chy} a={win(t, T.cherbourg - 0.1, 120.0)} text="CHERBOURG" sub="PORT" side="u" size={72} gap={130} />
            <PixArrow x0={c0[0]} y0={c0[1]} x1={c1[0]} y1={c1[1]} u={Math.min(ramp(t, T.road - 0.3, 0.9), 1 - ramp(t, T.problem, 0.3))} color={AMB} w={PX * 5} />
            <PixLabel x={pax} y={pay} a={win(t, T.paris - 0.2, T.problem)} text="PARIS" side="u" size={72} gap={110} />
            <PixLabel x={lhx} y={lhy} a={win(t, T.needs, 120.0)} text="LE HAVRE" sub="PORT" side="u" size={72} gap={130} />
            <PixLabel x={dx} y={dy} a={ramp(t, T.y1942 - 0.1)} text="DIEPPE" sub="RAID, 1942" side="u" size={72} gap={200} color="#ff8a70" />
          </>
        );
      }}
    </MapView>
  );
};

const Dieppe = (t: number) => (
  <Photo src="doc/dday/dieppe.jpg" w={1280} h={985} cam={camKeys([[T.dieppe - 0.1, { cx: 640, cy: 480, w: 1280 }], [T.so, { cx: 700, cy: 520, w: 1000 }]], t)}
    credit="Landing craft at sea during the Dieppe Raid, 19 August 1942 · IWM A 11228 · Public domain" />
);
const Mulberry = (t: number) => (
  <Photo src="doc/dday/mulberry.jpg" w={1280} h={1283} cam={camKeys([[T.so - 0.2, { cx: 640, cy: 760, w: 1280 }], [S1_T1, { cx: 750, cy: 800, w: 1050 }]], t)}
    credit="The Mulberry harbour off Arromanches, September 1944 · Sgt Harrison, No 5 AFPU · IWM BU 1024 · Public domain" />
);

const SHOTS: DShot[] = [
  { t0: 0, el: Europe },
  { t0: T.stalin - 0.15, fade: 0.4, el: Tehran },
  { t0: 44.55, fade: 0.4, el: Channel },
  { t0: T.hitler - 0.3, fade: 0.5, el: Wall },
  { t0: T.concrete - 0.2, fade: 0.25, el: Bunker },
  { t0: T.gun - 0.1, fade: 0.25, el: Battery },
  { t0: T.field - 0.15, fade: 0.3, el: RommelClose },
  { t0: T.he - 0.3, fade: 0.3, el: Inspect },
  { t0: TIDE0, fade: 0.3, el: Tide },
  { t0: TIDE_END, fade: 0.4, el: Quote },
  { t0: QUOTE_END, fade: 0.5, el: Choice },
  { t0: T.dieppe - 0.1, fade: 0.3, el: Dieppe },
  { t0: T.so - 0.2, fade: 0.4, el: Mulberry },
];

export const DDaySec1Layers: React.FC<{ t: number }> = ({ t }) => {
  const notes: NoteT[] = [
    { text: 'EUROPE · EARLY 1944', t0: S1_T0 + 3.6, t1: T.stalin - 0.3, kind: 'pill' },
    { text: 'TEHRAN CONFERENCE · NOV 1943', t0: T.stalin, t1: T.second - 0.35, kind: 'pill' },
    { text: 'A SECOND FRONT IN THE WEST', t0: T.second - 0.1, t1: 44.4, kind: 'title' },
    { text: 'OPERATION OVERLORD', t0: T.operation - 0.05, t1: T.hitler - 0.5, kind: 'big' },
    { text: 'LOW TIDE', t0: T.steel, t1: T.high - 1.2, kind: 'pill' },
    { text: 'TIDE COMING IN', t0: T.high - 1.1, t1: T.bottoms, kind: 'pill' },
    { text: 'HIGH TIDE', t0: T.bottoms + 0.1, t1: TIDE_END - 0.3, kind: 'pill' },
    { text: 'STOP THEM ON THE BEACHES', t0: T.stopped - 0.2, t1: TIDE_END - 0.2, kind: 'title' },
    { text: 'WHERE TO LAND?', t0: T.obvious - 0.2, t1: T.calais + 0.6, kind: 'title' },
    { text: 'IN RANGE OF FIGHTER PLANES FROM ENGLAND', t0: T.fighter - 0.1, t1: T.broad - 0.3, kind: 'sub' },
    { text: 'PROBLEM: AN ARMY NEEDS A PORT', t0: T.problem - 0.2, t1: T.y1942 - 0.3, kind: 'title' },
    { text: 'DIEPPE RAID · 19 AUGUST 1942', t0: T.dieppe, t1: T.so - 0.4, kind: 'pill' },
    { text: 'MULBERRY HARBOUR · ARROMANCHES', t0: T.so + 0.2, kind: 'pill' },
  ];
  return (
    <>
      <DocShots t={t} shots={SHOTS} />
      {t >= T.concrete - 0.2 && t < T.field - 0.15 ? <List t={t} items={[[T.concrete - 0.1, 'CONCRETE BUNKERS'], [T.gun - 0.1, 'GUN BATTERIES'], [T.millions - 0.1, 'MILLIONS OF MINES']]} /> : null}
      <Strap name="ERWIN ROMMEL" role="FIELD MARSHAL" a={win(t, T.field + 0.3, T.he - 0.5, 0.4)} />
      <Heading t={t - S1_T0} chapter={1} title="THE PLAN" />
      <Notes t={t} notes={notes} />
      <Caption t={t} chunks={chunks} />
    </>
  );
};

const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const DDaySec1: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <DDaySec1Layers t={S1_T0 + frame / fps} />
      <Audio src={staticFile('dday-mix.wav')} startFrom={Math.round(S1_T0 * fps)} />
    </AbsoluteFill>
  );
};

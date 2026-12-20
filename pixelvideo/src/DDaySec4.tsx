// D-Day, section 4 (dday.json 396.3-561.1 s): the five beaches.
// Sources checked (Wikipedia and its citations): Utah Beach (06:30; the current pushed the craft south from Tare Green
// at Les Dunes de Varreville to Exit 2 at La Grande Dune; one strongpoint instead of two; Roosevelt's "start the war
// from right here"; 197 casualties of 21,000 landed); Omaha Beach (bluffs 30-50 m; 27 of the 741st's 29 DD tanks
// swamped; penetrations between the strongpoints; two small footholds; 2,400 casualties); Bradley on USS Augusta (photo
// of 8 June); Gold (H-hour 07:25); Juno (first Winnipegs 07:49; objective the Caen-Bayeux railway); Sword (07:25,
// Lovat piped ashore by Bill Millin); Hobart's Funnies (79th Armoured Division).
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import BEACHES from './dd/beaches.json';
import { Heading, NoteT, Notes, Caption } from './Overlay';
import { Strap, DocShots, DShot } from './doc/engine';
import { PixLabel, PixArrow, geoKeys } from './doc/geomap';
import { degCam } from './dd/map';
import { chunks, at, PX, AMB, CRM, RED, SALMON, ramp, win, ease, MapView, Dash, Counter, Ph, cover, P, FONT } from './dd/doc';
import { pixText } from './pixnum';

export const S4_T0 = 396.3, S4_T1 = 561.1;

const T = {
  first: at('first', 396.4), six: at('six', 398), utah: at('utah', 399), current: at('current', 399.8), mile: at('mile', 402), south: at('south', 402.5),
  lucky: at('lucky', 405), defences: at('defences', 406.5), brigadier: at('brigadier', 408.6), checked: at('checked', 413), decided: at('decided', 414.6),
  fewest: at('fewest', 418.5), two: at('two', 420.8), twentyone: at('twenty-one', 422.5),
  omaha: at('omaha', 425.5), curved: at('curved', 427), bluffs: at('bluffs', 428.3), defenders: at('defenders', 430.6), down: at('down', 432),
  almost: at('almost', 434.2), bombers: at('bombers', 436.3), inland: at('inland', 440), twentynine: at('twenty-nine', 441), launched: at('launched', 442.8),
  sank: at('sank', 445), wave: at('wave', 448.5), machine: at('machine-gun', 450), cover: at('cover', 452.5), hours: at('hours', 453.6), wall: at('wall', 455.8),
  watching: at('watching', 458.6), bradley: at('bradley', 462.2), pulling: at('pulling', 464.9), small: at('small', 467.8), climbing: at('climbing', 471.2),
  destroyers: at('destroyers', 475), scraped: at('scraped', 477), bunkers: at('bunkers', 479.8), nightfall: at('nightfall', 481.5),
  footholds: at('footholds', 484.3), cost: at('cost', 486), casualties: at('casualties', 487.5),
  british: at('british', 490.7), hour: at('hour', 493.4), tide: at('tide', 494.5), gold: at('gold', 497), strange: at('strange', 498),
  hobarts: at('hobarts', 499.8), general: at('general', 502.4), beat: at('beat', 505.5), carpets: at('carpets', 509.2), bridges: at('bridges', 512),
  bayeux: at('bayeux', 514.6), juno: at('juno', 517.8), late: at('late', 519.4), rising: at('rising', 520.5), hiding: at('hiding', 521.5),
  heavy: at('heavy', 524.8), through: at('through', 528), further: at('further', 529), troop: at('troop', 532.1), railway: at('railway', 535),
  only: at('only', 537.5), sword: at('sword', 541.3), third: at('third', 542.2), ouistreham: at('ouistreham', 543.8), commandos: at('commandos', 545.5),
  lovat: at('lovat', 547), piper: at('piper', 549.2), millin: at('millin', 550), bagpipes: at('bagpipes', 551.5), marched: at('marched', 555),
  pegasus: at('pegasus', 558), afternoon: at('afternoon', 559.5),
};

// ---------------------------------------------------------------- maps
const NM = degCam(49.37, -0.74, 1.42);
const NCOL: Record<string, string> = { utah: '#8fb8ff', omaha: '#8fb8ff', gold: SALMON, juno: '#ffd36b', sword: SALMON };
const lineOf = (p: P, pts: number[][]) => pts.map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ');
const Beaches: React.FC<{ p: P; on: Record<string, number> }> = ({ p, on }) => (
  <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
    {Object.keys(NCOL).map((k) => <polyline key={k} points={lineOf(p, BEACHES[k as keyof typeof BEACHES] as number[][])} fill="none" stroke={(on[k] ?? 0) > 0 ? NCOL[k] : '#6b5a44'} strokeWidth={PX * 4} opacity={0.4 + 0.6 * (on[k] ?? 0)} />)}
  </svg>
);
const mid = (k: keyof typeof BEACHES) => { const a = BEACHES[k] as number[][]; return a[Math.floor(a.length / 2)] as [number, number]; };
const Hour = (t: number) => {
  const cam = geoKeys([[S4_T0, NM], [T.utah - 0.3, degCam(49.38, -1.0, 1.2)]], t);
  const on = { utah: ramp(t, T.six - 0.2), omaha: ramp(t, T.six - 0.1) };
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => (
        <>
          <Beaches p={p} on={on} />
          {(['utah', 'omaha'] as const).map((k, i) => <PixLabel key={k} x={p(...mid(k))[0]} y={p(...mid(k))[1]} a={ramp(t, T.six - 0.2 + i * 0.15)} text={k.toUpperCase()} sub="06:30" side="u" size={70} gap={140} color="#8fb8ff" />)}
        </>
      )}
    </MapView>
  );
};
// Utah: planned at Les Dunes de Varreville (Tare Green), landed near Exit 2 at La Grande Dune
const PLAN: [number, number] = [49.437, -1.219], LAND: [number, number] = [49.412, -1.18];
const UtahMap = (t: number) => {
  const cam = geoKeys([[T.utah - 0.3, degCam(49.43, -1.22, 0.36)], [T.lucky, degCam(49.425, -1.205, 0.3)]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const a = p(...PLAN), b = p(...LAND), sea0 = p(49.45, -1.12), sea1 = p(49.415, -1.1);
        return (
          <>
            <Beaches p={p} on={{ utah: 1 }} />
            <PixLabel x={a[0]} y={a[1]} a={ramp(t, T.utah)} text="PLANNED" sub="TARE GREEN" side="l" size={66} gap={110} />
            <PixArrow x0={sea0[0]} y0={sea0[1]} x1={sea1[0]} y1={sea1[1]} u={ramp(t, T.current - 0.1, 1)} color="#8fb8ff" w={PX * 5} />
            <PixLabel x={sea0[0]} y={sea0[1]} a={ramp(t, T.current)} text="CURRENT" side="u" size={58} dot={false} gap={40} color="#8fb8ff" />
            <Dash a={a} b={b} u={ramp(t, T.mile - 0.4, 1)} color={AMB} />
            <PixLabel x={b[0]} y={b[1]} a={ramp(t, T.south - 0.1)} text="WHERE THEY LANDED" sub="MORE THAN A MILE SOUTH" side="l" size={66} gap={110} color={AMB} />
          </>
        );
      }}
    </MapView>
  );
};
// Omaha: where the bombs fell
const OMAHA_CAM = degCam(49.355, -0.86, 0.34);
const BOMBS: [number, number][] = [[49.31, -0.92], [49.305, -0.86], [49.315, -0.8], [49.3, -0.9], [49.298, -0.83], [49.32, -0.88], [49.31, -0.84], [49.302, -0.95]];
const Burst: React.FC<{ x: number; y: number; a: number }> = ({ x, y, a }) => (a > 0 ? (
  <svg width={120} height={120} style={{ position: 'absolute', left: x - 60, top: y - 60, opacity: Math.round(a * 4) / 4 }} shapeRendering="crispEdges">
    {[[48, 0, 24, 120], [0, 48, 120, 24], [24, 24, 72, 72]].map(([x0, y0, w, h], i) => <rect key={i} x={x0} y={y0} width={w} height={h} fill={i === 2 ? '#ffd36b' : '#ff8a3a'} />)}
    <rect x={42} y={42} width={36} height={36} fill="#fff6e0" />
  </svg>
) : null);
const OmahaBombs = (t: number) => (
  <MapView cam={OMAHA_CAM} o={{ occ: 0 }}>
    {(p) => {
      const tg = p(49.37, -0.87);
      return (
        <>
          <Beaches p={p} on={{ omaha: 1 }} />
          <PixLabel x={p(...mid('omaha'))[0]} y={p(...mid('omaha'))[1]} a={1} text="OMAHA" side="u" size={66} gap={120} color="#8fb8ff" />
          <div style={{ position: 'absolute', left: tg[0] - 220, top: tg[1] - 80, width: 440, height: 160, border: `${PX}px dashed ${CRM}`, opacity: ramp(t, T.bombers) }} />
          <PixLabel x={tg[0] + 220} y={tg[1]} a={ramp(t, T.bombers + 0.2)} text="TARGET: THE BEACH DEFENCES" side="r" size={58} dot={false} gap={30} />
          {BOMBS.map(([la, lo], i) => { const [x, y] = p(la, lo); return <Burst key={i} x={x} y={y} a={ramp(t, T.inland - 1.3 + i * 0.12, 0.2)} />; })}
          <PixLabel x={p(49.3, -0.87)[0]} y={p(49.3, -0.87)[1]} a={ramp(t, T.inland - 0.2)} text="WHERE THE BOMBS FELL" sub="MILES INLAND" side="d" size={66} dot={false} gap={110} color={SALMON} />
        </>
      );
    }}
  </MapView>
);
// the British and Canadian beaches, an hour later because of the tide
const Brit = (t: number) => {
  const cam = geoKeys([[T.british - 0.3, degCam(49.32, -0.5, 0.8)], [T.gold, degCam(49.33, -0.55, 0.7)]], t);
  const on = { gold: ramp(t, T.hour - 0.2), juno: ramp(t, T.hour), sword: ramp(t, T.hour + 0.2) };
  const tm: Record<string, string> = { gold: '07:25', juno: '07:49', sword: '07:25' };
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => (
        <>
          <Beaches p={p} on={on} />
          {(['gold', 'juno', 'sword'] as const).map((k, i) => <PixLabel key={k} x={p(...mid(k))[0]} y={p(...mid(k))[1]} a={ramp(t, T.hour - 0.2 + i * 0.2)} text={k.toUpperCase()} sub={tm[k]} side="u" size={70} gap={130 + (i % 2) * 110} color={NCOL[k]} />)}
        </>
      )}
    </MapView>
  );
};
const BAYEUX: [number, number] = [49.2765, -0.7039];
const Bayeux = (t: number) => (
  <MapView cam={degCam(49.31, -0.66, 0.5)} o={{ occ: 0 }}>
    {(p) => (
      <>
        <Beaches p={p} on={{ gold: 1 }} />
        <PixLabel x={p(...mid('gold'))[0]} y={p(...mid('gold'))[1]} a={1} text="GOLD" side="u" size={66} gap={110} color={SALMON} />
        <PixArrow x0={p(49.335, -0.6)[0]} y0={p(49.335, -0.6)[1]} x1={p(49.285, -0.69)[0]} y1={p(49.285, -0.69)[1]} u={ramp(t, T.bayeux - 0.2, 0.9)} color={SALMON} w={PX * 6} />
        <PixLabel x={p(...BAYEUX)[0]} y={p(...BAYEUX)[1]} a={ramp(t, T.bayeux)} text="BAYEUX" sub={t > T.bayeux + 0.7 ? 'TAKEN 7 JUNE' : undefined} side="d" size={74} gap={60} color={t > T.bayeux + 0.7 ? '#7fe07a' : CRM} />
      </>
    )}
  </MapView>
);
// Juno: the deepest push inland and the railway (drawn through Caen, Bretteville-l'Orgueilleuse, Audrieu and Bayeux)
const RAIL: [number, number][] = [[49.176, -0.348], [49.19, -0.42], [49.211, -0.515], [49.207, -0.597], [49.238, -0.66], [49.268, -0.698]];
const JunoMap = (t: number) => {
  const cam = geoKeys([[T.through - 0.4, degCam(49.27, -0.47, 0.62)], [T.only + 1, degCam(49.26, -0.48, 0.56)]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const j = p(...mid('juno'));
        const tip = p(49.215, -0.505);
        return (
          <>
            <Beaches p={p} on={{ gold: 0.4, juno: 1, sword: 0.4 }} />
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0, opacity: ramp(t, T.railway - 1.2, 0.5) }}>
              <polyline points={lineOf(p, RAIL)} fill="none" stroke="#1a120c" strokeWidth={PX * 6} />
              <polyline points={lineOf(p, RAIL)} fill="none" stroke={CRM} strokeWidth={PX * 3} strokeDasharray={`${PX * 3} ${PX * 3}`} />
            </svg>
            <PixLabel x={j[0]} y={j[1]} a={1} text="JUNO" side="u" size={66} gap={110} color="#ffd36b" />
            <PixArrow x0={j[0]} y0={j[1] + 40} x1={tip[0]} y1={tip[1] - 40} u={ramp(t, T.further - 0.3, 1.6)} color="#ffd36b" w={PX * 7} />
            <PixLabel x={p(49.25, -0.63)[0]} y={p(49.25, -0.63)[1]} a={ramp(t, T.railway - 0.6)} text="CAEN-BAYEUX RAILWAY" sub="FINAL OBJECTIVE" side="u" size={62} dot={false} gap={10} />
            <PixLabel x={tip[0]} y={tip[1]} a={ramp(t, T.troop - 0.1)} text="ONE TROOP OF CANADIAN TANKS" side="r" size={60} gap={120} color="#ffd36b" />
          </>
        );
      }}
    </MapView>
  );
};
// Sword: the commandos march to Pegasus Bridge
const SwordMap = (late: boolean) => (t: number) => {
  const cam = late ? geoKeys([[T.marched - 0.3, degCam(49.27, -0.3, 0.36)], [S4_T1, degCam(49.265, -0.29, 0.32)]], t) : degCam(49.29, -0.3, 0.42);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const s = p(...mid('sword')), o = p(49.282, -0.25), pb = p(49.2422, -0.2744);
        return (
          <>
            <Beaches p={p} on={{ sword: 1 }} />
            <PixLabel x={s[0]} y={s[1]} a={1} text="SWORD" sub={late ? undefined : 'BRITISH 3RD DIVISION'} side="u" size={68} gap={120} color={SALMON} />
            <PixLabel x={o[0]} y={o[1]} a={late ? 1 : ramp(t, T.ouistreham - 0.1)} text="OUISTREHAM" side="r" size={60} gap={70} />
            {late ? (
              <>
                <PixArrow x0={s[0] + 60} y0={s[1] + 40} x1={pb[0] - 30} y1={pb[1] - 30} u={ramp(t, T.marched - 0.1, 2.2)} color={SALMON} w={PX * 6} />
                <PixLabel x={pb[0]} y={pb[1]} a={ramp(t, T.pegasus - 0.2)} text="PEGASUS BRIDGE" sub={t > T.afternoon - 0.2 ? 'EARLY AFTERNOON' : undefined} side="d" size={70} gap={80} color="#7fe07a" />
              </>
            ) : null}
          </>
        );
      }}
    </MapView>
  );
};

// ---------------------------------------------------------------- Omaha in section: sea, tidal flat with obstacles,
// shingle and a low sea wall, then the bluffs with the German positions looking down (heights exaggerated)
const S = (v: number) => Math.round(v / PX) * PX;
const Section = (mode: 'look' | 'shelter' | 'climb') => (t: number) => {
  const look = mode === 'look', shelter = mode === 'shelter', climb = mode === 'climb';
  const t0 = look ? T.curved : shelter ? T.hours : T.small;
  const ground = `0,${S(1500)} 1250,${S(1500)} 2250,${S(1380)} 2250,${S(1330)} 2330,${S(1330)} 2330,${S(1360)} 2700,${S(1340)} 2900,${S(1120)} 3080,${S(960)} 3220,${S(820)} 3840,${S(800)} 3840,2160 0,2160`;
  const bunkers: [number, number][] = [[3250, 790], [2960, 1060]];
  const men = shelter ? [2180, 2200, 2215, 2235] : [];
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(#2b3346 0%, #4b5466 55%, #6d6f72 100%)' }}>
      <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }} shapeRendering="crispEdges">
        <rect x={0} y={S(1470)} width={1400} height={700} fill="#2d4b63" />
        {[0, 1, 2, 3].map((i) => <rect key={i} x={S(120 + i * 300 + ((t * 40) % 60))} y={S(1470)} width={PX * 20} height={PX * 2} fill="#7da2bf" />)}
        <polygon points={ground} fill="#8c7a5a" />
        <polygon points={`2700,${S(1340)} 2900,${S(1120)} 3080,${S(960)} 3220,${S(820)} 3840,${S(800)} 3840,2160 2700,2160`} fill="#5d6a3e" />
        <rect x={2250} y={S(1330)} width={80} height={PX * 8} fill="#bfb7a4" />
        {[1350, 1550, 1750, 1950].map((x, i) => (
          <g key={i} stroke="#3a3530" strokeWidth={PX * 2}>
            <line x1={x - 24} y1={S(1470 - (x - 1250) * 0.12) - 10} x2={x + 24} y2={S(1470 - (x - 1250) * 0.12) - 60} />
            <line x1={x + 24} y1={S(1470 - (x - 1250) * 0.12) - 10} x2={x - 24} y2={S(1470 - (x - 1250) * 0.12) - 60} />
          </g>
        ))}
        {bunkers.map(([x, y], i) => <g key={i}><rect x={x - 60} y={y - 48} width={120} height={60} fill="#9a9a92" /><rect x={x - 54} y={y - 30} width={40} height={PX * 3} fill="#1a1a1a" /></g>)}
        {men.map((x, i) => <g key={i}><rect x={x} y={S(1330) - 36} width={PX * 3} height={36} fill="#3f4a2c" /><rect x={x} y={S(1330) - 48} width={PX * 3} height={PX * 2} fill="#56603a" /></g>)}
      </svg>
      {/* lines of fire from the bluffs down onto the beach */}
      {look || shelter ? (
        <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0, opacity: ramp(t, look ? T.defenders : t0, 0.4) }}>
          {bunkers.flatMap(([x, y], i) => [1500, 1900, 2350].map((tx, k) => <line key={`${i}-${k}`} x1={x - 60} y1={y - 20} x2={tx} y2={S(1450 - (tx - 1250) * 0.1)} stroke={RED} strokeWidth={PX * 2} strokeDasharray={`${PX * 4} ${PX * 4}`} opacity={0.85} />))}
        </svg>
      ) : null}
      {climb ? (
        <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
          {[[2720, 1300, 2880, 1110], [2900, 1100, 3060, 940], [3080, 930, 3180, 830]].map(([x0, y0, x1, y1], i) => {
            const u = ease((t - T.climbing - i * 0.5) / 0.6);
            return u > 0 ? <line key={i} x1={x0} y1={y0} x2={x0 + (x1 - x0) * u} y2={y0 + (y1 - y0) * u} stroke="#8fb8ff" strokeWidth={PX * 5} /> : null;
          })}
        </svg>
      ) : null}
      <PixLabel x={3100} y={820} a={look ? ramp(t, T.bluffs - 0.1) : 1} text="BLUFFS" sub="OVER 100 FT HIGH" side="u" size={70} gap={160} />
      <PixLabel x={2960} y={1010} a={look ? ramp(t, T.defenders) : 1} text="GERMAN POSITIONS" side="l" size={60} gap={140} color={SALMON} />
      <PixLabel x={1650} y={1420} a={look ? ramp(t, T.curved + 0.6) : 1} text="BEACH OBSTACLES" side="d" size={58} gap={140} />
      <PixLabel x={2290} y={1330} a={shelter ? ramp(t, T.wall - 0.2) : look ? 0 : 1} text="LOW SEA WALL" side="d" size={62} gap={190} color={AMB} />
      {climb ? <PixLabel x={2900} y={1110} a={ramp(t, T.climbing)} text="SMALL GROUPS CLIMB" sub="BETWEEN THE STRONGPOINTS" side="r" size={64} gap={220} color="#8fb8ff" /> : null}
      <div style={{ position: 'absolute', left: 90, bottom: 70, fontFamily: FONT, fontSize: 40, color: CRM, opacity: 0.7 }}>{pixText('OMAHA BEACH IN SECTION · HEIGHTS EXAGGERATED', 40)}</div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- pixel frames reused: Omaha's bluffs from the sea (bomb)
// and the rising tide over the obstacles (tide)
const BombView: React.FC<{ t: number; f0: number; rate: number; cx: number; cy: number; z: number }> = ({ t, f0, rate, cx, cy, z }) => {
  const s = 8 * z, f = Math.min(257, Math.max(0, Math.floor(f0 + t * rate)));
  const x = Math.min(640 - 480 / z / 2, Math.max(480 / z / 2, cx)), y = Math.min(270 - 270 / z / 2, Math.max(270 / z / 2, cy));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/bomb/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: Math.round(1920 - x * s), top: Math.round(1080 - y * s), width: 640 * s, height: 270 * s, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
const TideHigh = (t: number) => {
  const f = Math.min(587, Math.max(0, Math.round(300 + (t - T.rising + 0.3) * 40)));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/tide/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: -320, top: 0, width: 4480, height: 2160, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};

const SHOTS: DShot[] = [
  { t0: 0, el: Hour },
  { t0: T.utah - 0.3, fade: 0.4, el: UtahMap },
  { t0: T.lucky - 0.3, fade: 0.35, el: (t) => <Ph n="utah" t={t} keys={[[T.lucky - 0.3, cover('utah', 1, 0.5, 0.4)], [T.brigadier, cover('utah', 1.2, 0.55, 0.45)]]} /> },
  { t0: T.brigadier - 0.3, fade: 0.35, el: (t) => <Ph n="roosevelt" t={t} keys={[[T.brigadier - 0.3, cover('roosevelt', 1, 0.5, 0.17)], [T.fewest, cover('roosevelt', 1.2, 0.5, 0.14)]]} /> },
  { t0: T.fewest - 0.3, fade: 0.35, el: (t) => <Ph n="utah_wall" t={t} keys={[[T.fewest - 0.3, cover('utah_wall', 1)], [T.omaha, cover('utah_wall', 1.15)]]} /> },
  { t0: T.omaha - 0.3, fade: 0.4, el: (t) => <BombView t={t - T.omaha} f0={0} rate={6} cx={250 + (t - T.omaha) * 8} cy={124} z={1.06} /> },
  { t0: T.curved + 0.3, fade: 0.4, el: Section('look') },
  { t0: T.bombers - 0.3, fade: 0.4, el: OmahaBombs },
  { t0: T.twentynine - 0.3, fade: 0.35, el: (t) => <Ph n="dd_utah" t={t} keys={[[T.twentynine - 0.3, cover('dd_utah', 1.15, 0.45, 0.4)], [T.wave, cover('dd_utah', 1.4, 0.4, 0.4)]]} /> },
  { t0: T.wave - 0.3, fade: 0.35, el: (t) => <Ph n="approach_omaha" t={t} keys={[[T.wave - 0.3, cover('approach_omaha', 1)], [T.cover, cover('approach_omaha', 1.2)]]} /> },
  { t0: T.cover - 0.6, fade: 0.35, el: (t) => <Ph n="jaws" t={t} keys={[[T.cover - 0.6, cover('jaws', 1.05)], [T.hours, cover('jaws', 1.25, 0.52, 0.56)]]} /> },
  { t0: T.hours - 0.3, fade: 0.4, el: Section('shelter') },
  { t0: T.watching - 0.3, fade: 0.35, el: (t) => (
    <Ph n="bradley" t={t} keys={[[T.watching - 0.3, cover('bradley', 1, 0.5, 0.35)], [T.small, cover('bradley', 1.3, 0.4, 0.3)]]}>
      {(p) => <PixLabel x={p(455, 200)[0]} y={p(455, 200)[1]} a={ramp(t, T.bradley - 0.2)} text="BRADLEY" side="u" size={64} gap={60} color={AMB} />}
    </Ph>
  ) },
  { t0: T.small - 0.3, fade: 0.4, el: Section('climb') },
  { t0: T.destroyers - 0.3, fade: 0.4, el: (t) => <BombView t={t - T.destroyers} f0={150} rate={14} cx={318} cy={122} z={1.55} /> },
  { t0: T.nightfall - 0.3, fade: 0.35, el: (t) => <Ph n="omaha_e1" t={t} keys={[[T.nightfall - 0.3, cover('omaha_e1', 1)], [T.british, cover('omaha_e1', 1.2, 0.5, 0.6)]]} /> },
  { t0: T.british - 0.3, fade: 0.4, el: Brit },
  { t0: T.gold - 0.3, fade: 0.35, el: (t) => <Ph n="gold_47rm" t={t} keys={[[T.gold - 0.3, cover('gold_47rm', 1)], [T.hobarts, cover('gold_47rm', 1.15)]]} /> },
  { t0: T.beat - 0.4, fade: 0.35, el: (t) => <Ph n="crab" t={t} keys={[[T.beat - 0.4, cover('crab', 1)], [T.carpets, cover('crab', 1.15)]]} /> },
  { t0: T.carpets - 0.4, fade: 0.35, el: (t) => <Ph n="bobbin" t={t} keys={[[T.carpets - 0.4, cover('bobbin', 1, 0.5, 0.45)], [T.bridges, cover('bobbin', 1.1, 0.5, 0.45)]]} /> },
  { t0: T.bridges - 0.6, fade: 0.35, el: (t) => <Ph n="box_girder" t={t} keys={[[T.bridges - 0.6, cover('box_girder', 1)], [T.bayeux, cover('box_girder', 1.2, 0.45, 0.4)]]} /> },
  { t0: T.bayeux - 0.4, fade: 0.4, el: Bayeux },
  { t0: T.juno - 0.3, fade: 0.35, el: (t) => <Ph n="juno_lca" t={t} keys={[[T.juno - 0.3, cover('juno_lca', 1)], [T.rising, cover('juno_lca', 1.15, 0.5, 0.6)]]} /> },
  { t0: T.rising - 0.3, fade: 0.4, el: TideHigh },
  { t0: T.heavy - 0.4, fade: 0.35, el: (t) => <Ph n="juno_nan" t={t} keys={[[T.heavy - 0.4, cover('juno_nan', 1)], [T.through, cover('juno_nan', 1.2, 0.45, 0.5)]]} /> },
  { t0: T.through - 0.4, fade: 0.4, el: JunoMap },
  { t0: T.sword - 0.3, fade: 0.4, el: SwordMap(false) },
  { t0: T.commandos - 0.3, fade: 0.35, el: (t) => (
    <Ph n="sword_lovat" t={t} keys={[[T.commandos - 0.3, cover('sword_lovat', 1, 0.5, 0.35)], [T.marched, cover('sword_lovat', 1.15, 0.55, 0.4)]]}>
      {(p) => (
        <>
          <PixLabel x={p(412, 700)[0]} y={p(412, 700)[1]} a={ramp(t, T.lovat - 0.1)} text="LORD LOVAT" side="u" size={64} gap={180} />
          <PixLabel x={p(820, 600)[0]} y={p(820, 600)[1]} a={ramp(t, T.millin - 0.1)} text="PIPER BILL MILLIN" side="r" size={64} gap={140} color={AMB} />
        </>
      )}
    </Ph>
  ) },
  { t0: T.marched - 0.3, fade: 0.4, el: SwordMap(true) },
];

export const DDaySec4Layers: React.FC<{ t: number }> = ({ t }) => {
  const notes: NoteT[] = [
    { text: 'H-HOUR · US BEACHES', t0: T.first + 0.4, t1: T.utah - 0.4, kind: 'pill' },
    { text: 'A LUCKY MISTAKE', t0: T.lucky - 0.1, t1: T.defences - 0.2, kind: 'title' },
    { text: 'WEAKER DEFENCES: ONE STRONGPOINT, NOT TWO', t0: T.defences - 0.1, t1: T.brigadier - 0.4, kind: 'sub' },
    { text: '"WE\'LL START THE WAR FROM RIGHT HERE"', t0: T.decided - 0.2, t1: T.fewest - 0.4, kind: 'sub' },
    { text: 'ALMOST EVERYTHING WENT WRONG', t0: T.almost - 0.1, t1: T.bombers - 0.4, kind: 'title' },
    { text: 'BOMBERS ABOVE CLOUD', t0: T.bombers + 0.6, t1: T.inland - 0.3, kind: 'pill' },
    { text: "'SWIMMING' DD TANKS", t0: T.twentynine - 0.1, t1: T.wave - 0.4, kind: 'pill' },
    { text: 'THE FIRST WAVE', t0: T.wave - 0.1, t1: T.cover - 0.6, kind: 'pill' },
    { text: 'ALMOST NO COVER', t0: T.cover - 0.2, t1: T.hours - 0.4, kind: 'title' },
    { text: 'USS AUGUSTA · PHOTO 8 JUNE 1944', t0: T.watching + 0.2, t1: T.pulling - 0.3, kind: 'pill' },
    { text: 'CONSIDERED PULLING OUT', t0: T.pulling - 0.1, t1: T.small - 0.4, kind: 'title' },
    { text: 'DESTROYERS SCRAPED THE BOTTOM', t0: T.scraped - 0.2, t1: T.nightfall - 0.4, kind: 'title' },
    { text: 'BY NIGHTFALL: TWO SMALL FOOTHOLDS', t0: T.nightfall, t1: T.cost - 0.3, kind: 'title' },
    { text: 'BRITISH & CANADIAN BEACHES', t0: T.british, t1: T.gold - 0.5, kind: 'pill' },
    { text: 'LATER TIDE · ABOUT AN HOUR LATER', t0: T.hour - 0.1, t1: T.gold - 0.5, kind: 'sub' },
    { text: "HOBART'S FUNNIES", t0: T.hobarts - 0.1, t1: T.beat - 0.5, kind: 'title' },
    { text: 'FLAIL: CHAINS BEAT THE GROUND', t0: T.beat - 0.2, t1: T.carpets - 0.5, kind: 'title' },
    { text: 'BOBBIN: A CARPET OVER SOFT SAND', t0: T.carpets - 0.2, t1: T.bridges - 0.7, kind: 'title' },
    { text: 'A BRIDGE ON A TANK', t0: T.bridges - 0.4, t1: T.bayeux - 0.6, kind: 'title' },
    { text: 'RISING TIDE HIDES THE OBSTACLES', t0: T.rising - 0.1, t1: T.heavy - 0.5, kind: 'title' },
    { text: 'FURTHEST INLAND OF ANY FORCE', t0: T.further, t1: T.troop - 0.3, kind: 'pill' },
    { text: 'THE ONLY UNIT KNOWN TO REACH ITS FINAL OBJECTIVE', t0: T.only - 0.1, t1: T.sword - 0.5, kind: 'sub' },
    { text: 'SWORD', t0: T.sword, t1: T.commandos - 0.4, kind: 'pill' },
  ];
  return (
    <>
      <DocShots t={t} shots={SHOTS} />
      {t >= T.fewest - 0.3 && t < T.omaha - 0.3 ? (
        <>
          <Counter t={t} t0={T.two - 0.2} t1={T.two + 1} to={197} label="CASUALTIES AT UTAH" sub="4TH INFANTRY DIVISION" x={200} y={1000} />
          <Counter t={t} t0={T.twentyone - 0.2} t1={T.twentyone + 1} to={21000} label="MEN LANDED" x={1900} y={1000} color={AMB} />
        </>
      ) : null}
      {t >= T.twentynine - 0.3 && t < T.wave - 0.3 ? <Counter t={t} t0={T.sank - 0.3} t1={T.sank + 0.6} to={27} suffix=" OF 29" label="DD TANKS SANK" sub="741ST TANK BATTALION" x={200} y={1080} color={SALMON} /> : null}
      {t >= T.nightfall - 0.3 && t < T.british - 0.3 ? <Counter t={t} t0={T.cost} t1={T.casualties + 0.4} to={2400} prefix="ABOUT " label="AMERICAN CASUALTIES AT OMAHA" sub="KILLED, WOUNDED AND MISSING" x={200} y={1080} /> : null}
      <Strap name="BRIG. GEN. THEODORE ROOSEVELT JR." role="4TH INFANTRY DIVISION · SON OF PRESIDENT THEODORE ROOSEVELT" a={win(t, T.brigadier + 0.2, T.decided - 0.4, 0.4)} />
      <Strap name="LT. GEN. OMAR BRADLEY" role="COMMANDER, US FIRST ARMY" a={win(t, T.bradley - 0.2, T.pulling - 0.3, 0.4)} />
      <Strap name="MAJ. GEN. PERCY HOBART" role="79TH ARMOURED DIVISION" a={win(t, T.general - 0.1, T.beat - 0.5, 0.4)} />
      <Heading t={t - S4_T0} chapter={4} title="THE BEACHES" />
      <Notes t={t} notes={notes} />
      <Caption t={t} chunks={chunks} />
    </>
  );
};

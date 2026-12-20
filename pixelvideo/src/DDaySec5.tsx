// D-Day, section 5 (dday.json 561.1-697.2 s): the German reaction, the end of the day and the cost, the Mulberry
// harbours, what came next, the takeaway and the end card.
// Sources checked (Wikipedia and its citations): Normandy landings (Rommel home for his wife's birthday; panzer
// formations only on Hitler's direct orders, Hitler asleep and his staff would not wake him; 192nd Panzergrenadier
// Regiment through the Juno-Sword gap to the coast at Lion-sur-Mer by 20:00, withdrawn as the 6th Airlanding
// Brigade's gliders came in; nearly 160,000 landed (Ellis: over 156,000); Allied casualties at least 10,000 with 4,414
// confirmed dead; German 4,000-9,000); Operation Tonga (Operation Mallard at 21:00); Mulberry harbour (Mulberry A
// at Omaha wrecked by the storm of 19-22 June; Mulberry B at Arromanches in use for months; blockships and concrete
// caissons); Liberation of Paris (25 August 1944).
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import BEACHES from './dd/beaches.json';
import { Heading, NoteT, Notes, Caption, EndCard } from './Overlay';
import { Strap, DocShots, DShot } from './doc/engine';
import { PixLabel, PixArrow, geoKeys } from './doc/geomap';
import { degCam } from './dd/map';
import { chunks, at, PX, AMB, CRM, RED, SALMON, ramp, win, ease, MapView, List, Calendar, Flow, Counter, Stamp, Ph, cover, P, FONT, hasPhoto } from './dd/doc';
import { pixText } from './pixnum';

export const S5_T0 = 561.1, S5_T1 = 697.2;

const T = {
  side: at('side', 561.5), relax: at('relax', 563.5), rommel: at('rommel', 565), birthday: at('birthday', 567), sixth: at('sixth', 568.3),
  reserve: at('reserve', 571.3), hitlers: at('hitlers', 572.8), hitler: at('hitler', 575.5), staff: at('staff', 576.7),
  evening: at('evening', 579.8), division: at('division', 581.5), gap: at('gap', 582.5), coast: at('coast', 585), pulled: at('pulled', 586.6),
  gliders: at('gliders', 589.3), head: at('head', 590.6),
  midnight: at('midnight', 592.5), hundred: at('hundred', 593.4), crossed: at('crossed', 595.5), none: at('none', 597.8), targets: at('targets', 599),
  caen: at('caen', 601.3), month: at('month', 605.5), ten: at('ten', 607.3), killed: at('killed', 609.2), four: at('four', 613),
  dead: at('dead', 614.8), german: at('german', 616), between: at('between', 617.8),
  now: at('now', 621.4), harbours: at('harbours', 622), concrete: at('concrete', 624.2), building: at('building', 626.8), towed: at('towed', 627.6),
  sunk: at('sunk', 629.4), old: at('old', 631.8), breakwaters: at('breakwaters', 633.5), inside: at('inside', 635.5), floating: at('floating', 636.1),
  rose: at('rose', 638.5), unload: at('unload', 640.6), two: at('two', 644), american: at('american', 645), storm: at('storm', 647.5),
  weeks: at('weeks', 648.4), british: at('british', 649.6), arromanches: at('arromanches', 651), months: at('months', 652.3),
  blocks: at('blocks', 653.8), today: at('today', 655.3),
  germans: at('germans', 656.8), hedgerows: at('hedgerows', 658.2), end: at('end', 661.3), broke: at('broke', 662.8), august: at('august', 664.5),
  trapped: at('trapped', 667), falaise: at('falaise', 668.5), twentyfifth: at('twenty-fifth', 670), paris: at('paris', 672.6),
  less: at('less', 674.2), germany: at('germany', 676.5),
  worked: at('worked', 679), planning: at('planning', 680.6), brilliant: at('brilliant', 681.5), short: at('short', 682.6),
  end2: at('end', 685.1), men: at('men', 686.8), plan: at('plan', 689.3), enjoyed: at('enjoyed', 691.4),
};

// ---------------------------------------------------------------- the German reaction
const Rommel = (t: number) => <Ph n="rommel21" t={t} keys={[[S5_T0, cover('rommel21', 1, 0.5, 0.4)], [T.birthday, cover('rommel21', 1.2, 0.55, 0.35)]]} />;
const Cal = (t: number) => (
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #232733 0%, #0e1016 70%, #07080b 100%)' }}>
    <Calendar x={1920 - 590} y={330} a={ramp(t, T.birthday - 0.4, 0.3)} title="JUNE 1944" first={3} days={30} marks={{ 6: { a: ramp(t, T.sixth - 0.1, 0.3), color: SALMON } }} />
    <PixLabel x={1920 - 620} y={745} a={ramp(t, T.sixth + 0.2)} text="6 JUNE: HIS WIFE'S BIRTHDAY" sub="D-DAY" side="l" size={64} dot={false} gap={0} color={SALMON} />
  </AbsoluteFill>
);
const Orders = (t: number) => (
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #232733 0%, #0e1016 70%, #07080b 100%)' }}>
    <Flow t={t} y={720} items={[[T.reserve - 0.1, 'PANZER RESERVES', 'READY TO STRIKE'], [T.hitlers - 0.1, "ONLY ON HITLER'S ORDERS"], [T.hitler - 0.1, 'HITLER ASLEEP', "STAFF WOULDN'T WAKE HIM"]]} />
  </AbsoluteFill>
);
// the panzer thrust through the Juno-Sword gap, and the gliders of Operation Mallard (21:00) over its head
const LION: [number, number] = [49.3, -0.318];
const Glider: React.FC<{ x: number; y: number; a: number }> = ({ x, y, a }) => (a > 0 ? (
  <svg width={150} height={60} style={{ position: 'absolute', left: x - 75, top: y - 30, opacity: Math.round(a * 4) / 4 }} shapeRendering="crispEdges">
    <rect x={0} y={24} width={150} height={12} fill={CRM} /><rect x={60} y={6} width={24} height={48} fill={CRM} /><rect x={66} y={0} width={12} height={60} fill="#cfc6b0" />
  </svg>
) : null);
const Panzer = (t: number) => {
  const cam = geoKeys([[T.evening - 0.3, degCam(49.235, -0.36, 0.6)], [T.gliders, degCam(49.24, -0.33, 0.54)]], t);
  const back = ramp(t, T.pulled, 1.2);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const a0 = p(49.19, -0.39), a1 = p(...LION);
        const tip: [number, number] = [a0[0] + (a1[0] - a0[0]) * (1 - back * 0.75), a0[1] + (a1[1] - a0[1]) * (1 - back * 0.75)];
        return (
          <>
            <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
              {(['juno', 'sword'] as const).map((k) => <polyline key={k} points={(BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ')} fill="none" stroke={k === 'juno' ? '#ffd36b' : SALMON} strokeWidth={PX * 4} />)}
            </svg>
            <PixLabel x={p(49.338, -0.42)[0]} y={p(49.338, -0.42)[1]} a={1} text="JUNO" side="d" size={60} dot={false} gap={30} color="#ffd36b" />
            <PixLabel x={p(49.288, -0.262)[0]} y={p(49.288, -0.262)[1]} a={1} text="SWORD" side="d" size={60} dot={false} gap={40} color={SALMON} />
            <PixLabel x={p(49.312, -0.36)[0]} y={p(49.312, -0.36)[1]} a={win(t, T.gap - 0.2, T.coast - 0.2)} text="THE GAP" side="u" size={62} dot={false} gap={20} color={AMB} />
            <PixArrow x0={a0[0]} y0={a0[1]} x1={tip[0]} y1={tip[1]} u={ramp(t, T.division - 0.2, 2.6)} color={RED} w={PX * 7} />
            <PixLabel x={a0[0]} y={a0[1]} a={ramp(t, T.division - 0.2)} text="21ST PANZER DIVISION" side="l" size={62} gap={40} color={SALMON} dot={false} />
            <PixLabel x={a1[0]} y={a1[1]} a={win(t, T.coast - 0.1, T.pulled + 0.6)} text="LION-SUR-MER" sub="BY 20:00" side="u" size={62} gap={110} color={SALMON} />
            {Array.from({ length: 12 }, (_, i) => {
              const u = ease((t - T.two - (i % 6) * 0.25) / 2.4);
              const x0 = 1200 + (i % 6) * 260, y0 = -100 - Math.floor(i / 6) * 120;
              const [x1, y1] = p(49.235 - (i % 3) * 0.01, -0.245 - Math.floor(i / 3) * 0.012);
              return <Glider key={i} x={x0 + (x1 - x0) * u} y={y0 + (y1 - y0) * u} a={ramp(t, T.two - 0.4 + (i % 6) * 0.25, 0.2)} />;
            })}
            <PixLabel x={p(49.23, -0.25)[0]} y={p(49.23, -0.25)[1]} a={ramp(t, T.gliders + 0.2)} text="GLIDERS LAND · 21:00" side="d" size={62} gap={110} dot={false} />
          </>
        );
      }}
    </MapView>
  );
};

// ---------------------------------------------------------------- the end of the day
const NM = degCam(49.3, -0.74, 1.42);
const DayEnd = (t: number) => (
  <MapView cam={geoKeys([[T.midnight - 0.3, NM], [T.caen + 0.2, degCam(49.25, -0.6, 1.1)]], t)} o={{ occ: 0 }}>
    {(p) => {
      const caen = p(49.182, -0.37);
      return (
        <>
          <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
            {(['utah', 'omaha', 'gold', 'juno', 'sword'] as const).map((k) => <polyline key={k} points={(BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ')} fill="none" stroke={k === 'utah' || k === 'omaha' ? '#8fb8ff' : k === 'juno' ? '#ffd36b' : SALMON} strokeWidth={PX * 4} />)}
          </svg>
          <PixLabel x={caen[0]} y={caen[1]} a={ramp(t, T.caen - 0.1)} text="CAEN" sub="A DAY-ONE TARGET" side="d" size={74} gap={60} color={SALMON} />
        </>
      );
    }}
  </MapView>
);
const Caen = (t: number) => <Ph n="caen" t={t} keys={[[T.month - 0.8, cover('caen', 1)], [T.ten, cover('caen', 1.15)]]} />;
const Cost = (t: number) => (
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, #232733 0%, #0e1016 70%, #07080b 100%)' }}>
    <Counter t={t} t0={T.ten - 0.1} t1={T.ten + 1.2} to={10000} suffix="+" label="ALLIED KILLED, WOUNDED OR MISSING" x={240} y={380} />
    <Counter t={t} t0={T.four - 0.1} t1={T.four + 1.2} to={4414} label="CONFIRMED ALLIED DEAD" sub="NATIONAL D-DAY MEMORIAL RESEARCH" x={240} y={1060} color={SALMON} />
    {(() => { const a = Math.round(ramp(t, T.german - 0.2, 0.3) * 4) / 4; return a > 0 ? (
      <div style={{ position: 'absolute', left: 2120, top: 380, opacity: a, background: 'rgba(8,8,18,0.88)', border: `${PX}px solid #9a9a92`, padding: `${PX * 6}px ${PX * 10}px ${PX * 7}px`, fontFamily: FONT, color: CRM }}>
        <div style={{ fontSize: 190, fontWeight: 700 }}>{pixText(t > T.between - 0.1 ? '4,000-9,000' : '?', 190)}</div>
        <div style={{ fontSize: 66, fontWeight: 600 }}>{pixText('GERMAN CASUALTIES', 66)}</div>
        <div style={{ fontSize: 50, color: AMB, marginTop: PX * 3 }}>{pixText('ESTIMATED', 50)}</div>
      </div>
    ) : null; })()}
  </AbsoluteFill>
);

// ---------------------------------------------------------------- the Mulberry harbour, top down and in section
const Q = (v: number) => Math.round(v / PX) * PX;
const Harbour = (t: number) => {
  const nb = 12;
  return (
    <AbsoluteFill style={{ background: '#24435c' }}>
      <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }} shapeRendering="crispEdges">
        {Array.from({ length: 14 }, (_, i) => <rect key={i} x={Q((i * 397 + t * 30) % 3840)} y={Q(200 + ((i * 157) % 1300))} width={PX * 16} height={PX * 2} fill="#3d6585" />)}
        <rect x={0} y={1680} width={3840} height={120} fill="#c9b98f" />
        <rect x={0} y={1800} width={3840} height={360} fill="#5d6a3e" />
        {/* the concrete caissons, sunk in a line */}
        {Array.from({ length: nb }, (_, i) => {
          const a = ramp(t, T.concrete - 0.2 + i * ((T.breakwaters - T.concrete - 3) / nb), 0.2);
          const x = 700 + i * 200, y = Q(560 + Math.pow((i - nb / 2) / nb, 2) * 500);
          return a > 0 ? <rect key={i} x={x} y={y} width={180} height={90} fill="#b8b4a8" stroke="#1a120c" strokeWidth={PX} opacity={Math.round(a * 4) / 4} /> : null;
        })}
        {/* blockships at the ends */}
        {[[260, 760], [440, 700], [3240, 700], [3420, 760]].map(([x, y], i) => {
          const a = ramp(t, T.old - 0.1 + i * 0.25, 0.25);
          return a > 0 ? <g key={i} opacity={Math.round(a * 4) / 4}><rect x={x} y={y} width={200} height={56} fill="#4a4a4e" stroke="#1a120c" strokeWidth={PX} /><rect x={x + 70} y={y + 12} width={50} height={32} fill="#6a6a70" /></g> : null;
        })}
        {/* floating roadways out to the pierheads */}
        {[1450, 1900, 2350].map((x, i) => {
          const u = ease((t - T.floating - i * 0.3) / 1.4);
          const y0 = 1680, y1 = 980, ye = y0 + (y1 - y0) * u;
          return u > 0 ? (
            <g key={i}>
              <rect x={x} y={Q(ye)} width={PX * 6} height={Q(y0 - ye)} fill="#8e8a80" />
              {Array.from({ length: Math.floor((y0 - ye) / 60) }, (_, k) => <rect key={k} x={x - PX * 2} y={y0 - 60 * (k + 1)} width={PX * 10} height={PX * 3} fill="#5f5b52" />)}
              {u >= 1 ? <rect x={x - 90} y={y1 - 70} width={216} height={80} fill="#a8a49a" stroke="#1a120c" strokeWidth={PX} /> : null}
            </g>
          ) : null;
        })}
      </svg>
      <PixLabel x={1900} y={560} a={ramp(t, T.concrete + 0.2)} text="CONCRETE CAISSONS" sub="EACH THE SIZE OF A BUILDING" side="u" size={68} gap={60} dot={false} />
      <PixLabel x={540} y={760} a={ramp(t, T.old + 0.2)} text="BLOCKSHIPS" side="d" size={62} gap={110} dot={false} />
      <PixLabel x={2350} y={980} a={ramp(t, T.floating + 1.5)} text="PIERHEADS" side="r" size={62} gap={180} dot={false} />
      <PixLabel x={1900} y={1350} a={ramp(t, T.floating + 0.6)} text="FLOATING ROADWAYS" side="r" size={62} gap={80} dot={false} color={AMB} />
      <PixLabel x={300} y={1740} a={ramp(t, T.concrete)} text="THE BEACH" side="r" size={56} gap={0} dot={false} />
    </AbsoluteFill>
  );
};
const TideSection = (t: number) => {
  const tide = Math.sin((t - T.rose) * 1.6) * 130;
  const sea = Q(1300 - tide);
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(#5e7488, #9aaab4)' }}>
      <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }} shapeRendering="crispEdges">
        <rect x={0} y={sea} width={3840} height={2160 - sea} fill="#2d4b63" />
        <polygon points={`0,${Q(1620)} 3840,${Q(1980)} 3840,2160 0,2160`} fill="#8c7a5a" />
        {/* pierhead: platform on legs resting on the sea bed, riding up and down with the water */}
        {[2700, 3300].map((x) => <rect key={x} x={x} y={Q(sea - 320)} width={PX * 5} height={Q(2160 - sea + 320)} fill="#55524c" />)}
        <rect x={2620} y={Q(sea - 120)} width={820} height={90} fill="#a8a49a" stroke="#1a120c" strokeWidth={PX} />
        {/* the roadway floats on pontoons from the shore to the pierhead */}
        {Array.from({ length: 5 }, (_, k) => {
          const x = 420 + k * 440, bed = Q(1620 + (x / 3840) * 360);
          const y = Math.min(sea - 30, bed - 70);
          return <g key={k}><rect x={x} y={Q(y)} width={220} height={60} fill="#4f4c46" /><rect x={x - 110} y={Q(y - 24)} width={440} height={PX * 4} fill="#8e8a80" /></g>;
        })}
        <rect x={2700} y={Q(sea - 330)} width={500} height={210} fill="#5b6470" />
        <rect x={2760} y={Q(sea - 420)} width={140} height={90} fill="#5b6470" />
      </svg>
      <PixLabel x={1300} y={Q(sea - 90)} a={ramp(t, T.rose - 0.4)} text="ROADWAY ON FLOATING PONTOONS" side="u" size={64} gap={120} dot={false} />
      <PixLabel x={3030} y={Q(sea - 120)} a={ramp(t, T.rose)} text="PIERHEAD RISES AND FALLS" sub="ON LEGS" side="d" size={62} gap={160} dot={false} color={AMB} />
      <PixLabel x={3000} y={Q(sea - 330)} a={ramp(t, T.unload - 0.2)} text="SHIPS UNLOAD AT ANY TIDE" side="u" size={62} gap={110} dot={false} />
    </AbsoluteFill>
  );
};
const Two = (t: number) => (
  <MapView cam={degCam(49.36, -0.75, 0.65)} o={{ occ: 0 }}>
    {(p) => {
      const a = p(49.372, -0.875), b = p(49.348, -0.62);
      return (
        <>
          <PixLabel x={a[0]} y={a[1]} a={ramp(t, T.american - 0.1)} text="MULBERRY A" sub="OMAHA · US" side="u" size={70} gap={150} color="#8fb8ff" />
          <Stamp x={a[0]} y={a[1] + 160} a={ramp(t, T.storm + 0.2, 0.35)} text="WRECKED 19-22 JUNE" size={84} />
          <PixLabel x={b[0]} y={b[1]} a={ramp(t, T.british - 0.1)} text="MULBERRY B" sub="ARROMANCHES · BRITISH" side="u" size={70} gap={150} color={SALMON} />
          <PixLabel x={b[0]} y={b[1]} a={ramp(t, T.months - 0.2)} text="IN USE FOR MONTHS" side="d" size={62} gap={110} dot={false} color="#7fe07a" />
        </>
      );
    }}
  </MapView>
);

// ---------------------------------------------------------------- what came next: Normandy to Paris
const France = (t: number) => {
  const cam = geoKeys([[T.end - 0.4, degCam(49.0, -0.4, 3.2)], [T.trapped, degCam(48.95, 0.1, 3.4)], [T.twentyfifth, degCam(48.95, 0.8, 4.6)]], t);
  return (
    <MapView cam={cam} o={{ occ: 0 }}>
      {(p) => {
        const sl = p(49.116, -1.09), av = p(48.684, -1.357), fa = p(48.893, -0.194), pa = p(48.857, 2.352);
        const pin = (x: number, y: number, a: number, c: string) => (a > 0 ? <div style={{ position: 'absolute', left: x - 30, top: y - 30, width: 60, height: 60, background: c, border: `${PX}px solid #1a120c`, opacity: Math.round(a * 4) / 4 }} /> : null);
        return (
          <>
            <PixArrow x0={sl[0]} y0={sl[1]} x1={av[0]} y1={av[1]} u={ramp(t, T.broke - 0.3, 1.2)} color="#8fb8ff" w={PX * 7} />
            <PixLabel x={sl[0]} y={sl[1]} a={ramp(t, T.end)} text="BREAKOUT" sub="END OF JULY" side="r" size={62} gap={80} color="#8fb8ff" />
            <PixArrow x0={av[0] + 40} y0={av[1]} x1={fa[0] - 20} y1={fa[1] + 60} u={ramp(t, T.august - 0.2, 1.4)} color="#8fb8ff" w={PX * 6} />
            <PixArrow x0={p(49.15, -0.35)[0]} y0={p(49.15, -0.35)[1]} x1={fa[0]} y1={fa[1] - 50} u={ramp(t, T.august, 1.2)} color={SALMON} w={PX * 6} />
            {pin(fa[0], fa[1], ramp(t, T.trapped - 0.1), RED)}
            <PixLabel x={fa[0]} y={fa[1]} a={ramp(t, T.falaise - 0.1)} text="FALAISE POCKET" sub="AUGUST 1944" side="r" size={64} gap={70} color={SALMON} />
            {pin(pa[0], pa[1], ramp(t, T.twentyfifth), '#7fe07a')}
            <PixLabel x={pa[0]} y={pa[1]} a={ramp(t, T.twentyfifth + 0.1)} text="PARIS" sub="LIBERATED 25 AUGUST 1944" side="u" size={76} gap={90} color="#7fe07a" />
          </>
        );
      }}
    </MapView>
  );
};

// ---------------------------------------------------------------- the takeaway: the fleet at dawn (pixel frames)
const Dawn = (t: number) => {
  const f = Math.min(391, Math.max(0, Math.floor(200 + (t - T.worked) * 12)));
  const z = 1, x = 712 - Math.max(0, t - T.worked) * 6, s = 8 * z;
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/dawn/f${String(f).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: Math.round(1920 - x * s), top: Math.round(1080 - 135 * s), width: 960 * s, height: 270 * s, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};

// the closing photograph: men on the beaches
const END_PH = hasPhoto('normandy1') ? 'normandy1' : 'jaws';

const SHOTS: DShot[] = [
  { t0: 0, el: Rommel },
  { t0: T.birthday - 0.5, fade: 0.35, el: Cal },
  { t0: T.reserve - 0.3, fade: 0.35, el: Orders },
  { t0: T.evening - 0.3, fade: 0.4, el: Panzer },
  { t0: T.gliders + 1.4, fade: 0.35, el: (t) => <Ph n="hamilcar" t={t} keys={[[T.gliders + 1.4, cover('hamilcar', 1)], [T.midnight, cover('hamilcar', 1.12)]]} /> },
  { t0: T.midnight - 0.3, fade: 0.4, el: DayEnd },
  ...(hasPhoto('caen') ? [{ t0: T.month - 0.8, fade: 0.35, el: Caen }] : []),
  { t0: T.ten - 0.4, fade: 0.4, el: Cost },
  { t0: T.now - 0.4, fade: 0.4, el: (t) => <Ph n="mulberry" t={t} keys={[[T.now - 0.4, cover('mulberry', 1)], [T.concrete, cover('mulberry', 1.15)]]} /> },
  { t0: T.concrete - 0.4, fade: 0.4, el: Harbour },
  { t0: T.rose - 0.5, fade: 0.4, el: TideSection },
  { t0: T.two - 0.3, fade: 0.4, el: Two },
  { t0: T.blocks - 0.3, fade: 0.4, el: (t) => <Ph n="arro_today" t={t} keys={[[T.blocks - 0.3, cover('arro_today', 1)], [T.germans, cover('arro_today', 1.12)]]} /> },
  { t0: T.germans - 0.3, fade: 0.35, el: (t) => <Ph n="bocage" t={t} keys={[[T.germans - 0.3, cover('bocage', 1)], [T.end, cover('bocage', 1.15)]]} /> },
  { t0: T.end - 0.4, fade: 0.4, el: France },
  ...(hasPhoto('paris_crowd') ? [{ t0: T.paris + 0.8, fade: 0.35, el: (t: number) => <Ph n="paris_crowd" t={t} keys={[[T.paris + 0.8, cover('paris_crowd', 1)], [T.worked, cover('paris_crowd', 1.15)]]} /> }] : []),
  { t0: T.worked - 0.3, fade: 0.5, el: Dawn },
  { t0: T.men - 0.3, fade: 0.4, el: (t) => <Ph n={END_PH} t={t} keys={[[T.men - 0.3, cover(END_PH, 1)], [S5_T1, cover(END_PH, 1.2)]]} /> },
];

export const DDaySec5Layers: React.FC<{ t: number }> = ({ t }) => {
  const notes: NoteT[] = [
    { text: 'BAD WEATHER · COMMANDERS AWAY', t0: T.relax - 0.4, t1: T.birthday - 0.6, kind: 'title' },
    { text: 'THAT EVENING', t0: T.evening - 0.1, t1: T.coast - 0.3, kind: 'pill' },
    { text: 'IT PULLED BACK', t0: T.pulled, t1: T.gliders + 1.2, kind: 'title' },
    { text: 'BY MIDNIGHT', t0: T.midnight - 0.1, t1: T.none - 0.3, kind: 'pill' },
    { text: 'NO BEACH REACHED ALL ITS TARGETS', t0: T.none - 0.1, t1: T.caen - 0.3, kind: 'title' },
    { text: 'CAEN HELD OUT FOR OVER A MONTH', t0: T.month - 0.8, t1: T.ten - 0.5, kind: 'title' },
    { text: 'THE ARTIFICIAL HARBOURS', t0: T.now, t1: T.concrete - 0.5, kind: 'pill' },
    { text: 'OLD SHIPS SCUTTLED AS BREAKWATERS', t0: T.old - 0.1, t1: T.inside - 0.3, kind: 'sub' },
    { text: 'ARROMANCHES TODAY', t0: T.blocks, t1: T.germans - 0.4, kind: 'pill' },
    { text: 'THE HEDGEROWS · JUNE-JULY 1944', t0: T.hedgerows - 0.2, t1: T.end - 0.5, kind: 'pill' },
    { text: 'MAY 1945 · GERMANY SURRENDERS', t0: T.germany - 0.2, t1: T.worked - 0.4, kind: 'title' },
  ];
  return (
    <>
      <DocShots t={t} shots={SHOTS} />
      {t >= T.midnight - 0.3 && t < T.caen - 0.3 ? <Counter t={t} t0={T.hundred - 0.2} t1={T.hundred + 1.6} to={156000} prefix="OVER " label="ALLIED SOLDIERS LANDED ON D-DAY" sub="BY SEA AND BY AIR" x={200} y={1100} /> : null}
      {t >= T.worked - 0.3 && t < T.men - 0.3 ? <List t={t} items={[[T.planning - 0.5, 'YEARS OF PLANNING'], [T.brilliant - 0.1, 'A BRILLIANT LIE'], [T.short - 0.1, 'A SHORT GAP IN THE WEATHER']]} /> : null}
      <Strap name="FIELD MARSHAL ERWIN ROMMEL" role="AT HOME IN GERMANY ON 6 JUNE" a={win(t, T.rommel - 0.1, T.birthday - 0.6, 0.4)} />
      <Heading t={t - S5_T0} chapter={5} title="THE GERMAN SIDE" />
      <Heading t={t - (T.now - 0.4)} chapter={6} title="WHAT CAME NEXT" />
      <Notes t={t} notes={notes} />
      {t < T.enjoyed - 0.2 ? <Caption t={t} chunks={chunks} /> : null}
      {t >= T.enjoyed - 0.2 ? <EndCard t={t - (T.enjoyed - 0.2)} line1="Explained in Pixels" line2="The whole world in pixel art" /> : null}
    </>
  );
};

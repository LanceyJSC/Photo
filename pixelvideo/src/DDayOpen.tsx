// D-Day, the opening (scene "intro", about 30 s), in the approved Ripper documentary style: pixel scenes tell the
// story, a real archive photograph cuts in where the real thing matters, pixel-font notes and word captions on top.
//  L0  dawn from the Normandy bluffs: a German sentry, then the reveal of the fleet across the whole horizon
//      (pixel frames rendered by scratchpad dawn/dawn.mjs into public/dday/dawn, 960x270 world, camera applied here)
//  L1  "Into the Jaws of Death" (Robert F. Sargent, US Coast Guard, Omaha Beach, 6 June 1944) with the count
//  L2  the five beaches on the pixel map of the Normandy coast (GSHHG coastline), and the three chapters
import React from 'react';
import { AbsoluteFill, Audio, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/dday.json';
import BEACHES from './dd/beaches.json';
import { HPShots } from './hp/HPShots';
import { Caption, NoteT, Notes, Word } from './Overlay';
import { Plate, Vignette, Credit, camKeys, Cam } from './doc/engine';
import { PixLabel } from './doc/geomap';
import { degCam, drawMap, proj4k } from './dd/map';
import { pixText } from './pixnum';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9'-]+|[^a-z0-9'-]+$/g, '');
const scene = (set: string) => data.scenes.find((s) => s.set === set)!;
const L = (set: string, i: number, lead = 0.1) => scene(set).lines[i].start - lead;
const A = (set: string, i: number, word: string, nth = 0, lead = 0.15) => {
  const ln = scene(set).lines[i];
  let k = 0;
  for (const w of words) {
    if (w.s < ln.start - 0.05 || w.s > ln.end + 0.05) continue;
    if (clean(w.t) === clean(word) && k++ === nth) return w.s - lead;
  }
  throw new Error(`"${word}" not found in ${set} line ${i}`);
};
export const OPEN_END = scene('intro').end + 0.4;

const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
const ramp = (t: number, t0: number, d: number) => ease((t - t0) / d);
const FONT = "'Pixelify Sans', monospace";
const PX = 6;

// ---------------------------------------------------------------- L0: the dawn shot
// camera in world pixels of the 960x270 frame: centre and zoom (1 = 480 px across)
type WCam = { x: number; y: number; z: number };
const lerpCam = (a: WCam, b: WCam, u: number): WCam => {
  const e = ease(u);
  return { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, z: Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * e) };
};
const wKeys = (keys: [number, WCam][], t: number): WCam => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) return lerpCam(keys[i - 1][1], keys[i][1], (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]));
  return keys[keys.length - 1][1];
};
const DAWN_FRAMES = 392;
const Dawn: React.FC<{ t: number }> = ({ t }) => {
  const { width: OW, height: OH } = useVideoConfig();
  const tSaw = A('intro', 0, 'saw'), tSea = A('intro', 0, 'sea'), tEnd = scene('intro').lines[0].end;
  const c = wKeys([
    [0, { x: 132, y: 152, z: 2.0 }],
    [tSaw - 0.2, { x: 140, y: 150, z: 2.15 }],
    [tSea - 0.1, { x: 240, y: 135, z: 1 }],
    [tEnd + 0.6, { x: 712, y: 135, z: 1 }],
  ], t);
  const s = (OW / 480) * c.z; // screen pixels per art pixel
  const f = Math.min(DAWN_FRAMES - 1, Math.max(0, Math.floor(t * 30)));
  const x = Math.min(960 - 480 / c.z / 2, Math.max(480 / c.z / 2, c.x)), y = Math.min(270 - 270 / c.z / 2, Math.max(270 / c.z / 2, c.y));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/dawn/f${String(f).padStart(4, '0')}.png`)} style={{
        position: 'absolute', left: Math.round(OW / 2 - x * s), top: Math.round(OH / 2 - y * s), width: 960 * s, height: 270 * s,
        maxWidth: 'none', imageRendering: 'pixelated',
      }} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- L1: the archive photograph and the count
const JAWS = { src: 'doc/dday/jaws.jpg', w: 1920, h: 1545 };
const Count: React.FC<{ t: number; t0: number; t1: number }> = ({ t, t0, t1 }) => {
  const u = ease((t - t0) / (t1 - t0));
  const n = Math.round((u * 150000) / 1000) * 1000;
  const a = ramp(t, t0 - 0.3, 0.3);
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: PX * 40, bottom: PX * 70, opacity: Math.round(a * 4) / 4, fontFamily: FONT, color: '#fff6e0', fontVariantLigatures: 'none',
      background: 'rgba(8,8,18,0.84)', border: `${PX}px solid #ffb347`, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.6)`, padding: `${PX * 6}px ${PX * 10}px ${PX * 7}px` }}>
      <div style={{ fontSize: 60, color: '#ffb347', fontWeight: 600, letterSpacing: PX }}>{pixText('BY NIGHTFALL, MORE THAN', 60)}</div>
      <div style={{ fontSize: 230, fontWeight: 700, lineHeight: 1.05, marginTop: PX * 3 }}>{pixText(n.toLocaleString('en-GB'), 230)}</div>
      <div style={{ fontSize: 66, fontWeight: 600, marginTop: PX * 2 }}>{pixText('ALLIED SOLDIERS IN FRANCE', 66)}</div>
    </div>
  );
};
const Photo: React.FC<{ t: number; t0: number }> = ({ t, t0 }) => {
  const fit: Cam = { cx: JAWS.w / 2, cy: JAWS.h / 2, w: Math.max(JAWS.w * 1.06, (JAWS.h * 1.06 * 16) / 9) };
  const close: Cam = { cx: JAWS.w * 0.52, cy: JAWS.h * 0.56, w: JAWS.w * 0.82 };
  const cam = camKeys([[t0, fit], [t0 + 9, close]], t);
  return (
    <AbsoluteFill>
      <Plate src={JAWS.src} iw={JAWS.w} ih={JAWS.h} cam={cam} desk />
      <Vignette k={0.45} />
      <Credit text="Into the Jaws of Death · Omaha Beach, 6 June 1944 · Robert F. Sargent, US Coast Guard · Public domain" />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- L2: the five beaches and the three chapters
const NM = degCam(49.37, -0.74, 1.42);
const ORDER: [keyof typeof BEACHES, string][] = [['utah', 'UTAH'], ['omaha', 'OMAHA'], ['gold', 'GOLD'], ['juno', 'JUNO'], ['sword', 'SWORD']];
const NATION: Record<string, string> = { utah: 'US', omaha: 'US', gold: 'UK', juno: 'CANADA', sword: 'UK' };
const BeachMap: React.FC<{ t: number; t0: number }> = ({ t, t0 }) => {
  const p = proj4k(NM);
  const tPlan = A('intro', 2, 'planned'), tFool = A('intro', 2, 'fooled'), tFive = A('intro', 2, 'five');
  const items: [number, string, string][] = [[tPlan, '1', 'THE PLAN'], [tFool, '2', 'THE DECEPTION'], [tFive, '3', 'THE FIVE BEACHES']];
  return (
    <AbsoluteFill>
      <HPShots t={t - t0} shots={[{ t0: 0, draw: (f) => { drawMap(f, NM, { occ: 0 }); return { lamps: [], veils: [] }; } }]} />
      <svg width={3840} height={2160} style={{ position: 'absolute', inset: 0 }}>
        {ORDER.map(([k], i) => {
          const a = ramp(t, tFive + 0.1 + i * 0.12, 0.25);
          const pts = (BEACHES[k] as number[][]).map(([la, lo]) => p(la, lo).map((v) => Math.round(v / PX) * PX).join(',')).join(' ');
          return a > 0 ? <polyline key={k} points={pts} fill="none" stroke="#ffb347" strokeWidth={PX * 4} strokeLinecap="square" opacity={a} /> : null;
        })}
      </svg>
      {ORDER.map(([k, name], i) => {
        const pts = BEACHES[k] as number[][];
        const [la, lo] = pts[Math.floor(pts.length / 2)];
        const [x, y] = p(la, lo);
        return <PixLabel key={k} x={x} y={y} a={ramp(t, tFive + 0.1 + i * 0.12, 0.25)} text={name} sub={NATION[k]} side="u" size={70} gap={150 + (i % 2) * 120} />;
      })}
      <div style={{ position: 'absolute', left: PX * 36, top: PX * 236, fontFamily: FONT, color: '#fff6e0', fontVariantLigatures: 'none' }}>
        {items.map(([ti, n, label]) => {
          const a = Math.round(ramp(t, ti, 0.3) * 4) / 4;
          return (
            <div key={n} style={{ display: 'flex', alignItems: 'center', gap: PX * 6, marginBottom: PX * 8, opacity: a, transform: `translateX(${(1 - a) * -PX * 6}px)` }}>
              <div style={{ width: PX * 22, height: PX * 22, background: '#ffb347', color: '#140e08', fontSize: 96, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.6)` }}>{n}</div>
              <div style={{ background: 'rgba(8,8,18,0.84)', border: `${PX}px solid #f4e6c4`, padding: `${PX * 3}px ${PX * 7}px ${PX * 4}px`, fontSize: 84, fontWeight: 700, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.6)` }}>{pixText(label, 84)}</div>
            </div>
          );
        })}
      </div>
      <div style={{ position: 'absolute', right: 60, bottom: 30, opacity: 0.8, fontFamily: 'Inter, sans-serif', fontSize: 32, color: '#efe6d6', textShadow: '0 2px 6px rgba(0,0,0,0.9)' }}>Coastline: GSHHG (public domain)</div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the opening
export const DDayOpenLayers: React.FC<{ t: number }> = ({ t }) => {
  const t1 = L('intro', 1), t2 = L('intro', 2);
  const notes: NoteT[] = [
    { text: '6 JUNE 1944 · NORMANDY', t0: A('intro', 0, 'sixth', 0, 0.3), t1: A('intro', 0, 'saw'), kind: 'pill' },
    { text: 'The biggest seaborne invasion in history', t0: A('intro', 1, 'biggest'), t1: t2 - 0.2, kind: 'title' },
    { text: 'D-DAY', t0: A('intro', 2, 'd-day'), t1: A('intro', 2, 'planned') - 0.05, kind: 'big' },
  ];
  const fadeIn = interpolate(t, [0, 0.6], [1, 0], { extrapolateRight: 'clamp' });
  return (
    <>
      {t < t1 ? <Dawn t={t} /> : t < t2 ? <Photo t={t} t0={t1} /> : <BeachMap t={t} t0={t2} />}
      {t >= t1 && t < t2 ? <Count t={t} t0={A('intro', 1, 'hundred')} t1={A('intro', 1, 'thousand') + 0.4} /> : null}
      <Notes t={t} notes={notes} />
      <Caption t={t} chunks={chunks} />
      {fadeIn > 0 ? <AbsoluteFill style={{ background: '#000', opacity: fadeIn }} /> : null}
    </>
  );
};

const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const DDayOpen: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <DDayOpenLayers t={frame / fps} />
      <Audio src={staticFile('dday-mix.wav')} />
    </AbsoluteFill>
  );
};

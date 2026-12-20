// Shared building blocks for the D-Day documentary sections: word timing, pixel maps with labels, archive photo
// plates with credits, survey lines and checklists. Everything runs on the global narration clock (dday.json).
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import data from '../../public/dday.json';
import { HPShots } from '../hp/HPShots';
import { Word } from '../Overlay';
import { Plate, Vignette, Credit, Cam } from '../doc/engine';
import { GeoCam } from '../doc/geomap';
import { drawMap, proj4k, MapOpts } from './map';
import { pixText } from '../pixnum';

export const chunks = data.chunks as Word[][];
export const words = chunks.flat();
const cl = (s: string) => s.toLowerCase().replace(/[^a-z0-9-]/g, '');
export const at = (w: string, after: number) => {
  const x = words.find((q) => q.s >= after && cl(q.t) === w);
  if (!x) throw new Error(`word "${w}" after ${after} not found`);
  return x.s;
};

export const FONT = "'Pixelify Sans', monospace";
export const PX = 6;
export const AMB = '#ffb347', CRM = '#fff6e0', RED = '#e0402c', SALMON = '#ff8a70';
export const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
export const ramp = (t: number, t0: number, d = 0.3) => ease((t - t0) / d);
export const win = (t: number, t0: number, t1: number, f = 0.3) => Math.min(ramp(t, t0, f), 1 - ramp(t, t1, f));
export const MAPCREDIT = 'Coastline: GSHHG · Borders: Natural Earth (public domain)';
export const BA = (bild: string, what: string) => `${what} · Bundesarchiv, Bild ${bild} · CC BY-SA 3.0 de`;

// ---------------------------------------------------------------- building blocks
export type P = (lat: number, lon: number) => [number, number];
export const MapView: React.FC<{ cam: GeoCam; o: MapOpts; children?: (p: P) => React.ReactNode }> = ({ cam, o, children }) => {
  const shots = [{ t0: 0, draw: (f: Parameters<typeof drawMap>[0]) => { drawMap(f, cam, o); return { lamps: [], veils: [] }; } }];
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <HPShots t={0} shots={shots} />
      {children ? children(proj4k(cam)) : null}
      <div style={{ position: 'absolute', right: 56, top: 2160 - 70, opacity: 0.8, fontFamily: "'Inter', sans-serif", fontSize: 30, color: '#f3ead8', textShadow: '0 2px 6px rgba(0,0,0,0.95)' }}>{MAPCREDIT}</div>
    </AbsoluteFill>
  );
};
export const Photo: React.FC<{ src: string; w: number; h: number; cam: Cam; credit: string; children?: (p: (x: number, y: number) => [number, number]) => React.ReactNode }> = ({ src, w, h, cam, credit, children }) => (
  <AbsoluteFill>
    <Plate src={src} iw={w} ih={h} cam={cam} desk>{children ? (pr) => children(pr.p) : undefined}</Plate>
    <Vignette k={0.42} />
    <Credit text={credit} />
  </AbsoluteFill>
);
// a dashed survey line between two screen points, drawn on as u goes 0..1
export const Dash: React.FC<{ a: [number, number]; b: [number, number]; u: number; color?: string }> = ({ a, b, u, color = CRM }) => {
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
export const List: React.FC<{ t: number; items: [number, string][] }> = ({ t, items }) => (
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


// ---------------------------------------------------------------- explainer pieces in the pixel style
const panel: React.CSSProperties = { background: 'rgba(8,8,18,0.88)', border: `${PX}px solid #f4e6c4`, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.6)`, fontFamily: FONT, color: CRM, fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
const step4 = (a: number) => Math.round(Math.max(0, Math.min(1, a)) * 4) / 4;

// a month calendar; marks: day -> { a, color, label, cross }
export type DayMark = { a: number; color?: string; cross?: number };
export const Calendar: React.FC<{ x: number; y: number; a: number; title: string; first: number; days: number; marks: Record<number, DayMark>; cell?: number }> = ({ x, y, a, title, first, days, marks, cell = 150 }) => {
  const op = step4(a);
  if (op <= 0) return null;
  const heads = ['M', 'T', 'W', 'T', 'F', 'S', 'S'];
  return (
    <div style={{ ...panel, position: 'absolute', left: x, top: y, opacity: op, padding: PX * 8 }}>
      <div style={{ fontSize: 84, fontWeight: 700, textAlign: 'center', marginBottom: PX * 5 }}>{pixText(title, 84)}</div>
      <div style={{ display: 'grid', gridTemplateColumns: `repeat(7, ${cell}px)`, gap: PX * 2 }}>
        {heads.map((h, i) => <div key={'h' + i} style={{ fontSize: 52, color: AMB, textAlign: 'center' }}>{h}</div>)}
        {Array.from({ length: first }, (_, i) => <div key={'e' + i} />)}
        {Array.from({ length: days }, (_, i) => {
          const d = i + 1, m = marks[d], ma = m ? step4(m.a) : 0;
          return (
            <div key={d} style={{ position: 'relative', height: cell * 0.78, background: ma > 0 ? `${m!.color ?? AMB}` : 'rgba(255,246,224,0.08)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 64, fontWeight: 700, color: ma > 0 ? '#140e08' : CRM, opacity: 1 }}>
              <span style={{ opacity: 1 }}>{d}</span>
              {m && m.cross && m.cross > 0 ? <svg width={cell} height={cell * 0.78} style={{ position: 'absolute', inset: 0, opacity: step4(m.cross) }}><line x1={14} y1={14} x2={cell - 14} y2={cell * 0.78 - 14} stroke="#7a1e14" strokeWidth={PX * 3} /><line x1={cell - 14} y1={14} x2={14} y2={cell * 0.78 - 14} stroke="#7a1e14" strokeWidth={PX * 3} /></svg> : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

// boxes joined by arrows, revealed one after another
export const Flow: React.FC<{ t: number; items: [number, string, string?][]; y?: number; size?: number }> = ({ t, items, y = 760, size = 80 }) => (
  <div style={{ position: 'absolute', left: 0, right: 0, top: y, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: PX * 6 }}>
    {items.map(([ti, label, sub], i) => {
      const a = step4(ramp(t, ti, 0.3));
      return (
        <React.Fragment key={i}>
          {i > 0 ? <div style={{ opacity: a, fontFamily: FONT, fontSize: 120, color: AMB, fontWeight: 700 }}>{pixText('>', 120)}</div> : null}
          <div style={{ ...panel, opacity: a, padding: `${PX * 5}px ${PX * 8}px ${PX * 6}px`, textAlign: 'center', transform: `translateY(${(1 - a) * PX * 4}px)` }}>
            <div style={{ fontSize: size, fontWeight: 700 }}>{pixText(label, size)}</div>
            {sub ? <div style={{ fontSize: size * 0.6, color: AMB, marginTop: PX * 3 }}>{pixText(sub, size * 0.6)}</div> : null}
          </div>
        </React.Fragment>
      );
    })}
  </div>
);

// a big number that counts up, with a line under it
export const Counter: React.FC<{ t: number; t0: number; t1: number; to: number; label: string; sub?: string; x?: number; y?: number; prefix?: string; suffix?: string; color?: string }> = ({ t, t0, t1, to, label, sub, x = 240, y = 1180, prefix = '', suffix = '', color = CRM }) => {
  const a = step4(ramp(t, t0 - 0.3, 0.3));
  if (a <= 0) return null;
  const n = t >= t1 ? to : Math.round((ease((t - t0) / Math.max(0.01, t1 - t0)) * to) / (to >= 10000 ? 1000 : to >= 1000 ? 100 : 1)) * (to >= 10000 ? 1000 : to >= 1000 ? 100 : 1);
  return (
    <div style={{ ...panel, position: 'absolute', left: x, top: y, opacity: a, padding: `${PX * 6}px ${PX * 10}px ${PX * 7}px`, border: `${PX}px solid ${AMB}` }}>
      <div style={{ fontSize: 210, fontWeight: 700, lineHeight: 1.05, color }}>{pixText(prefix + n.toLocaleString('en-GB') + suffix, 210)}</div>
      <div style={{ fontSize: 66, fontWeight: 600, marginTop: PX * 2 }}>{pixText(label, 66)}</div>
      {sub ? <div style={{ fontSize: 50, color: AMB, marginTop: PX * 3 }}>{pixText(sub, 50)}</div> : null}
    </div>
  );
};

// a rubber stamp that slams down
export const Stamp: React.FC<{ x: number; y: number; a: number; text: string; rot?: number; size?: number; color?: string }> = ({ x, y, a, text, rot = -12, size = 200, color = '#e0402c' }) => {
  if (a <= 0) return null;
  const s = 1 + (1 - ease(Math.min(1, a * 1.5))) * 0.8;
  return (
    <div style={{ position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${s})`, opacity: step4(a * 2), fontFamily: FONT, fontWeight: 700, fontSize: size, color, border: `${PX * 3}px solid ${color}`, padding: `${PX * 2}px ${PX * 8}px`, letterSpacing: PX * 2, background: 'rgba(20,6,4,0.35)', whiteSpace: 'nowrap', fontVariantLigatures: 'none' }}>{pixText(text, size)}</div>
  );
};

// a pixel parachute marker (canopy, rigging lines, a man), for drop zones
export const Chute: React.FC<{ x: number; y: number; a: number; color?: string; b?: number }> = ({ x, y, a, color = CRM, b = PX * 2 }) => {
  if (a <= 0) return null;
  const drop = (1 - ease(Math.min(1, a * 1.4))) * b * 14;
  const rows = ['...#######...', '.###########.', '#############', '#.#..#.#..#.#', '.#...#.#...#.', '..#..#.#..#..', '...#.#.#.#...', '....#.#.#....', '.....###.....', '.....###.....', '......#......', '.....#.#.....'];
  return (
    <svg width={13 * b} height={12 * b} style={{ position: 'absolute', left: x - 6.5 * b, top: y - 12 * b - drop, opacity: step4(a * 2), overflow: 'visible' }} shapeRendering="crispEdges">
      {rows.map((r, j) => r.split('').map((c, i) => (c === '#' ? <rect key={`${i}-${j}`} x={i * b} y={j * b} width={b} height={b} fill={j < 3 ? color : j < 8 ? '#cfc6b0' : '#3a3a2a'} stroke="#1a120c" strokeWidth={0} /> : null)))}
    </svg>
  );
};

// ---------------------------------------------------------------- archive photographs by name (public/doc/dday/<n>.jpg)
import PHOTOS from './photos.json';
import { camKeys as _camKeys } from '../doc/engine';
type PhotoRec = { w: number; h: number; credit: string };
const PH = PHOTOS as Record<string, PhotoRec>;
// the camera that fills the frame with the whole picture (cropping the long side)
const MISSING: PhotoRec = { w: 1600, h: 900, credit: '' };
export const hasPhoto = (n: string) => !!PH[n];
// the pixel dawn panorama (public/dday/dawn, 960x270 frames) seen through a camera centred on (cx, cy) at zoom z
export const DawnView: React.FC<{ f: number; cx: number; cy: number; z: number }> = ({ f, cx, cy, z }) => {
  const s = 8 * z, fr = Math.min(391, Math.max(0, Math.floor(f)));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/dawn/f${String(fr).padStart(4, '0')}.png`)} style={{ position: 'absolute', left: Math.round(1920 - cx * s), top: Math.round(1080 - cy * s), width: 960 * s, height: 270 * s, maxWidth: 'none', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
export const cover = (n: string, zoom = 1, fx = 0.5, fy = 0.5): Cam => {
  const r = PH[n] ?? MISSING, w = Math.min(r.w, (r.h * 16) / 9) / zoom, h = (w * 9) / 16;
  return { cx: Math.min(r.w - w / 2, Math.max(w / 2, r.w * fx)), cy: Math.min(r.h - h / 2, Math.max(h / 2, r.h * fy)), w };
};
export const Ph: React.FC<{ n: string; t: number; keys: [number, Cam][]; credit?: string; children?: (p: (x: number, y: number) => [number, number]) => React.ReactNode }> = ({ n, t, keys, credit, children }) => {
  const r = PH[n];
  if (!r) return <AbsoluteFill style={{ background: '#301018', alignItems: 'center', justifyContent: 'center', fontSize: 120, color: '#fff' }}>MISSING PHOTO: {n}</AbsoluteFill>;
  return <Photo src={`doc/dday/${n}.jpg`} w={r.w} h={r.h} cam={_camKeys(keys, t)} credit={credit ?? r.credit}>{children}</Photo>;
};

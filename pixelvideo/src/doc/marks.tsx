// Pixel-style marks for the real map: people as tiny sprites that walk along real streets, routes, a clock, rings,
// street bands and Booth's poverty key. Everything is placed in screen pixels (4K) by the caller, from real
// latitude and longitude or from pixel positions read off the map sheets.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { AMBER, CREAM, Digits } from './geomap';
import { pixText } from '../pixnum';

const FONT = "'Pixelify Sans', monospace";
const PX = 6;
const ease = (u: number) => { const v = u < 0 ? 0 : u > 1 ? 1 : u; return v * v * (3 - 2 * v); };
const stepped = (a: number) => Math.round(Math.max(0, Math.min(1, a)) * 4) / 4;
type Pt = [number, number];

// ---------------------------------------------------------------- geometry
// world z18 pixels of a point on a map sheet (z, tile origin, pixel)
export const sheetToLL = (z: number, X0: number, Y0: number, x: number, y: number): [number, number] => {
  const n = 2 ** z;
  const lon = ((x / 256 + X0) / n) * 360 - 180;
  const yy = (y / 256 + Y0) / n;
  return [(Math.atan(Math.sinh(Math.PI * (1 - 2 * yy))) * 180) / Math.PI, lon];
};
// the five-foot sheet around Mitre Square
export const MI = (x: number, y: number) => sheetToLL(20, 524056, 348644, x, y);
// the z18 sheet of Spitalfields and Whitechapel
export const WC = (x: number, y: number) => sheetToLL(18, 131010, 87150, x, y);

const segLens = (pts: Pt[]) => pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
// the point a share u of the way along a polyline, and the direction of travel there
export const along = (pts: Pt[], u: number): { x: number; y: number; dx: number } => {
  const L = segLens(pts), tot = L.reduce((a, b) => a + b, 0);
  let d = Math.max(0, Math.min(1, u)) * tot;
  for (let i = 0; i < L.length; i++) {
    if (d <= L[i] || i === L.length - 1) {
      const k = L[i] ? Math.min(1, d / L[i]) : 0;
      return { x: pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, y: pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k, dx: pts[i + 1][0] - pts[i][0] };
    }
    d -= L[i];
  }
  return { x: pts[0][0], y: pts[0][1], dx: 1 };
};
// the first share u of a polyline
export const partOf = (pts: Pt[], u: number): Pt[] => {
  if (u >= 1) return pts;
  const L = segLens(pts), tot = L.reduce((a, b) => a + b, 0);
  let d = Math.max(0, u) * tot;
  const out: Pt[] = [pts[0]];
  for (let i = 0; i < L.length; i++) {
    if (d <= L[i]) { const k = L[i] ? d / L[i] : 0; out.push([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k]); return out; }
    out.push(pts[i + 1]); d -= L[i];
  }
  return out;
};

// ---------------------------------------------------------------- people
const SPR: Record<string, string[]> = {
  // a City or Metropolitan constable: helmet, cape, a bright badge
  bobby: ['..kkk..', '.kbbbk.', '.kbHbk.', 'kkkkkkk', '.ksssk.', '.ksssk.', 'kbbbbbk', 'kbbybbk', 'kbbbbbk', 'kbbbbbk', '.kb.bk.', '.kk.kk.'],
  man: ['.......', '..kkk..', '.kcccck', 'kkkkkkk', '.ksssk.', '.ksssk.', 'kmmmmmk', 'kmmmmmk', 'kmmmmmk', 'kmmmmmk', '.km.mk.', '.kk.kk.'],
  woman: ['.......', '..kkk..', '.krrrk.', '.krrrk.', '.ksssk.', '.ksssk.', 'krrrrrk', 'kdddddk', 'kdddddk', 'kdddddk', 'kdddddk', '.kkkkk.'],
  // the killer is only ever a faceless dark shape
  shadow: ['.......', '..kkk..', '.kkkkk.', 'kkkkkkk', '.kkkkk.', '.kkkkk.', 'kkkkkkk', 'kkkkkkk', 'kkkkkkk', 'kkkkkkk', '.kk.kk.', '.kk.kk.'],
};
const PAL: Record<string, string> = { k: '#0c0a12', b: '#2b3f7e', H: '#5b72b8', s: '#e7b38a', y: '#ffd35a', c: '#4a3a2c', m: '#6a5340', r: '#a8322b', d: '#3d3550' };
export const Person: React.FC<{ x: number; y: number; kind?: keyof typeof SPR; a?: number; walk?: number; flip?: boolean; b?: number; ring?: boolean }> = ({ x, y, kind = 'bobby', a = 1, walk, flip, b = 10, ring }) => {
  if (a <= 0) return null;
  const rows = SPR[kind];
  const W = rows[0].length, H = rows.length;
  const bob = walk !== undefined && Math.floor(walk * 6) % 2 === 1 ? b : 0;
  return (
    <div style={{ position: 'absolute', left: x - (W * b) / 2, top: y - H * b - bob, opacity: stepped(a), transform: flip ? 'scaleX(-1)' : undefined }}>
      {ring ? <div style={{ position: 'absolute', left: -b * 3, top: -b * 2, width: (W + 6) * b, height: (H + 4) * b, border: `${PX}px solid ${AMBER}`, background: 'rgba(255,179,71,0.18)' }} /> : null}
      <div style={{ position: 'absolute', left: b * 0.5, top: H * b - b * 0.5 + bob, width: W * b, height: b * 1.5, background: 'rgba(0,0,0,0.45)' }} />
      <svg width={W * b} height={H * b} shapeRendering="crispEdges" style={{ display: 'block', position: 'relative' }}>
        {rows.map((r, j) => r.split('').map((c, i) => (c === '.' ? null : <rect key={`${i}-${j}`} x={i * b} y={j * b} width={b} height={b} fill={PAL[c]} />)))}
      </svg>
    </div>
  );
};

// ---------------------------------------------------------------- lines and rings
// a route drawn in blocky strokes: a dark edge under a coloured core, revealed along its length by u
export const PixRoute: React.FC<{ pts: Pt[]; u?: number; color?: string; w?: number; dash?: boolean; arrow?: boolean; a?: number }> = ({ pts, u = 1, color = AMBER, w = 18, dash, arrow, a = 1 }) => {
  if (u <= 0 || a <= 0 || pts.length < 2) return null;
  const p = partOf(pts, u);
  const d = p.map((q, i) => `${i ? 'L' : 'M'}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ');
  const end = p[p.length - 1], prev = p[p.length - 2];
  const ang = Math.atan2(end[1] - prev[1], end[0] - prev[0]);
  const hd = w * 2.6;
  const tri = (k: number) => [[end[0] + Math.cos(ang) * hd * 0.6 * k, end[1] + Math.sin(ang) * hd * 0.6 * k], [end[0] + Math.cos(ang + 2.4) * hd * k, end[1] + Math.sin(ang + 2.4) * hd * k], [end[0] + Math.cos(ang - 2.4) * hd * k, end[1] + Math.sin(ang - 2.4) * hd * k]].map((q) => q.join(',')).join(' ');
  return (
    <svg width={3840} height={2160} style={{ position: 'absolute', left: 0, top: 0, opacity: stepped(a), overflow: 'visible' }}>
      <path d={d} fill="none" stroke="#120c08" strokeWidth={w + PX * 2} strokeLinejoin="miter" strokeLinecap="square" strokeDasharray={dash ? `${w * 2.2} ${w * 1.4}` : undefined} />
      <path d={d} fill="none" stroke={color} strokeWidth={w} strokeLinejoin="miter" strokeLinecap="square" strokeDasharray={dash ? `${w * 2.2} ${w * 1.4}` : undefined} />
      {arrow && u > 0.05 ? (<><polygon points={tri(1.25)} fill="#120c08" /><polygon points={tri(1)} fill={color} /></>) : null}
    </svg>
  );
};
// expanding square rings, like a sound going out (police whistles), or a pulse on a spot
export const Rings: React.FC<{ x: number; y: number; u: number; r0?: number; r1?: number; color?: string; n?: number }> = ({ x, y, u, r0 = 60, r1 = 700, color = '#9cc0ff', n = 3 }) => {
  if (u <= 0) return null;
  return (
    <>
      {Array.from({ length: n }, (_, i) => {
        const q = (u * 3 + i / n) % 1;
        const r = Math.round((r0 + (r1 - r0) * q) / PX) * PX;
        return <div key={i} style={{ position: 'absolute', left: x - r, top: y - r, width: r * 2, height: r * 2, border: `${PX * 2}px solid ${color}`, borderRadius: '50%', opacity: stepped((1 - q) * 0.9) }} />;
      })}
    </>
  );
};

// ---------------------------------------------------------------- a clock face in the corner
export const PixClock: React.FC<{ h: number; m: number; a?: number; x?: number; y?: number; r?: number; label?: string }> = ({ h, m, a = 1, x = 300, y = 420, r = 200, label }) => {
  if (a <= 0) return null;
  const mAng = (m / 60) * Math.PI * 2 - Math.PI / 2, hAng = ((h % 12) / 12 + m / 720) * Math.PI * 2 - Math.PI / 2;
  const B = 12;
  const hand = (ang: number, len: number, w: number, c: string) => {
    const pts: React.ReactNode[] = [];
    for (let k = 0; k <= len; k += B) pts.push(<rect key={k} x={Math.round((r + Math.cos(ang) * k) / B) * B - (w - B) / 2} y={Math.round((r + Math.sin(ang) * k) / B) * B - (w - B) / 2} width={w} height={w} fill={c} />);
    return pts;
  };
  const ticks = Array.from({ length: 12 }, (_, i) => { const t = (i / 12) * Math.PI * 2; return <rect key={i} x={Math.round((r + Math.cos(t) * r * 0.8) / B) * B} y={Math.round((r + Math.sin(t) * r * 0.8) / B) * B} width={B} height={B} fill="#3a2a1c" />; });
  const lab = label ?? `${h}:${String(m).padStart(2, '0')} AM`;
  return (
    <div style={{ position: 'absolute', left: x - r, top: y - r, opacity: stepped(a), display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
      <svg width={r * 2 + B} height={r * 2 + B} shapeRendering="crispEdges" style={{ display: 'block', filter: 'drop-shadow(8px 8px 0 rgba(0,0,0,0.6))' }}>
        <circle cx={r + B / 2} cy={r + B / 2} r={r} fill="#1a120c" />
        <circle cx={r + B / 2} cy={r + B / 2} r={r - PX * 3} fill="#f3e6c8" />
        {ticks}
        {hand(hAng, r * 0.45, B * 2, '#1a120c')}
        {hand(mAng, r * 0.72, B, '#a8322b')}
        <rect x={r - B / 2} y={r - B / 2} width={B * 2} height={B * 2} fill="#1a120c" />
      </svg>
      <div style={{ marginTop: PX * 3, background: 'rgba(14,10,8,0.9)', border: `${PX}px solid ${AMBER}`, padding: `${PX * 2}px ${PX * 5}px ${PX * 3}px`, fontFamily: FONT, fontWeight: 700, fontSize: 72, color: AMBER, whiteSpace: 'nowrap', fontVariantLigatures: 'none' }}>{pixText(lab, 72)}</div>
    </div>
  );
};

// a plain pixel plate of text at a screen point
export const PixTag: React.FC<{ x: number; y: number; a: number; text: string; size?: number; color?: string; sub?: string }> = ({ x, y, a, text, size = 64, color = CREAM, sub }) => {
  const op = stepped(a);
  if (op <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y, transform: 'translate(-50%,-50%)', opacity: op, background: 'rgba(14,10,8,0.9)', border: `${PX}px solid ${color}`, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.55)`, padding: `${PX * 3}px ${PX * 6}px ${PX * 4}px`, fontFamily: FONT, fontWeight: 700, color, fontSize: size, lineHeight: 1, whiteSpace: 'nowrap', textAlign: 'center', fontVariantLigatures: 'none' }}>
      {pixText(text, size)}
      {sub ? <div style={{ fontSize: size * 0.62, fontWeight: 500, color: AMBER, marginTop: PX * 3 }}>{pixText(sub, size * 0.62)}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- Charles Booth's key, 1889
export const BOOTH = [
  { c: '#f2d24b', name: 'YELLOW', text: 'Wealthy' },
  { c: '#d6453a', name: 'RED', text: 'Well-to-do' },
  { c: '#eaa3a0', name: 'PINK', text: 'Fairly comfortable' },
  { c: '#8e5a9a', name: 'PURPLE', text: 'Mixed' },
  { c: '#7fb0de', name: 'LIGHT BLUE', text: 'Poor' },
  { c: '#2b4b8c', name: 'DARK BLUE', text: 'Very poor' },
  { c: '#141414', name: 'BLACK', text: 'Lowest class' },
];
// rows: opacity of each row (0 hidden .. 1 shown), hot: rows lit as they are named
export const BoothKey: React.FC<{ rows: number[]; hot: boolean[]; a: number; x?: number; y?: number }> = ({ rows, hot, a, x = 2380, y = 330 }) => {
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y, opacity: stepped(a), background: 'rgba(14,10,8,0.92)', border: `${PX}px solid ${CREAM}`, boxShadow: `${PX * 2}px ${PX * 2}px 0 rgba(0,0,0,0.6)`, padding: `${PX * 6}px ${PX * 8}px`, fontFamily: FONT, fontVariantLigatures: 'none', width: 1240 }}>
      <div style={{ fontSize: 58, fontWeight: 700, color: AMBER, marginBottom: PX * 5 }}>BOOTH'S KEY, 1889</div>
      {BOOTH.map((r, i) => {
        const o = stepped(rows[i] ?? 0);
        const h = hot[i];
        return (
          <div key={r.name} style={{ display: 'flex', alignItems: 'center', gap: PX * 6, height: 116, opacity: o <= 0 ? 0 : h ? 1 : 0.42 * o + 0.0 }}>
            <div style={{ width: 150, height: 84, background: r.c, border: `${PX}px solid ${h ? CREAM : '#6b5a49'}`, boxShadow: r.c === '#141414' ? `inset 0 0 0 ${PX}px #3a3a3a` : undefined }} />
            <div style={{ fontSize: 64, fontWeight: 700, color: h ? CREAM : '#cfc3ad', whiteSpace: 'nowrap' }}>{r.text}</div>
          </div>
        );
      })}
    </div>
  );
};

// a bar showing elapsed minutes between two clock times
export const MinuteBar: React.FC<{ u: number; a: number; from: string; to: string; label: string; y?: number }> = ({ u, a, from, to, label, y = 1560 }) => {
  if (a <= 0) return null;
  const W = 1800;
  return (
    <div style={{ position: 'absolute', left: 1920 - W / 2, top: y, width: W, opacity: stepped(a), fontFamily: FONT, fontVariantLigatures: 'none' }}>
      <div style={{ position: 'relative', height: 90, background: 'rgba(14,10,8,0.9)', border: `${PX}px solid ${CREAM}` }}>
        <div style={{ position: 'absolute', left: PX * 2, top: PX * 2, bottom: PX * 2, width: Math.round(((W - PX * 6) * ease(u)) / (PX * 4)) * PX * 4, background: AMBER }} />
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: PX * 3, fontSize: 64, fontWeight: 700, color: CREAM, textShadow: `${PX}px ${PX}px 0 #000` }}>
        <span style={{ background: 'rgba(14,10,8,0.9)', padding: '4px 18px' }}>{pixText(from, 64)}</span><span style={{ color: AMBER, background: 'rgba(14,10,8,0.9)', padding: '4px 18px' }}>{pixText(label, 64)}</span><span style={{ background: 'rgba(14,10,8,0.9)', padding: '4px 18px' }}>{pixText(to, 64)}</span>
      </div>
    </div>
  );
};

// re-export so callers have one import
export { Digits };
export const Dim: React.FC<{ a: number }> = ({ a }) => (a > 0 ? <AbsoluteFill style={{ background: `rgba(10,7,5,${a})` }} /> : null);

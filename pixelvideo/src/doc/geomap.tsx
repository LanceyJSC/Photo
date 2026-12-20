// The real 1890s Ordnance Survey map of London (National Library of Scotland tiles) as one continuous surface.
// Three stitched images at different detail (z15 all London, z17 City to Whitechapel, z18 Spitalfields and
// Whitechapel) are placed by their tile georeference, so the camera can glide from all of London down to a single
// street and the sharpest image that fills the view takes over. Everything drawn on top is placed from real
// latitude and longitude, never by eye. Labels and pins are drawn in the channel's pixel style.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { pixText } from '../pixnum';

const FONT = "'Pixelify Sans', monospace";
const PX = 6;
export const CREAM = '#fff6e0';
export const AMBER = '#ffb347';
export const PINRED = '#d8352a';

type Plate = { src: string; z: number; X0: number; Y0: number; xoff: number; w: number; h: number };
// stitched from london_1890s tiles; paper tone evened out so the sheets match
export const PLATES: Plate[] = [
  { src: 'doc/map_london15f.jpg', z: 15, X0: 16366, Y0: 10892, xoff: 1462, w: 3146, h: 2048 },
  { src: 'doc/map_city17.jpg', z: 17, X0: 65494, Y0: 43571, xoff: 0, w: 6656, h: 4864 },
  { src: 'doc/map_wc18f.jpg', z: 18, X0: 131010, Y0: 87150, xoff: 0, w: 5632, h: 4352 },
  // the large-scale sheets around each site
  { src: 'doc/site_lodgingf.jpg', z: 19, X0: 262032, Y0: 174309, xoff: 0, w: 2816, h: 2304 },
  { src: 'doc/site_dorsetf.jpg', z: 19, X0: 262029, Y0: 174309, xoff: 0, w: 2560, h: 2048 },
  { src: 'doc/site_goulstonf.jpg', z: 19, X0: 262030, Y0: 174314, xoff: 0, w: 2560, h: 2048 },
  { src: 'doc/site_hanburyf.jpg', z: 19, X0: 262034, Y0: 174305, xoff: 0, w: 2560, h: 1792 },
  { src: 'doc/site_bucksf.jpg', z: 19, X0: 262051, Y0: 174306, xoff: 0, w: 2304, h: 1792 },
  { src: 'doc/site_bernerf.jpg', z: 19, X0: 262044, Y0: 174321, xoff: 0, w: 2304, h: 1792 },
  { src: 'doc/site_mitref.jpg', z: 20, X0: 524056, Y0: 348644, xoff: 0, w: 2560, h: 2304 },
];
export const MAP_CREDIT = 'Ordnance Survey map of London, surveyed 1890s · National Library of Scotland';

// world position in z18 pixels
export const ll = (lat: number, lon: number): [number, number] => {
  const n = 2 ** 18;
  return [((lon + 180) / 360) * n * 256, ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * n * 256];
};
// metres per z18 pixel here
export const M18 = (156543.03 * Math.cos((51.516 * Math.PI) / 180)) / 2 ** 18;
const bounds = (p: Plate) => {
  const k = 2 ** (18 - p.z);
  const x0 = (p.X0 * 256 + p.xoff) * k, y0 = p.Y0 * 256 * k;
  return { x0, y0, x1: x0 + p.w * k, y1: y0 + p.h * k, k };
};

// camera: centre (z18 world px) and the width of the view in z18 px
export type GeoCam = { x: number; y: number; w: number };
export const geoAt = (lat: number, lon: number, wMetres: number): GeoCam => {
  const [x, y] = ll(lat, lon);
  return { x, y, w: wMetres / M18 };
};
const ease = (u: number) => { const v = u < 0 ? 0 : u > 1 ? 1 : u; return v * v * (3 - 2 * v); };
// eased keyframes; zoom changes in log space so pushes feel even
export const geoKeys = (keys: [number, GeoCam][], t: number): GeoCam => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, b] = keys[i], [t0, a] = keys[i - 1];
    if (t <= t1) {
      const u = ease((t - t0) / (t1 - t0));
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, w: Math.exp(Math.log(a.w) + (Math.log(b.w) - Math.log(a.w)) * u) };
    }
  }
  return keys[keys.length - 1][1];
};

export type GeoProj = (lat: number, lon: number) => [number, number];
export const GeoMap: React.FC<{ cam: GeoCam; children?: (p: GeoProj, cam: GeoCam) => React.ReactNode; dim?: number }> = ({ cam, children, dim = 0 }) => {
  const OW = 3840, OH = 2160;
  const s = OW / cam.w;
  const vx0 = cam.x - cam.w / 2, vy0 = cam.y - (cam.w * OH) / OW / 2, vx1 = vx0 + cam.w, vy1 = vy0 + (cam.w * OH) / OW;
  const proj: GeoProj = (lat, lon) => {
    const [x, y] = ll(lat, lon);
    return [OW / 2 + (x - cam.x) * s, OH / 2 + (y - cam.y) * s];
  };
  return (
    <AbsoluteFill style={{ background: '#ece2cc', overflow: 'hidden' }}>
      {PLATES.map((p, i) => {
        const b = bounds(p);
        // how far the view sits inside this image, as a share of the view width (negative = an edge shows)
        const m = Math.min(vx0 - b.x0, b.x1 - vx1, vy0 - b.y0, b.y1 - vy1) / cam.w;
        const a = i === 0 ? 1 : ease((m + 0.01) / 0.05);
        if (a <= 0) return null;
        return (
          <Img key={p.src} src={staticFile(p.src)} style={{
            position: 'absolute', left: OW / 2 + (b.x0 - cam.x) * s, top: OH / 2 + (b.y0 - cam.y) * s,
            width: p.w * b.k * s, height: p.h * b.k * s, maxWidth: 'none', opacity: a,
          }} />
        );
      })}
      {dim > 0 ? <AbsoluteFill style={{ background: `rgba(20,14,8,${dim})` }} /> : null}
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 58%, rgba(30,20,10,0.42) 100%)' }} />
      {children ? children(proj, cam) : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- pixel-style marks
const stepped = (a: number) => Math.round(Math.max(0, Math.min(1, a)) * 4) / 4;
// a pin that drops onto its spot: a square pixel head with a number, and a short stem to the exact point
export const PixPin: React.FC<{ x: number; y: number; a: number; num?: number | string; color?: string; size?: number }> = ({ x, y, a, num, color = PINRED, size = 1 }) => {
  if (a <= 0) return null;
  const B = PX * 2 * size; // block
  const drop = (1 - ease(Math.min(1, a * 1.6))) * B * 10;
  const head = B * 8;
  const op = stepped(a * 2);
  return (
    <div style={{ position: 'absolute', left: x, top: y - drop, opacity: op }}>
      {/* ground mark at the exact spot */}
      <div style={{ position: 'absolute', left: -B, top: drop - B / 2, width: B * 2, height: B, background: 'rgba(0,0,0,0.45)' }} />
      {/* stem */}
      <div style={{ position: 'absolute', left: -B / 2, top: -B * 4, width: B, height: B * 4, background: '#1a120c' }} />
      {/* head */}
      <div style={{
        position: 'absolute', left: -head / 2, top: -B * 4 - head, width: head, height: head, background: color,
        boxShadow: `inset ${-B / 2}px ${-B / 2}px 0 rgba(0,0,0,0.35), inset ${B / 2}px ${B / 2}px 0 rgba(255,255,255,0.25), 0 0 0 ${B / 2}px #1a120c, ${B / 2}px ${B / 2}px 0 ${B / 2}px rgba(0,0,0,0.5)`,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}>{num !== undefined ? <Digits text={String(num)} b={head / 11} /> : null}</div>
    </div>
  );
};

// hand-made 5x7 pixel digits, so no typeface can make a 5 look like an S
const GLYPH: Record<string, string[]> = {
  '1': ['..#..', '.##..', '..#..', '..#..', '..#..', '..#..', '.###.'],
  '2': ['.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####'],
  '3': ['####.', '....#', '....#', '.###.', '....#', '....#', '####.'],
  '4': ['...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.'],
  '5': ['#####', '#....', '####.', '....#', '....#', '#...#', '.###.'],
  '6': ['.###.', '#....', '#....', '####.', '#...#', '#...#', '.###.'],
  '7': ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'],
  '8': ['.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.'],
  '9': ['.###.', '#...#', '#...#', '.####', '....#', '....#', '.###.'],
  '0': ['.###.', '#...#', '#..##', '#.#.#', '##..#', '#...#', '.###.'],
};
export const Digits: React.FC<{ text: string; b: number; color?: string }> = ({ text, b, color = CREAM }) => {
  const chars = text.split('').filter((c) => GLYPH[c]);
  const W = chars.length * 6 - 1;
  return (
    <svg width={W * b} height={7 * b} style={{ display: 'block' }} shapeRendering="crispEdges">
      {chars.map((c, k) => GLYPH[c].map((row, y) => row.split('').map((ch, x) => (ch === '#' ? <rect key={`${k}-${x}-${y}`} x={(k * 6 + x) * b} y={y * b} width={b} height={b} fill={color} /> : null))))}
    </svg>
  );
};

// a label plate pointing at a place; side says where the plate sits relative to the point
export const PixLabel: React.FC<{ x: number; y: number; a: number; text: string; sub?: string; side?: 'u' | 'd' | 'l' | 'r'; size?: number; color?: string; dot?: boolean; gap?: number }> = ({ x, y, a, text, sub, side = 'u', size = 84, color = CREAM, dot = true, gap = 90 }) => {
  const op = stepped(a);
  if (op <= 0) return null;
  const tr = side === 'u' ? 'translate(-50%,-100%)' : side === 'd' ? 'translate(-50%,0)' : side === 'l' ? 'translate(-100%,-50%)' : 'translate(0,-50%)';
  const ox = side === 'l' ? -gap : side === 'r' ? gap : 0, oy = side === 'u' ? -gap : side === 'd' ? gap : 0;
  return (
    <>
      {dot ? (
        <>
          <div style={{ position: 'absolute', left: Math.min(x, x + ox) - PX / 2, top: Math.min(y, y + oy) - PX / 2, width: Math.abs(ox) + PX, height: Math.abs(oy) + PX, background: '#1a120c', opacity: op }} />
          <div style={{ position: 'absolute', left: x - PX * 3, top: y - PX * 3, width: PX * 6, height: PX * 6, background: color === CREAM ? AMBER : color, boxShadow: `0 0 0 ${PX}px #1a120c`, opacity: op }} />
        </>
      ) : null}
      <div style={{
        position: 'absolute', left: x + ox, top: y + oy, transform: tr, opacity: op,
        background: 'rgba(14,10,8,0.9)', border: `${PX}px solid ${color}`, boxShadow: `${PX}px ${PX}px 0 rgba(0,0,0,0.55)`,
        padding: `${PX * 3}px ${PX * 6}px ${PX * 4}px`, fontFamily: FONT, fontWeight: 700, color, fontSize: size, lineHeight: 1, whiteSpace: 'nowrap', textAlign: 'center',
        fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0',
      }}>
        {pixText(text, size)}
        {sub ? <div style={{ fontSize: size * 0.62, fontWeight: 500, color: AMBER, marginTop: PX * 3 }}>{pixText(sub, size * 0.62)}</div> : null}
      </div>
    </>
  );
};

// a stepped arrow drawn between two screen points, revealed by u
export const PixArrow: React.FC<{ x0: number; y0: number; x1: number; y1: number; u: number; color?: string; w?: number }> = ({ x0, y0, x1, y1, u, color = AMBER, w = PX * 4 }) => {
  if (u <= 0) return null;
  const e = ease(u);
  const xe = x0 + (x1 - x0) * e, ye = y0 + (y1 - y0) * e;
  const ang = Math.atan2(y1 - y0, x1 - x0);
  const len = Math.hypot(xe - x0, ye - y0);
  const hd = w * 3.2;
  return (
    <div style={{ position: 'absolute', left: x0, top: y0, transform: `rotate(${ang}rad)`, transformOrigin: '0 0' }}>
      <div style={{ position: 'absolute', left: 0, top: -w / 2, width: Math.max(0, len - hd * 0.6), height: w, background: color, boxShadow: `0 0 0 ${PX}px #1a120c` }} />
      <div style={{ position: 'absolute', left: len - hd, top: -hd / 2, width: 0, height: 0, borderTop: `${hd / 2}px solid transparent`, borderBottom: `${hd / 2}px solid transparent`, borderLeft: `${hd}px solid ${color}`, filter: 'drop-shadow(0 0 3px #1a120c)' }} />
    </div>
  );
};

export const MapCredit: React.FC<{ text?: string; a?: number }> = ({ text = MAP_CREDIT, a = 1 }) => (
  <div style={{ position: 'absolute', right: 56, top: 2160 - 70, opacity: 0.85 * a, fontFamily: "'Inter', sans-serif", fontSize: 30, color: '#f3ead8', textShadow: '0 2px 6px rgba(0,0,0,0.95)' }}>{text}</div>
);

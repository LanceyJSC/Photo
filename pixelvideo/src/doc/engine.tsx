// The documentary engine: real archive images and maps under a slow camera, with clean overlays
// (spotlights on documents, pins and routes on maps, quote cards, name straps, source credits),
// cross-dissolves between shots, chapter cards and captions.
import React from 'react';
import { AbsoluteFill, Img, staticFile, useVideoConfig } from 'remotion';

export const SANS = "'Inter', sans-serif";
export const SERIF = "'EB Garamond', serif";
export const MONO = "'Courier Prime', monospace";
export const PIXEL = "'Pixelify Sans', monospace";
export const INK = '#2a211a';
export const PAPER = '#ece2cc';
export const RED = '#b3261e';
export const AMBER = '#f0b44c';
export const CREAM = '#f6efe0';

export const clamp01 = (u: number) => (u < 0 ? 0 : u > 1 ? 1 : u);
export const ease = (u: number) => { const v = clamp01(u); return v * v * (3 - 2 * v); };
export const ramp = (t: number, t0: number, d: number) => (d <= 0 ? (t >= t0 ? 1 : 0) : clamp01((t - t0) / d));
export const fade = (t: number, t0: number, t1: number, f = 0.5) => Math.min(ease(ramp(t, t0, f)), 1 - ease(ramp(t, t1 - f, f)));
export const lerp = (a: number, b: number, u: number) => a + (b - a) * u;

// ---------------------------------------------------------------- camera over an image
// cx, cy: centre in image pixels; w: width of the view in image pixels on the 16:9 frame.
export type Cam = { cx: number; cy: number; w: number };
export const camLerp = (a: Cam, b: Cam, u: number): Cam => {
  const e = ease(u);
  // zoom in log space so pushes feel even
  const w = Math.exp(lerp(Math.log(a.w), Math.log(b.w), e));
  return { cx: lerp(a.cx, b.cx, e), cy: lerp(a.cy, b.cy, e), w };
};
// keyframed camera: [time, cam][] with eased moves between keys
export const camKeys = (keys: [number, Cam][], t: number): Cam => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) return camLerp(keys[i - 1][1], keys[i][1], (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]));
  return keys[keys.length - 1][1];
};
// the frame a scene is laid out in: the video's own size, unless a parent says otherwise
// (the D-Day Short shows a 16:9 scene scaled inside its 9:16 frame)
export const FrameCtx = React.createContext<{ width: number; height: number } | null>(null);
export const useFrame = () => { const v = useVideoConfig(); return React.useContext(FrameCtx) ?? v; };
export type Proj = { s: number; p: (x: number, y: number) => [number, number]; OW: number; OH: number };
export const useProj = (cam: Cam): Proj => {
  const { width: OW, height: OH } = useFrame();
  const s = 3840 / cam.w; // the same scale in the 9:16 Short, which simply shows a narrower, taller window
  return { s, OW, OH, p: (x, y) => [OW / 2 + (x - cam.cx) * s, OH / 2 + (y - cam.cy) * s] };
};

// An image (map, document or photograph) seen through the camera.
export const Plate: React.FC<{
  src: string; iw: number; ih: number; cam: Cam; desk?: boolean; bg?: string; tone?: string;
  children?: (pr: Proj) => React.ReactNode;
}> = ({ src, iw, ih, cam, desk, bg, tone, children }) => {
  const pr = useProj(cam);
  const [x, y] = pr.p(0, 0);
  return (
    <AbsoluteFill style={{ background: bg ?? (desk ? 'radial-gradient(ellipse at 50% 45%, #2b241d 0%, #15110d 70%, #0b0907 100%)' : PAPER), overflow: 'hidden' }}>
      <Img src={staticFile(src)} style={{
        position: 'absolute', left: x, top: y, width: iw * pr.s, height: ih * pr.s, maxWidth: 'none',
        boxShadow: desk ? `0 ${0.012 * iw * pr.s}px ${0.05 * iw * pr.s}px rgba(0,0,0,0.75)` : undefined,
        filter: tone,
      }} />
      {children ? children(pr) : null}
    </AbsoluteFill>
  );
};

// soft dark edges over everything, like a lens
export const Vignette: React.FC<{ k?: number }> = ({ k = 0.45 }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,${k}) 100%)`, pointerEvents: 'none' }} />
);

// ---------------------------------------------------------------- overlays (screen space, 4K pixels)
type R = [number, number, number, number];
// Dim everything except some rectangles, and outline them.
export const Spotlight: React.FC<{ rects: R[]; a: number; dim?: number; color?: string }> = ({ rects, a, dim = 0.62, color = AMBER }) => {
  const { width: OW, height: OH } = useFrame();
  if (a <= 0) return null;
  const id = `m${rects.map((r) => r.map(Math.round).join('_')).join('-')}`;
  return (
    <svg width={OW} height={OH} style={{ position: 'absolute', left: 0, top: 0 }}>
      <defs>
        <mask id={id}>
          <rect x={0} y={0} width={OW} height={OH} fill="white" />
          {rects.map(([x, y, w, h], i) => <rect key={i} x={x - 18} y={y - 14} width={w + 36} height={h + 28} rx={14} fill="black" />)}
        </mask>
      </defs>
      <rect x={0} y={0} width={OW} height={OH} fill={`rgba(8,6,4,${dim * a})`} mask={`url(#${id})`} />
      {rects.map(([x, y, w, h], i) => (
        <rect key={i} x={x - 18} y={y - 14} width={w + 36} height={h + 28} rx={14} fill="none" stroke={color} strokeWidth={7}
          strokeDasharray={2 * (w + h + 100)} strokeDashoffset={2 * (w + h + 100) * (1 - a)} />
      ))}
    </svg>
  );
};

// A numbered or plain pin with a label card.
export const Pin: React.FC<{ x: number; y: number; a: number; title?: string; sub?: string; num?: number | string; side?: 'r' | 'l' | 'u' | 'd'; color?: string; scale?: number }> = ({ x, y, a, title, sub, num, side = 'r', color = RED, scale = 1 }) => {
  if (a <= 0) return null;
  const r = 34 * scale * (0.6 + 0.4 * ease(a));
  const la = ease(ramp(a, 0.3, 0.7));
  const off = 70 * scale;
  const pos: React.CSSProperties =
    side === 'r' ? { left: x + off, top: y, transform: 'translateY(-50%)' } :
    side === 'l' ? { right: undefined, left: x - off, top: y, transform: 'translate(-100%,-50%)' } :
    side === 'u' ? { left: x, top: y - off, transform: 'translate(-50%,-100%)' } :
    { left: x, top: y + off, transform: 'translate(-50%,0)' };
  return (
    <>
      <svg style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }} width={1} height={1}>
        <circle cx={x} cy={y} r={r * 2.2} fill={color} opacity={0.18 * a} />
        <circle cx={x} cy={y} r={r} fill={color} stroke={CREAM} strokeWidth={7 * scale} opacity={a} />
        {num !== undefined ? <text x={x} y={y + 14 * scale} textAnchor="middle" fontFamily={SANS} fontWeight={800} fontSize={40 * scale} fill={CREAM} opacity={a}>{num}</text> : null}
      </svg>
      {title ? (
        <div style={{ position: 'absolute', ...pos, opacity: la, background: 'rgba(22,17,12,0.9)', color: CREAM, padding: `${18 * scale}px ${30 * scale}px`, borderLeft: `${10 * scale}px solid ${color}`, fontFamily: SANS, whiteSpace: 'nowrap', boxShadow: '0 10px 30px rgba(0,0,0,0.45)' }}>
          <div style={{ fontSize: 58 * scale, fontWeight: 700, lineHeight: 1.1 }}>{title}</div>
          {sub ? <div style={{ fontSize: 42 * scale, fontWeight: 500, opacity: 0.8, marginTop: 6 }}>{sub}</div> : null}
        </div>
      ) : null}
    </>
  );
};

// A line drawn along points, revealed by u (0..1).
export const Route: React.FC<{ pts: [number, number][]; u: number; color?: string; width?: number; dash?: boolean; arrow?: boolean; glow?: boolean }> = ({ pts, u, color = RED, width = 14, dash, arrow, glow = true }) => {
  if (u <= 0 || pts.length < 2) return null;
  let L = 0;
  const seg = pts.slice(1).map((p, i) => { const d = Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]); L += d; return d; });
  let left = L * clamp01(u);
  const shown: [number, number][] = [pts[0]];
  for (let i = 0; i < seg.length && left > 0; i++) {
    const k = Math.min(1, left / seg[i]);
    shown.push([lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k)]);
    left -= seg[i];
  }
  const d = shown.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const end = shown[shown.length - 1], pre = shown[Math.max(0, shown.length - 2)];
  const ang = Math.atan2(end[1] - pre[1], end[0] - pre[0]);
  const ah = width * 3.2;
  return (
    <svg style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }} width={1} height={1}>
      {glow ? <path d={d} stroke="rgba(255,248,230,0.85)" strokeWidth={width * 2.2} fill="none" strokeLinecap="round" strokeLinejoin="round" /> : null}
      <path d={d} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash ? `${width * 2.4} ${width * 1.6}` : undefined} />
      {arrow && u > 0.05 ? (
        <path d={`M${end[0] + Math.cos(ang) * ah * 0.6},${end[1] + Math.sin(ang) * ah * 0.6} L${end[0] + Math.cos(ang + 2.5) * ah},${end[1] + Math.sin(ang + 2.5) * ah} L${end[0] + Math.cos(ang - 2.5) * ah},${end[1] + Math.sin(ang - 2.5) * ah} Z`} fill={color} />
      ) : null}
    </svg>
  );
};

// A small text label on a map or document.
export const Tag: React.FC<{ x: number; y: number; a: number; text: string; size?: number; dark?: boolean; anchor?: 'c' | 'l' | 'r'; color?: string }> = ({ x, y, a, text, size = 52, dark = true, anchor = 'c', color }) => {
  if (a <= 0) return null;
  const tx = anchor === 'c' ? '-50%' : anchor === 'r' ? '-100%' : '0%';
  return (
    <div style={{ position: 'absolute', left: x, top: y, transform: `translate(${tx},-50%)`, opacity: ease(a), background: dark ? 'rgba(22,17,12,0.88)' : 'rgba(246,239,224,0.92)', color: color ?? (dark ? CREAM : INK), fontFamily: SANS, fontWeight: 700, fontSize: size, padding: `${size * 0.22}px ${size * 0.45}px`, whiteSpace: 'nowrap', letterSpacing: 1, boxShadow: '0 6px 20px rgba(0,0,0,0.35)' }}>
      {text}
    </div>
  );
};

// A distance bar using real metres.
export const ScaleBar: React.FC<{ s: number; mpp: number; a: number; metres: number; label: string; x?: number; y?: number }> = ({ s, mpp, a, metres, label, x = 140, y = 2160 - 330 }) => {
  if (a <= 0) return null;
  const len = (metres / mpp) * s;
  return (
    <div style={{ position: 'absolute', left: x, top: y, opacity: ease(a), fontFamily: SANS, color: INK }}>
      <div style={{ width: len, height: 18, background: INK, borderLeft: `6px solid ${INK}`, borderRight: `6px solid ${INK}` }} />
      <div style={{ fontSize: 46, fontWeight: 700, marginTop: 10, background: 'rgba(246,239,224,0.85)', display: 'inline-block', padding: '4px 14px' }}>{label}</div>
    </div>
  );
};

// ---------------------------------------------------------------- text panels
export const QuoteCard: React.FC<{ lines: string[]; by?: string; a: number; x?: number; y?: number; w?: number; size?: number }> = ({ lines, by, a, x = 2120, y = 420, w = 1500, size = 96 }) => {
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w, opacity: ease(a), transform: `translateY(${(1 - ease(a)) * 30}px)`, background: 'rgba(246,239,224,0.96)', color: INK, padding: '70px 80px', boxShadow: '0 30px 80px rgba(0,0,0,0.55)', borderTop: `12px solid ${RED}` }}>
      {lines.map((l, i) => <div key={i} style={{ fontFamily: SERIF, fontStyle: 'italic', fontSize: size, lineHeight: 1.18 }}>{l}</div>)}
      {by ? <div style={{ fontFamily: SANS, fontSize: 46, fontWeight: 600, marginTop: 40, color: '#6b5a49' }}>{by}</div> : null}
    </div>
  );
};

// a name strap for people, lower left
export const Strap: React.FC<{ name: string; role: string; a: number; x?: number; y?: number }> = ({ name, role, a, x = 170, y = 1460 }) => {
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y, opacity: ease(a), transform: `translateX(${(1 - ease(a)) * -40}px)`, fontFamily: SANS }}>
      <div style={{ background: CREAM, color: INK, fontSize: 84, fontWeight: 800, padding: '18px 44px', display: 'inline-block' }}>{name}</div>
      <div style={{ background: RED, color: CREAM, fontSize: 50, fontWeight: 600, padding: '12px 44px', display: 'block', width: 'fit-content' }}>{role}</div>
    </div>
  );
};

// source line, bottom right
export const Credit: React.FC<{ text: string; a?: number }> = ({ text, a = 1 }) => {
  const { height } = useFrame();
  return <div style={{ position: 'absolute', right: 60, top: height - 74, opacity: 0.8 * a, fontFamily: SANS, fontSize: 32, color: '#efe6d6', textShadow: '0 2px 6px rgba(0,0,0,0.9)' }}>{text}</div>;
};

// a title at the top of a diagram or map
export const Head: React.FC<{ text: string; sub?: string; a: number; dark?: boolean }> = ({ text, sub, a, dark }) => {
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, top: 120, textAlign: 'center', opacity: ease(a), color: dark ? CREAM : INK }}>
      <div style={{ fontFamily: SERIF, fontSize: 130, fontWeight: 600, lineHeight: 1.05 }}>{text}</div>
      {sub ? <div style={{ fontFamily: SANS, fontSize: 54, fontWeight: 500, marginTop: 18, opacity: 0.75 }}>{sub}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- shots and transitions
export type DShot = { t0: number; fade?: number; el: (T: number) => React.ReactNode };
export const DocShots: React.FC<{ t: number; shots: DShot[] }> = ({ t, shots }) => {
  let k = 0;
  for (let i = 0; i < shots.length; i++) if (t >= shots[i].t0) k = i;
  const cur = shots[k];
  const f = cur.fade ?? 0.8;
  const u = k > 0 && f > 0 ? ease((t - cur.t0) / f) : 1;
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      {u < 1 ? <AbsoluteFill>{shots[k - 1].el(t)}</AbsoluteFill> : null}
      <AbsoluteFill style={{ opacity: u }}>{cur.el(t)}</AbsoluteFill>
    </AbsoluteFill>
  );
};

// Chapter card: a dark title page that holds for a few seconds over the opening of each chapter.
export const ChapterCard: React.FC<{ t: number; n: number; title: string; dur?: number }> = ({ t, n, title, dur = 3.6 }) => {
  const a = fade(t, 0, dur, 0.6);
  if (a <= 0) return null;
  const words = ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten'];
  return (
    <AbsoluteFill style={{ background: `rgba(14,11,8,${0.94 * a})`, alignItems: 'center', justifyContent: 'center', flexDirection: 'column', fontFamily: SERIF, color: CREAM }}>
      <div style={{ opacity: a, fontFamily: SANS, fontSize: 52, letterSpacing: 18, fontWeight: 600, color: AMBER }}>PART {words[n - 1].toUpperCase()}</div>
      <div style={{ opacity: a, width: 520 * ease(ramp(t, 0.2, 1.2)), height: 5, background: AMBER, margin: '44px 0' }} />
      <div style={{ opacity: a, fontSize: 210, fontWeight: 500, transform: `translateY(${(1 - ease(ramp(t, 0, 1))) * 24}px)` }}>{title}</div>
    </AbsoluteFill>
  );
};

// Captions: clean, two lines at most, bottom centre.
export type Word = { t: string; s: number; e: number };
export const DocCaption: React.FC<{ t: number; chunks: Word[][]; portrait?: boolean }> = ({ t, chunks, portrait }) => {
  const c = chunks.find((ch) => t >= ch[0].s - 0.05 && t <= ch[ch.length - 1].e + 0.25);
  if (!c) return null;
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, bottom: portrait ? 760 : 150, display: 'flex', justifyContent: 'center', padding: '0 300px' }}>
      <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: portrait ? 92 : 76, lineHeight: 1.25, color: '#fff', textAlign: 'center', textShadow: '0 0 14px rgba(0,0,0,0.95), 0 4px 10px rgba(0,0,0,0.9), 0 0 3px #000', maxWidth: portrait ? 1800 : 2700 }}>
        {c.map((w, i) => <span key={i} style={{ color: t >= w.s ? '#fff' : 'rgba(255,255,255,0.72)' }}>{w.t}{i < c.length - 1 ? ' ' : ''}</span>)}
      </div>
    </div>
  );
};

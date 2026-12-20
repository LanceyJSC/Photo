// Text drawn over the pixel art in a pixel typeface. One art pixel = 6 px at 4K, so borders and shadows use 6 px steps.
import { pixText } from './pixnum';
import React from 'react';
import { AbsoluteFill, interpolate } from 'remotion';

export const PX = 6;
export const AMBER = '#ffb347';
const FONT = "'Pixelify Sans', monospace";

const appear = (t: number, t0: number, t1?: number, f = 0.25) => {
  const a = interpolate(t, [t0, t0 + f], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const b = t1 === undefined ? 1 : interpolate(t, [t1, t1 + f], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return Math.min(a, b);
};
// step the opacity like old hardware would: 4 levels
const stepped = (a: number) => Math.round(a * 4) / 4;

const box: React.CSSProperties = {
  background: 'rgba(8,8,18,0.82)',
  border: `${PX}px solid #f4e6c4`,
  boxShadow: `${PX}px ${PX}px 0 0 rgba(0,0,0,0.6)`,
  padding: `${PX * 3}px ${PX * 6}px ${PX * 4}px`,
  fontFamily: FONT,
  color: '#fff6e0',
  lineHeight: 1,
  whiteSpace: 'nowrap',
  fontVariantLigatures: 'none',
  fontFeatureSettings: '"liga" 0, "calt" 0',
};

export type NoteT = { text: string; t0: number; t1?: number; kind: 'title' | 'pill' | 'big' | 'sub'; color?: string };

export const Notes: React.FC<{ t: number; notes: NoteT[]; portrait?: boolean }> = ({ t, notes, portrait }) => {
  const titles = notes.filter((n) => (n.kind === 'title' || n.kind === 'sub') && appear(t, n.t0, n.t1) > 0);
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', top: portrait ? 330 : PX * 22, left: 0, right: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: PX * 4 }}>
        {titles.map((n, i) => {
          const a = stepped(appear(t, n.t0, n.t1));
          return (
            <div key={i} style={{ ...box, fontSize: n.kind === 'title' ? 120 : 78, fontWeight: 700, color: n.color ?? (n.kind === 'sub' ? AMBER : '#fff6e0'), opacity: a, transform: `translateY(${(1 - a) * PX * 3}px)` }}>
              {pixText(n.text, n.kind === 'title' ? 120 : 78)}
            </div>
          );
        })}
      </div>
      {notes.filter((n) => n.kind === 'pill').map((n, i) => {
        const a = stepped(appear(t, n.t0, n.t1));
        return a > 0 ? (
          <div key={'p' + i} style={{ ...box, position: 'absolute', top: portrait ? 180 : PX * 22, right: portrait ? undefined : PX * 24, left: portrait ? '50%' : undefined, translate: portrait ? '-50% 0' : undefined, fontSize: 72, fontWeight: 600, color: n.color ?? AMBER, opacity: a, border: `${PX}px solid ${n.color ?? AMBER}` }}>
            {pixText(n.text, 72)}
          </div>
        ) : null;
      })}
      {notes.filter((n) => n.kind === 'big').map((n, i) => {
        const a = stepped(appear(t, n.t0, n.t1, 0.35));
        return a > 0 ? (
          <AbsoluteFill key={'b' + i} style={{ alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ fontFamily: FONT, fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0', fontWeight: 700, fontSize: portrait ? 190 : 300, textAlign: 'center', lineHeight: 1.05, whiteSpace: portrait ? 'normal' : 'nowrap', maxWidth: portrait ? 1900 : undefined, color: n.color ?? '#fff6e0', opacity: a, letterSpacing: PX * 2, textShadow: `${PX * 2}px ${PX * 2}px 0 #000, ${PX * 2}px 0 0 #000, 0 ${PX * 2}px 0 #000, -${PX}px -${PX}px 0 #000`, transform: `scale(${0.9 + 0.1 * a})` }}>
              {pixText(n.text, portrait ? 190 : 300)}
            </div>
          </AbsoluteFill>
        ) : null;
      })}
    </AbsoluteFill>
  );
};

export type Word = { t: string; s: number; e: number };

export const Caption: React.FC<{ t: number; chunks: Word[][]; portrait?: boolean }> = ({ t, chunks, portrait }) => {
  const c = chunks.find((ch) => t >= ch[0].s - 0.05 && t < ch[ch.length - 1].e + 0.25);
  if (!c) return null;
  return (
    <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: portrait ? 820 : PX * 18 }}>
      <div style={{ ...box, border: 'none', boxShadow: 'none', background: 'rgba(6,6,14,0.78)', fontSize: 96, fontWeight: 600, padding: `${PX * 3}px ${PX * 7}px ${PX * 4}px` }}>
        {c.map((w, i) => (
          <span key={i} style={{ color: t >= w.s && t < w.e + 0.02 ? AMBER : '#fff6e0', marginRight: i < c.length - 1 ? 26 : 0 }}>{w.t}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const Heading: React.FC<{ t: number; chapter: number; title: string }> = ({ t, chapter, title }) => {
  const a = stepped(Math.min(appear(t, 0.2), appear(t, 0.2, 3.4)));
  if (a <= 0) return null;
  return (
    <div style={{ position: 'absolute', top: PX * 20, left: PX * 22, opacity: a, fontFamily: FONT, fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <div style={{ fontSize: 48, color: AMBER, letterSpacing: PX, fontWeight: 600 }}>CHAPTER {chapter}</div>
      <div style={{ fontSize: 96, color: '#fff6e0', fontWeight: 700, textShadow: `${PX}px ${PX}px 0 #000` }}>{title}</div>
    </div>
  );
};

// The closing card: channel name, slogan and a pixel subscribe button, over the last shot.
export const EndCard: React.FC<{ t: number; line1: string; line2: string; portrait?: boolean }> = ({ t, line1, line2, portrait }) => {
  const a = stepped(appear(t, 0.1, undefined, 0.4));
  const b = stepped(appear(t, 0.7, undefined, 0.3));
  if (a <= 0) return null;
  const press = t > 1.6 && t < 1.9;
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: PX * 10, fontFamily: FONT, fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0', background: `rgba(4,4,10,${(portrait ? 0.78 : 0.55) * a})` }}>
      <div style={{ fontSize: portrait ? 150 : 200, fontWeight: 700, color: '#fff6e0', opacity: a, textShadow: `${PX * 2}px ${PX * 2}px 0 #000`, textAlign: 'center', lineHeight: 1.05 }}>{line1}</div>
      <div style={{ fontSize: portrait ? 72 : 88, fontWeight: 600, color: AMBER, opacity: a, textAlign: 'center' }}>{line2}</div>
      <div style={{ ...box, opacity: b, fontSize: 90, fontWeight: 700, background: '#c8321e', border: `${PX}px solid #fff6e0`, marginTop: PX * 8,
        transform: press ? `translate(${PX}px, ${PX}px)` : undefined, boxShadow: press ? 'none' : box.boxShadow }}>SUBSCRIBE</div>
    </AbsoluteFill>
  );
};

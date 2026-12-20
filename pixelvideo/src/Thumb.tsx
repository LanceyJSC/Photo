// Thumbnail: the shadow in the archway, the title, and one question.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { PixelCanvas } from './PixelCanvas';
import { alley } from './px/alley';

const FONT = "'Pixelify Sans', monospace";
export const Thumb: React.FC = () => (
  <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
    <PixelCanvas t={2} shots={[{ t0: 0, draw: (p, t) => alley(p, t, 120, { shadow: 1, fog: 1.2 }), cam: () => ({ z: 1.35, x: 380, y: 215 }) }]} />
    <AbsoluteFill style={{ justifyContent: 'center', paddingLeft: 170, fontFamily: FONT }}>
      <div style={{ fontSize: 330, fontWeight: 700, color: '#fff6e0', lineHeight: 0.95, textShadow: '18px 18px 0 #000, 12px 0 0 #000, 0 12px 0 #000' }}>JACK<br />THE<br />RIPPER</div>
      <div style={{ marginTop: 50, display: 'inline-block', alignSelf: 'flex-start', background: '#c8321e', color: '#fff6e0', fontSize: 130, fontWeight: 700, padding: '18px 48px 30px', border: '12px solid #fff6e0', boxShadow: '12px 12px 0 #000' }}>WHO WAS HE?</div>
    </AbsoluteFill>
  </AbsoluteFill>
);

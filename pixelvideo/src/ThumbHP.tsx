// Thumbnail in the hand-placed style: the figure at the end of the alley, the title, one question.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { HPShots } from './hp/HPShots';
import { alley } from './hp/sets1';

const FONT = "'Pixelify Sans', monospace";
export const ThumbHP: React.FC = () => (
  <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
    <HPShots t={2} shots={[{ t0: 0, draw: (f, t) => alley(f, t, { shadow: 1, fog: 1.1 }), cam: () => ({ z: 1.4, x: 172, y: 148 }) }]} />
    <AbsoluteFill style={{ justifyContent: 'center', paddingLeft: 170, fontFamily: FONT }}>
      <div style={{ fontSize: 330, fontWeight: 700, color: '#fff6e0', lineHeight: 0.95, textShadow: '18px 18px 0 #000, 12px 0 0 #000, 0 12px 0 #000' }}>JACK<br />THE<br />RIPPER</div>
      <div style={{ marginTop: 50, display: 'inline-block', alignSelf: 'flex-start', background: '#c8321e', color: '#fff6e0', fontSize: 130, fontWeight: 700, padding: '18px 48px 30px', border: '12px solid #fff6e0', boxShadow: '12px 12px 0 #000' }}>WHO WAS HE?</div>
    </AbsoluteFill>
  </AbsoluteFill>
);

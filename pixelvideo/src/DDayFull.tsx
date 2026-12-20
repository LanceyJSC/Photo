// D-Day: the whole documentary on one narration clock (dday.json), section by section.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/dday.json';
import { DDayOpenLayers } from './DDayOpen';
import { DDaySec1Layers, S1_T0 } from './DDaySec1';
import { DDaySec2Layers, S2_T0 } from './DDaySec2';
import { DDaySec3Layers, S3_T0 } from './DDaySec3';
import { DDaySec4Layers, S4_T0 } from './DDaySec4';
import { DDaySec5Layers, S5_T0 } from './DDaySec5';

export const DDAY_LEN = Math.ceil((data as { duration: number }).duration * 30) / 30;
const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const DDayLayers: React.FC<{ t: number }> = ({ t }) =>
  t < S1_T0 ? <DDayOpenLayers t={t} /> : t < S2_T0 ? <DDaySec1Layers t={t} /> : t < S3_T0 ? <DDaySec2Layers t={t} /> : t < S4_T0 ? <DDaySec3Layers t={t} /> : t < S5_T0 ? <DDaySec4Layers t={t} /> : <DDaySec5Layers t={t} />;

export const DDayFull: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <DDayLayers t={frame / fps} />
      <Audio src={staticFile('dday-mix.wav')} />
    </AbsoluteFill>
  );
};
// one section at a time, for checking (global clock from t0)
export const DDayPart: React.FC<{ t0: number }> = ({ t0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <DDayLayers t={t0 + frame / fps} />
      <Audio src={staticFile('dday-mix.wav')} startFrom={Math.round(t0 * fps)} />
    </AbsoluteFill>
  );
};

// Thumbnail: the German sentry on the bluff and the fleet on the horizon at dawn (pixel frame from the opening).
import { Img } from 'remotion';
import { pixText } from './pixnum';
const TF = "'Pixelify Sans', monospace";
export const DDayThumb: React.FC = () => {
  const z = 1.35, s = 8 * z, cx = 178, cy = 118;
  return (
    <AbsoluteFill style={{ ...STYLE, overflow: 'hidden' }}>
      <Img src={staticFile('dday/dawn/f0391.png')} style={{ position: 'absolute', left: Math.round(1920 - cx * s), top: Math.round(1080 - cy * s), width: 960 * s, height: 270 * s, maxWidth: 'none', imageRendering: 'pixelated' }} />
      <AbsoluteFill style={{ background: 'linear-gradient(90deg, rgba(0,0,0,0) 30%, rgba(6,8,14,0.55) 62%, rgba(6,8,14,0.7) 100%)' }} />
      <div style={{ position: 'absolute', right: 150, top: 300, textAlign: 'right', fontFamily: TF, fontVariantLigatures: 'none' }}>
        <div style={{ fontSize: 120, color: '#ffb347', fontWeight: 700, letterSpacing: 6, textShadow: '8px 8px 0 #000' }}>{pixText('6 JUNE 1944', 120)}</div>
        <div style={{ fontSize: 560, color: '#fff6e0', fontWeight: 700, lineHeight: 0.95, textShadow: '18px 18px 0 #000' }}>{pixText('D-DAY', 560)}</div>
        <div style={{ display: 'inline-block', marginTop: 40, background: '#c8321e', border: '12px solid #fff6e0', padding: '20px 50px 28px', fontSize: 150, color: '#fff6e0', fontWeight: 700, boxShadow: '14px 14px 0 #000' }}>{pixText('HOW IT WORKED', 150)}</div>
      </div>
    </AbsoluteFill>
  );
};

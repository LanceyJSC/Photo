// D-Day Short (portrait): the Pegasus Bridge story, the same narration as the documentary's 298.6-341.2 s
// (dday-short.json has identical word timings offset by 298.6 s), with the section 3 shots framed in the middle.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/dday-short.json';
import { Caption, EndCard, Word } from './Overlay';
import { DDaySec3Layers, S3_T0 } from './DDaySec3';
import { FONT, PX, AMB, CRM, ramp } from './dd/doc';
import { pixText } from './pixnum';
import { FrameCtx } from './doc/engine';

const chunks = data.chunks as Word[][];
export const DDAY_SHORT_LEN = data.duration;
const OFF = S3_T0;                                         // short time + OFF = documentary time
const END = chunks[chunks.length - 1].slice(-1)[0].e + 0.5;

export const DDayShort: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const a = Math.round(ramp(t, 0.1, 0.4) * 4) / 4;
  return (
    <AbsoluteFill style={{ background: '#07080b', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <div style={{ position: 'absolute', top: 470, left: 0, right: 0, textAlign: 'center', fontFamily: FONT, opacity: a }}>
        <div style={{ fontSize: 76, color: AMB, letterSpacing: PX }}>{pixText('6 JUNE 1944 · 00:16', 76)}</div>
        <div style={{ fontSize: 150, color: CRM, fontWeight: 700, marginTop: PX * 4, textShadow: `${PX}px ${PX}px 0 #000` }}>{pixText('THE FIRST MEN', 150)}</div>
        <div style={{ fontSize: 150, color: CRM, fontWeight: 700, textShadow: `${PX}px ${PX}px 0 #000` }}>{pixText('OF D-DAY', 150)}</div>
      </div>
      <div style={{ position: 'absolute', left: 0, top: 1060, width: 3840, height: 2160, transform: 'scale(0.5625)', transformOrigin: '0 0', overflow: 'hidden', boxShadow: '0 0 0 12px #f4e6c4' }}>
        <FrameCtx.Provider value={{ width: 3840, height: 2160 }}><DDaySec3Layers t={Math.min(t, END) + OFF} short /></FrameCtx.Provider>
      </div>
      {t < END ? <Caption t={t} chunks={chunks} portrait /> : null}
      {t >= END ? <EndCard t={t - END} line1="Full documentary on the channel" line2="How D-Day Actually Worked" portrait /> : null}
      <Audio src={staticFile('dday-short.wav')} />
    </AbsoluteFill>
  );
};

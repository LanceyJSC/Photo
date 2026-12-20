// The vertical Short in the hand-placed style: the intro and "The letters", framed 9:16, then an end card.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper.json';
import { HPShots } from './hp/HPShots';
import { Caption, EndCard, Notes } from './Overlay';
import { chunks } from './Ripper';
import { planHP } from './RipperHP';

const S = data.scenes;
const A = S[0].end;
const L0 = S[3].start, L1 = S[3].end;
export const SHORT_END_HP = A + (L1 - L0);
export const SHORT_DURATION_HP = SHORT_END_HP + 3;
const full = (t: number) => (t < A ? t : t + (L0 - A));

export const RipperHPShort: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const tf = full(Math.min(t, SHORT_END_HP - 0.001));
  return (
    <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <HPShots t={tf} shots={planHP.shots} portrait />
      {t < SHORT_END_HP ? <Notes t={tf} notes={planHP.notes} portrait /> : null}
      {t < SHORT_END_HP ? <Caption t={tf} chunks={chunks} portrait /> : null}
      {t >= SHORT_END_HP ? <EndCard t={t - SHORT_END_HP} line1="Full video on the channel" line2="Jack the Ripper, explained in pixels" portrait /> : null}
      <Audio src={staticFile('ripper-short.wav')} />
    </AbsoluteFill>
  );
};

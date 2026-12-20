// The vertical Short: the intro and "The letters", taken from the same shots, framed 9:16, then an end card.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper.json';
import { PixelCanvas } from './PixelCanvas';
import { Caption, EndCard, Notes } from './Overlay';
import { chunks, plan } from './Ripper';

const S = data.scenes;
const A = S[0].end;                      // intro ends
const L0 = S[3].start, L1 = S[3].end;    // the letters, in the full video
export const SHORT_END = A + (L1 - L0);   // then 3 s of end card
export const SHORT_DURATION = SHORT_END + 3;
const full = (t: number) => (t < A ? t : t + (L0 - A));

export const RipperShort: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const tf = full(Math.min(t, SHORT_END - 0.001));
  return (
    <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <PixelCanvas t={tf} shots={plan.shots} portrait />
      {t < SHORT_END ? <Notes t={tf} notes={plan.notes} portrait /> : null}
      {t < SHORT_END ? <Caption t={tf} chunks={chunks} portrait /> : null}
      {t >= SHORT_END ? <EndCard t={t - SHORT_END} line1="Full video on the channel" line2="Jack the Ripper, explained in pixels" portrait /> : null}
      <Audio src={staticFile('ripper-short.wav')} />
    </AbsoluteFill>
  );
};

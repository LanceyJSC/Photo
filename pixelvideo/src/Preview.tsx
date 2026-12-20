// Contact sheet: frame N shows preview set N at a fixed time, for checking art without rendering the video.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { PixelCanvas, Shot } from './PixelCanvas';
import { PREVIEWS } from './previews';

export const Preview: React.FC = () => {
  const f = useCurrentFrame();
  const pv = PREVIEWS[Math.min(f, PREVIEWS.length - 1)];
  const shots: Shot[] = [{ t0: 0, draw: pv.draw, cam: pv.cam }];
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <PixelCanvas t={pv.t ?? 1.5} shots={shots} />
    </AbsoluteFill>
  );
};

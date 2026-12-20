// Frame k shows the middle of shot k with all overlays: a contact sheet for checking the whole plan.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Layers, plan, DURATION } from './Ripper';

export const sheetTimes = plan.shots.map((s, k) => {
  const end = k + 1 < plan.shots.length ? plan.shots[k + 1].t0 : DURATION;
  return s.t0 + (end - s.t0) * 0.6;
});
export const RipperSheet: React.FC = () => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ background: '#000' }}><Layers t={sheetTimes[Math.min(f, sheetTimes.length - 1)]} /></AbsoluteFill>;
};

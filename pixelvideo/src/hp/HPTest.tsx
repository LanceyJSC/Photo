import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { HPCanvas } from './HPCanvas';
import { Frame } from './core';
import { whitechapel } from './street';

const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
const scene = (f: Frame, t: number) => whitechapel(f, t, Math.round(80 * ease(t / 10)), { test: true, figure: true });
export const HPTest: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return <HPCanvas t={frame / fps} scene={scene} />;
};

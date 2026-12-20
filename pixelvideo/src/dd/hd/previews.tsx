import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { HDShot, HDraw } from './HDShot';
import { bunkerHD } from './bunker';
import { lookoutHD } from './lookout';

export const HD_PREVIEWS: { name: string; draw: HDraw; t: number }[] = [
  { name: 'lookout', draw: (img, t) => lookoutHD(img, t), t: 3.05 },
  { name: 'bunker', draw: (img, t) => bunkerHD(img, t, { fire: true }), t: 3.05 },
];
export const HDPreview: React.FC = () => {
  const k = useCurrentFrame();
  const p = HD_PREVIEWS[k];
  return <HDShot draw={p.draw} t={p.t} />;
};
// a moving test of the opening shot: a slow push in from the wide view toward the slit
const drawLookout: HDraw = (img, t) => lookoutHD(img, t);
export const HDClip: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return <HDShot draw={drawLookout} t={f / fps} />;
};

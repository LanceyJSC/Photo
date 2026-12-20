import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { PXShot, PDraw } from './PXShot';
import { lookoutPX } from './lookout';
import { postPX } from './post';

const drawLookout: PDraw = (img, t) => lookoutPX(img, t, { noMan: true, fire: false });
const drawPost: PDraw = (img, t) => postPX(img, t);
export const PX_PREVIEWS: { name: string; draw: PDraw; t: number }[] = [
  { name: 'post', draw: drawPost, t: 3.05 },
  { name: 'slit', draw: drawLookout, t: 3.05 },
];
export const PXPreview: React.FC = () => { const k = useCurrentFrame(); const p = PX_PREVIEWS[k]; return <PXShot draw={p.draw} t={p.t} />; };
// Opening test (first narration line): the cutaway of the post with the sentry at the slit; closer on him and his
// binoculars; then what he sees, the view out of the slit, panning along the line of ships.
export const PXClip: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  // narration starts at 0.4 s: "...the Germans watching the coast of Normandy" | "saw something they could hardly
  // believe." (6.3 s) | "The sea was full of ships, from one end of the horizon to the other." (9.0 s)
  if (t < 6.3) return <PXShot draw={drawPost} t={t} />;
  if (t < 8.9) return <PXShot draw={drawPost} t={t} cam={{ z: 2, x: 214, y: 66 }} />;
  const u = Math.min(1, Math.max(0, (t - 9.2) / 3.6)), e = u * u * (3 - 2 * u);
  return <PXShot draw={drawLookout} t={t} cam={{ z: 2, x: 120 + e * 120, y: 57 }} />;
};

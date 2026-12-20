import React from 'react';
import { useCurrentFrame } from 'remotion';
import { HPShots } from './HPShots';
import { HP_PREVIEWS } from './hpPreviews';

export const HPPreview: React.FC = () => {
  const k = useCurrentFrame();
  const p = HP_PREVIEWS[k];
  return <HPShots t={2} shots={[{ t0: 0, draw: p.draw, cam: p.cam ? () => p.cam! : undefined }]} />;
};

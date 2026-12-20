import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill } from 'remotion';
import { Frame, H, W, applyLight, toRGBA } from './core';
import { Scene } from './street';

// The 480x270 frame is copied into a 1920x1080 canvas (4 output pixels per art pixel) and the browser doubles it to 4K
// with hard edges: every art pixel is an exact 8x8 block.
export const HPCanvas: React.FC<{ t: number; scene: (f: Frame, t: number) => Scene }> = ({ t, scene }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const f = new Frame();
    const s = scene(f, t);
    applyLight(f, s.lamps);
    const src = new Uint8ClampedArray(W * H * 4);
    toRGBA(f, src, s.veils);
    const S = 4, OW = W * S, OH = H * S;
    const ctx = c.getContext('2d')!;
    const img = ctx.createImageData(OW, OH);
    const d = img.data;
    for (let Y = 0; Y < OH; Y++) {
      const row = ((Y / S) | 0) * W;
      for (let X = 0; X < OW; X++) {
        const j = (row + ((X / S) | 0)) * 4, k = (Y * OW + X) * 4;
        d[k] = src[j]; d[k + 1] = src[j + 1]; d[k + 2] = src[j + 2]; d[k + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  }, [t, scene]);
  return (
    <AbsoluteFill>
      <canvas ref={ref} width={W * 4} height={H * 4} style={{ width: '100%', height: '100%', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
